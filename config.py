#!/usr/bin/env python
# "Fanfic Tagger" plugin: settings (Preferences > Plugins > Fanfic Tagger > Customize).

import os

from calibre.gui2 import choose_dir
from calibre.utils.config import JSONConfig
from qt.core import QCheckBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QSpinBox, QWidget

from calibre_plugins.fanfic_tagger import core

prefs = JSONConfig('plugins/fanfic_tagger')
prefs.defaults['import_folder'] = ''       # empty = "epub" folder next to the library
prefs.defaults['recycle'] = True           # after import, send the added EPUBs to the recycle bin
prefs.defaults['words_column'] = '#words'  # custom column for the word count ('' = none)
prefs.defaults['chapters_column'] = '#chapters'  # custom column (integer) for the published chapters
prefs.defaults['complete_column'] = '#complete'  # custom column (yes/no): is the fic finished?
prefs.defaults['default_publisher'] = ''   # for a "Book" that has no publisher ('' = leave it empty)
prefs.defaults['categorize'] = True        # after tagging, propose a category for the tags that are in none
prefs.defaults['category_rules'] = (        # the user's own rules, before the built-in ones
    '# Une règle par ligne : motif = Catégorie. Le motif est une expression régulière, sans tenir compte des majuscules.\n'
    '# Exemple : ^Hogwarts \\w+ Year$ = Setting\n')
for key, value in core.DEFAULT_PREFS.items():
    prefs.defaults[key] = value
# other programs read the column names in fanfic_tagger.json: write them there even if never changed
for key in ('words_column', 'chapters_column', 'complete_column'):
    if key not in prefs:
        prefs[key] = prefs.defaults[key]


def core_prefs():
    return {key: prefs[key] for key in core.DEFAULT_PREFS}


def import_folder(library_path):
    '''Folder where downloaded EPUBs land.'''
    if prefs['import_folder']:
        return prefs['import_folder']
    return os.path.join(os.path.dirname(os.path.normpath(library_path)), 'epub')


class ConfigWidget(QWidget):

    def __init__(self):
        QWidget.__init__(self)
        f = QFormLayout(self)

        self.folder = QLineEdit(prefs['import_folder'], self)
        self.folder.setPlaceholderText('vide : dossier « epub » à côté de la bibliothèque')
        self.folder.setMinimumWidth(380)
        b = QPushButton('Parcourir…', self)
        b.clicked.connect(self.browse)
        h = QHBoxLayout()
        h.addWidget(self.folder)
        h.addWidget(b)
        f.addRow('Dossier à importer :', h)

        self.recycle = QCheckBox('Après l\'import, envoyer à la corbeille les EPUB ajoutés', self)
        self.recycle.setChecked(prefs['recycle'])
        f.addRow('', self.recycle)

        self.words_column = QLineEdit(prefs['words_column'], self)
        self.words_column.setToolTip('Nom de recherche de la colonne personnalisée à remplir avec le nombre de mots. Vide : aucune.')
        f.addRow('Colonne du nombre de mots :', self.words_column)

        self.chapters_column = QLineEdit(prefs['chapters_column'], self)
        self.chapters_column.setToolTip('Colonne personnalisée (nombre entier) des chapitres publiés. Vide : aucune.')
        f.addRow('Colonne du nombre de chapitres :', self.chapters_column)

        self.complete_column = QLineEdit(prefs['complete_column'], self)
        self.complete_column.setToolTip('Colonne personnalisée (oui/non) : la fic est-elle terminée ? Vide : aucune.')
        f.addRow('Colonne « fic terminée » :', self.complete_column)

        self.default_publisher = QLineEdit(prefs['default_publisher'], self)
        self.default_publisher.setPlaceholderText('vide : ne rien remplir')
        self.default_publisher.setToolTip("Donné aux livres étiquetés « Book » qui n'ont pas d'éditeur. Un éditeur existant n'est jamais remplacé.")
        f.addRow('Éditeur par défaut (livres) :', self.default_publisher)

        self.categorize = QCheckBox('Après l\'étiquetage, proposer une catégorie aux tags qui ne sont dans aucune', self)
        self.categorize.setChecked(prefs['categorize'])
        f.addRow('Catégories :', self.categorize)
        f.addRow(QLabel('Règles de rangement personnelles, appliquées avant les règles intégrées : '
                        '<b>motif = Catégorie</b> (expression régulière). La catégorie doit exister dans Calibre.'))
        self.category_rules = QPlainTextEdit(prefs['category_rules'], self)
        self.category_rules.setMinimumHeight(90)
        f.addRow(self.category_rules)

        self.short_max = self.threshold(prefs['short_max'])
        f.addRow(f'« {core.LENGTH_SHORT} » jusqu\'à :', self.short_max)
        self.long_max = self.threshold(prefs['long_max'])
        f.addRow(f'« {core.LENGTH_LONG} » jusqu\'à (au-delà : « {core.LENGTH_HUGE} ») :', self.long_max)

        f.addRow(QLabel('Ships, un par ligne : <b>Étiquette = Personnage / Personnage</b>. '
                        'L\'ordre des lignes est l\'ordre de priorité quand une fic en contient plusieurs. '
                        '« | » sépare les variantes d\'un nom.'))
        self.ships = QPlainTextEdit(prefs['ships'], self)
        self.ships.setMinimumSize(560, 260)
        f.addRow(self.ships)

    def threshold(self, value):
        s = QSpinBox(self)
        s.setRange(1000, 10000000)
        s.setSingleStep(10000)
        s.setSuffix(' mots')
        s.setValue(value)
        return s

    def browse(self):
        d = choose_dir(self, 'fanfic-tagger-import-folder', 'Dossier des EPUB à importer')
        if d:
            self.folder.setText(d)

    def save_settings(self):
        prefs['import_folder'] = self.folder.text().strip()
        prefs['recycle'] = self.recycle.isChecked()
        prefs['words_column'] = self.words_column.text().strip()
        prefs['chapters_column'] = self.chapters_column.text().strip()
        prefs['complete_column'] = self.complete_column.text().strip()
        prefs['default_publisher'] = self.default_publisher.text().strip()
        prefs['categorize'] = self.categorize.isChecked()
        prefs['category_rules'] = self.category_rules.toPlainText().strip() + '\n'
        prefs['short_max'] = self.short_max.value()
        prefs['long_max'] = max(self.long_max.value(), self.short_max.value())
        prefs['ships'] = self.ships.toPlainText().strip() + '\n'
