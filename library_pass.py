#!/usr/bin/env python
# "Apply the rules to the whole library": what would change, worked out without writing anything.
# Pure Python, imports nothing from Calibre (tests/test_rules.py), so the same plan can be previewed
# on a copy of the library outside Calibre.

import collections

if __name__.startswith('calibre_plugins.'):
    from calibre_plugins.fanfic_tagger import core
    from calibre_plugins.fanfic_tagger.rules import SIMILAR_KEPT_DEFAULT, Similar, is_relation
else:  # outside the plugin (tests, preview on a copy of the library)
    import core
    from rules import SIMILAR_KEPT_DEFAULT, Similar, is_relation


def _core():
    return core


def category_renames(categories, applied, wanted, earlier=None):
    '''[(old name, new name)]: the categories whose name changed in the settings, still under their
    former name in Calibre (applied), or under an earlier default name of their role (earlier: {role:
    [names]}). When the category of the new name exists too, the old one is merged into it.'''
    renames, taken = [], set(wanted.values())
    for role, new in wanted.items():
        olds = [applied.get(role)] + list((earlier or {}).get(role, ()))
        for old in dict.fromkeys(o for o in olds if o):
            if old != new and old in categories and old not in taken:
                renames.append((old, new))
    return renames


def merge_renamed(categories, renames):
    '''{name: [tags]} with the renamed categories under their new name, merged into it if it exists.'''
    renamed, result = dict(renames), {}
    for cat, tags in categories.items():
        new = renamed.get(cat, cat)
        seen = {t.lower() for t in result.get(new, [])}
        result[new] = result.get(new, []) + [t for t in tags if t.lower() not in seen]
    return result


def file_tags(categories, all_tags, changes, rules, names, guess=None):
    '''Categories after the pass. categories: {name: [tags]}; all_tags: every tag of the library
    after the pass; changes: [(old, new, kind)]; guess: tag -> proposed category or None
    (core.CategoryGuesser.guess). Returns ({name: [tags]}, [(tag, from or '', to or '')]).
    - the reference form goes where its variant was, when it is in no category yet;
    - a cited or past tag goes to its own category, out of the characters' and relations' ones;
    - a replaced tag that no book carries any more leaves its categories.'''
    cats = {c: list(tags) for c, tags in categories.items()}
    lower = {c: {t.lower() for t in tags} for c, tags in cats.items()}
    moves = []

    def where(tag):
        return [c for c in cats if tag.lower() in lower[c]]

    def add(cat, tag):
        cats.setdefault(cat, [])
        lower.setdefault(cat, set())
        if tag.lower() not in lower[cat]:
            cats[cat].append(tag)
            lower[cat].add(tag.lower())

    def remove(cat, tag):
        cats[cat] = [t for t in cats[cat] if t.lower() != tag.lower()]
        lower[cat].discard(tag.lower())

    # a change of case only: the category entries follow the new spelling
    recased = {old.lower(): new for old, new, _ in changes if old.lower() == new.lower() and old != new}
    for cat in cats:
        cats[cat] = [recased.get(t.lower(), t) for t in cats[cat]]
    present = {t.lower() for t in all_tags}
    ao3, relations = names.get('ao3'), names['relations']
    for old, new, kind in changes:
        if not new or rules.role(new) or where(new):
            continue
        for cat in where(old):
            # freed of its " - Freeform", a tag leaves AO3's technical tags: a relation for the
            # relations, another for the category it is guessed to belong to (AO3 failing a guess)
            if cat == ao3 and is_relation(rules, new):
                cat = relations
            elif cat == ao3 and guess is not None:
                cat = guess(new) or ao3
            add(cat, new)
            moves.append((new, '', cat))
    # the categories a cited, past or friendly relation leaves for its own (one misfiled among the
    # characterisations too: "Hermione Granger & Luna Lovegood")
    leave = (names['characters'], names['relations'], names['mentioned'], names['past'], names['friendship'],
             names['traits'])
    for tag in sorted(all_tags, key=str.lower):
        role = rules.role(tag)
        if not role:
            continue
        target = names[role]
        before = [c for c in where(tag) if c in leave and c != target]
        if target not in where(tag):
            add(target, tag)
            moves.append((tag, ', '.join(before), target))
        for cat in before:
            remove(cat, tag)
            if not any(m[0] == tag and m[2] == target for m in moves):
                moves.append((tag, cat, ''))
    replaced = {old.lower() for old, new, _ in changes if old.lower() != new.lower()}
    for cat in list(cats):
        for tag in list(cats[cat]):
            if tag.lower() in replaced and tag.lower() not in present:
                remove(cat, tag)
    return cats, moves


def author_notes(categories, all_tags, names, rules=None, kept=()):
    '''Tags filed elsewhere than in the authors' notes that are authors' notes: ([(tag, [categories])]
    to propose, [(tag, [categories])] to point out without proposing). Nothing is moved here: the
    user ticks what goes. A note in the warnings', safe space's or spice's category may describe the
    content in a chatty tone: it is only pointed out, as are the chatty tags of the characters',
    relations' and tropes' categories that are not surely notes. kept: the tags the user chose to
    leave where they are, never proposed again.'''
    kept = {t.lower() for t in kept}
    core = _core()
    notes = names[core.CAT_NOTES]
    keep = {names[core.CAT_WARNINGS], names[core.CAT_SAFE], names[core.CAT_SPICE]}
    odd = {names[core.CAT_CHARACTERS], names[core.CAT_RELATIONS], names[core.CAT_TROPE], names[core.CAT_PAST],
           names[core.CAT_MENTIONED], names[core.CAT_FRIENDSHIP]}
    present = {t.lower() for t in all_tags}
    where = collections.defaultdict(list)
    for cat, tags in categories.items():
        for t in tags:
            if t.lower() in present:
                where[t].append(cat)
    proposed, doubtful = [], []
    for tag, cats in sorted(where.items(), key=lambda x: x[0].lower()):
        # (a cited or past tag keeps its form and its category, whatever its tone)
        if notes in cats or tag.lower() in kept or (rules is not None and rules.role(tag)):
            continue
        # (a promise about the ending filed with the endings stays there: "I Swear It's a HEA")
        if names[core.CAT_ENDING] in cats and (core._ENDING.search(tag) or core._ENDING_PROMISE.search(tag)):
            continue
        if core.is_author_note(tag):
            (doubtful if keep & set(cats) else proposed).append((tag, cats))
        elif core.is_author_comment(tag) and odd & set(cats):
            doubtful.append((tag, cats))
    return proposed, doubtful


def move_tags(categories, targets):
    '''The categories with each tag moved to its category, out of all the others.
    targets: {tag: category, or '' for none}.'''
    lower = {t.lower() for t in targets}
    cats = {c: [t for t in ts if t.lower() not in lower] for c, ts in categories.items()}
    for tag, target in targets.items():
        if target and tag.lower() not in {t.lower() for t in cats.get(target, [])}:
            cats.setdefault(target, []).append(tag)
    return cats


def move_to_notes(categories, tags, names):
    '''The categories with these tags moved to the authors' notes.'''
    return move_tags(categories, {t: names[_core().CAT_NOTES] for t in tags})


def alias_lines(renames):
    '''Lines of the alias table for the renames chosen in the preview: "new = old" (an old name
    holding "|" or "=" between double quotes).'''
    def quoted(t):
        return f'"{t}"' if any(c in t for c in '|=') else t
    return [f'{quoted(new)} = {quoted(old)}' for old, new in renames.items()]


def file_unranged(cats, all_tags, rules, names, guess, refused=(), assigned=None):
    '''Proposals for the tags in no category, and for the tags filed by mistake in a category of
    the rules (a sentence in the friendships'): (new categories, [(tag, from or '', to)]).
    guess: tag -> category or None; refused: tags left in no category on purpose.'''
    core = _core()
    cats = {c: list(t) for c, t in cats.items()}
    moves = []
    if guess is None:
        return cats, moves
    refused = {t.lower() for t in refused}
    ranged = {t.lower() for ts in cats.values() for t in ts}
    for tag in sorted(all_tags, key=str.lower):
        if tag.lower() in ranged or tag.lower() in refused:
            continue
        target = guess(tag)
        if target:
            cats.setdefault(target, []).append(tag)
            moves.append((tag, '', target))
    for role in (core.CAT_MENTIONED, core.CAT_PAST, core.CAT_FRIENDSHIP):
        cat = names[role]
        for tag in list(cats.get(cat, [])):
            if rules.role(tag) == role:
                continue
            target = guess(tag, exclude=cat)
            if target and target != cat:
                cats[cat] = [t for t in cats[cat] if t != tag]
                if tag.lower() not in {t.lower() for t in cats.get(target, [])}:
                    cats.setdefault(target, []).append(tag)
                moves.append((tag, cat, target))
    # a tag whose words decide its role, whatever category it was filed in: how the fic came to be
    # (a fest, a prompt, an artist's credit), the narrative voice, what the text is (a character study)
    notes = names[core.CAT_NOTES]
    for cat in list(cats):
        for tag in list(cats[cat]):
            role = core.decisive_role(tag)
            target = names.get(role) if role else None
            # (an author's note that only mentions a narrator stays a note; a fest does not)
            if not target or target == cat or (cat == notes and role != core.CAT_CREDITS):
                continue
            cats[cat] = [t for t in cats[cat] if t != tag]
            if tag.lower() not in {t.lower() for t in cats.get(target, [])}:
                cats.setdefault(target, []).append(tag)
            moves.append((tag, cat, target))
    # a sentence about a character filed with the authors' notes, that does not speak to the reader: a characterization
    traits = names[core.CAT_TRAITS]
    for tag in list(cats.get(notes, [])):
        if rules.character_sentence(tag):
            cats[notes] = [t for t in cats[notes] if t != tag]
            if tag.lower() not in {t.lower() for t in cats.get(traits, [])}:
                cats.setdefault(traits, []).append(tag)
            moves.append((tag, notes, traits))
    # a category decided for the tag itself (the settings' table): it wins over where the tag is
    for role_tag, role in (assigned or {}).items():
        target = names.get(role)
        if not target:
            continue
        for cat in list(cats):
            for tag in [t for t in cats[cat] if t.lower() == role_tag.lower()]:
                if cat == target:
                    continue
                cats[cat] = [t for t in cats[cat] if t != tag]
                if tag.lower() not in {t.lower() for t in cats.get(target, [])}:
                    cats.setdefault(target, []).append(tag)
                moves.append((tag, cat, target))
    # a place of the wizarding world is a setting ("Ministry of Magic", "St Mungo's Hospital")
    lore, setting = names[core.CAT_MAGIC], names[core.CAT_SETTING]
    for tag in list(cats.get(lore, [])):
        if guess(tag, exclude=lore) == setting:
            cats[lore] = [t for t in cats[lore] if t != tag]
            if tag.lower() not in {t.lower() for t in cats.get(setting, [])}:
                cats.setdefault(setting, []).append(tag)
            moves.append((tag, lore, setting))
    # a relation that is over, said in other words ("Divorced A & B", "Former A/B"): with the past ones
    relations, past = names[core.CAT_RELATIONS], names[core.CAT_PAST]
    for tag in list(cats.get(relations, [])):
        if guess(tag, exclude=relations) == past:
            cats[relations] = [t for t in cats[relations] if t != tag]
            if tag.lower() not in {t.lower() for t in cats.get(past, [])}:
                cats.setdefault(past, []).append(tag)
            moves.append((tag, relations, past))
    return cats, moves


# a rare tag (on so many books at most) close to a more used one is offered for a merge
SIMILAR_RARE = 2


def similar_tags(usage, rules, candidates=None, kept=(), more_used=False):
    '''[(tag, its books, [(close tag, its books, why)])] for the tags of candidates (all of usage by
    default) that look like another tag of usage: the same written otherwise, a form of an AO3 tag,
    a typo. usage: {tag: number of books}; kept: tags kept as they are on purpose (never offered
    again); more_used: only offer a tag more used than the one it would replace.'''
    kept = {t.lower() for t in list(kept) + list(SIMILAR_KEPT_DEFAULT)}
    sim = Similar(usage, rules)
    result = []
    for tag in sorted(candidates if candidates is not None else usage, key=str.lower):
        if tag.lower() in kept:
            continue
        n = candidates[tag] if isinstance(candidates, dict) else usage.get(tag, 0)
        close = [(o, usage[o], why) for o, why in sim.find(tag) if not more_used or usage[o] > n]
        if close:
            result.append((tag, n, close))
    return result


def chained(moves):
    '''[(tag, from, to)] with a tag moved twice (A -> B, then B -> C) moved once (A -> C).'''
    result, at = [], {}
    for tag, src, dst in moves:
        i = at.get(tag.lower())
        if i is not None and result[i][2] == src:
            result[i] = (tag, result[i][1], dst)
        else:
            at[tag.lower()] = len(result)
            result.append((tag, src, dst))
    return [m for m in result if m[1] != m[2]]


def plan(books, categories, rules, names, applied, prefs, counted=None, skip=(), guess=None, kept_notes=(),
         refused=(), similar_kept=(), assigned=None, merges_ahead=None, urls=None, author_aliases=None, sorts=None):
    '''What the pass would do. books: [{'id', 'title', 'authors', 'tags', 'words', 'chapters'}] (every
    book of the library); categories: {name: [tags]}; names: {role: wanted name}; applied: {role:
    name in Calibre}; counted: {book id: (words, language, by default)} for the books without words.
    skip: ids of the books left as they are (unticked in the preview); guess: see file_tags;
    kept_notes: tags that look like authors' notes, left where they are on purpose; refused: tags left
    in no category on purpose; similar_kept: tags kept as they are though close to another; urls: {book
    id: (address, site) or (None, None)} for the books without a "url" identifier, read in their file;
    author_aliases: {variant in lower case: reference} for the authors (a book's 'author_list');
    sorts: {book id: {'sort' or 'author_sort': (as it is, as Calibre would write it)}} (the "Tri par"
    fields Calibre shows in red).
    Returns a dict: 'books' (those with something to write), 'renames', 'categories', 'moves', 'counts'.'''
    core = _core()
    counted = counted or {}
    renames = category_renames(categories, applied, names, getattr(core, 'EARLIER_CATEGORY_NAMES', None))
    categories = merge_renamed(categories, renames)
    if guess and renames:
        # the guesser knows the categories by their names in Calibre: give its answers the new names
        renamed, back, inner = dict(renames), {n: o for o, n in renames}, guess

        def guess(tag, field=None, characters=(), exclude=None):
            found = inner(tag, field, characters, exclude=back.get(exclude, exclude))
            return renamed.get(found, found)
    result, all_tags, all_changes = [], set(), []
    known_authors = {a for b in books for a in b.get('author_list') or ()}
    usage = collections.Counter()
    # a book whose only fandom was a false one ("Dramione - Fandom") gets the library's fandom
    universe = {t.lower() for t in categories.get(names.get(core.CAT_UNIVERSE), [])}
    fandom = prefs.get('default_fandom', core.DEFAULT_FANDOM)
    counts = collections.Counter()
    skip = set(skip)
    for book in books:
        if book['id'] in skip:
            all_tags.update(book['tags'])
            usage.update(book['tags'])
            continue
        tags, changes = rules.normalize_tags(book['tags'])
        words, words_new, note = book.get('words'), None, ''
        if not words and book['id'] in counted:
            words, lang, by_default = counted[book['id']]
            words_new = words
            note = f'compté avec la langue par défaut ({lang})' if by_default else ''
        length = None
        lengths = {t.lower() for t in core.LENGTHS}
        has_length = [t for t in tags if t.lower() in lengths]
        if core.TYPE_BOOK.lower() in {t.lower() for t in tags}:
            wanted = core.book_length_tag(words, prefs)
            if wanted and [wanted] != has_length:
                length = (', '.join(has_length), wanted)
        elif words_new and not has_length and core.TYPE_FANFIC.lower() in {t.lower() for t in tags}:
            wanted = core.length_tag(words, book.get('chapters'), None, prefs)
            if wanted:
                length = ('', wanted)
        if length:
            tags = [t for t in tags if t.lower() not in lengths] + [length[1]]
        lost = [old for old, new, _ in changes if old.lower() in universe and (new or '').lower() not in universe]
        if lost and fandom and not any(t.lower() in universe for t in tags):
            tags = tags + [fandom]
            changes = changes + [(', '.join(lost), fandom, 'fandom')]
        all_tags.update(tags)
        usage.update(tags)
        all_changes.extend(changes)
        # the address of the work, for a fanfic without one (a published book's shop is not a source)
        url_new, site = (urls or {}).get(book['id'], (None, None))
        if book['id'] in (urls or {}) and core.TYPE_BOOK.lower() not in {t.lower() for t in tags}:
            counts['url_site:' + site if url_new else 'url_none'] += 1
        else:
            url_new = None
        # the authors: co-authors stuck in one name split, names written otherwise merged
        book_type = core.TYPE_BOOK if core.TYPE_BOOK.lower() in {t.lower() for t in tags} else None
        authors_new, author_changes = core.fix_authors(book.get('author_list') or [], book_type, author_aliases,
                                                       known_authors)
        if not author_changes:
            authors_new = None
        # the sort fields that differ from what Calibre would write (new authors: Calibre writes theirs)
        sort_new = {f: v for f, v in ((sorts or {}).get(book['id']) or {}).items()
                    if not (authors_new and f == 'author_sort')}
        if changes or words_new or length or url_new or authors_new or sort_new:
            for _, _, kind in changes:
                counts[kind] += 1
            counts['words'] += bool(words_new)
            counts['length'] += bool(length)
            counts['default_language'] += bool(note)
            counts['url'] += bool(url_new)
            counts['authors'] += bool(authors_new)
            counts['sorts'] += bool(sort_new)
            result.append(dict(book, after=tags, changes=changes, words_new=words_new, length=length, note=note,
                               url_new=url_new, authors_new=authors_new, author_changes=author_changes,
                               sort_new=sort_new))
    cats, moves = file_tags(categories, all_tags, all_changes, rules, names, guess)
    notes, notes_doubtful = author_notes(cats, all_tags, names, rules, kept_notes)
    noted = {t.lower() for t, _ in notes + notes_doubtful}
    cats, proposed = file_unranged(cats, [t for t in all_tags if t.lower() not in noted], rules, names, guess, refused,
                                   assigned)
    # (a tag moved twice in the pass, A -> B -> C, is one move A -> C; one back where it was is none)
    moves = chained(moves + proposed)
    # (the tags that had no category; the others are moves)
    renamed = {new.lower() for _, new, _ in all_changes if new}
    counts['proposed'] = sum(1 for tag, source, _ in moves if not source and tag.lower() not in renamed)
    counts['books'] = len(result)
    counts['replaced'] = sum(len(b['changes']) for b in result)
    created = [c for c in cats if c not in categories]
    # the rare tags close to a more used one (a typo, another spelling, come with a book added outside the plugin)
    rare = {t: n for t, n in usage.items() if n <= SIMILAR_RARE}
    similar = similar_tags(usage, rules, rare, similar_kept, more_used=True)
    # merges decided ahead ({variant: tag to keep}, from a review of the whole library): offered with the
    # merge already chosen (a fourth element True), to be undone one by one in the preview
    kept_low = {t.lower() for t in list(similar_kept) + list(SIMILAR_KEPT_DEFAULT)}
    present = {t.lower(): t for t in usage}
    listed = {s[0].lower() for s in similar}
    for variant, keep in sorted((merges_ahead or {}).items(), key=lambda x: x[1].lower()):
        v, k = present.get(variant.lower()), present.get(keep.lower())
        if v and k and v != k and v.lower() not in kept_low and v.lower() not in listed:
            similar.append((v, usage[v], [(k, usage[k], 'même sens (relecture de la bibliothèque)')], True))
            listed.add(v.lower())
    return {'books': result, 'renames': renames, 'categories': cats, 'categories_before': categories,
            'created': created, 'moves': moves, 'counts': counts, 'names': names, 'author_notes': notes,
            'author_notes_doubtful': notes_doubtful, 'similar': similar}
