"""Provenance multi-sources avec RDF-star (projet E2, groupe-kg-r2n).

Lire d'abord ../../AGENTS.md puis ../../CONTRATS.md. Carte du package :

    claims.py            contrat C1 : format des affirmations          existe   (tous, PR à 3)
    harvest/films.py     périmètre : écrit data/sample/films.csv        existe   (lot A, Nicolas)
    harvest/wikidata.py  moissonneur Wikidata                          existe   (lot A, Nicolas)
    harvest/omdb.py      moissonneur OMDb                              existe   (lot B, Rémi)
    harvest/wikipedia.py moissonneur Wikipédia (anglais)               existe   (lot C, Nassim)
    build.py             affirmations -> graphe RDF-star               existe   (lot A)
    queries/*.rq         requêtes SPARQL-star                          existe   (lot A)
    __main__.py          commande unique du pipeline                   existe   (lot A)
    demo.py              jeu de démonstration, data/sample/demo/        existe   (lot A)
    resolve.py           règle de confiance, stratégies -> resolved.csv existe (lot B)
    evaluate.py          feuille d'annotation, accord, exactitude      existe   (lot B)
    encodings.py         RDF-star vs réification vs graphes nommés      existe   (lot B)
    verify.py            vérificateur indépendant, Python pur          existe   (lot C)
    viz.py               visualisation du graphe annoté                existe   (lot C)

Flux : harvest/* -> data/raw/claims/<source>.jsonl -> build -> graphe -> queries / resolve / verify.
"""
