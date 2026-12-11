#!/usr/bin/env python
# Builds FanficTagger.zip (the file to load into Calibre) from the source folder.
#   "C:\Program Files\Calibre2\calibre-debug.exe" -e tools\build_zip.py
import os
import zipfile

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ['__init__.py', 'ui.py', 'config.py', 'core.py', 'rules.py', 'library_pass.py', 'library.py', 'dialogs.py',
         'wordcount.py', 'popularity.py', 'plugin-import-name-fanfic_tagger.txt', 'images/icon.png', 'images/mentionnes.png',
         'images/relations_passees.png', 'images/amities.png',
         'images/references.png', 'images/magie.png', 'images/themes.png', 'images/format.png', 'images/credits.png', 'images/genre_fic.png']
dest = os.path.join(here, 'FanficTagger.zip')
with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in FILES:
        z.write(os.path.join(here, f), f)
print('zip written:', dest)
