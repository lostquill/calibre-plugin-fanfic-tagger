#!/usr/bin/env python
# "Fanfic Tagger" plugin: toolbar button, menu, folder import, preview window.
# Identifiers and comments are in English; the text shown to the user is in French.

import collections
import datetime
import os
import shutil
import subprocess
import sys
import time
import traceback

from calibre.gui2 import choose_dir, choose_files, error_dialog, info_dialog, question_dialog
from calibre.gui2.actions import InterfaceAction
from qt.core import (
    QApplication, QBrush, QColor, QComboBox, QDialog, QDialogButtonBox, QLabel, QMenu, QProgressDialog, Qt,
    QTableWidget, QTableWidgetItem, QToolButton, QVBoxLayout,
)

from calibre_plugins.fanfic_tagger import core
from calibre_plugins.fanfic_tagger.config import core_prefs, import_folder, prefs

NAME = 'Fanfic Tagger'
# library preference: the tags shown for the categories and left out on purpose, never proposed again
LEFT_OUT_PREF = 'fanfic_tagger_left_out_tags'
# preview columns
C_CHECK, C_TITLE, C_AUTHOR, C_TYPE, C_SHIP, C_RATING, C_LENGTH, C_ERA, C_WORDS, C_CHAPTERS, C_YEAR, C_NOTES = range(12)
FAMILY_COLUMNS = {C_TYPE: 'type', C_SHIP: 'ship', C_RATING: 'rating', C_LENGTH: 'length', C_ERA: 'era'}
TO_CHECK = QColor('#e0a030')
HTML_EXTENSIONS = ('.html', '.htm')
# what counts as a chapter heading in an AO3 HTML download (also used for the table of contents)
AO3_CHAPTERS = "//h:h2[@class='toc-heading' or @class='heading']"


MOBI_FORMATS = ('MOBI', 'ORIGINAL_MOBI', 'AZW3', 'AZW')


def mobi_info(path):
    '''What a MOBI file says about the fic (same result as core.read_epub).'''
    from calibre.ebooks.mobi.reader.mobi6 import MobiReader
    from calibre.utils.logging import Log
    reader = MobiReader(path, Log())
    reader.extract_text()
    markup = reader.mobi_html
    if isinstance(markup, bytes):
        markup = markup.decode('utf-8', 'replace')
    return core.read_markup([markup[:400000]])


def pump(seconds):
    '''Lets the interface draw itself for a moment.'''
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        QApplication.processEvents()
        time.sleep(0.01)


def ao3_metadata(meta):
    '''Calibre metadata for an AO3 HTML download (meta: result of core.read_ao3_html).'''
    from calibre.ebooks.metadata.book.base import Metadata
    from calibre.utils.date import utc_tz
    from calibre.utils.localization import canonicalize_lang
    mi = Metadata(meta['title'], meta['authors'])
    mi.tags = meta['tags']
    mi.publisher = 'Archive of Our Own'
    if meta['summary']:
        mi.comments = meta['summary']
    lang = canonicalize_lang(meta['language']) if meta['language'] else None
    if lang:
        mi.languages = [lang]
    if meta['series']:
        mi.series, mi.series_index = meta['series'], float(meta['series_index'] or 1)
    if meta['published']:
        y, m, d = (int(x) for x in meta['published'].split('-'))
        mi.pubdate = datetime.datetime(y, m, d, 12, tzinfo=utc_tz)
    if meta['url']:
        mi.set_identifier('url', meta['url'])
    return mi


def convert_html(path, mi, progress):
    '''Converts an AO3 HTML download to EPUB with Calibre's own converter, in a separate
    process so the interface stays alive. Returns the path of a temporary EPUB carrying the
    metadata `mi`, or None if the user cancelled.'''
    from calibre.ebooks.metadata.meta import set_metadata
    from calibre.ptempfile import PersistentTemporaryFile
    exe = os.path.join(os.path.dirname(sys.executable), 'ebook-convert' + ('.exe' if sys.platform == 'win32' else ''))
    if not os.path.exists(exe):
        exe = shutil.which('ebook-convert') or exe
    with PersistentTemporaryFile(suffix='.epub') as f:
        dest = f.name
    with PersistentTemporaryFile(suffix='.log') as f:
        log_path = f.name
    args = [exe, path, dest, '--input-encoding', 'utf-8', '--title', mi.title, '--authors', ' & '.join(mi.authors),
            '--chapter', AO3_CHAPTERS, '--level1-toc', AO3_CHAPTERS]
    flags = 0x08000000 if sys.platform == 'win32' else 0  # no console window
    try:
        with open(log_path, 'wb') as log:
            p = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, creationflags=flags)
            if progress is not None:
                progress.show()  # a conversion always takes a few seconds
            while p.poll() is None:
                QApplication.processEvents()
                if progress is not None and progress.wasCanceled():
                    p.kill()
                    p.wait()
                    os.remove(dest)
                    return None
                time.sleep(0.05)
        if p.returncode != 0 or not os.path.getsize(dest):
            with open(log_path, 'rb') as log:
                tail = log.read().decode('utf-8', 'replace')[-3000:]
            os.remove(dest)
            raise RuntimeError('ebook-convert failed:\n' + tail)
    finally:
        try:
            os.remove(log_path)
        except OSError:
            pass
    with open(dest, 'r+b') as f:
        set_metadata(f, mi, 'epub')
    return dest


class PreviewDialog(QDialog):
    '''Proposed tags, one row per book. Each tag can be corrected in its drop-down list; the
    orange cells are the ones the plugin could not determine with certainty.'''

    def __init__(self, rows, cp, parent=None):
        QDialog.__init__(self, parent)
        self.setWindowTitle(f'{NAME} : étiquettes proposées')
        self.rows = rows
        ships = [label for label, _ in core.parse_ships(cp['ships'])]
        options = {
            C_TYPE: core.TYPES, C_SHIP: ships, C_RATING: core.RATINGS, C_ERA: core.ERAS,
            C_LENGTH: [core.LENGTH_ONESHOT, core.LENGTH_SHORT, core.LENGTH_LONG, core.LENGTH_HUGE],
        }

        l = QVBoxLayout(self)
        n_doubts = sum(1 for row in rows if row['result']['doubts'])
        msg = f'{len(rows)} livre(s).'
        if n_doubts:
            msg += f' <b>{n_doubts} à vérifier</b> : les cases orange sont incertaines ou vides.'
        msg += ' Les étiquettes sont ajoutées à celles du livre ; décochez une ligne pour ne pas y toucher.'
        label = QLabel(msg, self)
        label.setWordWrap(True)
        l.addWidget(label)

        t = self.table = QTableWidget(len(rows), 12, self)
        t.setHorizontalHeaderLabels(['', 'Titre', 'Auteur', 'Type', 'Ship', 'Rating', 'Longueur', 'Époque', 'Mots', 'Chapitres', 'Publié', 'Remarques'])
        t.verticalHeader().setVisible(False)
        t.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        for i, row in enumerate(rows):
            res = row['result']
            check = QTableWidgetItem()
            check.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            check.setCheckState(Qt.CheckState.Checked)
            t.setItem(i, C_CHECK, check)
            words = '' if not res['words'] else f"{res['words']:,}".replace(',', ' ') + ('' if res['words_exact'] else ' (≈)')
            chapters = str(res['chapters'] or '')
            if res['complete'] is not None:
                chapters = ', '.join(x for x in (chapters, 'terminée' if res['complete'] else 'en cours') if x)
            for col, text in ((C_TITLE, row['title']), (C_AUTHOR, row['authors']), (C_WORDS, words), (C_CHAPTERS, chapters),
                              (C_YEAR, str(res['year'] or '')), (C_NOTES, ' ; '.join(res['notes']))):
                item = QTableWidgetItem(text)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled)
                item.setToolTip(text)
                t.setItem(i, col, item)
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
            if res['doubts']:
                t.item(i, C_NOTES).setForeground(QBrush(TO_CHECK))
        t.resizeColumnsToContents()
        t.setColumnWidth(C_TITLE, min(320, max(160, t.columnWidth(C_TITLE))))
        t.setColumnWidth(C_AUTHOR, min(160, t.columnWidth(C_AUTHOR)))
        t.setColumnWidth(C_SHIP, max(130, t.columnWidth(C_SHIP)))
        t.horizontalHeader().setStretchLastSection(True)
        l.addWidget(t)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, self)
        bb.button(QDialogButtonBox.StandardButton.Ok).setText('Appliquer')
        bb.button(QDialogButtonBox.StandardButton.Cancel).setText('Annuler')
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        l.addWidget(bb)
        self.resize(1350, min(820, 190 + 34 * len(rows)))

    def choices(self):
        '''[(row, {'type': ..., 'ship': ..., ...})] for the checked rows.'''
        result = []
        for i, row in enumerate(self.rows):
            if self.table.item(i, C_CHECK).checkState() == Qt.CheckState.Checked:
                result.append((row, {f: self.table.cellWidget(i, col).currentText().strip() for col, f in FAMILY_COLUMNS.items()}))
        return result


class CategoriesDialog(QDialog):
    '''Tags of the tagged books that are in no category of the Tag browser, each with a proposed
    category. Only the checked rows are added.'''

    def __init__(self, items, categories, parent=None):
        '''items: [(tag, number of books, AO3 field or None, proposed category or None)].'''
        QDialog.__init__(self, parent)
        self.setWindowTitle(f'{NAME} : rangement des nouveaux tags')
        self.items = items
        l = QVBoxLayout(self)
        proposed = sum(1 for item in items if item[3])
        label = QLabel(f'{len(items)} nouveau(x) tag(s) de ces livres ne sont dans aucune catégorie du navigateur '
                       f'd\'étiquettes. <b>{proposed}</b> ont une catégorie proposée. Les lignes cochées y seront ajoutées ; '
                       'décochez une ligne ou choisissez une autre catégorie.<br>Avec <b>Ranger</b>, les tags non cochés '
                       'sont retenus comme écartés et ne seront plus proposés. <b>Plus tard</b> ne change rien.', self)
        label.setWordWrap(True)
        l.addWidget(label)
        t = self.table = QTableWidget(len(items), 5, self)
        t.setHorizontalHeaderLabels(['', 'Tag', 'Livres', 'Champ AO3', 'Catégorie'])
        t.verticalHeader().setVisible(False)
        t.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        for i, (tag, count, field, cat) in enumerate(items):
            check = QTableWidgetItem()
            check.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            check.setCheckState(Qt.CheckState.Checked if cat else Qt.CheckState.Unchecked)
            t.setItem(i, 0, check)
            for col, text in ((1, tag), (2, str(count)), (3, field or '')):
                item = QTableWidgetItem(text)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled)
                item.setToolTip(text)
                t.setItem(i, col, item)
            cb = QComboBox(t)
            cb.addItem('')
            cb.addItems(categories)
            cb.setCurrentIndex(max(0, cb.findText(cat or '')))
            cb.wheelEvent = lambda ev: ev.ignore()
            # choosing a category ticks the row, emptying it unticks it
            cb.currentTextChanged.connect(lambda text, row=i: self.table.item(row, 0).setCheckState(
                Qt.CheckState.Checked if text else Qt.CheckState.Unchecked))
            t.setCellWidget(i, 4, cb)
        t.resizeColumnsToContents()
        t.setColumnWidth(1, min(430, max(240, t.columnWidth(1))))
        t.setColumnWidth(3, min(130, t.columnWidth(3)))
        t.setColumnWidth(4, 200)
        t.horizontalHeader().setStretchLastSection(True)
        l.addWidget(t)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, self)
        bb.button(QDialogButtonBox.StandardButton.Ok).setText('Ranger')
        bb.button(QDialogButtonBox.StandardButton.Cancel).setText('Plus tard')
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        l.addWidget(bb)
        self.resize(1000, min(820, 170 + 34 * len(items)))

    def choices(self):
        '''{category: [tag, ...]} for the checked rows that have a category.'''
        result = {}
        for i, (tag, _, _, _) in enumerate(self.items):
            cat = self.table.cellWidget(i, 4).currentText().strip()
            if cat and self.table.item(i, 0).checkState() == Qt.CheckState.Checked:
                result.setdefault(cat, []).append(tag)
        return result


class FanficTaggerAction(InterfaceAction):
    name = NAME
    action_spec = (NAME, None, 'Étiqueter les fanfictions sélectionnées : ship, rating, longueur, époque', None)
    popup_type = QToolButton.ToolButtonPopupMode.MenuButtonPopup
    action_type = 'current'
    dont_add_to = frozenset(['context-menu-device'])

    def genesis(self):
        icon = get_icons('images/icon.png', NAME)  # noqa: F821 (provided by Calibre to plugin modules)
        self.qaction.setIcon(icon)
        self.qaction.triggered.connect(self.tag_selection)
        m = QMenu(self.gui)
        self.qaction.setMenu(m)
        self.create_menu_action(m, 'fanfic-tagger-tag', 'Étiqueter les livres sélectionnés', icon=icon,
                                triggered=self.tag_selection)
        self.create_menu_action(m, 'fanfic-tagger-import', 'Importer le dossier (EPUB, HTML d\'AO3), puis étiqueter',
                                icon='add_book.png', triggered=lambda: self.import_books())
        self.create_menu_action(m, 'fanfic-tagger-import-other', 'Importer un autre dossier, puis étiqueter',
                                icon='document_open.png', triggered=self.import_other_folder)
        self.create_menu_action(m, 'fanfic-tagger-import-files', 'Importer des fichiers, puis étiqueter',
                                icon='mimetypes/epub.png', triggered=self.import_files)
        m.addSeparator()
        self.create_menu_action(m, 'fanfic-tagger-configure', 'Configurer…', icon='config.png', triggered=self.configure)

    def configure(self):
        self.interface_action_base_plugin.do_user_config(self.gui)

    # ------------------------------------------------------------ tagging

    def tag_selection(self):
        ids = self.gui.library_view.get_selected_ids()
        if not ids:
            return error_dialog(self.gui, NAME, 'Aucun livre sélectionné.', show=True)
        self.tag_books(ids)

    def column(self, db, setting, datatypes):
        '''The custom column named in the settings, if it exists and has a suitable type.'''
        col = prefs[setting]
        if col and col in db.field_metadata.all_field_keys() and db.field_metadata[col]['datatype'] in datatypes:
            return col
        return None

    def words_column(self, db):
        return self.column(db, 'words_column', ('int', 'float'))

    def chapter_columns(self, db):
        '''{'chapters': column or None, 'complete': column or None}'''
        return {'chapters': self.column(db, 'chapters_column', ('int',)),
                'complete': self.column(db, 'complete_column', ('bool',))}

    def read_book(self, db, book_id):
        '''(path of the EPUB or None, what the book's file says about the fic or None).'''
        path = next((db.format_abspath(book_id, f) for f in ('EPUB', 'ORIGINAL_EPUB') if db.has_format(book_id, f)), None)
        try:
            if path:
                return path, core.read_epub(path)
            # no EPUB: the front page is read from the MOBI, without converting it
            mobi = next((db.format_abspath(book_id, f) for f in MOBI_FORMATS if db.has_format(book_id, f)), None)
            if mobi:
                return None, mobi_info(mobi)
        except Exception:
            traceback.print_exc()
        return path, None

    def analyse(self, ids):
        db = self.gui.current_db.new_api
        cp = core_prefs()
        col = self.words_column(db)
        progress = QProgressDialog('Lecture des EPUB…', 'Annuler', 0, len(ids), self.gui)
        progress.setWindowTitle(NAME)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(600)
        rows = []
        for n, book_id in enumerate(ids):
            progress.setValue(n)
            QApplication.processEvents()
            if progress.wasCanceled():
                return None
            mi = db.get_metadata(book_id)
            path, info = self.read_book(db, book_id)
            year = getattr(mi.pubdate, 'year', 0) or 0
            existing = {'publisher': mi.publisher, 'tags': list(mi.tags or ()), 'year': year if year > 1000 else None,
                        'words': db.field_for(col, book_id) if col else None}
            if info and not info['words'] and not existing['words'] and (info['source'] or core.source_from_publisher(mi.publisher)):
                try:
                    existing['words'] = core.count_words(path)
                except Exception:
                    traceback.print_exc()
            result = core.compute_tags(info, existing, cp)
            if not path and info is None and result['type'] == core.TYPE_FANFIC:
                result['notes'].insert(0, 'ni EPUB ni MOBI lisible : seules les données de Calibre ont servi')
            publisher = core.missing_publisher(mi.publisher, result['type'], prefs['default_publisher'])
            if publisher:
                result['notes'].append(f'éditeur ajouté : {publisher}')
            rows.append({'id': book_id, 'title': mi.title or '', 'authors': ' & '.join(mi.authors or ()),
                         'publisher': mi.publisher, 'tags': existing['tags'], 'result': result,
                         'tag_fields': info['tag_fields'] if info else {}})
        progress.setValue(len(ids))
        return rows

    def tag_books(self, ids):
        rows = self.analyse(list(ids))
        if not rows:
            return
        cp = core_prefs()
        d = PreviewDialog(rows, cp, self.gui)
        if d.exec() != QDialog.DialogCode.Accepted:
            return
        db = self.gui.current_db.new_api
        col = self.words_column(db)
        columns = self.chapter_columns(db)
        tags, words, publishers = {}, {}, {}
        values = {key: {} for key in columns}
        books = []  # (final tags, AO3 fields) of each book, for the categories
        for row, chosen in d.choices():
            new_tags = core.merge_tags(row['tags'], chosen, cp)
            if new_tags != row['tags']:
                tags[row['id']] = new_tags
            books.append((new_tags, row['tag_fields']))
            # (decided on the type chosen in the preview, which may differ from the proposed one)
            publisher = core.missing_publisher(row['publisher'], chosen['type'], prefs['default_publisher'])
            if publisher:
                publishers[row['id']] = publisher
            res = row['result']
            if col and res['words_exact'] and core.is_new(res['words'], db.field_for(col, row['id'])):
                words[row['id']] = res['words']
            for key, column in columns.items():
                if column and core.is_new(res[key], db.field_for(column, row['id'])):
                    values[key][row['id']] = res[key]
        if tags:
            db.set_field('tags', tags)
        if words:
            db.set_field(col, words)
        if publishers:
            db.set_field('publisher', publishers)
        changed = set(tags) | set(words) | set(publishers)
        for key, column in columns.items():
            if values[key]:
                db.set_field(column, values[key])
                changed |= set(values[key])
        if changed:
            self.gui.iactions['Edit Metadata'].refresh_books_after_metadata_edit(changed)
        if publishers:
            self.gui.tags_view.recount()
        self.gui.status_bar.show_message(f'{NAME} : {len(changed)} livre(s) mis à jour', 5000)
        if prefs['categorize']:
            try:
                self.categorize(books)
            except Exception:
                error_dialog(self.gui, NAME, 'Le rangement des tags dans les catégories a échoué ; '
                             'les étiquettes, elles, sont enregistrées.', det_msg=traceback.format_exc(), show=True)

    # ------------------------------------------------------------ tag categories

    def categorize(self, books):
        '''Proposes a category of the Tag browser for the tags of these books that are in none.
        books: [(tags, AO3 fields {tag in lower case: field})].'''
        legacy = self.gui.current_db
        db = legacy.new_api
        stored = db.pref('user_categories', {}) or {}
        categories = {c: [item[0] for item in items if item[1] == 'tags'] for c, items in stored.items()}
        if not categories:
            return
        ships = [label for label, _ in core.parse_ships(core_prefs()['ships'])]
        guesser = core.CategoryGuesser(categories, core.parse_category_rules(prefs['category_rules']), ships)
        left_out = {t.lower() for t in db.pref(LEFT_OUT_PREF, []) or []}
        counts, fields, characters = collections.Counter(), {}, {}
        for book_tags, tag_fields in books:
            book_characters = [t for t in book_tags if tag_fields.get(t.lower()) == 'characters']
            for tag in guesser.unranged(book_tags):
                if tag.lower() in left_out:
                    continue
                counts[tag] += 1
                fields.setdefault(tag, tag_fields.get(tag.lower()))
                characters.setdefault(tag, book_characters)
        if not counts:
            return
        items = [(t, counts[t], fields[t], guesser.guess(t, fields[t], characters[t])) for t in counts]
        # the proposed ones first, grouped by category, then the others; the most frequent first
        items.sort(key=lambda x: (x[3] is None, x[3] or '', -x[1], x[0].lower()))
        d = CategoriesDialog(items, sorted(categories, key=str.lower), self.gui)
        if d.exec() != QDialog.DialogCode.Accepted:
            return
        chosen = d.choices()
        # what was shown and not ranged is left out on purpose: not proposed again
        ranged_now = {t.lower() for tags in chosen.values() for t in tags}
        newly_left_out = [t for t, _, _, _ in items if t.lower() not in ranged_now]
        if newly_left_out:
            db.set_pref(LEFT_OUT_PREF, sorted(set(db.pref(LEFT_OUT_PREF, []) or []) | set(newly_left_out), key=str.lower))
        if not chosen:
            return
        stored = db.pref('user_categories', {}) or {}
        added = 0
        for cat, cat_tags in chosen.items():
            present = {item[0] for item in stored.get(cat, [])}
            for tag in cat_tags:
                if tag not in present:
                    stored.setdefault(cat, []).append([tag, 'tags', 0])
                    added += 1
        # (as Calibre does it: the categories must be removed before the preference is set)
        legacy.field_metadata.remove_user_categories()
        db.set_pref('user_categories', stored)
        db.refresh_search_locations()
        self.gui.tags_view.recount()
        signal = getattr(self.gui, 'user_categories_edited', None)
        if signal is not None:
            signal.emit()
        self.gui.status_bar.show_message(f'{NAME} : {added} tag(s) rangé(s) dans les catégories', 5000)

    # ------------------------------------------------------------ folder import

    def import_other_folder(self):
        '''Same import, from a folder chosen on the spot instead of the configured one.'''
        folder = choose_dir(self.gui, 'fanfic-tagger-import-other-folder', 'Dossier à importer (EPUB ou HTML AO3)')
        if folder:
            self.import_books(folder, confirm=True)

    def import_files(self):
        '''Same import, for files picked one by one.'''
        files = choose_files(self.gui, 'fanfic-tagger-import-files', 'Fichiers à importer (EPUB ou HTML AO3)',
                             filters=[('EPUB, HTML', ['epub', 'html', 'htm'])], all_files=False, select_only_single_file=False)
        if files:
            self.import_books(files=sorted(files), confirm=True)

    def import_books(self, folder=None, confirm=False, files=None):
        from calibre.ebooks.metadata.meta import get_metadata
        from calibre.utils.recycle_bin import delete_file
        legacy_db = self.gui.current_db
        if files:
            folder = os.path.dirname(files[0])
            where = '<br>'.join(os.path.basename(f) for f in files[:15]) + ('<br>…' if len(files) > 15 else '')
        else:
            if not folder:
                folder = import_folder(legacy_db.library_path)
            if not os.path.isdir(folder):
                return error_dialog(self.gui, NAME, f'Le dossier à importer est introuvable :<br>{folder}<br><br>'
                                    'Il se règle par le menu du bouton, « Configurer… ».', show=True)
            files = sorted(os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith(('.epub',) + HTML_EXTENSIONS))
            if not files:
                return info_dialog(self.gui, NAME, f'Aucun EPUB ni HTML dans {folder}.', show=True)
            where = f'{len(files)} fichier(s) EPUB ou HTML dans :<br>{folder}'
        if confirm:
            # files or a folder picked by hand: say what will happen to the files before touching them
            fate = ('Les fichiers ajoutés seront ensuite envoyés à la corbeille.' if prefs['recycle']
                    else 'Les fichiers resteront à leur place.')
            if not question_dialog(self.gui, NAME, f'{where}<br><br>{fate}<br><br>Importer ?'):
                return

        progress = QProgressDialog('Ajout des livres…', 'Annuler', 0, len(files), self.gui)
        progress.setWindowTitle(NAME)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        progress.setValue(0)
        progress.show()
        # the window needs a moment to be drawn before the work starts, or it stays blank
        shown = time.monotonic()
        pump(0.15)
        added, duplicates, not_ao3, errors, ids = [], [], [], [], []
        for n, path in enumerate(files):
            name = os.path.basename(path)
            progress.setValue(n)
            progress.setLabelText(name)
            QApplication.processEvents()
            if progress.wasCanceled():
                break
            converted = None
            try:
                if path.lower().endswith(HTML_EXTENSIONS):
                    # an AO3 "HTML" download: rebuild the EPUB that AO3 would have given
                    meta = core.read_ao3_html(path)
                    if meta is None:
                        not_ao3.append(name)
                        continue
                    mi = ao3_metadata(meta)
                    if legacy_db.new_api.find_identical_books(mi):
                        duplicates.append(name)
                        continue
                    progress.setLabelText(f'{name} : conversion en EPUB…')
                    converted = convert_html(path, mi, progress)
                    if converted is None:  # cancelled
                        break
                    epub = converted
                else:
                    with open(path, 'rb') as f:
                        mi = get_metadata(f, 'epub')
                    epub = path
                new_ids, dups = legacy_db.new_api.add_books([(mi, {'EPUB': epub})], add_duplicates=False, dbapi=legacy_db)
                if new_ids:
                    ids.extend(new_ids)
                    added.append(path)
                elif dups:
                    duplicates.append(name)
            except Exception:
                errors.append(name + '\n' + traceback.format_exc())
            finally:
                if converted:
                    try:
                        os.remove(converted)
                    except OSError:
                        pass
        # (kept on screen long enough to be read as a loader, not a flash)
        pump(shown + 0.7 - time.monotonic())
        progress.setValue(len(files))

        if ids:
            legacy_db.data.books_added(ids)
            self.gui.library_view.model().books_added(len(ids))
            self.gui.tags_view.recount()
        not_recycled = []
        if prefs['recycle']:
            for path in added:
                try:
                    delete_file(path)
                except Exception:
                    not_recycled.append(os.path.basename(path))

        msg = f'{len(ids)} livre(s) ajouté(s)'
        msg += ', leurs fichiers sont partis à la corbeille.' if prefs['recycle'] and added else '.'
        if duplicates:
            msg += f'<br><br>{len(duplicates)} déjà dans la bibliothèque, laissé(s) dans le dossier :<br>' + '<br>'.join(duplicates)
        if not_ao3:
            msg += f'<br><br>{len(not_ao3)} fichier(s) HTML qui ne sont pas des téléchargements d\'AO3, laissé(s) dans le dossier :<br>' + '<br>'.join(not_ao3)
        if not_recycled:
            msg += '<br><br>Impossible d\'envoyer à la corbeille :<br>' + '<br>'.join(not_recycled)
        if errors:
            error_dialog(self.gui, NAME, msg + f'<br><br>{len(errors)} fichier(s) en erreur (voir les détails).',
                         det_msg='\n\n'.join(errors), show=True)
        elif duplicates or not_ao3 or not_recycled or not ids:
            info_dialog(self.gui, NAME, msg, show=True)
        if ids:
            self.gui.library_view.select_rows(ids, using_ids=True)
            self.tag_books(ids)
