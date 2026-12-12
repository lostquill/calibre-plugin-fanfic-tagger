#!/usr/bin/env python
# Tests of rules.py (spelling rules of the tags) and library_pass.py (the whole-library plan).
#   "C:\Program Files\Calibre2\calibre-debug.exe" -e tests\test_rules.py
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import core  # noqa: E402
import library_pass  # noqa: E402
import rules  # noqa: E402

CHARACTERS = ['Hermione Granger', 'Draco Malfoy', 'Ron Weasley', 'Astoria Greengrass', 'Narcissa Black Malfoy',
              'Minerva McGonagall', 'Crookshanks (Harry Potter)', 'Kreacher - Character', 'Theodore Nott',
              'Lucius Malfoy', 'Pansy Parkinson', 'Tom Riddle | Voldemort', 'Helena Ravenclaw | The Grey Lady',
              'Mr Granger (Harry Potter)', 'Dobby (Harry Potter)', 'Nagini (Harry Potter)', 'Ginny Weasley']
COUNTS = {'Astoria Greengrass/Draco Malfoy': 46, 'Draco Malfoy/Astoria Greengrass': 1,
          'Hermione Granger/Draco Malfoy': 1640, 'Draco Malfoy/Hermione Granger': 12,
          'Hermione Granger & Draco Malfoy': 66, 'Hermione Granger/Ron Weasley': 67}


def make(**kw):
    return rules.TagRules(rules.DEFAULT_ALIASES, CHARACTERS, relation_counts=COUNTS, former_types=core.FORMER_TAGS, **kw)


class Aliases(unittest.TestCase):

    def test_parse(self):
        a = rules.parse_aliases('# comment\nDual POV = dual-POV | DualPOV\nWinky = "Winky | Crouch Family House-Elf" | Winky (Harry Potter)\n')
        self.assertEqual(a, {'dual-pov': 'Dual POV', 'dualpov': 'Dual POV', 'winky | crouch family house-elf': 'Winky',
                             'winky (harry potter)': 'Winky'})

    def test_variants(self):
        r = make()
        for tag, expected in (('Draco M.', 'Draco Malfoy'), ('malfoy', 'Draco Malfoy'), ('slowburn', 'Slow Burn'),
                              ('8th year', 'Hogwarts Eighth Year'), ("Hermione Granger's Mother", 'Mrs Granger'),
                              ('Theo Nott', 'Theodore Nott'), ('Ronald Weasley', 'Ron Weasley'),
                              ('Astoria Malfoy', 'Astoria Greengrass'), ('Book', 'Ebook'), ('Long Fic', 'Novel'),
                              ('Huge Fic', 'Epic'), ('Short Fic', 'Short')):
            self.assertEqual(r.normalize(tag)[0], expected, tag)

    def test_left_alone(self):
        r = make()
        for tag in ('Tom Riddle | Voldemort', 'Helena Ravenclaw | The Grey Lady', 'harry', 'potter', 'harrypotter',
                    'Hermione Granger/Draco Malfoy', 'Hermione Granger & Draco Malfoy', 'Romance?', 'Mature',
                    'Hogwarts Legacy', 'Draco Malfoy Redemption', 'Lucius Malfoy', 'Narcissa Black Malfoy',
                    'Mentions of Suicide', 'Physical Abuse (mentioned)', 'Past Relationship(s)', 'Severus Snape/?'):
            self.assertEqual(r.normalize(tag), (tag, None), tag)


class Mentions(unittest.TestCase):

    def test_forms(self):
        r = make()
        for tag, expected in (
                ('Ron Weasley(mentioned)', 'Ron Weasley (mentioned)'),
                ('Minerva McGonagall (Mentioned)', 'Minerva McGonagall (mentioned)'),
                ('Narcissa Malfoy (mentioned)', 'Narcissa Black Malfoy (mentioned)'),
                ('Mentioned Dobby (Harry Potter)', 'Dobby (mentioned)'),
                ('mentioned Ron Weasley - Character', 'Ron Weasley (mentioned)'),
                ('mentions of Ginny Weasley', 'Ginny Weasley (mentioned)'),
                ('Hermione Granger/Ron Weasley - mentioned.', 'Hermione Granger/Ron Weasley (mentioned)'),
                ('Mentioned Draco Malfoy/Astoria Greengrass - Freeform', 'Astoria Greengrass/Draco Malfoy (mentioned)')):
            self.assertEqual(r.normalize(tag), (expected, rules.KIND_MENTION), tag)
        self.assertEqual(r.role('Ron Weasley (mentioned)'), 'mentioned')
        self.assertEqual(r.role('Hermione Granger/Ron Weasley (mentioned)'), 'mentioned')
        self.assertIsNone(r.role('Mentions of Suicide'))


class Past(unittest.TestCase):

    def test_forms_and_usual_order(self):
        r = make()
        for tag in ('Past Astoria Greengrass/Draco Malfoy', 'Astoria Greengrass/Draco Malfoy - past',
                    'Astoria Greengrass/ Draco Malfoy (past)', 'Astoria Greengrass/Draco Malfoy Past',
                    'Past - Draco Malfoy/Astoria Greengrass', 'past Draco Malfoy/Astoria Greengrass'):
            self.assertEqual(r.normalize(tag), ('Astoria Greengrass/Draco Malfoy (past)', rules.KIND_PAST), tag)
        self.assertEqual(r.normalize('Past Astoria Greengrass & Draco Malfoy')[0], 'Astoria Greengrass & Draco Malfoy (past)')
        # the same said otherwise ("former", "previous"); "divorced" says more and is kept
        self.assertEqual(r.normalize('Former Draco Malfoy/Astoria Greengrass')[0], 'Astoria Greengrass/Draco Malfoy (past)')
        self.assertEqual(r.normalize('Hermione Granger & Ron Weasley (Previous)')[0], 'Hermione Granger & Ron Weasley (past)')
        self.assertEqual(r.normalize('Divorced Hermione Granger & Ron Weasley'), ('Divorced Hermione Granger & Ron Weasley', None))
        self.assertEqual(r.normalize('Former Auror Draco Malfoy'), ('Former Auror Draco Malfoy', None))
        self.assertEqual(r.role('Astoria Greengrass/Draco Malfoy (past)'), 'past')
        # a friendship that is over stays with the friendships
        self.assertEqual(r.role('Astoria Greengrass & Draco Malfoy (past)'), 'friendship')

    def test_a_comment_as_second_name_is_kept(self):
        r = make()
        self.assertEqual(r.normalize("Past Hermione/wouldn't you like to know"),
                         ("Hermione Granger/wouldn't you like to know (past)", rules.KIND_PAST))
        self.assertEqual(r.role("Hermione Granger/wouldn't you like to know (past)"), 'past')
        # two sides that are no known character: no relation
        self.assertEqual(r.normalize('Past Abuse/Trauma'), ('Past Abuse/Trauma', None))

    def test_names_through_the_alias_table(self):
        self.assertEqual(make().normalize('Past Ron/Hermione - Freeform')[0], 'Hermione Granger/Ron Weasley (past)')


class Precisions(unittest.TestCase):

    def test_fandom_and_site(self):
        r = make()
        self.assertEqual(r.normalize('Crookshanks (Harry Potter)'), ('Crookshanks', rules.KIND_PRECISION))
        self.assertEqual(r.normalize('Kreacher - Character'), ('Kreacher', rules.KIND_PRECISION))
        self.assertEqual(r.normalize('Mr Granger (Harry Potter)')[0], 'Mr Granger')
        # a precision is only removed from a character's name
        self.assertEqual(r.normalize('Hogwarts School (Harry Potter)'), ('Hogwarts School (Harry Potter)', None))
        # a new character of the book's AO3 characters field
        self.assertEqual(r.normalize('Scabior (Harry Potter)', ['Scabior (Harry Potter)'])[0], 'Scabior')

    def test_common_words_keep_their_precision(self):
        r = rules.TagRules('', ['Thing (Addams Family)', 'Hazard (Harry Potter)'],
                           exceptions_text=rules.DEFAULT_FANDOM_EXCEPTIONS)
        self.assertEqual(r.normalize('Thing (Addams Family)'), ('Thing (Addams Family)', None))
        self.assertEqual(r.normalize('Hazard (Harry Potter)'), ('Hazard (Harry Potter)', None))

    def test_hogwarts_the_character(self):
        r = make()
        self.assertEqual(r.normalize('Hogwarts - Character')[0], 'Hogwarts Castle')
        self.assertEqual(r.normalize('Hogwarts Castle - Character')[0], 'Hogwarts Castle')

    def test_everywhere(self):
        r = rules.TagRules('Time Turners = Time Turner', CHARACTERS, everywhere_text='Harry Potter',
                           exceptions_text='Hazard (Harry Potter)')
        self.assertEqual(r.normalize('Occlumency (Harry Potter)')[0], 'Occlumency')
        # inside the tag too
        self.assertEqual(r.normalize('Malfoy Family (Harry Potter) Portraits')[0], 'Malfoy Family Portraits')
        self.assertEqual(r.normalize('The Ministry of Magic (Harry Potter) Is Terrible')[0], 'The Ministry of Magic Is Terrible')
        self.assertEqual(r.normalize('Crucio | Cruciatus Curse (Harry Potter)')[0], 'Crucio | Cruciatus Curse')
        self.assertEqual(r.normalize('Time Turner (Harry Potter)')[0], 'Time Turners')
        self.assertEqual(r.normalize('Hazard (Harry Potter)')[0], 'Hazard (Harry Potter)')
        self.assertEqual(r.normalize('Thing (Addams Family) - Freeform')[0], 'Thing (Addams Family)')

    def test_exception(self):
        r = rules.TagRules('', ['Nagini (Harry Potter)'], exceptions_text='Nagini (Harry Potter)')
        self.assertEqual(r.normalize('Nagini (Harry Potter)'), ('Nagini (Harry Potter)', None))


class Qualifiers(unittest.TestCase):

    def test_full_name(self):
        r = make()
        for tag, expected in (('Soft Draco', 'Soft Draco Malfoy'), ('jealous!Draco', 'Jealous Draco Malfoy'),
                              ('BAMF!Hermione', 'BAMF Hermione Granger'), ('Possessive Draco', 'Possessive Draco Malfoy'),
                              ('Morally Grey Theo Nott', 'Morally Grey Theodore Nott'),
                              ('Professor! Draco Malfoy', 'Professor Draco Malfoy')):
            self.assertEqual(r.normalize(tag)[0], expected, tag)

    def test_acronyms_stay_in_capitals(self):
        r = make()
        self.assertEqual(r.normalize('ooc draco')[0], 'OOC Draco Malfoy')
        self.assertEqual(r.normalize('slight ooc hermione')[0], 'Slight OOC Hermione Granger')
        self.assertEqual(r.normalize('Ooc Draco')[0], 'OOC Draco Malfoy')
        self.assertEqual(r.normalize('dilf draco')[0], 'DILF Draco Malfoy')

    def test_sentences_and_surnames_left_alone(self):
        r = make()
        self.assertEqual(r.normalize('Hermione and Draco')[0], 'Hermione Granger and Draco Malfoy')
        for tag in ('Andromeda Black Malfoy', 'Death Eater Malfoy', 'Kidnapping - Not Hermione',
                    'Get over yourself Draco', 'Soft Draco Malfoy', 'Minor Astoria Greengrass'):
            self.assertEqual(r.normalize(tag), (tag, None), tag)

    def test_sentence_subject_full_name(self):
        # a sentence about a character gets its first names in full
        r = make()
        self.assertEqual(r.normalize('Draco saves Hermione')[0], 'Draco Malfoy saves Hermione Granger')
        self.assertEqual(r.normalize('Hermione Becomes a Malfoy')[0], 'Hermione Granger Becomes a Malfoy')
        self.assertEqual(r.normalize("Draco's Veela Is a Bit of a Perv")[0], "Draco Malfoy's Veela Is a Bit of a Perv")
        self.assertEqual(r.normalize('Hermione and Draco Are Idiots')[0], 'Hermione Granger and Draco Malfoy Are Idiots')
        self.assertEqual(r.normalize('Astoria Greengrass Bashing')[0], 'Astoria Greengrass Bashing')
        # every first name of the sentence, not only its subject
        self.assertEqual(r.normalize('Ron Weasley Is Not in Love with Hermione Here')[0],
                         'Ron Weasley Is Not in Love with Hermione Granger Here')
        self.assertEqual(r.normalize("Draco Spoils Hermione's Cat")[0], "Draco Malfoy Spoils Hermione Granger's Cat")
        self.assertEqual(r.normalize('Ron Weasley Is a Little Shit Like Draco')[0], 'Ron Weasley Is a Little Shit Like Draco Malfoy')
        r2 = rules.TagRules(rules.DEFAULT_ALIASES + rules.FIRST_NAMES, CHARACTERS + ['Theodore Nott'])
        self.assertEqual(r2.normalize('Theo Nott Is a Drama Queen')[0], 'Theodore Nott Is a Drama Queen')


class Relations(unittest.TestCase):

    def test_names_by_their_reference(self):
        r = make()
        self.assertEqual(r.normalize('Hermione/Draco')[0], 'Hermione Granger/Draco Malfoy')
        self.assertEqual(r.normalize('Draco / Hermione')[0], 'Draco Malfoy/Hermione Granger')
        self.assertEqual(r.normalize('Ron/Hermione'), ('Ron Weasley/Hermione Granger', rules.KIND_RELATION))
        self.assertEqual(r.normalize('Ron')[0], 'Ron Weasley')
        # a word qualifying the relation stays before the full name
        self.assertEqual(r.normalize('Background Ron/Hermione (Former)')[0], 'Background Ron Weasley/Hermione Granger (past)')
        self.assertEqual(r.normalize('Pre-Hermione/Draco')[0], 'Pre-Hermione Granger/Draco Malfoy')
        # then the usual order, when the option is on
        self.assertEqual(make(reorder_relations=True).normalize('Ron/Hermione')[0], 'Hermione Granger/Ron Weasley')
        # a ship label of the plugin is never rewritten, a lower-case hashtag is no reference
        self.assertEqual(rules.TagRules(rules.DEFAULT_ALIASES, CHARACTERS, protected=['Draco / OC']).normalize('Draco / OC'),
                         ('Draco / OC', None))
        self.assertEqual(rules.TagRules('', CHARACTERS + ['harry']).normalize('Harry/Ginny Weasley'), ('Harry/Ginny Weasley', None))
        self.assertEqual(r.normalize('Hogwarts Healer Hermione')[0], 'Hogwarts Healer Hermione Granger')
        # not a relation of characters
        self.assertEqual(r.normalize('Action/Adventure'), ('Action/Adventure', None))
        self.assertEqual(r.normalize('Hurt/Comfort'), ('Hurt/Comfort', None))

    def test_reorder_is_an_option(self):
        self.assertEqual(make().normalize('Draco Malfoy/Hermione Granger'), ('Draco Malfoy/Hermione Granger', None))
        r = make(reorder_relations=True)
        self.assertEqual(r.normalize('Draco Malfoy/Hermione Granger'), ('Hermione Granger/Draco Malfoy', rules.KIND_ORDER))
        # a friendship keeps its "&": only the order of its names follows the usual one
        self.assertEqual(r.normalize('Draco Malfoy & Hermione Granger'), ('Hermione Granger & Draco Malfoy', rules.KIND_ORDER))
        self.assertEqual(r.normalize('Draco Malfoy/Hermione Granger')[0].count('&'), 0)
        found = rules.relation_reorders(r, COUNTS)
        self.assertEqual([x[0] for x in found], ['Draco Malfoy/Hermione Granger', 'Draco Malfoy/Astoria Greengrass'])


class AuthorNotes(unittest.TestCase):

    def test_detected(self):
        for tag in ('Other Character Tags to Be Added', "I'm not listing them all lol", 'updating tags as the story progresses',
                    'Must Read', 'sorry - Freeform', 'trust me - Freeform', "Past Hermione/wouldn't you like to know",
                    'Did I say chapter 4? Smut starts chapter five', 'some others im probably forgetting to list',
                    'Literally a lot of people you know', 'Sorry Bill Weasley', 'Other Additional Tags to Be Added'):
            self.assertTrue(core.is_author_note(tag), tag)

    def test_chatty_warnings_and_descriptions_are_not(self):
        for tag in ('Infidelity If You Squint', 'Kind of noncon?', 'Draco Malfoy Needs a Hug', 'Slow Burn',
                    'Mentions of Suicide', 'Hermione Granger/Draco Malfoy'):
            self.assertFalse(core.is_author_note(tag), tag)

    def test_listed_never_moved(self):
        names = core.category_names({})
        cats = {'Featuring': ['Draco Malfoy', "I'm not listing them all lol"], "Notes d'auteur": ['so much angst you guys'],
                'TW': ['no creepy stalking I swear', 'Kind of noncon?'], 'Trope': ['Must Read']}
        all_tags = [t for ts in cats.values() for t in ts]
        proposed, doubtful = library_pass.author_notes(cats, all_tags, names)
        self.assertEqual([t for t, _ in proposed], ["I'm not listing them all lol", 'Must Read'])
        self.assertEqual([t for t, _ in doubtful], ['no creepy stalking I swear'])
        moved = library_pass.move_to_notes(cats, ['Must Read'], names)
        self.assertEqual((moved['Trope'], moved["Notes d'auteur"]), ([], ['so much angst you guys', 'Must Read']))

    def test_guessed_before_the_ao3_field(self):
        g = core.CategoryGuesser({'Featuring': [], "Notes d'auteur": [], 'AO3': []})
        self.assertEqual(g.guess('Other Character Tags to Be Added', 'characters'), "Notes d'auteur")
        self.assertEqual(g.guess('Other Additional Tags to Be Added', 'additional tags'), "Notes d'auteur")


class Freeform(unittest.TestCase):

    def test_suffix_removed(self):
        r = make()
        self.assertEqual(r.normalize('Fake News - Freeform'), ('Fake News', rules.KIND_FREEFORM))
        self.assertEqual(r.normalize('Draco Malfoy/Hermione Granger - Freeform')[0], 'Draco Malfoy/Hermione Granger')
        self.assertEqual(r.normalize('Mentioned Hermione Granger/Ron Weasley - Freeform')[0], 'Hermione Granger/Ron Weasley (mentioned)')

    def test_existing_spelling_kept(self):
        # Calibre would rename "Hermione Granger" on all its books if given "hermione granger"
        r = rules.TagRules('', CHARACTERS, relation_counts={'Hermione Granger': 1536, 'hermione granger - Freeform': 3})
        self.assertEqual(r.normalize('hermione granger - Freeform')[0], 'Hermione Granger')
        # a change of case of the tag itself stays possible
        self.assertEqual(make().normalize('ooc draco')[0], 'OOC Draco Malfoy')

    def test_guessed_category_out_of_ao3(self):
        r = make()
        names = core.category_names({})
        cats = {'AO3': ['Fake News - Freeform', 'Hansy - Freeform'], 'Trope': ['Slow Burn'], 'Relations': []}
        changes = [('Fake News - Freeform', 'Fake News', 'freeform'), ('Hansy - Freeform', 'Hansy', 'freeform')]
        out, moves = library_pass.file_tags(cats, ['Fake News', 'Hansy'], changes, r, names,
                                            guess=lambda t: 'Trope' if t == 'Fake News' else None)
        self.assertEqual((out['Trope'], out['AO3']), (['Slow Burn', 'Fake News'], ['Hansy']))

    def test_kept_notes_not_proposed_again(self):
        names = core.category_names({})
        cats = {'Featuring': ["I'm not listing them all lol"], "Notes d'auteur": []}
        proposed, _ = library_pass.author_notes(cats, ["I'm not listing them all lol"], names, kept=["I'm not listing them all lol"])
        self.assertEqual(proposed, [])


class TitleCase(unittest.TestCase):

    def test_words(self):
        a = {'OOC', 'BAMF'}
        for tag, expected in (('slow burn', 'Slow Burn'), ('enemies to lovers', 'Enemies to Lovers'),
                              ('ooc draco', 'OOC Draco'), ('Emotionally repressed Draco Malfoy', 'Emotionally Repressed Draco Malfoy'),
                              ('post-war', 'Post-War'), ('hogwarts 8th year', 'Hogwarts 8th Year'), ("what's up", "What's Up"),
                              ('dead dove: do not eat', 'Dead Dove: Do Not Eat'), ('McGonagall is the best', 'McGonagall Is the Best'),
                              ('Alternate Universe - canon divergence', 'Alternate Universe - Canon Divergence'),
                              ('Ron Weasley (mentioned)', 'Ron Weasley (mentioned)'),
                              ('Past Relationship(s)', 'Past Relationship(s)'), ('new daughter-in-law', 'New Daughter-in-Law'),
                              # capitals are never taken away: AO3's own tags stay as they are
                              ('Graphic Depictions Of Violence', 'Graphic Depictions Of Violence'),
                              ('Teen And Up Audiences', 'Teen And Up Audiences'), ('Daughter-In-Law', 'Daughter-In-Law'),
                              ("Hermione Granger/wouldn't you like to know (past)", "Hermione Granger/Wouldn't You Like to Know (past)")):
            self.assertEqual(rules.title_case(tag, a), expected, tag)
            self.assertEqual(rules.title_case(expected, a), expected, expected)

    def test_in_the_rules(self):
        r = rules.TagRules(rules.DEFAULT_ALIASES, CHARACTERS, title_case=True, protected=['Draco / OC'],
                           relation_counts={'low stakes': 3})
        self.assertEqual(r.normalize('slowish burn'), ('Slowish Burn', rules.KIND_CASE))
        self.assertEqual(r.normalize('Low-stakes')[0], 'Low Stakes')
        self.assertEqual(r.normalize('Ron Weasley(mentioned)')[0], 'Ron Weasley (mentioned)')
        self.assertEqual(r.normalize('Draco / OC'), ('Draco / OC', None))
        self.assertEqual(r.normalize('Dom/sub'), ('Dom/sub', None))
        self.assertEqual(r.normalize('Graphic Depictions Of Violence'), ('Graphic Depictions Of Violence', None))
        self.assertEqual(r.normalize_tags(['Slow Burn', 'Ron Weasley (mentioned)']), (['Slow Burn', 'Ron Weasley (mentioned)'], []))


class Friendships(unittest.TestCase):

    def test_role(self):
        r = make()
        for tag in ('Hermione Granger & Draco Malfoy', 'Draco Malfoy & Theodore Nott Friendship', 'Ginny Weasley & Pansy Parkinson'):
            self.assertEqual(r.role(tag), 'friendship', tag)
        for tag in ('Hermione Granger/Draco Malfoy', 'Drama & Romance', 'Cuddling & Snuggling',
                    'Hermione Granger & Harry Potter are Siblings', 'Hermione Granger & Harry Potter Are Siblings',
                    'Ron Weasley & Harry Play Chess', 'Protective Fred Weasley & George Weasley',
                    'Divorced Astoria Greengrass & Draco Malfoy'):
            self.assertNotEqual(r.role(tag), 'friendship', tag)

    def test_filed_in_their_category(self):
        r = make()
        names = core.category_names({})
        cats = {'Relations': ['Hermione Granger/Draco Malfoy', 'Hermione Granger & Draco Malfoy'],
                'Caractérisation': ['Ginny Weasley & Pansy Parkinson', 'Hermione Granger & Harry Potter are Siblings']}
        all_tags = [t for ts in cats.values() for t in ts]
        out, moves = library_pass.file_tags(cats, all_tags, [], r, names)
        self.assertEqual(out['Amitiés'], ['Ginny Weasley & Pansy Parkinson', 'Hermione Granger & Draco Malfoy'])
        self.assertEqual(out['Relations'], ['Hermione Granger/Draco Malfoy'])
        self.assertEqual(out['Caractérisation'], ['Hermione Granger & Harry Potter are Siblings'])


class NewCategories(unittest.TestCase):

    def test_guessed(self):
        g = core.CategoryGuesser({'Featuring': ['Draco Malfoy'], 'Setting': [], 'TW': [], 'Trope': []})
        for tag, expected in (('Greek Mythology', 'Références'), ('Inspired by Taylor Swift', 'Références'),
                              ('Dark Magic', 'Lore'), ('Occlumency (Harry Potter)', 'Lore'), ('Quidditch', 'Lore'),
                              ('Healing', 'Thèmes'), ('Unplanned Pregnancy', 'Thèmes'), ('Letters', 'Format'),
                              ('Textfic', 'Format'), ('Christmas', 'Setting'), ('Malfoy Manor (Harry Potter)', 'Setting'),
                              ('Forced Pregnancy', 'TW'), ('Divorced Hermione Granger & Ron Weasley', 'Ex'),
                              ('Divorced Astoria Greengrass & Draco Malfoy', 'Ex')):
            self.assertEqual(g.guess(tag), expected, tag)

    def test_unranged_and_misfiled(self):
        r = make()
        names = core.category_names({})
        cats = {'Amitiés': ['Hermione Granger & Draco Malfoy', 'Hermione Granger & Harry Potter Are Siblings'],
                'Caractérisation': [], 'Featuring': ['Hermione Granger', 'Draco Malfoy', 'Harry Potter']}
        g = core.CategoryGuesser(cats, names=names, tag_rules=r)
        all_tags = [t for ts in cats.values() for t in ts] + ['Dark Magic', 'Odd Tag', 'Greek Mythology']
        out, moves = library_pass.file_unranged(cats, all_tags, r, names, g.guess, refused=['Greek Mythology'])
        self.assertEqual(out['Lore'], ['Dark Magic'])
        self.assertNotIn('Références', out)                      # refused: left in no category
        self.assertEqual(out['Amitiés'], ['Hermione Granger & Draco Malfoy'])
        self.assertIn(('Hermione Granger & Harry Potter Are Siblings', 'Amitiés', 'Caractérisation'), moves)


class PreviewChoices(unittest.TestCase):

    def test_rename_becomes_an_alias_line(self):
        lines = library_pass.alias_lines({'Must Read': 'Recommended', 'Winky | Crouch Family House-Elf': 'Winky'})
        self.assertEqual(lines, ['Recommended = Must Read', 'Winky = "Winky | Crouch Family House-Elf"'])
        r = rules.TagRules(rules.DEFAULT_ALIASES + '\n'.join(lines), CHARACTERS)
        self.assertEqual(r.normalize('Must Read')[0], 'Recommended')

    def test_move_tags(self):
        cats = {'Trope': ['Must Read', 'Slow Burn'], 'Featuring': ['Must Read']}
        moved = library_pass.move_tags(cats, {'Must Read': "Notes d'auteur", 'Slow Burn': ''})
        self.assertEqual(moved, {'Trope': [], 'Featuring': [], "Notes d'auteur": ['Must Read']})


class Idempotence(unittest.TestCase):

    def test_a_second_pass_changes_nothing(self):
        r = make()
        tags = ['Book', 'Draco M.', 'Ron Weasley(mentioned)', 'Past Draco Malfoy/Astoria Greengrass', 'Soft Draco',
                'Crookshanks (Harry Potter)', 'Draco Malfoy', 'Mentioned Dobby (Harry Potter)', 'slowburn']
        once, changes = r.normalize_tags(tags)
        self.assertEqual(once, ['Ebook', 'Draco Malfoy', 'Ron Weasley (mentioned)', 'Astoria Greengrass/Draco Malfoy (past)',
                                'Soft Draco Malfoy', 'Crookshanks', 'Dobby (mentioned)', 'Slow Burn'])
        self.assertEqual(len(changes), 8)
        self.assertEqual(r.normalize_tags(once), (once, []))


class LibraryPass(unittest.TestCase):

    def test_places_of_lore(self):
        g = core.CategoryGuesser({'Setting': [], 'Lore': []}, [], [], core.category_names({}), rules.TagRules()).guess
        for tag, cat in (('Ministry of Magic', 'Setting'), ("St Mungo's Hospital", 'Setting'), ('Gringotts Wizarding Bank', 'Setting'),
                         ('Room of Requirement', 'Setting'), ('Ministry of Magic Ball', 'Setting'), ('Wizengamot', 'Lore'),
                         ('The Ministry of Magic Is Corrupt', 'Lore'), ("St. Mungo's Healers", 'Lore'), ('Aurors', 'Lore')):
            self.assertEqual(g(tag), cat, tag)

    def test_similar(self):
        counts = {'Enemies to Lovers': 225, 'Slow Burn': 100, 'Soul Bond': 48, 'Crucio | Cruciatus Curse': 11,
                  'Hermione Granger/Draco Malfoy': 1500, 'Breeding': 20, 'Mature': 394, 'Angst': 372,
                  'Tom Riddle | Voldemort': 85, 'Hogwarts Seventh Year': 9, 'Mutual Pining': 182}
        sim = rules.Similar(counts, rules.TagRules('', CHARACTERS + ['Voldemort']))
        first = lambda t: [o for o, _ in sim.find(t)][:1]
        self.assertEqual(first('Enemies to Lovres'), ['Enemies to Lovers'])        # a typo
        self.assertEqual(first('Mutual Pinning'), ['Mutual Pining'])
        self.assertEqual(first('Slowburn'), ['Slow Burn'])                          # the spelling
        self.assertEqual(first('Soul Bonds'), ['Soul Bond'])
        self.assertEqual(first('Cruciatus Curse'), ['Crucio | Cruciatus Curse'])    # a form of the AO3 tag
        for tag in ('Hermione Granger & Draco Malfoy', 'Branding', 'Nature', 'Angsty', 'Voldemort',
                    'Hogwarts Sixth Year'):
            self.assertEqual(sim.find(tag), [], tag)

    def test_first_names(self):
        r = rules.TagRules(rules.DEFAULT_ALIASES + rules.FIRST_NAMES, CHARACTERS + ['Narcissa Black Malfoy', 'Theodore Nott',
                                                                             'Ginny Weasley', 'Lucius Malfoy', 'Blaise Zabini', 'Harry',
                                                                             'Harry Potter'])
        self.assertEqual(r.normalize('Supportive Narcissa')[0], 'Supportive Narcissa Black Malfoy')
        self.assertEqual(r.normalize('Supportive Theo')[0], 'Supportive Theodore Nott')       # a short form
        self.assertEqual(r.normalize('Lucius/Narcissa')[0], 'Lucius Malfoy/Narcissa Black Malfoy')
        for tag in ('Save Theo', 'Except Lucius', "Don't Touch Severus", 'Harry/Ginny', 'Background Harry/Ginny', 'Ginny/Blaise Background'):
            self.assertEqual(r.normalize(tag)[0], tag, tag)        # a sentence, or a side left half done

    def test_relationship_suffix(self):
        r = rules.TagRules(rules.DEFAULT_ALIASES, CHARACTERS)
        self.assertEqual(r.normalize('Astoria Greengrass/Draco Malfoy - Relationship (past)')[0], 'Astoria Greengrass/Draco Malfoy (past)')
        self.assertEqual(r.normalize('Secret Relationships - Relationship')[0], 'Secret Relationships')

    def test_removed(self):
        r = rules.TagRules(rules.DEFAULT_ALIASES, CHARACTERS, removed=['No Cover'])
        self.assertEqual(r.normalize_tags(['Fluff', 'no cover']), (['Fluff'], [('no cover', '', rules.KIND_REMOVED)]))

    def test_decisive_roles(self):
        for tag, role in (('Character Study', core.CAT_FORMAT), ('Slice of Life', core.CAT_GENRE), ('Romance', core.CAT_GENRE), ('Murder Mystery', core.CAT_GENRE), ('Introspection', core.CAT_FORMAT),
                          ('Extended Epilogue', core.CAT_FORMAT), ('Yes It\'s First Person', core.CAT_POV),
                          ('Touch of Unreliable Narrator', core.CAT_POV), ('Tumblr Prompt', core.CAT_CREDITS),
                          ('Not Epilogue Compliant', None), ('Epilogue Babies', None), ('Study of Ancient Runes', None)):
            self.assertEqual(core.decisive_role(tag), role, tag)

    def test_pov(self):
        r = rules.TagRules(rules.DEFAULT_ALIASES + rules.FIRST_NAMES, CHARACTERS + ['Theodore Nott'])
        for tag in ('Draco POV', "Draco's POV", 'Draco Malfoy POV', 'Draco Malfoy Perspective', 'POV Draco'):
            self.assertEqual(r.normalize(tag)[0], 'POV Draco Malfoy', tag)
        self.assertEqual(r.normalize("Theo's POV")[0], 'POV Theodore Nott')
        for tag in ('Eventual Draco POV', 'POV Multiple', 'POV Third Person', 'Split POV'):
            self.assertEqual(r.normalize(tag)[0], tag, tag)          # no name: as it is
        self.assertEqual(core.decisive_role('Eventual Multiple POV'), core.CAT_POV)
        self.assertIsNone(core.decisive_role('Sexual Assault of a POV Character'))

    def test_character_sentence(self):
        r = rules.TagRules(rules.DEFAULT_ALIASES + rules.FIRST_NAMES, CHARACTERS + ['Pansy Parkinson', 'Theodore Nott',
                                                                             'Andromeda Black Tonks', 'Everyone Else'])
        for tag in ('Pansy Shows up Late in the Game but with Purpose', "Hermione Isn't Exactly Sure What to Make of Him",
                    'Theo Is a Dramatic Pain in the Ass', "Draco's Veela Is a Bit of a Perv"):
            self.assertTrue(r.character_sentence(tag), tag)
        for tag in ('Theo Will Not Die I Promise', 'Ron Is Dead to Us', 'Hermione Is a Mess but Trust the Author',
                    'Andromeda Black Malfoy', 'Everyone Else Can See It Except for Them',
                    'Hermione Granger/Cormac McLaggen Kind of in the Beginning'):
            self.assertFalse(r.character_sentence(tag), tag)

    def test_qualifier_article(self):
        r = rules.TagRules('The Golden Trio = Golden Trio', CHARACTERS + ['The Golden Trio'])
        self.assertEqual(r.normalize('Supportive Golden Trio')[0], 'Supportive Golden Trio')
        self.assertEqual(r.normalize('Permanently Broken Golden Trio')[0], 'Permanently Broken Golden Trio')
        self.assertEqual(r.normalize('Golden Trio')[0], 'The Golden Trio')

    def test_original_character_sides(self):
        r = rules.TagRules('Original Characters = Original Character | Original Character(s)', CHARACTERS + ['Original Characters'])
        for tag in ('Original Character/Original Character', 'Theodore Nott/Original Character(s)'):
            self.assertEqual(r.normalize(tag)[0], tag, tag)

    def test_alternate_universe_form(self):
        r = rules.TagRules('AU - War = War AU', CHARACTERS)
        for tag in ('AU - War', 'War AU', 'Alternate Universe- War', 'AU-War'):
            self.assertEqual(r.normalize(tag)[0], 'Alternate Universe - War', tag)
        self.assertEqual(r.normalize('Alternate Universe - Muggle'), ('Alternate Universe - Muggle', None))

    def test_pass_urls(self):
        r = rules.TagRules('', CHARACTERS)
        books = [{'id': 1, 'title': 'A', 'authors': '', 'tags': ['Fanfiction'], 'words': None},
                 {'id': 2, 'title': 'B', 'authors': '', 'tags': ['Ebook'], 'words': None},
                 {'id': 3, 'title': 'C', 'authors': '', 'tags': ['Fanfiction'], 'words': None}]
        urls = {1: ('https://archiveofourown.org/works/1', 'AO3'), 2: ('https://archiveofourown.org/works/2', 'AO3'),
                3: (None, None)}
        names = core.category_names({})
        p = library_pass.plan(books, {}, r, names, names, {'short_max': 50000, 'long_max': 250000}, urls=urls)
        self.assertEqual([(b['id'], b['url_new']) for b in p['books']], [(1, 'https://archiveofourown.org/works/1')])
        self.assertEqual((p['counts']['url'], p['counts']['url_site:AO3'], p['counts']['url_none']), (1, 1, 1))

    def test_pass_sorts(self):
        r = rules.TagRules('', CHARACTERS)
        books = [{'id': 1, 'title': 'The A', 'authors': 'X', 'author_list': ['X'], 'tags': [], 'words': None},
                 {'id': 2, 'title': 'B', 'authors': 'A, B', 'author_list': ['A, B'], 'tags': [], 'words': None}]
        sorts = {1: {'sort': ('The A', 'A, The')}, 2: {'author_sort': ('A, B', 'A & B')}}
        names = core.category_names({})
        p = library_pass.plan(books, {}, r, names, names, {'short_max': 50000, 'long_max': 250000}, sorts=sorts)
        got = {b['id']: b['sort_new'] for b in p['books']}
        self.assertEqual(got[1], {'sort': ('The A', 'A, The')})
        self.assertEqual(got[2], {})   # its authors change: Calibre writes their sort itself
        self.assertEqual(p['counts']['sorts'], 1)

    def test_false_fandoms(self):
        r = rules.TagRules('Dramione = Dramione - Fandom | Hermione/Draco - Fandom\nDraco Malfoy = Draco Malfoy - Fandom', CHARACTERS)
        books = [{'id': 1, 'title': 'A', 'authors': '', 'tags': ['Dramione - Fandom', 'Draco Malfoy - Fandom'], 'words': None},
                 {'id': 2, 'title': 'B', 'authors': '', 'tags': ['Harry Potter - J. K. Rowling', 'Hermione/Draco - Fandom',
                                                                 'Dramione'], 'words': None}]
        cats = {'Univers': ['Harry Potter - J. K. Rowling', 'Dramione - Fandom', 'Draco Malfoy - Fandom',
                            'Hermione/Draco - Fandom'], 'Ship': ['Dramione'], 'Featuring': ['Draco Malfoy']}
        names = core.category_names({})
        p = library_pass.plan(books, cats, r, names, names, {'short_max': 50000, 'long_max': 250000})
        after = {b['id']: b['after'] for b in p['books']}
        self.assertEqual(after[1], ['Dramione', 'Draco Malfoy', 'Harry Potter - J. K. Rowling'])   # left without fandom
        self.assertEqual(after[2], ['Harry Potter - J. K. Rowling', 'Dramione'])                   # already has one
        self.assertNotIn('Dramione - Fandom', p['categories']['Univers'])

    def test_merge_earlier_name(self):
        lp = library_pass
        cats = {'Ex': ['A/B (past)'], 'Relations passées': ['Divorced C & D', 'A/B (past)'], 'Trope': []}
        renames = lp.category_renames(cats, {'past': 'Ex'}, {'past': 'Ex', 'trope': 'Trope'},
                                      {'past': ['Relations passées']})
        self.assertEqual(renames, [('Relations passées', 'Ex')])
        self.assertEqual(lp.merge_renamed(cats, renames), {'Ex': ['A/B (past)', 'Divorced C & D'], 'Trope': []})


    NAMES = core.category_names({})
    APPLIED = dict(core.FORMER_CATEGORY_NAMES)
    PREFS = dict(core.DEFAULT_PREFS)

    def test_plan(self):
        r = make()
        books = [
            {'id': 1, 'title': 'A fic', 'authors': 'x', 'words': 30000, 'chapters': 3,
             'tags': ['Fanfiction', 'Draco M.', 'Ron Weasley (mentioned)', 'Past Astoria Greengrass/Draco Malfoy', 'Short']},
            {'id': 2, 'title': 'A novel', 'authors': 'y', 'words': 120000, 'chapters': None, 'tags': ['Book']},
            {'id': 3, 'title': 'Uncounted', 'authors': 'z', 'words': None, 'chapters': None, 'tags': ['Book']},
            {'id': 4, 'title': 'Untouched', 'authors': 'w', 'words': 5000, 'chapters': 1, 'tags': ['Fanfiction', 'Draco M.']},
        ]
        books[0]['tags'].append('Pansy Parkinson/Ron Weasley - Freeform')
        categories = {'Featuring': ['Draco M.', 'Draco Malfoy', 'Ron Weasley (mentioned)'], 'Smut': ['Oral Sex'],
                      'AO3': ['Pansy Parkinson/Ron Weasley - Freeform'],
                      'Relations': ['Past Astoria Greengrass/Draco Malfoy'], 'Type': ['Book', 'Fanfiction'],
                      'Trigger Warnings': []}
        plan = library_pass.plan(books, categories, r, self.NAMES, self.APPLIED, self.PREFS,
                                 counted={3: (40000, 'fr', True)}, skip={4})
        by_id = {b['id']: b for b in plan['books']}
        self.assertEqual(sorted(by_id), [1, 2, 3])
        self.assertEqual(by_id[2]['after'], ['Ebook', 'Novel'])
        self.assertEqual((by_id[3]['after'], by_id[3]['words_new']), (['Ebook', 'Short'], 40000))
        self.assertIn('langue par défaut', by_id[3]['note'])
        self.assertEqual(by_id[1]['length'], None)
        self.assertEqual(sorted(plan['renames']), [('Smut', 'Spice'), ('Trigger Warnings', 'TW')])
        cats = plan['categories']
        self.assertEqual(cats['Spice'], ['Oral Sex'])
        self.assertEqual(cats['Mentionnés'], ['Ron Weasley (mentioned)'])
        self.assertEqual(cats['Ex'], ['Astoria Greengrass/Draco Malfoy (past)'])
        self.assertNotIn('Ron Weasley (mentioned)', cats['Featuring'])
        # "Draco M." is still carried by the unticked book 4: it stays in its category
        self.assertIn('Draco M.', cats['Featuring'])
        self.assertEqual(cats['Type'], ['Fanfiction', 'Ebook'])
        # freed of " - Freeform", a relation goes to the relations, not to AO3
        self.assertEqual((cats['AO3'], cats['Relations']), ([], ['Pansy Parkinson/Ron Weasley']))
        self.assertEqual(sorted(plan['created']), ['Ex', 'Mentionnés'])
        self.assertEqual(plan['counts']['books'], 3)


if __name__ == '__main__':
    loader = unittest.TestLoader()
    suite = unittest.TestSuite(loader.loadTestsFromTestCase(c) for c in (
        Aliases, Mentions, Past, Precisions, Qualifiers, Relations, AuthorNotes, Freeform, TitleCase, Friendships, NewCategories, PreviewChoices, Idempotence, LibraryPass))
    sys.exit(not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful())
