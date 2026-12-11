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
# what was read is handed over every so many fics, to be written: closing Calibre loses little
BATCH = 20
# Internet Archive: a request every so many seconds at most, and so many of its copies tried per work
ARCHIVE_DELAY = 5
ARCHIVE_TRIES = 4
ARCHIVE_CDX = ('https://web.archive.org/cdx/search/cdx?url=archiveofourown.org/works/{0}&matchType=prefix'
               '&filter=statuscode:200&fl=timestamp,original&output=json&limit=-300')
ARCHIVE_PAGE = 'https://web.archive.org/web/{0}id_/{1}'

# the numbers that make the mark, per site (AO3's hits count visits, even of those who left: not used)
METRICS = {SITE_AO3: ('kudos', 'bookmarks', 'comments'), SITE_FFN: ('favs', 'follows', 'reviews')}
# how they are written in the "Statistiques" column
LABELS = {'kudos': 'kudos', 'bookmarks': 'bookmarks', 'comments': 'commentaires', 'favs': 'favs',
          'follows': 'follows', 'reviews': 'reviews', 'hits': 'hits'}
_READ_LABELS = {**{v: k for k, v in LABELS.items()}, 'comments': 'comments', 'fav': 'favs', 'review': 'reviews'}

OK, RESTRICTED, HIDDEN, MISSING = 'ok', 'restricted', 'hidden', 'missing'
STATUS_LABELS = {RESTRICTED: 'réservée aux membres connectés d\'AO3',
                 HIDDEN: 'masquée (« Mystery Work ») ou pas encore révélée',
                 MISSING: 'introuvable (supprimée ?)'}
# (said after the reason when Internet Archive kept no copy with numbers either)
NOT_ARCHIVED = 'aucune copie avec des chiffres sur Internet Archive'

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


def format_stats(stats, site=None, archived=None):
    '''The "Statistiques" column: "kudos 288 · bookmarks 87 · commentaires 100" (hits after);
    numbers from a copy of Internet Archive end with its date: "· archive 2024-03".'''
    keys = list(METRICS.get(site, ())) or [k for k in LABELS if k in stats]
    keys += [k for k in stats if k not in keys and k in LABELS]
    text = ' · '.join(f'{LABELS[k]} {stats[k]}' for k in keys if stats.get(k) is not None)
    return text + (f' · archive {archived}' if archived else '')


def is_archived(text):
    '''Are the numbers of the "Statistiques" column those of a copy of Internet Archive?'''
    return bool(re.search(r'\barchive \d{4}', text or ''))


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


def empty_result():
    return {'stats': {}, 'status': {}, 'errors': [], 'archived': {}, 'not_archived': []}


def run(works, archive_more=(), archive_allowed=(), notifications=None, abort=None, log=None, opener=None,
        delay=AO3_DELAY, archive_delay=ARCHIVE_DELAY, sleep=time.sleep, on_batch=None):
    '''The job: the AO3 page of each work, then, for those without numbers (hidden, gone, for members
    only) and the works of archive_more, the latest copy of Internet Archive that has numbers.
    archive_allowed: ids whose numbers may come from Internet Archive (not typed by hand).
    on_batch(result): what was read since the last call, every BATCH fics, to be written at once.
    Returns what is left to write (same form), with 'stopped' and 'archive_down' when they apply.'''
    if opener is None:
        opener = _calibre_opener()
    allowed = set(archive_allowed)
    total = len(works)
    done = fetch(works, notifications, abort, log, opener, delay, sleep, on_batch, total)
    seen = {w[0] for w in works}
    gone = [w for w in works if done['status'].get(w[0], OK) != OK and w[0] in allowed]
    gone += [w for w in archive_more if w[0] not in seen]
    if gone and not (abort is not None and abort.is_set()):
        archive(gone, done, notifications, abort, log, opener, archive_delay, sleep, on_batch)
    return done


def fetch(works, notifications=None, abort=None, log=None, opener=None, delay=AO3_DELAY, sleep=time.sleep,
          on_batch=None, total=None, result=None):
    '''Reads the AO3 page of each work, slowly. works: [(book id, title, address)]. Returns
    {'stats': {book id: stats}, 'status': {book id: status}, 'errors': [(book id, title, address, why)]}.
    Run by a Calibre job, in its own thread: nothing is written here. opener(url) -> (final url,
    page), raising an error with a "code" attribute for an HTTP error.'''
    if opener is None:
        opener = _calibre_opener()
    result = result if result is not None else empty_result()
    result.setdefault('archived', {})
    result.setdefault('not_archived', [])
    last, failures, since = 0.0, 0, 0
    total = total or len(works)
    for n, (book_id, title, url) in enumerate(works):
        if abort is not None and abort.is_set():
            break
        if failures >= FAILURES_IN_A_ROW:
            result['stopped'] = 'le site ne répond plus'
            break
        if notifications is not None:
            notifications.put((n / max(1, total), title))
        since += 1
        if on_batch is not None and since >= BATCH:
            _hand_over(result, on_batch)
            since = 0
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


def _hand_over(result, on_batch):
    '''Gives what was read so far to be written, and keeps going with an empty result (but for the
    reasons why fics have no numbers, kept for the archive's pass and the report).'''
    batch = {k: (dict(v) if isinstance(v, dict) else list(v)) for k, v in result.items() if k in empty_result()}
    on_batch(batch)
    result['stats'].clear()
    result['archived'].clear()


def archive_copies(cdx_rows, work):
    '''The copies of the work's own page in the answer of Internet Archive's index, the latest first:
    [(timestamp, address)] (not its kudos, bookmarks or comments pages).'''
    own = re.compile(rf'(?i)^https?://(?:www\.)?archiveofourown\.org(?::\d+)?/works/{work}(?:/chapters/\d+)?/?(?:[?#].*)?$')
    rows = [r for r in cdx_rows[1:] if len(r) >= 2 and own.match(r[1])] if cdx_rows else []
    seen, copies = set(), []
    for ts, original in sorted(rows, reverse=True):
        if ts[:8] not in seen:  # (one a day is enough)
            seen.add(ts[:8])
            copies.append((ts, original))
    return copies


def archive(works, result, notifications=None, abort=None, log=None, opener=None, delay=ARCHIVE_DELAY,
            sleep=time.sleep, on_batch=None):
    '''For each work, the latest copy of its AO3 page on Internet Archive that still has numbers:
    result['archived'][book id] = (stats, 'YYYY-MM'); those without one in result['not_archived'].
    Internet Archive down (failures in a row): result['archive_down'], the rest is tried next time.'''
    import json
    if opener is None:
        opener = _calibre_opener()
    last, failures = [0.0], 0

    def get(url):
        wait = last[0] + delay - time.monotonic()
        if wait > 0:
            sleep(wait)
        last[0] = time.monotonic()
        return opener(url)[1]
    for n, (book_id, title, url) in enumerate(works):
        if abort is not None and abort.is_set():
            break
        if failures >= FAILURES_IN_A_ROW:
            result['archive_down'] = True
            break
        if notifications is not None:
            notifications.put((n / max(1, len(works)), f'Internet Archive : {title}'))
        work = re.search(r'/works/(\d+)', url)
        if not work:
            continue
        try:
            rows = json.loads(get(ARCHIVE_CDX.format(work.group(1))) or '[]')
            found = None
            for ts, original in archive_copies(rows, work.group(1))[:ARCHIVE_TRIES]:
                status, stats = ao3_stats(get(ARCHIVE_PAGE.format(ts, original)), original)
                if status == OK:
                    found = (stats, f'{ts[:4]}-{ts[4:6]}')
                    break
            failures = 0
        except Exception as e:
            if log is not None:
                log.error(f'Internet Archive, {title} ({url}): {e}')
            failures += 1
            continue
        if found:
            result['archived'][book_id] = found
        else:
            result['not_archived'].append(book_id)
        if on_batch is not None and (n + 1) % BATCH == 0:
            _hand_over(result, on_batch)


def _calibre_opener():
    from calibre import browser
    br = browser(user_agent='Mozilla/5.0 (compatible; Calibre Fanfic Tagger plugin)')

    def opener(url):
        res = br.open_novisit(url, timeout=TIMEOUT)
        return res.geturl(), res.read().decode('utf-8', 'replace')
    return opener
