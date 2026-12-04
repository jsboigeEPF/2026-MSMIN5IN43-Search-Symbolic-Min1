# Évaluation de l'analyseur (générée par `factcheck.parser_eval`)

Phrases et comportements attendus **rédigés par un agent (Claude Code)**, l'auteur des règles : ce n'est pas une mesure indépendante, ni un échantillon de phrases réelles.
Le jeu de mise au point a guidé les règles. Le jeu de contrôle a été écrit une fois les règles figées (commit `1d7eb1f`) : seule la ligne « règles figées » de ce jeu mesure des phrases non vues.
Les trous ainsi trouvés ont ensuite été corrigés : le résultat « actuel » n'a donc plus de valeur de contrôle.

« Avant » : commit `b0e21d3`. Une fausse lecture est proposée à la vérification et peut produire un faux verdict si elle est validée sans correction.

| Jeu | Analyseur | Justes | Fausses lectures | Refus à tort |
|---|---|---|---|---|
| Jeu de mise au point (34) | avant | 12/34 | 22/34 (65%) | 0 |
| Jeu de mise au point (34) | règles figées | 34/34 | 0/34 (0%) | 0 |
| Jeu de mise au point (34) | actuel | 34/34 | 0/34 (0%) | 0 |
| Jeu de contrôle (30) | avant | 16/30 | 14/30 (47%) | 0 |
| Jeu de contrôle (30) | règles figées | 25/30 | 5/30 (17%) | 0 |
| Jeu de contrôle (30) | actuel | 30/30 | 0/30 (0%) | 0 |

## Erreurs relevées

- règles figées, jeu de contrôle, fausse lecture : « Nul bâtiment parisien : la tour Montparnasse culmine sous les 200 m. »
- règles figées, jeu de contrôle, fausse lecture : « La tour Montparnasse mesure à peine 210 m, guère davantage. »
- règles figées, jeu de contrôle, fausse lecture : « La ville a vu sa population croître de 3 000 habitants. »
- règles figées, jeu de contrôle, fausse lecture : « Le Louvre attire 9 millions de visiteurs chaque année. »
- règles figées, jeu de contrôle, fausse lecture : « Les deux tiers des 8 000 habitants travaillent. »
