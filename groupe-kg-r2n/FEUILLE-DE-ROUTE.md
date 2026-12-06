# Feuille de route — E2 : traçabilité et provenance avec RDF-star

Document de travail du groupe. On le met à jour au fil du projet : cocher les tâches, renseigner la colonne « Qui », noter les décisions prises.

---

## 1. Le sujet en clair

Un graphe de connaissances stocke des faits sous forme de triplets : `Parasite — a reçu — Oscar du meilleur film`. Quand on fusionne plusieurs sources, deux problèmes apparaissent :

- on perd **qui** a affirmé chaque fait, **quand**, et avec **quelle fiabilité** ;
- les sources **se contredisent** (une durée de 132 min chez l'une, de 131 min chez l'autre).

Le projet consiste à :

1. **Moissonner** les mêmes informations depuis 2 ou 3 sources publiques, par exemple sur les films et leurs récompenses.
2. Les rassembler dans **un seul graphe RDF** où **chaque triplet est annoté** avec sa source, sa date d'extraction et un score de confiance. C'est précisément ce que permet RDF-star.
3. **Interroger ces annotations** en SPARQL-star. Quels faits ne sont confirmés que par une seule source ? Qu'est-ce qui a changé entre deux dates ? Où les sources se contredisent-elles ?
4. **Trancher les contradictions** avec une règle de confiance écrite noir sur blanc, puis **mesurer** si elle fait mieux qu'une méthode naïve.
5. **Montrer** le graphe annoté avec une visualisation.

En une phrase : *construire un graphe multi-sources qui sait d'où vient chacun de ses faits, et s'en servir pour détecter et résoudre les contradictions.*

Ce n'est pas un projet de gros volume : quelques centaines de films suffisent. Ce qui compte, c'est la modélisation, les requêtes, la règle de résolution et sa mesure.

> **À lire en premier, par tout le monde :** le notebook du cours [SW-10-RDFStar-Python](https://github.com/jsboige/CoursIA/blob/main/MyIA.AI.Notebooks/SymbolicAI/SemanticWeb/SW-10-RDFStar-Python.ipynb). Le lien du catalogue est cassé : le notebook a été renommé. Sa section 5.3 (« Fusion multi-sources ») et son exemple guidé 4 (`COUNT(DISTINCT ?source)`) sont une **version miniature de notre projet**. Notre travail consiste à faire la même chose sur de vraies données, à l'échelle, avec des mesures.

---

## 2. Notions à maîtriser (tout le groupe)

| Notion | En bref | Où l'apprendre |
|---|---|---|
| Triplet RDF | Un fait = sujet, prédicat, objet. | [SW-02](https://github.com/jsboige/CoursIA/blob/main/MyIA.AI.Notebooks/SymbolicAI/SemanticWeb/SW-02-RDFBasics-Python.ipynb) |
| SPARQL | Le langage de requête des graphes RDF (`SELECT … WHERE { … }`, `GROUP BY`, `HAVING`). | [SW-04](https://github.com/jsboige/CoursIA/blob/main/MyIA.AI.Notebooks/SymbolicAI/SemanticWeb/SW-04-SPARQL-Python.ipynb) |
| RDF-star / RDF 1.2 | Permet de parler d'un triplet comme d'une ressource : `<< ex:Parasite ex:runtime 132 >> prov:wasDerivedFrom ex:OMDb`. « RDF 1.2 » est le nom de la version en cours de normalisation au W3C. | SW-10 §2 |
| Réification classique | L'ancienne méthode : 4 triplets (`rdf:Statement`, `rdf:subject`, `rdf:predicate`, `rdf:object`) par fait annoté. | SW-10 §1 |
| Graphes nommés | Autre alternative : un graphe par source. L'annotation se fait par lot, pas par triplet. | SW-10 §6 |
| Provenance, PROV-O | Le vocabulaire standard du W3C pour dire d'où vient une donnée : `prov:wasDerivedFrom`, `prov:generatedAtTime`… | Moreau & Groth (référence du catalogue) |
| Confiance | Un score entre 0 et 1 attaché à une affirmation, calculé par une règle qu'on documente. | §6.3 ci-dessous |
| Contradiction | Deux sources donnent des valeurs différentes pour une propriété qui n'en admet qu'une : une propriété *fonctionnelle* comme la durée ou l'année de sortie. | §5.1 ci-dessous |

---

## 3. Ce qu'on doit rendre, et comment on est notés

### Livrables (README du dépôt et `docs/GUIDE-SOUMISSION.md`)

- [ ] Code source et instructions reproductibles
- [ ] README du groupe complet : membres, problématique, architecture, installation, utilisation, tests, résultats, limites, répartition, licences
- [ ] Notebook d'analyse avec visualisations (ou interface de démo)
- [ ] **Vérificateur indépendant** et tests
- [ ] Slides de soutenance (PDF dans `slides/`)
- [ ] `.env.example`, seulement si on utilise une API à clé
- [ ] `data/README.md` : sources, licences, script de téléchargement. On ne commite jamais les données moissonnées.
- [ ] Historique Git montrant la participation de chacun
- [ ] Pull Request vers le dépôt du cours **avant la date limite**, qui sera annoncée sur Moodle

### Notation

Il y a quatre critères notés sur 10 : présentation, théorie, technique, organisation. La note combine 50 % pour les pairs et 50 % pour l'enseignant. Voici ce que chaque point valorisé par `docs/EVALUATION.md` signifie pour nous :

| Valorisé | Ce que ça veut dire pour nous |
|---|---|
| MVP réellement fonctionnel | Le pipeline complet tourne d'une seule commande, y compris hors ligne |
| Comparaison à une baseline | Un vote majoritaire naïf face à notre règle de confiance |
| Résultats mesurés | La précision de la résolution sur un échantillon vérifié à la main, et la taille et le temps de requête des trois encodages (RDF-star, réification, graphes nommés) |
| Vérificateur indépendant | Un script en Python pur (sans SPARQL) qui recalcule les résultats depuis les données et contrôle la structure du graphe |
| Analyse des échecs et limites | Une typologie des contradictions : vraies erreurs, différences de format, de granularité ou de date |
| Tests reproductibles | `pytest` passe sans réseau |
| Contribution visible de chacun | Chacun commite du code dès la semaine 1, avec une source par personne |

---

## 4. Ce qu'on doit pouvoir montrer en soutenance

C'est notre définition de « terminé ». Chaque point est une démonstration en direct :

1. Le pipeline tourne sur le jeu de démo, **sans réseau**. C'est notre plan B si une API tombe.
2. « *Parasite* a reçu l'Oscar du meilleur film » : **qui** l'affirme, **quand**, avec **quelle confiance**. Une seule requête SPARQL-star.
3. La liste des faits soutenus par **une seule source**.
4. Une **contradiction réelle**, la valeur retenue, et **pourquoi** (la règle).
5. Un fait qui **a changé** entre deux dates.
6. Le **vérificateur** qui passe sur notre graphe, puis échoue sur un graphe volontairement corrompu.
7. Les **chiffres** : notre règle face à la baseline, et RDF-star face à la réification et aux graphes nommés.
8. La **visualisation** du graphe annoté.

---

## 5. Décisions à prendre en semaine 1

> **Proposition du 6 décembre, à valider au RDV 0 :** films nommés à l'Oscar du meilleur film des cérémonies 2001 à 2026 ; Wikidata, Wikipédia en anglais et OMDb ; cinq propriétés (`runtime`, `releaseYear`, `oscarsWon`, `director`, `award`) ; pyoxigraph 0.5.13. Le détail et les justifications sont dans [CONTRATS.md](CONTRATS.md) §1.

### 5.1 Domaine et périmètre

**Recommandation :** les films et les Oscars, c'est-à-dire l'exemple du catalogue. Le domaine est riche en contradictions et les identifiants s'alignent facilement d'une source à l'autre. Pour le périmètre, on peut prendre par exemple **les films nommés à l'Oscar du meilleur film depuis 2000**, soit environ 200 films.

Il faut choisir **4 à 6 propriétés** et les classer :

- **Fonctionnelles** (une seule valeur attendue, donc contradiction possible) : année ou date de sortie, durée, nombre d'Oscars gagnés, budget, box-office.
- **Multi-valuées** (plusieurs valeurs légitimes, donc pas de contradiction, seulement des absences) : récompenses reçues, nominations, réalisateurs.

> Piège à documenter : « Oscars 2020 » désigne la **cérémonie** de 2020, qui récompense des films **de 2019**. Une même récompense peut donc porter deux années selon la source. Ce n'est pas une erreur mais une différence de modélisation, et c'est un bon exemple pour l'analyse des échecs.

### 5.2 Sources

| Source | Accès | Clé ? | Licence | Intérêt |
|---|---|---|---|---|
| **Wikidata** | Endpoint SPARQL `query.wikidata.org` | Non | CC0 | Très structurée ; fournit les identifiants (QID, IMDb via `P345`) et l'historique des révisions |
| **Wikipédia** | API MediaWiki : pages de listes, infobox | Non | CC BY-SA 4.0 | Semi-structurée : plus d'erreurs d'extraction, donc plus de contradictions ; historique des révisions |
| **OMDb** | API REST interrogée par identifiant IMDb | Oui, gratuite, quota journalier | À vérifier | Indépendante de Wikimedia ; alignement trivial par l'identifiant IMDb ; le champ « Awards » est du texte libre |
| *DBpedia* (alternative sans clé) | Endpoint SPARQL | Non | CC BY-SA | **Dérivée de Wikipédia**, donc les deux sources ne sont pas indépendantes. C'est intéressant à discuter (la corroboration est faussée), mais moins bon comme troisième source |

**Recommandation :** Wikidata, Wikipédia et OMDb. Si la clé OMDb pose problème, on prend DBpedia et on analyse la dépendance entre sources.

- **Clé d'alignement :** l'identifiant IMDb. On évite ainsi de rapprocher les films par leur titre, ce qui est un gouffre à temps classique.
- **Wikimedia :** envoyer un User-Agent descriptif (c'est leur politique), espacer les requêtes, et mettre les réponses en cache local.
- **Licences :** chacune est à vérifier puis à reporter dans `data/README.md`.

### 5.3 Technologie

- **Moteur RDF-star : `pyoxigraph`** (testé en version 0.5.13). Il lit le Turtle 1.2 (`<< … >>`, annotations `{| … |}`) et exécute les requêtes SPARQL-star, agrégats compris.
- **`rdflib` ne convient pas pour le cœur du projet.** La version 7.6.0, la dernière, ne lit pas RDF-star. Nous l'avons testé, et le notebook SW-10 du cours le constate aussi (annexe A). Il reste utile pour l'encodage « réification classique » de la comparaison.
- **Autres outils :** `requests` et `pandas` pour le moissonnage, `pytest`, `networkx` et `pyvis` (ou `matplotlib`) pour la visualisation.
- **À faire valider par l'enseignant :** l'usage de pyoxigraph, puisque le catalogue cite rdflib (voir §11).

---

## 6. Modèle de données : le point central

### 6.1 Le piège

Le premier réflexe est d'écrire :

```turtle
<< ex:Parasite ex:award ex:OscarBestPicture >> ex:source ex:Wikidata, ex:Wikipedia ;
                                               ex:date "2026-12-07", "2026-12-08" .
```

On ne sait alors plus **quelle date va avec quelle source**. Dès qu'un même fait est affirmé par plusieurs sources, les annotations se mélangent.

### 6.2 La solution : un nœud « affirmation » par couple (fait, source)

RDF 1.2 permet de **nommer** chaque affirmation (le `~ ex:claim1`). Les valeurs ci-dessous servent seulement d'illustration :

```turtle
@prefix ex:   <http://example.org/> .
@prefix prov: <http://www.w3.org/ns/prov#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .

ex:Parasite ex:award ex:OscarBestPicture ~ ex:claim1 {| prov:wasDerivedFrom ex:Wikidata ;
    prov:generatedAtTime "2026-12-07"^^xsd:date ; ex:confidence 0.9 |} .
ex:Parasite ex:award ex:OscarBestPicture ~ ex:claim2 {| prov:wasDerivedFrom ex:Wikipedia ;
    prov:generatedAtTime "2026-12-08"^^xsd:date ; ex:confidence 0.7 |} .

ex:Parasite ex:runtime 132 ~ ex:claim3 {| prov:wasDerivedFrom ex:OMDb ; ex:confidence 0.6 |} .
ex:Parasite ex:runtime 131 ~ ex:claim4 {| prov:wasDerivedFrom ex:Wikidata ; ex:confidence 0.9 |} .
```

Ce modèle a été testé avec pyoxigraph 0.5.13. Les deux requêtes ci-dessous renvoient le résultat attendu.

**Qui affirme ce fait, quand, et avec quelle confiance ?**

```sparql
PREFIX ex:   <http://example.org/>
PREFIX prov: <http://www.w3.org/ns/prov#>
SELECT ?src ?date ?conf WHERE {
  << ex:Parasite ex:award ex:OscarBestPicture ~ ?c >> prov:wasDerivedFrom ?src .
  OPTIONAL { ?c prov:generatedAtTime ?date }
  OPTIONAL { ?c ex:confidence ?conf }
}
```

**Quels faits ne sont soutenus que par une seule source ?**

```sparql
PREFIX prov: <http://www.w3.org/ns/prov#>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
SELECT ?s ?p ?o (COUNT(DISTINCT ?src) AS ?n) WHERE {
  ?claim rdf:reifies <<( ?s ?p ?o )>> ;
         prov:wasDerivedFrom ?src .
}
GROUP BY ?s ?p ?o
HAVING (COUNT(DISTINCT ?src) = 1)
```

À savoir expliquer en soutenance : en RDF 1.2, `<< s p o ~ r >>` signifie que le nœud `r` **réifie** le triplet (`r rdf:reifies <<( s p o )>>`). C'est pourquoi la seconde requête passe par `rdf:reifies`.

Il existe une option intéressante : un triplet réifié n'est **pas forcément asserté**. On peut donc garder dans le graphe *ce que disent les sources* (toutes les affirmations, réifiées) et n'**asserter** que *ce que nous retenons* après résolution. On obtient deux vues dans un même graphe. C'est la piste d'extension de l'exercice 4 du TP SW-10, déjà repérée en TP. **Proposé comme forme de notre graphe** : voir [CONTRATS.md](CONTRATS.md) §3.

**Pièges déjà rencontrés en TP (SW-10, exercices 4 à 6)** :

- **Typer les dates en `xsd:date`.** Sans type, `YEAR()` échoue sans message d'erreur et la requête renvoie 0 résultat.
- **Regrouper par (fait, valeur)** (`GROUP BY ?s ?p ?o`) et **pas par sujet seul**. Sinon, les sources d'une valeur concurrente sont comptées comme des soutiens.
- **Utiliser `COUNT(DISTINCT ?src)`** : on compte des sources, pas des affirmations. Deux affirmations de la même source ne valent qu'une source.
- **Prévoir un `OPTIONAL`** quand on agrège par source. Une affirmation sans source sort sinon silencieusement du décompte ; le vérificateur doit l'interdire.

### 6.3 Format commun des affirmations

C'est le **contrat** entre les moissonneurs et le reste du pipeline. Il est spécifié dans [CONTRATS.md](CONTRATS.md) §2 et codé dans [`src/provenance/claims.py`](src/provenance/claims.py). Chaque moissonneur produit des lignes JSON de cette forme :

```json
{"entity_id": "tt6751668", "property": "runtime", "value": "132", "source": "omdb", "as_of": "2026-12-07T10:10:00Z", "method": "structured_field", "source_revision": null}
```

Par rapport à la première version de ce paragraphe, on a fait quatre changements :
- `entity_id` est **toujours** l'identifiant IMDb ;
- `retrieved_at` devient `as_of` (la date de l'état de la source), qui sert aussi à l'historique ;
- `datatype` disparaît, puisqu'il se déduit de la propriété ;
- `confidence` n'est plus écrite par les moissonneurs : elle se calcule au moment de construire le graphe (fiabilité de la source × qualité de l'extraction, voir CONTRATS.md §4).

La façon de **combiner** plusieurs affirmations, par exemple 1 − Π(1 − cᵢ) en ne comptant qu'une fois deux sources dépendantes, relève de la règle de résolution C4 (lot B).

---

## 7. Architecture

```
 Wikidata ──┐
 Wikipédia ─┼─► moissonneurs ─► data/raw/  (réponses brutes en cache, non commitées)
 OMDb ──────┘                        │
                                     ▼
                     normalisation + alignement (identifiant IMDb)
                                     │
                                     ▼
                       affirmations au format commun (§6.3)
                          │                          │
                          ▼                          ▼
              graphe RDF-star (pyoxigraph)    vérificateur indépendant
                          │                   (Python pur, recalcule tout)
                          ▼                          │
          requêtes SPARQL-star + résolution ◄─── comparaison des résultats
                          │
                          ▼
          évaluation · visualisation · notebook · slides
```

Arborescence proposée :

```
groupe-kg-r2n/
├── src/provenance/
│   ├── claims.py       contrat C1 : format commun et validation     (tous)
│   ├── harvest/        wikidata.py (A), omdb.py (B), wikipedia.py (C)
│   ├── build.py        affirmations → graphe RDF-star               (A)
│   ├── queries/        *.rq (requêtes SPARQL-star)                  (A)
│   ├── __main__.py     commande unique du pipeline                  (A)
│   ├── resolve.py      règle de confiance et stratégies             (B)
│   ├── evaluate.py     annotation, accord, précision des stratégies (B)
│   ├── encodings.py    RDF-star vs réification vs graphes nommés    (B)
│   ├── verify.py       vérificateur indépendant                     (C)
│   └── viz.py          visualisation                                (C)
├── tests/              dont fixtures/mini.jsonl et mini.ttl (contrat C3)
├── notebooks/          analyse.ipynb                                (B)
├── data/               README.md, sample/ (films.csv, jeu de démo), raw/ (ignoré)
└── slides/
```

La normalisation (dates, durées, noms de prix) se fait dans chaque moissonneur, selon C1 ; il n'y a pas de module `normalize.py` partagé (§9.3). Les lettres A, B, C renvoient aux lots du §9.3.

---

## 8. Étapes et calendrier

Nous sommes le 6 décembre. La soutenance a lieu le 11 ou le 12 janvier. **La date limite de la PR n'est pas encore fixée et peut tomber avant la soutenance : surveiller Moodle.**

| Période | Objectif | Jalon de fin |
|---|---|---|
| **S1** · 7–13 déc | Cadrage (§5), environnement, contrats (§9.2). Chacun lance son moissonneur **et** démarre son module sur le jeu d'exemple | RDV 0 puis RDV 1 : contrats figés, affirmations des 10 films pour chaque source, `pytest` vert sur les 3 machines |
| **S2** · 14–20 déc | Wikidata et OMDb sur tout le périmètre, graphe, requêtes, première règle, vérificateur sur le jeu d'exemple | RDV 2 : **MVP** de bout en bout et **PR brouillon** ouverte (le guide le recommande) |
| **S3–S4** · 21 déc–3 jan (vacances, charge réduite) | Wikipédia et historique intégrés, stratégies de résolution, visualisation | RDV 3 : graphe complet, feuille d'annotation prête |
| **S5** · 4–10 jan | Annotation et évaluation, comparaison des encodages, notebook, README, slides, répétition | RDV 4 : **tout est prêt le 8 janvier**, PR finale |
| 11 ou 12 jan | Soutenance | |

**MVP** : 2 sources, environ 50 films, une source, une date et une confiance sur chaque affirmation, les requêtes « une seule source » et « contradictions », une règle de résolution, un vérificateur qui passe et `pytest` vert. Le reste vient s'y ajouter ; tout le §4 est attendu pour une bonne note.

---

## 9. Répartition et liste des tâches

### 9.1 Principe : trois lots autonomes

Chacun est **propriétaire d'un lot de bout en bout** : une source en phase 1, et un module en aval qu'il **commence dès la semaine 1**, sans attendre les données des autres. On ne dépend jamais du *code* d'un autre membre, seulement de **contrats** : des formats de fichiers et un jeu d'exemple, figés ensemble au premier rendez-vous. Chacun développe et teste son module sur ce jeu d'exemple. On n'intègre le travail de tous qu'aux rendez-vous du §9.4.

Pourquoi pas « une source par personne, *puis* un pilier par personne » : dans cet ordre, le graphe attend les trois moissonneurs, la résolution attend les requêtes et le vérificateur attend la règle. Chacun passerait la moitié du projet à attendre, et le gros du travail tomberait pendant les vacances.

### 9.2 Les contrats (figés au RDV 0)

Une fois figé, un contrat ne change que par une PR **approuvée par les trois**, puisqu'elle touche le travail de chacun. Une proposition complète de C1 à C3, testée, est dans [CONTRATS.md](CONTRATS.md).

| Contrat | Fichier | Ce qu'il fixe |
|---|---|---|
| **C1** Affirmations | `src/provenance/claims.py` | Les champs du §6.3 et une fonction `validate()` que chaque moissonneur appelle sur sa sortie. `entity_id` est **toujours l'identifiant IMDb** (`tt…`). La liste fermée des propriétés, avec leur type (fonctionnelle ou multi-valuée) et leur format normalisé : durée en minutes entières, dates en `xsd:date`, prix sous forme d'IRI. Les identifiants des sources. La façon de nommer chaque affirmation (`ex:claim_…`), de manière déterministe à partir de la source, du film, de la propriété, de la valeur et de la date (`claim_iri()`). |
| **C2** Périmètre | `data/sample/films.csv` | `imdb_id, qid, titre, annee, page_wikipedia` : la liste des films à moissonner. Une version de 10 films est faite à la main au RDV 0 ; la version complète est produite par le moissonneur Wikidata avant le RDV 1. Sans ce fichier, Wikipédia et OMDb ne savent pas quels films chercher ni à quel identifiant IMDb les rattacher. |
| **C3** Jeu d'exemple | `tests/fixtures/mini.jsonl` et `tests/fixtures/mini.ttl` | Les **mêmes** affirmations dans les deux formats, sur 4 films. Il contient au moins un fait porté par une seule source, une contradiction et un fait qui change entre deux dates. Les réponses attendues des requêtes sont écrites dans les tests. |
| **C4** Résolution | Section « Règle de résolution » du README, format de `resolved.csv` | La règle de confiance en mots et en formule, et le format de sortie `entity_id, property, value, score, strategy`. Brouillon au RDV 1, figée au RDV 2 : le vérificateur la réimplémente de son côté à partir de ce texte, sans lire le code de `resolve.py`. |

### 9.3 Les lots

| | Lot A — Graphe | Lot B — Résolution et évaluation | Lot C — Preuve et restitution |
|---|---|---|---|
| **Qui** | Nicolas | Rémi | Nassim |
| **Source (phase 1)** | Wikidata (T11) et périmètre complet (C2) | OMDb, ou DBpedia si la clé est refusée (T13) | Wikipédia (T12) |
| **Module (dès la S1)** | Graphe (T21), requêtes (T22), historique (T23), commande unique du pipeline, jeu de démo (T43) | Règle et stratégies (T24), préparation du jeu de référence (T33), évaluation et comparaison des encodages (T34), typologie des échecs (T35), notebook (T42) | Vérificateur (T31), graphes corrompus et `pytest` hors ligne (T32), visualisation (T41) |
| **Fichiers dont il est seul propriétaire** | `harvest/wikidata.py`, `build.py`, `queries/`, `__main__.py` | `harvest/omdb.py`, `resolve.py`, `evaluate.py`, `notebooks/` | `harvest/wikipedia.py`, `verify.py`, `viz.py` |
| **Développe sur** | `mini.jsonl`, qui doit donner `mini.ttl` | `mini.jsonl` | `mini.jsonl` et `mini.ttl` |
| **Annote le jeu de référence** | oui | **non** : il a écrit la règle | oui |
| **Charge estimée** | ≈ 8 jours | ≈ 7,5 jours | ≈ 8 jours |

Ce qui justifie ce découpage :

- **Les indépendances exigées par l'évaluation sont respectées.** Le vérificateur (lot C) n'est pas écrit par l'auteur du graphe (lot A). Le jeu de référence est annoté par A et C, pas par B qui a écrit la règle : sinon on corrige sa propre copie.
- **Le MVP ne dépend pas de Wikipédia.** Il se fait avec Wikidata et OMDb, les deux sources structurées. Le moissonneur le plus long (T12, taille L) est donc dans un lot qui n'est pas sur le chemin critique du MVP.
- **L'historique (T23) reste dans un seul lot.** Le moissonneur Wikidata prend une option `--as-of DATE` qui lit une révision passée, et le même lot écrit la requête « qu'est-ce qui a changé ? ».
- **Il n'y a plus de tâche de normalisation commune (ancien T14).** Chaque moissonneur rend des affirmations déjà normalisées selon C1 et mesure sa propre couverture. Un module partagé que les trois modifient en même temps serait un goulot d'étranglement et une source de conflits.
- **Chaque fichier a un seul propriétaire**, donc il n'y a presque pas de conflits de merge. C'est surtout vrai pour le notebook, car un `.ipynb` se fusionne très mal : Rémi l'assemble, et les autres fournissent des fonctions dans `src/` qui renvoient des tableaux et des figures.
- Nicolas prend le lot A parce qu'il a écrit le modèle de données (§6). Les lots B et C peuvent s'échanger.

### 9.4 Les rendez-vous

Ce sont les seuls moments où l'on a besoin du travail des autres. Entre deux rendez-vous, personne n'attend personne.

| RDV | Date | Ce que chacun apporte | Ce qui en sort |
|---|---|---|---|
| **RDV 0** · séance de travail ensemble, ≈ 2 h | Au prochain point (7 ou 8 déc) | La lecture de SW-10 (§5.3 et exemple guidé 4) | T01 à T03 : C1, C2 (10 films) et C3 mergés, `pytest` vert chez les trois. **C'est le seul point vraiment bloquant** : tant qu'il n'est pas fait, personne ne peut avancer. |
| **RDV 1** · peut se faire à distance | Dim. 13 déc | Chaque moissonneur produit des affirmations valides (C1) pour les 10 films. B a un brouillon de C4. | C2 complet (≈ 200 films). `build.py` charge les affirmations des trois sources. |
| **RDV 2** · intégration ensemble, ≈ 1 h | Dim. 20 déc | Chaque module passe ses tests sur `mini` | **MVP** sur Wikidata et OMDb réels. C4 figée. PR brouillon. |
| **RDV 3** | Dim. 3 jan | Les trois sources réelles. La feuille d'annotation, préparée par B. | Le graphe complet. A et C annotent le jeu de référence avant le mardi 5 janvier. |
| **RDV 4** | Ven. 8 jan | Chacun : sa section du README, ses figures et ses slides | Gel du code, PR finale, répétition chronométrée. |

### 9.5 Règles de travail

- Chacun écrit les tests de son propre module, et ces tests tournent **sans réseau** : on commite une petite réponse d'API comme fixture au lieu d'appeler l'API pendant le test.
- Une tâche = une branche = une PR, relue par l'un des deux autres membres, en alternant.
- Si quelqu'un prend du retard, le pipeline se dégrade sans casser : avec deux sources, le MVP tient encore. Le lot A est le seul indispensable aux autres. B et C doivent donc savoir lancer `build.py` et les requêtes eux-mêmes.
- **Tout le monde** doit savoir expliquer tout le pipeline à l'oral.

### 9.6 Détail des tâches

Tailles indicatives : **S** ≈ une demi-journée, **M** ≈ 1 à 2 jours, **L** ≈ 3 jours ou plus.

#### Phase 0 — Cadrage (ensemble, au RDV 0)

| ID | Tâche | Terminée quand… | Dépend de | Taille | Qui |
|---|---|---|---|---|---|
| T01 | Choisir le périmètre, les propriétés et les sources (§5) ; remplir « Problématique » et « MVP » dans le README | README et `data/README.md` à jour | — | S | tous |
| T02 | Environnement : `requirements.txt` aux versions figées, package `src/provenance`, `pytest` | `pip install -r requirements.txt && pytest` passe chez chacun | — | S | Nicolas |
| T03 | Contrats C1 à C3 (§9.2) : format commun, vocabulaire (PROV-O, `ex:confidence`), périmètre de 10 films, jeu d'exemple dans les deux formats | `mini.ttl` se charge dans pyoxigraph et `mini.jsonl` passe `validate()`, tests à l'appui | T01 | M | tous |

#### Phase 1 — Moissonnage (une source par personne)

| ID | Tâche | Terminée quand… | Dépend de | Taille | Qui |
|---|---|---|---|---|---|
| T11 | Moissonneur Wikidata (SPARQL) avec cache local, périmètre complet (C2) et option `--as-of` | Les affirmations Wikidata du périmètre sont produites au format C1 ; `films.csv` est complet | T03 | M | Nicolas |
| T12 | Moissonneur Wikipédia (API MediaWiki : tableaux, infobox) | Les affirmations Wikipédia du périmètre sont produites au format C1 | T03 | L | Nassim |
| T13 | Moissonneur de la 3ᵉ source (OMDb ou DBpedia) | Les affirmations de la 3ᵉ source sont produites au format C1 | T03 | M | Rémi |
| T14 | Normalisation et couverture, **dans chaque moissonneur** : dates, durées, noms de prix selon C1 | Chaque moissonneur affiche sa couverture (% des films de C2 retrouvés) | T03 | inclus | chacun |

#### Phase 2 — Graphe, requêtes, résolution

| ID | Tâche | Terminée quand… | Dépend de | Taille | Qui |
|---|---|---|---|---|---|
| T21 | Construction du graphe RDF-star depuis les affirmations, export TriG ou Turtle ; commande unique du pipeline | `build(mini.jsonl)` donne `mini.ttl` ; une commande produit le graphe complet | T03 | M | Nicolas |
| T22 | Requêtes SPARQL-star : qui affirme quoi, faits portés par une seule source, contradictions | Fichiers `.rq` testés sur `mini.ttl` | T03 | M | Nicolas |
| T23 | Deuxième état daté pour « quels triplets ont changé ? » : révision Wikidata à une date passée (`--as-of`), plus la requête associée | Requête « a changé » testée | T11 | M | Nicolas |
| T24 | Règle de confiance et stratégies de résolution : vote majoritaire (baseline), priorité de source, confiance maximale, vote pondéré, valeur la plus récente | Règle écrite dans le README (C4) et code testé sur `mini.jsonl` | T03 | M | Rémi |

#### Phase 3 — Preuve et mesure

| ID | Tâche | Terminée quand… | Dépend de | Taille | Qui |
|---|---|---|---|---|---|
| T31 | Vérificateur indépendant en Python pur, sans SPARQL. Il recalcule faits mono-source, contradictions et valeurs retenues depuis les affirmations, et contrôle la structure : chaque affirmation a une source, une date et une confiance dans [0, 1], chaque source est déclarée | Il passe sur notre graphe et **échoue** sur des graphes corrompus exprès | T03 ; C4 pour les valeurs retenues | M | Nassim |
| T32 | Tests : graphes corrompus, cas d'échec (API indisponible → cache, valeur aberrante, film absent d'une source), contrôle que toute la suite tourne hors ligne | `pytest` vert **sans réseau** | continu | M | Nassim, et chacun pour son module |
| T33 | Jeu de référence : 60 à 100 valeurs en conflit, vérifiées à la main par 2 personnes, avec mesure de leur accord | `data/sample/gold.csv` et taux d'accord | RDV 3 | M | préparé par Rémi, annoté par Nicolas et Nassim |
| T34 | Évaluation : précision de chaque stratégie face à la baseline ; comparaison RDF-star, réification et graphes nommés sur les mêmes données (nombre de triplets, taille, temps des requêtes, longueur des requêtes) | Tableaux et graphiques dans le notebook | T24, T33 | M | Rémi |
| T35 | Analyse des échecs : typologie des contradictions (vraie erreur, format, granularité, date, modélisation) | Section du notebook et une slide | T22 | S | Rémi |

#### Phase 4 — Restitution

| ID | Tâche | Terminée quand… | Dépend de | Taille | Qui |
|---|---|---|---|---|---|
| T41 | Visualisation du graphe annoté : couleur selon le nombre de sources ou la présence d'un conflit, provenance en info-bulle | Page HTML ou figure dans le notebook | T03 (`mini.ttl`) | M | Nassim |
| T42 | Notebook d'analyse exécutable de bout en bout sur le jeu de démo | `notebooks/analyse.ipynb` s'exécute sans erreur | T34, T41 | M | Rémi |
| T43 | Jeu de démo hors ligne dans `data/sample/`, avec une licence compatible : c'est le plan B | La démo tourne sans réseau | T21 | S | Nicolas |
| T44 | README complet, `data/README.md`, licences | Toutes les sections sont remplies | tout | S | tous, chacun sa partie |
| T45 | Slides et répétition chronométrée | `slides/*.pdf` | tout | M | tous |

---

## 10. Risques et plan B

| Risque | Parade |
|---|---|
| API indisponible ou quota épuisé le jour J | Cache local des réponses, jeu de démo dans `data/sample/`, démonstration hors ligne |
| Wikipédia difficile à parser | Se limiter à 1 ou 2 types de pages (listes de lauréats, infobox) et mesurer le taux d'extraction |
| Peu de vraies contradictions | Ajouter des propriétés « bruitées » (durée, box-office, date de sortie). Ne jamais présenter une contradiction fabriquée comme réelle ; le bruit injecté ne sert qu'à tester le vérificateur |
| Entités mal alignées | Utiliser l'identifiant IMDb comme clé, et mesurer puis rapporter le pourcentage non aligné |
| Syntaxe RDF 1.2 encore en brouillon au W3C | Figer la version de pyoxigraph ; le test qui charge `mini.ttl` détecte toute régression |
| L'enseignant attend rdflib | Lui poser la question en S1. rdflib reste utilisé pour l'encodage « réification » de la comparaison |
| Date limite de la PR avant la soutenance | Surveiller Moodle ; viser une version complète pour le 8 janvier |

---

## 11. Questions à poser à l'enseignant (semaine 1)

1. Peut-on utiliser **pyoxigraph** comme moteur RDF-star ? Le catalogue cite rdflib, mais rdflib 7.6.0 ne gère pas RDF-star, comme le constate le notebook SW-10.
2. Une source à **clé d'API gratuite** (OMDb) est-elle acceptée ?
3. Quelle est la **date limite** de la PR ?
4. À lui signaler : le lien vers SW-10 dans le catalogue est cassé (le notebook a été renommé `SW-10-RDFStar-Python.ipynb`).
