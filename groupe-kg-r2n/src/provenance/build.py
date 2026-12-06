"""Construction du graphe RDF-star (lot A). Forme du graphe : CONTRATS.md §3.

    python -m provenance.build [affirmations.jsonl …]
        graphe des affirmations, data/raw/graphe.ttl : ce que disent les sources, sans rien asserter
    python -m provenance.build [affirmations.jsonl …] --resolved data/raw/resolved.csv
        graphe final, data/raw/graphe_final.ttl : le même, plus les valeurs retenues, assertées

Sans fichier en argument, lit data/raw/claims/*.jsonl.
"""
import argparse
import csv
import sys
from pathlib import Path

from pyoxigraph import Literal, NamedNode, Quad, RdfFormat, Triple, serialize

from provenance.claims import EX, FILM, PROPERTIES, PROV, SOURCES, claim_iri, confidence, film, read_jsonl
from provenance.resolve import CLAIMS_DIR, MAIN, current_view

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/raw/graphe.ttl"
OUT_FINAL = ROOT / "data/raw/graphe_final.ttl"

RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
XSD = "http://www.w3.org/2001/XMLSchema#"
PREFIXES = {"ex": EX, "imdb": FILM, "prov": PROV, "rdf": RDF, "rdfs": RDFS, "xsd": XSD}


def typed(value, datatype):
    return Literal(value, datatype=NamedNode(XSD + datatype))


def fact(entity_id, prop, value):
    """Le triplet (film, propriété, valeur). Tant qu'on ne l'ajoute pas au graphe, il n'affirme rien."""
    kind = PROPERTIES[prop][1]
    term = NamedNode(value) if kind == "iri" else typed(value, kind.removeprefix("xsd:"))
    return Triple(NamedNode(film(entity_id)), NamedNode(EX + prop), term)


def source_quads():
    """Déclare les sources : ex:Wikidata a ex:Source ; rdfs:label "Wikidata"."""
    for iri, _ in SOURCES.values():
        yield Quad(NamedNode(iri), NamedNode(RDF + "type"), NamedNode(EX + "Source"))
        yield Quad(NamedNode(iri), NamedNode(RDFS + "label"), Literal(iri.removeprefix(EX)))


def claim_quads(c):
    """Une affirmation = un nœud qui réifie le triplet, sans l'asserter, et qui porte sa provenance."""
    node = NamedNode(claim_iri(c))
    yield Quad(node, NamedNode(RDF + "reifies"), fact(c["entity_id"], c["property"], c["value"]))
    yield Quad(node, NamedNode(PROV + "wasDerivedFrom"), NamedNode(SOURCES[c["source"]][0]))
    yield Quad(node, NamedNode(PROV + "generatedAtTime"), typed(c["as_of"], "dateTime"))
    yield Quad(node, NamedNode(EX + "method"), Literal(c["method"]))
    yield Quad(node, NamedNode(EX + "confidence"), typed(str(confidence(c)), "decimal"))
    if c["source_revision"]:
        yield Quad(node, NamedNode(EX + "sourceRevision"), Literal(c["source_revision"]))


def retained(claims, resolved):
    """Les (film, propriété, valeur) à asserter (README, « Règle de résolution (C4) ») :

    - propriétés fonctionnelles : la valeur choisie par la stratégie principale dans resolved.csv ;
    - propriétés multi-valuées : toutes les valeurs de la vue courante.

    Lève ValueError si une valeur choisie n'est affirmée par aucune source : on n'asserte rien sans provenance."""
    current = [(c["entity_id"], c["property"], c["value"]) for c in current_view(claims)]
    chosen = [(r["entity_id"], r["property"], r["value"]) for r in resolved if r["strategy"] == MAIN]
    if unknown := sorted(set(chosen) - set(current)):
        raise ValueError(f"{len(unknown)} valeur(s) retenue(s) sans source, dont {unknown[0]}. "
                         "resolved.csv est périmé ? Relancer python -m provenance.resolve")
    return chosen + [item for item in current if not PROPERTIES[item[1]][0]]


def build(claims, resolved=None):
    """Les quads du graphe, sans doublon. Avec les lignes de resolved.csv, ajoute les valeurs retenues."""
    quads = list(source_quads())
    for c in claims:
        quads += claim_quads(c)
    if resolved is not None:
        for item in retained(claims, resolved):
            triple = fact(*item)
            quads.append(Quad(triple.subject, triple.predicate, triple.object))
    return list(dict.fromkeys(quads))


def write_turtle(quads, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(serialize((q.triple for q in quads), format=RdfFormat.TURTLE, prefixes=PREFIXES))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Construit le graphe RDF-star à partir des affirmations.")
    parser.add_argument("claims", nargs="*", type=Path, help="défaut : data/raw/claims/*.jsonl")
    parser.add_argument("--resolved", type=Path, help="resolved.csv : asserte les valeurs retenues")
    parser.add_argument("--out", type=Path, help=f"défaut : {OUT.name}, ou {OUT_FINAL.name} avec --resolved")
    args = parser.parse_args(argv)
    files = args.claims or sorted(CLAIMS_DIR.glob("*.jsonl"))
    if not files:
        sys.exit(f"build : aucun fichier d'affirmations dans {CLAIMS_DIR}")
    claims = [c for path in files for c in read_jsonl(path)]
    resolved = None
    if args.resolved:
        with open(args.resolved, encoding="utf-8", newline="") as f:
            resolved = list(csv.DictReader(f))
    try:
        quads = build(claims, resolved)
    except ValueError as e:
        sys.exit(f"build : {e}")
    out = args.out or (OUT_FINAL if args.resolved else OUT)
    write_turtle(quads, out)
    print(f"build : {len(claims)} affirmations, {len(quads)} triplets -> {out}")


if __name__ == "__main__":
    main()
