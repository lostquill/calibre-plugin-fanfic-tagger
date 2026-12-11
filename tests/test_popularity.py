#!/usr/bin/env python
# Tests of the popularity: python tests/test_popularity.py (or calibre-debug -e tests/test_popularity.py)

import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import core  # noqa: E402
import popularity as pop  # noqa: E402

AO3_PAGE = ('<dl class="stats"><dt class="published">Published:</dt><dd class="published">2020-08-26</dd>'
            '<dt class="comments">Comments:</dt><dd class="comments">100</dd><dt class="kudos">Kudos:</dt>'
            '<dd class="kudos">1,288</dd><dt class="bookmarks">Bookmarks:</dt><dd class="bookmarks">'
            '<a href="/works/26129110/bookmarks">87</a></dd><dt class="hits">Hits:</dt><dd class="hits">8,526</dd></dl>')


class Popularity(unittest.TestCase):
    def test_ao3_page(self):
        self.assertEqual(pop.ao3_stats(AO3_PAGE, 'https://archiveofourown.org/works/1'),
                         (pop.OK, {'kudos': 1288, 'bookmarks': 87, 'hits': 8526, 'comments': 100}))
        self.assertEqual(pop.ao3_stats('<form>', 'https://archiveofourown.org/users/login?restricted=true')[0], pop.RESTRICTED)
        self.assertEqual(pop.ao3_stats('<title>Mystery Work - Chapter 1</title>')[0], pop.HIDDEN)
        self.assertEqual(pop.ao3_stats('<p>nothing</p>')[0], pop.MISSING)

    def test_ffn_numbers_from_the_book(self):
        page = '<p>Rated: Fiction M - English - Romance - Reviews: 7,615 - Favs: 18,738 - Follows: 7,349 - Published: 2010</p>'
        self.assertEqual(core.read_markup([page])['readers'], {'favs': 18738, 'follows': 7349, 'reviews': 7615})

    def test_column(self):
        text = pop.format_stats({'kudos': 1288, 'bookmarks': 87, 'hits': 8526, 'comments': 100}, pop.SITE_AO3)
        self.assertEqual(text, 'kudos 1288 · bookmarks 87 · commentaires 100 · hits 8526')
        self.assertEqual(pop.parse_stats(text), {'kudos': 1288, 'bookmarks': 87, 'comments': 100, 'hits': 8526})
        # typed by hand
        self.assertEqual(pop.parse_stats('Kudos: 1,234; Bookmarks 56, comments: 7'), {'kudos': 1234, 'bookmarks': 56, 'comments': 7})

    def test_marks_combine_the_ranks_per_site(self):
        stats = {i: (pop.SITE_AO3, {'kudos': i * 100, 'bookmarks': i * 10, 'comments': i}) for i in range(1, 11)}
        # very kept but little commented: still among the best
        stats[11] = (pop.SITE_AO3, {'kudos': 5000, 'bookmarks': 900, 'comments': 0})
        stats[12] = (pop.SITE_FFN, {'favs': 3, 'follows': 1, 'reviews': 2})
        marks = pop.stars(stats)
        self.assertEqual(marks[10], 5)
        self.assertEqual(marks[1], 1)
        self.assertGreaterEqual(marks[11], 4)
        self.assertEqual(marks[12], 3)  # alone on its site: in the middle
        self.assertEqual(pop.site_of('https://www.fanfiction.net/s/123'), pop.SITE_FFN)
        self.assertIsNone(pop.site_of('https://www.wattpad.com/story/1'))

    def test_due(self):
        today = datetime.date(2026, 12, 11)
        self.assertTrue(pop.due({}, 1, today))
        self.assertFalse(pop.due({'1': '2026-12-01'}, 1, today))
        self.assertTrue(pop.due({'1': '2026-11-01'}, 1, today))

    def test_fetch(self):
        class Error(Exception):
            def __init__(self, code):
                self.code, self.headers = code, {}
        calls, pages = [], {
            'https://archiveofourown.org/works/1?view_adult=true': ('https://archiveofourown.org/works/1', AO3_PAGE),
            'https://archiveofourown.org/works/2?view_adult=true': ('https://archiveofourown.org/users/login?restricted=true', ''),
        }
        busy = [True]

        def opener(url):
            calls.append(url)
            if url.endswith('3?view_adult=true'):
                raise Error(404)
            if url.endswith('4?view_adult=true') and busy[0]:
                busy[0] = False
                raise Error(429)
            return pages.get(url, ('', AO3_PAGE))
        works = [(i, f'T{i}', f'https://archiveofourown.org/works/{i}') for i in (1, 2, 3, 4)]
        waits = []
        r = pop.fetch(works, opener=opener, sleep=waits.append, delay=0)
        self.assertEqual(r['status'], {1: pop.OK, 2: pop.RESTRICTED, 3: pop.MISSING, 4: pop.OK})
        self.assertEqual(r['stats'][1]['bookmarks'], 87)
        self.assertIn(60, waits)  # asked to come back later: waited a minute

    def test_dead_links_do_not_stop_it(self):
        class Error(Exception):
            def __init__(self, code=None):
                self.code, self.headers = code, {}

        def opener(url):
            if '/works/1?' in url:
                raise Error(410)              # gone
            if '/works/2?' in url:
                raise TimeoutError('timed out')  # leads nowhere
            return 'https://archiveofourown.org/works/3', AO3_PAGE
        works = [(i, f'T{i}', f'https://archiveofourown.org/works/{i}') for i in (1, 2, 3)]
        r = pop.fetch(works, opener=opener, sleep=lambda s: None, delay=0)
        self.assertEqual(r['status'], {1: pop.MISSING, 3: pop.OK})
        self.assertEqual([e[0] for e in r['errors']], [2])

    def test_site_down_stops_the_job(self):
        def opener(url):
            raise OSError('no network')
        works = [(i, f'T{i}', f'https://archiveofourown.org/works/{i}') for i in range(1, 50)]
        r = pop.fetch(works, opener=opener, sleep=lambda s: None, delay=0)
        self.assertEqual(len(r['errors']), pop.FAILURES_IN_A_ROW)
        self.assertTrue(r.get('stopped'))


if __name__ == '__main__':
    suite = unittest.TestLoader().loadTestsFromTestCase(Popularity)
    sys.exit(not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful())
