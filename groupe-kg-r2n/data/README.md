# Données

Les données moissonnées ne sont **pas commitées** (`data/raw/` est ignoré par Git) : seuls les scripts qui les récupèrent le sont. Seul un petit jeu de démonstration, dont la licence autorise la redistribution, peut être versionné dans `data/sample/`.

## Sources

| Source | Accès (API, endpoint) | Licence | Date d'extraction | Script |
|---|---|---|---|---|
| Wikidata | API `wbgetentities`, `www.wikidata.org/w/api.php` | CC0 | 6 déc. 2026 (201 films) | `src/provenance/harvest/wikidata.py` |
| Wikipédia (anglais) | API MediaWiki | CC BY-SA 4.0 | 6 déc. 2026 (201 films) | `src/provenance/harvest/wikipedia.py` |
| OMDb | API REST, clé gratuite (`OMDB_API_KEY`) | CC BY-NC 4.0 (attribution : OMDb API, Brian Fritz ; usage non commercial) | 6 déc. 2026 (201 films) | `src/provenance/harvest/omdb.py` |

## Reproduire le moissonnage

```bash
python -m provenance.harvest.omdb   # OMDb : clé OMDB_API_KEY dans .env, cache dans data/raw/omdb/,
                                    # sortie data/raw/claims/omdb.jsonl, affiche la couverture
python -m provenance.harvest.wikidata   # Wikidata : sans clé, cache dans data/raw/wikidata/,
                                        # sortie data/raw/claims/wikidata.jsonl, affiche la couverture
python -m provenance.harvest.wikidata --as-of 2024-01-01   # les mêmes fiches au 1er janvier 2024 (environ 20 min),
                                        # sortie data/raw/claims/wikidata_2024-01-01.jsonl
python -m provenance.harvest.wikipedia   # Wikipédia : sans clé, cache dans data/raw/wikipedia/,
                                         # sortie data/raw/claims/wikipedia.jsonl, --refresh pour retélécharger
```

## Jeu de démonstration (`data/sample/`)

- `films.csv` : le périmètre (contrat C2), c'est-à-dire seulement des identifiants (IMDb, QID Wikidata, titre de la page Wikipédia). 201 films, 26 cérémonies, récupérés le 6 décembre 2026 par `python -m provenance.harvest.films` : la liste vient de la page Wikipédia « Academy Award for Best Picture » (CC BY-SA 4.0), les identifiants de Wikidata (CC0).
- `demo/` : les vraies affirmations de 16 films, pour la démonstration sans réseau. Elles sont extraites des moissons du 6 décembre 2026 par `python -m provenance.demo`, qui liste les films et la raison de leur choix.
  - `wikidata.jsonl` et `wikidata_2024-01-01.jsonl` : Wikidata (CC0).
  - `wikipedia.jsonl` : faits extraits de Wikipédia en anglais (CC BY-SA 4.0, par les contributeurs de Wikipédia). Le champ `source_revision` donne la révision lue : `https://en.wikipedia.org/w/index.php?oldid=<source_revision>`.
  - `omdb.jsonl` : faits extraits des réponses de l'[API OMDb](https://www.omdbapi.com/), par Brian Fritz, sous licence [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) : usage non commercial seulement. Valeurs remises au format commun du projet (CONTRATS.md §2).

Le jeu d'exemple des tests (`tests/fixtures/mini.*`) contient des valeurs **illustratives** écrites à la main, pas des données moissonnées.

`tests/fixtures/omdb/` contient 2 vraies réponses d'OMDb (Parasite, Roma), enregistrées le 6 décembre 2026, sous licence CC BY-NC 4.0 (OMDb API, Brian Fritz). Elles ne contiennent pas la clé.
