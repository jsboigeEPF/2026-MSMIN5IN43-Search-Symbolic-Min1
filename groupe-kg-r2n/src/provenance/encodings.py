"""Comparaison de trois encodages de la provenance (lot B, T34) : RDF-star, réification classique, graphes nommés.

    python -m provenance.encodings --rdfstar graphe.ttl [affirmations.jsonl …] [--runs 20]

Le graphe RDF-star est celui que produit le lot A (affirmations seules, sans les faits retenus).
Les deux autres encodages sont construits ici à partir des mêmes affirmations. Chaque encodage répond
aux mêmes questions ; on vérifie que les réponses sont identiques, puis on compare taille et temps.
"""
import argparse
import re
import statistics
import sys
import time
from pathlib import Path

from pyoxigraph import DefaultGraph, Literal, NamedNode, Quad, RdfFormat, Store

from provenance import resolve
from provenance.claims import EX, PROPERTIES, PROV, SOURCES, claim_iri, confidence, film, read_jsonl

RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
XSD = "http://www.w3.org/2001/XMLSchema#"
PREFIXES = f"PREFIX ex: <{EX}> PREFIX prov: <{PROV}> PREFIX rdf: <{RDF}>\n"
# FILTER(?p IN …) et non VALUES : en RDF-star, pyoxigraph 0.5.13 joint mal un VALUES à un triplet réifié
# (contradictions sur 2 493 affirmations : 2,7 s avec VALUES, 19 ms avec FILTER, mêmes réponses).
FUNCTIONAL = ", ".join(f"ex:{p}" for p, (functional, _) in PROPERTIES.items() if functional)
DEMO_FACT = ("tt6751668", "award", EX + "OscarBestPicture")  # « Parasite a reçu l'Oscar du meilleur film »

# Motif d'une affirmation (?c affirme ?s ?p ?o, venant de ?src, à la date ?d) dans chaque encodage.
CLAIM = {
    "rdf-star": "?c{n} rdf:reifies <<( ?s ?p ?o{n} )>> ; prov:wasDerivedFrom ?src ; prov:generatedAtTime ?d{n} .",
    "reification": "?c{n} rdf:subject ?s ; rdf:predicate ?p ; rdf:object ?o{n} ;\n"
                   "      prov:wasDerivedFrom ?src ; prov:generatedAtTime ?d{n} .",
    "named-graphs": "GRAPH ?c{n} {{ ?s ?p ?o{n} }} ?c{n} prov:wasDerivedFrom ?src ; prov:generatedAtTime ?d{n} .",
}
WHO = {
    "rdf-star": "<< {s} {p} {o} ~ ?c >> prov:wasDerivedFrom ?src ; prov:generatedAtTime ?d ; ex:confidence ?conf .",
    "reification": "?c rdf:subject {s} ; rdf:predicate {p} ; rdf:object {o} ;\n"
                   "   prov:wasDerivedFrom ?src ; prov:generatedAtTime ?d ; ex:confidence ?conf .",
    "named-graphs": "GRAPH ?c {{ {s} {p} {o} }} ?c prov:wasDerivedFrom ?src ; prov:generatedAtTime ?d ; ex:confidence ?conf .",
}


def queries(encoding, fact=DEMO_FACT):
    """Les trois questions du projet, écrites pour un encodage. Vue courante : CONTRATS.md §5."""
    # Date la plus récente par (film, propriété, source), calculée une fois par groupe (MAX), puis jointure.
    # Même résultat qu'un FILTER NOT EXISTS, sans comparer chaque affirmation à toutes les autres.
    current = ("{ SELECT ?s ?p ?src (MAX(?d0) AS ?d) WHERE { " + CLAIM[encoding].format(n="0")
               + " } GROUP BY ?s ?p ?src }\n  " + CLAIM[encoding].format(n=""))
    s, p, o = f"<{film(fact[0])}>", f"ex:{fact[1]}", f"<{fact[2]}>"
    return {
        "qui affirme": PREFIXES + "SELECT ?src ?d ?conf WHERE {\n  " + WHO[encoding].format(s=s, p=p, o=o) + "\n}",
        "mono-source": PREFIXES + "SELECT ?s ?p ?o (SAMPLE(?src) AS ?source) WHERE {\n  " + current
                       + "\n} GROUP BY ?s ?p ?o HAVING (COUNT(DISTINCT ?src) = 1)",
        "contradictions": PREFIXES + "SELECT ?s ?p (COUNT(DISTINCT ?o) AS ?n) WHERE {\n  " + current
                          + f"\n  FILTER(?p IN ({FUNCTIONAL}))\n}} GROUP BY ?s ?p HAVING (COUNT(DISTINCT ?o) > 1)",
    }


def value_term(c):
    kind = PROPERTIES[c["property"]][1]
    if kind == "iri":
        return NamedNode(c["value"])
    return Literal(c["value"], datatype=NamedNode(XSD + kind.removeprefix("xsd:")))


def source_quads():
    return [q for iri, _ in SOURCES.values() for q in (
        Quad(NamedNode(iri), NamedNode(RDF + "type"), NamedNode(EX + "Source")),
        Quad(NamedNode(iri), NamedNode(RDFS + "label"), Literal(iri[len(EX):])))]


def annotations(node, c):
    quads = [
        Quad(node, NamedNode(PROV + "wasDerivedFrom"), NamedNode(SOURCES[c["source"]][0])),
        Quad(node, NamedNode(PROV + "generatedAtTime"), Literal(c["as_of"], datatype=NamedNode(XSD + "dateTime"))),
        Quad(node, NamedNode(EX + "method"), Literal(c["method"])),
        Quad(node, NamedNode(EX + "confidence"), Literal(str(confidence(c)), datatype=NamedNode(XSD + "decimal"))),
    ]
    if c["source_revision"]:
        quads.append(Quad(node, NamedNode(EX + "sourceRevision"), Literal(c["source_revision"])))
    return quads


def reification(claims):
    """Réification classique : 4 triplets (rdf:Statement) par affirmation, plus ses annotations."""
    quads = source_quads()
    for c in claims:
        node = NamedNode(claim_iri(c))
        quads += [Quad(node, NamedNode(RDF + "type"), NamedNode(RDF + "Statement")),
                  Quad(node, NamedNode(RDF + "subject"), NamedNode(film(c["entity_id"]))),
                  Quad(node, NamedNode(RDF + "predicate"), NamedNode(EX + c["property"])),
                  Quad(node, NamedNode(RDF + "object"), value_term(c))]
        quads += annotations(node, c)
    return quads


def named_graphs(claims):
    """Un graphe nommé par lot d'affirmations de mêmes métadonnées (source, méthode, as_of, révision) ;
    les annotations portent sur le graphe, dans le graphe par défaut."""
    quads, graphs = source_quads(), {}
    for c in claims:
        key = [c["source"], c["method"], c["as_of"].replace("-", "").replace(":", ""), c["source_revision"] or "norev"]
        graph = NamedNode(EX + "graph_" + "_".join(key))
        quads.append(Quad(NamedNode(film(c["entity_id"])), NamedNode(EX + c["property"]), value_term(c), graph))
        graphs[graph] = c
    for graph, c in graphs.items():
        quads += annotations(graph, c)
    return quads


def store_of(quads):
    store = Store()
    store.extend(quads)
    return store


def load_turtle(path):
    store = Store()
    store.load(Path(path).read_bytes(), format=RdfFormat.TURTLE)
    return store


def answers(store, query):
    return sorted(tuple(term.value for term in row) for row in store.query(query))


def measure(stores, runs=20):
    """Une ligne par (encodage, question) : réponses, médiane du temps, longueur de la requête."""
    rows = []
    for encoding, store in stores.items():
        for question, query in queries(encoding).items():
            times = []
            for _ in range(runs):
                start = time.perf_counter()
                result = answers(store, query)
                times.append(time.perf_counter() - start)
            rows.append({"encoding": encoding, "question": question, "answers": result,
                         "ms": statistics.median(times) * 1000,
                         "query_chars": len(re.sub(r"\s+", " ", query.split("\n", 1)[1]).strip())})
    return rows


def sizes(stores):
    return {e: {"quads": len(s), "named_graphs": sum(1 for _ in s.named_graphs()),
                "nquads_bytes": len(s.dump(format=RdfFormat.N_QUADS))} for e, s in stores.items()}


def report(stores, runs=20):
    """Tableaux markdown ; lève une erreur si les encodages ne donnent pas les mêmes réponses."""
    rows = measure(stores, runs)
    for question in queries("rdf-star"):
        results = {r["encoding"]: r["answers"] for r in rows if r["question"] == question}
        if len({repr(a) for a in results.values()}) != 1:
            raise ValueError(f"les encodages ne donnent pas la même réponse à « {question} » : {results}")
    lines = ["| Encodage | Quads | Graphes nommés | Taille N-Quads |", "|---|---|---|---|"]
    lines += [f"| {e} | {s['quads']} | {s['named_graphs']} | {s['nquads_bytes'] / 1024:.1f} Kio |"
              for e, s in sizes(stores).items()]
    lines += ["", "| Question | Encodage | Réponses | Temps médian | Longueur de la requête |", "|---|---|---|---|---|"]
    lines += [f"| {r['question']} | {r['encoding']} | {len(r['answers'])} | {r['ms']:.2f} ms | {r['query_chars']} car. |"
              for r in rows]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare RDF-star, réification et graphes nommés (T34).")
    parser.add_argument("claims", nargs="*", type=Path, help="défaut : data/raw/claims/*.jsonl")
    parser.add_argument("--rdfstar", type=Path, required=True, help="graphe RDF-star du lot A (Turtle)")
    parser.add_argument("--runs", type=int, default=20)
    args = parser.parse_args(argv)
    files = args.claims or sorted(resolve.CLAIMS_DIR.glob("*.jsonl"))
    if not files:
        sys.exit(f"encodings : aucun fichier d'affirmations dans {resolve.CLAIMS_DIR}")
    claims = [c for path in files for c in read_jsonl(path)]
    stores = {"rdf-star": load_turtle(args.rdfstar), "reification": store_of(reification(claims)),
              "named-graphs": store_of(named_graphs(claims))}
    print(report(stores, args.runs))


if __name__ == "__main__":
    main()
