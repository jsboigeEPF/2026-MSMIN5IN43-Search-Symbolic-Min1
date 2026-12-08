# Factory Balancer

**Sujet B2** — Équilibrage de lignes de production et de flux.

## Groupe et répartition du travail

Les deux membres ont contribué à parts égales au projet.

| Membre | Part de la contribution |
|---|---:|
| @MaloD25 | 50 % |
| @Gaetanpsx | 50 % |

Codex a contribué à la mise en conformité du dossier et à la vérification du projet.

## Problématique

Une usine dispose de machines qui transforment des matières premières en produits. Une mauvaise répartition des machines peut limiter sa production. Factory Balancer calcule une affectation qui maximise le débit, en tenant compte des recettes, du nombre de machines, des matières disponibles et des limites de transport.

## Fonctionnement

- **Accueil** présente les notions clés et les cinq scénarios fictifs.
- **Optimisation** permet de choisir ou de générer un scénario, de régler les limites de l’usine et de comparer l’affectation initiale à celle proposée par CP-SAT. Le graphe montre les flux et les capacités saturées. Le vérificateur indépendant recalcule les bilans. Le bouton **Tester les limites** mesure l’effet d’une hausse de chaque capacité.
- **Performances** présente les mesures enregistrées pour 5, 10, 20, 50 et 100 recettes.

Le moteur utilise Python, OR-Tools CP-SAT et NetworkX. L’interface utilise Streamlit, Graphviz et Plotly. Streamlit rend le graphe dans le navigateur sans installation de l’exécutable Graphviz.

## Installation et lancement

Depuis la racine du fork, sous PowerShell avec Python 3.15.0. Une fois les dépendances installées, la résolution et la démonstration fonctionnent localement sans clé API ni fichier `.env`.

```powershell
cd groupe-factory-balancer
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run ui/app.py
```

Ouvrez l’adresse locale affichée par Streamlit. Pour commencer, ouvrez **Électronique simple** et cliquez sur **Optimiser la production**. Avec six machines, le débit passe de 40 à 60 circuits/min.

## Tests et ligne de commande

Résultat de la vérification sous Python 3.15.0 le 8 décembre 2026 · **27 tests réussis**, dont trois parcours Streamlit. Les tests couvrent notamment les données invalides, une demande infaisable, les contraintes de transport et une comparaison à la recherche exhaustive sur de petites instances.

```powershell
.\.venv\Scripts\python.exe -m pytest -q --basetemp=".venv/pytest-temp" -p no:cacheprovider
.\.venv\Scripts\python.exe -m src solve data/scenarios/01-electronique.json --initial
.\.venv\Scripts\python.exe -m src generate usine.json --recipes 8 --depth 3 --products 2 --seed 18
.\.venv\Scripts\python.exe -m src benchmark --sizes 5 10 20 50 100 --seeds 7 18 42 --time-limit 2 --output results/benchmark-local.csv
```

## Architecture

Le moteur et la CLI se trouvent dans `src/`, les trois pages dans `ui/` et les tests dans `tests/`. Le domaine charge un scénario JSON ou une instance générée. CP-SAT calcule l’affectation des machines et les flux, puis un vérificateur indépendant recalcule les bilans avec des fractions exactes. L’interface et la CLI présentent les résultats. [Modèle mathématique](docs/modele.md)

## Résultats

La référence fixe le nombre de machines par recette et optimise les flux pour cette affectation. Avec le même budget, la réaffectation fait passer la production électronique de 40 à 60 circuits/min (+50 %). Le score pondéré du scénario à plusieurs produits passe de 80 à 85. Deux scénarios conservent leur score initial.

Sur 15 instances synthétiques de 5 à 100 recettes (trois graines par taille, plafond de 2 s), CP-SAT a prouvé l’optimalité dans chaque cas et le vérificateur a confirmé la faisabilité. Le temps médian de résolution passe de 3,56 ms pour 5 recettes à 278,68 ms pour 100 recettes sur la machine de mesure. [Protocole et résultats détaillés](docs/presentation.md) · [Mesures brutes](results/benchmark.csv)

## Limites et plan B

Le modèle calcule des débits moyens en régime permanent sur un réseau acyclique. Le transport est modélisé par des capacités agrégées. L’optimum dépend de la grille d’activité choisie et la limite de temps peut interrompre la recherche avant la preuve d’optimalité. En cas de problème avec l’interface, la commande `solve` reproduit le calcul et affiche la comparaison. Les résultats préenregistrés figurent dans le [support de soutenance](slides/Factory_Balancer_Presentation_Avec_Notes.pptx) et la [trame de présentation](docs/presentation.md).

## Licences et références

La [licence MIT du dépôt du cours](../LICENSE) est celle proposée pour la remise du code et des scénarios synthétiques. Le projet Factory Balancer d’origine ne comporte pas de licence explicite. Les deux auteurs doivent donc valider ce choix avant publication. [Provenance des données](data/README.md)

- Google OR-Tools, solveur CP-SAT, documentation de référence.
- R. K. Ahuja, T. L. Magnanti et J. B. Orlin, *Network Flows: Theory, Algorithms, and Applications*, 1993.
- *Factorio*, inspiration pour la structure des chaînes de production. [Explication pas à pas](docs/explication-simple.md)
