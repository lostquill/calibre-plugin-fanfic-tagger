#!/usr/bin/env python
# "Fanfic Tagger" plugin: what touches the Calibre library besides the books' fields: the user
# categories of the Tag browser (read, write, rename, icons), the safety copy before a library
# pass, and the journal of the automatic replacements.

import datetime
import json
import os
import re
import shutil

from calibre.constants import config_dir

from calibre_plugins.fanfic_tagger import core
from calibre_plugins.fanfic_tagger.config import category_names, prefs, tag_rules

JOURNAL = os.path.join(config_dir, 'plugins', 'fanfic_tagger_journal.txt')
JOURNAL_LINES = 3000
# the name of a copy's folder: only these are ever deleted from the backup folder
BACKUP_NAME = re.compile(r'^\d{4}-\d{2}-\d{2}_\d{6}$')
# icons of the categories the plugin creates: file in the plugin -> file in Calibre's tb_icons
CATEGORY_ICONS = {core.CAT_MENTIONED: 'images/mentionnes.png', core.CAT_PAST: 'images/relations_passees.png',
                  core.CAT_FRIENDSHIP: 'images/amities.png', core.CAT_REFERENCES: 'images/references.png',
                  core.CAT_MAGIC: 'images/magie.png', core.CAT_THEMES: 'images/themes.png',
                  core.CAT_FORMAT: 'images/format.png', core.CAT_CREDITS: 'images/credits.png',
                  core.CAT_GENRE: 'images/genre_fic.png'}


def stored_tag_categories(db):
    '''{category: [tag, ...]}: the tags of Calibre's user categories (other items left out).'''
    stored = db.pref('user_categories', {}) or {}
    return {c: [item[0] for item in items if item[1] == 'tags'] for c, items in stored.items()}


def effective_names(categories):
    '''{role: category name} as they are now in Calibre: the name of the settings, or the former
    name while the library pass has not renamed it yet.'''
    names = category_names()
    applied = prefs['category_names_applied']
    return {role: (name if name in categories or applied.get(role) not in categories else applied[role])
            for role, name in names.items()}


class LibraryRules:
    '''The spelling rules for this library: its characters (characters category) and the usual
    order of the names of its relations (usage counts of the tags).'''

    def __init__(self, db):
        self.categories = stored_tag_categories(db)
        self.names = effective_names(self.categories)
        names = db.get_id_map('tags')
        counts = {names[i]: n for i, n in db.get_usage_count_by_id('tags').items() if i in names}
        self.rules = tag_rules(self.categories.get(self.names[core.CAT_CHARACTERS], ()), counts)


def write_categories(gui, tag_categories, renames=()):
    '''Saves the tags of the user categories. tag_categories: {category: [tags]} for the categories
    whose tags change (others are kept); renames: [(old, new)] categories to rename, their other
    items (authors, series...) and their icon following them.'''
    legacy = gui.current_db
    db = legacy.new_api
    stored = db.pref('user_categories', {}) or {}
    renamed = dict(renames)
    result = {}
    for cat, items in stored.items():
        # a category renamed into one that exists is merged into it
        new = renamed.get(cat, cat)
        seen = {(i[0].lower(), i[1]) for i in result.get(new, [])}
        result[new] = result.get(new, []) + [list(i) for i in items if (i[0].lower(), i[1]) not in seen]
    for cat, tags in tag_categories.items():
        old = {i[0].lower(): i for i in result.get(cat, []) if i[1] == 'tags'}
        others = [i for i in result.get(cat, []) if i[1] != 'tags']
        result[cat] = others + [[t, 'tags', old[t.lower()][2] if t.lower() in old else 0] for t in tags]
    # (as Calibre does it: the categories must be removed before the preference is set)
    legacy.field_metadata.remove_user_categories()
    db.set_pref('user_categories', result)
    if renames:
        hidden = db.pref('tag_browser_hidden_categories', []) or []
        moved = ['@' + renamed[h[1:]] if h.startswith('@') and h[1:] in renamed else h for h in hidden]
        if moved != list(hidden):
            db.set_pref('tag_browser_hidden_categories', moved)
        model = gui.tags_view.model()
        for old, new in renames:
            if new in stored:
                continue      # merged: the category keeps its own icon
            try:
                model.rename_user_category_icon('@' + old, '@' + new)
            except Exception:
                import traceback
                traceback.print_exc()
    db.refresh_search_locations()
    gui.tags_view.recount()
    # (in Calibre 9 a method of the main window, which refreshes the book list; a signal in older ones)
    refresh = getattr(gui, 'user_categories_edited', None)
    if hasattr(refresh, 'emit'):
        refresh.emit()
    elif callable(refresh):
        refresh()


def set_missing_icons(gui, action, names):
    '''Gives the categories the plugin creates their icon, unless they already have one.'''
    model = gui.tags_view.model()
    icons = model.prefs['tags_browser_category_icons']
    folder = os.path.join(config_dir, 'tb_icons')
    resources = action.load_resources(list(CATEGORY_ICONS.values()))
    for role, resource in CATEGORY_ICONS.items():
        key = '@' + names[role]
        if key in icons or not resources.get(resource):
            continue
        os.makedirs(folder, exist_ok=True)
        file_name = os.path.basename(resource)
        with open(os.path.join(folder, file_name), 'wb') as f:
            f.write(resources[resource])
        model.set_custom_category_icon(key, file_name)


def backup(db):
    '''A copy of what a library pass changes, before it writes: the database (tags, word counts,
    user categories), the Tag browser's icons and the plugin's settings. Returns the folder.'''
    root = prefs['backup_folder'] or prefs.defaults['backup_folder']
    folder = os.path.join(root, datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S'))
    os.makedirs(folder)
    with db.write_lock:
        db.backend.backup_database(os.path.join(folder, 'metadata.db'))
    from calibre.gui2 import gprefs
    with open(os.path.join(folder, 'categories.json'), 'w', encoding='utf-8') as f:
        json.dump({'user_categories': db.pref('user_categories', {}),
                   'tags_browser_category_icons': gprefs['tags_browser_category_icons'],
                   'tag_browser_hidden_categories': db.pref('tag_browser_hidden_categories', [])},
                  f, ensure_ascii=False, indent=1)
    settings = os.path.join(config_dir, 'plugins', 'fanfic_tagger.json')
    if os.path.exists(settings):
        shutil.copy2(settings, folder)
    # only the last ones are kept; nothing else in the folder is ever touched
    old = sorted(d for d in os.listdir(root) if BACKUP_NAME.match(d) and os.path.isdir(os.path.join(root, d)))
    for d in old[:-max(1, prefs['backups_kept'])]:
        shutil.rmtree(os.path.join(root, d), ignore_errors=True)
    return folder


def journal(lines):
    '''Appends dated lines to the journal, which keeps its last JOURNAL_LINES lines.'''
    if not lines:
        return
    stamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    try:
        with open(JOURNAL, encoding='utf-8') as f:
            old = f.read().splitlines()
    except OSError:
        old = []
    new = old + [f'{stamp}  {line}' for line in lines]
    with open(JOURNAL, 'w', encoding='utf-8') as f:
        f.write('\n'.join(new[-JOURNAL_LINES:]) + '\n')


def read_journal():
    try:
        with open(JOURNAL, encoding='utf-8') as f:
            return f.read()
    except OSError:
        return ''
