#!/usr/bin/env python
# Spelling rules for tags: a variant of a tag is replaced by its reference form, nothing else.
# Pure Python, imports nothing from Calibre (tests/test_rules.py).
#
# What a rule may rewrite (decision 013 of calibre-library): the spelling of one and the same tag.
# The alias table ("Reference = variant | variant"), the mentions ("Ron Weasley(mentioned)" ->
# "Ron Weasley (mentioned)"), the past relationships ("Past A/B" -> "A/B (past)"), the site's and
# fandom's precisions on a character ("Crookshanks (Harry Potter)", "Kreacher - Character") and a
# qualifier before a first name ("Soft Draco" -> "Soft Draco Malfoy"). A "/" never becomes a "&".

import re

# Line order does not matter. "|" separates the variants; a variant between double quotes is taken
# as it is, for the tags that contain a "|" themselves.
DEFAULT_ALIASES = '''\
# Personnages
Draco Malfoy = Draco M. | Draco | drago | Drago Malefoy | dragomalefoy | malefoy | dracomalfoy | malfoy
Hermione Granger = Hermione G. | Hermione | hermionegranger
Ron Weasley = ronweasley | Ronald Weasley | Ron
Astoria Greengrass = astoriagreengrass | Astoria Malfoy
Narcissa Black Malfoy = Narcissa Malfoy | Narcissa Black/Malfoy
Bellatrix Black Lestrange = Bellatrix Lestrange | Bellatrix Black/Lestrange
Andromeda Black Tonks = Andromeda Tonks
Theodore Nott = Theo Nott
Mrs Granger = Mrs Granger (Harry Potter) | Mrs. Granger | Hermione Granger's Mother
Mr Granger = Mr Granger (Harry Potter) | Hermione Granger's Father
Madam Rosmerta = Madam Rosmerta (Harry Potter)
The Bloody Baron = The Bloody Baron (Harry Potter)
Tracey Davis = Tracey Davis (Harry Potter) | Tracey Davies | Tracy Davis
Lee Jordan = Lee Jordan (Harry Potter)
OC - minor character = OC- minor character
Pansy Parkinson = Pansy
Severus Snape = Snape | Sevarus Snape
Minerva McGonagall = McGonagall
Blaise Zabini = Blaze Zabini
Seamus Finnigan = Seamus Finnegan
Cedric Diggory = cedricdiggory
Fred Weasley = fredweasley
Lily Evans Potter = Lily Evans
Rodolphus Lestrange = Rudolphus Lestrange
Barty Crouch Jr. = Bartemius Crouch Jr.
Alastor "Mad-Eye" Moody = Alastor “Mad-Eye” Moody
Winky = "Winky | Crouch Family House-Elf"
Avery Jr. = "Avery Jr. | Severus Snape's Schoolmate"
Mulciber Jr. = "Mulciber Jr. | Severus Snape's Schoolmate"
Cygnus Black III = "Cygnus Black III | Walburga Black's Brother"
Norbert = "Norbert | Norberta (Harry Potter)"
Hogwarts Castle = Hogwarts - Character | Hogwarts Castle - Character
# Personnages qualifiés (le nom toujours en entier)
Soft Draco Malfoy = softdracomalfoy | softdraco
Redeemed Draco Malfoy = redeemed!Draco
Jealous Draco Malfoy = jealous!Draco
Possessive Draco Malfoy = possessive!Draco
Assassin Draco Malfoy = assassin!Draco
Zombie Draco Malfoy = Zombie!Draco
Mildly Toxic Draco Malfoy = MildlyToxic!Draco | mildly toxic draco
Secretly-in-love Draco Malfoy = Secretly In Love Draco
Daddy Draco Malfoy = Daddy draco malfoy | Daddy! Draco Malfoy
Psycho Simp Draco Malfoy = Psycho-Simp Draco Malfoy
Curse Breaker Draco Malfoy = Cursebreaker Draco Malfoy
Post-Azkaban Draco Malfoy = Post Azkaban Draco Malfoy
# Tropes, setting, POV et autres
Slow Burn = slowburn
Post-War = Post War | PostWar
Post-War AU = post-war AU | Post War AU
HEA = H.E.A
Enemies to Lovers = enemiestolovers
Hogwarts Eighth Year = Hogwarts 8th Year | 8th year | eighth year
Hogwarts Seventh Year = Hogwarts 7th Year
Hogwarts Sixth Year = Hogwarts 6th Year
Hogwarts Third Year = Hogwarts 3rd Year
Hogwarts Second Year = Hogwarts 2nd Year
Hogwarts First Year = Hogwarts 1st Year
Original Characters = Original Character(s)
Various Characters = Various Character(s)
Slytherin Students = Slytherin Student(s)
Death Eaters = Deatheaters | Death Eater(s)
Alternate Universe - Canon Divergence = Alternate Universe – Canon Divergence
Canon Divergent = canon-divergent
Non-Canon = non Canon
Canon-Typical Violence = Canon Typical Violence
Voldemort Wins = Voldemort!Wins
Ron Bashing = ronbashing
Dual POV = dual-POV | DualPOV
Falling In Love = fallinginlove
Marriage = marriage!!!
Children = Children!!!
Hope = Hope!
romcom = Rom-com | rom com
romcom vibes = Rom com vibes
Fuckbuddies = fuck buddies
Bedsharing = bed sharing
Soul Bonds = Soulbonds
Heart-to-Heart = hearttoheart
trauma-bonding = Trauma Bonding
Who Dunnit = Whodunnit
Textfic = text fic
Curse Breaking = Cursebreaking
mind healing = Mind-healing
low stakes = Low-stakes
Mafia-inspired = mafia inspired
book store = bookstore
Emotional Roller Coaster = Emotional Rollercoaster
Action/Adventure = Action & Adventure
Dead Dove: Do Not Eat = Dead Dove: Do Not Eat!!!!!!!
Self-Harm = Self Harm
PTSD = PTSD.
Minor Character Deaths = Minor Character Death (s)
no infidelity = No infidelity!
Dub-Con = dub/con | dub-con | dubcon
slight dub con = slight dubcon
Blow Jobs = Blowjobs
Hand Jobs = handjobs
Deepthroating = Deep Throating
Cock Warming = Cockwarming
Fingerfucking = Finger Fucking
Monsterfucking = Monster-fucking
Breathplay = breath play
Knifeplay = Knife Play
Blood Play = Bloodplay
Face-Sitting = facesitting
Hair-pulling = Hair Pulling
Mild Voyeurism = (Mild) Voyeurism
Breastfeeding = breast feeding
slowish burn = Slow-ish burn
Inspired by Fanart = Inspired by fan art
90's Music = 90s music
80s Music = 80's Music
dramione = #Dramione
Sub!Draco Fest 2024 = Sub!DracoFest2024
operation dracok = operationdracok
Draco Malfoy/Reader = Draco Malfoy/ reader
Hermione Granger/Seamus Finnigan = Hermione Granger/SeamusFinnigan
# Notes d'auteur
Don’t copy to another site = Don't copy to another site | Dont copy to another site
Don't Like Don't Read = dont like don’t read
no plot just vibes = No plot - just vibes
Sort Of = Sort-of | sort of??? | Sort of... | (sort of)
kind of = (kind of)
isn't he always? = isn't he always
Because I can = Because I can.
That's My Wife. = THAT'S MY WIFE
Slow burn? Don't know her = Slow burn? Don’t know her
Harry Potter is a Cock Blocker = Harry Potter is a cockblocker
Draco you’re doing amazing sweetie = Draco you're doing amazing sweetie
Inappropriate Use of Draco Malfoy’s Wand = Inappropriate Use of Draco Malfoy's Wand
I wrote this for me but you can read it too = i wrote this for me but you can read it too :)
neither beta read nor brit picked – let chaos reign = Neither Beta Read Nor BritPicked – Let Chaos Reign
reckless overuse of author's favourite tropes = reckless overuse of author’s favourite tropes
'''

# precisions removed from a character's name: "(Harry Potter)" ... and the site's " - Character"
DEFAULT_FANDOM_PRECISIONS = 'Harry Potter\nAddams Family\nBtVS\nWednesday\nHunger Games\nPride and Prejudice\n'
SITE_SUFFIXES = (' - Character', ' - Freeform', ' - Relationship')
RELATIONSHIP = ' - relationship'
# characters whose name alone would be a common word: their precision is kept
# fandoms whose precision is removed from every tag, not only the characters' names ("Occlumency
# (Harry Potter)" -> "Occlumency"): the library's own fandom, where it tells nothing
DEFAULT_FANDOM_EVERYWHERE = 'Harry Potter\n'
DEFAULT_FANDOM_EXCEPTIONS = 'Thing (Addams Family)\nHazard (Harry Potter)\nSavage (Harry Potter)\n'
# AO3 tags written on purpose with a lower-case word: the capitals rule leaves them as they are
DEFAULT_CASE_EXCEPTIONS = 'Dom/sub\n'
# kept in capitals when a qualifier is respelled ("ooc draco" -> "OOC Draco Malfoy")
DEFAULT_ACRONYMS = 'OOC, BAMF, DILF, MILF, BD, AU, OC, OFC, OMC, PTSD, HEA, POV, BDSM, CEO'

# kinds of change, as counted in the report
KIND_ALIAS, KIND_MENTION, KIND_PAST, KIND_PRECISION, KIND_QUALIFIER, KIND_ORDER, KIND_TYPE, KIND_RELATION = (
    'alias', 'mention', 'past', 'precision', 'qualifier', 'order', 'type', 'relation')
KIND_FREEFORM, KIND_CASE, KIND_POV, KIND_REMOVED, KIND_FANDOM = 'freeform', 'case', 'pov', 'removed', 'fandom'
# AO3's mark of a tag that is not one of its own: it adds nothing to what the tag says
FREEFORM = ' - freeform'
KIND_LABELS = {KIND_ALIAS: 'variante remplacée (table d\'alias)', KIND_MENTION: 'mention normalisée',
               KIND_PAST: 'relation passée normalisée', KIND_PRECISION: 'précision de fandom ou de site retirée',
               KIND_QUALIFIER: 'nom complété après un qualificatif', KIND_ORDER: 'ordre des noms d\'une relation',
               KIND_TYPE: 'tag du plugin renommé (type, longueur)', KIND_RELATION: 'noms d\'une relation par la table d\'alias',
               KIND_FREEFORM: 'suffixe « - Freeform » retiré', KIND_CASE: 'majuscule à chaque mot',
               KIND_POV: 'point de vue écrit « POV Nom complet »', KIND_REMOVED: 'tag retiré des livres',
               KIND_FANDOM: 'fandom ajouté à un livre resté sans fandom'}
# what makes a sentence about a character an author's note: the author or the reader in it, the story
# itself, a promise, a wink ("Theo Will Not Die I Promise", "Ron Is Dead to Us", "Arse in This Story")
_READER_ADDRESS = re.compile(
    r"(?i)(\b(i|i'm|i’m|i've|i’ve|i'll|i’ll|i'd|me|my|mine|we|we're|we’re|us|our|you|you're|you’re|you've|your|yours|"
    r"y'all|sweetie|babe|author|honestly|lol|lmao|jk|idk|ok|okay)\b|promise|sorry|don't tell|don’t tell|"
    r"\bin this (fic|story|one|au|universe)\b|\bthis (fic|story)\b|\bhere\b|if you squint|prepare yourself|been warned|"
    r"trust me|trust the|spoiler|\bchapters?\b|\btags?\b|thank the gods|epilogue|come together|in passing|not a thing|"
    r"\bcanon\b|\?|!)")
# the words that make "<name> <two words>" a sentence rather than a longer name ("Crookshanks Is King")
_SENTENCE_VERBS = {'is', 'are', 'was', 'were', 'has', 'have', 'had', 'can', 'will', 'would', 'could', 'does', 'did',
                   'gets', 'knows', 'thinks', 'wants', 'needs', 'likes', 'loves', 'hates', 'takes', 'makes', 'falls',
                   'tries', 'learns', 'rides', 'buys', 'slaps', 'lives', 'dies', 'wins', 'cries', 'cooks', 'bakes', 'reads',
                   'swears', 'flirts', 'pines', 'sulks', 'fights', 'helps', 'judges', 'meddles', 'ships'}
_AU_FORM = re.compile(r'(?i)^(?:au|alternate universe)\s*[-–:]\s*(\S.*)$')
# the point of view of a character, however written: "Draco POV", "Theo's POV", "Draco Malfoy Perspective", "POV Draco"
_POV_AFTER = re.compile(r"(?i)^(.+?)\s+(?:pov|perspective)$")
_POV_BEFORE = re.compile(r'(?i)^pov\s+(.+)$')

_MENTION_SUFFIX = re.compile(r'(?i)^(.*?)[\s\-–:,]*\(?\s*mention(?:ed|s)?\s*\.?\s*\)?\.?$')
_MENTION_PREFIX = re.compile(r'(?i)^(?:mentioned|mentions?(?:\s+of)?)\s*[:\-–]?\s+(.+)$')
# "past", and the words that say the same ("former", "previous", "ex"); "divorced" says more: kept as written
_PAST_PREFIX = re.compile(r'(?i)^(?:past|former|previous|ex-?)\b\s*[:\-–]?\s*(.+)$')
_PAST_SUFFIX = re.compile(r'(?i)^(.+?)[\s\-–,]*\(?\s*(?:past|former|previous)\s*\)?$')
_NAME_LIKE = re.compile(r"[A-Z][\w'’.-]*(?: [A-Z(][\w'’.()-]*){0,4}")
# what may stand before the first name of a relation without being part of it ("Background Ron/Hermione")
_SIDE_QUALIFIER = re.compile(r'(?i)^((?:(?:background|minor|implied|brief|slight|eventual|side|very)\s+|pre-)+)(.+)$')
_GENERIC_SIDES = {'reader', 'you', 'oc', 'ofc', 'omc', 'other', 'others', 'everyone'}
# words that make a qualifier something else than a description of the character
_NOT_QUALIFIER = re.compile(r'(?i)^(mention\w*|past|pov|minor|background|implied|former|team|portrait)\b')
# words that make a tag a sentence rather than "qualifier + character" ("Draco saves Hermione")
_SENTENCE_WORDS = {
    'and', 'or', 'not', 'no', 'me', 'my', 'you', 'your', 'yourself', 'i', 'he', 'she', "he's", 'he’s', "she's",
    'she’s', 'it', 'is', 'are', 'was', 'be', 'does', 'do', 'so', 'to', 'for', 'of', 'by', 'with', 'over', 'at',
    'in', 'on', 'the', 'a', 'an', 'also', 'just', "that's", 'that’s', 'everyone', 'everybody', 'loves', 'love',
    'wants', 'saves', 'chooses', 'spoils', 'pursues', 'teasing', 'hints', 'becomes', 'get', 'mess', 'protect',
    'who', 'when', 'if', 'but', 'very much', 'about', 'like', 'save', 'hug', 'lets', "let's", 'let’s', 'except',
    'goodbye', "don't", 'don’t', 'touch', 'did', 'warn', 'adopt', 'adopts', 'meets', 'kills', 'hates', 'hate'}
# first words of character references that are no names ("Hogwarts Castle", "Mr Granger")
_NOT_NAMES = {'hogwarts', 'the', 'mr', 'mrs', 'mr.', 'mrs.', 'madam', 'oc', 'original', 'other', 'minor', 'various'}
_FULL_NAME = re.compile(r"[A-Z][\w'’.-]*(?: [A-Z][\w'’.-]*){1,3}")


# words left in lower case inside a tag, as in AO3's own tags ("Enemies to Lovers")
SMALL_WORDS = {'a', 'an', 'the', 'and', 'but', 'or', 'nor', 'for', 'so', 'yet', 'as', 'at', 'by', 'in', 'of', 'on',
               'to', 'up', 'via', 'with', 'from', 'into', 'onto', 'over', 'per', 'than', 'vs', 'vs.'}
# the plugin's own marks, kept in lower case
MARKS = ('(mentioned)', '(past)')


def title_case(tag, acronyms=()):
    '''A capital at each word: "slow-ish burn" -> "Slow-Ish Burn", "ooc draco" -> "OOC Draco". Capitals are
    only ever added, never taken away: a tag already written with its capitals, as AO3's own tags are
    ("Graphic Depictions Of Violence"), is left as it is. Small words in lower case inside the tag stay
    so ("Enemies to Lovers"), acronyms go to capitals; the marks "(mentioned)", "(past)" are kept.'''
    mark = next((m for m in MARKS if tag.endswith(' ' + m)), '')
    body = tag[:-len(mark) - 1] if mark else tag
    # pieces: words, and what separates them; a new segment starts after "/", "&", ":", " - " or "("
    pieces = re.split(r"(\s+|/|&|:|\(|\)|\"|“|”|-)", body)
    out, first = [], True
    last = max((k for k, p in enumerate(pieces) if p and re.search(r'\w', p)), default=-1)
    for k, piece in enumerate(pieces):
        if not piece:
            continue
        if not re.search(r'\w', piece):
            out.append(piece)
            if piece.strip() in ('/', '&', ':', '(', '"', '“') or piece == '-' and out[-2:-1] == [' ']:
                first = True
            continue
        word = piece
        letters = re.sub(r'[^A-Za-zÀ-ÿ]', '', word)
        if word.upper() in acronyms:
            word = word.upper()
        elif letters and any(c.isupper() for c in letters[1:]):
            pass
        elif not first and k != last and word.lower() in SMALL_WORDS:
            pass
        else:
            # the first letter or digit: a word starting with a digit ("8th") is left as it is
            i = next((j for j, c in enumerate(word) if c.isalnum()), None)
            if i is not None and word[i].isalpha():
                word = word[:i] + word[i].upper() + word[i + 1:]
        out.append(word)
        first = False
    # AO3's plural mark stays as it is: "Original Character(s)"
    result = re.sub(r'\((S)\)', '(s)', ''.join(out))
    return f'{result} {mark}' if mark else result


def _clean(tag):
    return ' '.join((tag or '').split())


def _split_variants(text):
    '''"a | "b | c" | d" -> ['a', 'b | c', 'd']'''
    return [(q or p).strip() for q, p in re.findall(r'"([^"]*)"|([^|]+)', text) if (q or p).strip()]


def parse_aliases(text):
    '''Settings text -> {variant in lower case: reference}. One line per reference:
    "Reference = variant | variant"; "#" starts a comment line.'''
    aliases = {}
    for line in (text or '').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        # the reference may itself hold "=" only between quotes: split on the first bare one
        m = re.match(r'^("[^"]*"|[^=]+?)\s*=\s*(.+)$', line)
        if not m:
            continue
        reference = _clean(m.group(1).strip('"'))
        for variant in _split_variants(m.group(2)):
            variant = _clean(variant)
            if variant and reference and variant.lower() != reference.lower():
                aliases[variant.lower()] = reference
    return aliases


def parse_lines(text):
    return [_clean(x) for x in (text or '').splitlines() if _clean(x) and not x.strip().startswith('#')]


def relation_parts(tag):
    '''"A/B" -> ('/', ['A', 'B']); "A & B" -> ('&', ...); None if the tag is not a relation of names.'''
    t = _clean(tag)
    seps = [s for s in ('/', '&') if s in t]
    if len(seps) != 1:
        return None
    sides = [_clean(s) for s in t.split(seps[0])]
    if len(sides) < 2 or not all(sides) or len(sides) > 5:
        return None
    return seps[0], sides


class TagRules:
    '''The spelling rules of one library.
    characters: tags of the characters category (and of the book's AO3 "characters" field);
    relation_counts: {relation tag: number of books}, to find the usual order of the names.'''

    def __init__(self, aliases_text='', characters=(), precisions_text=DEFAULT_FANDOM_PRECISIONS,
                 exceptions_text='', relation_counts=None, reorder_relations=False, former_types=None,
                 acronyms_text=DEFAULT_ACRONYMS, protected=(), title_case=False,
                 case_exceptions_text=DEFAULT_CASE_EXCEPTIONS, everywhere_text='', removed=()):
        self.aliases = parse_aliases(aliases_text)
        # tags taken off every book (an old marker that no longer says anything true: "No Cover")
        self.removed = {_clean(t).lower() for t in removed}
        self.everywhere = [f'({p.lower()})' for p in parse_lines(everywhere_text)]
        # tags never rewritten: the plugin's own (its ship labels, "Draco / OC")
        self.protected = {_clean(t).lower() for t in protected}
        self.acronyms = {a.strip().upper() for a in re.split(r'[,\s]+', acronyms_text or '') if a.strip()}
        self.title_case = title_case
        self.case_exceptions = {x.lower(): x for x in parse_lines(case_exceptions_text)}
        self.precisions = [p for p in parse_lines(precisions_text)]
        self.exceptions = {x.lower() for x in parse_lines(exceptions_text)}
        self.former_types = {k.lower(): v for k, v in (former_types or {}).items()}
        self.reorder = reorder_relations
        self.raw_characters = set()
        self.known = {}
        for c in characters:
            self.add_character(c)
        # a reference is a character when it or one of its variants is
        for variant, reference in self.aliases.items():
            if variant in self.raw_characters or reference.lower() in self.known:
                self.known.setdefault(reference.lower(), reference)
        # first names that stand alone for one character ("Draco" -> "Draco Malfoy")
        self.first_names = {}
        for variant, reference in self.aliases.items():
            words = reference.split()
            # (or its short form: "Theo" for "Theodore Nott")
            first = words[0].lower() if words else ''
            if reference.lower() in self.known and len(words) >= 2 and \
                    (variant == first or (' ' not in variant and len(variant) >= 3 and first.startswith(variant))):
                self.first_names[variant] = reference
        # words that name someone on their own: a qualifier holding one is a sentence ("Theo just wants Draco")
        self.name_words = set(self.first_names)
        for variant, reference in self.aliases.items():
            if reference.lower() in self.known and not re.search(r'[(\-|]', variant):
                first = variant.split()[0]
                if len(variant.split()) == 1 or first != reference.split()[0].lower():
                    self.name_words.add(first)
        self.name_words -= _NOT_NAMES
        self.orders = {}
        self.orders = self._orders(relation_counts or {})
        # how the library already writes each tag: Calibre would otherwise rename a tag of another case
        self.spellings = {}
        for tag, n in sorted((relation_counts or {}).items(), key=lambda x: -x[1]):
            self.spellings.setdefault(tag.lower(), tag)

    # ------------------------------------------------------------ characters

    def add_character(self, tag):
        t = _clean(tag)
        if not t:
            return
        self.raw_characters.add(t.lower())
        name = self._alias(self._strip(t))
        self.known.setdefault(name.lower(), name)

    def _alias(self, tag):
        return self.aliases.get(tag.lower(), tag)

    def _strip(self, name):
        '''Removes the site's and the fandom's precisions: "Kreacher (Harry Potter) - Character" -> "Kreacher".'''
        t = _clean(name)
        if t.lower() in self.exceptions:
            return t
        for _ in range(2):
            for suffix in SITE_SUFFIXES:
                if t.lower().endswith(suffix.lower()):
                    t = t[:-len(suffix)].strip()
            for p in self.precisions:
                if t.lower().endswith(f'({p.lower()})') and t.lower() not in self.exceptions:
                    t = t[:-len(p) - 2].strip()
        return t

    def character(self, name):
        '''Reference name of a known character, or None.'''
        t = _clean(name)
        for candidate in (t, self._alias(t), self._alias(self._strip(t))):
            if candidate.lower() in self.known:
                return self.known[candidate.lower()]
        return None

    def _side(self, side):
        '''One side of a relation: (its reference name, is it a known character?) or None. A word that
        qualifies the relation is kept before the full name ("Background Ron" -> "Background Ron Weasley").'''
        if re.fullmatch(r'(?i)original (female |male |child |non-binary )?characters?(\(s\))?', _clean(side)):
            return _clean(side), False      # a placeholder, kept as written ("Original Character/Original Character")
        m = _SIDE_QUALIFIER.match(_clean(side))
        if m:
            name = self.character(m.group(2))
            if name and name != name.lower():
                return m.group(1) + name, True
        name = self.character(side)
        side = _clean(side)
        if name:
            # a name known only as a lower-case hashtag ("harry") is no reference spelling
            return (side if name == name.lower() else name), True
        if side.lower() in _GENERIC_SIDES or re.fullmatch(_NAME_LIKE, side) or \
                re.fullmatch(r'Original (Female |Male )?Character(\(s\)|s)?', side):
            return side, False
        return None

    # ------------------------------------------------------------ relations

    def _relation(self, text, ordered=True, loose=False):
        '''"A/ B" of known characters -> "A/B" (names by their reference, in their usual order unless
        ordered is False), or None. loose: a side that is no name is kept as written, provided another
        is a known character ("Past Hermione/wouldn't you like to know": the author's wink is kept).'''
        text = _clean(text)
        for suffix in SITE_SUFFIXES:
            if text.lower().endswith(suffix.lower()):
                text = text[:-len(suffix)].strip()
        parts = relation_parts(text)
        if not parts:
            return None
        sep, sides = parts
        named = [self._side(s) or ((_clean(s), False) if loose else None) for s in sides]
        if not all(named) or not any(known for _, known in named):
            return None
        if not loose and any(self._half_name(name) if not known else self._lone_first_name(name) for name, known in named):
            # "Harry/Ginny", "Sirius/Remus Adopt Hermione": completing one side only would leave it half done
            return None
        joined = (sep if sep == '/' else ' & ').join(n for n, _ in named)
        return self.orders.get(self._key(joined), joined) if ordered else joined

    def _half_name(self, side):
        '''An unknown side that is a lone word or holds a known name: a first name left as it is
        ("Harry", by choice) or a sentence ("Remus Adopt Hermione"), not another character.'''
        words = side.lower().split()
        if side.lower() in _GENERIC_SIDES or re.fullmatch(r'(?i)original (female |male )?character(\(s\)|s)?', side):
            return False
        return len(words) == 1 or any(w in self.name_words or w in self.first_names for w in words)

    def _lone_first_name(self, name):
        '''A known side that is a lone first name of another character, left as it is by choice ("Harry",
        which is not Harry Potter's reference spelling): the relation is left whole.'''
        m = _SIDE_QUALIFIER.match(name)
        low = (m.group(2) if m else name).lower()
        return ' ' not in low and any(ref.startswith(low + ' ') for ref in self.known)

    def _key(self, relation):
        sep, sides = relation_parts(relation)
        return sep, frozenset(s.lower() for s in sides)

    def _orders(self, counts):
        '''{(separator, names): the written order used by the most books}'''
        tally = {}
        for tag, n in counts.items():
            if self._mention(tag) or self._past(tag):
                continue
            parts = relation_parts(tag)
            if not parts:
                continue
            sep, sides = parts
            named = [self._side(s) for s in sides]
            if not all(named) or not any(known for _, known in named):
                continue
            written = (sep if sep == '/' else ' & ').join(x for x, _ in named)
            key = (sep, frozenset(x.lower() for x, _ in named))
            if len(key[1]) != len(sides):
                continue
            tally.setdefault(key, {})
            tally[key][written] = tally[key].get(written, 0) + n
        return {k: max(v.items(), key=lambda x: (x[1], x[0]))[0] for k, v in tally.items()}

    # ------------------------------------------------------------ the rules

    def _subject(self, text):
        '''What a mention or a past relation is about: a character or a relation, by its reference.'''
        t = _clean(text)
        for suffix in SITE_SUFFIXES:
            if t.lower().endswith(suffix.lower()):
                t = t[:-len(suffix)].strip()
        relation = self._relation(t, loose=True)
        if relation:
            return relation
        name = self.character(t)
        if name:
            return name
        stripped = self._strip(t)
        # a group named with its fandom ("Marauders (Harry Potter)") is a character tag too
        if stripped != t and '/' not in stripped:
            return self._alias(stripped)
        return None

    def _mention(self, tag):
        for pattern in (_MENTION_SUFFIX, _MENTION_PREFIX):
            m = pattern.match(tag)
            if m and m.group(1).strip():
                subject = self._subject(m.group(1))
                if subject:
                    return f'{subject} (mentioned)'
        return None

    def _past(self, tag):
        for pattern in (_PAST_PREFIX, _PAST_SUFFIX):
            m = pattern.match(tag)
            if m and m.group(1).strip():
                relation = self._relation(m.group(1), loose=True)
                if relation:
                    return f'{relation} (past)'
        return None

    def _qualifier(self, tag):
        '''"Soft Draco" -> "Soft Draco Malfoy", "BAMF!Hermione Granger" -> "BAMF Hermione Granger".'''
        if any(c in tag for c in '/&|()"“”') or ' - ' in tag or tag.lower() in self.known:
            return None
        if '!' in tag.strip('!'):
            qualifier, _, name = tag.partition('!')
            splits = [(qualifier, name)]
        else:
            words = tag.split()
            splits = [(' '.join(words[:-k]), ' '.join(words[-k:])) for k in (3, 2, 1) if len(words) > k]
        for qualifier, name in splits:
            qualifier, name = _clean(qualifier), _clean(name)
            if not qualifier or len(qualifier.split()) > 3 or _NOT_QUALIFIER.match(qualifier):
                continue
            if len(name.split()) == 1:
                # one word: only a first name standing for one character, never a surname ("Malfoy")
                full = self.first_names.get(name.lower())
            else:
                found = self.character(name)
                full = found if found and _FULL_NAME.fullmatch(found) else None
            words = [re.sub(r"['’]s$", '', w.lower()) for w in qualifier.split()]
            if not full or any(w in _SENTENCE_WORDS or w in self.name_words for w in words):
                continue
            if qualifier == qualifier.lower():
                qualifier = ' '.join(w[:1].upper() + w[1:] for w in qualifier.split())
            qualifier = ' '.join(w.upper() if w.upper() in self.acronyms else w for w in qualifier.split())
            # (a reference with an article loses it after a qualifier: "Supportive Golden Trio", not
            # "Supportive The Golden Trio")
            return f"{qualifier} {re.sub(r'(?i)^the ', '', full)}"
        return None

    def normalize(self, tag, characters=()):
        '''(reference form of the tag, kind of the change or None). characters: the book's AO3
        characters, which may not be in the characters category yet.'''
        t = _clean(tag)
        low = t.lower()
        if low in self.protected:
            return tag, None
        if low in self.former_types:
            return self.former_types[low], KIND_TYPE
        kind = None
        if low.endswith(FREEFORM) and len(t) > len(FREEFORM):
            t, kind = t[:-len(FREEFORM)].strip(), KIND_FREEFORM
            low = t.lower()
        if low.endswith(RELATIONSHIP) and len(t) > len(RELATIONSHIP) and not low.endswith(MARKS):
            # the site's field written after the tag ("Voldemort - Relationship"), as "- Freeform"
            t, kind = t[:-len(RELATIONSHIP)].strip(), kind or KIND_PRECISION
            low = t.lower()
        for precision in self.everywhere:
            # at the end or inside the tag ("Malfoy Family (Harry Potter) Portraits")
            if precision in low and low != precision and low not in self.exceptions:
                stripped = re.sub(r'\s+', ' ', re.sub(r'\s*' + re.escape(precision) + r'\s*', ' ', t, flags=re.I)).strip()
                if stripped:
                    t, kind = stripped, kind or KIND_PRECISION
                    low = t.lower()
        if low in self.aliases:
            t, kind = self.aliases[low], kind or KIND_ALIAS
        # AO3's form of an alternate universe: "AU - War", "Alternate Universe- War" -> "Alternate Universe - War"
        m = _AU_FORM.match(t)
        if m and t != f'Alternate Universe - {m.group(1)}':
            t, kind = f'Alternate Universe - {m.group(1)}', kind or KIND_ALIAS
        mention = self._mention(t)
        if mention:
            mention = self._cased(self._spelled(mention, tag))
            return mention, (KIND_MENTION if mention != tag else None)
        past = self._past(t)
        if past:
            past = self._cased(self._spelled(past, tag))
            return past, (KIND_PAST if past != tag else None)
        pov = self._pov(t)
        if pov:
            pov = self._spelled(pov, tag)
            return pov, (KIND_POV if pov != _clean(tag) else None)
        qualified = self._qualifier(t)
        if qualified and qualified != t:
            t, kind = qualified, kind or KIND_QUALIFIER
        subject = self._full_subject(t)
        if subject and subject != t:
            t, kind = subject, kind or KIND_QUALIFIER
        if t.lower() in self.raw_characters or t.lower() in {c.lower() for c in characters} or \
                any(t.lower().endswith(s.lower()) for s in SITE_SUFFIXES[:1]):
            stripped = self._alias(self._strip(t))
            if stripped != t:
                t, kind = stripped, kind or KIND_PRECISION
        relation = self._relation(t, ordered=self.reorder)
        if relation and relation != t:
            plain = self._relation(t, ordered=False)
            t, kind = relation, kind or (KIND_RELATION if plain != _clean(tag) else KIND_ORDER)
        t = self._spelled(t, tag)
        cased = self._cased(t)
        if cased != t:
            t, kind = cased, kind or KIND_CASE
        return t, (kind if t != tag else None)

    def _full_subject(self, tag):
        '''A sentence about a character gets every first name in full: "Theo Is His Own Trigger Warning" ->
        "Theodore Nott Is His Own Trigger Warning", "Ron Weasley Is Not in Love with Hermione Here" -> "... with
        Hermione Granger Here", "Draco's Veela..." -> "Draco Malfoy's Veela...". The sentence must begin with a
        character (a first name or a full name); None otherwise.'''
        words = tag.split()
        if len(words) < 3 or '/' in tag or ' & ' in tag or tag.lower() in self.protected:
            return None

        def full(word, following):
            m = re.match(r"^(\W*)(.+?)(['’]s)?(\W*)$", word)
            if not m:
                return None
            lead, name, possessive, trail = m.group(1), m.group(2), m.group(3) or '', m.group(4)
            ref = self.first_names.get(name.lower())
            # (already the full name: "Draco Malfoy Is...")
            after = re.sub(r"\W", '', re.sub(r"['’]s\W*$", '', following or '')).lower()
            # (already the full name: "Draco Malfoy Is...", or a part of another one: "James Sirius Potter")
            if not ref or after in [w.lower() for w in ref.split()[1:]] or (after and after in surnames):
                return None
            return lead + ref + possessive + trail

        surnames = {ref.split()[-1] for ref in self.known if ' ' in ref}

        low = tag.lower()
        starts_full = any(low.startswith(ref + ' ') or low.startswith(ref + "'s ") or low.startswith(ref + '’s ')
                          for ref in self.known if ' ' in ref)
        short_full = (self.first_names.get(words[0].lower()) or '').split()
        starts_short = len(short_full) > 1 and words[1].lower() == short_full[-1].lower()
        if not starts_full and not starts_short and not full(words[0], words[1]):
            return None
        out, skip = [], False
        for i, word in enumerate(words):
            if skip:
                skip = False
                continue
            following = words[i + 1] if i + 1 < len(words) else None
            # a short first name before the surname: "Theo Nott Is..." -> "Theodore Nott Is..."
            ref = self.first_names.get(word.lower())
            if ref and following and following.lower() == ref.split()[-1].lower() and word.lower() != ref.split()[0].lower():
                out.append(ref)
                skip = True
                continue
            completed = full(word, following)
            out.append(completed or word)
        result = ' '.join(out)
        return result if result != tag else None

    def _pov(self, tag):
        '''"POV <full name>" for the point of view of a known character, or None ("Eventual Draco POV",
        "POV Multiple" are no name and stay as they are).'''
        m = _POV_AFTER.match(tag) or _POV_BEFORE.match(tag)
        if not m:
            return None
        name = m.group(1).strip()
        candidates = [name] + [name[:-len(s)] for s in ("'s", '’s', 's') if name.lower().endswith(s) and len(name) > len(s) + 1]
        for candidate in candidates:
            full = self.character(candidate)
            if full and full != full.lower() and not self._lone_first_name(full):
                return f'POV {full}'
        return None

    def _cased(self, tag):
        if not self.title_case:
            return tag
        if tag.lower() in self.case_exceptions:
            return self.case_exceptions[tag.lower()]
        return title_case(tag, self.acronyms)

    def _spelled(self, new, tag):
        '''new as the library already writes it, when it is another tag than tag (a change of case
        of an existing tag would rename it on all its books).'''
        if new.lower() == _clean(tag).lower():
            return new
        return self.spellings.get(new.lower(), new)

    def normalize_tags(self, tags, characters=()):
        '''(new list of tags, [(old, new, kind)]). Order kept; a tag that becomes one already
        present is dropped.'''
        result, seen, changes = [], set(), []
        for tag in tags:
            if _clean(tag).lower() in self.removed:
                changes.append((tag, '', KIND_REMOVED))
                continue
            new, kind = self.normalize(tag, characters)
            if kind:
                changes.append((tag, new, kind))
            if new.lower() not in seen:
                seen.add(new.lower())
                result.append(new)
        return result, changes

    def character_sentence(self, tag):
        '''A sentence whose subject is a known character and that does not speak to the reader: a
        characterization ("Pansy Shows up Late in the Game but with Purpose"), not an author's note
        ("Theo Will Not Die I Promise"). Its first words name the character ("Draco", "Draco Malfoy",
        "Narcissa's").'''
        t = _clean(tag)
        words = re.sub(r"[’']s\b", '', t.lower()).split()
        if len(words) < 3 or '/' in t or _READER_ADDRESS.search(t):
            return False
        for n in (3, 2, 1):
            subject = ' '.join(words[:n])
            if subject.split()[0] in _GENERIC_SIDES:
                return False
            if subject in self.known or (n == 1 and subject in self.first_names):
                # a sentence, not another name ("Andromeda Black Malfoy"): a verb, or more than a surname
                rest = words[n:]
                return len(rest) >= 3 or any(w in _SENTENCE_VERBS or w.endswith("n't") for w in rest)
        return False

    def role(self, tag):
        '''Category role a tag belongs to whatever its source: 'mentioned', 'past' (a romance that is
        over), 'friendship' (a relation of characters written with "&", AO3's mark of a friendship, over
        or not) or None.'''
        t = _clean(tag)
        if self._mention(t) == t:
            return 'mentioned'
        if self._past(t) == t:
            # a friendship that is over is still a friendship: "A & B (past)"; "Ex" is for the romances
            return 'friendship' if relation_parts(t[:-len(' (past)')]) and ' & ' in t else 'past'
        if self._friendship(t):
            return 'friendship'
        return None

    def _friendship(self, tag):
        '''A friendship of characters: "A & B", "A & B Friendship", every side a known character (or an
        original one). Stricter than a relation, so that a sentence written with capitals stays out
        ("Hermione Granger & Harry Potter Are Siblings").'''
        parts = relation_parts(re.sub(r'(?i)\s+friendship$', '', tag))
        if not parts or parts[0] != '&':
            return False
        return all(self.character(side) or side.lower() in _GENERIC_SIDES or
                   re.fullmatch(r'(?i)original (female |male )?character(\(s\)|s)?', side) for side in parts[1])


def is_relation(rules, tag):
    '''Is this tag a relation of characters ("A/B", "A & B")?'''
    return bool(rules._relation(tag, ordered=False))


def relation_reorders(rules, counts):
    '''[(tag, its form with the usual order, number of books)]: the relations whose result depends
    on the "order of the names" option.'''
    found = []
    saved = rules.reorder
    try:
        for tag, n in counts.items():
            rules.reorder = False
            plain = rules.normalize(tag)[0]
            rules.reorder = True
            ordered = rules.normalize(tag)[0]
            if ordered != plain:
                found.append((tag, ordered, n))
    finally:
        rules.reorder = saved
    return sorted(found, key=lambda x: (-x[2], x[0].lower()))


# ---------------------------------------------------------------- tags close to a new one

# first names that stand alone for one character of the library, so that a qualifier before them gets
# the full name ("Supportive Narcissa" -> "Supportive Narcissa Black Malfoy"); lines to add to the alias
# table. Left out: the names that are also common words (Rose,
# Lavender, Dean, Teddy, Arthur...), and Harry, kept as it is on purpose.
FIRST_NAMES = '''Narcissa Black Malfoy = Narcissa
Lucius Malfoy = Lucius
Ginny Weasley = Ginny
Theodore Nott = Theo | Theodore
Sirius Black = Sirius
Scorpius Malfoy = Scorpius
Neville Longbottom = Neville
Luna Lovegood = Luna
Cedric Diggory = Cedric
Daphne Greengrass = Daphne
Bellatrix Black Lestrange = Bellatrix
Molly Weasley = Molly
Blaise Zabini = Blaise
Astoria Greengrass = Astoria
Severus Snape = Severus
Fred Weasley = Fred
George Weasley = George
Percy Weasley = Percy
Charlie Weasley = Charlie
Remus Lupin = Remus
Regulus Black = Regulus
Minerva McGonagall = Minerva
Viktor Krum = Viktor
Cormac McLaggen = Cormac
Fleur Delacour = Fleur
Andromeda Black Tonks = Andromeda
Nymphadora Tonks = Nymphadora
Kingsley Shacklebolt = Kingsley
Millicent Bulstrode = Millicent
Seamus Finnigan = Seamus
Rabastan Lestrange = Rabastan
Rodolphus Lestrange = Rodolphus
Antonin Dolohov = Antonin
Fenrir Greyback = Fenrir
Gellert Grindelwald = Gellert
Horace Slughorn = Horace
'''

# tags never proposed for a merge: said "not the same thing" when the library was regrouped
SIMILAR_KEPT_DEFAULT = ('The Horror!', 'Others', 'Mostly', '(Mostly)', 'Not Exactly Dead Dove', 'Voldemort',
                        'Tom Riddle', 'The Grey Lady', 'Helena Ravenclaw')
WHY_SPELLING, WHY_AO3, WHY_TYPO = 'même tag écrit autrement', 'une des formes du tag d\'AO3', 'faute de frappe ?'


def _singular(w):
    if w.endswith('ies') and len(w) > 4:
        return w[:-3] + 'y'
    if len(w) > 3 and w.endswith('s') and not w.endswith(('ss', 'us', 'is')):
        return w[:-1]
    return w


def spelling_key(tag):
    '''What is left of a tag once its spelling is set aside: case, accents, punctuation, hyphens and
    spaces, articles, plurals ("The Soul-Bonds?" and "soul bond" give one key). "/" and "&" stay apart.'''
    import unicodedata
    s = unicodedata.normalize('NFKD', _clean(tag)).encode('ascii', 'ignore').decode().lower()
    s = s.replace('/', ' SLASH ').replace('&', ' AMP ')
    words = [_singular(w) for w in re.split(r"[\s\-_.!?'’\",:;()]+", s) if w and w not in ('the', 'a', 'an')]
    return ''.join(words)


def _distance(a, b, limit=2):
    '''Levenshtein distance of two words, any value above limit given as limit + 1.'''
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i]
        for j, cb in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (ca != cb)))
        if min(current) > limit:
            return limit + 1
        previous = current
    return previous[-1]


def _typo(a, b):
    '''Do two words differ by a typo rather than being two words ("Pinning" / "Pining", "Gryffondor" /
    "Gryffindor"; not "Branding" / "Breeding", "Nature" / "Mature", "Angsty" / "Angst")? Same first
    and last letter, and: one letter changed in a long word, one added or left out inside a word,
    two letters swapped, or two changes inside a very long word.'''
    if not a or not b or a[0] != b[0] or a[-1] != b[-1]:
        return False
    d = _distance(a, b)
    if d == 1:
        return len(a) >= 9 if len(a) == len(b) else min(len(a), len(b)) >= 6
    if d == 2:
        diff = [i for i in range(len(a)) if len(a) == len(b) and a[i] != b[i]]
        if len(diff) == 2 and diff[1] == diff[0] + 1 and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]]:
            return len(a) >= 6
        return min(len(a), len(b)) >= 10 and a[-3:] == b[-3:]
    return False


class Similar:
    '''The tags of the library close to a given one, to offer a merge: the same tag written
    otherwise, one of the forms of an AO3 tag "A | B", a typo in one word. Never across "/" and "&",
    never for a ship of the plugin; characters and relations only by their spelling.
    counts: {tag: number of books}; rules: the TagRules (characters, protected tags).'''

    def __init__(self, counts, rules=None):
        self.counts = counts
        self.protected = rules.protected if rules else set()
        self.characters = set(rules.known) | rules.raw_characters if rules else set()
        self.by_key, self.by_part, self.by_word = {}, {}, {}
        for tag in counts:
            self.by_key.setdefault(spelling_key(tag), []).append(tag)
            if self._plain(tag) and ' | ' in tag:
                for part in tag.split(' | '):
                    self.by_part.setdefault(spelling_key(part), []).append(tag)
            if self._plain(tag) and '|' not in tag:
                words = tag.lower().split()
                for i in range(len(words)):
                    self.by_word.setdefault((len(words), i, tuple(words[:i] + words[i + 1:])), []).append(tag)

    def _plain(self, tag):
        '''A tag that is neither a character, a relation, nor marked (mentioned, past).'''
        low = tag.lower()
        return low not in self.characters and not relation_parts(tag) and not low.endswith(MARKS)

    def find(self, tag, limit=3):
        '''[(close tag, why)], the most used first.'''
        low = tag.lower()
        if low in self.protected:
            return []
        found = {}
        key = spelling_key(tag)
        for other in self.by_key.get(key, ()):
            found.setdefault(other, WHY_SPELLING)
        if self._plain(tag) and '|' not in tag:
            for other in self.by_part.get(key, ()):
                found.setdefault(other, WHY_AO3)
            words = low.split()
            for i, word in enumerate(words):
                for other in self.by_word.get((len(words), i, tuple(words[:i] + words[i + 1:])), ()):
                    theirs = other.lower().split()[i]
                    if theirs != word and re.sub(r'\D', '', word) == re.sub(r'\D', '', theirs) and _typo(word, theirs):
                        found.setdefault(other, WHY_TYPO)
        found.pop(tag, None)
        for other in list(found):
            if other.lower() == low or other.lower() in self.protected:
                del found[other]
        return sorted(found.items(), key=lambda x: (-self.counts.get(x[0], 0), x[0].lower()))[:limit]
