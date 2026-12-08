# Données de Factory Balancer

Les cinq fichiers JSON de `scenarios/` sont des scénarios synthétiques créés pour le projet. Ils couvrent l’électronique, une chaîne multicouche, les produits partagés, les rendements et les limites de transport. Les recettes, coefficients et capacités sont fictifs. Factorio a inspiré la structure des chaînes.

Le projet ne dépend d’aucun jeu de données téléchargé. Les scénarios fournis sont directement utilisables. Le générateur produit également des instances synthétiques reproductibles à graine fixée. Depuis le dossier du groupe, avec l’environnement Python installé, exécutez par exemple `python -m src generate usine.json --recipes 8 --depth 3 --products 2 --seed 18`.

Les scénarios d’origine ne portent pas de licence explicite. Leur diffusion sous la [licence MIT du dépôt du cours](../../LICENSE) est proposée pour la remise, sous réserve de l’accord des deux auteurs.
