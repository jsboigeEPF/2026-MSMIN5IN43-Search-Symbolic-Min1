# G1 — Décodage contraint : forcer un LLM à produire des sorties valides

## Groupe

| Membre | Contribution principale |
|---|---|
| Yasmine Nehad | Architecture du pipeline de génération, validateurs symboliques (`jsonschema`, `Lark`, `Z3`)|
| Adam Benlaharche | benchmark OpenRouter, tests unitaires |
| Solène Martinez | interface Streamlit |

## Sujet

- **Identifiant du catalogue :** G1 — Décodage contraint : forcer un LLM à produire des sorties valides (`2026-MSMIN5IN43-Search-Symbolic-Min1`)
- **Problématique :** Les grands modèles de langage (LLM) génèrent du texte de façon probabiliste et produisent régulièrement des sorties syntaxiquement invalides ou non conformes aux règles métier (schémas stricts, grammaires formelles, contraintes logiques). Comment imposer des contraintes structurelles et symboliques à un LLM tout en mesurant l'impact sur la qualité sémantique, la latence et le coût en tokens ?
- **MVP :** Un pipeline modulaire comparant 4 degrés de contrainte (du prompt libre jusqu'à la vérification symbolique avec boucle de réparation) sur 3 tâches représentatives (extraction JSON, génération de requêtes mini-DSL, planification sous contraintes logiques Z3), accompagné d'un benchmark reproductible et d'une application interactive Streamlit.

## Architecture

Le projet repose sur une séparation nette entre la génération probabiliste (LLM), le formatage contraint et la validation symbolique déterministe :

```text
┌──────────────────────┐
│  Dataset / Prompt    │  (task1_json, task2_dsl, task3_z3)
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│  LLMClient           │  Backends : OpenRouter (défaut), Mock (plan B hors ligne)
└──────────┬───────────┘
           ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  Pipeline de contrainte (Niveaux 0 à 3)                                 │
│  • Niveau 0 — Prompt baseline : génération libre sans contrainte API    │
│  • Niveau 1 — Structured output : mode JSON natif côté API              │
│  • Niveau 2 — Formatage guidé : nettoyage et mise en forme stricte      │
│  • Niveau 3 — Validation & réparation : boucle corrective (max 2 essais)│
└──────────┬──────────────────────────────────────────────────────────────┘
           ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  Validateurs symboliques indépendants                                   │
│  • Tâche 1 (JSON) : validation de schéma via jsonschema                 │
│  • Tâche 2 (DSL)  : analyse syntaxique via grammaire Lark               │
│  • Tâche 3 (Z3)   : vérification de satisfaisabilité logique via Z3       │
└──────────┬──────────────────────────────────────────────────────────────┘
           ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  Évaluation & Interfaces                                                │
│  • Métriques : syntax_valid, constraint_valid, semantic_score, tokens   │
│  • Sorties   : results/benchmark_openrouter.json + UI Streamlit         │
└─────────────────────────────────────────────────────────────────────────┘
```

### Composants principaux

- `src/llm_client.py` : client unifié supportant OpenRouter et un mode `mock` local déterministe.
- `src/pipeline.py` : orchestration des 4 niveaux de contrainte, gestion des boucles de réparation et arrêt anticipé sur les instances logiquement infaisables (`UNSAT`).
- `src/validators/` : validateurs symboliques indépendants reposant sur `jsonschema`, `lark` et `z3-solver`.
- `src/benchmark.py` : exécution automatisée sur les 8 items de référence et sauvegarde des métriques au format JSON.
- `src/ui/app.py` : interface interactive Streamlit permettant la démonstration en direct (grille comparative 2×2), l'analyse visuelle des résultats et la consultation des spécifications.
- `slides/` : support de présentation pour la soutenance.

## Installation
> **Note :** Toutes les commandes ci-dessous s'exécutent depuis le dossier du groupe (`groupe-squadz`).

```bash
cd groupe-squadz
python -m pip install -r requirements.txt
```

Copiez `.env.example` vers `.env`, puis renseignez localement votre clé API (`OPENROUTER_API_KEY`). Ne commitez jamais `.env`.

```bash
cp .env.example .env
```

## Utilisation

### Lancer l'interface de démonstration (Streamlit)

```bash
python -m streamlit run src/ui/app.py
```

L'application propose trois onglets :
1. **Démo interactive** : exécution en direct sur un item du dataset ou un prompt libre, avec comparaison côte à côte des niveaux 0 à 3.
2. **Analyse du benchmark** : visualisation des taux de validité, scores sémantiques, tokens et latences à partir des résultats enregistrés.
3. **Architecture & spécifications** : présentation des 4 niveaux, des 3 tâches, des schémas JSON et de la grammaire Lark.

### Relancer le benchmark complet en ligne de commande

```bash
python -m src.benchmark.run_benchmark --backend openrouter --output results/benchmark_openrouter.json
```

## Tests

```bash
python -m pytest -v
```

### Résultats et cas d'échec couverts

- **Suite unitaire complète** : validation des schémas JSON, parsing de la grammaire mini-DSL, résolution des contraintes temporelles/de salles sous Z3, normalisation des sorties et boucle de réparation du pipeline.
- **Cas d'échec couverts** :
  - JSON mal formé, champs manquants ou types invalides (`estimated_hours`, `tags`, `priority`).
  - Requêtes mini-DSL contenant des opérateurs non autorisés ou une clause `ORDER BY` / `LIMIT` mal structurée.
  - Plannings Z3 présentant des chevauchements horaires dans une même salle, des violations de précédence ou une instance globalement insatisfaisable (`t3_02_unsat`).

## Résultats et évaluation

### Protocole et métriques

- **Configuration :** 8 items répartis sur 3 tâches (`task1_json` : 3 items, `task2_dsl` : 3 items, `task3_z3` : 2 items dont `t3_02_unsat`), évalués sur les 4 niveaux (`32` exécutions au total) via OpenRouter (`qwen/qwen3.8-flash`).
- **Métriques mesurées :** validité syntaxique (`syntax_valid`), respect des contraintes métier/logiques (`constraint_valid`), score sémantique par rapport à la référence (`semantic_score`), consommation totale de tokens (`total_tokens`) et latence (`latency_ms`).

### Synthèse des résultats (`results/benchmark_openrouter.json`)

| Tâche | Validité syntaxique | Contraintes respectées | Score sémantique moyen | Observation principale |
|---|---|---|---|---|
| `task1_json` (3 items) | 100 % | 100 % | 1.00 | Le modèle respecte le schéma sur l'ensemble des items et niveaux ; les niveaux 1–3 encadrent la structure. |
| `task2_dsl` (3 items) | 100 % | 100 % | 1.00 | La grammaire mini-DSL est respectée ; le niveau 2 élimine tout bruit textuel autour de la requête. |
| `task3_z3` (2 items) | 50 % (1/2) | 50 % (1/2) | 0.50 | `t3_01` (satisfaisable) réussit ; `t3_02_unsat` échoue logiquement à 0 % sur tous les niveaux. |
| **Global (32 runs)** | **87.5 %** | **87.5 %** | **0.88** | **~788 tokens moyens · ~6 441 ms de latence moyenne.** |

### Interprétation (incluant les cas d'échec)

1. **Pourquoi le taux global plafonne à 87.5 % :** L'instance `t3_02_unsat` demande de planifier 3 réunions de 2 h (soit 6 h au total) dans une seule salle sur une fenêtre de 3 h (9 h–12 h). Aucune solution valide n'existe mathématiquement. Le solveur Z3 rejette systématiquement la proposition, démontrant qu'un contrôle syntaxique seul ne suffit pas à détecter une contradiction logique.
2. **Coût de la boucle de réparation (Niveau 3) :** Sur `task3_z3`, les tentatives de réparation augmentent nettement le coût moyen (jusqu'à ~3 900 tokens et ~35 s de latence au niveau 3 contre ~1 700 tokens au niveau 0) lorsqu'un problème est infaisable.

## Limites et plan B

- **Limites connues :**
  - Les API cloud (OpenRouter) n'appliquent pas un masquage de logits token-par-token comme un moteur local (`outlines` / `llama.cpp`) ; le niveau 2 repose donc sur un formatage strict et une extraction déterministe côté client.
  - Sur des problèmes logiquement contradictoires (`UNSAT`), la boucle de réparation consomme des tokens supplémentaires avant de conclure à l'infaisabilité.
- **Dépendances externes et coût :** L'exécution en direct dépend de la disponibilité réseau et des quotas de l'API OpenRouter (coût faible sur `qwen/qwen3.8-flash`, environ ~31 000 tokens pour un benchmark complet de 32 exécutions).
- **Plan B pour la démonstration :**
  - L'onglet **Analyse du benchmark** charge directement les fichiers pré-calculés dans `results/benchmark_openrouter.json` sans aucun appel réseau.
  - Le sélecteur de backend de l'UI intègre un mode **`mock`** local permettant de simuler l'exécution complète des 4 niveaux hors ligne.

## Répartition du travail

- **Yasmine Nehad :** Conception de l'architecture du pipeline (`src/pipeline.py`, `src/llm_client.py`), implémentation des validateurs symboliques (`jsonschema`, `Lark`, `Z3`)
- **Adam Benlaharche :** Exécution et analyse du benchmark OpenRouter, écriture des tests `pytest`
- **Solene Martinez :** Développement de l'interface Streamlit (`src/ui/app.py`)

## Licence et références

- **Licence du code :** Projet académique réalisé dans le cadre du cours `2026-MSMIN5IN43-Search-Symbolic-Min1` (EPF École d'Ingénieurs) — usage éducatif / MIT.
- **Modèles et API :** Modèle `qwen/qwen3.8-flash` via [OpenRouter](https://openrouter.ai/) (soumis aux conditions d'utilisation du fournisseur).
- - **Aide au codage :** Des outils d'assistance au codage (IA) ont été utilisés ponctuellement pour accélérer l'écriture de tests, la mise au point et la structuration de la documentation, avec vérification humaine de l'ensemble du code et des résultats.