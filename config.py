#!/usr/bin/env python
# "Fanfic Tagger" plugin: settings (Preferences > Plugins > Fanfic Tagger > Customize).

import os

from calibre.gui2 import choose_dir
from calibre.utils.config import JSONConfig
from qt.core import (
    QCheckBox, QFormLayout, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QSpinBox,
    QTabWidget, QVBoxLayout, QWidget,
)

from calibre_plugins.fanfic_tagger import core, rules

prefs = JSONConfig('plugins/fanfic_tagger')
prefs.defaults['import_folder'] = ''       # empty = "epub" folder next to the library
prefs.defaults['recycle'] = True           # after import, send the added EPUBs to the recycle bin
prefs.defaults['words_column'] = '#words'  # custom column for the word count ('' = none)
prefs.defaults['chapters_column'] = '#chapters'  # custom column (integer) for the published chapters
prefs.defaults['complete_column'] = '#complete'  # custom column (yes/no): is the fic finished?
prefs.defaults['popularity_column'] = '#popularity'  # custom column (rating): the fic's popularity, 1 to 5 stars
prefs.defaults['stats_column'] = '#stats'  # custom column (text): its readers' numbers ("kudos 288 · bookmarks 87")
prefs.defaults['popularity_after_import'] = True  # read the popularity of the fics just imported
# the safety copies made before a library pass (about 12 MB each), with Calibre's other backups
prefs.defaults['backup_folder'] = os.path.join(os.path.expanduser('~'), 'Documents', 'Sauvegardes Calibre', 'fanfic-tagger')
prefs.defaults['backups_kept'] = 3
prefs.defaults['default_publisher'] = ''   # for a book that has no publisher ('' = leave it empty)
prefs.defaults['categorize'] = True        # after tagging, propose a category for the tags that are in none
# {tag: role} decided one by one for the tags no rule recognizes (a category for each)
prefs.defaults['tag_roles'] = {}
# tags taken off every book by the library pass (an obsolete marker)
prefs.defaults['removed_tags'] = []
# merges decided ahead, offered already chosen in the library pass's preview: {variant: tag to keep}
prefs.defaults['proposed_merges'] = {}
prefs.defaults['category_rules'] = (        # the user's own rules, before the built-in ones
    '# Une règle par ligne : motif = Catégorie. Le motif est une expression régulière, sans tenir compte des majuscules.\n'
    '# Exemple : ^Hogwarts \\w+ Year$ = Setting\n')
prefs.defaults['aliases'] = rules.DEFAULT_ALIASES            # spelling variants -> reference form
prefs.defaults['author_aliases'] = core.DEFAULT_AUTHOR_ALIASES  # authors written otherwise -> one name
prefs.defaults['fandom_precisions'] = rules.DEFAULT_FANDOM_PRECISIONS  # removed from the characters' names
prefs.defaults['fandom_everywhere'] = rules.DEFAULT_FANDOM_EVERYWHERE  # removed from every tag
prefs.defaults['fandom_exceptions'] = rules.DEFAULT_FANDOM_EXCEPTIONS  # characters whose precision is kept
prefs.defaults['acronyms'] = rules.DEFAULT_ACRONYMS  # kept in capitals in a respelled qualifier
prefs.defaults['title_case'] = True        # a capital at each word of every tag
prefs.defaults['case_exceptions'] = rules.DEFAULT_CASE_EXCEPTIONS  # spellings the capitals rule leaves alone
prefs.defaults['reorder_relations'] = True  # write a relation's names in their usual order in the library
prefs.defaults['auto_rules'] = True        # apply the spelling rules whenever a book's tags change
prefs.defaults['category_names'] = {}      # {role: name}, completed by core.DEFAULT_CATEGORY_NAMES
# the names the categories have in Calibre: when a setting differs, the library pass renames them
prefs.defaults['category_names_applied'] = dict(core.FORMER_CATEGORY_NAMES)
for key, value in core.DEFAULT_PREFS.items():
    prefs.defaults[key] = value


def category_names():
    return core.category_names(prefs['category_names'])


def publish():
    '''Writes what other programs read in fanfic_tagger.json, even if never changed: the column
    names, and the plugin's vocabulary with the thresholds that decide it.'''
    for key in ('words_column', 'chapters_column', 'complete_column', 'popularity_column', 'stats_column'):
        if key not in prefs:
            prefs[key] = prefs.defaults[key]
    vocabulary = core.vocabulary(core_prefs(), category_names())
    if prefs.get('vocabulary') != vocabulary:
        prefs['vocabulary'] = vocabulary


def core_prefs():
    return {key: prefs[key] for key in core.DEFAULT_PREFS}


def tag_rules(characters=(), relation_counts=None):
    '''The spelling rules as set (rules.TagRules).'''
    return rules.TagRules(prefs['aliases'], characters, prefs['fandom_precisions'], prefs['fandom_exceptions'],
                          relation_counts, prefs['reorder_relations'], core.FORMER_TAGS, prefs['acronyms'],
                          [label for label, _ in core.parse_ships(prefs['ships'])], prefs['title_case'],
                          prefs['case_exceptions'], prefs['fandom_everywhere'], prefs['removed_tags'])


publish()


def import_folder(library_path):
    '''Folder where downloaded EPUBs land.'''
    if prefs['import_folder']:
        return prefs['import_folder']
    return os.path.join(os.path.dirname(os.path.normpath(library_path)), 'epub')


def text_box(text, height=120):
    box = QPlainTextEdit(text)
    box.setMinimumHeight(height)
    return box


def note(text):
    label = QLabel(text)
    label.setWordWrap(True)
    return label


class ConfigWidget(QWidget):

    def __init__(self):
        QWidget.__init__(self)
        tabs = QTabWidget(self)
        QVBoxLayout(self).addWidget(tabs)
        tabs.addTab(self.general_tab(), 'Général')
        tabs.addTab(self.ships_tab(), 'Ships')
        tabs.addTab(self.spelling_tab(), 'Variantes')
        tabs.addTab(self.categories_tab(), 'Catégories')
        self.setMinimumSize(760, 620)

    def general_tab(self):
        w = QWidget()
        f = QFormLayout(w)
        self.folder = QLineEdit(prefs['import_folder'])
        self.folder.setPlaceholderText('vide : dossier « epub » à côté de la bibliothèque')
        self.folder.setMinimumWidth(380)
        b = QPushButton('Parcourir…')
        b.clicked.connect(self.browse)
        h = QHBoxLayout()
        h.addWidget(self.folder)
        h.addWidget(b)
        f.addRow('Dossier à importer :', h)

        self.recycle = QCheckBox('Après l\'import, envoyer à la corbeille les EPUB ajoutés')
        self.recycle.setChecked(prefs['recycle'])
        f.addRow('', self.recycle)

        self.words_column = QLineEdit(prefs['words_column'])
        self.words_column.setToolTip('Nom de recherche de la colonne personnalisée à remplir avec le nombre de mots. Vide : aucune.')
        f.addRow('Colonne du nombre de mots :', self.words_column)
        self.chapters_column = QLineEdit(prefs['chapters_column'])
        self.chapters_column.setToolTip('Colonne personnalisée (nombre entier) des chapitres publiés. Vide : aucune.')
        f.addRow('Colonne du nombre de chapitres :', self.chapters_column)
        self.complete_column = QLineEdit(prefs['complete_column'])
        self.complete_column.setToolTip('Colonne personnalisée (oui/non) : la fic est-elle terminée ? Vide : aucune.')
        f.addRow('Colonne « fic terminée » :', self.complete_column)
        self.popularity_column = QLineEdit(prefs['popularity_column'])
        self.popularity_column.setToolTip('Colonne personnalisée (type Note) : popularité de la fic, de 1 à 5 étoiles, '
                                          'par rang parmi les fics du même site. Vide : aucune.')
        f.addRow('Colonne de la popularité :', self.popularity_column)
        self.stats_column = QLineEdit(prefs['stats_column'])
        self.stats_column.setToolTip('Colonne personnalisée (texte) : chiffres des lecteurs, « kudos 288 · bookmarks 87 · '
                                     'commentaires 100 » (AO3) ou « favs · follows · reviews » (FanFiction.net).')
        f.addRow('Colonne des statistiques :', self.stats_column)
        self.popularity_after_import = QCheckBox('Après un import, lire la popularité des fics ajoutées (AO3 : en arrière-plan)')
        self.popularity_after_import.setChecked(prefs['popularity_after_import'])
        f.addRow('', self.popularity_after_import)

        self.default_publisher = QLineEdit(prefs['default_publisher'])
        self.default_publisher.setPlaceholderText('vide : ne rien remplir')
        self.default_publisher.setToolTip(f"Donné aux livres étiquetés « {core.TYPE_BOOK} » qui n'ont pas d'éditeur. "
                                          'Un éditeur existant n\'est jamais remplacé.')
        f.addRow('Éditeur par défaut (livres) :', self.default_publisher)

        self.backup_folder = QLineEdit(prefs['backup_folder'])
        self.backup_folder.setToolTip('Où le passage sur toute la bibliothèque range sa copie de sécurité (la base, les '
                                      'catégories et leurs icônes, ces réglages), avant d\'écrire.')
        self.backup_folder.setMinimumWidth(380)
        b = QPushButton('Parcourir…')
        b.clicked.connect(self.browse_backups)
        h = QHBoxLayout()
        h.addWidget(self.backup_folder)
        h.addWidget(b)
        f.addRow('Copies de sécurité :', h)
        self.backups_kept = QSpinBox()
        self.backups_kept.setRange(1, 100)
        self.backups_kept.setValue(prefs['backups_kept'])
        self.backups_kept.setSuffix(' dernières')
        self.backups_kept.setToolTip('Les plus anciennes sont supprimées après chaque nouvelle copie (environ 12 Mo chacune).')
        f.addRow('Copies gardées :', self.backups_kept)

        self.short_max = self.threshold(prefs['short_max'])
        f.addRow(f'« {core.LENGTH_SHORT} » jusqu\'à :', self.short_max)
        self.long_max = self.threshold(prefs['long_max'])
        f.addRow(f'« {core.LENGTH_LONG} » jusqu\'à (au-delà : « {core.LENGTH_HUGE} ») :', self.long_max)
        return w

    def ships_tab(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.addWidget(note('Ships, un par ligne : <b>Étiquette = Personnage / Personnage</b>. '
                         'L\'ordre des lignes est l\'ordre de priorité quand une fic en contient plusieurs. '
                         '« | » sépare les variantes d\'un nom.'))
        self.ships = text_box(prefs['ships'], 260)
        v.addWidget(self.ships)
        return w

    def spelling_tab(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.addWidget(note('Variantes d\'écriture, une forme de référence par ligne : <b>Référence = variante | variante</b>. '
                         'Chaque variante est remplacée par sa référence dans les tags des livres. Une variante qui '
                         'contient elle-même « | » s\'écrit entre guillemets. Seules les écritures d\'un même tag '
                         'se remplacent : ni « / » contre « & », ni deux tags voisins.'))
        self.aliases = text_box(prefs['aliases'], 220)
        v.addWidget(self.aliases)
        g = QGridLayout()
        g.addWidget(note('Précisions retirées des noms de personnages, une par ligne (<i>Nagini (Harry Potter)</i> → '
                         '<i>Nagini</i>). Le suffixe « - Character » est toujours retiré.'), 0, 0)
        g.addWidget(note('Exceptions : personnages qui gardent leur précision (deux univers, un même nom, ou un nom '
                         'qui seul serait un mot courant), écrits en entier.'), 0, 1)
        self.precisions = text_box(prefs['fandom_precisions'], 80)
        self.exceptions = text_box(prefs['fandom_exceptions'], 80)
        g.addWidget(self.precisions, 1, 0)
        g.addWidget(self.exceptions, 1, 1)
        v.addLayout(g)
        self.everywhere = QLineEdit(prefs['fandom_everywhere'].strip().replace('\n', ' | '))
        self.everywhere.setToolTip('Fandoms dont la précision est retirée de tous les tags, pas seulement des '
                                   'personnages (« Occlumency (Harry Potter) » → « Occlumency »), séparés par « | ». '
                                   'Les exceptions ci-dessus gardent la leur.')
        h = QHBoxLayout()
        h.addWidget(QLabel('Retirée de tous les tags :'))
        h.addWidget(self.everywhere)
        v.addLayout(h)
        self.acronyms = QLineEdit(prefs['acronyms'])
        self.acronyms.setToolTip('Sigles gardés en capitales quand un qualificatif est réécrit '
                                 '(« ooc draco » → « OOC Draco Malfoy »), séparés par des virgules.')
        h = QHBoxLayout()
        h.addWidget(QLabel('Sigles :'))
        h.addWidget(self.acronyms)
        v.addLayout(h)
        self.title_case = QCheckBox('Une majuscule à chaque mot de chaque tag (« slow burn » → « Slow Burn »). '
                                    'Les majuscules sont seulement ajoutées, jamais retirées : un tag d\'AO3 déjà '
                                    'écrit avec les siennes ne change pas.')
        self.title_case.setChecked(prefs['title_case'])
        v.addWidget(self.title_case)
        self.case_exceptions = QLineEdit(prefs['case_exceptions'].strip().replace('\n', ' | '))
        self.case_exceptions.setToolTip('Tags que la règle des majuscules ne touche jamais, séparés par « | » '
                                        '(tags d\'AO3 écrits exprès avec une minuscule, comme « Dom/sub »).')
        h2 = QHBoxLayout()
        h2.addWidget(QLabel('Écritures gardées telles quelles :'))
        h2.addWidget(self.case_exceptions)
        v.addLayout(h2)
        self.reorder = QCheckBox('Écrire les noms d\'une relation dans leur ordre habituel dans la bibliothèque '
                                 '(Draco Malfoy/Hermione Granger → Hermione Granger/Draco Malfoy)')
        self.reorder.setChecked(prefs['reorder_relations'])
        v.addWidget(self.reorder)
        self.auto_rules = QCheckBox('Réappliquer ces règles dès que les tags d\'un livre changent '
                                    '(FanFicFare, « Télécharger les métadonnées »…)')
        self.auto_rules.setChecked(prefs['auto_rules'])
        v.addWidget(self.auto_rules)
        v.addWidget(note('Auteurs écrits autrement, un nom de référence par ligne : <b>Référence = variante | variante</b> '
                         '(« A &amp; B » en référence : plusieurs auteurs). Les coauteurs collés par Calibre '
                         '(« A| B| C ») sont toujours séparés, et « Nom| Prénom » d\'un Ebook remis à l\'endroit.'))
        self.author_aliases = text_box(prefs['author_aliases'], 70)
        v.addWidget(self.author_aliases)
        return w

    def categories_tab(self):
        w = QWidget()
        v = QVBoxLayout(w)
        self.categorize = QCheckBox('Après l\'étiquetage, proposer une catégorie aux tags qui ne sont dans aucune')
        self.categorize.setChecked(prefs['categorize'])
        v.addWidget(self.categorize)
        v.addWidget(note('Noms des catégories de Calibre où le plugin range les tags. Après un changement, '
                         '« Appliquer les règles à toute la bibliothèque » renomme la catégorie dans Calibre.'))
        g = QGridLayout()
        names = category_names()
        self.names = {}
        for i, role in enumerate(core.DEFAULT_CATEGORY_NAMES):
            edit = QLineEdit(names[role])
            edit.setPlaceholderText(core.DEFAULT_CATEGORY_NAMES[role])
            self.names[role] = edit
            # (a long description wraps instead of squeezing the name's field)
            edit.setMinimumWidth(170)
            lbl = QLabel(core.CATEGORY_ROLE_LABELS[role] + ' :')
            lbl.setWordWrap(True)
            g.addWidget(lbl, i // 2, (i % 2) * 2)
            g.addWidget(edit, i // 2, (i % 2) * 2 + 1)
        for col, stretch in ((0, 3), (1, 2), (2, 3), (3, 2)):
            g.setColumnStretch(col, stretch)
        v.addLayout(g)
        v.addWidget(note('Règles de rangement personnelles, appliquées avant les règles intégrées : '
                         '<b>motif = Catégorie</b> (expression régulière). La catégorie doit exister dans Calibre.'))
        self.category_rules = text_box(prefs['category_rules'], 90)
        v.addWidget(self.category_rules)
        return w

    def threshold(self, value):
        s = QSpinBox()
        s.setRange(1000, 10000000)
        s.setSingleStep(10000)
        s.setSuffix(' mots')
        s.setValue(value)
        return s

    def browse(self):
        d = choose_dir(self, 'fanfic-tagger-import-folder', 'Dossier des EPUB à importer')
        if d:
            self.folder.setText(d)

    def browse_backups(self):
        d = choose_dir(self, 'fanfic-tagger-backup-folder', 'Dossier des copies de sécurité')
        if d:
            self.backup_folder.setText(d)

    def save_settings(self):
        prefs['import_folder'] = self.folder.text().strip()
        prefs['backup_folder'] = self.backup_folder.text().strip() or prefs.defaults['backup_folder']
        prefs['backups_kept'] = self.backups_kept.value()
        prefs['recycle'] = self.recycle.isChecked()
        prefs['words_column'] = self.words_column.text().strip()
        prefs['chapters_column'] = self.chapters_column.text().strip()
        prefs['complete_column'] = self.complete_column.text().strip()
        prefs['popularity_column'] = self.popularity_column.text().strip()
        prefs['stats_column'] = self.stats_column.text().strip()
        prefs['popularity_after_import'] = self.popularity_after_import.isChecked()
        prefs['default_publisher'] = self.default_publisher.text().strip()
        prefs['categorize'] = self.categorize.isChecked()
        prefs['category_rules'] = self.category_rules.toPlainText().strip() + '\n'
        prefs['short_max'] = self.short_max.value()
        prefs['long_max'] = max(self.long_max.value(), self.short_max.value())
        prefs['ships'] = self.ships.toPlainText().strip() + '\n'
        prefs['aliases'] = self.aliases.toPlainText().strip() + '\n'
        prefs['author_aliases'] = self.author_aliases.toPlainText().strip() + '\n'
        prefs['fandom_precisions'] = self.precisions.toPlainText().strip() + '\n'
        prefs['fandom_exceptions'] = self.exceptions.toPlainText().strip() + '\n'
        prefs['fandom_everywhere'] = '\n'.join(x.strip() for x in self.everywhere.text().split('|') if x.strip()) + '\n'
        prefs['acronyms'] = self.acronyms.text().strip()
        prefs['title_case'] = self.title_case.isChecked()
        prefs['case_exceptions'] = '\n'.join(x.strip() for x in self.case_exceptions.text().split('|') if x.strip()) + '\n'
        prefs['reorder_relations'] = self.reorder.isChecked()
        prefs['auto_rules'] = self.auto_rules.isChecked()
        prefs['category_names'] = {role: edit.text().strip() or core.DEFAULT_CATEGORY_NAMES[role]
                                   for role, edit in self.names.items()}
        publish()
