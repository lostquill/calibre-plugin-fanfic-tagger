#!/usr/bin/env python
# Word count of a book's text, by the method of the "Count Pages" plugin (Grant Drake, GPL v3)
# with its ICU option, so that the counts are the same: the body text of each file of the spine,
# counted by Calibre's ICU word breaker in the book's language. Needs Calibre.


def _body_text(raw):
    from calibre.ebooks.BeautifulSoup import BeautifulSoup
    from calibre.ebooks.chardet import xml_to_unicode
    soup = BeautifulSoup(xml_to_unicode(raw, strip_encoding_pats=True, resolve_entities=True)[0])
    if soup.body is None:
        return ''
    return ' '.join(s.strip() for s in soup.body.strings).strip()


def count_words(path, languages=()):
    '''(number of words of the EPUB at path, language used, True if it is the interface's language
    for want of one in Calibre or in the file). languages: the book's languages in Calibre.'''
    from calibre.ebooks.oeb.iterator.book import EbookIterator
    from calibre.spell.break_iterator import count_words as icu_count
    from calibre.utils.localization import get_lang
    iterator = EbookIterator(path)
    iterator.__enter__(only_input_plugin=True, run_char_count=True, read_anchor_map=False)
    try:
        parts = []
        for name in iterator.spine:
            with open(name, 'rb') as f:
                parts.append(_body_text(f.read().decode('utf-8', 'replace')))
        epub_language = iterator.opf.language
    finally:
        iterator.__exit__()
    text = ' '.join(parts)
    # the book's language in Calibre first, then the file's, then the interface's
    lang = next((x for x in list(languages or ()) + [epub_language] if x and x.lower() not in ('und', 'zxx')), None)
    by_default = lang is None
    if by_default:
        lang = get_lang()
    return icu_count(text, lang), lang, by_default
