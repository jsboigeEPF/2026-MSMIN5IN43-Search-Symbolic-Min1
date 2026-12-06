"""Requêtes SPARQL-star sur le graphe des affirmations (lot A).

Chaque question est un fichier .rq autonome, utilisable dans n'importe quel moteur SPARQL 1.2 :
    qui_affirme      qui affirme quoi, quand, avec quelle confiance
    mono_source      les faits soutenus par une seule source
    contradictions   les propriétés à valeur unique qui ont plusieurs valeurs
    changements      ce qui a changé dans une source entre deux dates

En Python : run(load("data/raw/graphe.ttl"), "contradictions").
En ligne de commande : python -m provenance.queries contradictions (voir __main__.py).
"""
from pathlib import Path

from pyoxigraph import NamedNode, RdfFormat, Store, Variable

from provenance.claims import EX, film as film_iri

NAMES = ("qui_affirme", "mono_source", "contradictions", "changements")


def text(name):
    return Path(__file__).with_name(f"{name}.rq").read_text(encoding="utf-8")


def load(path):
    path = Path(path)
    rdf_format = RdfFormat.from_extension(path.suffix.lstrip("."))
    if rdf_format is None:
        raise ValueError(f"format de graphe inconnu : {path}")
    store = Store()
    store.load(path.read_bytes(), format=rdf_format)
    return store


def run(store, name, film=None, prop=None):
    """Réponses sous forme de dicts {variable: texte}. On peut fixer le film (tt…) et la propriété."""
    fixed = {}
    if film:
        fixed[Variable("film")] = NamedNode(film_iri(film))
    if prop:
        fixed[Variable("property")] = NamedNode(EX + prop)
    solutions = store.query(text(name), substitutions=fixed)
    names = [v.value for v in solutions.variables]
    return [{n: row[n].value for n in names} for row in solutions]
