# Tester des validateurs avec SMT Strings et expressions régulières

## Groupe

**Groupe : G01**

| Membre | Contribution principale |
|---|---|
| LIU Yao | Spécifications SMT et génération automatique des données |
| CHENG Zihao | Implémentation des validateurs Python et tests différentiels |
| ZHAO Ruofan | Intégration, analyse et évaluation expérimentale |

## Sujet

- **Identifiant du catalogue :** D3
- **Axe :** D — Logique SAT/SMT
- **Difficulté :** 3/5
- **Technologies principales :** Python, Z3 Strings, expressions régulières (`re`), pytest et Matplotlib.

## 1. Problématique

Les validateurs de chaînes de caractères sont largement utilisés dans les applications informatiques pour vérifier des données telles que les adresses e-mail, les identifiants, les plaques d'immatriculation ou les numéros respectant un format particulier.

Cependant, les expressions régulières et les fonctions de validation écrites manuellement peuvent contenir des erreurs. Certains formats valides peuvent être rejetés, tandis que des formats invalides peuvent être acceptés.

L'objectif de ce projet est d'utiliser la logique SMT sur les chaînes de caractères, notamment avec Z3, pour spécifier formellement les contraintes de validation et générer automatiquement des exemples valides et invalides.

Ces exemples seront ensuite utilisés pour tester des validateurs réels développés en Python et identifier d'éventuelles divergences entre les spécifications théoriques et les implémentations.

### Exemple de divergence

Considérons un identifiant soumis aux contraintes suivantes :

- Longueur comprise entre 6 et 10 caractères.
- Premier caractère obligatoirement alphabétique.
- Utilisation exclusive de lettres et de chiffres.

| Entrée | Résultat attendu | Résultat du validateur |
|---|---|---|
| `ABC123` | Valide | Accepté |
| `123ABC` | Invalide | Rejeté |
| `AB@123` | Invalide | Accepté (exemple de bug) |

Dans ce dernier cas, le validateur accepte une chaîne qui ne respecte pas la spécification formelle. Ce type de divergence constitue l'un des principaux problèmes étudiés dans ce projet.

## 2. Objectifs

Le projet vise à :

- Définir au moins quatre spécifications de validation à l'aide de Z3 Strings.
- Utiliser des contraintes de longueur, de contenu et des expressions régulières.
- Générer automatiquement des chaînes satisfaisant ou violant les spécifications.
- Tester des validateurs réels avec les données générées.
- Comparer les résultats attendus et les résultats obtenus.
- Identifier les faux positifs et les faux négatifs.
- Mesurer les performances et la couverture des tests.
- Étudier les limites pratiques de la théorie des chaînes de caractères dans Z3, notamment les temps de résolution et les résultats `unknown`.

### Types de divergences étudiés

| Type | Spécification SMT | Validateur Python | Interprétation |
|---|---|---|---|
| Faux positif (False Positive) | Invalide | Accepté | Une entrée invalide est acceptée à tort. |
| Faux négatif (False Negative) | Valide | Rejeté | Une entrée valide est rejetée à tort. |
| Vrai positif (True Positive) | Valide | Accepté | Une entrée valide est correctement acceptée. |
| Vrai négatif (True Negative) | Invalide | Rejeté | Une entrée invalide est correctement rejetée. |

## 3. MVP (Minimum Viable Product)

La première version fonctionnelle du projet permet de :

1. Définir quatre formats de chaînes à valider.
2. Décrire leurs contraintes à l'aide de Z3.
3. Générer automatiquement des exemples valides et invalides.
4. Exécuter les validateurs Python sur les exemples générés.
5. Comparer automatiquement les résultats SMT et Python.
6. Identifier et compter les divergences.
7. Afficher un résumé des tests et des résultats expérimentaux.

Les formats étudiés sont :

- Adresses e-mail.
- Identifiants.
- Plaques d'immatriculation françaises.
- Numéros de sécurité sociale synthétiques, uniquement pour l'étude de leur format.

Aucune donnée personnelle réelle n'est utilisée.

## 4. Architecture

Le projet est organisé autour de quatre composants principaux.

### 4.1. Spécifications SMT

Chaque format est décrit à l'aide de contraintes sur les chaînes de caractères dans Z3.

Les contraintes portent notamment sur :

- La longueur minimale et maximale.
- Les caractères autorisés.
- La présence de certains caractères ou sous-chaînes.
- La structure générale du format.
- Les expressions régulières compatibles avec les fonctionnalités de Z3.

### 4.2. Génération automatique

À partir des spécifications, Z3 est utilisé pour rechercher des chaînes satisfaisant ou violant certaines contraintes.

La génération des exemples invalides s'appuie notamment sur une mutation ciblée des chaînes valides :

- Modification de la longueur.
- Introduction de caractères interdits.
- Suppression d'un caractère obligatoire.
- Modification de la structure attendue.

Chaque exemple généré est associé à son format et à son résultat attendu.

### 4.3. Validateurs Python et tests différentiels

Des validateurs indépendants sont implémentés en Python, principalement à l'aide du module `re`.

Un harness de test automatisé exécute ces validateurs sur les données générées.

Les résultats sont comparés aux attentes définies par les spécifications SMT afin d'identifier :

- Les faux positifs.
- Les faux négatifs.
- Les cas correctement acceptés.
- Les cas correctement rejetés.

### 4.4. Analyse des résultats

Les résultats sont regroupés afin de mesurer le comportement des validateurs.

L'analyse porte notamment sur :

- Le nombre total de chaînes générées.
- Le nombre de cas valides et invalides.
- Le nombre de faux positifs et de faux négatifs.
- Le taux de divergence.
- Les temps de génération, de résolution et d'évaluation.
- Les limites et difficultés rencontrées lors de l'utilisation de Z3 Strings.

### 4.5. Architecture globale

Le processus général du projet suit le flux suivant :

```text
        Spécifications SMT (Z3)
                  |
                  v
        Génération automatique
           de chaînes de test
                  |
           +------+------+
           |             |
           v             v
     Résultat attendu   Chaînes générées
        par SMT              |
                             v
                    Validateurs Python
                             |
                             v
                     Tests différentiels
                             |
                             v
                     Analyse des résultats
                             |
                             v
                   Rapports et visualisations
```

### 4.6. Format des données échangées

Afin de faciliter l'intégration des différents composants, les données de test utilisent un format commun JSON.

Exemple :

```json
{
  "format": "identifier",
  "input": "ABC123",
  "expected": true,
  "violated_constraint": null
}
```

Exemple de chaîne invalide :

```json
{
  "format": "identifier",
  "input": "AB@123",
  "expected": false,
  "violated_constraint": "invalid_character"
}
```

Chaque composant respecte cette structure commune afin de permettre une communication cohérente entre le générateur, les validateurs et le module d'analyse.

## 5. Installation

### 5.1. Prérequis

- Python 3.10 ou version supérieure.
- Git.
- pip.
- Visual Studio Code (recommandé).

### 5.2. Cloner le dépôt

```bash
git clone https://github.com/liuyao0010-debug/2026-MSMIN5IN43-Search-Symbolic-Min1.git

cd 2026-MSMIN5IN43-Search-Symbolic-Min1/groupe-g01
```

### 5.3. Créer un environnement virtuel

**Sous Windows (PowerShell) :**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Sous Linux ou macOS :**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 5.4. Installer les dépendances

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Les principales dépendances utilisées sont :

- `z3-solver` : résolution des contraintes SMT sur les chaînes.
- `pytest` : exécution des tests automatisés.
- `matplotlib` : visualisation des résultats expérimentaux.

Le fichier `requirements.txt` contient les versions des dépendances du projet.

## 6. Utilisation

### 6.1. Exécution complète du pipeline

Le point d'entrée principal est :

```bash
python src/main.py
```

Cette commande exécute automatiquement l'ensemble du processus :

1. Génération des chaînes de test avec Z3.
2. Exportation des données au format JSON.
3. Exécution des validateurs Python.
4. Comparaison des résultats SMT et Python.
5. Calcul des métriques expérimentales.
6. Mesure des temps d'exécution.
7. Génération des rapports CSV et JSON.
8. Création des graphiques expérimentaux.

### 6.2. Modifier le nombre de cas générés

Par défaut, le programme génère 10 cas valides par format.

Pour augmenter ce nombre à 50 :

```bash
python src/main.py --count-per-format 50
```

Le nombre de cas invalides dépend également des mutations ciblées appliquées pendant la génération.

### 6.3. Exécuter sans graphiques

Pour désactiver la génération des graphiques :

```bash
python src/main.py --no-plots
```

### 6.4. Génération des données uniquement

Pour générer directement le jeu de données des quatre formats :

```bash
python -m src.generators.export_all_formats
```

Le fichier est écrit dans :

```text
results/all_formats_dataset.json
```

### 6.5. Exécuter les tests différentiels séparément

```python
from pathlib import Path
from src.differential_test import run_differential_tests

report = run_differential_tests(
    Path("results/all_formats_dataset.json")
)

print(report["summary"])
```

Les cas `unknown`, mal formés et les formats sans validateur sont comptabilisés séparément et exclus du taux de divergence.

### 6.6. Fichiers générés

Le pipeline produit automatiquement les fichiers suivants dans le dossier `results/` :

| Fichier | Description |
|---|---|
| `all_formats_dataset.json` | Jeu de données généré par Z3. |
| `experiment_report.json` | Rapport global des métriques et des performances. |
| `test_results.csv` | Résultats détaillés des tests différentiels. |
| `divergences.csv` | Cas présentant une divergence. |
| `outcomes_by_format.png` | Comparaison des résultats par format. |
| `divergence_rate_by_format.png` | Comparaison des taux de divergence par format. |

## 7. Tests

Les tests automatisés sont développés avec `pytest`.

Pour exécuter l'ensemble des tests :

```bash
python -m pytest
```

Pour afficher les détails de chaque test :

```bash
python -m pytest -v
```

Les tests couvrent notamment :

- La cohérence des spécifications SMT.
- La génération de chaînes valides et invalides.
- Le comportement des validateurs Python.
- La comparaison entre les résultats attendus et obtenus.
- Les cas limites et les divergences potentielles.
- L'intégration des différents composants.
- Le calcul des métriques expérimentales.
- La génération des rapports.

Chaque module dispose de tests adaptés à ses responsabilités.

## 8. Résultats et évaluation

### 8.1. Résultats des tests différentiels

Une première expérience a été réalisée sur un jeu de données de 49 cas répartis entre quatre formats : e-mail, identifiant, plaque d'immatriculation et numéro de sécurité sociale synthétique.

Les résultats globaux obtenus sont les suivants :

| Métrique | Résultat |
|---|---:|
| Nombre total de cas | 49 |
| Cas comparables | 49 |
| True Positive | 40 |
| True Negative | 9 |
| False Positive | 0 |
| False Negative | 0 |
| Unknown | 0 |
| Unknown Format | 0 |
| Malformed | 0 |
| Nombre de divergences | 0 |
| Taux de divergence | 0 % |

Aucune divergence n'a été détectée entre les résultats attendus par les spécifications SMT et les résultats obtenus par les validateurs Python sur ce jeu de données.

### 8.2. Comparaison par format

Les quatre formats présentent un taux de divergence de 0 % dans cette expérience.

Cela signifie que, pour les exemples testés, les validateurs Python ont donné les mêmes décisions que les spécifications SMT.

Le graphique `divergence_rate_by_format.png` présente les taux de divergence des quatre formats.

Le graphique `outcomes_by_format.png` permet de comparer les nombres de vrais positifs, vrais négatifs, faux positifs et faux négatifs.

Les résultats détaillés sont disponibles dans le fichier `results/test_results.csv`.

### 8.3. Analyse des performances

Lors d'une exécution de référence, les temps mesurés étaient les suivants :

| Étape | Temps |
|---|---:|
| Génération et exportation | 0.221371 s |
| Évaluation différentielle | 0.000557 s |
| Vérifications `Solver.check()` | 0.191521 s |
| Temps total | 0.221928 s |

Les appels au solveur Z3 représentent une partie importante du temps de génération.

Le temps d'évaluation différentielle est très faible par rapport au temps de génération.

Le temps de résolution Z3 est inclus dans le temps de génération et ne doit donc pas être additionné une deuxième fois au temps total.

Ces mesures correspondent à une exécution particulière et peuvent varier selon la machine et le nombre de cas générés.

### 8.4. Interprétation des résultats

Les résultats montrent que les spécifications SMT et les validateurs Python sont cohérents sur le jeu de données testé.

L'absence de faux positifs et de faux négatifs indique qu'aucune erreur de validation n'a été détectée pendant cette expérience.

Cependant, un taux de divergence de 0 % ne garantit pas que les validateurs sont exempts de bugs.

La qualité des résultats dépend notamment de la précision des spécifications SMT, de la diversité des exemples générés et de la couverture des cas limites.

### 8.5. Limites expérimentales

Ces résultats doivent être interprétés avec prudence :

- Le jeu de données initial contient seulement 49 cas.
- Les exemples invalides sont principalement obtenus par mutations ciblées.
- Les quatre formats représentent des sous-ensembles simplifiés des formats réels.
- Le format e-mail ne couvre pas toutes les règles de la RFC 5322.
- Le numéro de sécurité sociale est synthétique et ne comporte pas de vérification de clé.
- Un taux de divergence nul ne garantit pas l'absence de bugs dans les validateurs.
- Les résultats dépendent de la qualité des spécifications SMT.

Des expériences supplémentaires avec davantage de cas permettraient d'améliorer la diversité des tests et la confiance dans les résultats.

### 8.6. Reproductibilité

Les expériences peuvent être reproduites en exécutant :

```bash
python src/main.py
```

Pour augmenter le nombre de cas valides générés par format :

```bash
python src/main.py --count-per-format 50
```

Les rapports et les graphiques sont automatiquement mis à jour dans le dossier `results/`.

### 8.7. Comparaison avec une approche simple

Afin d'évaluer l'intérêt de l'approche SMT, nous pouvons la comparer à une approche classique basée sur des expressions régulières et des cas de test définis manuellement.

| Critère | Approche classique | Approche SMT |
|---|---|---|
| Définition des règles | Expressions régulières | Contraintes formelles |
| Génération des tests | Cas écrits manuellement | Génération automatique avec Z3 |
| Cas invalides | Définis manuellement | Génération par mutations ciblées |
| Détection des divergences | Exécution des tests | Tests différentiels |
| Avantage principal | Simplicité et rapidité | Génération systématique sous contraintes |
| Limite principale | Dépend de la qualité des cas définis | Temps de résolution et complexité des contraintes |

L'approche SMT permet de formaliser les propriétés attendues et de générer des exemples de test de manière plus systématique. L'approche classique reste cependant plus simple à mettre en œuvre pour des formats peu complexes.

## 9. Limites et plan B

### 9.1. Limites

L'utilisation de Z3 Strings présente plusieurs difficultés :

- Certaines expressions régulières ne sont pas directement compatibles entre Z3 et Python.
- La théorie des chaînes de caractères peut entraîner des temps de résolution importants pour certaines contraintes.
- Certaines requêtes peuvent retourner `unknown` lorsque le solveur ne parvient pas à déterminer une réponse.
- Les contraintes SMT doivent représenter correctement les formats étudiés pour que les résultats soient pertinents.
- Les différences de sémantique entre les expressions régulières de Z3 et Python peuvent produire des divergences qui ne correspondent pas nécessairement à des bugs des validateurs.

Il est donc nécessaire de définir un sous-ensemble commun d'expressions régulières et de distinguer les limites du solveur des erreurs présentes dans les validateurs testés.

### 9.2. Plan B

Si certaines contraintes sont trop complexes à résoudre :

- Simplifier les spécifications tout en conservant les propriétés essentielles.
- Réduire la complexité des expressions régulières.
- Utiliser des contraintes de longueur et de contenu plus simples.
- Limiter les expériences à des formats représentatifs.
- Documenter les cas non résolus et leurs causes.
- Utiliser des mutations ciblées pour compléter les jeux de tests lorsque certaines générations SMT sont difficiles à obtenir.

## 10. Répartition du travail

Le projet est réparti entre trois membres, chacun étant responsable d'un composant technique principal.

### Yao — Spécifications SMT et génération automatique

- Définir les spécifications formelles des quatre formats étudiés avec Z3 Strings.
- Implémenter les contraintes de longueur, de caractères autorisés et de structure.
- Utiliser les expressions régulières compatibles avec Z3.
- Développer un générateur automatique de chaînes valides et invalides.
- Implémenter une génération par mutation ciblée pour produire des cas invalides.
- Vérifier la cohérence des spécifications avec des tests unitaires.
- Documenter les contraintes SMT et les limites rencontrées.

**Livrables :** spécifications SMT, générateur automatique, jeux de données de test et résultats attendus.

### Zihao — Validateurs Python et tests différentiels

- Développer les quatre validateurs indépendants en Python, principalement à l'aide du module `re`.
- Implémenter le harness de test automatisé.
- Exécuter les validateurs sur les chaînes générées.
- Comparer les résultats obtenus avec les résultats attendus des spécifications SMT.
- Identifier les faux positifs et les faux négatifs.
- Reproduire, analyser et documenter les divergences détectées.
- Développer les tests unitaires des validateurs et du harness.

**Livrables :** validateurs Python, harness de test, module de comparaison et documentation des divergences.

### Ruofan — Intégration, expérimentation et analyse

- Définir les interfaces communes entre les différents composants.
- Intégrer les spécifications SMT, le générateur et les validateurs.
- Développer le point d'entrée principal et le processus global d'exécution.
- Définir et calculer les métriques expérimentales.
- Mesurer les temps de génération, de résolution et d'évaluation.
- Produire des rapports JSON et CSV ainsi que des visualisations.
- Étudier les limites pratiques de Z3 Strings, notamment les résultats `unknown`, la complexité et les temps de résolution.
- Analyser les résultats des différentes expériences.
- Rédiger la synthèse des résultats expérimentaux.

**Livrables réalisés :**

- `src/main.py` : point d'entrée du pipeline expérimental.
- `src/experiment.py` : calcul des métriques et analyse expérimentale.
- `tests/test_experiment.py` : tests du module expérimental.
- `results/experiment_report.json` : rapport des métriques et des performances.
- `results/test_results.csv` : résultats détaillés des tests.
- `results/divergences.csv` : enregistrement des divergences.
- `results/outcomes_by_format.png` : visualisation des résultats.
- `results/divergence_rate_by_format.png` : visualisation des taux de divergence.

### Collaboration

Les trois membres participent aux tests d'intégration, aux revues de code, à la validation des résultats expérimentaux et à la préparation de la soutenance.

Les interfaces entre les composants et le format des données échangées sont définis afin de faciliter l'intégration.

Les contributions individuelles sont suivies à travers les commits Git et les Pull Requests.

## 11. Licence et références

### Références

- Dépôt pédagogique du cours CoursIA.
- Notebook Z3 — Strings et Regex avec Python.
- Notebook Z3 — Tactics.
- Czerwinski et al., *Strings in SMT* (2021).
- [Documentation officielle de Z3](https://microsoft.github.io/z3guide/).

### Licence

Le projet est réalisé dans le cadre du cours MSMIN5IN43 — Intelligence Artificielle II à l'EPF.

Les conditions de réutilisation du code sont précisées en fonction de la licence applicable au dépôt pédagogique principal.
