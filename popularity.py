#!/usr/bin/env python
# The popularity of a fic: its readers' numbers (AO3's kudos, bookmarks and comments, read on the
# work's page; FanFiction.net's favs, follows and reviews, written in the book), and a mark of 1 to 5
# stars: the mean of its ranks on each number among the library's fics of the same site. Pure Python
# but for fetch(), so it is tested outside Calibre.

import datetime
import html
import re
import time

SITE_AO3, SITE_FFN = 'AO3', 'FanFiction.net'

# a page of AO3 read every so many seconds at most: AO3 turns away those who read faster
AO3_DELAY = 4
# a work is read again after so many days
RECHECK_DAYS = 30
# the most seconds waited for a page: a link that no longer leads anywhere does not hold the rest up
TIMEOUT = 30
# so many failures in a row (the site down, no network): the job stops, the rest is read next time
FAILURES_IN_A_ROW = 5

# the numbers that make the mark, per site (AO3's hits count visits, even of those who left: not used)
METRICS = {SITE_AO3: ('kudos', 'bookmarks', 'comments'), SITE_FFN: ('favs', 'follows', 'reviews')}
# how they are written in the "Statistiques" column
LABELS = {'kudos': 'kudos', 'bookmarks': 'bookmarks', 'comments': 'commentaires', 'favs': 'favs',
          'follows': 'follows', 'reviews': 'reviews', 'hits': 'hits'}
_READ_LABELS = {**{v: k for k, v in LABELS.items()}, 'comments': 'comments', 'fav': 'favs', 'review': 'reviews'}

OK, RESTRICTED, HIDDEN, MISSING = 'ok', 'restricted', 'hidden', 'missing'
STATUS_LABELS = {RESTRICTED: 'réservée aux membres connectés d\'AO3',
                 HIDDEN: 'pas encore révélée (challenge en cours) ou anonyme',
                 MISSING: 'introuvable (supprimée ?)'}

_STAT = r'(?is)<dd\b[^>]*class="[^"]*\b{0}\b[^"]*"[^>]*>(.*?)</dd>'


def _number(text):
    digits = re.sub(r'\D', '', html.unescape(re.sub(r'<[^>]+>', '', text or '')))
    return int(digits) if digits else 0


def ao3_stats(page, final_url=''):
    '''(status, {'kudos', 'bookmarks', 'hits', 'comments'} or None) for the page AO3 gave for a
    work. A work for its members only sends to the login page; one of a challenge not revealed
    yet has no statistics.'''
    if '/users/login' in (final_url or '') or 'only available to registered users' in page:
        return RESTRICTED, None
    m = re.search(r'(?is)<dl\b[^>]*class="[^"]*\bstats\b[^"]*"[^>]*>(.*?)</dl>', page)
    if not m:
        if 'Mystery Work' in page or 'will be revealed soon' in page:
            return HIDDEN, None
        return MISSING, None
    stats = m.group(1)
    found = {}
    for key in ('kudos', 'bookmarks', 'hits', 'comments'):
        s = re.search(_STAT.format(key), stats)
        found[key] = _number(s.group(1)) if s else 0
    return OK, found


def ffn_stats(text):
    '''{'favs', 'follows', 'reviews'} from FanFiction.net's line of statistics ("Reviews: 619 - Favs:
    682 - Follows: 810"), or None. A number the line leaves out is 0.'''
    found = {}
    for key in ('favs', 'follows', 'reviews'):
        m = re.search(rf'(?i)\b{key}:\s*(\d[\d,.]*)', text or '')
        if m:
            found[key] = _number(m.group(1))
    return {k: found.get(k, 0) for k in METRICS[SITE_FFN]} if found else None


def format_stats(stats, site=None):
    '''The "Statistiques" column: "kudos 288 · bookmarks 87 · commentaires 100" (hits after).'''
    keys = list(METRICS.get(site, ())) or [k for k in LABELS if k in stats]
    keys += [k for k in stats if k not in keys and k in LABELS]
    return ' · '.join(f'{LABELS[k]} {stats[k]}' for k in keys if stats.get(k) is not None)


def parse_stats(text):
    '''The numbers of the "Statistiques" column, as written by format_stats or typed by hand
    ("kudos: 1,234; bookmarks 87"): {key: number}.'''
    words = '|'.join(sorted(_READ_LABELS, key=len, reverse=True))
    return {_READ_LABELS[k.lower()]: _number(n)
            for k, n in re.findall(rf'(?i)\b({words})\s*:?\s*(\d[\d,.\u00a0\u202f]*)', text or '')}


def site_of(url):
    '''The site whose readers' numbers are compared, from the work's address, or None.'''
    url = (url or '').lower()
    if 'archiveofourown.org/works/' in url:
        return SITE_AO3
    if 'fanfiction.net/s/' in url:
        return SITE_FFN
    return None


def stars(stats):
    '''{book id: mark of 1 to 5 stars} for {book id: (site, {number: value})}. On each number of its
    site, a fic's rank is the share of the site's fics below it (half of those equal to it); the mark
    is the mean of these ranks, in fifths: the most popular fifth gets 5 stars, the next one 4...'''
    values = {}
    for site, numbers in stats.values():
        for key in METRICS.get(site, ()):
            if key in numbers:
                values.setdefault((site, key), []).append(numbers[key])
    result = {}
    for book_id, (site, numbers) in stats.items():
        ranks = []
        for key in METRICS.get(site, ()):
            if key in numbers:
                v, n = values[(site, key)], numbers[key]
                ranks.append((sum(x < n for x in v) + (sum(x == n for x in v) - 1) / 2) / max(1, len(v) - 1)
                             if len(v) > 1 else 0.5)
        if ranks:
            result[book_id] = 1 + min(4, int(5 * sum(ranks) / len(ranks)))
    return result


def due(checked, book_id, today=None, days=RECHECK_DAYS):
    '''Is it time to read the work's page again? checked: {str(book id): 'YYYY-MM-DD'}.'''
    when = checked.get(str(book_id))
    if not when:
        return True
    today = today or datetime.date.today()
    try:
        return (today - datetime.date.fromisoformat(when)).days >= days
    except ValueError:
        return True


def fetch(works, notifications=None, abort=None, log=None, opener=None, delay=AO3_DELAY, sleep=time.sleep):
    '''Reads the AO3 page of each work, slowly. works: [(book id, title, address)]. Returns
    {'stats': {book id: stats}, 'status': {book id: status}, 'errors': [(book id, title, address, why)]}.
    Run by a Calibre job, in its own thread: nothing is written here. opener(url) -> (final url,
    page), raising an error with a "code" attribute for an HTTP error.'''
    if opener is None:
        opener = _calibre_opener()
    result = {'stats': {}, 'status': {}, 'errors': []}
    last, failures = 0.0, 0
    for n, (book_id, title, url) in enumerate(works):
        if abort is not None and abort.is_set():
            break
        if failures >= FAILURES_IN_A_ROW:
            result['stopped'] = 'le site ne répond plus'
            break
        if notifications is not None:
            notifications.put((n / max(1, len(works)), title))
        tries = 0
        while True:
            wait = last + delay - time.monotonic()
            if wait > 0:
                sleep(wait)
            last = time.monotonic()
            try:
                final, page = opener(url + '?view_adult=true')
                status, stats = ao3_stats(page, final)
                result['status'][book_id] = status
                if stats:
                    result['stats'][book_id] = stats
                failures = 0
                break
            except Exception as e:
                code = getattr(e, 'code', None)
                if code in (404, 410):
                    # the work is gone: noted, and on to the next one
                    result['status'][book_id] = MISSING
                    failures = 0
                    break
                tries += 1
                if code in (429, 502, 503, 525) and tries <= 3:
                    # AO3 asks to come back later: wait what it says, a minute at least
                    retry = getattr(e, 'headers', None)
                    retry = retry.get('Retry-After') if retry is not None else None
                    sleep(max(60, int(retry) if retry and str(retry).isdigit() else 60))
                    continue
                # (an address that leads nowhere, a page too slow: noted, and on to the next one)
                if log is not None:
                    log.error(f'{title} ({url}): {e}')
                result['errors'].append((book_id, title, url, str(e) or type(e).__name__))
                failures += 1
                break
    return result


def _calibre_opener():
    from calibre import browser
    br = browser(user_agent='Mozilla/5.0 (compatible; Calibre Fanfic Tagger plugin)')

    def opener(url):
        res = br.open_novisit(url, timeout=TIMEOUT)
        return res.geturl(), res.read().decode('utf-8', 'replace')
    return opener
