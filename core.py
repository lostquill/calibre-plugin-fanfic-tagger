#!/usr/bin/env python
# Core of "Fanfic Tagger": reads a fanfiction EPUB and works out its tags.
# Pure Python, imports nothing from Calibre, so it can be tested alone (tests/test_core.py).

import html
import os
import posixpath
import re
import zipfile
from itertools import permutations

# One ship per line: Label = Character / Character. Line order is the priority order when a
# fic contains several known ships. "|" separates the variants of a name.
DEFAULT_SHIPS = '''\
Dramione = Hermione Granger / Draco Malfoy
Dreomione = Hermione Granger / Draco Malfoy / Theodore Nott
Tomione = Hermione Granger / Tom Riddle | Tom Marvolo Riddle | Tom Riddle Jr.
Drarry = Draco Malfoy / Harry Potter
Druna = Draco Malfoy / Luna Lovegood
Draco / OC = Draco Malfoy | Draco / Original Female Character(s) | Original Female Character | Original Character(s) | Reader | You | OC
Theomione = Hermione Granger / Theodore Nott
Fremione = Hermione Granger / Fred Weasley
Sirione = Hermione Granger / Sirius Black
Hermivort = Hermione Granger / Voldemort | Lord Voldemort
Nottpott = Theodore Nott / Harry Potter
Wolfstar = Sirius Black / Remus Lupin
Jegulus = James Potter / Regulus Black
Blinny = Blaise Zabini / Ginny Weasley
Blussie = Blaise Zabini / Susan Bones
Krinny = Viktor Krum / Ginny Weasley
Panville = Pansy Parkinson / Neville Longbottom
Spuffy = Spike / Buffy Summers
Wenvier = Wednesday Addams / Xavier Thorpe
'''

TYPE_FANFIC, TYPE_BOOK = 'Fanfiction', 'Book'
TYPES = [TYPE_FANFIC, TYPE_BOOK]
RATINGS = ['Rated E', 'Rated M', 'Rated T', 'Rated G', 'Not Rated']
ERAS = ['Very Old Fic', 'Old Fic', 'Contemporary Fic', 'Modern Fic']
LENGTH_SHORT, LENGTH_LONG, LENGTH_HUGE = 'Short Fic', 'Long Fic', 'Huge Fic'

# rating as written by the site (lower case) -> tag
SITE_RATINGS = {
    'explicit': 'Rated E', 'mature': 'Rated M', 'teen and up audiences': 'Rated T',
    'general audiences': 'Rated G', 'not rated': 'Not Rated',
    # fanfiction.net
    'k': 'Rated G', 'k+': 'Rated G', 't': 'Rated T', 'm': 'Rated M', 'ma': 'Rated E',
}
# publisher (in Calibre) or site address -> this is a fanfiction
FANFIC_SOURCES = {
    'ao3': ('archive of our own', 'archiveofourown', 'ao3'),
    'ffn': ('fanfiction.net', 'fanfiction net', 'ffn'),
    'wattpad': ('wattpad',),
    # other fanfiction archives: recognised by the publisher only, their EPUBs carry no known front page
    'other': ('livejournal', 'granger enchanted', 'harrypotterfanfiction', 'internet archive'),
}

DEFAULT_PREFS = {'ships': DEFAULT_SHIPS, 'oneshot_tag': 'One Shot', 'short_max': 50000, 'long_max': 250000}
# the four tag families in which a new tag replaces the plugin's previous one
FAMILIES = ('type', 'ship', 'rating', 'length', 'era')


# ---------------------------------------------------------------- reading the EPUB

def _text(markup):
    '''HTML -> plain text, with a line break at the end of each block.'''
    markup = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', markup)
    markup = re.sub(r'(?i)<(br|/p|/div|/dd|/dt|/li|/h\d|/tr)\b[^>]*>', '\n', markup)
    markup = re.sub(r'(?s)<[^>]+>', '', markup)
    return html.unescape(markup).replace('\xa0', ' ')


def _read(z, name):
    return z.read(name).decode('utf-8', 'replace')


def _opf(z):
    '''(name of the OPF file, its content), or (None, '').'''
    names = z.namelist()
    name = None
    if 'META-INF/container.xml' in names:
        m = re.search(r'full-path\s*=\s*["\']([^"\']+)["\']', _read(z, 'META-INF/container.xml'))
        if m and m.group(1) in names:
            name = m.group(1)
    if name is None:
        name = next((n for n in names if n.lower().endswith('.opf')), None)
    return (name, _read(z, name)) if name else (None, '')


def _pages(z, opf_name, opf):
    '''HTML pages of the book in reading order (failing that, in alphabetical order).'''
    names = set(z.namelist())
    hrefs = {}
    for item in re.findall(r'(?is)<item\b[^>]*>', opf):
        i = re.search(r'\bid\s*=\s*["\']([^"\']+)["\']', item)
        h = re.search(r'\bhref\s*=\s*["\']([^"\']+)["\']', item)
        if i and h:
            hrefs[i.group(1)] = html.unescape(h.group(1))
    base = posixpath.dirname(opf_name or '')
    pages = []
    for ref in re.findall(r'(?is)<itemref\b[^>]*\bidref\s*=\s*["\']([^"\']+)["\']', opf):
        href = hrefs.get(ref)
        if href:
            path = posixpath.normpath(posixpath.join(base, href.split('#')[0]))
            if path in names and path not in pages:
                pages.append(path)
    if not pages:
        pages = sorted(n for n in names if n.lower().endswith(('.xhtml', '.html', '.htm')))
    return pages


def _int(s):
    s = re.sub(r'\D', '', s or '')
    return int(s) if s else None


def empty_info():
    return {'source': None, 'rating': None, 'relationships': [], 'relationships_certain': True, 'keywords': [],
            'year': None, 'words': None, 'chapters': None, 'chapters_planned': None, 'complete': None}


def read_epub(path):
    '''What the EPUB says about the fic. Unknown values are None (or an empty list).
    source: 'ao3', 'ffn', 'wattpad' or None; rating: as written by the site;
    relationships: list of 'Character/Character'; year: year of first publication;
    chapters: published chapters; complete: True, False, or None when the book does not say.'''
    with zipfile.ZipFile(path) as z:
        opf_name, opf = _opf(z)
        pages = _pages(z, opf_name, opf)
        first_pages = [_read(z, p) for p in pages[:5]]
    info = read_markup(first_pages, opf)
    if info['chapters'] is None:
        info['chapters'] = _wattpad_chapters(pages, info['source'])
    return info


def _wattpad_chapters(pages, source):
    '''Wattpad downloads state no count, but hold exactly one file per part of the story.'''
    names = [posixpath.basename(p) for p in pages]
    parts = [n for n in names if re.match(r'\d+_\d{6,}\.x?html$', n)]
    if not parts and source == 'wattpad':
        parts = [n for n in names if re.match(r'chapter\d+\.x?html$', n)]
    return len(parts) or None


# what marks the page that describes the fic, whatever tool made the book
FRONT_PAGE = r'Published:|Words(?: count)?:\s*\d|Chapters(?: count)?:\s*\d|created by FLAG'


def read_markup(first_pages, opf=''):
    '''Same as read_epub, from the HTML of the book's first pages (and its OPF file, if any).
    Also used for MOBI files, whose text Calibre extracts as one HTML page.'''
    info = empty_info()
    opf_lower = opf.lower()

    # --- the front page: the first of the first pages that carries the statistics
    # (searched in the plain text: some books have tags inside the words, "<b>Publi</b>shed:")
    preface, text = '', ''
    for h in first_pages:
        t = _text(h)
        if re.search(r'<dl\b[^>]*class="tags"', h) or re.search(FRONT_PAGE, t):
            preface, text = h, t
            break

    if 'archiveofourown.org/works' in preface or '>archive of our own<' in opf_lower:
        info['source'] = 'ao3'
    elif 'fanfiction.net' in preface or 'fanfiction.net' in opf_lower:
        info['source'] = 'ffn'
    elif 'wattpad.com' in opf_lower or '>wattpad<' in opf_lower or any('wattpad.com' in h for h in first_pages[:3]):
        info['source'] = 'wattpad'

    # --- AO3: the "Rating / Relationships / ..." list of the preface
    for dt, dd in re.findall(r'(?is)<dt\b[^>]*>(.*?)</dt>\s*<dd\b[^>]*>(.*?)</dd>', preface):
        key = _text(dt).strip().rstrip(':').lower()
        values = [_text(a).strip() for a in re.findall(r'(?is)<a\b[^>]*>(.*?)</a>', dd)]
        if key == 'rating' and values:
            info['rating'] = values[0]
        elif key.startswith('relationship'):
            info['relationships'] = [v for v in values if v]

    # --- statistics (AO3 "Stats", FicHub introduction page, FanFicFare title page, FF2EBOOK)
    m = re.search(r'Published:\s*(\d{4})', text)
    if m:
        info['year'] = int(m.group(1))
    # ("Word Count:", typed by hand and often rounded, is deliberately not read)
    m = re.search(r'Words(?: count)?:\s*(\d[\d,.]*)', text)
    if m:
        info['words'] = _int(m.group(1))
    _read_chapters(info, preface, text, first_pages)

    # --- fanfiction.net: "Rated: Fiction T - ... - Characters: Hermione G., Draco M. - ..."
    if info['rating'] is None:
        m = re.search(r'Rated:\s*(?:Fiction\s+)?(K\+|K|T|MA|M)(?![\w+])', text)
        if m:
            info['rating'] = m.group(1)
    if not info['relationships']:
        m = re.search(r'Characters:\s*(.*?)(?:\s+-\s+\w+:|\n|$)', text)
        if m:
            characters = m.group(1).strip()
            pairs = re.findall(r'\[([^\]]+)\]', characters)
            if pairs:
                info['relationships'] = ['/'.join(x.strip() for x in p.split(',') if x.strip()) for p in pairs]
            else:
                names = [x.strip() for x in characters.split(',') if x.strip()]
                if len(names) == 2:
                    # two characters listed without brackets: probably the pairing, but not certain
                    info['relationships'] = ['/'.join(names)]
                    info['relationships_certain'] = False

    # --- Wattpad (and others): what the OPF file carries
    m = re.search(r'(?is)<meta\b[^>]*name="tags"[^>]*content="([^"]*)"', opf)
    if m:
        info['keywords'] = [x.strip() for x in html.unescape(m.group(1)).split(',') if x.strip()]
    if info['rating'] is None and re.search(r'(?is)<meta\b[^>]*name="mature"[^>]*content="1"', opf):
        info['rating'] = 'Mature'
    if info['year'] is None and info['source'] != 'ao3':
        # (for AO3 the date in the OPF file is the download date: not to be trusted)
        m = re.search(r'(?is)<dc:date\b[^>]*>\s*(\d{4})', opf)
        if m:
            info['year'] = int(m.group(1))
    return info


def _read_chapters(info, preface, text, first_pages):
    '''Fills info's 'chapters', 'chapters_planned' and 'complete'.'''
    status = re.search(r'(?i)Status:\s*(complete|ongoing|in[ -]?progress|incomplete|abandoned|(?:on )?hiatus)', text)
    if status:
        info['complete'] = status.group(1).lower() == 'complete'  # also matches "Completed"
    m = re.search(r'Chapters(?: count)?:\s*(\d+)(?:\s*/\s*(\d+|\?))?', text)
    if m:
        info['chapters'] = int(m.group(1)) or None
        planned = m.group(2)
        info['chapters_planned'] = int(planned) if (planned or '').isdigit() else None
        if planned and info['chapters']:
            # AO3's "published / planned" says more than any status line
            info['complete'] = planned != '?' and info['chapters'] >= int(planned)
        return
    # "Content: Chapter 1 to 46 of 46 chapters"
    m = re.search(r'Content:\s*Chapters? \d+ to \d+ of (\d+) chapters', text)
    if m:
        info['chapters'] = int(m.group(1)) or None
    # FicHub leaves the "Chapters:" line out of single-chapter stories
    elif 'fichub.net' in preface and info['words']:
        info['chapters'] = 1
    # FLAG: no count, but a numbered table of contents ("1. Part One", "2. Part Two"...)
    elif 'created by FLAG' in text:
        count = 0
        for page in first_pages:
            for link in re.findall(r'(?is)<a\b[^>]*>(.*?)</a>', page):
                if re.match(r'\s*%d\.\s' % (count + 1), _text(link)):
                    count += 1
        info['chapters'] = count or None


def read_ao3_html(path):
    '''Metadata of an AO3 "HTML" download, to build the same book as AO3's own EPUB download.
    Returns None if the file is not an AO3 download. Otherwise a dict: title, authors, summary
    (HTML), tags (in the order of AO3's EPUBs), language, series, series_index, url, published
    ('YYYY-MM-DD').'''
    with open(path, 'rb') as f:
        markup = f.read().decode('utf-8', 'replace')
    start = markup.find('<div id="preface"')
    if start < 0 or 'archiveofourown.org/works' not in markup[start:start + 3000]:
        return None
    end = markup.find('<div id="chapters"', start)
    preface = markup[start:end if end > 0 else start + 200000]

    fields = {}
    for dt, dd in re.findall(r'(?is)<dt\b[^>]*>(.*?)</dt>\s*<dd\b[^>]*>(.*?)</dd>', preface):
        key = _text(dt).strip().rstrip(':').lower()
        links = [_text(a).strip() for a in re.findall(r'(?is)<a\b[^>]*>(.*?)</a>', dd)]
        fields[key] = ([x for x in links if x], ' '.join(_text(dd).split()), dd)

    def values(*keys):
        return next((fields[k][0] for k in keys if k in fields), [])

    m = re.search(r'(?is)<h1\b[^>]*>(.*?)</h1>', preface)
    title = ' '.join(_text(m.group(1)).split()) if m else ''
    if not title:
        m = re.search(r'(?is)<p class="message">\s*<b>(.*?)</b>', preface)
        title = ' '.join(_text(m.group(1)).split()) if m else os.path.splitext(os.path.basename(path))[0]
    m = re.search(r'(?is)<div class="byline">(.*?)</div>', preface)
    byline = m.group(1) if m else ''
    authors = [_text(a).strip() for a in re.findall(r'(?is)<a\b[^>]*rel="author"[^>]*>(.*?)</a>', byline)]
    if not authors:
        name = re.sub(r'^\s*by\s+', '', ' '.join(_text(byline).split()))
        authors = [name or 'Anonymous']
    m = re.search(r'(?is)<p>\s*Summary\s*</p>\s*<blockquote\b[^>]*>(.*?)</blockquote>', preface)
    summary = m.group(1).strip() if m else ''
    m = re.search(r'https://archiveofourown\.org/works/\d+', preface)
    url = m.group(0) if m else ''
    m = re.search(r'Published:\s*(\d{4}-\d{2}-\d{2})', fields.get('stats', ([], '', ''))[1])
    published = m.group(1) if m else ''
    series, series_index = '', None
    if 'series' in fields:
        m = re.search(r'(?is)Part\s+(\d+)\s+of\s*<a\b[^>]*>(.*?)</a>', fields['series'][2])
        if m:
            series, series_index = _text(m.group(2)).strip(), int(m.group(1))

    tags = ['Fanworks']
    for keys in (('rating',), ('archive warning', 'archive warnings'), ('category', 'categories'), ('fandom', 'fandoms'),
                 ('relationship', 'relationships'), ('character', 'characters'), ('additional tags', 'additional tag')):
        for tag in values(*keys):
            if tag not in tags:
                tags.append(tag)
    return {'title': title, 'authors': authors, 'summary': summary, 'tags': tags,
            'language': fields.get('language', ([], '', ''))[1], 'series': series, 'series_index': series_index,
            'url': url, 'published': published}


def count_words(path):
    '''Approximate word count of the whole book (when the site does not give it).'''
    total = 0
    with zipfile.ZipFile(path) as z:
        opf_name, opf = _opf(z)
        for p in _pages(z, opf_name, opf):
            total += len(re.findall(r"[^\W_]+(?:['’-][^\W_]+)*", _text(_read(z, p))))
    return total


# ---------------------------------------------------------------- ships

def _name(s):
    s = re.sub(r'\([^)]*\)', ' ', s.lower())
    return ' '.join(s.split())


def parse_ships(text):
    '''Configuration text -> [(label, [variants of character 1, variants of character 2, ...])].'''
    ships = []
    for line in (text or '').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        label, _, members = line.partition('=')
        members = [{_name(v) for v in m.split('|') if _name(v)} for m in members.split('/')]
        members = [m for m in members if m]
        if label.strip() and len(members) >= 2:
            ships.append((label.strip(), members))
    return ships


def _same_name(a, b):
    '''Equal names, accepting fanfiction.net's short form ("hermione g.").'''
    if a == b:
        return True
    for x, y in ((a, b), (b, a)):
        m = re.match(r'^(.+) (\w)\.$', x)
        if m and y.startswith(m.group(1) + ' ') and y.split()[-1].startswith(m.group(2)):
            return True
    return False


def _matches(members, relationship):
    '''Does the (romantic) relationship "A/B" bring together exactly the ship's characters?'''
    if '/' not in relationship:
        return False
    parts = [{_name(v) for v in p.split('|') if _name(v)} for p in relationship.split('/')]
    if len(parts) != len(members) or len(parts) > 5:
        return False
    return any(all(any(_same_name(x, y) for x in m for y in p) for m, p in zip(members, order))
               for order in permutations(parts))


def find_ships(relationships, keywords, ships):
    '''Labels of the known ships present in the fic: the ones with the most characters first
    (a trio wins over the pairs it contains), then in priority order.'''
    keys = {k.lower() for k in keywords}
    found = [(label, members) for label, members in ships
             if label.lower() in keys or any(_matches(members, r) for r in relationships)]
    found.sort(key=lambda x: -len(x[1]))  # stable: priority order is kept among equals
    return [label for label, _ in found]


def _contained(label, top, ships):
    '''Is the ship `label` made only of characters of the ship `top`?'''
    members = dict(ships)
    return all(m in members[top] for m in members[label])


# ---------------------------------------------------------------- working out the tags

def source_from_publisher(publisher):
    p = (publisher or '').lower()
    return next((s for s, patterns in FANFIC_SOURCES.items() if any(x in p for x in patterns)), None)


def missing_publisher(publisher, book_type, default):
    '''Publisher to give to the book, or '' to leave it alone. Only a "Book" without any
    publisher gets the default one.'''
    if book_type != TYPE_BOOK or (publisher or '').strip():
        return ''
    return (default or '').strip()


def length_tag(words, chapters, chapters_planned, prefs):
    if chapters == 1 and chapters_planned in (None, 1):
        return prefs['oneshot_tag']
    if not words:
        return ''
    if words <= prefs['short_max']:
        return LENGTH_SHORT
    return LENGTH_LONG if words <= prefs['long_max'] else LENGTH_HUGE


def era_tag(year):
    if not year:
        return ''
    return ERAS[0] if year < 2010 else ERAS[1] if year < 2015 else ERAS[2] if year < 2020 else ERAS[3]


def compute_tags(info, existing, prefs):
    '''Tags proposed for one book.
    info: result of read_epub (or None if the book has no readable EPUB).
    existing: {'publisher', 'tags', 'year', 'words'} as Calibre already knows them.
    Returns one tag per family ('' = none), plus 'doubts' (families to check) and
    'notes' (explanations shown in the preview, in French like the rest of the interface).'''
    info = info or empty_info()
    tags = list(existing.get('tags') or [])
    tags_lower = {t.lower() for t in tags}
    r = {'doubts': set(), 'notes': [], 'candidates': [], 'words_exact': False, 'chapters': None, 'complete': None}

    source = info['source'] or source_from_publisher(existing.get('publisher'))
    r['source'] = source
    r['type'] = TYPE_FANFIC if source else TYPE_BOOK
    if not source:
        # a book: only "Book" is proposed
        r.update(ship='', rating='', length='', era='', words=None, year=None, relationships=[])
        return r

    # ship
    relationships = info['relationships'] or [t for t in tags if '/' in t]
    r['relationships'] = relationships
    ships = parse_ships(prefs['ships'])
    candidates = find_ships(relationships, list(info['keywords']) + tags, ships)
    r['candidates'] = candidates
    r['ship'] = candidates[0] if candidates else ''
    if not candidates:
        r['doubts'].add('ship')
        r['notes'].append('ship inconnu')
    elif any(not _contained(c, candidates[0], ships) for c in candidates[1:]):
        # (the pairs inside a trio are not a real ambiguity: the trio is the ship)
        r['doubts'].add('ship')
        r['notes'].append('plusieurs ships : ' + ', '.join(candidates))
    elif not info['relationships_certain']:
        r['doubts'].add('ship')
        r['notes'].append('ship déduit des personnages')

    # rating
    rating = SITE_RATINGS.get((info['rating'] or '').strip().lower(), '')
    if not rating:
        rating = next((x for x in RATINGS if x.lower() in tags_lower), '') or \
            next((SITE_RATINGS[t] for t in ('explicit', 'mature', 'teen and up audiences', 'general audiences') if t in tags_lower), '')
    if not rating and source == 'wattpad':
        # Wattpad only flags mature stories: without the flag, the story is general
        rating = 'Rated G'
    r['rating'] = rating
    if not rating:
        r['doubts'].add('rating')
        r['notes'].append('rating inconnu')

    r['chapters'], r['complete'] = info['chapters'], info['complete']

    # length
    words = info['words']
    r['words_exact'] = bool(words)
    if not words:
        words = existing.get('words') or None
    r['words'] = words
    r['length'] = length_tag(words, info['chapters'], info['chapters_planned'], prefs)
    if not r['length']:
        r['doubts'].add('length')
        r['notes'].append('nombre de mots inconnu')
    elif not r['words_exact'] and r['length'] != prefs['oneshot_tag']:
        r['doubts'].add('length')
        r['notes'].append('nombre de mots estimé')

    # era
    year = info['year']
    if not year and source != 'ao3' and existing.get('year'):
        # Calibre's publication date: reliable except for AO3, where it is the download date
        year = existing['year']
        r['doubts'].add('era')
        r['notes'].append('année prise dans Calibre')
    r['year'] = year
    r['era'] = era_tag(year)
    # an era tag already on the book that is OLDER than the site's date is kept: the site only
    # knows when the fic was posted there, the reader may know it is a repost of an older one
    kept = [e for e in ERAS if e.lower() in tags_lower]
    if r['era'] and len(kept) == 1 and ERAS.index(kept[0]) < ERAS.index(r['era']):
        r['era'] = kept[0]
        r['notes'].append('époque plus ancienne conservée')
    if not r['era']:
        r['doubts'].add('era')
        r['notes'].append('année de publication inconnue')
    return r


# ---------------------------------------------------------------- custom columns

def is_new(value, current):
    '''Is this value to be written in a column? Never an unknown one (an empty column means
    "unknown"), and not one that is already there.'''
    return value is not None and value != current


def merge_tags(existing, chosen, prefs):
    '''Final tags of the book: the existing ones, plus the chosen ones.
    chosen: {'type', 'ship', 'rating', 'length', 'era'} ('' = add nothing).
    Within a family (type, rating, length, era) the chosen tag replaces the plugin's previous
    one; the site's own tags (Explicit, Mature...) are never removed.'''
    families = {
        'type': TYPES, 'rating': RATINGS, 'era': ERAS,
        'length': [prefs['oneshot_tag'], LENGTH_SHORT, LENGTH_LONG, LENGTH_HUGE],
    }
    to_remove = set()
    for family, labels in families.items():
        if chosen.get(family):
            to_remove |= {x.lower() for x in labels if x.lower() != chosen[family].lower()}
    result = [t for t in existing if t.lower() not in to_remove]
    present = {t.lower() for t in result}
    for family in FAMILIES:
        tag = (chosen.get(family) or '').strip()
        if tag and tag.lower() not in present:
            result.append(tag)
            present.add(tag.lower())
    return result
