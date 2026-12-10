# Passation Fanfic Tagger → calibre-library (B1 et B3)

À transmettre à l'agent de l'app calibre-library.

## État

Le plugin Fanfic Tagger 1.4.0 est installé et **tous les passages sur la bibliothèque sont faits** (10/12/2026, cinq passages) : variantes, mentions, relations passées, *Ebook*, longueurs des livres ; majuscules, « - Freeform », nouvelles longueurs (*Short*, *Novel*, *Epic*) et *Amitiés* ; *Références*, *Magie*, *Thèmes*, *Format* ; *Magie* renommée *Lore* (ses lieux dans *Setting*), *Relations passées* fusionnée dans *Ex*, *(Harry Potter)* retiré de tous les tags, 109 regroupements ; enfin *Fests & crédits*, les prénoms complétés et « - Relationship » retiré. **Ceci est le compte rendu final** : le vocabulaire ci-dessous est le contenu réel de `fanfic_tagger.json`, et l'app peut maintenant retirer ses alias de `tag_names` (voir la fin). Bilan : 12 403 tags, dont 8 780 rangés dans les 27 catégories ; les 3 623 autres sont sans catégorie, soit écartés exprès par l'utilisatrice, soit sans règle qui les reconnaisse.

## Ce qui change dans Calibre (après le passage)

### Type et longueur des livres (B1)
- Le tag *Book* devient ***Ebook*** sur les 61 livres. *Fanfiction* ne change pas.
- **Les tags de longueur sont renommés, pour les fanfics comme pour les livres** : *Short Fic* → ***Short*** (≤ 50 000 mots), *Long Fic* → ***Novel*** (≤ 250 000), *Huge Fic* → ***Epic*** (au-delà) ; *One Shot* ne change pas (fanfics seulement, un chapitre). Les mêmes mots valent pour les livres et pour les fanfics : l'app n'a plus à les traduire (`FanficTaggerSettings::LENGTHS` à changer, ou mieux : lire `vocabulary.lengths`).
- Les livres reçoivent un tag de longueur avec les mêmes seuils (jamais *One Shot*) : 60 tags posés, soit 5 *Short*, 52 *Novel*, 4 *Epic*. Pas de ship, de rating ni d'époque pour un livre.
- `#words` est rempli pour *Harry, a history* : **108 462 mots**. Les livres sont comptés par la méthode de *Count Pages* reproduite (ICU, langue du livre dans Calibre, puis celle de l'EPUB, puis celle de l'interface), et 58 des 61 retrouvent exactement leur valeur. Pour une fanfic, le chiffre de la préface reste la référence ; on ne compte le texte que si la préface n'en donne pas. Seul un `#words` vide est rempli.
- Pas de ship, rating ni époque pour les livres.

### Variantes d'écriture remplacées (B3, décision 013)
Le plugin remplace seulement ce qui dit la même chose autrement. Les règles se règlent dans le plugin (onglet « Variantes ») :
- **Table d'alias**, au format `Référence = variante | variante`. Elle reprend les alias de `tag_names` validés : *Draco Malfoy* ← Draco M., Draco, drago, Drago Malefoy, malefoy, malfoy, dracomalfoy, dragomalefoy ; *Hermione Granger* ← Hermione G., Hermione, hermionegranger ; *Ron Weasley* ← Ron, ronweasley, Ronald Weasley ; *Astoria Greengrass* ← astoriagreengrass, Astoria Malfoy ; *Narcissa Black Malfoy* ← Narcissa Malfoy ; *Mrs Granger* / *Mr Granger* ← les formes « (Harry Potter) », Mrs. Granger, Hermione Granger's Mother / Father ; *Theodore Nott* ← Theo Nott ; *Madam Rosmerta*, *The Bloody Baron*, *Tracey Davis*, *Lee Jordan* sans précision de fandom ; *OC - minor character*. La table contient aussi une centaine de tropes et d'autres tags (*Slow Burn* ← slowburn, *Dual POV* ← DualPOV…), et **109 regroupements** d'un même tag écrit autrement (pluriel, tiret, article, accent, « ? » final, sigle AO3), vers la forme d'AO3 sinon la plus utilisée : *Soul Bond* ← Soul Bonds, *Co-Workers* ← Coworkers, *Depression* ← Dépression, *Harry Potter Epilogue What Epilogue | EWE* ← EWE, *Harry Potter* ← Harrypotter (le tag du fandom)… Les tags restent dans leur langue d'origine. Les variantes de majuscules n'existent pas dans Calibre (il n'en garde qu'une) ; si l'app en voit, elles viennent d'ailleurs. Jamais regroupés : « / » et « & », *Voldemort* / *Tom Riddle* / *Tom Riddle | Voldemort*, *The Grey Lady* / *Helena Ravenclaw* (pas la même chose pour un lecteur). *harry*, *potter*, *harrypotter* ne sont **pas** remplacés : ce sont des hashtags du fandom, qui restent bruts et que l'app range sous l'univers. *Tom Riddle | Voldemort* et *Helena Ravenclaw | The Grey Lady* restent tels quels.
- **Précisions de fandom et de site** retirées des personnages, et ***(Harry Potter)* retiré de tous les tags** (*Occlumency (Harry Potter)* → *Occlumency*, *Crucio | Cruciatus Curse (Harry Potter)* → *Crucio | Cruciatus Curse* ; réglage « Retirée de tous les tags », aucun conflit avec un autre fandom dans la bibliothèque) : *Crookshanks (Harry Potter)* → *Crookshanks*, *Kreacher - Character* → *Kreacher*. Exceptions, quand le nom seul serait un mot courant : *Thing (Addams Family)*, *Hazard (Harry Potter)*, *Savage (Harry Potter)*. *Hogwarts - Character* → *Hogwarts Castle*.
- **Qualificatif + personnage** : le nom est toujours écrit en entier (*Soft Draco* → *Soft Draco Malfoy*, *Supportive Narcissa* → *Supportive Narcissa Black Malfoy*, *Funny Theo* → *Funny Theodore Nott*) et les sigles restent en capitales (*ooc draco* → *OOC Draco Malfoy*). Les prénoms reconnus seuls sont ceux d'une quarantaine de personnages dont le prénom ne désigne qu'eux (*Draco*, *Hermione*, *Ron*, *Pansy*, *Narcissa*, *Lucius*, *Ginny*, *Theo*, *Neville*, *Scorpius*, *Blaise*…) ; pas les prénoms qui sont aussi des mots courants (*Rose*, *Lavender*, *Dean*, *Teddy*), ni *Harry*. Une phrase n'est pas complétée (*Save Theo*, *Except Lucius*), ni une relation dont un côté resterait incomplet (*Harry/Ginny* reste tel quel).
- **Relations** : chaque nom passe par la table (*Hermione/Draco* → *Hermione Granger/Draco Malfoy*), et les noms sont remis dans l'ordre le plus fréquent de la bibliothèque (*Draco Malfoy/Hermione Granger* → *Hermione Granger/Draco Malfoy*). Un `/` ne devient jamais un `&`. Les étiquettes de ship du plugin (*Draco / OC*) ne sont jamais réécrites. *Dramione* est toujours ajouté à part, et les relations brutes restent.
- **Majuscule à chaque mot** : les majuscules sont seulement ajoutées, jamais retirées (*slow burn* → *Slow Burn* ; *Graphic Depictions Of Violence*, tag d'AO3, ne change pas). Petits mots en minuscules au milieu (*Enemies to Lovers*), sigles en capitales, `(mentioned)` / `(past)` gardent leur format. Exceptions réglables (*Dom/sub*, écriture d'AO3).
- **« - Freeform » retiré** de tous les tags (*Fake News - Freeform* → *Fake News*) ; un tag qui devient égal à un tag existant le rejoint (*dramione - Freeform* → *Dramione*).
- **Tags proches** : un tag nouveau qui ressemble à un tag existant (même tag écrit autrement, forme d'un tag AO3 *A | B*, faute de frappe comme *Mutual Pinning* / *Mutual Pining*) est proposé à la fusion dans l'aperçu ; l'utilisatrice choisit, et une fusion s'ajoute à la table d'alias.
- Ne sont pas remplacés : les fandoms, le rating brut (*Mature* reste, *Rated M* est ajouté), ni les tags seulement voisins.

### Formes normalisées que l'app peut reconnaître
- **Mention** : `Nom (mentioned)` ou `A/B (mentioned)`, quelle que soit la forme d'origine (*Mentioned Dobby (Harry Potter)* → *Dobby (mentioned)*, *Ron Weasley(mentioned)* → *Ron Weasley (mentioned)*).
- **Relation passée** : `A/B (past)` (*Past Draco Malfoy/Astoria Greengrass* → *Astoria Greengrass/Draco Malfoy (past)*).

### Catégories Calibre

**Toutes les catégories de l'utilisatrice dans Calibre**, à reprendre dans l'app (ordre, libellés, filtres). La clé est celle de `vocabulary.categories` (rôle → nom) : l'app lit les noms là plutôt que de les écrire en dur. Les nombres de tags sont ceux du 10/12/2026, après le dernier passage.

| Catégorie | Clé | État | Contenu |
|---|---|---|---|
| ***Trope*** | `trope` | existante | tropes de romance et d'intrigue (*Enemies to Lovers*, *Forced Proximity*, *Slow Burn*…) — 684 tags |
| ***Thèmes*** | `themes` | créée | ce dont parle l'histoire, hors tropes, avertissements et ambiance (*Healing*, *Memory Loss*, *Pregnancy*, *Therapy*, *Politics*, *Philosophy*, *Meditation*…) — 202 |
| ***Spice*** | `spice` | renommée (ex-*Smut*) | scènes de sexe, kinks — 827 |
| ***Atmosphère*** | `mood` | existante | ton et ambiance (*Heavy Angst*, *Fluff and Crack*, *Mild Hurt/Comfort*…) ; *Character Study*, *Slice of Life*, *Introspection* en sortent pour *Format* — 235 |
| ***Setting*** | `setting` | existante | cadre : AU, époque de l'histoire (*Post-War*, *Eighth Year*), **lieux** (*Hogwarts*, *Malfoy Manor*, *Ministry of Magic*, *St Mungo's Hospital*, *Gringotts*, *Room of Requirement*…), saisons et fêtes (*Christmas*, *Yule Ball*, *Summer*) — 356 |
| ***Lore*** | `magic` | créée (sous le nom *Magie*, renommée *Lore*) | le monde magique : sorts, potions, objets, créatures, institutions et société (*Dark Magic*, *Occlumency*, *Wizengamot*, *Pureblood Politics*, *Quidditch*, *Horcruxes*…) ; ses lieux vont dans *Setting* — 383 |
| ***Références*** | `references` | créée | œuvres, mythologies, musiques, artistes, autres fandoms cités ou qui ont inspiré la fic (*Greek Mythology*, *Inspired by Taylor Swift*, *Beauty and the Beast Elements*…) — 149 |
| ***Ending*** | `ending` | existante | la fin (*HEA*, *Ambiguous/Open Ending*, *Non-HEA*…) — 65 |
| ***POV*** | `pov` | existante | **la voix narrative** : qui raconte et comment (*POV Hermione Granger*, *Dual POV*, *POV First Person*, *POV Third Person* ← *Third Person* / *Third Person POV*, *Unreliable Narrator*, *Yes It's First Person*, *Touch of Unreliable Narrator*) — 43 |
| ***Format*** | `format` | créée | la forme et la nature du texte lui-même, sa structure (*Letters*, *Texting*, *Songfic*, *Podfic*, *Embedded Art*, *Translation*, *Flashbacks*, *Present Tense*, *Non-Linear Narrative*), et ce qu'il est plutôt que ce qu'il raconte (*Character Study*, *Slice of Life*, *Introspection*, *Stream of Consciousness*, *Poetry*, *No Plot Just Vibes*, *Missing Scenes*, *One Shot Collection*, *Extended Epilogue*…) — 32 |
| ***Fests & crédits*** | `credits` | créée | comment la fic est née : fests, challenges, échanges, prompts, cadeaux, crédits d'art et de bêta, permissions (*HP TrulyMadlyDeeply Fest 2024*, *Marriage Law Challenge*, *Tumblr Prompt*, *Happy Birthday Cortney*, *Art by Elivrayn*, *Betaed*, *Podfic Welcome*…)  — 47 tags, dont une vingtaine sortis de *Lore*, *Spice*, *TW*, *Setting*, *Notes d'auteur* où leurs mots les avaient envoyés. L'app peut la tenir à l'écart des filtres de lecture. |
| ***Caractérisation*** | `traits` | existante | qualificatif + personnage (*Auror Hermione Granger*, *Soft Draco Malfoy*, *OOC Draco Malfoy*) — 2 533 |
| ***Featuring*** | `characters` | existante | personnages présents — 476 |
| ***Mentionnés*** | `mentioned` | créée | personnages **et relations** seulement cités : `Nom (mentioned)`, `A/B (mentioned)` — 19 |
| ***Relations*** | `relations` | existante | romances (« / ») en cours — 494 |
| ***Amitiés*** | `friendship` | créée | relations écrites avec « & » (marque d'AO3 d'une amitié ; « / » = romance), **amitiés passées comprises** (`A & B (past)`) — 107 |
| ***Ex*** | `past` | créée (sous le nom *Relations passées*, renommée *Ex*) | romances terminées : `A/B (past)`, et *Divorced…* gardé tel quel — 26. **Affichage** : dans cette catégorie, l'app peut retirer la marque *(past)*, que la catégorie dit déjà, mais **garde *Divorced***, qui est une information. Même logique pour *(mentioned)* dans *Mentionnés*. |
| ***TW*** | `warnings` | renommée (ex-*Trigger Warnings*) | avertissements — 614 |
| ***Safe Space*** | `safe` | existante | ce que la fic ne contient pas (*No Cheating*, *No Non-Con*…) — 12 |
| ***Notes d'auteur*** | `notes` | existante | notes de l'auteur au lecteur (« I Wrote This Instead of Sleeping », « Other Character Tags to Be Added »), quel que soit le champ AO3 d'origine — 1 352 |
| ***AO3*** | `ao3` | existante | tags techniques d'AO3 (*F/M*, *Explicit*, *No Archive Warnings Apply*, langue…) — 67 |
| ***Univers*** | `universe` | existante | fandoms (*Harry Potter - J. K. Rowling*, *Wednesday (TV 2022)*…) — 29 |
| ***Ship*** | `ship` | existante (étiquettes du plugin) | *Dramione*, *Draco / OC*, *Tomione*… — 19 |
| ***Audience*** | `audience` | existante (étiquettes du plugin) | *Rated E/M/T/G*, *Not Rated* |
| ***Longueur*** | `length` | existante (étiquettes du plugin) | *One Shot*, *Short*, *Novel*, *Epic* |
| ***Ancienneté*** | `era` | existante (étiquettes du plugin) | *Very Old Fic*, *Old Fic*, *Contemporary Fic*, *Modern Fic* |
| ***Type*** | `type` | existante (étiquettes du plugin) | *Fanfiction*, *Ebook* |

Ordre conseillé pour `TagGroups::CATEGORY_ORDER` : *Trope, Thèmes, Spice, Atmosphère, Setting, Lore, Références, Ending, POV, Format, Caractérisation, Featuring, Mentionnés, Relations, Amitiés, Ex, TW, Safe Space, Fests & crédits, Audience, Univers, AO3, Notes d'auteur* (à ajuster selon l'écran ; *Ship*, *Longueur*, *Ancienneté* et *Type* sont les familles du plugin, que l'app traite déjà à part).

- Les mentions sortent de *Featuring* (et de *Relations*), les relations passées et les amitiés sortent de *Relations*.
- **Notes d'auteur** : un tag qui est une note de l'auteur au lecteur (« Other Character Tags to Be Added », « I'm not listing them all lol ») va dans *Notes d'auteur*, quel que soit le champ AO3 où il a été écrit ; l'utilisatrice valide au cas par cas.
- **Rangement des tags sans catégorie** : le passage propose une catégorie à chacun (environ 1 000 sur 4 700) ; l'utilisatrice valide ; ce qu'elle laisse sans catégorie n'est plus proposé.
- Les **noms des catégories** où le plugin range les tags sont un réglage (rôle → nom).

### Mise à jour continue
Le plugin réapplique ces règles chaque fois que les tags d'un livre changent : ajout, FanFicFare, « Télécharger les métadonnées », correction à la main d'une variante de la table. Il ne montre pas de fenêtre ; il écrit une ligne dans la barre d'état et dans un journal consultable depuis son menu.

## Vocabulaire publié dans `fanfic_tagger.json`

Une nouvelle clé `vocabulary`, réécrite à chaque chargement du plugin et à chaque enregistrement de ses réglages :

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

Les autres clés restent : `ships`, `short_max`, `long_max`, `words_column`, `chapters_column`, `complete_column`… L'app peut lire ces listes au lieu de les recopier dans `FanficTaggerSettings`. `categories` lui donne les noms des catégories par rôle.

## Ce que l'app a maintenant à faire
1. Lire *Ebook* (ne plus avoir besoin de *Book*), les longueurs *Short*, *Novel*, *Epic* (plus de *Short Fic*, *Long Fic*, *Huge Fic*) et le vocabulaire de `vocabulary`.
2. Reprendre **toutes les nouvelles catégories** (*Mentionnés*, *Ex*, *Amitiés*, *Références*, *Lore*, *Thèmes*, *Format*, *Fests & crédits*) et **l'ensemble du tableau des catégories ci-dessus** dans l'ordre des catégories et les écrans, et lire leurs noms dans `vocabulary.categories`.
3. Retirer de `tag_names` les alias de personnages repris par le plugin (liste ci-dessus), et garder les univers. Les noms *Spice* et *TW* viennent maintenant de Calibre : la table `CATEGORY_LABELS` (Smut → Spice, Trigger Warnings → TW) n'est plus nécessaire.
4. Faire une synchronisation : le reste en découle.
