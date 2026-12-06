"""Moissonneurs : un module par source (CONTRATS.md §2, « Interface d'un moissonneur »).

Chaque module <source>.py expose :
    harvest(films) -> list[dict]
        films : lignes de data/sample/films.csv (csv.DictReader) ;
        retour : affirmations construites avec claims.claim(), donc déjà validées.
        Wikidata accepte en plus as_of=None (état de la source à une date passée).
    python -m provenance.harvest.<source>
        écrit data/raw/claims/<source>.jsonl avec claims.write_jsonl().

Réponses brutes en cache dans data/raw/<source>/ (jamais commitées) : relancer sans réseau doit marcher.
Tests : tests/test_<source>.py, sur de petites réponses d'API enregistrées dans tests/fixtures/<source>/.
"""
