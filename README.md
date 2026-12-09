# Fanfic Tagger: a tagging plugin for Calibre

A Calibre plugin that automatically tags fanfiction (AO3, FanFiction.net, Wattpad) with ship, rating, length and era, based on the EPUB's metadata. It can also import a folder of freshly downloaded EPUBs and tag them in the same go.

Version 1.3.0. Written for and tested with Calibre 9.19.0 on Windows 11. The interface is in French.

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

## Custom columns

Three optional custom columns are filled at the same time as the tags, and shown in the preview first. Each is named in the settings; a column that does not exist, or has another type, is simply left out.

| Setting (in `fanfic_tagger.json`) | Default | Calibre type | Content |
|---|---|---|---|
| `words_column` | `#words` | Integers or floating point numbers | Exact word count, as given by the book's front page. An estimated count is never written. |
| `chapters_column` | `#chapters` | Integers | Number of published chapters |
| `complete_column` | `#complete` | Yes/No | Yes: the fic is finished. No: in progress (AO3 `3/10` or `3/?`, FanFiction.net "ongoing", FanFicFare "In-Progress") |

A column is written only when the book gives the value, and only if it differs from what the column holds. An empty column means "unknown": a column is never emptied and never set to 0. To create the columns: Preferences → Add your own columns, then restart Calibre.

There is no column for the planned number of chapters: AO3 alone gives it, and `#complete` answers the question it was for.

## Tag categories

Calibre's user categories (the groups of the Tag browser) are kept up to date as books are tagged. After the preview, the tags of the tagged books that are in no category are listed in a second window, each with a proposed category; checked rows are added to their category when **Ranger** is clicked. Unchecked rows are remembered as left out on purpose and are not proposed again; **Plus tard** changes nothing.

A category is proposed only if it already exists in the library: the plugin never creates one. The proposal comes, in this order, from:

| Source | Category |
|---|---|
| The user's own rules (settings: `pattern = Category`, regular expressions) | as written |
| The plugin's own tags | `Type`, `Ship`, `Audience`, `Longueur`, `Ancienneté` |
| A spelling variant of a tag already in a category ("Hogwarts Eighth Year" for "Hogwarts 8th Year") | the same category |
| The AO3 preface field of the tag | Characters → `Featuring`, Relationships → `Relations`, Fandoms → `Univers`, Archive Warnings → `Trigger Warnings`, Rating, Category, Series, Collections → `AO3` |
| Built-in rules for free tags | `Caractérisation` (a qualifier and a character: "Bisexual Theodore Nott"), `Relations`, `POV`, `Trigger Warnings`, `Notes d'auteur` (chatty tags: "so much angst you guys"), `Smut`, `Ending`, `Setting`, `Atmosphère`, `Trope` |

The left-out tags are stored in the library's preferences (`fanfic_tagger_left_out_tags`). The step can be turned off in the settings.

## Where the information comes from

Nothing is fetched from the internet: everything is read from the EPUB, completed by what Calibre already knows about the book.

| Source | Rating | Ship | Words and chapters | Year |
|---|---|---|---|---|
| AO3 download | Preface | Preface (relationships) | Preface (stats) | Preface (published) |
| FanFiction.net via FicHub | Introduction page | The two listed characters, to be checked | Introduction page (no `Chapters` line: one chapter) | Introduction page |
| Wattpad | `Mature` flag → `Rated M`, otherwise `Rated G` | Story tags, if one is a ship name | Words counted from the text (approximate); chapters: one per part file | File date, or Calibre's |
| FanFicFare, FF2EBOOK, FLAG and other converters | Title page, when given | — | Title page (`Words:`, `Chapters:`, `Content: Chapter 1 to N of N chapters`, `Words count:`, `Chapters count:`; FLAG: its numbered table of contents) | Title page |

A hand-typed `Word Count:` (LiveJournal, some archives) is usually rounded, so it is not read.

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

Preferences → Plugins → Fanfic Tagger → Customize, or **Configurer…** in the button's menu: import folder, recycle bin, word count, chapters and "complete" columns, default publisher, tag categories (on/off and own rules), length thresholds, ships.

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
