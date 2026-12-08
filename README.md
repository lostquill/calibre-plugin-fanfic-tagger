# Fanfic Tagger: a tagging plugin for Calibre

A Calibre plugin that automatically tags fanfiction (AO3, FanFiction.net, Wattpad) with ship, rating, length and era, based on the EPUB's metadata. It can also import a folder of freshly downloaded EPUBs and tag them in the same go.

Version 1.1.0. Written for and tested with Calibre 9.19.0 on Windows 11. The interface is in French.

This is a personal tool, shared as is: the tags and thresholds are the ones I use in my own library. Feel free to use or adapt it, but expect no support.

## What it does

Select books, click **Fanfic Tagger**, and a preview window shows the tags proposed for each one. Every tag can be corrected in a drop-down list before anything is written; cells outlined in orange are the ones the plugin could not determine with certainty.

| Family | Tags | Rule |
|---|---|---|
| Type | `Fanfiction`, `Book` | AO3, FanFiction.net, Wattpad, or a publisher that is another fanfiction archive (LiveJournal, Granger Enchanted, harrypotterfanfiction.com, Internet Archive) → `Fanfiction`; anything else → `Book` (and nothing more) |
| Ship | `Dramione`, `Tomione`… | The fic's relationships, matched against a configurable list |
| Rating | `Rated E`, `Rated M`, `Rated T`, `Rated G`, `Not Rated` | The site's rating |
| Length | `One Shot`, `Short Fic`, `Long Fic`, `Huge Fic` | One chapter → `One Shot`; up to 50,000 words → short; up to 250,000 → long; above → huge |
| Era | `Very Old Fic`, `Old Fic`, `Contemporary Fic`, `Modern Fic` | Year of first publication: before 2010, before 2015, before 2020, 2020 and later |

Tags are added next to the ones the book already has. The site's own tags (`Explicit`, `Mature`…) are never removed. Running the plugin again on a book only replaces its own earlier tag within a family, for example `Short Fic` by `Long Fic` once a fic has grown.

A default publisher can be set for books: a book tagged `Book` that has no publisher gets it, and an existing publisher is never replaced. The setting is empty by default, which leaves publishers alone.

If the library has a numeric custom column for the word count (`#words` by default), it is filled with the site's exact count.

## Where the information comes from

Nothing is fetched from the internet: everything is read from the EPUB, completed by what Calibre already knows about the book.

| Source | Rating | Ship | Words and chapters | Year |
|---|---|---|---|---|
| AO3 download | Preface | Preface (relationships) | Preface (stats) | Preface (published) |
| FanFiction.net via FicHub | Introduction page | The two listed characters, to be checked | Introduction page | Introduction page |
| Wattpad | `Mature` flag → `Rated M`, otherwise `Rated G` | Story tags, if one is a ship name | Counted from the text (approximate) | File date, or Calibre's |

When something is missing, the cell is left empty and outlined, to be filled by hand.

## Ships

Ships are configured one per line, as `Label = Character / Character`:

```
Dramione = Hermione Granger / Draco Malfoy
Dreomione = Hermione Granger / Draco Malfoy / Theodore Nott
Tomione = Hermione Granger / Tom Riddle | Tom Marvolo Riddle
```

`|` separates the variants of a name. A relationship matches when it brings together exactly those characters, in any order. A trio wins over the pairs it contains. Otherwise, when a fic contains several known ships, the first line wins and the cell is outlined so the choice can be checked.

## Importing a folder

The button's menu has **Importer le dossier (EPUB, HTML d'AO3), puis étiqueter**. It adds every EPUB of the import folder to the library, sends the added files to the recycle bin, then opens the preview for the new books. Books already in the library are left in the folder and listed.

The folder may also contain AO3 **HTML** downloads, for the times when AO3 only offers that format. Each one is converted to EPUB with Calibre's own converter and gets the metadata an AO3 EPUB would carry: title, author, summary, tags, series, language, plus the work's address and its real publication date. HTML files that are not AO3 downloads are left alone and listed.

The import folder defaults to an `epub` folder next to the library folder. It can be changed in the settings.

**Importer un autre dossier, puis étiqueter** does the same from a folder picked on the spot, and **Importer des fichiers, puis étiqueter** from one or several files picked by hand. Both first show what is about to be imported and what will happen to the files.

## Installation

Close Calibre and double-click `install.cmd`. It rebuilds `FanficTagger.zip` from the sources and installs it. If the button does not appear, add it through Preferences → Toolbars & menus → The main toolbar.

Alternatively, load `FanficTagger.zip` through Preferences → Plugins → Load plugin from file.

## Settings

Preferences → Plugins → Fanfic Tagger → Customize, or **Configurer…** in the button's menu: import folder, recycle bin, word count column, default publisher, one-shot tag, length thresholds, ships.

## Development

- `core.py`: reading the EPUB and the tagging rules. Pure Python, no Calibre import.
- `ui.py`: toolbar button, preview window, folder import.
- `config.py`: settings.
- `tools/build_zip.py`, `tools/make_icon.py`: build the plugin zip and the icon.

Tests:

```
"C:\Program Files\Calibre2\calibre-debug.exe" -e tests\test_core.py
```

## License

GPL v3, like Calibre. See `LICENSE`.
