# Évaluation (générée par `evaluation/measure.py`)

- Accord pipeline / vérificateur indépendant : **20/20**.
- Cas de test notés (8) : pipeline **8/8**, baseline **6/8**.
- Verdicts différents entre pipeline et baseline : **8/20** (A1, A2, A3, A4, A5, A6, T4, T8).

| Id | Attendu | Pipeline | Vérificateur | Baseline |
|---|---|---|---|---|
| A1 | — | inverifiable | inverifiable | confirme |
| A2 | — | inverifiable | inverifiable | confirme |
| A3 | — | inverifiable | inverifiable | infirme |
| A4 | — | inverifiable | inverifiable | infirme |
| A5 | — | inverifiable | inverifiable | infirme |
| A6 | — | nuance | nuance | infirme |
| A7 | — | confirme | confirme | confirme |
| A8 | — | confirme | confirme | confirme |
| A9 | — | infirme | infirme | infirme |
| A10 | — | confirme | confirme | confirme |
| T1 | confirme | confirme | confirme | confirme |
| T2 | confirme ou nuance | confirme | confirme | confirme |
| T3 | infirme | infirme | infirme | infirme |
| T4 | confirme | confirme | confirme | infirme |
| T5 | confirme | confirme | confirme | confirme |
| T6 | — | confirme | confirme | confirme |
| T7 | — | infirme | infirme | infirme |
| T8 | nuance | nuance | nuance | confirme |
| T9 | inverifiable | inverifiable | inverifiable | inverifiable |
| T10 | infirme | infirme | infirme | infirme |

## Répartition des verdicts

- pipeline : confirme 8, infirme 4, inverifiable 6, nuance 2
- verificateur : confirme 8, infirme 4, inverifiable 6, nuance 2
- baseline : confirme 10, infirme 9, inverifiable 1

## Limites

- A1 à A10 n'ont pas de verdict de référence annoté à l'aveugle : la différence avec la baseline n'est pas une mesure de justesse.
- Huit cas notés seulement, rédigés par le même auteur que le pipeline : pas de généralisation possible.
- Le vérificateur est indépendant par le code, pas par l'auteur ni par les règles : il détecte des erreurs de programmation, pas de mauvaises règles.
- Vérificateur et baseline lisent le même cache : une erreur de requête ou de Wikidata leur échappe.
- La baseline est simulée à partir du cache.
- L'historique Git ne prouve pas que les comportements attendus précèdent les requêtes.
