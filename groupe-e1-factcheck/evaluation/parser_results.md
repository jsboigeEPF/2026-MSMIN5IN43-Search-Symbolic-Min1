# Évaluation de l'analyseur (générée par `factcheck.parser_eval`)

Phrases et comportements attendus **rédigés par un agent (Claude Code)**, l'auteur des règles : ce n'est pas une mesure indépendante, ni un échantillon de phrases réelles.
Le jeu de mise au point a guidé les règles ; il contient aussi les phrases relevées par un audit. Le jeu de contrôle a été écrit, selon l'agent, après les règles du commit `1d7eb1f` (« règles figées »), mais l'historique Git ne le prouve pas : il ne démontre pas que ces phrases étaient non vues.
Les trous trouvés ont ensuite été corrigés : le résultat « actuel » n'a aucune valeur de contrôle.

« Avant » : commit `b0e21d3`. Une fausse lecture est proposée à la vérification et peut produire un faux verdict si elle est validée sans correction.

| Jeu | Analyseur | Justes | Fausses lectures | Refus à tort |
|---|---|---|---|---|
| Jeu de mise au point (61) | avant | 17/61 | 44/61 (72%) | 0 |
| Jeu de mise au point (61) | règles figées | 37/61 | 20/61 (33%) | 4 |
| Jeu de mise au point (61) | actuel | 61/61 | 0/61 (0%) | 0 |
| Jeu de contrôle (30) | avant | 16/30 | 14/30 (47%) | 0 |
| Jeu de contrôle (30) | règles figées | 25/30 | 5/30 (17%) | 0 |
| Jeu de contrôle (30) | actuel | 30/30 | 0/30 (0%) | 0 |

## Erreurs relevées

- règles figées, jeu de mise au point, fausse lecture : « Lyon compte 100 000 habitants étrangers. »
- règles figées, jeu de mise au point, fausse lecture : « Lyon compte 150 000 habitants étudiants. »
- règles figées, jeu de mise au point, fausse lecture : « Lyon compte 80 000 habitants pauvres. »
- règles figées, jeu de mise au point, fausse lecture : « Lyon compte 5 000 nouveaux habitants. »
- règles figées, jeu de mise au point, fausse lecture : « Lyon compte 5 000 habitants supplémentaires. »
- règles figées, jeu de mise au point, fausse lecture : « Le Louvre a reçu 3 millions de visiteurs français en 2024. »
- règles figées, jeu de mise au point, fausse lecture : « Airbus emploie 20 000 personnes en France. »
- règles figées, jeu de mise au point, fausse lecture : « Michelin a supprimé 2 000 salariés. »
- règles figées, jeu de mise au point, fausse lecture : « Michelin va recruter 2 000 salariés. »
- règles figées, jeu de mise au point, fausse lecture : « Michelin a licencié 2 000 employés. »
- règles figées, jeu de mise au point, fausse lecture : « Le Louvre a reçu 30 000 visiteurs quotidiens. »
- règles figées, jeu de mise au point, fausse lecture : « Le Louvre a reçu 900 000 visiteurs en août 2023. »
- règles figées, jeu de mise au point, fausse lecture : « La tour Eiffel mesure 330 m, c'est une légende. »
- règles figées, jeu de mise au point, fausse lecture : « Il est impossible que la tour Eiffel mesure 330 m. »
- règles figées, jeu de mise au point, fausse lecture : « La tour Eiffel mesure dans les 300 m. »
- règles figées, jeu de mise au point, fausse lecture : « La tour Eiffel mesure les 300 m. »
- règles figées, jeu de mise au point, fausse lecture : « La tour Eiffel mesure quasiment 330 m. »
- règles figées, jeu de mise au point, fausse lecture : « La tour Eiffel est située à une altitude de 33 m. »
- règles figées, jeu de mise au point, fausse lecture : « La superficie forestière de la France est de 170 000 km². »
- règles figées, jeu de mise au point, fausse lecture : « La Burj Khalifa, haute de 828 m, domine Dubaï. »
- règles figées, jeu de mise au point, refus à tort : « La Première Guerre mondiale a commencé en 1914. »
- règles figées, jeu de mise au point, refus à tort : « La Seconde Guerre mondiale s'est terminée en 1945. »
- règles figées, jeu de mise au point, refus à tort : « Il y a 2 100 000 habitants à Paris. »
- règles figées, jeu de mise au point, refus à tort : « Lyon comptait 522 228 habitants au recensement de 2020. »
- règles figées, jeu de contrôle, fausse lecture : « Nul bâtiment parisien : la tour Montparnasse culmine sous les 200 m. »
- règles figées, jeu de contrôle, fausse lecture : « La tour Montparnasse mesure à peine 210 m, guère davantage. »
- règles figées, jeu de contrôle, fausse lecture : « La ville a vu sa population croître de 3 000 habitants. »
- règles figées, jeu de contrôle, fausse lecture : « Le Louvre attire 9 millions de visiteurs chaque année. »
- règles figées, jeu de contrôle, fausse lecture : « Les deux tiers des 8 000 habitants travaillent. »
