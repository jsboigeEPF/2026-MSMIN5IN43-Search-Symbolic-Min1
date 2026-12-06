# A3 · Apprendre à jouer à Othello par auto-affrontement

## Groupe

G10 · Meuh Squad

| Membre | Contribution principale |
|---|---|
| @GabrielC-star | Relecture, tests et présentation : règles et alpha-bêta |
| @minh-nguyen91 | Relecture, tests et présentation : MCTS et apprentissage |
| @kaiiine | Relecture, tests et présentation : tournoi et analyse |

## Sujet

- **Identifiant du catalogue :** A3 — Self-play et MCTS : apprendre un jeu de plateau par auto-affrontement
- **Problématique :** un agent apprend à jouer à Othello en jouant contre lui-même. Quel niveau atteint-il face à MCTS pur et à alpha-bêta avec évaluation heuristique ?
- **MVP :** moteur de jeu avec vérification des règles, alpha-bêta de référence, MCTS (UCT), self-play avec petite politique, tournoi automatisé avec classement Elo, analyse des coups surprenants et des échecs.

Projet en Python pour comparer alpha-bêta, MCTS pur (UCT) et MCTS guidé par une petite politique apprise (PUCT). Un quatrième agent, PUCT à politique uniforme, permet d’isoler l’effet de l’apprentissage. Le projet tourne sur CPU avec NumPy comme seule dépendance externe.

**Pour découvrir le résultat**, ouvrir `rapport.html` dans un navigateur. Les diagrammes montrent les positions avant le coup, et les variantes donnent la marge exacte avec un jeu optimal. Le rapport, le modèle et les journaux fournis peuvent être consultés immédiatement.

## Architecture

### Organisation

| Fichier | Rôle |
| --- | --- |
| `othello/game.py` | Règles, bitboards, captures, notation et validation des coups |
| `othello/search.py` | Negamax alpha-bêta, UCT, PUCT et simulations aléatoires |
| `othello/policy.py` | Caractéristiques, softmax, self-play et mise à jour REINFORCE avec Adam |
| `othello/arena.py` | Ouvertures, couleurs inversées, graines, journal, temps CPU et Elo |
| `othello/analysis.py` | Relecture des parties, bootstrap apparié, résolution exhaustive des finales |
| `othello/report.py`, `othello/report.css` | Rapport HTML autonome, tableaux et positions commentées |
| `othello/__main__.py` | Commandes train, tournament, replay et report |
| `tests/` | Tests du moteur, de la recherche, de l’apprentissage et du tournoi |
| `resultats/politique.json` | Poids finaux et historique après chaque lot de parties |
| `resultats/tournoi.json` | Paramètres et empreinte SHA-256 du modèle utilisé |
| `resultats/parties.jsonl` | Une ligne par partie, couleurs, graines, coups, scores et chronométrage |
| `resultats/classement.csv` | Classement et temps CPU par décision avec plusieurs coups possibles |

### Conventions pour lire le code et l’analyse

- **État.** Deux entiers de 64 bits encodent les disques du joueur au trait puis ceux de son adversaire. Une pose ou une passe échange les points de vue. Les coups du journal sont des coordonnées de a1 à h8, et `--` représente une passe. Quand aucun camp ne peut jouer, le score compte les disques présents, même s’il reste des cases vides.
- **Apprentissage.** Les joueurs partagent le même vecteur de poids. Chaque coup reçoit le gain terminal du camp qui l’a choisi. Le gradient favorise les caractéristiques des coups victorieux par rapport aux autres coups disponibles. Les caractéristiques géométriques sont choisies à la main. Leurs coefficients sont appris à partir de zéro. Les caractéristiques sont invariantes par rotation et réflexion du plateau.
- **Recherche.** Chaque nœud MCTS conserve sa valeur pour son joueur au trait. Le parent inverse ce signe, même après une passe. Les coups de simulation sont uniformes pour les trois MCTS, et un nouvel arbre est construit à chaque décision. Alpha-bêta évalue matériel, coins, mobilité et cases voisines d’un coin vide.
- **Expertise des finales.** À cinq cases vides ou moins, le solveur parcourt toutes les suites, mémorise les états et renvoie la différence finale de disques garantie. Le rapport cherche une prise modeste meilleure que la prise maximale et une décision qui dégrade le résultat ou la marge. Les exemples sont choisis après le tournoi pour illustrer des mécanismes. Les compteurs de la dernière page couvrent toutes les décisions examinées.

### Données de l’édition 2

- `othello/experiments.py` pilote les séries et reconstruit les versions à partir de l’historique. `othello/deep.py` implémente la recherche itérative et les bornes de transposition. `othello/diagnostics.py` évalue les coups et les traces des défaites. `othello/extended_report.py` calcule le bootstrap par ouverture et produit la courbe et les pages complémentaires.
- `resultats/extension/versions/` et `cpu/` contiennent les configurations, les parties et les classements. Chaque décision chronométrée contient la durée CPU et la profondeur terminée ou le nombre de simulations.
- `resultats/extension/graines/<graine>/` contient les trois duels de la politique finale, la configuration et l’empreinte du modèle. La politique de la graine 3107 est celle du projet initial. Les cinq fichiers dans `modeles/` contiennent les poids et leur historique pour les graines 3108 à 3112.
- `desaccords.json` conserve les positions retenues en milieu de partie, les choix et les deux évaluations en cas de désaccord. `defaites.json` contient les trajectoires, les changements de signe et les réévaluations approfondies. Les identifiants de ces deux fichiers renvoient au tournoi initial.

## Installation

Ouvrir un terminal dans ce dossier, puis utiliser Python 3.10 ou plus récent. L’expérience fournie a été exécutée avec Python 3.12.16 et NumPy 2.3.5.

```sh
python -m venv .venv
```

Sous Linux ou macOS, activer l’environnement avec `source .venv/bin/activate`. Sous Windows PowerShell, utiliser `.venv\Scripts\Activate.ps1`.

```sh
python -m pip install -r requirements.txt
```

## Utilisation

### Premier essai

```sh
python -m othello replay --game 95 --ply 55
```

Cet exemple affiche le plateau juste avant le coup blanc g1 étudié dans le rapport. La colonne a est à gauche, la rangée 1 en haut. N désigne un disque noir, B un blanc, et le point une case vide. L’option `--ply` compte aussi les passes. Sans cette option, la commande affiche le plateau final.

Chaque tournoi a sa propre numérotation des parties et son propre classement. Par exemple, `python -m othello replay --dir resultats/extension/versions --game 1` relit une partie entre versions, et `python -m othello replay --game 94 --ply 16` affiche le plateau avant la bascule analysée page 9.

### Reproduire l’expérience complète

Ces commandes créent une nouvelle série dans `reproduction/`. Le modèle et les journaux fournis restent disponibles pour comparer les exécutions. Les graines sont fixées avant l'entraînement et le tournoi. Les durées CPU dépendent de la machine. Pour une reproduction au plus près, utiliser les versions de Python et de NumPy indiquées plus haut.

```sh
python -m othello train --games 960 --seed 3107 --output reproduction/politique.json
python -m othello tournament --model reproduction/politique.json --out reproduction --pairs 16 --sims 48 --depth 3 --seed 44021 --workers 4
python -m othello report --dir reproduction --model reproduction/politique.json --out reproduction/rapport.html
```

La série livrée utilise sept processus. Les tâches et les graines sont créées dans un ordre fixe avant leur distribution. Les coups et scores sont reproductibles en changeant le nombre de processus dans le même environnement logiciel. L’option `--workers 1` exécute les parties séquentiellement. Pour essayer les commandes rapidement, réduire l’entraînement à 12 parties, puis choisir `--pairs 1 --sims 4 --depth 1`. Une ouverture donne 12 parties pour quatre agents.

### Relancer les expériences de l’édition 2

Pour conserver la série livrée, exécuter au préalable les commandes de reproduction du tournoi initial ci-dessus. L’étape suivante lit `reproduction/politique.json` et `reproduction/parties.jsonl`, entraîne cinq modèles supplémentaires et écrit les nouveaux résultats dans `reproduction/extension/`.

```sh
python -m othello.experiments tout --dir reproduction --model reproduction/politique.json --workers 4
python -m othello report --dir reproduction --model reproduction/politique.json --out reproduction/rapport.html
```

Pour isoler une expérience, remplacer `tout` par `versions`, `seeds`, `cpu` ou `analyse`. Le rapport de neuf pages utilise les quatre expériences. Sans dossier `extension`, la commande de rapport produit l’analyse du tournoi initial. Les expériences à nombre de simulations fixé utilisent des graines explicites. Une limite en temps CPU rend les coups de l’expérience chronométrée dépendants de la machine, même si les ouvertures et les graines sont identiques.

## Tests

```sh
python -m unittest discover -s tests -v
```

- **Vérification.** La suite de tests compare les coups et les captures à un moteur indépendant sur grille pendant douze parties complètes. Elle vérifie aussi le nombre de suites depuis la position initiale (1, 4, 12, 56, 244, 1 396 jusqu’à cinq demi-coups), les retournements dans huit directions, la passe obligatoire, la fin anticipée et le signe des valeurs en recherche.
- **Résultat obtenu.** 14 tests réussis sur 15 sous Windows 11 avec Python 3.13.3 et NumPy 2.4.2. `test_timing_records` échoue, car l’horloge CPU de Windows peut mesurer 0 ms pour une décision très courte.

## Résultats et évaluation

- **Protocole.** Les quatre agents rencontrent chacun leurs trois adversaires sur les mêmes ouvertures et avec les deux couleurs. Entraînement et tournoi utilisent des graines distinctes. Les coups d’ouverture sont imposés et le chronométrage exclut les coups forcés. L’Elo est un ajustement logistique régularisé, centré sur 1 500. Il ne dépend pas de l’ordre des parties.

### Résultat de la série fournie

| Agent | Victoires | Nulles | Défaites | Points sur 96 | Elo relatif |
| --- | ---: | ---: | ---: | ---: | ---: |
| Alpha-bêta, profondeur 3 | 85 | 1 | 10 | 85,5 | 1 782,3 |
| PUCT, politique apprise | 54 | 3 | 39 | 55,5 | 1 542,9 |
| UCT pur | 26 | 3 | 67 | 27,5 | 1 351,8 |
| PUCT, politique uniforme | 23 | 1 | 72 | 23,5 | 1 323,0 |

La politique apprise marque 26,5 points sur 32 contre le témoin uniforme et 25 sur 32 contre UCT. Alpha-bêta marque 28 sur 32 contre la politique apprise. Ces observations portent sur une politique entraînée, seize ouvertures et un budget fixe. L’Elo est calibré au sein du tournoi. La première page du rapport détaille chaque duel et son intervalle par rééchantillonnage des ouvertures.

### Évaluation approfondie · édition 2

Le rapport complet compte neuf pages. Les pages 5 à 9 répondent à quatre questions expérimentales complémentaires. Les 680 nouvelles parties portent à **872** le nombre de parties de tournoi fournies, distinctes des parties d’entraînement.

| Expérience | Protocole | Résultat observé |
| --- | --- | --- |
| Versions, p. 5 | 0, 120, 240, 480 et 960 parties. Dix duels, seize ouvertures par duel, couleurs inversées | +314,2 Elo entre 0 et 960, IC 95 % [254,7 ; 387,3]. L’écart 480–960 reste incertain |
| Graines, p. 6 | Six modèles à 960 parties, huit ouvertures communes, deux couleurs et trois adversaires fixes | Le score du modèle appris dépasse 50 % pour six graines sur six contre UCT et le témoin uniforme |
| Temps CPU, p. 7 | 18 ms par choix non forcé. Alpha-bêta itératif avec table de transposition, UCT et PUCT. Douze ouvertures par duel | Alpha-bêta marque 44/48, PUCT 22/48 et UCT 6/48 |
| Milieu de partie et défaites, p. 8–9 | Comparaison de coups à profondeur 5 et suivi de chaque position des 39 défaites du modèle initial | 43 désaccords sur 61 positions. Parmi 37 bascules observables, 25 restent visibles à la lecture plus profonde |

La courbe exploitable séparément est dans `resultats/extension/courbe_elo.svg`, avec les valeurs et intervalles dans le CSV voisin. La figure, les tableaux du rapport et les illustrations sont calculés depuis les journaux fournis.

## Limites et plan B

- **Limites.** Alpha-bêta reste devant la politique apprise. L’Elo est relatif à chaque tournoi. Les résultats à temps CPU limité dépendent de la machine.
- **Coût et dépendances.** Le projet tourne sur CPU, sans service externe, avec NumPy comme seule dépendance.
- **Plan B.** Ouvrir `rapport.html` ou `Rapport_Othello_A3.pdf`, consultables sans lancer le code.

## Répartition du travail

Chaque membre est responsable de la relecture, des tests et de la présentation d’une partie du projet.

- **@GabrielC-star.** Règles et alpha-bêta : `game.py`, `deep.py`, partie alpha-bêta de `search.py`
- **@minh-nguyen91.** MCTS et apprentissage : `policy.py`, partie UCT/PUCT de `search.py`
- **@kaiiine.** Tournoi et analyse : `arena.py`, `experiments.py`, `analysis.py`, `diagnostics.py`

## Licence et références

- Licence du code : à compléter. NumPy est sous licence BSD à 3 clauses. Les modèles et les données sont produits par le projet.
- World Othello Federation. [Règles officielles](https://worldothello.org/about/about-othello/othello-rules/official-rules/english)
- C. Browne et al., « A Survey of Monte Carlo Tree Search Methods », IEEE TCIAIG, 2012. [Article](https://doi.org/10.1109/TCIAIG.2012.2186810)
- D. Silver et al., « Mastering the game of Go without human knowledge », Nature, 2017. Le lien avec ce projet est l’association auto-affrontement, politique et recherche. Ici, la politique linéaire est entraînée sur les résultats finaux et les feuilles sont évaluées par simulation. [Article](https://doi.org/10.1038/nature24270)
