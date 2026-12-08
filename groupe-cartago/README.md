# cartago — Allocation de fréquences : coloration de graphe avec Z3 et preuve d'optimalité

Projet du cours MSMIN5IN43 « Intelligence Artificielle II » (EPF, groupe Min1, 2026-2027).

## Groupe

Groupe de **trois personnes**. Chaque membre prend en charge une partie du projet : il la présente à la soutenance et répond aux questions.

| Membre | Partie prise en charge | Fichiers | Diapos |
|---|---|---|---|
| @Chikara11 | Problème et modélisation : modèle radio, graphe d'interférence, DSATUR, clique | `generators.py`, `graph.py`, `baselines.py` | 1 à 3 |
| @Seifcha | Résolution et preuve : Z3, encodages, symétries, stratégies, UNSAT, démo web | `z3_models.py`, `chromatic.py`, `app.py` | 4 et 5 |
| @YoussefAG1337 | Évaluation : benchmark, branch & bound, vérificateur, résultats, limites | `benchmark.py`, `exact.py`, `verifier.py`, `analysis.py` | 6 à 10 |

## Sujet

- **Identifiant du catalogue :** B1 — *Allocation de fréquences radio : coloration avec preuve d'optimalité* (difficulté 3/5). Notebooks de départ cités par la fiche : `Z3-11-Graph-Coloring-Python` et `App-2-GraphColoring` (dépôt CoursIA).
- **Problématique :** des émetteurs proches ne peuvent pas partager une fréquence : c'est une coloration de graphe. Au-delà de « trouver une solution », peut-on **prouver** le nombre minimal de fréquences (le modèle à k−1 couleurs est infaisable) et à quel coût, par rapport à une heuristique (DSATUR) ?
- **Ce qui dépasse le notebook Z3-11** (Petersen, 10 sommets, recherche linéaire) : modèle radio générant des graphes d'interférence, trois encodages Z3 et quatre coupes de symétrie comparés, dichotomie avec bornes prouvées, vérificateur indépendant, baselines (dont un branch & bound exact sans Z3), benchmark sur 61 instances, analyse des échecs.
- **MVP :** `chromatic_number(g, strategy, encoding, symmetry, timeout_s)` retourne une coloration vérifiée, une borne inférieure et une borne supérieure ; `optimal` n'est vrai que si les deux coïncident.

## Architecture

```text
src/cartago/
  graph.py        Graph (sommets 0..n-1, arêtes sans boucle), lecture DIMACS
  generators.py   modèle radio (log-distance + ombrage + clusters), G(n,p), triangulations
                  planaires, Mycielski, reines, Petersen
  baselines.py    first-fit, Welsh-Powell, DSATUR, clique gloutonne (borne inférieure)
  exact.py        DSATUR en branch & bound, SANS Z3 (oracle de recoupement + baseline exacte)
  z3_models.py    k-colorabilité en Z3 : encodages int / one-hot / bit-vector,
                  symétries none / v0 / clique / clique_prec
  chromatic.py    recherche de chi : linear_up, linear_down, dichotomy, optimize (Z3 Optimize)
  verifier.py     vérificateur indépendant (bibliothèque standard uniquement)
  benchmark.py    méthodes x instances -> CSV, un processus par exécution (kill dur)
  analysis.py     agrégations et contrôles de cohérence des CSV
  fetch_dimacs.py téléchargement des instances DIMACS (non commitées)
tests/            74 tests pytest
notebooks/        synthese.ipynb (exécuté, avec sorties)
results/          CSV des campagnes (petits fichiers)
data/README.md    provenance et licence des données
```

**Invariant central** (`chromatic.py`) : `lower ≤ χ(G) ≤ upper`. `upper` est le nombre de couleurs d'une coloration réellement trouvée et revérifiée ; `lower` vient d'une clique (certificat vérifiable) ou d'une réponse UNSAT de Z3 pour `lower−1`. Un timeout laisse un écart et le statut `timeout`.

**Vérificateur indépendant** (`verifier.py`) : il n'importe ni Z3 ni aucun autre module du paquet (un test AST le garantit). Il recompte arêtes monochromes, sommets non colorés et couleurs hors domaine, et vérifie les certificats de clique. Le harnais de benchmark re-vérifie chaque coloration rendue (colonne `valid`).

**Symétries.** Permuter les k couleurs d'une coloration en donne une autre ; sans coupe, le solveur explore k! fois le même espace. `v0` fixe la couleur du sommet 0 (notebook Z3-11) ; `clique` fixe une clique gloutonne aux couleurs 0..q−1 ; `clique_prec` ajoute une précédence des valeurs pour les couleurs restantes.

## Installation

Python 3.10 ou plus (testé avec 3.12.3 sous Linux).

```bash
cd groupe-cartago
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt        # versions figées
export PYTHONPATH=src                  # (pytest le fait déjà via pyproject.toml)
cp .env.example .env                   # optionnel : aucun secret, aucun service externe
```

## Utilisation

Démo web (graphe au choix, résolution, étapes de la preuve), depuis `groupe-cartago` :

```bash
streamlit run app.py
```

En ligne de commande :

```bash
# Résoudre une instance et afficher les bornes prouvées
python -c "
from cartago.generators import radio_interference_graph
from cartago.chromatic import chromatic_number
from cartago.verifier import verify_coloring
g = radio_interference_graph(60, seed=13, shadowing_db=8.0)
r = chromatic_number(g, 'dichotomy', 'onehot', 'clique_prec', timeout_s=60)
print(r.lower, r.upper, r.status, verify_coloring(g.n, g.edges, r.colors).valid)"

# Télécharger les instances DIMACS (dans data/raw/, ignoré par git)
python -m cartago.fetch_dimacs

# Rejouer les campagnes du rapport (durées mesurées sur la machine de développement :
# ~26 min, ~11 min et ~3 min ; voir « Résultats »)
python -m cartago.benchmark --experiment main       --suite full  --timeout 30 --out results/main_full.csv
python -m cartago.benchmark --experiment ablation   --suite quick --timeout 10 --out results/ablation_quick.csv
python -m cartago.benchmark --experiment strategies --suite quick --timeout 10 --out results/strategies_quick.csv

# Rejouer le notebook (sans re-lancer les campagnes : il lit results/*.csv)
jupyter nbconvert --to notebook --execute --inplace notebooks/synthese.ipynb
```

Les temps dépendent de la machine : les résultats chiffrés ci-dessous ne se reproduisent exactement ni en temps ni forcément en statut pour les instances proches du timeout.

## Tests

```bash
cd groupe-cartago && python -m pytest -q
```

Dernière exécution (Linux) : **74 passed** (≈ 16 s). Ils couvrent :
- le vérificateur (coloration valide, arête monochrome, sommet non coloré, longueur fausse, boucle, cas vides) ;
- les 3 encodages × 4 symétries sur des graphes à χ connu (SAT à χ, UNSAT à χ−1) : graphe vide, K_n, cycles pairs et impairs, Petersen, Grötzsch ;
- le recoupement de toutes les stratégies avec l'oracle branch & bound sans Z3 sur des graphes aléatoires ;
- l'honnêteté des timeouts (statut `unknown`/`timeout`, jamais d'optimum revendiqué) ;
- le harnais de benchmark (mode `spawn` utilisé sous Windows, exécution tuée au-delà du délai, unicité des noms d'instances, choix de la référence) ;
- le notebook (exécuté, sans erreur).

## Résultats et évaluation

**Protocole.** 61 instances : 24 radio (n = 50 à 400, avec ou sans clusters, ombrage 8 dB, 3 graines), 15 G(n,p), 3 triangulations planaires, instances DIMACS (reines, `myciel`, `anna`, `miles`, `le450_5a`, …) et graphes de Mycielski. Timeout de 30 s par exécution, un processus par exécution, machine : Intel i5-10500H, 12 cœurs, ≈ 11 Go de RAM déjà très occupés. La référence `chi_ref` est l'optimum prouvé par au moins une méthode ; à défaut la valeur de la source DIMACS ; à défaut la meilleure borne supérieure trouvée (**non prouvée**, 7 instances sur 61, colonne `chi_ref_source`).

| Méthode | Optimum prouvé | Timeouts | Tuées | À l'optimum de référence | Écart moyen |
|---|---:|---:|---:|---:|---:|
| DSATUR (baseline) | 0 | 0 | 0 | 31 / 61 | 0,95 |
| Branch & bound exact (sans Z3) | 44 | 17 | 0 | 51 / 61 | 0,31 |
| Z3, encodage entier (dichotomie, clique + précédence) | 45 | 16 | 0 | 50 / 61 | 0,39 |
| Z3, encodage one-hot (idem) | 52 | 7 | 2 | 57 / 61 | 0,12 |

**Lire « à l'optimum de référence ».** La référence n'est pas toujours un optimum prouvé : sur 61 instances, 52 ont une référence prouvée par au moins une méthode, 2 reprennent la valeur publiée par DIMACS et 7 (3 radio, 3 G(n,p), 1 Mycielski) utilisent la meilleure borne supérieure trouvée. Pour ces 7 instances, l'écart mesuré d'une heuristique est un minimum : l'écart réel à χ peut être plus grand.

Source : `results/main_full.csv` (`analysis.summary`). Contrôles de cohérence passés : 0 coloration invalide hors exécutions tuées, 0 écart négatif, 0 preuve contredite par une autre méthode, et **43 optima prouvés sur 43 égaux au χ publié** par la source DIMACS.

**Ce que les mesures montrent.**
- DSATUR n'atteint la référence que sur 42 % des instances radio avec ombrage (10 / 24, et 10 / 21 si l'on ne garde que les références prouvées) et 20 % des G(n,p) (3 / 15) ; l'écart atteint 3 couleurs (radio) et 5 (DIMACS).
- Z3 apporte la **preuve** d'optimalité : le one-hot en prouve 52 sur 61, contre 44 pour le branch & bound sans Z3.
- Z3 **n'est pas le plus rapide** : sur les 44 instances prouvées par les trois solveurs, le branch & bound en Python pur a un temps total ≈ 9 s contre ≈ 66 s (Z3 entier) et ≈ 30 s (Z3 one-hot).
- Ablation (29 instances, 10 s, `results/ablation_quick.csv`) : sans coupe, l'encodage entier prouve 20 instances ; avec la clique fixée 25, avec précédence 26 ; le one-hot avec clique en prouve 28 et le bit-vector 27.
- Stratégies (même suite) : linéaire montante, descendante et dichotomie prouvent chacune 26 instances, `Optimize` de Z3 en prouve 25. Écarts trop petits pour un classement général.

Détails, graphiques et lectures : `notebooks/synthese.ipynb`.

## Portabilité

Les mesures ont été faites sous Linux. Le harnais lance chaque exécution dans un processus séparé : avec `fork` quand il existe, sinon avec `spawn` (Windows n'a pas `fork`). `spawn` relance un interpréteur et sérialise les arguments ; il a été testé sous Linux en le forçant, **pas sur une machine Windows**. Son démarrage plus lent entre dans la colonne `wall_s`, pas dans `seconds`.

## Limites et plan B

- **Échecs documentés** (42 exécutions sur 427 sans preuve) : `le450_5a` (χ = 5 d'après la source) reste à 10 couleurs pour toutes les méthodes ; sur `myciel6` et le graphe de Mycielski M8 la clique ne donne que 2 et la preuve UNSAT expire ; sur les grosses instances radio avec clusters (n = 400) la clique reste loin de la meilleure coloration, et le one-hot a dû être tué deux fois par le harnais (50 s) ; sur G(70, 0,5) aucune méthode ne conclut.
- **Modèle radio simplifié** : pas de relief, pas de canaux adjacents, paramètres plausibles mais non calibrés. Les résultats valent pour ces graphes, pas pour un réseau opérationnel. Aucune donnée ouverte d'émetteurs réels n'a été utilisée.
- **Preuves** : un statut « optimal » repose sur la réponse UNSAT de Z3 ; aucun certificat de preuve n'est vérifié. Atténuation : recoupement avec le branch & bound sans Z3 (tests) et avec les χ publiés.
- **Mesures** : une seule graine Z3 (`random_seed = 0`) et un seul passage par exécution ; les écarts de quelques secondes ne sont pas significatifs. La campagne principale n'utilise que l'encodage entier et le one-hot ; le bit-vector n'apparaît que dans l'ablation.
- **Plan B de démonstration** : les CSV et le notebook exécuté sont commités ; la démo peut se faire sans relancer de campagne (notebook) ou avec un petit benchmark : `python -m cartago.benchmark --experiment main --suite tiny --timeout 10 --out results/tmp/demo.csv` (quelques secondes). Aucune API externe, aucun GPU. Le téléchargement DIMACS n'est nécessaire que pour rejouer la campagne complète.

## Répartition du travail

La répartition par partie est donnée dans le tableau « Groupe ». Elle désigne la partie que chacun présente et défend, pas l'auteur des commits : l'historique Git ne montre que des commits publiés depuis le compte de @Seifcha. Le code, les tests, le notebook, la démo et ce README ont été écrits avec l'assistant de code **Claude (Anthropic)**, déclaré dans les commits par `Co-Authored-By`.

Slides de soutenance : `slides/soutenance-cartago.pdf`.

## Licence et références

- **Code** : licence MIT (comme le dépôt du cours). **Données** : générées (graines fixées) ou téléchargées depuis la page de M. Trick (voir `data/README.md`) ; aucun fichier de données n'est redistribué ici car la page n'indique pas de licence de redistribution.
- **Bibliothèques** : z3-solver, networkx, numpy, pandas, matplotlib, pytest, jupyter (versions dans `requirements.txt`).
- Brélaz, D., *New methods to color the vertices of a graph*, Communications of the ACM, 1979 (DSATUR).
- Hale, W. K., *Frequency assignment: theory and applications*, Proceedings of the IEEE, 1980.
- de Moura, L. et Bjørner, N., *Z3: An Efficient SMT Solver*, TACAS 2008.
- Trick, M., *Graph Coloring Instances* : <https://mat.tepper.cmu.edu/COLOR/instances.html> (instances DIMACS et χ connus).
- Notebooks du cours (CoursIA, J. Boige) : `Z3-11-Graph-Coloring-Python` et `App-2-GraphColoring`, <https://github.com/jsboige/CoursIA>. Ils ont servi de point de départ ; aucun contenu n'en est recopié (seul le cas de Petersen est rejoué pour comparaison).
