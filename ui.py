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
from qt.core import QApplication, QDialog, QMenu, QProgressDialog, Qt, QTimer, QToolButton, pyqtSignal

from calibre_plugins.fanfic_tagger import core, library_pass, popularity, rules, wordcount
from calibre_plugins.fanfic_tagger.config import category_names, core_prefs, import_folder, prefs
from calibre_plugins.fanfic_tagger.dialogs import (
    NAME, SORT_LABELS, CategoriesDialog, JournalDialog, LibraryPassDialog, PopularityReportDialog, PreviewDialog, summary,
)
from calibre_plugins.fanfic_tagger.library import (
    LibraryRules, backup, journal, read_journal, set_missing_icons, write_categories,
)

# library preference: the tags shown for the categories and left out on purpose, never proposed again
LEFT_OUT_PREF = 'fanfic_tagger_left_out_tags'
# library preference: the tags that look like authors' notes, left where they are on purpose
NOTES_KEPT_PREF = 'fanfic_tagger_notes_kept'
# library preference: the tags left in no category on purpose in a library pass, never proposed again
PASS_REFUSED_PREF = 'fanfic_tagger_pass_refused'
# tags kept as they are though close to another one (a "Proche de" left on "garder"): not offered again
SIMILAR_KEPT_PREF = 'fanfic_tagger_similar_kept'
# library preference: {book id: day its AO3 page was last read for its popularity}
POPULARITY_CHECKED_PREF = 'fanfic_tagger_popularity_checked'
# library preference: {book id: day its copies on Internet Archive were last looked for}
ARCHIVE_TRIED_PREF = 'fanfic_tagger_archive_tried'
# library preference: a popularity job was cut short (Calibre closed): it goes on at the next start
POPULARITY_PENDING_PREF = 'fanfic_tagger_popularity_pending'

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


class FanficTaggerAction(InterfaceAction):
    name = NAME
    action_spec = (NAME, None, 'Étiqueter les fanfictions sélectionnées : ship, rating, longueur, époque', None)
    popup_type = QToolButton.ToolButtonPopupMode.MenuButtonPopup
    action_type = 'current'
    dont_add_to = frozenset(['context-menu-device'])
    # (emitted from Calibre's database thread, received in the interface's)
    tags_changed = pyqtSignal(object)
    # (a Calibre job's end, received in the interface's thread)
    popularity_ready = pyqtSignal(object)
    popularity_batch_ready = pyqtSignal(object)
    stats_changed = pyqtSignal()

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
        self.create_menu_action(m, 'fanfic-tagger-library', 'Appliquer les règles à toute la bibliothèque…',
                                icon='edit-redo.png', triggered=self.apply_to_library)
        self.create_menu_action(m, 'fanfic-tagger-popularity', 'Mettre à jour la popularité',
                                icon='rating.png', triggered=lambda: self.update_popularity())
        self.create_menu_action(m, 'fanfic-tagger-journal', 'Journal des remplacements…',
                                icon='dialog_information.png', triggered=self.show_journal)
        m.addSeparator()
        self.create_menu_action(m, 'fanfic-tagger-configure', 'Configurer…', icon='config.png', triggered=self.configure)
        self.pending = set()
        self.pending_timer = QTimer(self)
        self.pending_timer.setSingleShot(True)
        self.pending_timer.timeout.connect(self.apply_rules_to_pending)
        self.tags_changed.connect(self.queue_books, type=Qt.ConnectionType.QueuedConnection)
        self.popularity_job = None
        self.popularity_ready.connect(self.popularity_done, type=Qt.ConnectionType.QueuedConnection)
        self.popularity_batch_ready.connect(self.popularity_batch, type=Qt.ConnectionType.QueuedConnection)
        # the marks follow the "Statistiques" column, filled by hand too
        self.stars_timer = QTimer(self)
        self.stars_timer.setSingleShot(True)
        self.stars_timer.timeout.connect(self.refresh_stars)
        self.stats_changed.connect(lambda: self.stars_timer.start(1500), type=Qt.ConnectionType.QueuedConnection)
        # Calibre keeps only a weak reference to a listener: this one must live as long as the action
        self.listener = self.on_db_event

    def configure(self):
        self.interface_action_base_plugin.do_user_config(self.gui)

    # ------------------------------------------------------------ automatic rules

    def initialization_complete(self):
        self.listen(self.gui.current_db)
        self.resume_popularity()

    def resume_popularity(self):
        '''A popularity job cut short by closing Calibre goes on, a little after the start: only the fics
        not read yet (those read are written as the job goes).'''
        try:
            if self.gui.current_db.new_api.pref(POPULARITY_PENDING_PREF, False):
                QTimer.singleShot(10000, lambda: self.update_popularity(quiet=True))
        except Exception:
            traceback.print_exc()

    def library_changed(self, db):
        self.pending.clear()
        self.listen(db)
        self.resume_popularity()

    def listen(self, db):
        try:
            db.new_api.add_listener(self.listener)
        except Exception:
            traceback.print_exc()

    def on_db_event(self, event_type, *args):
        '''Called by Calibre in its database thread: (event type, library id, event data).'''
        from calibre.db.listeners import EventType
        data = args[-1] if args else ()
        if event_type == EventType.metadata_changed and data and data[0] == 'tags':
            self.tags_changed.emit(set(data[1]))
        elif event_type == EventType.book_created and data:
            self.tags_changed.emit({data[0]})
        elif event_type == EventType.metadata_changed and data and data[0] == prefs['stats_column']:
            self.stats_changed.emit()

    def queue_books(self, ids):
        if prefs['auto_rules']:
            self.pending |= set(ids)
            self.pending_timer.start(800)  # one pass for a burst of changes (FanFicFare updates many)

    def apply_rules_to_pending(self):
        '''The spelling rules on the books whose tags just changed, without a window: a line in the
        status bar and in the journal. Their own writes come back here and change nothing more.'''
        ids, self.pending = self.pending, set()
        db = self.gui.current_db.new_api
        ids = [i for i in ids if db.has_id(i)]
        if not ids:
            return
        try:
            lr = LibraryRules(db)
            new_tags, lines, changes = {}, [], []
            for book_id in ids:
                tags = list(db.field_for('tags', book_id))
                after, book_changes = lr.rules.normalize_tags(tags)
                if book_changes:
                    new_tags[book_id] = after
                    changes.extend(book_changes)
                    title = db.field_for('title', book_id)
                    lines += [f'{title} : {old} → {new}' for old, new, _ in book_changes]
            if not new_tags:
                return
            db.set_field('tags', new_tags)
            self.file_changes(lr, changes)
            self.gui.iactions['Edit Metadata'].refresh_books_after_metadata_edit(set(new_tags))
            journal(lines)
            self.gui.status_bar.show_message(
                f'{NAME} : {len(changes)} tag(s) remplacé(s) sur {len(new_tags)} livre(s) (voir le journal)', 8000)
        except Exception:
            traceback.print_exc()

    def file_changes(self, lr, changes):
        '''Files the new forms of the tags where their variants were, and the cited and past ones in
        their own category, without asking (automatic rules).'''
        db = self.gui.current_db.new_api
        all_tags = db.all_field_names('tags')
        cats, moves = library_pass.file_tags(lr.categories, all_tags, changes, lr.rules, lr.names)
        changed = {c: tags for c, tags in cats.items() if tags != lr.categories.get(c)}
        if changed:
            write_categories(self.gui, changed)
            set_missing_icons(self.gui, self, lr.names)
            journal([f'catégorie : {tag} {source or "—"} → {target or "(retiré)"}' for tag, source, target in moves])

    def show_journal(self):
        JournalDialog(read_journal(), self.gui).exec()

    # ------------------------------------------------------------ the whole library

    def apply_to_library(self):
        '''Applies the rules to every book, after a preview: spelling of the tags, type, length and
        word count of the books, categories (renamed, created, tags moved).'''
        db = self.gui.current_db.new_api
        cp = core_prefs()
        lr = LibraryRules(db)
        col = self.words_column(db)
        chapters_col = self.chapter_columns(db)['chapters']
        ids = list(db.all_book_ids())
        books = []
        for book_id in ids:
            books.append({'id': book_id, 'title': db.field_for('title', book_id) or '',
                          'authors': ' & '.join(db.field_for('authors', book_id) or ()),
                          'author_list': list(db.field_for('authors', book_id) or ()),
                          'tags': list(db.field_for('tags', book_id)),
                          'words': db.field_for(col, book_id) if col else None,
                          'chapters': db.field_for(chapters_col, book_id) if chapters_col else None})
        # the "Tri par" fields that differ from what Calibre would write (shown in red in its editor)
        sorts = self.sort_fixes(db, ids)
        # the fanfics without the address of their work: the one their file gives
        urls = self.urls_of(db, books)
        if urls is None:
            return
        # the books without a word count: their front page's, failing it their text counted
        counted = {}
        missing = [b for b in books if col and not b['words']]
        if missing:
            progress = QProgressDialog('Comptage des mots…', 'Annuler', 0, len(missing), self.gui)
            progress.setWindowTitle(NAME)
            progress.setWindowModality(Qt.WindowModality.WindowModal)
            progress.setMinimumDuration(0)
            for n, b in enumerate(missing):
                progress.setValue(n)
                progress.setLabelText(b['title'])
                QApplication.processEvents()
                if progress.wasCanceled():
                    return
                found = self.words_of(db, b['id'], b['tags'])
                if found:
                    counted[b['id']] = found
            progress.setValue(len(missing))
        names = category_names()
        applied = prefs['category_names_applied']
        ships = [label for label, _ in core.parse_ships(cp['ships'])]
        guess = core.CategoryGuesser(lr.categories, core.parse_category_rules(prefs['category_rules']), ships,
                                     lr.names, lr.rules, prefs['tag_roles']).guess
        kept = db.pref(NOTES_KEPT_PREF, []) or []
        refused = db.pref(PASS_REFUSED_PREF, []) or []
        similar_kept = db.pref(SIMILAR_KEPT_PREF, []) or []
        plan = library_pass.plan(books, lr.categories, lr.rules, names, applied, cp, counted, guess=guess, kept_notes=kept,
                                 refused=refused, similar_kept=similar_kept, assigned=prefs['tag_roles'], merges_ahead=prefs['proposed_merges'],
                                 urls=urls, author_aliases=rules.parse_aliases(prefs['author_aliases']), sorts=sorts)
        if not plan['books'] and not plan['renames'] and not plan['moves'] and not plan['author_notes'] \
                and not plan['similar']:
            # (the icons and the names are still made right: a pass may have stopped before them)
            set_missing_icons(self.gui, self, names)
            prefs['category_names_applied'] = dict(names)
            return info_dialog(self.gui, NAME, 'Rien à changer : la bibliothèque suit déjà toutes les règles.', show=True)
        d = LibraryPassDialog(plan, self.gui)
        if d.exec() != QDialog.DialogCode.Accepted:
            return
        skipped, renames, targets, notes = d.skipped(), d.renames(), d.targets(), d.notes_chosen()
        merges, similar_left = d.similar_choices()
        self.remember_kept(db, similar_left)
        # a merge is a rename into an existing tag: on every book, and in the alias table
        renames = {**merges, **renames}
        if renames:
            # a rename is a spelling variant: it goes to the alias table, to last after the next update
            prefs['aliases'] = (prefs['aliases'].rstrip('\n') + "\n# Renommés dans l'aperçu du passage\n"
                                + '\n'.join(library_pass.alias_lines(renames)) + '\n')
            lr = LibraryRules(db)
        if renames or skipped:
            plan = library_pass.plan(books, lr.categories, lr.rules, names, applied, cp, counted, skip=skipped,
                                     guess=guess, kept_notes=kept, refused=refused,
                                     similar_kept=db.pref(SIMILAR_KEPT_PREF, []) or [], assigned=prefs['tag_roles'], merges_ahead=prefs['proposed_merges'],
                                     urls=urls, author_aliases=rules.parse_aliases(prefs['author_aliases']), sorts=sorts)
        # a category decided ahead (tag_roles) and changed in the preview: the new choice lasts
        roles, by_name = dict(prefs['tag_roles']), {v: k for k, v in names.items()}
        for t, c in targets.items():
            key = next((k for k in roles if k.lower() == t.lower()), None)
            if key is not None:
                if c in by_name:
                    roles[key] = by_name[c]
                else:
                    roles.pop(key)
        if roles != prefs['tag_roles']:
            prefs['tag_roles'] = roles
        # a tag in no category sent to none in the preview: left there on purpose, not proposed again
        unranged = {t for t, source, _ in plan['moves'] if not source}
        no_place = [renames.get(t, t) for t, c in targets.items() if not c and t in unranged]
        if no_place:
            db.set_pref(PASS_REFUSED_PREF, sorted(set(refused) | set(no_place), key=str.lower))
        # a tag shown as a possible author's note is decided once the preview is applied: ticked, it goes
        # where chosen; left unticked, it stays where it is. Either way it is not proposed again.
        where = dict(plan['author_notes'] + plan['author_notes_doubtful'])
        decided = {t for t, _, _ in d.notes} | {t for t in notes} | {t for t in targets if t in where}
        if decided:
            db.set_pref(NOTES_KEPT_PREF, sorted(set(kept) | {renames.get(t, t) for t in decided}, key=str.lower))
        notes = {t: c for t, c in notes.items() if not (c in where.get(t, ()) and t not in renames)}
        chosen = {lr.rules.normalize(renames.get(t, t))[0]: c for t, c in {**targets, **notes}.items()}
        if chosen:
            plan['categories'] = library_pass.move_tags(plan['categories'], chosen)
            plan['moves'] = [m for m in plan['moves'] if m[0] not in chosen] + \
                [(t, 'choisi dans l\'aperçu', c) for t, c in chosen.items()]
        try:
            saved = backup(db)
        except Exception:
            return error_dialog(self.gui, NAME, 'La copie de sécurité a échoué : rien n\'a été écrit.',
                                det_msg=traceback.format_exc(), show=True)
        tags = {b['id']: b['after'] for b in plan['books'] if b['after'] != b['tags']}
        words = {b['id']: b['words_new'] for b in plan['books'] if b['words_new']}
        addresses = self.with_url(db, {b['id']: b['url_new'] for b in plan['books'] if b.get('url_new')})
        authors = {b['id']: b['authors_new'] for b in plan['books'] if b.get('authors_new')}
        if tags:
            db.set_field('tags', tags)
        if authors:
            db.set_field('authors', authors)
        sorts = {b['id']: b['sort_new'] for b in plan['books'] if b.get('sort_new')}
        self.write_sorts(db, sorts)
        if addresses:
            db.set_field('identifiers', addresses)
        if words and col:
            db.set_field(col, words)
        changed = {c: t for c, t in plan['categories'].items() if t != plan['categories_before'].get(c)}
        if changed or plan['renames']:
            write_categories(self.gui, changed, plan['renames'])
        set_missing_icons(self.gui, self, names)
        prefs['category_names_applied'] = dict(names)
        if tags or words or addresses or authors or sorts:
            self.gui.iactions['Edit Metadata'].refresh_books_after_metadata_edit(
                set(tags) | set(words) | set(addresses) | set(authors) | set(sorts))
        self.gui.tags_view.recount()
        report = self.report(plan, saved)
        journal(['toute la bibliothèque : ' + line for line in report.split('\n')])
        info_dialog(self.gui, NAME, summary(plan) + f'<br><br>Copie de sécurité faite avant d\'écrire :<br>{saved}',
                    det_msg=report, show=True)

    def report(self, plan, saved):
        '''The detailed report of a library pass (plain text).'''
        lines = [summary(plan).replace('<b>', '').replace('</b>', '').replace('<br>', '\n'), f'Copie de sécurité : {saved}', '']
        for b in plan['books']:
            for old, new, _ in b['changes']:
                lines.append(f"{b['title']} : {old} → {new or '(retiré)'}")
            if b['words_new']:
                lines.append(f"{b['title']} : {b['words_new']} mots" + (f" ({b['note']})" if b['note'] else ''))
            if b['length']:
                lines.append(f"{b['title']} : longueur {b['length'][0] or '—'} → {b['length'][1]}")
            if b.get('url_new'):
                lines.append(f"{b['title']} : adresse {b['url_new']}")
            for old, new in b.get('author_changes') or []:
                lines.append(f"{b['title']} : auteur {old} → {new}")
            for field, (old, new) in (b.get('sort_new') or {}).items():
                lines.append(f"{b['title']} : {SORT_LABELS[field]} {old} → {new}")
        for old, new in plan['renames']:
            lines.append(f'catégorie renommée : {old} → {new}')
        for tag, source, target in plan['moves']:
            lines.append(f'catégorie : {tag} {source or "—"} → {target or "(retiré)"}')
        return '\n'.join(lines)

    def sort_fixes(self, db, ids):
        '''{book id: {'sort' or 'author_sort': (as it is, as Calibre would write it)}}: the "Tri par
        titre" (from the title, in the book's language) and "Tri par auteur" (from its authors' own sort)
        that Calibre's editor would show in red.'''
        from calibre.ebooks.metadata import title_sort
        fixes = {}
        for book_id in ids:
            if not db.has_id(book_id):
                continue
            langs = db.field_for('languages', book_id)
            wanted = {'sort': title_sort(db.field_for('title', book_id) or '', lang=langs[0] if langs else None),
                      'author_sort': db.author_sort_from_authors(db.field_for('authors', book_id))}
            fix = {f: (db.field_for(f, book_id), v) for f, v in wanted.items() if v and db.field_for(f, book_id) != v}
            if fix:
                fixes[book_id] = fix
        return fixes

    def write_sorts(self, db, fixes):
        for field in ('sort', 'author_sort'):
            values = {i: f[field][1] for i, f in fixes.items() if field in f}
            if values:
                db.set_field(field, values)

    def sort_lines(self, db, fixes):
        return [f"{db.field_for('title', i)} : {SORT_LABELS[f]} {old} → {new}"
                for i, fix in fixes.items() for f, (old, new) in fix.items()]

    def urls_of(self, db, books):
        '''{book id: (address, site) or (None, None)} for the books that are not published ones
        (Ebook) and have no "url" identifier: the address their EPUB (failing it, their MOBI) gives.
        None if the user cancelled.'''
        book_type = core.TYPE_BOOK.lower()
        missing = [b for b in books if book_type not in {t.lower() for t in b['tags']}
                   and not (db.field_for('identifiers', b['id']) or {}).get('url')]
        urls = {}
        if not missing:
            return urls
        progress = QProgressDialog('Recherche de l\'adresse des œuvres…', 'Annuler', 0, len(missing), self.gui)
        progress.setWindowTitle(NAME)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        for n, b in enumerate(missing):
            progress.setValue(n)
            progress.setLabelText(b['title'])
            QApplication.processEvents()
            if progress.wasCanceled():
                return None
            _, info = self.read_book(db, b['id'])
            urls[b['id']] = (info['url'], info['url_site']) if info else (None, None)
        progress.setValue(len(missing))
        return urls

    def with_url(self, db, addresses):
        '''{book id: identifiers} with the address added to those that have none yet.'''
        result = {}
        for book_id, url in addresses.items():
            ids = dict(db.field_for('identifiers', book_id) or {})
            if url and not ids.get('url'):
                ids['url'] = url
                result[book_id] = ids
        return result

    def words_of(self, db, book_id, tags):
        '''(words, language, by default) for a book without a word count: a fanfic's front page
        gives it, otherwise its text is counted (Count Pages' method). None without an EPUB.'''
        path = next((db.format_abspath(book_id, f) for f in ('EPUB', 'ORIGINAL_EPUB') if db.has_format(book_id, f)), None)
        if not path:
            return None
        try:
            if core.TYPE_FANFIC.lower() in {t.lower() for t in tags}:
                words = core.read_epub(path)['words']
                if words:
                    return words, '', False
            return wordcount.count_words(path, db.field_for('languages', book_id))
        except Exception:
            traceback.print_exc()
            return None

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
        lr = LibraryRules(db)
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
            default_lang = ''
            if path and not (info and info['words']) and not existing['words']:
                # no count on a front page nor in the column: the text is counted (Count Pages' method)
                try:
                    words, lang, by_default = wordcount.count_words(path, mi.languages)
                    existing.update(words=words, words_counted=True)
                    default_lang = lang if by_default else ''
                except Exception:
                    traceback.print_exc()
            result = core.compute_tags(info, existing, cp)
            if default_lang:
                result['notes'].append(f'compté avec la langue par défaut ({default_lang})')
            if not path and info is None and result['type'] == core.TYPE_FANFIC:
                result['notes'].insert(0, 'ni EPUB ni MOBI lisible : seules les données de Calibre ont servi')
            publisher = core.missing_publisher(mi.publisher, result['type'], prefs['default_publisher'])
            if publisher:
                result['notes'].append(f'éditeur ajouté : {publisher}')
            # the authors: co-authors stuck in one name split, names written otherwise merged
            _, author_changes = core.fix_authors(list(mi.authors or ()), result['type'],
                                                 rules.parse_aliases(prefs['author_aliases']))
            for old, new in author_changes:
                result['notes'].append(f'auteur : {old} → {new}')
            # the address of the work, for a fic that has none yet
            if (mi.identifiers or {}).get('url'):
                result['url'] = None
            elif result.get('url'):
                result['notes'].append(f"adresse ajoutée : {result['url']}")
            tag_fields = dict(info['tag_fields']) if info else {}
            characters = [t for t in existing['tags'] if tag_fields.get(t.lower()) == 'characters']
            normalized, changes = lr.rules.normalize_tags(existing['tags'], characters)
            for old, new, _ in changes:
                if old.lower() in tag_fields:
                    tag_fields.setdefault(new.lower(), tag_fields[old.lower()])
            rows.append({'id': book_id, 'title': mi.title or '', 'authors': ' & '.join(mi.authors or ()),
                         'author_list': list(mi.authors or ()),
                         'publisher': mi.publisher, 'tags': existing['tags'], 'normalized': normalized,
                         'changes': changes, 'result': result, 'tag_fields': tag_fields})
        progress.setValue(len(ids))
        return rows

    def tag_books(self, ids):
        rows = self.analyse(list(ids))
        if not rows:
            return
        cp = core_prefs()
        filing = 0
        if prefs['categorize']:
            # what the second window will show, if the proposed tags are kept
            try:
                proposed = [(core.merge_tags(row['normalized'], {f: row['result'][f] for f in core.FAMILIES}, cp),
                             row['tag_fields'], row['changes']) for row in rows]
                filing = len(self.filing_items(proposed))
            except Exception:
                traceback.print_exc()
        db = self.gui.current_db.new_api
        try:
            similar = self.similar_items(db, rows)
        except Exception:
            traceback.print_exc()
            similar = []
        d = PreviewDialog(rows, cp, filing, self.gui, similar)
        if d.exec() != QDialog.DialogCode.Accepted:
            return
        merges, similar_left = d.similar_choices()
        self.remember_kept(db, similar_left)
        if merges:
            prefs['aliases'] = (prefs['aliases'].rstrip('\n') + "\n# Fusionnés dans l'aperçu des étiquettes\n"
                                + '\n'.join(library_pass.alias_lines(merges)) + '\n')
        merged = {t.lower(): new for t, new in merges.items()}
        col = self.words_column(db)
        columns = self.chapter_columns(db)
        tags, words, publishers, addresses, authors = {}, {}, {}, {}, {}
        author_aliases = rules.parse_aliases(prefs['author_aliases'])
        known_authors = db.all_field_names('authors')
        values = {key: {} for key in columns}
        books = []  # (final tags, AO3 fields, replacements) of each book, for the categories
        lines = []
        for row, chosen in d.choices():
            new_tags = core.merge_tags(row['normalized'], chosen, cp)
            if merged:
                done = [(t, merged[t.lower()], 'alias') for t in new_tags if t.lower() in merged]
                new_tags = list(dict.fromkeys(merged.get(t.lower(), t) for t in new_tags))
                row = dict(row, changes=row['changes'] + done)
            if new_tags != row['tags']:
                tags[row['id']] = new_tags
            books.append((new_tags, row['tag_fields'], row['changes']))
            lines += [f"{row['title']} : {old} → {new}" for old, new, _ in row['changes']]
            # (decided on the type chosen in the preview, which may differ from the proposed one)
            publisher = core.missing_publisher(row['publisher'], chosen['type'], prefs['default_publisher'])
            if publisher:
                publishers[row['id']] = publisher
            res = row['result']
            # (not for a book typed as published in the preview)
            if res.get('url') and chosen['type'] != core.TYPE_BOOK:
                addresses[row['id']] = res['url']
            fixed, author_changes = core.fix_authors(row['author_list'], chosen['type'], author_aliases, known_authors)
            if author_changes:
                authors[row['id']] = fixed
                lines += [f"{row['title']} : auteur {old} → {new}" for old, new in author_changes]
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
        addresses = self.with_url(db, addresses)
        if addresses:
            db.set_field('identifiers', addresses)
        if authors:
            db.set_field('authors', authors)
        # the "Tri par" fields, as Calibre would write them
        sorts = self.sort_fixes(db, [row['id'] for row, _ in d.choices()])
        self.write_sorts(db, sorts)
        lines += self.sort_lines(db, sorts)
        changed = set(tags) | set(words) | set(publishers) | set(addresses) | set(authors) | set(sorts)
        for key, column in columns.items():
            if values[key]:
                db.set_field(column, values[key])
                changed |= set(values[key])
        if changed:
            self.gui.iactions['Edit Metadata'].refresh_books_after_metadata_edit(changed)
        if publishers:
            self.gui.tags_view.recount()
        journal(lines)
        self.gui.status_bar.show_message(f'{NAME} : {len(changed)} livre(s) mis à jour', 5000)
        if prefs['categorize']:
            try:
                self.categorize(books)
            except Exception:
                error_dialog(self.gui, NAME, 'Le rangement des tags dans les catégories a échoué ; '
                             'les étiquettes, elles, sont enregistrées.', det_msg=traceback.format_exc(), show=True)

    def similar_items(self, db, rows):
        '''The new tags of these books (on no other book of the library) close to a tag of the
        library: [(tag, its books here, [(close tag, its books, why)])].'''
        names = db.get_id_map('tags')
        usage = {names[i]: n for i, n in db.get_usage_count_by_id('tags').items() if i in names}
        here = collections.Counter(t for row in rows for t in row['normalized'])
        library = {t.lower(): n for t, n in usage.items()}
        new = {t: n for t, n in here.items() if library.get(t.lower(), 0) <= n}
        others = {t: n for t, n in usage.items() if n > here.get(t, 0) and t.lower() not in {x.lower() for x in new}}
        return library_pass.similar_tags(others, LibraryRules(db).rules, new, db.pref(SIMILAR_KEPT_PREF, []) or [])

    def remember_kept(self, db, tags):
        '''Tags shown close to another one and kept as they are: not offered again.'''
        if tags:
            kept = db.pref(SIMILAR_KEPT_PREF, []) or []
            db.set_pref(SIMILAR_KEPT_PREF, sorted(set(kept) | set(tags), key=str.lower))

    # ------------------------------------------------------------ popularity

    def popularity_columns(self, db):
        '''(column of the marks, column of the readers' numbers), or None for one that is missing.'''
        return self.column(db, 'popularity_column', ('rating',)), self.column(db, 'stats_column', ('text', 'comments'))

    def update_popularity(self, ids=None, quiet=False):
        '''The readers' numbers of the fics (FanFiction.net's from their file, AO3's from the work's page,
        failing it from a copy of Internet Archive, read in a Calibre job, in the background), then the marks
        of the whole library. ids: these books only (after an import); quiet: a report only when a fic
        could not be read.'''
        db = self.gui.current_db.new_api
        stars_col, stats_col = self.popularity_columns(db)
        if not stars_col or not stats_col:
            if not quiet:
                error_dialog(self.gui, NAME, 'Les colonnes de la popularité sont introuvables : '
                             f'« {prefs["popularity_column"]} » (type Note) et « {prefs["stats_column"]} » (type Texte). '
                             'Créez-les dans Préférences → Ajouter vos propres colonnes, ou changez leur nom dans '
                             '« Configurer… ».', show=True)
            return
        if self.popularity_job is not None:
            if not quiet:
                info_dialog(self.gui, NAME, 'La popularité est déjà en cours de mise à jour (voir les tâches de Calibre).',
                            show=True)
            return
        checked = db.pref(POPULARITY_CHECKED_PREF, {}) or {}
        tried = db.pref(ARCHIVE_TRIED_PREF, {}) or {}
        book_type = core.TYPE_BOOK.lower()
        works, archive_more, allowed, ffn = [], [], [], {}
        for book_id in (list(ids) if ids is not None else list(db.all_book_ids())):
            if not db.has_id(book_id) or book_type in {t.lower() for t in db.field_for('tags', book_id)}:
                continue
            url = (db.field_for('identifiers', book_id) or {}).get('url')
            site = popularity.site_of(url)
            text = db.field_for(stats_col, book_id) or ''
            if site == popularity.SITE_FFN and not text:
                # (FanFiction.net's numbers are those of the book's front page)
                _, info = self.read_book(db, book_id)
                if info and info.get('readers'):
                    ffn[book_id] = popularity.format_stats(info['readers'], site)
            elif site == popularity.SITE_AO3:
                work = (book_id, db.field_for('title', book_id) or '', url)
                # (numbers typed by hand are never replaced by those of an old copy)
                if not text or popularity.is_archived(text):
                    allowed.append(book_id)
                if popularity.due(checked, book_id):
                    works.append(work)
                elif not text and popularity.due(tried, book_id):
                    # read on AO3 lately without numbers (hidden, gone, for members): Internet Archive's copies
                    archive_more.append(work)
        if ffn:
            db.set_field(stats_col, ffn)
        if not works and not archive_more:
            db.set_pref(POPULARITY_PENDING_PREF, False)
            self.refresh_stars()
            return self.popularity_report(popularity.empty_result(), [], [], ffn, quiet)
        from calibre.gui2.threaded_jobs import ThreadedJob
        what = f'{len(works)} fic(s) sur AO3' + (f', {len(archive_more)} sur Internet Archive' if archive_more else '')
        job = ThreadedJob('fanfic_tagger_popularity', f'{NAME} : popularité de {what}', popularity.run,
                          (works, archive_more, allowed), {'on_batch': self.popularity_batch_ready.emit},
                          self.popularity_ready.emit)
        self.popularity_job = {'works': works, 'archive_more': archive_more, 'ffn': ffn, 'quiet': quiet,
                               'read': 0, 'archived': set(), 'not_archived': set(), 'library': db.library_id}
        # (a job cut short by closing Calibre goes on at its next start)
        db.set_pref(POPULARITY_PENDING_PREF, True)
        self.gui.job_manager.run_threaded_job(job)
        minutes = max(1, round((len(works) * popularity.AO3_DELAY + len(archive_more) * 3 * popularity.ARCHIVE_DELAY) / 60))
        self.gui.status_bar.show_message(f'{NAME} : popularité de {what}, lue en arrière-plan (environ {minutes} min)', 8000)

    def popularity_batch(self, batch):
        '''Writes what the job read so far: the numbers, the day each work was read.'''
        state = self.popularity_job
        db = self.gui.current_db.new_api
        _, stats_col = self.popularity_columns(db)
        # (another library opened meanwhile: nothing written in it)
        if state is None or not stats_col or db.library_id != state['library']:
            return
        written = {i: popularity.format_stats(s, popularity.SITE_AO3) for i, s in batch['stats'].items() if db.has_id(i)}
        for i, (stats, when) in batch['archived'].items():
            text = db.field_for(stats_col, i) if db.has_id(i) else None
            if text is not None and (not text or popularity.is_archived(text)):
                written[i] = popularity.format_stats(stats, popularity.SITE_AO3, when)
        if written:
            db.set_field(stats_col, written)
            self.gui.iactions['Edit Metadata'].refresh_books_after_metadata_edit(set(written))
        today = datetime.date.today().isoformat()
        for pref, ids in ((POPULARITY_CHECKED_PREF, batch['status']),
                          (ARCHIVE_TRIED_PREF, list(batch['archived']) + list(batch['not_archived']))):
            if ids:
                dates = dict(db.pref(pref, {}) or {})
                dates.update({str(i): today for i in ids})
                db.set_pref(pref, dates)
        state['read'] += len(batch['stats'])
        state['archived'] |= set(batch['archived'])
        state['not_archived'] |= set(batch['not_archived'])
        self.stars_timer.start(1500)

    def popularity_done(self, job):
        '''The end of the job: what is left is written, the marks computed again, the report shown.'''
        state = self.popularity_job
        if state is None:
            return
        db = self.gui.current_db.new_api
        if job.failed:
            self.popularity_job = None
            return error_dialog(self.gui, NAME, 'La lecture de la popularité a échoué.', det_msg=job.details, show=True)
        result = job.result or popularity.empty_result()
        self.popularity_batch(result)
        self.popularity_job = None
        if db.library_id != state['library']:
            return
        db.set_pref(POPULARITY_PENDING_PREF, False)
        self.refresh_stars()
        self.popularity_report(result, state['works'], state['archive_more'], state['ffn'], state['quiet'], state)

    def refresh_stars(self):
        '''The marks of the whole library, from the "Statistiques" column: written where they changed.'''
        db = self.gui.current_db.new_api
        stars_col, stats_col = self.popularity_columns(db)
        if not stars_col or not stats_col:
            return
        ids = list(db.all_book_ids())
        identifiers, texts = db.all_field_for('identifiers', ids), db.all_field_for(stats_col, ids)
        stats = {}
        for book_id in ids:
            site = popularity.site_of((identifiers.get(book_id) or {}).get('url'))
            numbers = popularity.parse_stats(texts.get(book_id) or '')
            if site and numbers:
                stats[book_id] = (site, numbers)
        marks = popularity.stars(stats)
        current = db.all_field_for(stars_col, ids)
        # (Calibre keeps a mark in half stars: 5 stars is 10)
        new = {i: marks[i] * 2 if i in marks else None for i in ids
               if (marks[i] * 2 if i in marks else None) != (current.get(i) or None)}
        if new:
            db.set_field(stars_col, new)
            self.gui.iactions['Edit Metadata'].refresh_books_after_metadata_edit(set(new))

    def popularity_report(self, result, works, archive_more, ffn, quiet, state=None):
        '''What the update did; the fics left without numbers, with their address, in a window.'''
        state = state or {'read': 0, 'archived': set(), 'not_archived': set()}
        db = self.gui.current_db.new_api
        _, stats_col = self.popularity_columns(db)
        titles = {w[0]: w for w in works + archive_more}
        problems = []
        for book_id, (_, title, url) in titles.items():
            if book_id in state['archived']:
                continue
            status = result['status'].get(book_id)
            if status == popularity.OK or (status is None and book_id not in state['not_archived']):
                continue
            # (a fic whose numbers were typed by hand is not listed again)
            if stats_col and db.has_id(book_id) and (db.field_for(stats_col, book_id) or '') \
                    and not popularity.is_archived(db.field_for(stats_col, book_id)):
                continue
            why = popularity.STATUS_LABELS.get(status, 'sans chiffres sur AO3')
            if book_id in state['not_archived']:
                why += ' ; ' + popularity.NOT_ARCHIVED
            problems.append((title, url, why))
        problems += [(title, url, f'erreur : {why}') for _, title, url, why in result['errors']]
        left = len(works) - len(result['status']) - len(result['errors'])
        parts = [f"{state['read']} fic(s) AO3 mises à jour sur {len(works)} à lire"] if works else []
        if state['archived']:
            parts.append(f"{len(state['archived'])} fic(s) sans chiffres sur AO3 retrouvées sur Internet Archive")
        if ffn:
            parts.append(f'{len(ffn)} fic(s) FanFiction.net (chiffres de leur fichier)')
        if left > 0:
            why = f"arrêt : {result['stopped']}" if result.get('stopped') else 'tâche arrêtée'
            parts.append(f'{left} fic(s) non lues ({why}) : elles le seront à la prochaine mise à jour')
        if result.get('archive_down'):
            parts.append('Internet Archive ne répond pas : les fics sans chiffres y seront cherchées la prochaine fois')
        if problems:
            parts.append(f'{len(problems)} fic(s) sans chiffres, listées ci-dessous')
        text = ' ; '.join(parts) or 'Rien à mettre à jour : les chiffres de toutes les fics ont moins d\'un mois.'
        journal([f'popularité : {text}'] + [f'popularité : {t} ({u}) : {why}' for t, u, why in problems])
        if problems:
            PopularityReportDialog(text, problems, self.gui).exec()
        elif quiet:
            self.gui.status_bar.show_message(f'{NAME} : {text}', 8000)
        else:
            info_dialog(self.gui, NAME, text, show=True)

    # ------------------------------------------------------------ tag categories

    def filing_items(self, books):
        '''What the categories window shows for these books: [(tag, number of books, AO3 field,
        category it leaves or '', proposed category or None)], the tags in no category and the
        moves the rules call for. books: [(tags, AO3 fields {tag in lower case: field}, replacements)].'''
        db = self.gui.current_db.new_api
        lr = LibraryRules(db)
        categories = lr.categories
        if not categories:
            return []
        ships = [label for label, _ in core.parse_ships(core_prefs()['ships'])]
        guesser = core.CategoryGuesser(categories, core.parse_category_rules(prefs['category_rules']), ships,
                                       lr.names, lr.rules, prefs['tag_roles'])
        left_out = {t.lower() for t in db.pref(LEFT_OUT_PREF, []) or []}
        where = {}
        for cat, cat_tags in categories.items():
            for t in cat_tags:
                where.setdefault(t.lower(), []).append(cat)
        counts, fields, characters, sources = collections.Counter(), {}, {}, {}
        for book_tags, tag_fields, changes in books:
            book_characters = [t for t in book_tags if tag_fields.get(t.lower()) == 'characters']
            variants = {new.lower(): old for old, new, _ in changes}
            for tag in book_tags:
                role = lr.rules.role(tag)
                ranged = where.get(tag.lower(), [])
                if role:
                    target = lr.names[role]
                    if target in ranged:
                        continue
                    leaving = [c for c in ranged if c in (lr.names[core.CAT_CHARACTERS], lr.names[core.CAT_RELATIONS],
                                                          lr.names[core.CAT_MENTIONED], lr.names[core.CAT_PAST],
                                                          lr.names[core.CAT_FRIENDSHIP], lr.names[core.CAT_TRAITS])]
                    sources[tag] = (', '.join(leaving), target)
                elif ranged or tag.lower() in left_out:
                    continue
                elif tag.lower() in variants and where.get(variants[tag.lower()].lower()):
                    # the reference form goes where its variant was
                    sources[tag] = ('', where[variants[tag.lower()].lower()][0])
                counts[tag] += 1
                fields.setdefault(tag, tag_fields.get(tag.lower()))
                characters.setdefault(tag, book_characters)
        items = []
        for t in counts:
            source, target = sources.get(t, ('', None))
            items.append((t, counts[t], fields[t], source, target or guesser.guess(t, fields[t], characters[t])))
        # the moves first, then the proposed ones grouped by category, then the others; the most frequent first
        items.sort(key=lambda x: (not x[3], x[4] is None, x[4] or '', -x[1], x[0].lower()))
        return items

    def categorize(self, books):
        '''Proposes where the tags of these books go in the categories of the Tag browser.
        books: [(tags, AO3 fields {tag in lower case: field}, replacements)].'''
        items = self.filing_items(books)
        if not items:
            return
        db = self.gui.current_db.new_api
        lr = LibraryRules(db)
        d = CategoriesDialog(items, sorted(lr.categories, key=str.lower), self.gui)
        if d.exec() != QDialog.DialogCode.Accepted:
            return
        chosen = d.choices()
        # the new tags shown and not ranged are left out on purpose: not proposed again
        ranged_now = {tag.lower() for tag, _, _ in chosen}
        newly_left_out = [t for t, _, _, source, _ in items if not source and t.lower() not in ranged_now]
        if newly_left_out:
            db.set_pref(LEFT_OUT_PREF, sorted(set(db.pref(LEFT_OUT_PREF, []) or []) | set(newly_left_out), key=str.lower))
        if not chosen:
            return
        cats = {c: list(tags) for c, tags in lr.categories.items()}
        for tag, source, target in chosen:
            for cat in [c.strip() for c in source.split(',') if c.strip()]:
                cats[cat] = [t for t in cats.get(cat, []) if t.lower() != tag.lower()]
            if tag.lower() not in {t.lower() for t in cats.get(target, [])}:
                cats.setdefault(target, []).append(tag)
        write_categories(self.gui, {c: t for c, t in cats.items() if t != lr.categories.get(c)})
        set_missing_icons(self.gui, self, lr.names)
        self.gui.status_bar.show_message(f'{NAME} : {len(chosen)} tag(s) rangé(s) dans les catégories', 5000)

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
            if prefs['popularity_after_import']:
                self.update_popularity(ids, quiet=True)
