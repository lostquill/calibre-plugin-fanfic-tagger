# Passation Fanfic Tagger → calibre-library (B1 et B3)

À transmettre à l'agent de l'app calibre-library. Compte rendu final, mis à jour le 10/12/2026.

## État

Le plugin Fanfic Tagger 1.4.0 est installé (dépôt `lostquill/calibre-plugin-fanfic-tagger`, branche `main`). **Tous les passages sur la bibliothèque ont été appliqués le 10/12/2026, sauf le dernier**, que l'utilisatrice doit encore lancer pour les points de vue (voir « Points de vue »). Le vocabulaire ci-dessous est le contenu réel de `fanfic_tagger.json` : **l'app peut retirer ses alias de `tag_names`** (voir la fin).

Bilan avant ce dernier passage : 12 400 tags, dont 8 792 rangés dans les 27 catégories. Les 3 608 autres sont sans catégorie : soit l'utilisatrice les a écartés exprès (ils ne sont plus proposés), soit aucune règle ne les reconnaît.

## Ce qui a changé dans Calibre

### Type et longueur des livres (B1)
- Le tag *Book* devient ***Ebook*** (61 livres). *Fanfiction* ne change pas.
- **Les tags de longueur sont renommés, pour les fanfics comme pour les livres** : *Short Fic* → ***Short*** (≤ 50 000 mots), *Long Fic* → ***Novel*** (≤ 250 000), *Huge Fic* → ***Epic*** (au-delà). *One Shot* ne change pas (fanfics seulement, un chapitre). L'app lit `vocabulary.lengths` au lieu de traduire.
- Les livres reçoivent un tag de longueur avec les mêmes seuils (jamais *One Shot*), et **ni ship, ni rating, ni époque**.
- `#words` : pour une fanfic, le chiffre de la préface reste la référence ; le texte n'est compté que si la préface n'en donne pas, par la méthode de *Count Pages* (ICU ; langue du livre dans Calibre, puis de l'EPUB, puis de l'interface). Seul un `#words` vide est rempli.

### Écriture des tags (B3)
Le plugin ne remplace que ce qui dit la même chose autrement. Tout se règle dans le plugin (onglet « Variantes »).

- **Table d'alias** (`Référence = variante | variante`). Elle reprend les alias de `tag_names` validés : *Draco Malfoy* ← Draco M., Draco, drago, Drago Malefoy, malefoy, malfoy, dracomalfoy, dragomalefoy ; *Hermione Granger* ← Hermione G., Hermione, hermionegranger ; *Ron Weasley* ← Ron, ronweasley, Ronald Weasley ; *Astoria Greengrass* ← astoriagreengrass, Astoria Malfoy ; *Narcissa Black Malfoy* ← Narcissa Malfoy ; *Mrs Granger* / *Mr Granger* ← Mrs. Granger, Hermione Granger's Mother / Father ; *Theodore Nott* ← Theo Nott ; *Hogwarts Castle* ← Hogwarts - Character ; *OC - minor character*. Elle contient aussi une centaine de tropes (*Slow Burn* ← slowburn, *Dual POV* ← DualPOV…).
- **Regroupements** : 109 lignes réunissent un même tag écrit autrement (pluriel, tiret, article, accent, « ? » final, sigle AO3) vers la forme d'AO3, sinon la plus utilisée : *Soul Bond* ← Soul Bonds, *Co-Workers* ← Coworkers, *Depression* ← Dépression, *Harry Potter Epilogue What Epilogue | EWE* ← EWE, *Harry Potter* ← Harrypotter (le tag du fandom)… Plus *POV Third Person* ← Third Person, Third Person POV et *POV Multiple* ← Multiple POV, Multi-POV, Many POV.
  - Les tags gardent leur langue d'origine.
  - Les variantes de majuscules n'existent pas dans Calibre (il n'en garde qu'une) : si l'app en voit, elles viennent d'ailleurs.
  - **Jamais regroupés** : « / » et « & » ; *Voldemort*, *Tom Riddle* et *Tom Riddle | Voldemort* (pas la même chose pour un lecteur) ; *The Grey Lady* et *Helena Ravenclaw* ; *Not Exactly Dead Dove*. *harry*, *potter*, *harrypotter* (hashtags) restent bruts : l'app les range sous l'univers.
- **Précisions de fandom et de site retirées** : *(Harry Potter)* de **tous** les tags, à la fin comme au milieu (*Occlumency (Harry Potter)* → *Occlumency*, *Malfoy Family (Harry Potter) Portraits* → *Malfoy Family Portraits*) ; les autres fandoms des noms de personnages ; *- Character*, *- Freeform* et *- Relationship* partout. Exceptions, quand le nom seul serait un mot courant : *Thing (Addams Family)*, *Hazard (Harry Potter)*, *Savage (Harry Potter)*.
- **Qualificatif + personnage** : le nom est écrit en entier (*Soft Draco* → *Soft Draco Malfoy*, *Supportive Narcissa* → *Supportive Narcissa Black Malfoy*, *Funny Theo* → *Funny Theodore Nott*), sigles en capitales (*ooc draco* → *OOC Draco Malfoy*). Prénoms reconnus seuls : une quarantaine de personnages dont le prénom ne désigne qu'eux (*Draco*, *Hermione*, *Ron*, *Pansy*, *Narcissa*, *Lucius*, *Ginny*, *Theo*, *Neville*, *Scorpius*, *Blaise*…), pas ceux qui sont aussi des mots courants (*Rose*, *Lavender*, *Dean*, *Teddy*), ni *Harry*. Une phrase n'est pas complétée (*Save Theo*), ni une relation dont un côté resterait incomplet (*Harry/Ginny* reste tel quel).
- **Relations** : chaque nom passe par la table (*Hermione/Draco* → *Hermione Granger/Draco Malfoy*), dans l'ordre le plus fréquent de la bibliothèque. Un `/` ne devient jamais un `&`. Les étiquettes de ship du plugin (*Draco / OC*) ne sont jamais réécrites ; *Dramione* est ajouté à part, les relations brutes restent.
- **Majuscule à chaque mot** : seulement ajoutée, jamais retirée (*slow burn* → *Slow Burn* ; *Graphic Depictions Of Violence*, d'AO3, ne change pas). Exceptions réglables (*Dom/sub*).
- **Tags proches** : un tag nouveau qui ressemble à un tag existant (même tag écrit autrement, forme d'un tag AO3 *A | B*, faute de frappe comme *Mutual Pinning* / *Mutual Pining*) est proposé à la fusion dans l'aperçu ; l'utilisatrice choisit, une fusion s'ajoute à la table d'alias.
- Ne sont pas remplacés : les fandoms, le rating brut (*Mature* reste, *Rated M* est ajouté), les tags seulement voisins.

### Formes normalisées que l'app peut reconnaître
- **Mention** : `Nom (mentioned)`, `A/B (mentioned)` (*Mentioned Dobby (Harry Potter)* → *Dobby (mentioned)*).
- **Relation passée** : `A/B (past)` (*Past Draco Malfoy/Astoria Greengrass*, *Former …*, *… (Previous)* → *Astoria Greengrass/Draco Malfoy (past)*). *Divorced …* est gardé tel quel.
- **Point de vue d'un personnage** : `POV Nom complet` (*Draco POV*, *Draco's POV*, *Draco Malfoy Perspective*, *POV Draco* → *POV Draco Malfoy* ; *Theo's POV* → *POV Theodore Nott*). Une nuance est gardée telle quelle (*Eventual Draco POV*, *Some POV Hermione Granger*).

### Points de vue (dernier passage, à lancer)
L'aperçu calculé sur une copie de la bibliothèque prévoit :
- 13 tags réécrits en `POV Nom complet` : *Draco POV* (4), *Draco's POV* (2), *Draco Malfoy POV* (2), *POV Draco*, *Draco Malfoy Perspective* → *POV Draco Malfoy* ; *Hermione POV* (2), *Hermione Granger POV* → *POV Hermione Granger* ; *Theo's POV* → *POV Theodore Nott* ; *Graham Pritchard POV* → *POV Graham Pritchard* ; *POV Narcissa Malfoy* → *POV Narcissa Black Malfoy* ; *Multiple POV*, *Multi-POV*, *Many POV* → *POV Multiple* ;
- 14 tags rangés dans *POV*, dont 7 sortis de *Caractérisation* ou de *Trope* (*Eventual Draco POV*, *Some POV Hermione Granger*, *Eventual Multiple POV*…) et 7 qui n'avaient pas de catégorie (*Split POV*, *Single POV*, *Deep POV*, *OC POV*…).

## Catégories Calibre

**Toutes les catégories de l'utilisatrice dans Calibre**, à reprendre dans l'app (ordre, libellés, filtres). La clé est celle de `vocabulary.categories` (rôle → nom) : l'app lit les noms là plutôt que de les écrire en dur. Nombres de tags avant le dernier passage (il ajoute environ 14 tags à *POV*).

| Catégorie | Clé | État | Contenu |
|---|---|---|---|
| ***Trope*** | `trope` | existante | tropes de romance et d'intrigue (*Enemies to Lovers*, *Forced Proximity*, *Slow Burn*…) — 683 |
| ***Thèmes*** | `themes` | créée | ce dont parle l'histoire, hors tropes, avertissements et ambiance (*Healing*, *Memory Loss*, *Pregnancy*, *Therapy*, *Politics*, *Philosophy*, *Meditation*…) — 205 |
| ***Spice*** | `spice` | renommée (ex-*Smut*) | scènes de sexe, kinks — 827 |
| ***Atmosphère*** | `mood` | existante | ton et ambiance (*Heavy Angst*, *Fluff and Crack*, *Mild Hurt/Comfort*…) — 232 |
| ***Setting*** | `setting` | existante | cadre : AU, époque de l'histoire (*Post-War*, *Eighth Year*), rapport au canon (*EWE*, *Not Epilogue Compliant*), **lieux** (*Hogwarts*, *Malfoy Manor*, *Ministry of Magic*, *St Mungo's Hospital*, *Gringotts*, *Room of Requirement*…), saisons et fêtes (*Christmas*, *Yule Ball*) — 351 |
| ***Lore*** | `magic` | créée (sous le nom *Magie*) | le monde magique : sorts, potions, objets, créatures, institutions et société (*Dark Magic*, *Occlumency*, *Wizengamot*, *Pureblood Politics*, *Quidditch*, *Horcruxes*…) ; ses lieux vont dans *Setting* — 383 |
| ***Références*** | `references` | créée | œuvres, mythologies, musiques, artistes, autres fandoms cités ou qui ont inspiré la fic (*Greek Mythology*, *Inspired by Taylor Swift*…) — 149 |
| ***Ending*** | `ending` | existante | la fin (*HEA*, *Ambiguous/Open Ending*, *Non-HEA*…) — 65 |
| ***POV*** | `pov` | existante | **la voix narrative** : qui raconte et comment (*POV Hermione Granger*, *POV Multiple*, *Dual POV*, *POV First Person*, *POV Third Person*, *Unreliable Narrator*, *Yes It's First Person*, *Touch of Unreliable Narrator*) — 46 |
| ***Format*** | `format` | créée | **le texte lui-même** : sa forme et sa structure (*Letters*, *Texting*, *Songfic*, *Podfic*, *Embedded Art*, *Translation*, *Flashbacks*, *Present Tense*, *Non-Linear Narrative*), et ce qu'il est plutôt que ce qu'il raconte (*Character Study*, *Slice of Life*, *Introspection*, *Stream of Consciousness*, *Poetry*, *No Plot Just Vibes*, *Missing Scenes*, *One Shot Collection*, *Extended Epilogue*…) — 50 |
| ***Fests & crédits*** | `credits` | créée | comment la fic est née : fests, challenges, échanges, prompts, cadeaux, crédits d'art et de bêta, permissions (*HP TrulyMadlyDeeply Fest 2024*, *Marriage Law Challenge*, *Tumblr Prompt*, *Happy Birthday Cortney*, *Art by Elivrayn*, *Betaed*, *Podfic Welcome*…) — 47. L'app peut la tenir à l'écart des filtres de lecture. |
| ***Caractérisation*** | `traits` | existante | qualificatif + personnage (*Auror Hermione Granger*, *Soft Draco Malfoy*, *OOC Draco Malfoy*) — 2 530 |
| ***Featuring*** | `characters` | existante | personnages présents — 476 |
| ***Mentionnés*** | `mentioned` | créée | personnages **et relations** seulement cités : `Nom (mentioned)`, `A/B (mentioned)` — 19 |
| ***Relations*** | `relations` | existante | romances (« / ») en cours — 494 |
| ***Amitiés*** | `friendship` | créée | relations écrites avec « & » (marque d'AO3 d'une amitié ; « / » = romance), **amitiés passées comprises** (`A & B (past)`) — 107 |
| ***Ex*** | `past` | créée (sous le nom *Relations passées*) | romances terminées : `A/B (past)`, et *Divorced…* gardé tel quel — 26 |
| ***TW*** | `warnings` | renommée (ex-*Trigger Warnings*) | avertissements — 614 |
| ***Safe Space*** | `safe` | existante | ce que la fic ne contient pas (*No Cheating*, *No Non-Con*…) — 12 |
| ***Notes d'auteur*** | `notes` | existante | notes de l'auteur au lecteur (« I Wrote This Instead of Sleeping », « Other Character Tags to Be Added »), quel que soit le champ AO3 d'origine — 1 352 |
| ***AO3*** | `ao3` | existante | tags techniques d'AO3 (*F/M*, *Explicit*, *No Archive Warnings Apply*, langue…) — 67 |
| ***Univers*** | `universe` | existante | fandoms (*Harry Potter - J. K. Rowling*, *Wednesday (TV 2022)*…) — 29 |
| ***Ship*** | `ship` | étiquettes du plugin | *Dramione*, *Draco / OC*, *Tomione*… — 19 |
| ***Audience*** | `audience` | étiquettes du plugin | *Rated E/M/T/G*, *Not Rated* |
| ***Longueur*** | `length` | étiquettes du plugin | *One Shot*, *Short*, *Novel*, *Epic* |
| ***Ancienneté*** | `era` | étiquettes du plugin | *Very Old Fic*, *Old Fic*, *Contemporary Fic*, *Modern Fic* |
| ***Type*** | `type` | étiquettes du plugin | *Fanfiction*, *Ebook* |

**Affichage** : dans *Ex*, l'app peut retirer la marque *(past)*, que la catégorie dit déjà, mais **garde *Divorced***, qui est une information. Même logique pour *(mentioned)* dans *Mentionnés*.

Ordre conseillé pour `TagGroups::CATEGORY_ORDER` : *Trope, Thèmes, Spice, Atmosphère, Setting, Lore, Références, Ending, POV, Format, Caractérisation, Featuring, Mentionnés, Relations, Amitiés, Ex, TW, Safe Space, Fests & crédits, Audience, Univers, AO3, Notes d'auteur* (à ajuster selon l'écran ; *Ship*, *Longueur*, *Ancienneté* et *Type* sont les familles du plugin, que l'app traite déjà à part).

### Règles de rangement
- **Rangés par leurs seuls mots**, quelle que soit la catégorie où ils étaient : les crédits (→ *Fests & crédits*), la voix narrative et tout tag de point de vue (→ *POV*), la nature du texte (→ *Format*). Un tag de *Notes d'auteur* reste une note, sauf une fest.
- Les mentions sortent de *Featuring* et de *Relations* ; les relations passées et les amitiés sortent de *Relations* ; les lieux magiques sortent de *Lore* pour *Setting*.
- **Notes d'auteur** : un tag qui est une note au lecteur va dans *Notes d'auteur*, quel que soit son champ AO3 ; l'utilisatrice valide chaque cas.
- **Tags sans catégorie** : chaque passage propose une catégorie ; ce que l'utilisatrice laisse sans catégorie n'est plus proposé.
- Les **noms des catégories** sont un réglage (rôle → nom) ; un renommage est appliqué au passage suivant, une catégorie sous un ancien nom est fusionnée dans la nouvelle.

### Mise à jour continue
Le plugin réapplique ces règles chaque fois que les tags d'un livre changent (ajout, FanFicFare, « Télécharger les métadonnées », correction à la main). Sans fenêtre : une ligne dans la barre d'état et dans un journal consultable depuis son menu. À l'ajout d'une fic, l'aperçu propose aussi la catégorie des tags nouveaux et la fusion des tags proches.

### Copies de sécurité
Avant chaque passage, le plugin copie la base, les catégories avec leurs icônes et ses réglages dans `Documents\Sauvegardes Calibre\fanfic-tagger` (dossier réglable ; les 3 dernières gardées, nombre réglable ; environ 12 Mo chacune).

## Vocabulaire publié dans `fanfic_tagger.json`

Clé `vocabulary`, réécrite à chaque chargement du plugin et à chaque enregistrement de ses réglages (contenu réel) :

```json
"vocabulary": {
  "categories": {
    "ao3": "AO3",
    "audience": "Audience",
    "characters": "Featuring",
    "credits": "Fests & crédits",
    "ending": "Ending",
    "era": "Ancienneté",
    "format": "Format",
    "friendship": "Amitiés",
    "length": "Longueur",
    "magic": "Lore",
    "mentioned": "Mentionnés",
    "mood": "Atmosphère",
    "notes": "Notes d'auteur",
    "past": "Ex",
    "pov": "POV",
    "references": "Références",
    "relations": "Relations",
    "safe": "Safe Space",
    "setting": "Setting",
    "ship": "Ship",
    "spice": "Spice",
    "themes": "Thèmes",
    "traits": "Caractérisation",
    "trope": "Trope",
    "type": "Type",
    "universe": "Univers",
    "warnings": "TW"
  },
  "eras": [
    {
      "before_year": 2010,
      "tag": "Very Old Fic"
    },
    {
      "before_year": 2015,
      "tag": "Old Fic"
    },
    {
      "before_year": 2020,
      "tag": "Contemporary Fic"
    },
    {
      "tag": "Modern Fic"
    }
  ],
  "former_lengths": {
    "Huge Fic": "Epic",
    "Long Fic": "Novel",
    "Short Fic": "Short"
  },
  "former_types": {
    "Book": "Ebook"
  },
  "lengths": [
    {
      "rule": "one chapter (fanfics only)",
      "tag": "One Shot"
    },
    {
      "max_words": 50000,
      "tag": "Short"
    },
    {
      "max_words": 250000,
      "tag": "Novel"
    },
    {
      "tag": "Epic"
    }
  ],
  "ratings": [
    "Rated E",
    "Rated M",
    "Rated T",
    "Rated G",
    "Not Rated"
  ],
  "types": {
    "book": "Ebook",
    "fanfic": "Fanfiction"
  }
}
```

Les autres clés restent : `ships`, `short_max`, `long_max`, `words_column`, `chapters_column`, `complete_column`… L'app peut lire ces listes au lieu de les recopier dans `FanficTaggerSettings`.

## Ce que l'app a maintenant à faire
1. Lire *Ebook* (plus *Book*), les longueurs *Short*, *Novel*, *Epic* (plus *Short Fic*, *Long Fic*, *Huge Fic*) et le reste de `vocabulary`.
2. Reprendre **le tableau des 27 catégories** ci-dessus (ordre, écrans, filtres), en lisant les noms dans `vocabulary.categories`. Nouvelles depuis la dernière version de l'app : *Mentionnés*, *Ex*, *Amitiés*, *Références*, *Lore*, *Thèmes*, *Format*, *Fests & crédits* ; *POV* et *Format* ont un contenu redéfini (voix narrative / texte lui-même).
3. Reconnaître les formes normalisées : `(mentioned)`, `(past)`, `POV Nom complet`.
4. Retirer de `tag_names` les alias de personnages repris par le plugin (liste ci-dessus), et garder les univers. La table `CATEGORY_LABELS` (Smut → Spice, Trigger Warnings → TW) n'est plus nécessaire : les noms viennent de Calibre.
5. Faire une synchronisation après le dernier passage : le reste en découle.
