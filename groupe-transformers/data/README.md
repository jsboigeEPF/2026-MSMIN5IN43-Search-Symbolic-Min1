# Données

Toutes les grilles sont **synthétiques**, produites par notre générateur
(`rushhour/generateur.py`). Aucune donnée téléchargée, aucune grille du jeu
commercial (protégées par le droit d'auteur).

`instances.json` est reproductible à l'identique :

```bash
python -m rushhour.generateur --par-niveau 6 --tailles 6 7 --composantes 5 --iterations 120
```

(graine par défaut `2026`). Chaque instance contient :

| champ | sens |
|---|---|
| `nom` | `taille-niveau-numéro` |
| `texte` | la grille, N*N caractères lus ligne par ligne (`.` vide, `A` voiture rouge, lettres = véhicules, `x` mur) |
| `longueur_optimale` | nombre de coups de la meilleure solution, **calculé exactement** par BFS sur toute la composante |
| `methode` | `recherche locale` ou `marche` (marche aléatoire, pour comparaison) |
| `graine` | graine aléatoire qui a produit la grille |

Niveaux : facile ≤ 8 coups, moyen ≤ 16, difficile ≤ 28, très difficile au-delà.
