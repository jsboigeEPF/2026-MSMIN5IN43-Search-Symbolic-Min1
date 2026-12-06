# Rush Hour : heuristiques admissibles et bases de motifs

## Groupe

| Membre | Contribution principale |
|---|---|
| @nathan138 | Solveurs (BFS, A*, IDA*, LDS), estimations h1, h2 et base de motifs, contrôle d'admissibilité |
| @neyhala | Benchmark et études, graphes et analyse des résultats, interface Streamlit |
| @Marko075 | Prototype du jeu, moteur, arbitre indépendant, générateur de grilles |

## Sujet

- **Identifiant du catalogue :** A1 — Blocs glissants et Rush Hour : heuristiques admissibles et bases de motifs (difficulté 3/5)
- **Problématique :** quelles estimations admissibles réduisent le plus l'effort de recherche d'A* (positions explorées, temps, mémoire) sur Rush Hour, et à quel coût (précalcul, mémoire) ? Que faire quand A* ne suffit plus ?
- **MVP :**
  - moteur Rush Hour (grilles N×N, coups, victoire) et générateur d'instances de difficulté choisie ;
  - baseline BFS, A* avec trois estimations admissibles dont une base de motifs ;
  - arbitre indépendant qui rejoue chaque solution coup par coup ;
  - courbes positions explorées / temps / mémoire selon la difficulté ;
  - IDA* et LDS sur les grilles les plus dures.

**Règle de comptage :** un coup = glisser **un** véhicule d'autant de cases qu'on veut.
On gagne quand la voiture rouge `A` touche le bord droit de la grille.

## Architecture

```
groupe-transformers/
├── rushhour/            le cœur, en Python standard (aucune dépendance)
│   ├── jeu.py           grille, véhicules, coups, victoire, distances exactes
│   ├── arbitre.py       vérificateur INDÉPENDANT (n'importe pas jeu.py)
│   ├── estimations.py   h0, h1, h2, base de motifs + contrôle d'admissibilité
│   ├── solveurs.py      BFS, A*, IDA*, LDS (même interface)
│   ├── generateur.py    marche aléatoire, composante exacte, recherche locale
│   ├── benchmark.py     toutes les grilles × tous les solveurs → CSV + graphes
│   └── __main__.py      résolution en ligne de commande
├── app.py               interface « laboratoire » (Streamlit)
├── tests/               pytest (grilles écrites à la main + grilles générées)
├── data/                instances.json (synthétique, reproductible) + README
├── resultats/           benchmark.csv, etude_motifs.csv, graphes PNG
├── slides/              support de soutenance (PDF)
├── rush_hour.py         premier prototype du jeu (étape 1)
└── rush_hour_gui.py     son interface Tkinter
```

**Représentation.** Ce qui ne bouge jamais (orientation, ligne ou colonne, longueur,
murs) est stocké une fois dans `Puzzle`. Une position est un simple tuple d'entiers
(la case de départ de chaque véhicule le long de son axe) : hachable, léger, on en
stocke des centaines de milliers dans un dictionnaire.

**Flux.** `generateur` → grilles texte → `Puzzle.depuis_texte` → `solveurs.resoudre(puzzle,
départ, algorithme, estimation)` → `Resultat` (solution, compteurs, journal) →
`arbitre.verifier(texte, coups)` → verdict. Le benchmark et l'interface utilisent
exactement ces mêmes fonctions.

**Les estimations** (toutes admissibles, argument dans les docstrings de
`estimations.py`) :

| | Estimation | Idée |
|---|---|---|
| h0 | nulle | A* devient une recherche en largeur |
| h1 | véhicules bloquants | 1 (la rouge doit bouger) + nombre de véhicules entre la rouge et la sortie |
| h2 | bloquants + gêneurs distincts | h1 + nombre de véhicules **distincts** qu'il faut déplacer pour dégager les bloquants coincés |
| pdb | base de motifs | distance exacte dans un puzzle simplifié qui ne garde que la rouge et quelques véhicules utiles, précalculée par BFS |

Une estimation qui compte des **cases** (distance de la rouge à la sortie) ne serait
pas admissible : un seul coup peut faire avancer de 4 cases.

**Les algorithmes :**

| Algorithme | Optimal ? | Mémoire | Rôle |
|---|---|---|---|
| BFS | oui | toutes les positions vues | référence |
| A* | oui (h admissible) | positions vues | méthode principale |
| IDA* | oui | chemin + table de transposition bornée (`table_max=0` : IDA* pur) | quand la mémoire manque |
| LDS | non | positions sondées | suit l'estimation, s'autorise k « écarts » |

## Installation

Python ≥ 3.10 (testé avec 3.14 sous Windows).

```bash
cd groupe-transformers
python -m venv .venv
# Windows : .venv\Scripts\activate      macOS / Linux : source .venv/bin/activate
pip install -r requirements.txt
```

Le projet n'utilise aucun service externe, aucune clé ni variable d'environnement
(les variables de `.env.example`, héritées du modèle du cours, ne servent pas).

## Utilisation

Toutes les commandes se lancent depuis `groupe-transformers/`.

```bash
# Interface laboratoire (navigateur)
streamlit run app.py

# Résoudre une grille dans le terminal (lignes séparées par /)
python -m rushhour "KK..E./...IE./CAAIE./CH.I../GHBJJF/G.BDDF" --algo astar --h pdb --etapes
python -m rushhour --instance 6x6-difficile-01 --algo idastar --h pdb

# Régénérer le jeu d'instances (graine fixe, résultat identique)
python -m rushhour.generateur --par-niveau 6 --tailles 6 7 --composantes 5 --iterations 120

# Benchmark complet (CSV + graphes dans resultats/)
python -m rushhour.benchmark
python -m rushhour.benchmark --rapide        # une grille sur quatre
```

L'interface comporte quatre onglets : **Résoudre** (animation de la solution et verdict
de l'arbitre, ou cause de l'échec : temps dépassé, abandon de LDS, grille insoluble),
**Course des solveurs** (même grille pour tous, échecs en rouge), **Tests et preuves**
(pytest en un clic, contrôle d'admissibilité, arbitre face à des solutions sabotées),
**Benchmark**.

## Tests

```bash
python -m pytest
```

Résultat : **119 tests réussis, 0 échec, en environ 25 s** (Windows, Python 3.14). Les
mêmes tests se lancent d'un clic dans l'onglet « Tests et preuves » de l'interface.

Ce qui est couvert :

- **moteur** : lecture des grilles et 7 cas de grilles invalides, coups possibles,
  coups illégaux refusés, victoire, distances exactes ;
- **arbitre** : solution valide, collision, sortie de grille, mur, véhicule inexistant,
  déplacement nul ou illisible, solution incomplète, erreur au milieu ; un test vérifie
  par analyse du code que l'arbitre **n'importe aucun module du projet** ;
- **estimations** : valeurs sur des grilles écrites à la main, détection des impasses,
  **admissibilité sur toutes les positions atteignables** de 6 grilles générées,
  h2 ≥ h1, base de motifs complète = distance exacte, et la grille piège où une
  version naïve de h2 surestimerait ;
- **solveurs** : 8 configurations × 5 grilles à solution connue, grilles insolubles
  (véhicule horizontal ou mur sur la ligne de sortie), égalité avec le BFS sur des
  grilles générées, interruption propre par budget, un échec de LDS signalé comme
  « abandon » et jamais comme « insoluble », f croissant pour A* avec h1
  (consistante) ;
- **générateur** : difficulté visée exacte, reproductibilité par graine, grilles toujours
  résolubles, la recherche locale ne recule jamais ;
- **interface** : test de fumée Streamlit sans navigateur (résolution + contrôle d'admissibilité).

## Résultats et évaluation

### Protocole

- **54 grilles synthétiques** (`data/instances.json`) : 24 en 6×6 et 30 en 7×7,
  de 1 à 50 coups optimaux. 42 viennent de la recherche locale (niveaux facile → très
  difficile), 12 de la marche aléatoire, gardées pour comparaison.
- **8 configurations** : BFS (baseline), A* avec h0 / h1 / h2 / base de motifs,
  IDA* avec h2 / base de motifs, LDS avec h2.
- Budget : **10 s par résolution**. Au-delà, la résolution est comptée comme un échec.
- Chaque solution est **rejouée par l'arbitre indépendant**, et sa longueur est comparée
  à la longueur optimale **exacte** (BFS sur toute la composante, calculée à la génération).
- Mesures : positions développées, positions gardées en mémoire, temps de recherche,
  temps de précalcul (compté dans le temps total).
- Machine : portable Windows, Python 3.14, un seul cœur. Benchmark lancé deux fois :
  les résultats sont stables d'une exécution à l'autre.

Résultats bruts : `resultats/benchmark.csv` ; graphes : `resultats/*.png`.

### Résultats

| Solveur | Résolues | Optimales | Réduction médiane vs BFS | idem, grilles ≥ 18 coups | Mémoire médiane | Temps médian |
|---|---|---|---|---|---|---|
| BFS (baseline) | 54/54 | 54 | 1,00× | 1,00× | 3 090 | 16,5 ms |
| A* + h0 | 54/54 | 54 | 0,88× | 0,95× | 4 411 | 26,9 ms |
| A* + h1 | 54/54 | 54 | 1,61× | 1,15× | 1 142 | 9,8 ms |
| A* + h2 | 54/54 | 54 | **1,93×** | **1,25×** | 935 | 10,5 ms |
| A* + base de motifs | 54/54 | 54 | **2,01×** | 1,11× | **814** | 132,9 ms |
| IDA* + h2 | 41/54 | 41 | 1,00× | 0,09× | 81 | 6,9 ms |
| IDA* + base de motifs | 46/54 | 46 | 1,00× | 0,08× | 150 | 302,9 ms |
| LDS + h2 | 34/54 | 17 | 1,02× | 0,98× | 9 | 0,5 ms |

(Réductions, mémoire et temps calculés sur les grilles résolues par chaque solveur.)
**Toutes les solutions trouvées (100 %) sont validées par l'arbitre**, et les solveurs
optimaux trouvent l'optimum sur 100 % des grilles qu'ils résolvent.

![positions explorées](resultats/noeuds_vs_difficulte.png)

### Admissibilité vérifiée (règle d'or)

Sur 51 grilles, chaque estimation est comparée à la vraie distance de **toutes** les
positions atteignables : **3,9 millions de positions distinctes, 7,5 millions de
comparaisons, 0 surestimation**. Les 3 grilles restantes, issues de la marche
aléatoire en 7×7, ont plus d'un million de positions atteignables : elles ont été
sautées. Fichier : `resultats/admissibilite.csv`.

| Estimation | Surestimations | h / h* moyen | Positions où h = h* |
|---|---|---|---|
| h1 bloquants | 0 | 0,51 | 35 % |
| h2 bloquants + gêneurs distincts | 0 | **0,60** | **42 %** |
| base de motifs (7 véhicules) | 0 | 0,52 | 35 % |

### Taille du motif

Moyenne sur les 8 grilles 6×6 les plus dures (`etude_motifs.csv`) :

| Véhicules dans le motif | 3 | 5 | 7 | 8 | 10 |
|---|---|---|---|---|---|
| Positions dans la table | 84 | 1 084 | 8 336 | 14 712 | 50 029 |
| Précalcul | 1 ms | 10 ms | 105 ms | 180 ms | 694 ms |
| Positions explorées par A* | 6 584 | 5 695 | 4 153 | 3 677 | 3 052 |

![étude des motifs](resultats/etude_motifs.png)

### Interprétation

1. **Les estimations aident, mais modérément.** Sur l'ensemble des grilles, h2 et la base
   de motifs divisent par environ 2 le nombre de positions explorées, et h1 par 1,6.
   C'est cohérent avec leur précision mesurée : en moyenne elles ne voient que 50 à
   60 % de la vraie distance.
2. **Sur les grilles les plus dures, le gain s'effondre.** Au-delà de 30 coups, tous les
   A* explorent environ 18 400 positions, contre 18 800 pour le BFS. Dans ces grilles,
   la difficulté vient de longues chaînes de coups préparatoires loin de la ligne de
   sortie, qu'aucune de nos estimations ne voit. C'est le principal enseignement du
   projet.
3. **h2 est la meilleure estimation « gratuite ».** Elle est la plus précise (0,60) sans
   aucun précalcul. Le piège d'une version naïve, qui surestime, est documenté et testé
   (`tests/grilles.py`, grille `piege_gene_commun`).
4. **La base de motifs coûte plus qu'elle ne rapporte ici.** Elle explore le moins de
   positions et utilise le moins de mémoire, mais son précalcul (≈ 100 ms) dépasse le
   temps de recherche entier d'A* + h2. Les véhicules changent d'une grille à l'autre,
   donc la table ne peut pas être réutilisée. Plus le motif est gros, moins on explore,
   mais le précalcul croît bien plus vite (graphe ci-dessus).
5. **A* + h0 est plus lent que le BFS** (0,88×), et c'est attendu : A* teste la victoire
   quand il *développe* une position, le BFS dès qu'il la *génère*. A* paie en plus le
   coût de la file de priorité.
6. **IDA\* : la mémoire ou le temps, pas les deux.** En Rush Hour, les coups de
   véhicules différents commutent : la même position est atteinte par de très nombreux
   chemins (transpositions). Mesuré sur 14 grilles de 7 à 14 coups
   (`resultats/etude_ida.csv`) :
   - **IDA\* pur** ne garde que le chemin courant (6 à 9 positions !), mais revisite
     sans fin les mêmes positions : il échoue en 10 s dès 12 coups ;
   - **IDA\* avec table de transposition** (notre version, table bornée à 50 000
     positions) résout ces grilles, mais sa mémoire redevient proche de celle d'A*
     (1,2 à 1,3 fois moins sur les grilles d'au moins 10 coups) et il développe 4 à
     10 fois plus de positions. Dans le benchmark, il échoue sur 13 grilles (h2) et
     8 grilles (base de motifs), toutes à 18 coups ou plus.

   Conclusion : sur des espaces de cette taille (≤ 10⁵ positions), A* tient en mémoire
   et IDA* n'a pas d'intérêt. Il en aurait sur de bien plus grandes grilles.
7. **LDS est rapide quand il réussit, mais peu fiable** : 34 grilles sur 54 (la plus
   longue résolue : 18 coups ; 20 des 22 grilles de 14 coups ou plus échouent),
   solutions en moyenne 1,7 coup plus longues (jusqu'à +7). L'estimation se trompe
   trop souvent sur le « meilleur » coup pour qu'on puisse la suivre aveuglément.
8. **Générer des grilles dures est un problème en soi.** Les 12 marches aléatoires
   donnent toutes des grilles de 1 à 3 coups. Avant correction, 7 sur 12 finissaient
   même sur une position déjà gagnée. Une disposition tirée au hasard dépasse rarement
   15 coups. La recherche locale sur les dispositions atteint 24 à 50 coups.

## Limites et plan B

- **6×6 est petit.** Une grille 6×6 a rarement plus de 100 000 positions atteignables :
  le BFS reste rapide (moins d'une seconde), donc le gain des estimations se voit sur
  le nombre de positions explorées plus que sur le temps. En 7×7 les composantes
  dépassent vite 150 000 positions, d'où une limite dans le générateur.
- **La base de motifs est propre à chaque grille.** Les véhicules changent d'une grille
  à l'autre, donc la table est recalculée à chaque fois. Le temps de précalcul est
  toujours compté dans les comparaisons. Avec un motif qui garde tous les véhicules,
  le précalcul revient à résoudre tout le puzzle : l'étude de taille de motif montre
  ce compromis.
- **IDA\* souffre des transpositions** (voir le point 6 de l'interprétation) : pur, il
  ne passe pas 12 coups ; avec table, il perd son avantage mémoire.
- **LDS** est rapide quand l'estimation guide bien, mais ses solutions peuvent être
  nettement plus longues que l'optimum et il peut échouer si `ecarts_max` est trop petit.
- **h2 n'est pas consistante** en général : A* rouvre donc les positions retrouvées par
  un chemin plus court (c'est géré, et vérifié par l'égalité avec le BFS).
- **Non traité :** le taquin (15-puzzle) mentionné dans le titre du sujet, la base de
  motifs additive.
- **Plan B pour la démo :** tout fonctionne hors ligne. Si Streamlit pose problème,
  `python -m rushhour ... --etapes` affiche la solution pas à pas dans le terminal,
  et les graphes sont déjà dans `resultats/`.

## Répartition du travail

| Membre | Travail | À l'oral |
|---|---|---|
| @Marko075 | Prototype du jeu et son interface Tkinter, moteur (`jeu.py`), arbitre indépendant, générateur de grilles, tests du moteur et de l'arbitre | slides 1 à 4 |
| @nathan138 | Solveurs (BFS, A*, IDA*, LDS), estimations h1, h2 et base de motifs, contrôle d'admissibilité, tests des solveurs et des estimations | slides 5 à 7 |
| @neyhala | Benchmark et études (taille du motif, IDA*), graphes et analyse des résultats, interface Streamlit, tests du générateur et de l'interface | slides 9 à 13 |

Ensemble : relecture croisée du code, démo (à trois) et préparation de la soutenance.

## Usage d'un assistant IA

Nous avons utilisé un assistant de code basé sur l'IA générative, mais pas pour tout.
Il a servi surtout pour la partie visuelle : l'interface de démo Streamlit, l'affichage
du jeu, les graphes et la mise en forme des slides. Les algorithmes et les estimations
(BFS, A*, IDA*, LDS, h1, h2, base de motifs) ont d'abord été pensés à la main : règles
du jeu, arguments d'admissibilité, choix des comparaisons. L'assistant a ensuite aidé à
les coder et à les tester. Nous avons relu le code et vérifié les résultats nous-mêmes
(arbitre indépendant, contrôle d'admissibilité, 119 tests).

## Licence et références

- Code : MIT (comme le dépôt du cours). Données : 100 % synthétiques, générées par
  `rushhour/generateur.py`, aucune grille du jeu commercial.
- Bibliothèques : Streamlit, Altair, pandas, NumPy, Matplotlib, pytest (licences
  Apache 2.0 / BSD / MIT).
- Culberson & Schaeffer, *Pattern Databases*, Computational Intelligence, 1998.
- Korf, *Depth-first iterative-deepening: an optimal admissible tree search* (IDA*), Artificial Intelligence, 1985.
- Harvey & Ginsberg, *Limited Discrepancy Search*, IJCAI, 1995.
- Hart, Nilsson & Raphael, *A Formal Basis for the Heuristic Determination of Minimum Cost Paths* (A*), IEEE TSSC, 1968.
- Notebooks CoursIA : Search-03-Informed, Search-03b-PatternDatabases, Search-03c-LimitedDiscrepancySearch.
