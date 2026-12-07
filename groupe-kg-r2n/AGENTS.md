# AGENTS.md — groupe-kg-r2n

Consignes pour un agent de code (Claude Code, Codex, Cursor…) qui travaille dans ce dossier. La charte du dépôt, [`../AGENTS.md`](../AGENTS.md), s'applique aussi.

Ouvre l'agent **dans `groupe-kg-r2n/`**, pas à la racine du dépôt, pour qu'il lise ce fichier. Avec Claude Code, crée d'abord un `CLAUDE.md` local contenant la ligne `@AGENTS.md`. Ce fichier est ignoré par Git, puisque la racine du dépôt ignore tous les `CLAUDE.md`.

**Projet :** E2, la provenance avec RDF-star. Des faits sur les films nommés à l'Oscar du meilleur film sont moissonnés depuis Wikidata, Wikipédia et OMDb, puis rassemblés dans un graphe RDF-star (pyoxigraph) où chaque fait porte sa source, sa date et sa confiance. Des requêtes SPARQL-star détectent les faits mono-source, les contradictions et les changements, et une règle de confiance est comparée à un vote majoritaire.

## À lire avant d'écrire du code

1. [`CONTRATS.md`](CONTRATS.md) : le format des données, la forme du graphe et les définitions communes. **C'est la référence.**
2. [`FEUILLE-DE-ROUTE.md`](FEUILLE-DE-ROUTE.md) §9 : les lots, qui fait quoi, les rendez-vous.
3. [`src/provenance/claims.py`](src/provenance/claims.py) et [`tests/fixtures/`](tests/fixtures/) : le contrat en code et le jeu d'exemple.

## Chaque membre a un lot

Demande à ton utilisateur lequel est le sien s'il ne l'a pas dit. Ne modifie que les fichiers de ce lot.

| Lot | Membre | Fichiers |
|---|---|---|
| A — Graphe | Nicolas (@nicodanq) | `harvest/wikidata.py`, `build.py`, `queries/`, `__main__.py`, `data/sample/` (hors `films.csv`, qui est un contrat) |
| B — Résolution | Rémi (@remiLesanne) | `harvest/omdb.py`, `resolve.py`, `evaluate.py`, `encodings.py`, `notebooks/` |
| C — Preuve | Nassim (@nassimJaz) | `harvest/wikipedia.py`, `verify.py`, `viz.py` |

Tous les chemins de code sont relatifs à `src/provenance/`. Chacun écrit ses tests dans `tests/test_<module>.py`.

## Où en est le code (7 décembre)

Les trois lots sont écrits : voir la carte du package dans `src/provenance/__init__.py`, puis [LOT-A.md](LOT-A.md) et [LOT-C.md](LOT-C.md). Les fichiers communs :

| Fichier | Rôle |
|---|---|
| `src/provenance/claims.py` | Le contrat C1 en code : `claim()`, `validate()`, `person()`, `confidence()`, `claim_iri()`, `read_jsonl()`, `write_jsonl()` |
| `src/provenance/__init__.py` | La carte du package : le rôle de chaque fichier, et son lot |
| `src/provenance/harvest/__init__.py` | L'interface commune des moissonneurs |
| `tests/test_contrats.py` | Les tests des contrats. `claim_quads()` y montre exactement les quads qu'une affirmation doit produire dans le graphe |
| `tests/fixtures/mini.jsonl`, `mini.ttl`, `mini_expected.json` | Le jeu d'exemple et ses réponses attendues |
| `data/sample/films.csv` | Le périmètre : 201 films, produit par `harvest/films.py` |

## Premières tâches de chaque lot (terminées, gardées pour mémoire)

**Lot A (Nicolas)**
1. `harvest/wikidata.py` : les 5 propriétés des films de `films.csv`. Pour `oscarsWon`, compter les `P166` dont le prix a `P1027 = Q212329`, et pas `P31 = Q19020`.
2. La version complète de `films.csv` : les films nommés à l'Oscar du meilleur film (`P1411 = Q102427`) aux cérémonies 73 à 98.
3. `build.py` : test `set(build(mini.jsonl)) == set(mini.ttl)`.
4. `queries/*.rq` : qui affirme quoi, faits mono-source, contradictions, changements. Comparer leurs résultats sur `mini.ttl` à `mini_expected.json`.

**Lot B (Rémi)**
1. `harvest/omdb.py` : une requête par identifiant IMDb (`?i=tt…`), clé dans `.env`. Il faut parser `Runtime`, `Year`, `Director` et `Awards` (regex).
2. Rédiger un brouillon de la règle C4 dans le README (CONTRATS.md §7).
3. `resolve.py` : les stratégies, testées sur `mini.jsonl`. Le vote majoritaire est la baseline.

**Lot C (Nassim)**
1. `harvest/wikipedia.py` : l'infobox (durée, sortie, réalisateur) à partir de la colonne `enwiki` de `films.csv`. Les tableaux de « List of Academy Award-winning films » pour `oscarsWon`, et ceux de « Academy Award for Best Picture » pour `award`.
2. `verify.py` : il recalcule depuis `mini.jsonl`, et doit retrouver `mini_expected.json`. Il contrôle aussi la structure de `mini.ttl`, et doit **échouer** sur une copie corrompue.
3. `viz.py` : à partir de `mini.ttl`.

## Règles

- **Les contrats ne se modifient pas en passant** : `CONTRATS.md`, `src/provenance/claims.py`, `data/sample/films.csv` et `tests/fixtures/mini*`. Un changement exige une PR approuvée par les trois membres. Si ta tâche semble l'exiger, arrête-toi et dis-le à ton utilisateur.
- **Ne dépends pas du code d'un autre lot** : développe et teste sur le jeu d'exemple (`tests/fixtures/mini.jsonl`, `mini.ttl`, `mini_expected.json`).
- Le vérificateur (lot C) **n'importe pas** `build.py`, `resolve.py` ni les requêtes : il recalcule tout en Python pur à partir de `CONTRATS.md`. Il peut importer `claims.py`.
- `pytest` doit passer **sans réseau**. Les réponses d'API utilisées par les tests sont enregistrées dans `tests/fixtures/<source>/`.
- **Jamais de commit** de `data/raw/` (cache et affirmations moissonnées) ni de `.env`. La clé OMDb se trouve dans `.env` (`OMDB_API_KEY`).
- **Wikimedia** : User-Agent descriptif, pause entre les requêtes, cache local.
- **Git** : une branche par tâche, créée depuis `groupe-kg-r2n`, puis une PR vers `groupe-kg-r2n`. Ne jamais toucher à `main`. Déclarer l'agent dans le commit (`Co-Authored-By:`).

## Commandes

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt && pip install -e .
pytest
```
