# Provenance multi-sources avec RDF-star

## Groupe

| Membre | Contribution principale |
|---|---|
| @remiLesanne | Lot B : moissonneur OMDb, règle de confiance et résolution, évaluation, notebook |
| @nassimJaz | Lot C : moissonneur Wikipédia, vérificateur indépendant, tests hors ligne, visualisation |
| @nicodanq | Lot A : moissonneur Wikidata et périmètre, graphe RDF-star, requêtes SPARQL-star, historique |

## Sujet

- **Identifiant du catalogue :** E2 — Traçabilité et provenance : RDF-star sur un graphe de connaissances
- **Feuille de route :** voir [FEUILLE-DE-ROUTE.md](FEUILLE-DE-ROUTE.md)
- **Problématique :** quand on fusionne plusieurs sources publiques (Wikidata, Wikipédia, OMDb) sur les films nommés à l'Oscar du meilleur film, comment garder pour chaque fait qui l'affirme, quand et avec quelle confiance, et s'en servir pour détecter et trancher les contradictions mieux qu'un vote majoritaire ?
- **MVP :** 2 sources (Wikidata et OMDb), environ 50 films, une source, une date et une confiance sur chaque affirmation (RDF-star), les requêtes « une seule source » et « contradictions », une règle de résolution, un vérificateur qui passe et `pytest` vert sans réseau.
- **Contrats entre les modules :** [CONTRATS.md](CONTRATS.md)

## Architecture

Décrivez les composants, les flux de données, les modèles et services externes. Ajoutez un schéma si utile.

## Installation

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt && pip install -e .
cp .env.example .env   # puis renseigner OMDB_API_KEY
```

Figez les versions dans un fichier de dépendances ou un lockfile adapté à votre écosystème. Copiez `.env.example` vers `.env`, puis renseignez localement les valeurs. Ne commitez jamais `.env`.

## Utilisation

```bash
# Commande de lancement à compléter
```

## Tests

```bash
pytest
```

Les tests tournent sans réseau. `tests/test_contrats.py` vérifie que le jeu d'exemple respecte les contrats (CONTRATS.md §6).

Indiquez les résultats obtenus et les cas d'échec couverts.

## Résultats et évaluation

Présentez la baseline, le protocole, les métriques, les résultats et leur interprétation. Ne sélectionnez pas uniquement les exemples favorables.

## Limites et plan B

Documentez les limites connues, le coût, les dépendances externes et le mode de démonstration de secours.

## Répartition du travail

Trois lots autonomes, un par membre, reliés par des contrats figés (format des affirmations, périmètre, jeu d'exemple, règle de résolution) : voir [FEUILLE-DE-ROUTE.md §9](FEUILLE-DE-ROUTE.md) et [CONTRATS.md](CONTRATS.md). Chaque tâche fait l'objet d'une branche et d'une PR vers `groupe-kg-r2n`, relue par un autre membre.

## Licence et références

Listez les licences du code, des modèles et des données, puis les ressources utilisées.

## Usage d'un assistant de code

Une partie du code et de la documentation de ce dossier a été produite avec l'aide d'un assistant de code (Claude Code), notamment le cadrage initial (`FEUILLE-DE-ROUTE.md`). Tout ce qui est commité a été relu par le groupe.

Consignes pour les agents : [AGENTS.md](AGENTS.md), lu directement par Codex et Cursor. Avec Claude Code, créez localement `CLAUDE.md` contenant la ligne `@AGENTS.md` : la racine du dépôt ignore tous les `CLAUDE.md`, ce fichier ne sera donc pas commité.
