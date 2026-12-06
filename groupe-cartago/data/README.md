# Données

**Aucun jeu de données n'est commité.** Les instances sont soit générées (graines fixées,
`src/cartago/generators.py`), soit téléchargées par `python -m cartago.fetch_dimacs`
dans `data/raw/` (ignoré par git).

## Instances DIMACS de coloration

- Source : page « Graph Coloring Instances » de Michael Trick,
  <https://mat.tepper.cmu.edu/COLOR/instances.html> (fichiers `.col` au format DIMACS).
- Licence : la page n'indique pas de licence de redistribution ; par prudence les fichiers
  ne sont **pas** recopiés dans ce dépôt, seul le script de téléchargement l'est.
- Les nombres chromatiques « connus » cités dans le projet proviennent de cette même page
  (colonne « optimal coloring ») et servent de vérité terrain pour le benchmark.
