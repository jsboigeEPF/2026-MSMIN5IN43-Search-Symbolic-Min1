# Données

## `cache/` — cache des requêtes (commité)

Extraits des réponses obtenues de Wikidata, conservés pour rejouer les vérifications et la démo sans réseau.

| Source | Accès | Licence |
|---|---|---|
| Wikidata | https://query.wikidata.org (SPARQL) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |

Le cache contient aussi des extraits de révisions des éléments Amazone et Nil (déclarations `P2043`, sans nom de contributeur).

Règles : fichiers petits uniquement, aucune donnée personnelle. Toute autre source sera ajoutée ici avec sa provenance et sa licence avant d'être commitée.

## `demo_cache/` — cache de démonstration de la saisie libre (commité)

Copie de réponses Wikidata (recherches d'entités et requêtes, CC0 1.0) déjà obtenues lors d'essais du serveur le 2026-12-04. Le serveur le lit en secours de son cache local `state/web_cache/` (non commité). Reconstruction, sans aucun appel : `PYTHONPATH=src python -m factcheck.demo_cache` (nécessite ce cache local).

Phrases rejouables sans réseau (choisir la première entité proposée) :

- La tour Eiffel mesure 330 m.
- La tour Eiffel mesure 300 m.
- Bruxelles compte 190 000 habitants.
- La révolution française a eu lieu en 1482.
- La révolution française a eu lieu en 1789.

## Affirmations et recoupements

- `claims_test.json` : cas de test rédigés par le groupe (aucune source).
- `claims_real.json` : courtes citations de médias et de sites, avec lien et date (consultés le 2026-12-04).
- Recoupements officiels : chiffres de l'Insee (https://www.insee.fr), saisis à la main avec lien. A8 (Lyon, 2020) n'en a pas : le lien initial renvoyait 404 et aucune page de remplacement n'a pu être lue.
- `results.json` : verdicts produits par `factcheck.verify`.

## Lot C (en préparation)

- `protocole.md` : règles de sélection et de verdict écrites avant la collecte, et écarts.
- `candidates_lot_c.md` : candidates et rejets, aucune encore vérifiée.
- `resolution.json` : désignation, écrite d'avance, des entités à résoudre par `factcheck.chain` (pas encore exécutée).
- `classes.json` : libellés attendus des classes, écrits de mémoire et contrôlés par le premier envoi de `factcheck.chain_run`.
- `annotation_consignes.md` : comment annoter.
- `annotation_vierge.csv` : fiche à remplir par un membre avant de lire les résultats (non remplie).

## `raw/` — jeux téléchargés (non commités)
