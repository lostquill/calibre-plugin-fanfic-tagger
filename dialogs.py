#!/usr/bin/env python
# "Fanfic Tagger" plugin: its windows. The text shown to the user is in French.

from qt.core import (
    QBrush, QColor, QComboBox, QDialog, QDialogButtonBox, QLabel, QLineEdit, QPlainTextEdit, Qt, QTableWidget,
    QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

from calibre_plugins.fanfic_tagger import core, rules

NAME = 'Fanfic Tagger'
TO_CHECK = QColor('#e0a030')
# preview columns
C_CHECK, C_TITLE, C_AUTHOR, C_TYPE, C_SHIP, C_RATING, C_LENGTH, C_ERA, C_WORDS, C_CHAPTERS, C_YEAR, C_REPLACE, C_NOTES = range(13)
FAMILY_COLUMNS = {C_TYPE: 'type', C_SHIP: 'ship', C_RATING: 'rating', C_LENGTH: 'length', C_ERA: 'era'}
# the families that are left empty for a book
BOOK_UNUSED = ('ship', 'rating', 'era')
# the replacements written out in a cell, beyond which only their number is
SHOWN_CHANGES = 2
# the "Tri par" fields of Calibre
SORT_LABELS = {'sort': 'tri par titre', 'author_sort': 'tri par auteur'}


def changes_text(changes):
    '''(cell text, tooltip) for a list of (old, new, kind).'''
    lines = [f'{old} → {new or "(retiré)"}' for old, new, _ in changes]
    if len(lines) <= SHOWN_CHANGES:
        text = ' ; '.join(lines)
    else:
        text = f'{len(lines)} remplacements'
    return text, '\n'.join(lines)


# in a "Vers" list: in no category at all
REMOVED = '(aucune catégorie)'


def edit_item(text=''):
    item = QTableWidgetItem(text)
    item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsEditable)
    item.setToolTip('Double-cliquez pour écrire un nouveau nom')
    return item


def text_item(text, tooltip=None):
    item = QTableWidgetItem(text)
    item.setFlags(Qt.ItemFlag.ItemIsEnabled)
    item.setToolTip(tooltip if tooltip is not None else text)
    return item


def check_item(checked=True):
    item = QTableWidgetItem()
    item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
    item.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
    return item


def buttons(dialog, ok, cancel):
    bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dialog)
    bb.button(QDialogButtonBox.StandardButton.Ok).setText(ok)
    bb.button(QDialogButtonBox.StandardButton.Cancel).setText(cancel)
    bb.accepted.connect(dialog.accept)
    bb.rejected.connect(dialog.reject)
    return bb


def label(text, parent):
    w = QLabel(text, parent)
    w.setWordWrap(True)
    return w


def table(parent, rows, headers):
    t = QTableWidget(rows, len(headers), parent)
    t.setHorizontalHeaderLabels(headers)
    t.verticalHeader().setVisible(False)
    t.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
    return t


# in a "Proche de" list: the new tag stays as it is
KEEP = '(garder tel quel)'
SIMILAR_HELP = ('Tags qui ressemblent à un tag déjà dans la bibliothèque : le même écrit autrement, une des formes '
                'd\'un tag d\'AO3, ou une faute de frappe. Par défaut le tag est gardé tel quel ; choisissez un tag dans '
                '« Proche de » pour le fusionner dedans. Une fusion s\'ajoute à la table des variantes (la même variante '
                'sera réécrite d\'elle-même la prochaine fois) ; un tag gardé ne sera plus proposé. Les fusions '
                'issues de la relecture de la bibliothèque sont déjà choisies : remettez « (garder tel quel) » sur '
                'celles qui ne disent pas la même chose.')


class SimilarTable(QTableWidget):
    '''The tags close to another one, each with a list to keep it or merge it into a close tag.
    items: [(tag, its books, [(close tag, its books, why)])].'''

    def __init__(self, items, parent=None):
        QTableWidget.__init__(self, len(items), 4, parent)
        self.items = items
        self.setHorizontalHeaderLabels(['Tag', 'Livres', 'Proche de', 'Pourquoi'])
        self.verticalHeader().setVisible(False)
        self.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        for i, (tag, count, close, *chosen) in enumerate(items):
            self.setItem(i, 0, text_item(tag))
            self.setItem(i, 1, text_item(str(count)))
            cb = QComboBox(self)
            cb.addItem(KEEP)
            for other, n, _ in close:
                cb.addItem(f'{other} ({n} livre{"s" if n > 1 else ""})', other)
            cb.wheelEvent = lambda ev: ev.ignore()
            if chosen and chosen[0]:
                cb.setCurrentIndex(1)       # a merge decided ahead: undone by choosing to keep the tag
            self.setCellWidget(i, 2, cb)
            self.setItem(i, 3, text_item(close[0][2]))
            cb.currentIndexChanged.connect(
                lambda index, row=i, close=close: self.item(row, 3).setText(close[max(0, index - 1)][2]))
        self.resizeColumnsToContents()
        self.setColumnWidth(0, min(360, max(200, self.columnWidth(0))))
        self.setColumnWidth(2, min(420, max(260, self.columnWidth(2))))
        self.horizontalHeader().setStretchLastSection(True)

    def choices(self):
        '''({tag: close tag it is merged into}, [tags kept as they are]).'''
        merges, kept = {}, []
        for i, item in enumerate(self.items):
            tag = item[0]
            target = self.cellWidget(i, 2).currentData()
            if target:
                merges[tag] = target
            else:
                kept.append(tag)
        return merges, kept


def search_box(table, parent):
    '''A field that shows only the rows of the table holding what is typed, in any column (the text of
    a list too: a category in "Vers", a choice in "Proche de").'''
    box = QLineEdit(parent)
    box.setPlaceholderText('Rechercher dans la liste…')
    box.setClearButtonEnabled(True)

    def show(text):
        text = text.strip().lower()
        for row in range(table.rowCount()):
            cells = []
            for col in range(table.columnCount()):
                item, widget = table.item(row, col), table.cellWidget(row, col)
                if item is not None:
                    cells.append(item.text())
                if isinstance(widget, QComboBox):
                    cells.append(widget.currentText())
            table.setRowHidden(row, bool(text) and text not in ' '.join(cells).lower())

    box.textChanged.connect(show)
    return box


def page(widget, text=''):
    '''A tab: a line of explanation above a list, with its search field.'''
    w = QWidget()
    v = QVBoxLayout(w)
    if text:
        v.addWidget(label(text, w))
    if isinstance(widget, QTableWidget):
        v.addWidget(search_box(widget, w))
    v.addWidget(widget)
    return w


class PreviewDialog(QDialog):
    '''Proposed tags, one row per book. Each tag can be corrected in its drop-down list; the
    orange cells are the ones the plugin could not determine with certainty. The replacements
    of the spelling rules are shown too; unticking a book leaves it untouched.'''

    def __init__(self, rows, cp, filing=0, parent=None, similar=()):
        '''similar: the new tags of these books close to a tag of the library (see SimilarTable).'''
        QDialog.__init__(self, parent)
        self.setWindowTitle(f'{NAME} : étiquettes proposées')
        self.rows = rows
        ships = [lbl for lbl, _ in core.parse_ships(cp['ships'])]
        options = {C_TYPE: core.TYPES, C_SHIP: ships, C_RATING: core.RATINGS, C_ERA: core.ERAS, C_LENGTH: core.LENGTHS}

        l = QVBoxLayout(self)
        n_doubts = sum(1 for row in rows if row['result']['doubts'])
        n_changes = sum(len(row['changes']) for row in rows)
        msg = f'{len(rows)} livre(s).'
        if n_doubts:
            msg += f' <b>{n_doubts} à vérifier</b> : les cases orange sont incertaines ou vides.'
        msg += ' Les étiquettes sont ajoutées à celles du livre ; décochez une ligne pour ne pas y toucher.'
        if n_changes:
            msg += f'<br>{n_changes} tag(s) réécrits par les règles de variantes (colonne Remplacements).'
        if similar:
            msg += (f'<br><b>{len(similar)} nouveau(x) tag(s)</b> ressemblent à un tag déjà dans la bibliothèque : '
                    'gardez-les ou fusionnez-les (onglet « Tags proches »).')
        if filing:
            msg += f'<br>Ensuite : <b>{filing} tag(s) à ranger</b> dans les catégories, dans une seconde fenêtre.'
        l.addWidget(label(msg, self))

        t = self.table = table(self, len(rows), ['', 'Titre', 'Auteur', 'Type', 'Ship', 'Rating', 'Longueur', 'Époque',
                                                 'Mots', 'Chapitres', 'Publié', 'Remplacements', 'Remarques'])
        for i, row in enumerate(rows):
            res = row['result']
            t.setItem(i, C_CHECK, check_item())
            words = '' if not res['words'] else f"{res['words']:,}".replace(',', ' ') + ('' if res['words_exact'] else ' (≈)')
            chapters = str(res['chapters'] or '')
            if res['complete'] is not None:
                chapters = ', '.join(x for x in (chapters, 'terminée' if res['complete'] else 'en cours') if x)
            for col, text in ((C_TITLE, row['title']), (C_AUTHOR, row['authors']), (C_WORDS, words), (C_CHAPTERS, chapters),
                              (C_YEAR, str(res['year'] or '')), (C_NOTES, ' ; '.join(res['notes']))):
                t.setItem(i, col, text_item(text))
            t.setItem(i, C_REPLACE, text_item(*changes_text(row['changes'])))
            relationships = res.get('relationships')
            if relationships:
                t.item(i, C_NOTES).setToolTip('Relations de la fic :\n' + '\n'.join(relationships))
            for col, family in FAMILY_COLUMNS.items():
                cb = QComboBox(t)
                cb.addItem('')
                cb.addItems(options[col])
                value = res[family]
                if col == C_SHIP:
                    cb.setEditable(True)  # a ship missing from the list can be typed in
                    # (an editable list is drawn as a text field: give it the colour of the other lists)
                    cb.lineEdit().setStyleSheet('QLineEdit { background: palette(button); color: palette(button-text); }')
                    if relationships:
                        cb.setToolTip('Relations de la fic :\n' + '\n'.join(relationships))
                if value and cb.findText(value) < 0:
                    cb.addItem(value)
                cb.setCurrentIndex(max(0, cb.findText(value)))
                if family in res['doubts']:
                    cb.setStyleSheet(f'QComboBox {{ border: 2px solid {TO_CHECK.name()}; background: palette(button); }}')
                # the wheel must not change a tag while scrolling through the table
                cb.wheelEvent = lambda ev: ev.ignore()
                t.setCellWidget(i, col, cb)
            # a book has no ship, rating nor era: their lists follow the type chosen on the row
            self.type_changed(i, res['type'])
            t.cellWidget(i, C_TYPE).currentTextChanged.connect(lambda text, row=i: self.type_changed(row, text))
            if res['doubts']:
                t.item(i, C_NOTES).setForeground(QBrush(TO_CHECK))
        t.resizeColumnsToContents()
        t.setColumnWidth(C_TITLE, min(320, max(160, t.columnWidth(C_TITLE))))
        t.setColumnWidth(C_AUTHOR, min(160, t.columnWidth(C_AUTHOR)))
        t.setColumnWidth(C_SHIP, max(130, t.columnWidth(C_SHIP)))
        t.setColumnWidth(C_REPLACE, min(360, t.columnWidth(C_REPLACE)))
        t.horizontalHeader().setStretchLastSection(True)
        self.similar = SimilarTable(similar, self) if similar else None
        if self.similar:
            tabs = QTabWidget(self)
            tabs.addTab(page(t), f'Livres ({len(rows)})')
            tabs.addTab(page(self.similar, SIMILAR_HELP), f'Tags proches ({len(similar)})')
            l.addWidget(tabs)
        else:
            l.addWidget(search_box(t, self))
            l.addWidget(t)
        l.addWidget(buttons(self, 'Appliquer', 'Annuler'))
        self.resize(1450, min(820, 200 + 34 * max(len(rows), 8 if similar else 0)))

    def similar_choices(self):
        '''({new tag: tag it is merged into}, [new tags kept]).'''
        return self.similar.choices() if self.similar else ({}, [])

    def type_changed(self, row, book_type):
        '''Greys the ship, rating and era of a book; gives them back to a fanfic.'''
        is_book = book_type.strip() == core.TYPE_BOOK
        for col, family in FAMILY_COLUMNS.items():
            if family in BOOK_UNUSED:
                cb = self.table.cellWidget(row, col)
                cb.setEnabled(not is_book)
                cb.setToolTip(f'Sans objet pour un livre ({core.TYPE_BOOK})' if is_book else '')

    def choices(self):
        '''[(row, {'type': ..., 'ship': ..., ...})] for the checked rows. A book's ship, rating and era
        are left out, whatever their lists hold.'''
        result = []
        for i, row in enumerate(self.rows):
            if self.table.item(i, C_CHECK).checkState() == Qt.CheckState.Checked:
                chosen = {f: self.table.cellWidget(i, col).currentText().strip() for col, f in FAMILY_COLUMNS.items()}
                if chosen['type'] == core.TYPE_BOOK:
                    chosen.update({f: '' for f in BOOK_UNUSED})
                result.append((row, chosen))
        return result


class CategoriesDialog(QDialog):
    '''Where the tags go in the categories of the Tag browser: the tags of these books that are in
    none, and the moves the rules call for (a cited character out of the characters' category).
    Only the checked rows are applied.'''

    def __init__(self, items, categories, parent=None):
        '''items: [(tag, number of books, AO3 field or None, category it leaves or '', proposed category or None)].'''
        QDialog.__init__(self, parent)
        self.setWindowTitle(f'{NAME} : rangement des tags')
        self.items = items
        l = QVBoxLayout(self)
        new = sum(1 for item in items if not item[3])
        proposed = sum(1 for item in items if item[4] and not item[3])
        moves = len(items) - new
        msg = (f'{new} tag(s) de ces livres ne sont dans aucune catégorie du navigateur d\'étiquettes ; '
               f'<b>{proposed}</b> ont une catégorie proposée.')
        if moves:
            msg += f' <b>{moves}</b> tag(s) changent de catégorie selon les règles (colonne « De »).'
        msg += ('<br>Les lignes cochées sont appliquées ; décochez une ligne ou choisissez une autre catégorie. '
                'Avec <b>Ranger</b>, les nouveaux tags non cochés sont retenus comme écartés et ne seront plus '
                'proposés. <b>Plus tard</b> ne change rien.')
        l.addWidget(label(msg, self))
        t = self.table = table(self, len(items), ['', 'Tag', 'Livres', 'Champ AO3', 'De', 'Vers'])
        for i, (tag, count, field, source, cat) in enumerate(items):
            t.setItem(i, 0, check_item(bool(cat)))
            for col, text in ((1, tag), (2, str(count)), (3, field or ''), (4, source or '')):
                t.setItem(i, col, text_item(text))
            cb = QComboBox(t)
            cb.addItem('')
            cb.addItems(sorted(set(categories) | ({cat} if cat else set()), key=str.lower))
            cb.setCurrentIndex(max(0, cb.findText(cat or '')))
            cb.wheelEvent = lambda ev: ev.ignore()
            # choosing a category ticks the row, emptying it unticks it
            cb.currentTextChanged.connect(lambda text, row=i: self.table.item(row, 0).setCheckState(
                Qt.CheckState.Checked if text else Qt.CheckState.Unchecked))
            t.setCellWidget(i, 5, cb)
        t.resizeColumnsToContents()
        t.setColumnWidth(1, min(430, max(240, t.columnWidth(1))))
        t.setColumnWidth(3, min(130, t.columnWidth(3)))
        t.setColumnWidth(4, min(200, max(90, t.columnWidth(4))))
        t.setColumnWidth(5, 200)
        t.horizontalHeader().setStretchLastSection(True)
        l.addWidget(search_box(t, self))
        l.addWidget(t)
        l.addWidget(buttons(self, 'Ranger', 'Plus tard'))
        self.resize(1100, min(820, 170 + 34 * len(items)))

    def choices(self):
        '''[(tag, category it leaves or '', category it goes to)] for the checked rows that have a category.'''
        result = []
        for i, (tag, _, _, source, _) in enumerate(self.items):
            cat = self.table.cellWidget(i, 5).currentText().strip()
            if cat and self.table.item(i, 0).checkState() == Qt.CheckState.Checked:
                result.append((tag, source if source != cat else '', cat))
        return result


class LibraryPassDialog(QDialog):
    '''Preview of "Apply the rules to the whole library": the books and what changes on each, then
    the categories. Unticking a book leaves it untouched.'''

    def __init__(self, plan, parent=None):
        QDialog.__init__(self, parent)
        self.setWindowTitle(f'{NAME} : appliquer les règles à toute la bibliothèque')
        self.plan = plan
        books = plan['books']
        l = QVBoxLayout(self)
        l.addWidget(label(summary(plan) + '<br>Rien n\'est écrit avant <b>Appliquer</b>. Décochez un livre pour ne pas y toucher.', self))
        tabs = QTabWidget(self)
        t = self.table = table(self, len(books), ['', 'Titre', 'Auteur', 'Remplacements', 'Mots', 'Longueur', 'Adresse',
                                                  'Auteurs corrigés', 'Remarques'])
        for i, b in enumerate(books):
            t.setItem(i, 0, check_item())
            words = f"{b['words_new']:,}".replace(',', ' ') if b['words_new'] else ''
            length = f"{b['length'][0] or '—'} → {b['length'][1]}" if b['length'] else ''
            t.setItem(i, 1, text_item(b['title']))
            t.setItem(i, 2, text_item(b['authors']))
            t.setItem(i, 3, text_item(*changes_text(b['changes'])))
            t.setItem(i, 4, text_item(words))
            t.setItem(i, 5, text_item(length))
            t.setItem(i, 6, text_item(b.get('url_new') or ''))
            t.setItem(i, 7, text_item('\n'.join(f'{o} → {n}' for o, n in b.get('author_changes') or [])))
            sorts = [f"{SORT_LABELS[f]} : {old} → {new}" for f, (old, new) in (b.get('sort_new') or {}).items()]
            t.setItem(i, 8, text_item('\n'.join([b['note']] * bool(b['note']) + sorts)))
        t.resizeColumnsToContents()
        t.setColumnWidth(1, min(320, max(160, t.columnWidth(1))))
        t.setColumnWidth(2, min(160, t.columnWidth(2)))
        t.setColumnWidth(3, min(520, t.columnWidth(3)))
        t.horizontalHeader().setStretchLastSection(True)
        tabs.addTab(page(t), f'Livres ({len(books)})')
        self.categories = sorted(plan['categories'], key=str.lower)
        notes_name = plan['names'][core.CAT_NOTES]
        # the categories: each move can go elsewhere, each tag can be renamed
        self.moves = list(plan['moves'])
        renames = plan['renames']
        m = self.moves_table = table(self, len(renames) + len(self.moves), ['Tag', 'De', 'Vers', 'Renommer en'])
        for i, (old, new) in enumerate(renames):
            for col, text in enumerate((f'(catégorie) {old}', old, new, '')):
                m.setItem(i, col, text_item(text))
        for i, (tag, source, target) in enumerate(self.moves, len(renames)):
            m.setItem(i, 0, text_item(tag))
            m.setItem(i, 1, text_item(source or '—'))
            m.setCellWidget(i, 2, self.category_box(m, target or REMOVED))
            m.setItem(i, 3, edit_item())
        m.resizeColumnsToContents()
        m.setColumnWidth(0, min(480, m.columnWidth(0)))
        m.setColumnWidth(2, 200)
        m.horizontalHeader().setStretchLastSection(True)
        tabs.addTab(self.tab(m, 'Où vont les tags. Changez « Vers » pour une autre catégorie (tapez un nom nouveau pour '
                                'la créer, ou choisissez « (aucune catégorie) »), ou écrivez un nom dans '
                                '« Renommer en » : le tag est renommé sur tous ses livres, et la ligne « nouveau nom = ancien nom » '
                                's\'ajoute à la table des variantes, pour durer.'), f'Catégories ({m.rowCount()})')
        # authors' notes filed elsewhere: nothing moves unless ticked
        self.notes = [(tag, cats, 'proposé') for tag, cats in plan.get('author_notes', [])] + \
            [(tag, cats, 'douteux') for tag, cats in plan.get('author_notes_doubtful', [])]
        n = self.notes_table = table(self, len(self.notes), ['', 'Tag', 'Catégorie actuelle', 'Avis', 'Vers', 'Renommer en'])
        for i, (tag, cats, opinion) in enumerate(self.notes):
            n.setItem(i, 0, check_item(False))
            for col, text in enumerate((tag, ', '.join(cats), opinion), 1):
                n.setItem(i, col, text_item(text))
            if opinion == 'douteux':
                n.item(i, 3).setForeground(QBrush(TO_CHECK))
            box = self.category_box(n, notes_name)
            # choosing a category or a new name ticks the row
            box.currentTextChanged.connect(lambda text, row=i: self.tick_note(row))
            n.setCellWidget(i, 4, box)
            n.setItem(i, 5, edit_item())
        n.itemChanged.connect(lambda item: item.column() == 5 and item.text().strip() and self.tick_note(item.row()))
        self.link_tabs()
        n.resizeColumnsToContents()
        n.setColumnWidth(1, min(480, n.columnWidth(1)))
        n.setColumnWidth(4, 200)
        n.horizontalHeader().setStretchLastSection(True)
        # (nothing to check after the first passes: the tab is shown only when it has something)
        if self.notes:
            tabs.addTab(self.tab(n, 'Tags qui semblent être des notes de l\'auteur au lecteur mais sont rangés ailleurs. '
                                    '<b>Rien n\'est déplacé sans être coché</b> : une ligne cochée va dans la catégorie de « Vers » '
                                    '(les notes d\'auteur, ou une autre), sous le nom de « Renommer en » s\'il est rempli. '
                                    '« Douteux » : avertissement ou description sur un ton de note, à laisser en principe.'),
                        f"Notes d'auteur à valider ({len(self.notes)})")
        self.similar = SimilarTable(plan.get('similar', []), self) if plan.get('similar') else None
        if self.similar:
            tabs.addTab(page(self.similar, SIMILAR_HELP + ' Seuls les tags rares (sur 1 ou 2 livres) proches d\'un tag '
                             'plus utilisé sont proposés.'), f"Tags proches ({len(plan['similar'])})")
        l.addWidget(tabs)
        l.addWidget(buttons(self, 'Appliquer', 'Annuler'))
        self.resize(1300, 800)

    def similar_choices(self):
        '''({tag: tag it is merged into}, [tags kept]).'''
        return self.similar.choices() if self.similar else ({}, [])

    def link_tabs(self):
        '''A tag in both tabs has one decision: its "Vers" and its new name follow from one tab to the other.'''
        offset = len(self.plan['renames'])
        move_rows = {tag: i for i, (tag, _, _) in enumerate(self.moves, offset)}
        note_rows = {tag: i for i, (tag, _, _) in enumerate(self.notes)}
        self.syncing = False

        def sync(action):
            if not self.syncing:
                self.syncing = True
                try:
                    action()
                finally:
                    self.syncing = False

        for tag in set(move_rows) & set(note_rows):
            m, n = move_rows[tag], note_rows[tag]
            move_box, note_box = self.moves_table.cellWidget(m, 2), self.notes_table.cellWidget(n, 4)
            move_box.currentTextChanged.connect(lambda text, box=note_box: sync(lambda: box.setCurrentText(text)))
            note_box.currentTextChanged.connect(lambda text, box=move_box: sync(lambda: box.setCurrentText(text)))
            self.pairs = getattr(self, 'pairs', {})
            self.pairs[('m', m)], self.pairs[('n', n)] = ('n', n), ('m', m)
        self.moves_table.itemChanged.connect(lambda item: self.sync_name('m', item, sync))
        self.notes_table.itemChanged.connect(lambda item: self.sync_name('n', item, sync))

    def sync_name(self, side, item, sync):
        '''A new name typed in one tab, written in the other for the same tag.'''
        column = 3 if side == 'm' else 5
        other = getattr(self, 'pairs', {}).get((side, item.row()))
        if item.column() != column or other is None:
            return
        table, col = (self.notes_table, 5) if other[0] == 'n' else (self.moves_table, 3)
        sync(lambda: table.item(other[1], col).setText(item.text()))

    def tab(self, widget, text):
        return page(widget, text)

    def category_box(self, parent, current):
        '''A list of the categories, in which a new one can be typed (it is then created), and
        "(aucune catégorie)".'''
        cb = QComboBox(parent)
        cb.setEditable(True)
        cb.addItems([REMOVED] + self.categories)
        if cb.findText(current) < 0:
            cb.addItem(current)
        cb.setCurrentIndex(cb.findText(current))
        cb.wheelEvent = lambda ev: ev.ignore()
        return cb

    def tick_note(self, row):
        self.notes_table.item(row, 0).setCheckState(Qt.CheckState.Checked)

    def renames(self):
        '''{tag: its new name} typed in either tab (a note's only when its row is ticked).'''
        result = {}
        offset = len(self.plan['renames'])
        for i, (tag, _, _) in enumerate(self.moves, offset):
            new = self.moves_table.item(i, 3).text().strip()
            if new and new != tag:
                result[tag] = new
        for i, (tag, _, _) in enumerate(self.notes):
            new = self.notes_table.item(i, 5).text().strip()
            if new and new != tag and self.notes_table.item(i, 0).checkState() == Qt.CheckState.Checked:
                result[tag] = new
        return result

    def targets(self):
        '''{tag: category} where the user sent a tag of the categories tab elsewhere than proposed
        ('' : in no category).'''
        result = {}
        offset = len(self.plan['renames'])
        for i, (tag, _, target) in enumerate(self.moves, offset):
            chosen = self.moves_table.cellWidget(i, 2).currentText().strip()
            chosen = '' if chosen == REMOVED else chosen
            if chosen != (target or ''):
                result[tag] = chosen
        return result

    def notes_chosen(self):
        '''{tag: category} for the ticked rows of the authors' notes tab.'''
        result = {}
        for i, (tag, _, _) in enumerate(self.notes):
            chosen = self.notes_table.cellWidget(i, 4).currentText().strip()
            if self.notes_table.item(i, 0).checkState() == Qt.CheckState.Checked and chosen:
                result[tag] = '' if chosen == REMOVED else chosen
        return result

    def skipped(self):
        '''ids of the unticked books'''
        return {b['id'] for i, b in enumerate(self.plan['books'])
                if self.table.item(i, 0).checkState() != Qt.CheckState.Checked}


def summary(plan):
    '''What a library pass does, in a few lines (HTML).'''
    c = plan['counts']
    parts = [f"<b>{c['replaced']}</b> tag(s) remplacé(s) sur <b>{c['books']}</b> livre(s)"]
    kinds = [f"{c[k]} {lbl}" for k, lbl in rules.KIND_LABELS.items() if c.get(k)]
    if kinds:
        parts.append(' ; '.join(kinds))
    if c.get('words'):
        parts.append(f"{c['words']} nombre(s) de mots compté(s)"
                     + (f" (dont {c['default_language']} avec la langue par défaut)" if c.get('default_language') else ''))
    if c.get('length'):
        parts.append(f"{c['length']} tag(s) de longueur posé(s)")
    if c.get('authors'):
        parts.append(f"{c['authors']} livre(s) aux auteurs corrigés (coauteurs séparés, noms fusionnés)")
    if c.get('sorts'):
        parts.append(f"{c['sorts']} livre(s) au « Tri par titre » ou « Tri par auteur » remis comme Calibre l'écrit")
    sites = sorted(((k.split(':', 1)[1], n) for k, n in c.items() if k.startswith('url_site:') and n), key=lambda x: -x[1])
    if sites or c.get('url_none'):
        parts.append(f"{c.get('url', 0)} adresse(s) de l'œuvre ajoutée(s)"
                     + (' (' + ', '.join(f'{s} {n}' for s, n in sites) + ')' if sites else '')
                     + (f" ; {c['url_none']} fanfic(s) sans adresse trouvée" if c.get('url_none') else ''))
    if plan['renames']:
        parts.append('catégories renommées : ' + ', '.join(f'{a} → {b}' for a, b in plan['renames']))
    if plan['created']:
        parts.append('catégories créées : ' + ', '.join(plan['created']))
    if plan.get('similar'):
        parts.append(f"{len(plan['similar'])} tag(s) rare(s) proche(s) d'un tag plus utilisé, à garder ou fusionner")
    if plan['moves']:
        parts.append(f"{len(plan['moves'])} rangement(s) ou déplacement(s) de tags dans les catégories"
                     + (f", dont {c['proposed']} catégorie(s) proposée(s) aux tags qui n'en avaient pas" if c.get('proposed') else ''))
    return '<br>'.join(parts)


class PopularityReportDialog(QDialog):
    '''The fics whose readers' numbers could not be read: title, address, why. A double click opens
    the work's page.'''

    def __init__(self, text, rows, parent=None):
        QDialog.__init__(self, parent)
        self.setWindowTitle(f'{NAME} : popularité')
        l = QVBoxLayout(self)
        l.addWidget(label(text + '.<br><br>Pour une fic réservée aux membres d\'AO3, vous pouvez recopier ses chiffres '
                          'dans la colonne « Statistiques », sous la forme « kudos 288 · bookmarks 87 · commentaires 100 » : '
                          'sa note est alors calculée, et elle n\'est plus listée ici. Double-clic : ouvrir la page.', self))
        t = self.table = table(self, len(rows), ['Titre', 'Adresse', 'Raison'])
        for i, (title, url, why) in enumerate(rows):
            t.setItem(i, 0, text_item(title))
            t.setItem(i, 1, text_item(url))
            t.setItem(i, 2, text_item(why))
        t.resizeColumnsToContents()
        t.setColumnWidth(0, min(360, t.columnWidth(0)))
        t.horizontalHeader().setStretchLastSection(True)
        t.cellDoubleClicked.connect(lambda row, _: self.open(rows[row][1]))
        l.addWidget(page(t))
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        bb.rejected.connect(self.reject)
        l.addWidget(bb)
        self.resize(1000, 500)

    def open(self, url):
        from calibre.gui2 import open_url
        from qt.core import QUrl
        open_url(QUrl(url))


class JournalDialog(QDialog):
    '''The journal of the automatic replacements, most recent last.'''

    def __init__(self, text, parent=None):
        QDialog.__init__(self, parent)
        self.setWindowTitle(f'{NAME} : journal des remplacements')
        l = QVBoxLayout(self)
        box = QPlainTextEdit(text or 'Aucun remplacement pour le moment.', self)
        box.setReadOnly(True)
        l.addWidget(box)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        bb.rejected.connect(self.reject)
        l.addWidget(bb)
        self.resize(900, 600)
        box.moveCursor(box.textCursor().MoveOperation.End)
