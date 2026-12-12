# Fanfic Tagger: a tagging plugin for Calibre

A Calibre plugin that automatically tags fanfiction (AO3, FanFiction.net, Wattpad) with ship, rating, length and era, based on the EPUB's metadata. It can also import a folder of freshly downloaded EPUBs and tag them in the same go.

Version 1.4.0. Written for and tested with Calibre 9.19.0 on Windows 11. The interface is in French.

This is a personal tool, shared as is: the tags and thresholds are the ones I use in my own library. Feel free to use or adapt it, but expect no support.

## What it does

Select books, click **Fanfic Tagger**, and a preview window shows the tags proposed for each one. Every tag can be corrected in a drop-down list before anything is written; cells outlined in orange are the ones the plugin could not determine with certainty.

| Family | Tags | Rule |
|---|---|---|
| Type | `Fanfiction`, `Ebook` | AO3, FanFiction.net, Wattpad, or a publisher that is another fanfiction archive (LiveJournal, Granger Enchanted, harrypotterfanfiction.com, Internet Archive) → `Fanfiction`; anything else → `Ebook` (a published book: type and length only). The former `Book` is renamed `Ebook` |
| Ship | `Dramione`, `Tomione`… | The fic's relationships, matched against a configurable list |
| Rating | `Rated E`, `Rated M`, `Rated T`, `Rated G`, `Not Rated` | The site's rating |
| Length | `One Shot`, `Short`, `Novel`, `Epic` | One chapter → `One Shot` (fanfics only); up to 50,000 words → `Short`; up to 250,000 → `Novel`; above → `Epic`. The same words for fanfics and books. The former `Short Fic`, `Long Fic`, `Huge Fic` are renamed |
| Era | `Very Old Fic`, `Old Fic`, `Contemporary Fic`, `Modern Fic` | Year of first publication: before 2010, before 2015, before 2020, 2020 and later |

Tags are added next to the ones the book already has. The site's own tags (`Explicit`, `Mature`…) are never removed. Running the plugin again on a book only replaces its own earlier tag within a family, for example `Short` by `Novel` once a fic has grown.

The address of the work goes in Calibre's `url` identifier when a fic has none: from the OPF's `dc:source` (then its `dc:identifier`), AO3's "Posted originally on the Archive of Our Own at…", the first link to a work on the page that describes the fic, then the first such link in the first pages. Sites: AO3, FanFiction.net, FictionPress, Wattpad, LiveJournal, Dreamwidth, Granger Enchanted, harrypotterfanfiction.com, Dramione.org, Ficbook, Restricted Section, Quotev. The address is written in https, without chapter nor parameter (`https://archiveofourown.org/works/123`, `https://www.fanfiction.net/s/123`). An existing address is never replaced, and a published book (`Ebook`) never gets one. This is done when tagging (and so after an import) and by the library pass.

**Mettre à jour la popularité** in the menu gives each fic a mark of 1 to 5 stars (a `#popularity` rating column) and its readers' numbers (a `#stats` text column: `kudos 288 · bookmarks 87 · commentaires 100 · hits 8526`, or `favs · follows · reviews`). AO3's numbers are read on the work's page, in a Calibre job in the background, one page every 4 seconds (AO3 turns away faster readers), and read again after a month; FanFiction.net's come from the book's front page. The mark is the mean of the fic's ranks on each number (AO3: kudos, bookmarks, comments; FanFiction.net: favs, follows, reviews; hits are not used) among the library's fics of the same site, in fifths. A fic without numbers on AO3 (for its members only, hidden as a "Mystery Work", gone) gets those of the latest copy of its page on Internet Archive that still has them, its date at the end (`· archive 2023-05`); numbers typed by hand are never replaced. What the job reads is written every 20 fics, and a job cut short by closing Calibre goes on at its next start. A fic left without numbers is listed with its address in a window at the end (double click: open the page); its numbers can be typed in the `#stats` column, and its mark follows. The popularity of imported fics is read after the import (a setting).

Authors are made right when tagging and by the library pass: co-authors that Calibre stuck in one name ("HeyJude19| mightbewriting| niffizzle", from commas) become separate authors, a published book's "Atwood| Margaret" becomes "Margaret Atwood", an orphaned work's "pseud (orphan_account)" its pseud, and the names of an author alias table (**Variantes** tab: `Lyla Mars = Mars Lyla`; `A & B` as reference for several authors) are merged. A name already in the library keeps its spelling. The "Tri par titre" and "Tri par auteur" fields that differ from what Calibre would write (shown in red in its editor) are written as Calibre would, from the title in the book's language and from its authors' own sort.

A default publisher can be set for books: a book tagged `Book` that has no publisher gets it, and an existing publisher is never replaced. The setting is empty by default, which leaves publishers alone.

## Custom columns

Three optional custom columns are filled at the same time as the tags, and shown in the preview first. Each is named in the settings; a column that does not exist, or has another type, is simply left out.

| Setting (in `fanfic_tagger.json`) | Default | Calibre type | Content |
|---|---|---|---|
| `words_column` | `#words` | Integers or floating point numbers | Word count. A fanfic's front page gives it, and it is never replaced by a count. A book, or a fanfic whose front page gives none, has its text counted (see below). |
| `chapters_column` | `#chapters` | Integers | Number of published chapters |
| `complete_column` | `#complete` | Yes/No | Yes: the fic is finished. No: in progress (AO3 `3/10` or `3/?`, FanFiction.net "ongoing", FanFicFare "In-Progress") |

A column is written only when the book gives the value, and only if it differs from what the column holds. An empty column means "unknown": a column is never emptied and never set to 0. To create the columns: Preferences → Add your own columns, then restart Calibre.

There is no column for the planned number of chapters: AO3 alone gives it, and `#complete` answers the question it was for.

## Word count of the text

A book has no front page with a word count, so its text is counted, by the method of the **Count Pages** plugin with its ICU option: the body text of each file of the book, counted by Calibre's word breaker in the book's language. On the library it was written for, 58 books out of 61 get exactly the count Count Pages had written. The language is the book's language in Calibre, failing that the EPUB's, and only then Calibre's interface language, which the preview then points out ("compté avec la langue par défaut"). Only an empty `#words` is ever filled.

## Spelling variants of the tags

The tags of the sites stay as they are, with one exception: the spellings of one and the same tag, where nothing is lost (`Draco M.`, `dracomalfoy` → `Draco Malfoy`; `DualPOV` → `Dual POV`). Rules, all set in the settings (tab **Variantes**):

| Rule | Example |
|---|---|
| Alias table, one reference per line: `Reference = variant \| variant` (a variant holding `\|` is written between double quotes) | `slowburn` → `Slow Burn` |
| Mentions: any form, before or after the name, become `Name (mentioned)` (characters and relations) | `Mentioned Dobby (Harry Potter)` → `Dobby (mentioned)` |
| Past relationships become `A/B (past)`, the names in their usual order in the library | `Past Draco Malfoy/Astoria Greengrass` → `Astoria Greengrass/Draco Malfoy (past)` |
| Precisions removed from a character's name: the fandoms listed in the settings, and the site's ` - Character`; a list of exceptions keeps a precision | `Crookshanks (Harry Potter)` → `Crookshanks` |
| A qualifier before a first name gets the full name; acronyms listed in the settings stay in capitals | `ooc draco` → `OOC Draco Malfoy` |
| Each name of a relation goes through the alias table | `Ron/Hermione` → `Ron Weasley/Hermione Granger` |
| A relation's names in their usual order in the library (on by default, can be turned off) | `Draco Malfoy/Hermione Granger` → `Hermione Granger/Draco Malfoy` |

The plugin's own ship labels (`Draco / OC`) are never rewritten. A `/` (romance on AO3) never becomes a `&` (friendship), and neighbouring tags (`Rivals to Lovers`, `Enemies to Lovers`) are never merged. Fandoms, relations and the site's rating are not replaced.

The rules apply when books are tagged (column **Remplacements** of the preview) and again whenever a book's tags change, after a FanFicFare update or "Download metadata": without a window, with a line in the status bar and in a journal (**Journal des remplacements…** in the menu). This can be turned off in the settings.

Tags no rule recognizes can be given a category one by one (setting `tag_roles`, {tag: role}); the library pass proposes it, and moves the tag there from any other category. Tags listed in `removed_tags` (an obsolete marker such as `No Cover`) are taken off every book by the pass.

A new tag that no rule rewrote but that looks like a tag already in the library is offered for a merge, in a **Tags proches** tab of the preview: the same tag written otherwise (plural, hyphen, article, accent, a final "?"), one of the forms of an AO3 tag `A | B`, or a typo in one word (*Mutual Pinning* → *Mutual Pining*, *Gryffondor* → *Gryffindor*; not *Branding* / *Breeding*). Each tag stays as it is unless a close tag is chosen in **Proche de**. A merge goes to the alias table, so that the same variant is rewritten by itself next time; a tag kept is not offered again. Never across `/` and `&`, never for the plugin's ship labels, and characters and relations only by their spelling. The library pass has the same tab, for the rare tags (on 1 or 2 books) close to a more used one, such as those of a book added without the plugin.

## Applying the rules to the whole library

**Appliquer les règles à toute la bibliothèque…** in the menu goes over every book: spelling variants, `Book` → `Ebook`, word count and length of the books, categories renamed (after a change of their name in the settings), created (`Mentionnés`, `Ex`, `Amitiés`, with their icons) and tags moved. A preview lists every book and every move first; unticked books are left alone. The categories tab also proposes a category for every tag in no category (one left in none on purpose there is never proposed again), and takes out of `Mentionnés`, `Ex` and `Amitiés` what was filed there by mistake. A last tab, shown only when it has something, lists the tags filed elsewhere that look like authors' notes to the reader ("Other Character Tags to Be Added", "I'm not listing them all lol"): none is moved unless ticked, and the doubtful ones (a warning in a chatty tone) are marked. Before writing, a safety copy is made in `Documents\Sauvegardes Calibre\fanfic-tagger` (the database, the categories and their icons, the plugin's settings; about 12 MB each). The folder and the number of copies kept (the last 3 by default) are settings; only the copies' own dated folders are ever deleted from it. The report is kept in the journal.

## Tag categories

Calibre's user categories (the groups of the Tag browser) are kept up to date as books are tagged. After the preview, the tags of the tagged books that are in no category are listed in a second window, each with a proposed category; checked rows are added to their category when **Ranger** is clicked. Unchecked rows are remembered as left out on purpose and are not proposed again; **Plus tard** changes nothing.

The window also lists the moves the rules call for: a cited character or relation goes to `Mentionnés`, a past romance to `Ex` (a past friendship stays with the friendships), a friendship (a relation of characters written with `&`, AO3's mark of a friendship, where `/` marks a romance) to `Amitiés`, out of `Featuring`, `Relations` and `Caractérisation`. Nine categories are created when needed, with their icons: `Mentionnés`, `Ex`, `Amitiés`, and `Références` (works, myths, artists and other fandoms the fic cites or is inspired by), `Lore` (the wizarding world: spells, potions, objects, creatures, institutions, its society; its places go to `Setting`), `Thèmes` (what the story is about: healing, memory loss, pregnancy, politics…), `Format` (letters, texting, songfic, art, translation, flashbacks…), `Genre` (the kind of story: romance, mystery, horror, comedy, drama, fantasy, slice of life…; the tone, angst or fluff, stays in `Atmosphère`), `Fests & crédits` (how the fic came to be: fests, challenges, exchanges, prompts, gifts, art and beta credits, permissions; taken out of any other category its words had sent it to); any other category is proposed only if it already exists in the library. The names of the categories the plugin files tags in are a setting (tab **Catégories**). The proposal comes, in this order, from:

| Source | Category |
|---|---|
| The user's own rules (settings: `pattern = Category`, regular expressions) | as written |
| A mention, a past relationship, a friendship | `Mentionnés`, `Ex`, `Amitiés` |
| Built-in rules for references, magic, themes, form; places and holidays | `Références`, `Lore`, `Thèmes`, `Format`, `Fests & crédits`; `Setting` |
| An author's note to the reader, whatever the AO3 field it was written in | `Notes d'auteur` |
| The plugin's own tags | `Type`, `Ship`, `Audience`, `Longueur`, `Ancienneté` |
| A spelling variant of a tag already in a category ("Hogwarts Eighth Year" for "Hogwarts 8th Year") | the same category |
| The AO3 preface field of the tag | Characters → `Featuring`, Relationships → `Relations`, Fandoms → `Univers`, Archive Warnings → `TW`, Rating, Category, Series, Collections → `AO3` |
| Built-in rules for free tags | `Caractérisation` (a qualifier and a character: "Bisexual Theodore Nott"), `Relations`, `POV`, `TW`, `Notes d'auteur` (chatty tags: "so much angst you guys"), `Spice`, `Ending`, `Setting`, `Atmosphère`, `Trope` |

The left-out tags are stored in the library's preferences (`fanfic_tagger_left_out_tags`). The step can be turned off in the settings.

## Published vocabulary

`fanfic_tagger.json` also carries, under `vocabulary`, the plugin's own tags (types, ratings, lengths with their thresholds, eras with their years) and the names of its categories, so that other programs read them instead of copying them.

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

Preferences → Plugins → Fanfic Tagger → Customize, or **Configurer…** in the button's menu: import folder, recycle bin, word count, chapters and "complete" columns, default publisher, length thresholds (**Général**); ships (**Ships**); spelling variants, precisions and automatic rules (**Variantes**); categories' names, filing on/off and own rules (**Catégories**).

## Development

- `core.py`: reading the EPUB, the tagging rules and the categories' proposals. Pure Python, no Calibre import.
- `rules.py`: the spelling rules of the tags. `library_pass.py`: the plan of a whole-library pass. Pure Python.
- `wordcount.py`: word count of a book's text (Count Pages' method).
- `ui.py`: toolbar button, tagging, whole-library pass, automatic rules, folder import. `dialogs.py`: the windows.
- `library.py`: user categories, icons, safety copy, journal. `config.py`: settings.
- `tools/build_zip.py`, `tools/make_icon.py`, `tools/make_category_icons.py`: build the plugin zip and the icons.

Tests:

```
"C:\Program Files\Calibre2\calibre-debug.exe" -e tests\test_core.py
"C:\Program Files\Calibre2\calibre-debug.exe" -e tests\test_rules.py
```

## License

GPL v3, like Calibre. See `LICENSE`.
