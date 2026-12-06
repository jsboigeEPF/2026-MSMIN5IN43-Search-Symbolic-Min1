# Rush Hour et blocs glissants : heuristiques admissibles et bases de motifs

## Groupe

| Membre | Contribution principale |
|---|---|
| @nathan138 | À compléter |
| @neyhala | À compléter |
| @Marko075 | À compléter |

## Sujet

- **Identifiant du catalogue :** A1 — Blocs glissants et Rush Hour : heuristiques admissibles et bases de motifs (difficulté 3/5)
- **Problématique :** quelles heuristiques admissibles réduisent le plus l'effort de recherche d'A* (nœuds explorés, temps) sur des puzzles Rush Hour et de blocs glissants, et à quel coût (mémoire, précalcul) ?
- **MVP :**
  - moteur Rush Hour (représentation de la grille, génération des coups) et générateur d'instances de taille paramétrable ;
  - A* avec au moins trois heuristiques admissibles, dont une base de motifs (pattern database) ;
  - baseline non informée (BFS ou A* avec h = 0) ;
  - vérificateur indépendant qui rejoue la solution coup par coup et contrôle sa validité ;
  - courbes nœuds explorés / temps selon la difficulté des instances ;
  - mode anytime (IDA*, LDS) sur les instances les plus dures.

## Architecture

Décrivez les composants, les flux de données, les modèles et services externes. Ajoutez un schéma si utile.

## Installation

```bash
# Commandes reproductibles à compléter
```

Figez les versions dans un fichier de dépendances ou un lockfile adapté à votre écosystème. Copiez `.env.example` vers `.env`, puis renseignez localement les valeurs. Ne commitez jamais `.env`.

## Utilisation

```bash
# Commande de lancement à compléter
```

## Tests

```bash
# Commande de test non interactive à compléter
```

Indiquez les résultats obtenus et les cas d'échec couverts.

## Résultats et évaluation

Présentez la baseline, le protocole, les métriques, les résultats et leur interprétation. Ne sélectionnez pas uniquement les exemples favorables.

## Limites et plan B

Documentez les limites connues, le coût, les dépendances externes et le mode de démonstration de secours.

## Répartition du travail

Expliquez la contribution de chaque membre et le mode de collaboration.

## Licence et références

Listez les licences du code, des modèles et des données, puis les ressources utilisées.
