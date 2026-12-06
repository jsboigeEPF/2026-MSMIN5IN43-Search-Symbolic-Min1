# Contrats du projet

Ce document fixe ce que **tout le code du groupe doit respecter** pour que chacun puisse avancer seul (voir [FEUILLE-DE-ROUTE.md §9](FEUILLE-DE-ROUTE.md)). Il est la référence : si le code et ce document divergent, l'un des deux a un bug.

> **Statut : proposition du 6 décembre**, préparée par Rémi pour le RDV 0, à valider ou corriger par Nicolas et Nassim.
> Une fois validé, **tout changement d'un contrat passe par une PR approuvée par les trois**, puisqu'il touche le travail de chacun. Les contrats sont ce document, `src/provenance/claims.py`, `data/sample/films.csv` et `tests/fixtures/mini.*`.

En bref :

| Contrat | Fichier | Statut |
|---|---|---|
| C1 Affirmations | [`src/provenance/claims.py`](src/provenance/claims.py), §2 à §4 ci-dessous | Proposé, testé |
| C2 Périmètre | [`data/sample/films.csv`](data/sample/films.csv), §1 | Liste complète : 201 films, produite par `harvest/films.py` |
| C3 Jeu d'exemple | [`tests/fixtures/`](tests/fixtures/), §6 | Proposé, testé |
| C4 Résolution | README, section « Règle de résolution (C4) », §7 | Figée le 6 décembre, avant l'annotation |

---

## 1. Décisions de cadrage

**Périmètre.** Les films nommés à l'Oscar du meilleur film lors des cérémonies 73 (2001) à 98 (2026), c'est-à-dire les films sortis de 2000 à 2025, soit environ 200 films. On définit le périmètre par **la cérémonie**, pas par l'année du film : c'est justement l'ambiguïté que le projet étudie.

**Sources.** Wikidata (Nicolas), Wikipédia **en anglais** (Nassim) et OMDb (Rémi). DBpedia reste prévu dans le contrat en remplacement si la clé OMDb est refusée. Wikipédia en anglais plutôt qu'en français, parce que l'infobox film y est plus homogène et que la page « List of Academy Award-winning films » donne le nombre d'Oscars de chaque film dans un seul tableau.

**Clé d'alignement.** L'identifiant IMDb (`tt…`), partout. Un film du graphe a pour IRI sa page IMDb : `https://www.imdb.com/title/tt6751668`.

**Propriétés.** Il y en a cinq, choisies parce que **les trois sources les donnent presque toutes** (sinon le décompte « une seule source » ne mesurerait que nos trous de moissonnage) et parce qu'elles produisent des contradictions intéressantes :

| Propriété | Type | Valeur | Pourquoi |
|---|---|---|---|
| `runtime` | fonctionnelle | minutes, `xsd:integer` | Versions longues, arrondis : contradictions fréquentes et faciles à expliquer |
| `releaseYear` | fonctionnelle | `xsd:gYear` | Festival contre sortie en salle : contradictions de « date » pour la typologie |
| `oscarsWon` | fonctionnelle | `xsd:integer` | Une valeur, trois méthodes d'extraction (champ structuré, tableau, regex sur texte libre). Wikidata est incomplet sur certains films (4 Oscars au lieu de 7 pour Oppenheimer, constaté le 6 décembre) : de **vraies** erreurs, et un cas où la source la plus fiable a tort |
| `director` | multi-valuée | IRI `ex:person_<nom>` | Plusieurs réalisateurs légitimes : des absences, jamais de contradiction. Montre la normalisation des noms |
| `award` | multi-valuée | IRI, seulement `ex:OscarBestPicture` | Le fait de la démonstration : « *Parasite* a reçu l'Oscar du meilleur film » |

Pour `award`, la liste est volontairement fermée au meilleur film, puisque c'est le périmètre. L'étendre aux autres catégories est un changement de contrat.

---

## 2. C1 : le format des affirmations

Une affirmation, c'est **ce qu'une source dit, à une date, sur une propriété d'un film**, déjà normalisé. Chaque moissonneur produit un fichier JSON Lines, une affirmation par ligne :

```json
{"entity_id": "tt6751668", "property": "runtime", "value": "132", "source": "omdb", "as_of": "2026-12-07T10:10:00Z", "method": "structured_field", "source_revision": null}
```

| Champ | Contenu |
|---|---|
| `entity_id` | Identifiant IMDb, toujours (`tt` suivi de 7 à 9 chiffres) |
| `property` | L'une des 5 propriétés du §1 |
| `value` | **Chaîne**, déjà normalisée : `"132"`, `"2019"`, ou une IRI complète pour `director` et `award` |
| `source` | `wikidata`, `wikipedia`, `omdb` ou `dbpedia` |
| `as_of` | Date de **l'état de la source** que décrit l'affirmation, en UTC, format `2026-12-07T10:00:00Z`. Moisson normale : l'heure de la requête (`utc_now()`). Moisson d'un état passé (`--as-of`) : l'horodatage de la révision lue |
| `method` | `structured_field` (champ d'API ou SPARQL), `infobox_field`, `table_parsing` ou `free_text_regex` |
| `source_revision` | Identifiant de révision (Wikidata, Wikipédia) sous forme de chaîne, sinon `null` |

Il n'y a **ni type ni confiance** dans le fichier : le type se déduit de la propriété (`PROPERTIES`), et la confiance se calcule (§4). Un moissonneur n'a donc rien à décider à leur sujet.

**Les outils de `claims.py`** :
- `claim(...)` construit une affirmation et la valide ;
- `person(nom)` donne l'IRI d'un réalisateur ;
- `write_jsonl(...)` et `read_jsonl(...)` écrivent et lisent un fichier en validant chaque ligne ;
- `validate(...)` lève une erreur au moindre écart.

### Règles d'extraction

- **N'émettre que ce que la source dit.** Une absence n'est pas une valeur : pas d'affirmation. Il y a une exception pour `oscarsWon`, qui vaut `0` quand la source a une fiche pour le film sans aucun Oscar gagné.
- **Plusieurs valeurs pour une propriété fonctionnelle dans une même source** (deux durées sur Wikidata, par exemple) : on émet une affirmation par valeur. C'est une contradiction interne, à garder pour la typologie. Il y a une exception pour `releaseYear`, où l'on retient **la plus petite année** donnée par la source (première sortie publique, festivals compris).
- **Réalisateurs** : toujours passer par `person(nom)`, qui supprime accents, casse et ponctuation. « Bong Joon-ho » et « Bong Joon Ho » donnent la même IRI. Les variantes qui restent (« Alejandro G. Iñárritu » contre « Alejandro González Iñárritu ») sont des différences de format à documenter dans la typologie, pas à corriger à la main.

### Ce que chaque source fournit

| Propriété | Wikidata (Nicolas) | Wikipédia en (Nassim) | OMDb (Rémi) |
|---|---|---|---|
| `runtime` | `P2047` | infobox « Running time » | `Runtime` (« 132 min ») |
| `releaseYear` | `P577`, plus petite année | infobox « Release dates », plus petite année | `Year` |
| `oscarsWon` | nombre de `P166` dont le prix a `P1027` = AMPAS (`Q212329`). Attention : filtrer par `P31 = Q19020` en oublie la moitié (testé le 6 décembre) | tableau de « List of Academy Award-winning films », colonne *Awards* (`table_parsing`) | `Awards` : « Won 4 Oscars… » ; `0` si « Nominated for… » (`free_text_regex`) |
| `director` | `P57`, libellé anglais | infobox « Directed by » | `Director`, séparé par des virgules |
| `award` | `P166 = Q102427` | lauréats des tableaux de « Academy Award for Best Picture » (`table_parsing`) | non disponible |

Sauf mention contraire, Wikidata et OMDb utilisent `structured_field` et l'infobox Wikipédia `infobox_field`.

### Interface d'un moissonneur

Chaque moissonneur `src/provenance/harvest/<source>.py` expose :

- une fonction `harvest(films) -> list[dict]`, où `films` contient les lignes de `films.csv` (des dicts) et le résultat les affirmations validées. Le moissonneur Wikidata accepte en plus `as_of=None` ;
- une commande `python -m provenance.harvest.<source>`, qui écrit `data/raw/claims/<source>.jsonl`.

Les réponses brutes de l'API sont mises en cache dans `data/raw/<source>/`, ce qui permet de relancer la commande sans réseau. `data/raw/` n'est jamais commité. Les tests utilisent de petites réponses d'API enregistrées dans `tests/fixtures/<source>/`.

---

## 3. Le graphe

| Élément | Forme |
|---|---|
| Film | `imdb:tt6751668` (`https://www.imdb.com/title/`) |
| Propriété | `ex:runtime`, `ex:releaseYear`, `ex:oscarsWon`, `ex:director`, `ex:award` (`ex:` = `http://example.org/`) |
| Affirmation | `ex:claim_<source>_<imdb>_<propriété>_<valeur>_<as_of>`, donné par `claim_iri()`. Déterministe : la même affirmation a la même IRI chez tout le monde |
| Source | `ex:Wikidata`, `ex:Wikipedia`, `ex:OMDb`, `ex:DBpedia`. Le graphe déclare **toutes** les sources du contrat : `ex:Wikidata a ex:Source ; rdfs:label "Wikidata" .` |
| Annotations | `prov:wasDerivedFrom` (la source), `prov:generatedAtTime` (`as_of`, en `xsd:dateTime`), `ex:method` (chaîne), `ex:confidence` (`xsd:decimal`), `ex:sourceRevision` (chaîne, si connue) |

Exemple, tiré de `tests/fixtures/mini.ttl` :

```turtle
<< imdb:tt6751668 ex:runtime 132 ~ ex:claim_omdb_tt6751668_runtime_132_20261207T101000Z >>
    prov:wasDerivedFrom ex:OMDb ;
    prov:generatedAtTime "2026-12-07T10:10:00Z"^^xsd:dateTime ;
    ex:method "structured_field" ;
    ex:confidence 0.8 .
```

**Les faits des sources sont réifiés mais pas assertés.** La syntaxe `<< … ~ … >>` réifie le triplet sans l'affirmer, contrairement à l'annotation `{| … |}`. Le graphe contient donc *ce que disent les sources*, sans que le graphe lui-même les tienne pour vrais. Après résolution, les **valeurs retenues** sont ajoutées comme triplets ordinaires (`imdb:tt6751668 ex:runtime 132 .`). On obtient deux vues dans un même graphe : c'est la piste de l'exercice 4 de SW-10 (FEUILLE-DE-ROUTE §6.2).

---

## 4. Confiance

`confidence(affirmation)` = fiabilité *a priori* de la source × qualité de la méthode, arrondie à 3 décimales. Cette valeur est écrite dans le graphe.

| Source | Fiabilité | | Méthode | Qualité |
|---|---|---|---|---|
| wikidata | 0,9 | | structured_field | 1,0 |
| wikipedia | 0,85 | | infobox_field | 0,9 |
| omdb | 0,8 | | table_parsing | 0,8 |
| dbpedia | 0,8 | | free_text_regex | 0,6 |

Ces valeurs sont **figées depuis le 6 décembre**, avec la règle C4, avant l'annotation du jeu de référence : les ajuster après avoir vu les bonnes réponses fausserait l'évaluation. Elles appartiennent au lot B (Rémi). Les changer imposerait de régénérer `mini.ttl`.

---

## 5. Définitions communes

Ce sont les définitions que les requêtes SPARQL-star (lot A), la résolution (lot B) et le vérificateur (lot C) implémentent **chacun de leur côté**. Sur le jeu d'exemple, les trois doivent retrouver les réponses de `tests/fixtures/mini_expected.json`.

- **Vue courante.** Pour chaque (film, propriété, source), on ne garde que les affirmations dont `as_of` est le plus récent. Les états plus anciens ne servent qu'à la question « qu'est-ce qui a changé ? ».
- **Fait mono-source.** Un (film, propriété, valeur) soutenu par exactement **une source distincte** dans la vue courante. On compte les sources, pas les affirmations.
- **Contradiction.** Un (film, propriété **fonctionnelle**) qui a au moins 2 valeurs distinctes dans la vue courante, toutes sources confondues, y compris au sein d'une même source. Une propriété multi-valuée ne se contredit jamais.
- **Changement.** Un (film, propriété, source) dont l'ensemble des valeurs diffère entre deux `as_of` consécutifs de cette source. Limite : un ensemble vide ne s'observe pas, puisque sans affirmation il n'y a pas de date.
- **Égalité de deux valeurs.** On compare exactement les chaînes normalisées : 132 ≠ 131. Une éventuelle tolérance relève de la règle C4, pas des définitions.

Le recoupement a été fait en Python sur `mini.jsonl` et en SPARQL-star sur `mini.ttl`. En SPARQL, la vue courante s'écrit avec une sous-requête `{ SELECT ?s ?p ?src (MAX(?d) AS ?latest) WHERE { … } GROUP BY ?s ?p ?src }`, jointe aux affirmations datées de `?latest` (voir `queries/mono_source.rq`). Un `FILTER NOT EXISTS` donne le même résultat, mais compare chaque affirmation à toutes les autres. Sur 3 sources × 201 films avec un historique, cela fait 16 s par requête contre 0,03 s (constaté par Nicolas, mesuré le 6 décembre) : **ne pas l'utiliser**.

---

## 6. C3 : le jeu d'exemple

Il comprend trois fichiers dans `tests/fixtures/` : `mini.jsonl` (39 affirmations), `mini.ttl` (**les mêmes**, sous forme de graphe) et `mini_expected.json` (les réponses attendues). Les valeurs sont **illustratives**, écrites à la main pour couvrir chaque cas : il ne faut jamais les présenter comme des résultats.

| Film | Cas couvert |
|---|---|
| Parasite | Durée 131 contre 132 (une source contre deux). Le même réalisateur écrit de deux façons. L'Oscar du meilleur film affirmé par 2 sources (la démonstration du §4 de la feuille de route) |
| Oppenheimer | Wikidata **change** entre le 1ᵉʳ février 2024 (0 Oscar) et le 7 décembre 2026 (4). Contradiction 4 contre 7 où la source la plus fiable a tort |
| Crash | Année 2004 contre 2005. Deux réalisateurs : propriété multi-valuée, donc **pas** une contradiction, mais un fait mono-source |
| Roma | 2 contre 3 Oscars, une source chacun : **égalité** au vote majoritaire. Film non lauréat, donc pas d'`award` |

`tests/test_contrats.py` vérifie trois choses :
- `mini.jsonl` respecte C1 ;
- `mini.ttl` contient **exactement** les quads attendus pour ces affirmations, sans aucun fait asserté ;
- la requête « qui affirme quoi » fonctionne avec pyoxigraph.

Pour le lot A, le test de `build.py` se résume donc à `set(build(mini.jsonl)) == set(mini.ttl)`.

---

## 7. C4 : la règle de résolution (figée le 6 décembre)

Rédigée dans le README (section « Règle de résolution (C4) ») et figée le 6 décembre, avant l'annotation du jeu de référence. Le vérificateur (lot C) la réimplémente **à partir du texte seul**. Elle doit préciser :

- les stratégies : vote majoritaire (la baseline), priorité de source, confiance maximale, vote pondéré, valeur la plus récente ;
- la formule de la stratégie principale et le traitement des égalités ;
- le format de sortie `resolved.csv` : `entity_id, property, value, score, strategy`, une ligne par (film, propriété fonctionnelle, stratégie). Les valeurs de la stratégie principale sont ensuite assertées dans le graphe final par le pipeline (lot A).

À savoir : avec les valeurs du §4, une combinaison 1 − Π(1 − cᵢ) retient **4** Oscars pour Oppenheimer (Wikidata seul, 0,9) contre 7 (Wikipédia et OMDb, 0,834), alors que la bonne réponse est 7. La règle doit donc tenir compte du fait qu'une source structurée peut être **incomplète** sur un décompte.

---

## 8. Qui produit quoi

| Fichier | Produit par | Lu par |
|---|---|---|
| `data/sample/films.csv` (C2) | A (version complète) | les trois moissonneurs |
| `data/raw/claims/<source>.jsonl` (C1) | chaque moissonneur | A (graphe), B (résolution), C (vérificateur) |
| graphe `.ttl` ou `.trig` | A | B (comparaison des encodages), C (vérificateur, visualisation) |
| `resolved.csv` (C4) | B | A (faits retenus assertés), C (vérificateur) |

`data/sample/films.csv` contient `imdb_id, qid, title, enwiki`, c'est-à-dire **seulement des identifiants**. On n'y met aucune valeur de propriété, sinon le périmètre favoriserait une source. Les 10 films proposés (8 lauréats, 2 simples nommés : Avatar et Roma) ont été choisis pour leurs pièges : versions longues (Le Retour du roi, Avatar), festival contre sortie (Crash), film étranger (Roma, Parasite), cérémonie récente (Oppenheimer). Leurs identifiants ont été récupérés sur Wikidata le 6 décembre.
