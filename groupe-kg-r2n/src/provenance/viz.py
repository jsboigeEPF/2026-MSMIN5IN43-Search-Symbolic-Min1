"""Visualisation du graphe annoté (lot C) : une page HTML autonome, qui fonctionne sans réseau.

    python -m provenance.viz graphe.ttl -o outputs/graphe.html

Pour un film : ses valeurs au centre, reliées à droite aux sources qui les affirment. Le trait entre le
film et une valeur est plein si le fait est asserté (retenu), pointillé s'il est seulement réifié.

Dans un notebook : IPython.display.HTML(viz.iframe("graphe.ttl")).
"""
import argparse
import csv
import html
import json
from collections import defaultdict
from pathlib import Path

from pyoxigraph import RdfFormat, Triple, parse

from provenance.claims import EX, FILM, PROPERTIES, PROV, SOURCES

FILMS = Path(__file__).resolve().parents[2] / "data/sample/films.csv"
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
SOURCE_NAMES = {iri: iri.removeprefix(EX) for iri, _ in SOURCES.values()}


def value_label(prop, value):
    if prop == "award":
        return {"OscarBestPicture": "Oscar du meilleur film"}.get(value.removeprefix(EX), value)
    if prop == "director":
        return value.removeprefix(EX + "person_").replace("_", " ").title()
    return value + " min" if prop == "runtime" else value


def graph_data(graph_path, films_path=FILMS):
    """Contenu de la page : pour chaque film, ses faits, leur état et les affirmations qui les portent."""
    graph_path = Path(graph_path)
    rdf_format = RdfFormat.from_extension(graph_path.suffix.lstrip("."))
    if rdf_format is None:
        raise ValueError(f"format de graphe inconnu : {graph_path}")
    with open(films_path, encoding="utf-8", newline="") as f:
        titles = {row["imdb_id"]: row["title"] for row in csv.DictReader(f)}

    nodes, reified, asserted = defaultdict(dict), {}, set()
    for quad in parse(graph_path.read_bytes(), format=rdf_format):
        s, p, o = quad.subject, quad.predicate.value, quad.object
        if p == RDF + "reifies" and isinstance(o, Triple):
            reified[s] = o.subject.value.removeprefix(FILM), o.predicate.value.removeprefix(EX), o.object.value
        elif p.removeprefix(EX) in PROPERTIES:
            asserted.add((s.value.removeprefix(FILM), p.removeprefix(EX), o.value))
        elif hasattr(o, "value"):
            nodes[s][p] = o.value

    facts, latest = defaultdict(list), {}
    for fact in asserted:
        facts[fact] = []
    for node, (film, prop, value) in reified.items():
        a = nodes[node]
        source = SOURCE_NAMES.get(a.get(PROV + "wasDerivedFrom"), "Source inconnue")
        c = {"source": source, "as_of": a.get(PROV + "generatedAtTime", ""), "method": a.get(EX + "method", ""),
             "confidence": a.get(EX + "confidence", ""), "revision": a.get(EX + "sourceRevision", "")}
        facts[film, prop, value].append(c)
        latest[film, prop, source] = max(latest.get((film, prop, source), ""), c["as_of"])

    # Vue courante et contradictions : définitions de CONTRATS.md §5
    current_values = defaultdict(set)
    for (film, prop, value), claims in facts.items():
        for c in claims:
            c["current"] = c["as_of"] == latest[film, prop, c["source"]]
            if c["current"]:
                current_values[film, prop].add(value)

    films, order = defaultdict(list), list(PROPERTIES)
    for film, prop, value in sorted(facts, key=lambda f: (f[0], order.index(f[1]), f[2])):
        claims = sorted(facts[film, prop, value], key=lambda c: (c["source"], c["as_of"]))
        sources = {c["source"] for c in claims if c["current"]}
        if not sources:
            status = "past"
        elif PROPERTIES[prop][0] and len(current_values[film, prop]) > 1:
            status = "conflict"
        else:
            status = "single" if len(sources) == 1 else "multi"
        films[film].append({"property": prop, "value": value_label(prop, value), "status": status,
                            "sources": len(sources), "retained": (film, prop, value) in asserted, "claims": claims})
    used = {c["source"] for claims in facts.values() for c in claims}
    return {
        "graph": graph_path.name,
        "resolved": bool(asserted),
        "sources": [name for name in [*SOURCE_NAMES.values(), "Source inconnue"] if name in used],
        "films": sorted(({"id": film, "title": titles.get(film, film), "facts": f,
                          "conflicts": len({x["property"] for x in f if x["status"] == "conflict"})}
                         for film, f in films.items()), key=lambda f: f["title"]),
    }


def render(graph_path, films_path=FILMS):
    """Page HTML complète, sans aucune ressource externe."""
    data = json.dumps(graph_data(graph_path, films_path), ensure_ascii=False).replace("<", "\\u003c")
    return Path(__file__).with_name("viz.html").read_text(encoding="utf-8").replace("__DATA__", data)


def iframe(graph_path, films_path=FILMS, height=760):
    """La même page, à insérer dans un notebook."""
    page = html.escape(render(graph_path, films_path))
    return f'<iframe srcdoc="{page}" width="100%" height="{height}" style="border:0"></iframe>'


def main(argv=None):
    parser = argparse.ArgumentParser(description="Génère la page de visualisation d'un graphe.")
    parser.add_argument("graph", help="graphe .ttl, .trig ou .nq")
    parser.add_argument("-o", "--output", type=Path, default=Path("outputs/graphe.html"))
    args = parser.parse_args(argv)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(args.graph), encoding="utf-8")
    print(f"Page écrite : {args.output}")


if __name__ == "__main__":
    main()
