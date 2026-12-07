# Provenance multi-sources avec RDF-star

## Groupe

| Membre | Contribution principale |
|---|---|
| @remiLesanne | Lot B : moissonneur OMDb, règle de confiance et résolution, évaluation, notebook |
| @nassimJaz | Lot C : moissonneur Wikipédia, vérificateur indépendant, tests hors ligne, visualisation |
| @nicodanq | Lot A : moissonneur Wikidata et périmètre, graphe RDF-star, requêtes SPARQL-star, historique |

## Sujet

- **Identifiant du catalogue :** E2 — Traçabilité et provenance : RDF-star sur un graphe de connaissances
- **Feuille de route :** voir [FEUILLE-DE-ROUTE.md](FEUILLE-DE-ROUTE.md)
- **Problématique :** quand on fusionne plusieurs sources publiques (Wikidata, Wikipédia, OMDb) sur les films nommés à l'Oscar du meilleur film, comment garder pour chaque fait qui l'affirme, quand et avec quelle confiance, et s'en servir pour détecter et trancher les contradictions mieux qu'un vote majoritaire ?
- **MVP :** 2 sources (Wikidata et OMDb), environ 50 films, une source, une date et une confiance sur chaque affirmation (RDF-star), les requêtes « une seule source » et « contradictions », une règle de résolution, un vérificateur qui passe et `pytest` vert sans réseau.
- **Contrats entre les modules :** [CONTRATS.md](CONTRATS.md)

## Architecture

Chaque source est transformée en **affirmations** au même format : tel film a telle valeur, selon telle source, à telle date. Le reste du projet ne travaille que sur ces affirmations.

```mermaid
flowchart LR
    WD["Wikidata<br>aujourd'hui et en 2024"] --> C
    WP["Wikipédia"] --> C
    OM["OMDb"] --> C
    C[("Affirmations<br>JSONL")] --> B["build<br>graphe RDF-star"]
    C --> R["resolve<br>choix des valeurs"]
    B --> G[("graphe.ttl<br>ce que disent les sources")]
    R --> F[("graphe_final.ttl<br>plus les valeurs retenues")]
    G --> F
    G --> Q["Requêtes<br>SPARQL-star"]
    F --> V["viz<br>page HTML"]
    C --> X{"verify<br>Python, sans SPARQL"}
    G --> X
    F --> X
```

| Composant | Rôle | Lot |
|---|---|---|
| [`claims.py`](src/provenance/claims.py) | Format commun des affirmations, validé à chaque lecture et écriture | tous |
| [`harvest/`](src/provenance/harvest/) | Un moissonneur par source, avec un cache local | A, B, C |
| [`build.py`](src/provenance/build.py) | Construit le graphe RDF-star | A |
| [`queries/`](src/provenance/queries/) | Quatre questions en SPARQL-star | A |
| [`resolve.py`](src/provenance/resolve.py) | Choisit une valeur pour chaque contradiction | B |
| [`evaluate.py`](src/provenance/evaluate.py), [`encodings.py`](src/provenance/encodings.py) | Mesurent la résolution et comparent RDF-star à ses alternatives | B |
| [`verify.py`](src/provenance/verify.py) | Recalcule tout sans SPARQL et contrôle les deux graphes | C |
| [`viz.py`](src/provenance/viz.py) | Page HTML autonome | C |

**Le choix central :** les faits des sources sont *réifiés* mais pas *assertés*. Le graphe dit « Wikidata affirme 4 Oscars », pas « il y a 4 Oscars ». Il peut donc contenir des avis opposés sans se contredire. Seules les valeurs retenues après résolution sont assertées, dans le graphe final.

**Services externes :** les API de Wikidata et de Wikipédia (sans clé) et celle d'OMDb (clé gratuite). Le graphe est traité localement par [pyoxigraph](https://pyoxigraph.readthedocs.io/), car rdflib 7.6.0 ne gère pas RDF-star. Le projet n'utilise aucun modèle d'IA.

## Installation

```bash
cd groupe-kg-r2n    # depuis la racine du dépôt ; toutes les commandes se lancent depuis ce dossier
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt && pip install -e .
cp .env.example .env   # facultatif : y écrire OMDB_API_KEY pour moissonner OMDb
```

Il faut Python 3.11 ou plus récent. Les versions des bibliothèques sont figées dans `requirements.txt`. Le fichier `.env` n'est jamais commité. La démonstration et les tests fonctionnent sans clé.

## Utilisation

Toutes les commandes sont dans [COMMANDES.md](COMMANDES.md). Les lots A et C sont expliqués étape par étape dans [LOT-A.md](LOT-A.md) et [LOT-C.md](LOT-C.md).

```bash
python -m provenance             # interroge les sources, construit, résout, vérifie, puis écrit la page
python -m provenance --offline   # la même chose sans réseau, sur les affirmations déjà moissonnées
```

La première moisson prend plusieurs minutes, car Wikimedia limite le nombre de requêtes ; les suivantes lisent le cache. Si une source est en panne (par exemple OMDb sans clé), le pipeline garde sa dernière moisson ou continue sans elle, et le signale à la fin. Les graphes sont écrits dans `data/raw/` et la page de visualisation dans `outputs/graphe.html`.

**Démonstration sans réseau (plan B).** Elle utilise les vraies affirmations de 16 films, versionnées dans `data/sample/demo/`. Elle ne demande ni clé ni moisson :

```bash
python -m provenance --demo      # puis ouvrir outputs/demo/graphe.html
python -m provenance.queries changements --graph outputs/demo/graphe.ttl
```

**Ajouter un état passé** de Wikidata, pour la question « qu'est-ce qui a changé ? ». Le pipeline prend ensuite ce fichier en compte tout seul :

```bash
python -m provenance.harvest.wikidata --as-of 2024-01-01
python -m provenance --offline
```

**Interroger le graphe** avec les quatre requêtes de [`src/provenance/queries/`](src/provenance/queries/) :

```bash
python -m provenance.queries contradictions
python -m provenance.queries mono_source --property director
python -m provenance.queries changements
python -m provenance.queries qui_affirme --film tt15398776 --property oscarsWon
```

**Analyse :** ouvrir [`notebooks/analyse.ipynb`](notebooks/analyse.ipynb) dans VS Code et choisir le noyau Python de `.venv`. Le notebook tourne sans réseau sur les affirmations présentes dans `data/raw/claims/`, ou sur le jeu d'exemple si ce dossier est vide.

## Tests

```bash
pytest
```

Les tests tournent sans réseau. `tests/test_contrats.py` vérifie que le jeu d'exemple respecte les contrats (CONTRATS.md §6).

**Résultat au 6 décembre 2026 : 248 tests réussis**, en 3 à 20 secondes selon la machine.

| Cas d'échec couvert | Comportement vérifié |
|---|---|
| API indisponible ou trop sollicitée | On attend le délai demandé, sinon on utilise le cache |
| Source en panne pendant le pipeline | On garde sa dernière moisson ou on continue sans elle, et c'est signalé |
| Clé OMDb absente, refusée, ou quota épuisé | Arrêt de cette source avec un message clair |
| Film inconnu d'une source, ou réponse pour un autre film | Film ignoré, les autres sont traités |
| Page Wikipédia dont le format a changé | Erreur explicite plutôt que des données fausses |
| Graphe corrompu : source ou date absente, confiance hors de [0, 1], valeur modifiée, affirmation inventée | Refusé par le vérificateur (14 corruptions testées) |
| Valeur retenue qu'aucune source n'affirme | Construction du graphe final refusée |

Les requêtes SPARQL-star et le vérificateur, écrits séparément, donnent aussi les mêmes réponses sur 40 jeux d'affirmations tirés au hasard.

## Règle de résolution (C4)

> **Figée le 6 décembre** (lot B, Rémi), **avant l'annotation du jeu de référence** : on ne la modifie plus, pour ne pas l'ajuster sur les bonnes réponses. Elle est validée sur les données réelles : le vérificateur indépendant du lot C retrouve exactement les 602 valeurs qu'elle retient sur les 201 films. Le code est dans [`src/provenance/resolve.py`](src/provenance/resolve.py), les tests dans [`tests/test_resolve.py`](tests/test_resolve.py). **Le vérificateur (lot C) réimplémente cette règle à partir de ce texte seul.**

### Entrée

La règle part des affirmations (C1) dans leur **vue courante** (CONTRATS.md §5) : pour chaque (film, propriété, source), on ne garde que l'`as_of` le plus récent. Seules les propriétés **fonctionnelles** sont résolues : `runtime`, `releaseYear` et `oscarsWon`.

Un **item** est un couple (film, propriété). Ses **candidats** sont les valeurs distinctes affirmées. Chaque candidat a des **soutiens** : une affirmation par source. Si une même source affirme la même valeur deux fois, on garde l'affirmation de plus grande confiance.

La confiance d'une affirmation, notée *c*, vaut fiabilité *a priori* de la source × qualité de la méthode (CONTRATS.md §4).

### Stratégies

Chaque stratégie donne un score à chaque candidat, et le candidat au score maximal l'emporte. **En cas d'égalité (à 10⁻⁹ près en relatif), la stratégie s'abstient** : elle ne produit pas de ligne.

| Stratégie | Score d'un candidat | Rôle |
|---|---|---|
| `majority` | nombre de sources qui le soutiennent | **baseline** naïve |
| `source_priority` | plus grande fiabilité *a priori* parmi ses sources | « on croit Wikidata » |
| `max_confidence` | plus grande confiance *c* parmi ses soutiens | |
| `weighted_vote` | Σ *c* | |
| `noisy_or` | 1 − Π (1 − *c*) | règle d'exemple de la feuille de route |
| `most_recent` | `as_of` le plus récent parmi ses soutiens | |
| **`accu`** | Σ ln( *n* · *a* / (1 − *a*) ), avec *a* = *c* borné à [0,01 ; 0,99] et *n* = 10 | **règle principale** |
| `accu_learned` | même formule, mais *a* = précision **apprise** de (source, propriété) × qualité de la méthode | variante |

### La règle principale : `accu`

C'est le modèle ACCU de Dong, Berti-Équille et Srivastava (*Integrating Conflicting Data: The Role of Source Dependence*, VLDB 2009). Il suppose que les valeurs fausses possibles d'un item sont au nombre de *n* et équiprobables. Sous cette hypothèse, une source de précision *a* apporte au candidat qu'elle soutient un vote égal au log du rapport de vraisemblance, ln(*n·a* / (1 − *a*)). Additionner les votes revient alors à choisir la valeur la plus probable si les sources sont indépendantes.

Pourquoi ce modèle plutôt que `noisy_or` :
- **deux sources moyennes qui s'accordent battent une source fiable isolée**, ce qui est l'intuition attendue ;
- avec `noisy_or` et nos confiances, Wikidata seul (0,9) l'emporte sur Wikipédia et OMDb réunis (0,834). Or Wikidata est incomplet sur les décomptes d'Oscars : sur Oppenheimer, `noisy_or` retient 4 au lieu de 7.

*n* = 10 représente l'ordre de grandeur des valeurs fausses plausibles : quelques minutes d'écart pour une durée, une ou deux années, de 0 à une dizaine d'Oscars. C'est un hyperparamètre, et sa sensibilité sera mesurée à l'évaluation.

### La variante `accu_learned`

Au lieu de fixer la précision de chaque source, on l'**apprend** pour chaque propriété :
1. On part de la fiabilité *a priori* de chaque source.
2. On répète 10 fois :
   - pour chaque item, on calcule les votes ACCU, puis la probabilité de chaque candidat par softmax des votes ;
   - la précision d'un couple (source, propriété) devient la moyenne des probabilités des valeurs que la source affirme, lissée vers l'*a priori* : (2 · *a priori* + Σ *p*) / (2 + nombre de valeurs).

Sur le jeu d'exemple, la précision de Wikidata sur `oscarsWon` baisse ainsi de 0,9 à 0,80.

### Propriétés multi-valuées

Pour `director` et `award`, il n'y a pas de contradiction : **toutes les valeurs de la vue courante sont retenues**. Le pipeline les asserte sans passer par `resolved.csv`.

### Sortie : `resolved.csv`

Le fichier a pour colonnes `entity_id, property, value, score, strategy`, avec une ligne par (item, stratégie) sauf en cas d'abstention, et un score arrondi à 4 décimales.

Les **valeurs retenues**, assertées dans le graphe final, sont les lignes de la stratégie `accu` et toutes les valeurs des propriétés multi-valuées. Le vérificateur n'a donc à réimplémenter que `accu` ; les autres stratégies servent à l'évaluation.

```bash
python -m provenance.resolve                       # lit data/raw/claims/*.jsonl
python -m provenance.resolve tests/fixtures/mini.jsonl --out /tmp/resolved.csv
```

### Exemple travaillé sur le jeu d'exemple

Les valeurs sont illustratives, et le tableau est vérifié par `tests/test_resolve.py`. Un tiret indique une abstention.

| Item | Candidats (sources) | majority | source_priority | max_confidence | weighted_vote | noisy_or | most_recent | **accu** | accu_learned |
|---|---|---|---|---|---|---|---|---|---|
| Parasite, `runtime` | 131 (Wikidata) ; 132 (Wikipédia, OMDb) | 132 | 131 | 131 | 132 | 132 | 132 | **132** | 132 |
| Oppenheimer, `oscarsWon` | 4 (Wikidata) ; 7 (Wikipédia, OMDb) | 7 | 4 | 4 | 7 | 4 | 7 | **7** | 7 |
| Crash, `releaseYear` | 2004 (Wikidata, OMDb) ; 2005 (Wikipédia) | 2004 | 2004 | 2004 | 2004 | 2004 | 2004 | **2004** | 2004 |
| Roma, `oscarsWon` | 2 (Wikidata) ; 3 (OMDb) | — | 2 | 2 | 2 | 2 | 3 | **2** | 2 |

Le calcul détaillé d'`accu` pour Parasite : le candidat 132 reçoit ln(10 × 0,765 / 0,235) + ln(10 × 0,8 / 0,2) = 3,483 + 3,689 = **7,172**, et le candidat 131 reçoit ln(10 × 0,9 / 0,1) = 4,500. C'est donc 132 qui l'emporte.

### Limites connues

- **Avec une seule source par candidat, la plus fiable gagne.** Sur Roma, `accu` retient les 2 Oscars de Wikidata contre les 3 d'OMDb, alors que c'est OMDb qui a raison. Sans corroboration, la règle ne peut pas savoir que Wikidata est incomplet sur ce film. `accu_learned` peut le découvrir, mais seulement à partir d'assez d'autres films.
- **L'indépendance des sources n'est pas modélisée.** Wikidata importe souvent ses valeurs de Wikipédia, donc leur accord compte double. C'est à discuter dans l'analyse des échecs. Si DBpedia remplaçait OMDb, il faudrait ne compter qu'une fois Wikipédia et DBpedia.
- **Les valeurs sont comparées exactement** (132 ≠ 131), sans tolérance. Les écarts d'une minute apparaissent donc comme des contradictions, et la typologie les classera.

## Résultats et évaluation

> Protocole rédigé le 6 décembre (lot B). Le code est dans [`src/provenance/evaluate.py`](src/provenance/evaluate.py). Les résultats sont [plus bas](#résultats).

### Protocole

1. **Échantillon.** `python -m provenance.evaluate sheet` écrit **toutes** les contradictions de la vue courante (158 sur les données du 6 décembre) dans `data/sample/gold_template.csv`, **dans un ordre aléatoire** à graine fixe. Si le temps manque, s'arrêter n'importe où laisse un échantillon aléatoire. Annoter toutes les lignes reste préférable : `majority` et `accu` ne divergent que sur 7 contradictions, donc un petit échantillon ne permettrait pas de les départager.
2. **Annotation indépendante.** Prévu : Nicolas et Nassim annotent chacun leur copie (`gold_nicolas.csv`, `gold_nassim.csv`) sans regarder la sortie de `resolve` ni la feuille de l'autre. Rémi, l'auteur de la règle, n'annote pas.

   **Écart au protocole.** Les deux feuilles ont été remplies par un agent (Claude Code), pas à la main : 144 lignes sur 158 pour `gold_nassim.csv`, 147 pour `gold_nicolas.csv`, avec la source dans `note`. Les deux remplissages ont été faits séparément, mais l'accord mesuré compare un agent à lui-même, pas deux humains : les mêmes erreurs peuvent se retrouver des deux côtés. Nicolas a aussi approuvé la PR contenant `gold_nassim.csv` avant de livrer sa feuille. Limites :
   - l'agent a aussi écrit une grande partie du code ; il avait vu des valeurs candidates avant de répondre : toutes celles des Oscars et de 30 durées pour `gold_nassim.csv`, quelques-unes pour `gold_nicolas.csv` ;
   - les durées viennent des fiches du BBFC, que Wikipédia cite souvent, ce qui peut avantager Wikipédia ;
   - la base de l'Académie et IMDb refusent les accès automatiques : les Oscars viennent de palmarès de presse, les années de festivals, de la presse et de l'AFI Catalog, presque toujours lus dans des résultats de recherche, sans ouvrir les pages. Pour les années, les recherches contenaient souvent déjà la date attendue ;
   - dans `gold_nicolas.csv`, les types ont été attribués par une règle automatique, après coup ;
   - les lignes vides (14 et 11) n'ont pas de source claire. Elles portent surtout sur des durées.
3. **Accord.** `python -m provenance.evaluate agree gold_nicolas.csv gold_nassim.csv` donne le pourcentage d'accord sur la valeur vraie et le kappa de Cohen sur le type de contradiction. Il écrit `data/sample/gold.csv` avec les seuls items où les deux annotateurs donnent la même valeur, hors « ? ». Les désaccords sont listés, pour être discutés puis corrigés dans les feuilles.
4. **Mesure.** `python -m provenance.evaluate score` compare `resolved.csv` à `gold.csv`, pour chaque stratégie :
   - **exactitude** : bonnes réponses / items du jeu de référence. Une abstention compte comme une erreur. C'est la métrique principale ;
   - **précision** : bonnes réponses / items décidés ;
   - **couverture** : items décidés / items du jeu de référence ;
   - **intervalle de confiance de Wilson à 95 %** sur l'exactitude. Avec une centaine d'items, un écart de quelques points entre deux stratégies peut n'être que du bruit.

### Guide d'annotation

Pour chaque ligne, remplir `true_value` avec la valeur exacte au format normalisé (`132`, `2004`, `7`), **même si aucun candidat ne la donne**. Mettre `?` si la question est indécidable, et noter les références consultées dans `note`.

| Propriété | Valeur vraie | Référence |
|---|---|---|
| `oscarsWon` | Nombre d'Oscars gagnés par le film, catégories compétitives | Base officielle de l'Académie, [awardsdatabase.oscars.org](https://awardsdatabase.oscars.org) |
| `runtime` | Durée de la version cinéma originale, arrondie à la minute | Fiche du BBFC ([bbfc.co.uk](https://www.bbfc.co.uk)), à défaut l'AFI Catalog |
| `releaseYear` | Année de la première projection publique, festivals compris | Page *Release info* d'IMDb, recoupée avec une seconde source (programme du festival, AFI Catalog) |

Remplir aussi `type` avec la cause de la contradiction ; c'est la typologie de l'analyse des échecs (T35) :

| `type` | Signification | Exemple |
|---|---|---|
| `erreur` | Une source se trompe ou est incomplète | Wikidata : 4 Oscars pour Oppenheimer au lieu de 7 |
| `format` | Même réalité, écrite différemment | Une durée en minutes contre une durée en secondes mal convertie |
| `granularite` | Une version ou une précision différente | Version longue contre version cinéma, arrondi à la minute |
| `date` | Des événements différents pour une même date | Festival en 2004 contre sortie en salle en 2005 |
| `modelisation` | La source ne mesure pas la même chose | Année de la cérémonie au lieu de l'année du film |

**Règle pour les durées**, convenue entre Nicolas et Nassim le 7 décembre : section « Cinema » de la fiche du BBFC, sortie d'origine, arrondie à la minute la plus proche (30 s pile : au-dessus). On ignore « Home Entertainment » et « Approx. running minutes ». Le type est `granularite` si l'écart vient d'un arrondi ou d'une autre version (PAL, version longue), `erreur` si rien ne l'explique.

**Biais à garder en tête.** IMDb, référence pour l'année, est aussi la source des données d'OMDb, ce qui peut avantager OMDb sur `releaseYear`. Il faut le signaler dans les résultats.

### Comparaison des encodages

`python -m provenance.encodings --rdfstar <graphe du lot A> [affirmations…]` construit la réification classique et les graphes nommés à partir des **mêmes** affirmations. Il pose les trois questions (qui affirme, faits mono-source, contradictions) aux trois encodages et **vérifie qu'ils donnent exactement les mêmes réponses**. Il compare ensuite le nombre de quads, la taille en N-Quads, le temps médian des requêtes et la longueur des requêtes.

Sur le jeu d'exemple (39 affirmations), on observe :
- la réification coûte 3 quads de plus par affirmation : 322 contre 205 pour RDF-star ;
- les graphes nommés sont bien plus compacts (77 quads), parce que les métadonnées sont portées **par lot** (7 lots). En revanche, ils ne peuvent pas annoter une affirmation isolément : toutes celles d'un même lot partagent date, confiance et révision.

**La formulation des requêtes compte plus que l'encodage.** On peut calculer la vue courante avec un `FILTER NOT EXISTS` ou avec une sous-requête `MAX` : les réponses sont identiques, mais sur 3 244 affirmations, la question « mono-source » passe de 16,5 s à 0,03 s en RDF-star, et de 24,5 s à 0,04 s en réification. Les trois encodages utilisent donc la même formulation, la plus rapide, pour que la comparaison reste équitable. Un second piège est propre à pyoxigraph 0.5.13 : en RDF-star, un `VALUES ?p { … }` joint à un triplet réifié rend la question « contradictions » 100 fois plus lente (2,7 s contre 19 ms) qu'un `FILTER(?p IN (…))`, qui a pourtant le même sens.

**Résultats sur les données réelles** (6 décembre : 201 films, 3 sources, 2 493 affirmations ; médiane de 20 exécutions). Les trois encodages donnent exactement les mêmes réponses : 179 faits mono-source et 158 contradictions.

| Encodage | Quads | Taille N-Quads | Mono-source | Contradictions | Qui affirme |
|---|---|---|---|---|---|
| RDF-star | 14 155 | 2,4 Mio | 23 ms | 28 ms | 0,07 ms |
| Réification | 21 634 (+53 %) | 3,5 Mio | 34 ms | 29 ms | 0,10 ms |
| Graphes nommés (546 graphes) | 5 089 | 0,9 Mio | 9 ms | 8 ms | 0,07 ms |

Ce qu'on en retient :
- la réification coûte la moitié de quads en plus par rapport à RDF-star, et des requêtes plus longues (391 contre 349 caractères pour « mono-source »), pour des temps comparables ;
- les graphes nommés sont les plus compacts et les plus rapides, mais avec 546 graphes pour 2 493 affirmations (environ un par film et par source), ils ne peuvent pas annoter une affirmation isolément ;
- seul RDF-star donne à la fois une annotation par affirmation et la syntaxe la plus directe pour la question « qui affirme ce fait ? ».

Sur les vraies données, OMDb est interrogé film par film (un `as_of` par film) et Wikidata a une révision par film. On obtient donc 546 graphes nommés pour 2 493 affirmations, soit à peu près un par film et par source (voir le tableau ci-dessous). Les graphes nommés restent pourtant les plus compacts, parce que leurs faits ne sont pas réifiés.

### Résultats

Sur les données complètes (201 films, 2 493 affirmations courantes), 144 des 158 contradictions ont une valeur de référence, dans [`data/sample/gold.csv`](data/sample/gold.csv). Tableau produit par `python -m provenance.evaluate score` :

| Stratégie | Exactitude | IC 95 % | Précision | Couverture |
|---|---|---|---|---|
| `accu` (notre règle) | 89 % (128/144) | 83 à 93 % | 90 % | 99 % |
| `weighted_vote` | 89 % (128/144) | 83 à 93 % | 90 % | 99 % |
| `accu_learned` | 88 % (127/144) | 82 à 92 % | 88 % | 100 % |
| `majority` (baseline) | 88 % (126/144) | 81 à 92 % | 92 % | 95 % |
| `noisy_or` | 65 % (93/144) | 56 à 72 % | 65 % | 99 % |
| `most_recent` | 53 % (77/144) | 45 à 61 % | 53 % | 100 % |
| `max_confidence` | 43 % (62/144) | 35 à 51 % | 46 % | 94 % |
| `source_priority` | 43 % (62/144) | 35 à 51 % | 46 % | 94 % |

Bonnes réponses par propriété :

| Stratégie | Oscars (35) | Durée (63) | Année (46) |
|---|---|---|---|
| `accu` | 35 | 48 | 45 |
| `majority` | 35 | 46 | 45 |
| `noisy_or` | 0 | 48 | 45 |
| `source_priority` | 0 | 17 | 45 |

**Ce qu'on en retient**
- **`accu` ne bat pas vraiment le vote majoritaire.** Les intervalles se chevauchent. Quand les deux règles décident, elles font le même choix ; `accu` ne peut gagner que sur les 7 cas où le vote est à égalité. Six sont dans le jeu de référence, et `accu` a raison sur 2.
- **Le vrai écart est avec les règles qui font trop confiance à une seule source.** Wikidata se trompe sur les 35 nombres d'Oscars en désaccord ; `noisy_or` et `source_priority` le suivent à chaque fois.
- **Les durées restent difficiles** : 15 des 16 erreurs d'`accu`. Pour deux films, aucune source ne donne la durée du BBFC.

**À lire avec prudence.** Les deux feuilles concordent à 100 % sur la valeur, mais c'est une preuve faible : elles viennent du même agent, avec les mêmes règles et souvent les mêmes sources (voir l'écart au protocole).

**Quelles données donnent quels chiffres ?** Tous les chiffres de cette section sur les données réelles viennent de la moisson complète du 6 décembre. Elle n'est pas versionnée (`data/raw/`) : il faut relancer `python -m provenance`, et les valeurs peuvent bouger si les sources ont changé. La démo (`--demo`) utilise un extrait versionné de 16 films et 299 affirmations : elle montre le pipeline, pas ces résultats.

L'analyse est dans [`notebooks/analyse.ipynb`](notebooks/analyse.ipynb) : couverture, contradictions, choix des stratégies, fiabilité apprise, sensibilité à *n*, exactitude, typologie et encodages. Sur le jeu d'exemple, ses chiffres n'ont aucune valeur : les données sont illustratives et le jeu de référence fictif. Ils servent seulement aux tests.

## Limites et plan B

**Limites des données**
- **Les sources ne sont pas indépendantes.** Wikidata et Wikipédia partagent des contributeurs, et une erreur peut passer de l'une à l'autre. La règle `accu` suppose pourtant des sources indépendantes.
- **Wikidata est incomplet sur les Oscars.** Pour 35 films sur 201, il en compte moins que Wikipédia, et jamais plus. Avec ces deux sources seulement, la règle croit Wikidata et retient 4 Oscars pour *Oppenheimer* au lieu de 7.
- **Les noms ne sont pas complètement unifiés.** « Dan Kwan » et « Daniel Kwan » comptent pour deux personnes.

**Limites de la méthode**
- Les fiabilités de départ (0,9, 0,85 et 0,8) sont des hypothèses du groupe, pas des mesures.
- Une propriété entièrement supprimée par une source reste dans la vue courante : sans nouvelle affirmation, il n'y a pas de date plus récente.
- L'historique porte seulement sur Wikidata, avec un seul état passé (1er janvier 2024).
- Sur Wikipédia, un film absent de la liste des films primés compte pour 0 Oscar : c'est une déduction, la page du film ne le dit pas.
- Le vérificateur partage `claims.py` avec le reste du projet : une erreur dans le calcul de la confiance lui échapperait.

**Coût et dépendances externes.** Tout est gratuit. OMDb limite la clé gratuite à 1 000 requêtes par jour, et il en faut 201. Wikimedia ralentit les moissons : compter plusieurs minutes pour une première moisson et environ 20 minutes pour un état passé.

**Plan B.** `python -m provenance --demo` lance tout le pipeline sur les vraies données de 16 films, versionnées dans le dépôt, sans réseau ni clé. La page `outputs/demo/graphe.html` s'ouvre ensuite dans un navigateur, sans réseau elle aussi.

## Répartition du travail

Trois lots autonomes, un par membre, reliés par des contrats figés (format des affirmations, périmètre, jeu d'exemple, règle de résolution) : voir [FEUILLE-DE-ROUTE.md §9](FEUILLE-DE-ROUTE.md) et [CONTRATS.md](CONTRATS.md). Chaque tâche fait l'objet d'une branche et d'une PR vers `groupe-kg-r2n`, relue par un autre membre.

## Licence et références

**Code :** licence MIT, comme le reste du dépôt ([LICENSE](../LICENSE)).

**Données** (détail dans [data/README.md](data/README.md)) :

| Source | Licence |
|---|---|
| Wikidata | CC0 |
| Wikipédia en anglais | CC BY-SA 4.0, par les contributeurs de Wikipédia |
| OMDb | CC BY-NC 4.0, OMDb API par Brian Fritz : usage non commercial |

**Bibliothèques principales :** pyoxigraph (MIT ou Apache 2.0), requests (Apache 2.0), pandas (BSD 3 clauses), matplotlib (licence matplotlib), pytest (MIT).

**Références**
- W3C, [RDF 1.2 Concepts](https://www.w3.org/TR/rdf12-concepts/) et [SPARQL 1.2 Query Language](https://www.w3.org/TR/sparql12-query/) : la norme, en cours de finalisation, qui intègre RDF-star.
- W3C, [PROV-O](https://www.w3.org/TR/prov-o/), 2013 : le vocabulaire de provenance (`prov:wasDerivedFrom`, `prov:generatedAtTime`).
- O. Hartig, [*Foundations of RDF★ and SPARQL★*](https://ceur-ws.org/Vol-1912/paper12.pdf), AMW 2017 : l'article fondateur de RDF-star.
- X. L. Dong, L. Berti-Équille et D. Srivastava, [*Integrating Conflicting Data: The Role of Source Dependence*](https://doi.org/10.14778/1687627.1687690), PVLDB 2(1), p. 550-561, 2009 : le modèle ACCU de notre règle de résolution.
- Notebook du cours [SW-10, RDF-star](https://github.com/jsboige/CoursIA/blob/main/MyIA.AI.Notebooks/SymbolicAI/SemanticWeb/SW-10-RDFStar-Python.ipynb).

## Usage d'un assistant de code

Une partie du code et de la documentation de ce dossier a été produite avec l'aide d'un assistant de code (Claude Code), notamment le cadrage initial (`FEUILLE-DE-ROUTE.md`) et la plus grande partie du code et de la documentation des lots A et C. Le code et la documentation commités ont été relus par le groupe. Les deux feuilles d'annotation, `gold_nicolas.csv` et `gold_nassim.csv`, ont elles aussi été remplies par Claude Code (voir le [protocole](#protocole)).

Consignes pour les agents : [AGENTS.md](AGENTS.md), lu directement par Codex et Cursor. Avec Claude Code, créez localement `CLAUDE.md` contenant la ligne `@AGENTS.md` : la racine du dépôt ignore tous les `CLAUDE.md`, ce fichier ne sera donc pas commité.
