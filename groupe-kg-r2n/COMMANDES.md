# Commandes

Toutes les commandes se lancent depuis le dossier `groupe-kg-r2n/`, avec l'environnement Python activé.

## 1. Installer (une seule fois)

```bash
sudo apt install python3-venv          # Debian et Ubuntu seulement, si « venv » manque
python3 -m venv .venv
. .venv/bin/activate                   # Windows : .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
```

À chaque nouveau terminal, il suffit de refaire `. .venv/bin/activate`.

**Clé OMDb (facultative).** Elle sert seulement à moissonner OMDb. Faire `cp .env.example .env`, puis écrire la clé dans `.env` après `OMDB_API_KEY=`. Ce fichier n'est jamais commité. Une clé gratuite se demande sur [omdbapi.com](https://www.omdbapi.com/apikey.aspx).

## 2. Voir le projet fonctionner, sans réseau ni clé

```bash
python -m provenance --demo
```

Ouvrir ensuite `outputs/demo/graphe.html` dans un navigateur. La démo utilise les vraies données de 16 films et prend quelques secondes.

Les quatre questions, posées au graphe de la démo :

```bash
python -m provenance.queries qui_affirme    --graph outputs/demo/graphe.ttl --film tt15398776 --property oscarsWon
python -m provenance.queries mono_source    --graph outputs/demo/graphe.ttl
python -m provenance.queries contradictions --graph outputs/demo/graphe.ttl
python -m provenance.queries changements    --graph outputs/demo/graphe.ttl
```

## 3. Lancer le projet complet (201 films)

```bash
python -m provenance             # avec réseau : interroge les sources, puis fait tout le reste
python -m provenance --offline   # sans réseau : repart des affirmations déjà moissonnées
```

La première fois, compter plusieurs minutes, car Wikimedia limite le nombre de requêtes. Ensuite, tout est lu dans le cache, en quelques secondes. Une source en panne n'arrête pas le pipeline : elle est signalée à la fin.

| Résultat | Contenu |
|---|---|
| `data/raw/claims/*.jsonl` | les affirmations de chaque source |
| `data/raw/graphe.ttl` | le graphe : ce que disent les sources |
| `data/raw/resolved.csv` | la valeur choisie par chaque stratégie |
| `data/raw/graphe_final.ttl` | le même graphe, plus les valeurs retenues |
| `outputs/graphe.html` | la page de visualisation |

Sans l'option `--graph`, les questions portent sur ce graphe complet :

```bash
python -m provenance.queries contradictions
python -m provenance.queries contradictions --property oscarsWon
python -m provenance.queries qui_affirme --film tt6751668
```

`--film` attend un identifiant IMDb : ils sont dans `data/sample/films.csv`. `--property` accepte `runtime`, `releaseYear`, `oscarsWon`, `director` ou `award`.

## 4. Ajouter un état passé de Wikidata

À faire une fois pour que la question `changements` ait des réponses sur les 201 films. Compter environ 20 minutes.

```bash
python -m provenance.harvest.wikidata --as-of 2024-01-01
python -m provenance --offline
```

## 5. Lancer une étape à la main

| Étape | Commande |
|---|---|
| Moissonner Wikidata | `python -m provenance.harvest.wikidata` |
| Moissonner Wikipédia | `python -m provenance.harvest.wikipedia` (`--refresh` pour tout retélécharger) |
| Moissonner OMDb | `python -m provenance.harvest.omdb` |
| Construire le graphe | `python -m provenance.build` |
| Résoudre les contradictions | `python -m provenance.resolve` |
| Construire le graphe final | `python -m provenance.build --resolved data/raw/resolved.csv` |
| Vérifier le graphe | `python -m provenance.verify data/raw/graphe.ttl data/raw/claims/*.jsonl` |
| Vérifier le graphe final | `python -m provenance.verify data/raw/graphe_final.ttl data/raw/claims/*.jsonl --resolved data/raw/resolved.csv` |
| Créer la page de visualisation | `python -m provenance.viz data/raw/graphe_final.ttl -o outputs/graphe.html` |

## 6. Évaluer

```bash
python -m provenance.evaluate sheet                          # crée la feuille d'annotation
python -m provenance.evaluate agree feuille_a.csv feuille_b.csv   # accord des annotateurs, crée gold.csv
python -m provenance.evaluate score                          # exactitude de chaque stratégie
python -m provenance.encodings --rdfstar data/raw/graphe.ttl      # compare RDF-star, réification et graphes nommés
```

`score` a besoin de `data/sample/gold.csv`, créé par `agree` une fois les deux feuilles remplies.

**Notebook :** ouvrir `notebooks/analyse.ipynb` dans VS Code et choisir le noyau Python de `.venv`.

## 7. Tester

```bash
pytest                          # tous les tests, sans réseau
pytest tests/test_queries.py    # un seul fichier
```

## 8. Entretenir les données

| Besoin | Commande |
|---|---|
| Rafraîchir Wikidata | supprimer `data/raw/wikidata/`, puis relancer la moisson |
| Mettre à jour le jeu de démo depuis `data/raw/claims/` | `python -m provenance.demo` |
| Régénérer la liste des films | `python -m provenance.harvest.films` (c'est un contrat : PR approuvée par les trois membres) |

## En cas de problème

| Message | Solution |
|---|---|
| `No module named provenance` | activer l'environnement (`. .venv/bin/activate`), puis `pip install -e .` |
| `Wikimedia demande de ralentir` | rien à faire, le programme attend puis reprend |
| `omdb en panne … pas de clé` | renseigner la clé dans `.env`, ou continuer sans OMDb |
| `graphe introuvable` | lancer `python -m provenance --offline`, ou ajouter `--graph outputs/demo/graphe.ttl` |
| `resolved.csv est périmé ?` | relancer `python -m provenance.resolve` |
