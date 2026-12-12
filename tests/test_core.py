#!/usr/bin/env python
# Tests of core.py on small EPUBs built on the fly, shaped like the real downloads.
#   "C:\Program Files\Calibre2\calibre-debug.exe" -e tests\test_core.py
import os
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import core  # noqa: E402

PREFS = dict(core.DEFAULT_PREFS)

CONTAINER = '<container><rootfiles><rootfile full-path="content.opf"/></rootfiles></container>'


def opf(pages, extra=''):
    items = ''.join(f'<item id="p{i}" href="{p}" media-type="application/xhtml+xml"/>' for i, p in enumerate(pages))
    spine = ''.join(f'<itemref idref="p{i}"/>' for i in range(len(pages)))
    return f'<package><metadata>{extra}</metadata><manifest>{items}</manifest><spine>{spine}</spine></package>'


def make_epub(folder, pages, extra=''):
    '''pages: {file name: html}, in reading order.'''
    path = os.path.join(folder, 'book.epub')
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('META-INF/container.xml', CONTAINER)
        z.writestr('content.opf', opf(list(pages), extra))
        for name, markup in pages.items():
            z.writestr(name, markup)
    return path


def ao3_preface(rating='Explicit', relationships=('Hermione Granger/Draco Malfoy',), published='2021-03-04',
                words='123,456', chapters='30/30'):
    rel = ', '.join(f'<a href="https://archiveofourown.org/tags/x">{r}</a>' for r in relationships)
    return f'''<html><body><div id="preface"><p class="message"><b>Title</b><br/>Posted originally on the
<a href="https://archiveofourown.org/">Archive of Our Own</a> at
<a href="https://archiveofourown.org/works/1">https://archiveofourown.org/works/1</a>.</p>
<div class="meta"><dl class="tags">
<dt>Rating:</dt><dd><a href="https://archiveofourown.org/tags/{rating}">{rating}</a></dd>
<dt>Category:</dt><dd><a href="x">F/M</a></dd>
<dt>Relationships:</dt><dd>{rel}</dd>
<dt>Additional Tags:</dt><dd><a href="x">Slow Burn</a>, <a href="x">Past Hermione Granger/Ron Weasley</a></dd>
<dt>Stats:</dt><dd>
  Published: {published}
  Completed: 2022-01-01
  Words: {words}
  Chapters: {chapters}
</dd></dl></div></div></body></html>'''


FICHUB = '''<html><body><h1>Vows</h1><p><b>By: attica</b></p><p>Summary. WIP</p>
<p>Status: complete</p><p>Published: 2012-08-21</p><p>Updated: 2016-09-27</p>
<p>Words: 61026</p><p>Chapters: 13</p>
<p>Rated: Fiction M - Language: English - Genre: Romance/Angst - Characters: Hermione G., Draco M. - Reviews: 1,186 - Favs: 1,075</p>
<p>Original source: <a href="https://www.fanfiction.net/s/8450536/1/Vows">https://www.fanfiction.net/s/8450536/1/Vows</a></p>
</body></html>'''


class ReadEpub(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def tags(self, pages, extra='', existing=None):
        info = core.read_epub(make_epub(self.tmp.name, pages, extra))
        return info, core.compute_tags(info, existing or {}, PREFS)

    def test_ao3(self):
        info, r = self.tags({'a.xhtml': ao3_preface(), 'b.xhtml': '<html><body><p>Chapter</p></body></html>'})
        self.assertEqual(info['source'], 'ao3')
        self.assertEqual((info['year'], info['words'], info['chapters'], info['chapters_planned']), (2021, 123456, 30, 30))
        self.assertEqual((r['type'], r['ship'], r['rating'], r['length'], r['era']),
                         ('Fanfiction', 'Dramione', 'Rated E', 'Novel', 'Modern Fic'))
        self.assertEqual(r['doubts'], set())
        self.assertTrue(r['words_exact'])

    def test_ao3_thresholds(self):
        for words, chapters, published, length, era in (
            ('50,000', '5/5', '2009-12-31', 'Short', 'Very Old Fic'),
            ('50,001', '5/5', '2010-01-01', 'Novel', 'Old Fic'),
            ('250,000', '5/5', '2015-01-01', 'Novel', 'Contemporary Fic'),
            ('250,001', '5/5', '2019-12-31', 'Epic', 'Contemporary Fic'),
            ('80,000', '1/1', '2020-01-01', 'One Shot', 'Modern Fic'),
        ):
            _, r = self.tags({'a.xhtml': ao3_preface(words=words, chapters=chapters, published=published)})
            self.assertEqual((r['length'], r['era']), (length, era), (words, chapters, published))

    def test_ao3_ratings(self):
        for site, tag in (('Mature', 'Rated M'), ('Teen And Up Audiences', 'Rated T'),
                          ('General Audiences', 'Rated G'), ('Not Rated', 'Not Rated')):
            _, r = self.tags({'a.xhtml': ao3_preface(rating=site)})
            self.assertEqual(r['rating'], tag)

    def test_ships(self):
        cases = (
            (('Draco Malfoy/Hermione Granger',), 'Dramione', False),
            (('Hermione Granger/Ron Weasley', 'Hermione Granger/Draco Malfoy'), 'Dramione', False),
            (('Hermione Granger/Draco Malfoy/Theodore Nott',), 'Dreomione', False),
            (('Hermione Granger/Tom Riddle | Voldemort',), 'Tomione', True),   # Tomione and Hermivort both match
            (('Hermione Granger/Voldemort',), 'Hermivort', False),
            # a trio wins over the pairs it contains, without doubt
            (('Hermione Granger/Draco Malfoy', 'Hermione Granger/Theodore Nott',
              'Hermione Granger/Draco Malfoy/Theodore Nott'), 'Dreomione', False),
            (('Hermione Granger/Draco Malfoy', 'Draco Malfoy/Harry Potter'), 'Dramione', True),
            (('Hermione Granger & Draco Malfoy',), '', True),                  # friendship, not a ship
            (('Wednesday Addams/Xavier Thorpe (Wednesday)',), 'Wenvier', False),
            (('Ron Weasley/Lavender Brown',), '', True),
            (('Draco Malfoy/Original Female Character(s)',), 'Draco / OC', False),
            (('Draco/Reader',), 'Draco / OC', False),
        )
        for relationships, ship, doubt in cases:
            _, r = self.tags({'a.xhtml': ao3_preface(relationships=relationships)})
            self.assertEqual((r['ship'], 'ship' in r['doubts']), (ship, doubt), relationships)

    def test_fichub(self):
        info, r = self.tags({'introduction.xhtml': FICHUB, 'chap_1.xhtml': '<html><body>x</body></html>'})
        self.assertEqual(info['source'], 'ffn')
        self.assertEqual((r['type'], r['ship'], r['rating'], r['length'], r['era']),
                         ('Fanfiction', 'Dramione', 'Rated M', 'Novel', 'Old Fic'))
        self.assertEqual(r['doubts'], {'ship'})  # two characters without brackets: to be checked

    def test_wattpad(self):
        extra = ('<dc:publisher>Wattpad</dc:publisher><dc:date>2023-07-05T21:59:46Z</dc:date>'
                 '<meta name="tags" content="darkromance, dramione, harrypotter"></meta><meta name="mature" content="1"></meta>')
        path = make_epub(self.tmp.name, {'t.xhtml': '<html><body><img/></body></html>',
                                         'c.xhtml': '<html><body><p>one two three don\'t</p></body></html>'}, extra)
        info = core.read_epub(path)
        self.assertEqual((info['source'], info['year'], info['rating']), ('wattpad', 2023, 'Mature'))
        # no count on the front page: the words counted in the text are the reference, and written
        r = core.compute_tags(info, {'words': 60000, 'words_counted': True}, PREFS)
        self.assertEqual((r['ship'], r['rating'], r['length'], r['era']), ('Dramione', 'Rated M', 'Novel', 'Modern Fic'))
        self.assertEqual((r['doubts'], r['words_exact']), (set(), True))
        self.assertIn('mots comptés dans le texte', r['notes'])
        # without the mature flag, a Wattpad story is general
        info = core.read_epub(make_epub(self.tmp.name, {'t.xhtml': '<html><body>x</body></html>'},
                                        '<dc:publisher>Wattpad</dc:publisher>'))
        r = core.compute_tags(info, {'words': 1000, 'year': 2021}, PREFS)
        self.assertEqual((r['rating'], 'rating' in r['doubts']), ('Rated G', False))

    def test_book(self):
        info, r = self.tags({'a.xhtml': '<html><body><p>A novel.</p></body></html>'}, existing={'publisher': 'Gallimard'})
        self.assertIsNone(info['source'])
        self.assertEqual((r['type'], r['ship'], r['rating'], r['length'], r['era']), ('Ebook', '', '', '', ''))

    def test_book_length_from_its_words(self):
        info, r = self.tags({'a.xhtml': '<html><body><p>A novel.</p></body></html>'},
                            existing={'publisher': 'Gallimard', 'words': 108462, 'words_counted': True})
        self.assertEqual((r['type'], r['length'], r['words'], r['words_exact']), ('Ebook', 'Novel', 108462, True))
        self.assertEqual(core.book_length_tag(814, PREFS), 'Short')      # never "One Shot": no chapters
        self.assertEqual(core.book_length_tag(404421, PREFS), 'Epic')
        self.assertEqual(core.book_length_tag(None, PREFS), '')

    def test_former_length_tags_are_renamed(self):
        chosen = {'type': 'Fanfiction', 'ship': '', 'rating': '', 'length': 'Novel', 'era': ''}
        self.assertEqual(core.merge_tags(['Long Fic', 'Fluff'], chosen, PREFS), ['Fluff', 'Fanfiction', 'Novel'])
        self.assertEqual(core.merge_tags(['Short Fic', 'Fluff'], chosen, PREFS), ['Fluff', 'Fanfiction', 'Novel'])

    def test_former_book_type_is_renamed(self):
        chosen = {'type': 'Ebook', 'ship': '', 'rating': '', 'length': 'Novel', 'era': ''}
        self.assertEqual(core.merge_tags(['Book', 'Fantasy'], chosen, PREFS), ['Fantasy', 'Ebook', 'Novel'])

    def test_missing_publisher(self):
        self.assertEqual(core.missing_publisher(None, 'Ebook', ' Some Press '), 'Some Press')
        self.assertEqual(core.missing_publisher('Gallimard', 'Ebook', 'Some Press'), '')   # never replaced
        self.assertEqual(core.missing_publisher('', 'Fanfiction', 'Some Press'), '')      # books only
        self.assertEqual(core.missing_publisher('', 'Ebook', ''), '')                      # setting left empty

    def test_older_era_tag_is_kept(self):
        page = {'a.xhtml': ao3_preface(published='2021-03-04')}
        _, r = self.tags(page, existing={'tags': ['Old Fic']})          # older than the site's date: kept
        self.assertEqual((r['era'], 'era' in r['doubts']), ('Old Fic', False))
        _, r = self.tags({'a.xhtml': ao3_preface(published='2012-03-04')}, existing={'tags': ['Modern Fic']})
        self.assertEqual(r['era'], 'Old Fic')                           # more recent than the site's date: corrected

    def test_fix_authors(self):
        aliases = {'mars lyla': 'Lyla Mars', 'smokybaltic ectoheart': 'smokybaltic & ectoheart'}
        fix = core.fix_authors
        self.assertEqual(fix(['HeyJude19| mightbewriting| niffizzle'], 'Fanfiction')[0], ['HeyJude19', 'mightbewriting', 'niffizzle'])
        self.assertEqual(fix(['Atwood| Margaret'], core.TYPE_BOOK), (['Margaret Atwood'], [('Atwood| Margaret', 'Margaret Atwood')]))
        # (as Calibre gives them back: with commas)
        self.assertEqual(fix(['HeyJude19, mightbewriting, niffizzle'], 'Fanfiction')[0], ['HeyJude19', 'mightbewriting', 'niffizzle'])
        self.assertEqual(fix(['Tartt, Donna'], core.TYPE_BOOK)[0], ['Donna Tartt'])
        self.assertEqual(fix(['Mars Lyla'], core.TYPE_BOOK, aliases)[0], ['Lyla Mars'])
        self.assertEqual(fix(['smokybaltic ectoheart'], None, aliases)[0], ['smokybaltic', 'ectoheart'])
        self.assertEqual(fix(['mymelo1991 (orphan_account)'])[0], ['mymelo1991'])
        # a pseud of someone else stays; nothing to change, no change
        self.assertEqual(fix(['RiddleMe_Nott (KLaColeReads)', 'KLaColeReads']), (['RiddleMe_Nott (KLaColeReads)', 'KLaColeReads'], []))
        # the library's spelling
        self.assertEqual(fix(['Lilian_Silver| senlinyu'], known=['Senlinyu'])[0], ['Lilian_Silver', 'Senlinyu'])
        # a co-author already there is not doubled
        self.assertEqual(fix(['Ada_P_Rix', 'Ada_P_Rix| Nadiapolyakova (Rijaya83)'])[0], ['Ada_P_Rix', 'Nadiapolyakova (Rijaya83)'])

    def test_source_url(self):
        ao3 = ('<p>Posted originally on the <a href="http://archiveofourown.org/">Archive of Our Own</a> at '
               '<a href="http://archiveofourown.org/works/123">http://archiveofourown.org/works/123</a>.</p>'
               '<p>Translation: <a href="https://ficbook.net/readfic/999">here</a></p>')
        self.assertEqual(core.source_url([ao3]), ('https://archiveofourown.org/works/123', 'AO3'))
        # the OPF first; a Wattpad address in an identifier
        opf = '<dc:source>https://www.wattpad.com</dc:source><dc:identifier>urn:uri:https://www.wattpad.com/story/72316036-a-coeurs</dc:identifier>'
        self.assertEqual(core.source_url([ao3], opf), ('https://www.wattpad.com/story/72316036', 'Wattpad'))
        # no chapter, no parameter but the story's number
        for link, url in [('https://archiveofourown.org/works/41354757/chapters/103699902?view_adult=true', 'https://archiveofourown.org/works/41354757'),
                          ('http://m.fanfiction.net/s/6827758/1/Title', 'https://www.fanfiction.net/s/6827758'),
                          ('http://grangerenchanted.com/enchant/viewstory.php?chapter=2&amp;sid=1278', 'https://grangerenchanted.com/enchant/viewstory.php?sid=1278'),
                          ('https://harrypotterfanfiction.com/viewstory.php?psid=261603', 'https://harrypotterfanfiction.com/viewstory.php?psid=261603'),
                          ('http://captainraychill.livejournal.com/60917.html?thread=1', 'https://captainraychill.livejournal.com/60917.html')]:
            self.assertEqual(core.work_url(link)[0], url)
        # a link that is not a work's page
        self.assertIsNone(core.work_url('https://archiveofourown.org/users/someone'))
        self.assertEqual(core.source_url(['<a href="https://www.tumblr.com/x">x</a>']), (None, None))
        # a published book: no address
        info = dict(core.empty_info(), url='https://archiveofourown.org/works/1', url_site='AO3')
        self.assertIsNone(core.compute_tags(info, {'tags': [], 'publisher': 'Penguin'}, PREFS)['url'])

    def test_other_fanfiction_archives(self):
        for publisher in ('Internet Archives', 'LiveJournal', 'Granger Enchanted', 'harrypotterfanfiction.com'):
            _, r = self.tags({'a.xhtml': '<html><body><p>text</p></body></html>'}, existing={'publisher': publisher})
            self.assertEqual(r['type'], 'Fanfiction', publisher)

    def test_fallback_on_calibre_data(self):
        # an AO3 book whose EPUB has lost its preface: publisher and existing tags are used
        existing = {'publisher': 'Archive of Our Own', 'year': 2026, 'words': 30000,
                    'tags': ['Fanworks', 'Explicit', 'Hermione Granger/Draco Malfoy']}
        _, r = self.tags({'a.xhtml': '<html><body><p>text</p></body></html>'}, existing=existing)
        self.assertEqual((r['type'], r['ship'], r['rating'], r['length']), ('Fanfiction', 'Dramione', 'Rated E', 'Short'))
        self.assertEqual(r['era'], '')  # Calibre's date is the download date for AO3: not used
        # (the column holds only front-page or counted words: its value is no doubt)
        self.assertEqual(r['doubts'], {'era'})


class ReadAo3Html(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, markup):
        path = os.path.join(self.tmp.name, 'Some_Work.html')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(markup)
        return path

    def test_ao3_download(self):
        preface = ao3_preface(rating='Mature', relationships=('Hermione Granger/Draco Malfoy', 'Harry Potter/Ginny Weasley'))
        preface = preface.replace('<dt>Stats:</dt>', '<dt>Language:</dt><dd>English</dd><dt>Series:</dt>'
                                  '<dd>Part 2 of <a href="https://archiveofourown.org/series/1">The Series</a></dd><dt>Stats:</dt>')
        preface = preface.replace('</dl></div>', '</dl><h1>Hermione&#39;s Diary</h1><div class="byline">by '
                                  '<a rel="author" href="x">First</a>, <a rel="author" href="y">Second</a></div>'
                                  '<p>Summary</p><blockquote class="userstuff"><p>The summary.</p></blockquote></div>')
        meta = core.read_ao3_html(self.write(preface.replace('</body>', '<div id="chapters" class="userstuff"><h1>No</h1></div></body>')))
        self.assertEqual(meta['title'], "Hermione's Diary")
        self.assertEqual(meta['authors'], ['First', 'Second'])
        self.assertEqual(meta['summary'], '<p>The summary.</p>')
        self.assertEqual(meta['tags'], ['Fanworks', 'Mature', 'F/M', 'Hermione Granger/Draco Malfoy', 'Harry Potter/Ginny Weasley',
                                        'Slow Burn', 'Past Hermione Granger/Ron Weasley'])
        self.assertEqual((meta['language'], meta['series'], meta['series_index']), ('English', 'The Series', 2))
        self.assertEqual((meta['url'], meta['published']), ('https://archiveofourown.org/works/1', '2021-03-04'))

    def test_other_html_is_refused(self):
        self.assertIsNone(core.read_ao3_html(self.write('<html><body><p>Just a page.</p></body></html>')))


def page(body):
    return f'<html><body>{body}</body></html>'


class Chapters(unittest.TestCase):

    def read(self, *pages, opf_extra=''):
        return core.read_markup(list(pages), opf_extra)

    def counts(self, *pages):
        info = self.read(*pages)
        return info['words'], info['chapters'], info['complete']

    def test_ao3(self):
        for chapters, expected in (('30/30', (30, True)), ('3/10', (3, False)), ('3/?', (3, False)), ('1/1', (1, True))):
            info = self.read(ao3_preface(chapters=chapters))
            self.assertEqual((info['chapters'], info['complete']), expected, chapters)

    def test_tags_inside_the_words(self):
        # "bionic reading" books: the labels are cut by tags
        markup = page('<p><b>Sta</b>tus: <b>comp</b>lete</p><p><b>Publi</b>shed: <b>20</b>15-02-28</p>'
                      '<p><b>Wor</b>ds: <b>250</b>257</p><p><b>Chap</b>ters: <b>6</b>6</p>')
        self.assertEqual(self.counts(markup), (250257, 66, True))

    def test_fichub_single_chapter(self):
        markup = page('<p>Status: ongoing</p><p>Published: 2016-03-27</p><p>Words: 5049</p>'
                      '<p>Exported with the assistance of <a href="https://fichub.net">FicHub.net</a></p>')
        self.assertEqual(self.counts(markup), (5049, 1, False))

    def test_fanficfare_and_other_title_pages(self):
        self.assertEqual(self.counts(page('Cover'), page('<p>Status: In-Progress</p><p>Chapters: 15</p><p>Words: 45,810</p>')),
                         (45810, 15, False))
        self.assertEqual(self.counts(page('<p>Words: 89123</p><p>Status: Complete</p>'
                                          '<p>Content: Chapter 1 to 46 of 46 chapters</p>')), (89123, 46, True))
        self.assertEqual(self.counts(page('<p>Status: Completed</p><p>Words count: 97,186</p><p>Chapters count: 8</p>')),
                         (97186, 8, True))
        # a hand-typed "Word Count" is rounded: not taken as the exact count
        self.assertEqual(self.counts(page('<p>Chapters: 9</p><p>Word Count: 104,000</p>')), (None, 9, None))

    def test_flag_table_of_contents(self):
        toc = ''.join(f'<p><a href="#c{i}">{t}</a></p>' for i, t in
                      enumerate(('Summary', '1. Part One', '2. Part Two', '3. Part Three')))
        self.assertEqual(self.counts(page('<p>This book was automatically created by FLAG</p>' + toc)), (None, 3, None))

    def test_wattpad_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            blank = page('<p>text</p>')
            for names, extra in ((('title.xhtml', 'chapter0.xhtml', 'chapter1.xhtml'), '<dc:publisher>Wattpad</dc:publisher>'),
                                 (('nav.xhtml', '0_1359611057.xhtml', '1_1359621448.xhtml'), '')):
                info = core.read_epub(make_epub(tmp, {n: blank for n in names}, extra))
                self.assertEqual((info['chapters'], info['complete']), (2, None), names)
            # the same file names elsewhere say nothing
            info = core.read_epub(make_epub(tmp, {'chapter0.xhtml': blank}))
            self.assertIsNone(info['chapters'])

    def test_unknown(self):
        self.assertEqual(self.counts(page('<p>Title: One Last Kiss</p><p>Word Count: 4904</p>')), (None, None, None))

    def test_result_and_write_decision(self):
        r = core.compute_tags(self.read(ao3_preface(chapters='3/?')), {}, PREFS)
        self.assertEqual((r['chapters'], r['complete']), (3, False))
        self.assertTrue(core.is_new(3, None))
        self.assertTrue(core.is_new(False, None))     # "not finished" is a value
        self.assertTrue(core.is_new(4, 3))
        self.assertFalse(core.is_new(3, 3))
        self.assertFalse(core.is_new(None, 3))        # unknown never erases


class Categories(unittest.TestCase):

    CATS = {
        'Featuring': ['Hermione Granger', 'Draco Malfoy', 'Theodore Nott', 'Ron Weasley'],
        'Caractérisation': ['BAMF Hermione Granger'], 'Relations': [], 'Trope': ['Slow Burn'], 'Spice': [],
        'Atmosphère': ['Fluff'], 'TW': [], 'Setting': ['Hogwarts 8th Year'], 'POV': [],
        'Ending': [], "Notes d'auteur": [], 'Univers': [], 'AO3': [], 'Ship': ['Dramione'], 'Audience': [],
        'Longueur': [], 'Ancienneté': [], 'Type': [], 'Safe Space': [],
    }

    def guesser(self, rules='', cats=None):
        return core.CategoryGuesser(cats or self.CATS, core.parse_category_rules(rules), ships=['Dramione', 'Tomione'])

    def test_preface_fields(self):
        info = core.read_markup([ao3_preface(relationships=('Hermione Granger/Draco Malfoy',))])
        self.assertEqual(info['tag_fields']['explicit'], 'rating')
        self.assertEqual(info['tag_fields']['hermione granger/draco malfoy'], 'relationships')
        self.assertEqual(info['tag_fields']['slow burn'], 'additional tags')
        self.assertEqual(info['tag_fields']['f/m'], 'categories')

    def test_guesses(self):
        g = self.guesser()
        cases = (
            ('Hogwarts Eighth Year', None, 'Setting'),               # variant of a ranged tag
            ('slowburn', None, 'Trope'),
            ('Tomione', None, 'Ship'),                                # the plugin's own tags
            ('Rated E', None, 'Audience'),
            ('Novel', None, 'Longueur'),
            ('Blaise Zabini', 'characters', 'Featuring'),             # AO3 fields
            ('Ginny Weasley/Blaise Zabini', 'relationships', 'Relations'),
            ('Graphic Depictions Of Violence', 'archive warnings', 'TW'),
            ('No Archive Warnings Apply', 'archive warnings', 'AO3'),
            ('Mature', 'rating', 'AO3'),
            ('Harry Potter - J. K. Rowling', 'fandoms', 'Univers'),
            ('Original Female Character(s)', 'characters', 'AO3'),
            ('Hermione G.', None, 'Featuring'),                       # names without AO3 field
            ('ronweasley', None, 'Featuring'),
            ('Bisexual Theodore Nott', 'additional tags', 'Caractérisation'),
            ('Death Eater Draco Malfoy', 'additional tags', 'Caractérisation'),
            ('BAMF!Draco Malfoy', 'additional tags', 'Caractérisation'),
            ('Draco Malfoy Needs a Hug', 'additional tags', 'Caractérisation'),
            ('Past Hermione Granger/Ron Weasley', 'additional tags', 'Relations'),
            ('Draco Malfoy & Theodore Nott Friendship', 'additional tags', 'Relations'),
            ('Self-Harm', 'additional tags', 'TW'),
            ('Mentions of Suicide', 'additional tags', 'TW'),
            ('No Major Character Death', 'additional tags', 'Safe Space'),   # what the fic promises not to hold
            ('no non-con', 'additional tags', 'Safe Space'),
            ('No cheating', 'additional tags', 'Safe Space'),
            ('Non-Graphic Violence', 'additional tags', 'TW'),
            ('No there will be violence', 'additional tags', 'TW'),
            ("death (no one you'd care about)", 'additional tags', 'TW'),  # a warning stays a warning
            ("it's a slow build my friends", 'additional tags', "Notes d'auteur"),
            ('Oral Sex', 'additional tags', 'Spice'),
            ('Criminal Analyst Hermione Granger', 'additional tags', 'Caractérisation'),
            ('Forced Proximity', 'additional tags', 'Trope'),
            ('Alternate Universe - Canon Divergence', 'additional tags', 'Setting'),
            ('Theodore Nott loves Muggle Snacks', 'additional tags', 'Caractérisation'),
            ('Happy Ending', 'additional tags', 'Ending'),
            ('POV Draco Malfoy', 'additional tags', 'POV'),
            ('Light Angst', 'additional tags', 'Atmosphère'),
            ('Quidditch', 'additional tags', 'Lore'),                # the wizarding world (a category created on demand)
            ('Odd Little Thing', 'additional tags', None),            # nothing fits: left out
        )
        for tag, field, cat in cases:
            self.assertEqual(g.guess(tag, field), cat, tag)

    def test_user_rules_first_and_missing_categories(self):
        g = self.guesser('^Quidditch$ = Atmosphère\n# a comment = Smut\n[broken = Smut')
        self.assertEqual(g.guess('Quidditch', 'additional tags'), 'Atmosphère')
        # a category that the library does not have is never proposed
        g = self.guesser(cats={'Featuring': ['Hermione Granger']})
        self.assertIsNone(g.guess('Oral Sex', 'additional tags'))
        self.assertEqual(g.guess('Blaise Zabini', 'characters'), 'Featuring')

    def test_unranged(self):
        g = self.guesser()
        self.assertEqual(g.unranged(['Fluff', 'fluff', 'Hermione Granger', 'Quidditch']), ['Quidditch'])


class MergeTags(unittest.TestCase):

    def test_adds_next_to_site_tags(self):
        chosen = {'type': 'Fanfiction', 'ship': 'Dramione', 'rating': 'Rated E', 'length': 'Novel', 'era': 'Modern Fic'}
        self.assertEqual(core.merge_tags(['Fanworks', 'Explicit'], chosen, PREFS),
                         ['Fanworks', 'Explicit', 'Fanfiction', 'Dramione', 'Rated E', 'Novel', 'Modern Fic'])

    def test_replaces_within_family_and_is_idempotent(self):
        chosen = {'type': 'Fanfiction', 'ship': 'Dramione', 'rating': 'Rated E', 'length': 'Novel', 'era': 'Modern Fic'}
        before = ['Explicit', 'Fanfiction', 'dramione', 'Rated M', 'Short', 'Modern Fic', 'Drarry']
        after = core.merge_tags(before, chosen, PREFS)
        self.assertEqual(after, ['Explicit', 'Fanfiction', 'dramione', 'Modern Fic', 'Drarry', 'Rated E', 'Novel'])
        self.assertEqual(core.merge_tags(after, chosen, PREFS), after)

    def test_empty_choice_changes_nothing(self):
        chosen = {'type': '', 'ship': '', 'rating': '', 'length': '', 'era': ''}
        self.assertEqual(core.merge_tags(['Rated M', 'Short'], chosen, PREFS), ['Rated M', 'Short'])


if __name__ == '__main__':
    # (under calibre-debug the __main__ module is Calibre's, so the test classes are named here)
    loader = unittest.TestLoader()
    suite = unittest.TestSuite(loader.loadTestsFromTestCase(c) for c in (ReadEpub, ReadAo3Html, Chapters, Categories, MergeTags))
    sys.exit(not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful())
