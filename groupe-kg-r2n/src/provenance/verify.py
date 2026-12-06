"""Vérificateur indépendant (lot C) : recalcule tout en Python pur et contrôle le graphe.

Il est écrit à partir de CONTRATS.md et de la « Règle de résolution (C4) » du README. Il n'utilise ni
SPARQL, ni build.py, ni resolve.py, ni queries/ : pyoxigraph sert seulement à lire le fichier du graphe.

    python -m provenance.verify graphe.ttl claims.jsonl [autres.jsonl …]
        graphe des affirmations seules : aucun fait ne doit être asserté
    python -m provenance.verify graphe.ttl claims.jsonl … --resolved resolved.csv
        graphe final : les faits assertés doivent être exactement les valeurs retenues

Code de sortie : 0 si tout est correct, 1 sinon.
"""
import argparse
import csv
import math
import sys
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pyoxigraph import Literal, NamedNode, RdfFormat, Triple, parse

from provenance.claims import (AS_OF_FORMAT, EX, METHODS, PROPERTIES, PROV, SOURCES, claim_iri, confidence,
                               film, read_jsonl)

RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
XSD = "http://www.w3.org/2001/XMLSchema#"
REIFIES, SOURCE, DATE = RDF + "reifies", PROV + "wasDerivedFrom", PROV + "generatedAtTime"
METHOD, CONFIDENCE, REVISION = EX + "method", EX + "confidence", EX + "sourceRevision"
ANNOTATIONS = (REIFIES, SOURCE, DATE, METHOD, CONFIDENCE, REVISION)

N_FALSE_VALUES = 10  # le « n » de la règle accu


def functional(prop):
    return PROPERTIES[prop][0]


# --- Définitions communes, recalculées depuis les affirmations (CONTRATS.md §5) ---

def current_view(claims):
    """Pour chaque (film, propriété, source), les affirmations dont as_of est le plus récent."""
    latest = {}
    for c in claims:
        key = c["entity_id"], c["property"], c["source"]
        latest[key] = max(latest.get(key, ""), c["as_of"])  # format fixe : l'ordre des chaînes est celui des dates
    return [c for c in claims if c["as_of"] == latest[c["entity_id"], c["property"], c["source"]]]


def mono_source(claims):
    """Les (film, propriété, valeur) soutenus par exactement une source."""
    sources = defaultdict(set)
    for c in current_view(claims):
        sources[c["entity_id"], c["property"], c["value"]].add(c["source"])
    return [{"entity_id": e, "property": p, "value": v, "source": min(s)}
            for (e, p, v), s in sorted(sources.items()) if len(s) == 1]


def contradictions(claims):
    """Les (film, propriété fonctionnelle) qui ont au moins deux valeurs."""
    values = defaultdict(set)
    for c in current_view(claims):
        if functional(c["property"]):
            values[c["entity_id"], c["property"]].add(c["value"])
    return [{"entity_id": e, "property": p, "values": sorted(v)}
            for (e, p), v in sorted(values.items()) if len(v) > 1]


def changes(claims):
    """Les (film, propriété, source) dont les valeurs diffèrent entre deux dates consécutives."""
    history = defaultdict(lambda: defaultdict(set))
    for c in claims:
        history[c["entity_id"], c["property"], c["source"]][c["as_of"]].add(c["value"])
    result = []
    for (e, p, s), states in sorted(history.items()):
        dates = sorted(states)
        for before, after in zip(dates, dates[1:]):
            if states[before] != states[after]:
                result.append({"entity_id": e, "property": p, "source": s,
                               "before": {"as_of": before, "values": sorted(states[before])},
                               "after": {"as_of": after, "values": sorted(states[after])}})
    return result


# --- Règle de résolution accu (README, « Règle de résolution (C4) ») ---

def accu(claims):
    """{(film, propriété fonctionnelle): (valeur retenue, score)}. Absent en cas d'égalité."""
    support = defaultdict(dict)  # (film, propriété, valeur) -> {source: meilleure confiance}
    for c in current_view(claims):
        if functional(c["property"]):
            best = support[c["entity_id"], c["property"], c["value"]]
            best[c["source"]] = max(best.get(c["source"], 0), confidence(c))
    scores = defaultdict(list)
    for (entity, prop, value), sources in support.items():
        bounded = [min(max(c, 0.01), 0.99) for c in sources.values()]
        score = math.fsum(math.log(N_FALSE_VALUES * a / (1 - a)) for a in bounded)
        scores[entity, prop].append((score, value))
    result = {}
    for item, candidates in scores.items():
        candidates.sort(reverse=True)
        if len(candidates) == 1 or not math.isclose(candidates[0][0], candidates[1][0], rel_tol=1e-9):
            result[item] = candidates[0][1], candidates[0][0]
    return result


def retained(claims):
    """Les (film, propriété, valeur) à asserter : accu, et toutes les valeurs multi-valuées."""
    facts = {(e, p, value) for (e, p), (value, _) in accu(claims).items()}
    return facts | {(c["entity_id"], c["property"], c["value"])
                    for c in current_view(claims) if not functional(c["property"])}


# --- Contrôles. Chacun renvoie une liste d'erreurs, vide si tout est correct. ---

def load_graph(path):
    """Les (sujet, prédicat, objet) du graphe, graphes nommés confondus."""
    path = Path(path)
    rdf_format = RdfFormat.from_extension(path.suffix.lstrip("."))
    if rdf_format is None:
        raise ValueError(f"format de graphe inconnu : {path}")
    return {(q.subject, q.predicate, q.object) for q in parse(path.read_bytes(), format=rdf_format)}


def annotations(triples):
    """{nœud d'affirmation: {prédicat: [objets]}}"""
    nodes = defaultdict(lambda: defaultdict(list))
    for s, p, o in triples:
        if p.value in ANNOTATIONS:
            nodes[s][p.value].append(o)
    return nodes


def is_date(term):
    try:
        return term.datatype.value == XSD + "dateTime" and bool(datetime.strptime(term.value, AS_OF_FORMAT))
    except (AttributeError, ValueError):
        return False


def is_confidence(term):
    try:
        return term.datatype.value == XSD + "decimal" and 0 <= Decimal(term.value) <= 1
    except (AttributeError, InvalidOperation):
        return False


def check_structure(triples):
    """Chaque affirmation a un fait, une source déclarée, une date, une méthode et une confiance valides."""
    declared = {s for s, p, o in triples if p.value == RDF + "type" and o == NamedNode(EX + "Source")}
    errors = [f"source non déclarée : {iri}" for iri, _ in SOURCES.values() if NamedNode(iri) not in declared]
    rules = [
        (REIFIES, "fait réifié", lambda o: isinstance(o, Triple)),
        (SOURCE, "source", lambda o: o in declared),
        (DATE, "date", is_date),
        (METHOD, "méthode", lambda o: isinstance(o, Literal) and o.value in METHODS),
        (CONFIDENCE, "confiance", is_confidence),
    ]
    for node, found in annotations(triples).items():
        for predicate, label, valid in rules:
            objects = found.get(predicate, [])
            if len(objects) != 1:
                errors.append(f"{label} : {len(objects)} au lieu de 1 pour {node}")
            elif not valid(objects[0]):
                errors.append(f"{label} invalide : {objects[0]} pour {node}")
    return sorted(errors)


def value_term(prop, value):
    kind = PROPERTIES[prop][1]
    return NamedNode(value) if kind == "iri" else Literal(value, datatype=NamedNode(kind.replace("xsd:", XSD)))


def expected_annotations(c):
    fact = Triple(NamedNode(film(c["entity_id"])), NamedNode(EX + c["property"]),
                  value_term(c["property"], c["value"]))
    expected = {REIFIES: fact, SOURCE: NamedNode(SOURCES[c["source"]][0]),
                DATE: Literal(c["as_of"], datatype=NamedNode(XSD + "dateTime")), METHOD: Literal(c["method"]),
                CONFIDENCE: Literal(str(confidence(c)), datatype=NamedNode(XSD + "decimal"))}
    if c["source_revision"]:
        expected[REVISION] = Literal(c["source_revision"])
    return expected


def same(a, b):
    """Égalité de deux termes ; 0.8 et 0.80 sont la même confiance."""
    return a == b or (is_confidence(a) and is_confidence(b) and Decimal(a.value) == Decimal(b.value))


def check_fidelity(triples, claims):
    """Le graphe contient exactement les affirmations moissonnées, sans perte, ajout ni modification."""
    nodes, expected = annotations(triples), {NamedNode(claim_iri(c)): expected_annotations(c) for c in claims}
    errors = [f"affirmation absente du graphe : {node}" for node in expected.keys() - nodes.keys()]
    errors += [f"affirmation en trop dans le graphe : {node}" for node in nodes.keys() - expected.keys()]
    for node in expected.keys() & nodes.keys():
        for predicate in ANNOTATIONS:
            found, wanted = nodes[node].get(predicate, []), expected[node].get(predicate)
            if not (len(found) == 1 and same(found[0], wanted) if wanted else not found):
                errors.append(f"affirmation modifiée : {node}, <{predicate}> vaut "
                              f"{', '.join(map(str, found)) or 'rien'} au lieu de {wanted or 'rien'}")
    return sorted(errors)


def check_asserted(triples, facts):
    """Les faits assertés sont exactement `facts`, un ensemble de (film, propriété, valeur)."""
    properties = {EX + prop for prop in PROPERTIES}
    found = {(s, p, o) for s, p, o in triples if p.value in properties}
    wanted = {(NamedNode(film(e)), NamedNode(EX + p), value_term(p, v)) for e, p, v in facts}
    return sorted([f"fait asserté à tort : {' '.join(map(str, t))}" for t in found - wanted]
                  + [f"fait retenu mais non asserté : {' '.join(map(str, t))}" for t in wanted - found])


def check_resolved(rows, claims):
    """Les lignes accu de resolved.csv sont celles que l'on recalcule."""
    rows, expected = [r for r in rows if r["strategy"] == "accu"], accu(claims)
    count = Counter((r["entity_id"], r["property"]) for r in rows)
    errors = [f"resolved.csv : {n} lignes accu pour {item}" for item, n in count.items() if n > 1]
    errors += [f"resolved.csv : ligne accu absente pour {item}" for item in expected.keys() - count.keys()]
    for r in rows:
        item = r["entity_id"], r["property"]
        if item not in expected:
            errors.append(f"resolved.csv : valeur {r['value']} pour {item}, abstention attendue")
            continue
        value, score = expected[item]
        if r["value"] != value:
            errors.append(f"resolved.csv : valeur {r['value']} au lieu de {value} pour {item}")
        elif not math.isclose(float(r["score"]), score, abs_tol=1e-4):  # scores arrondis à 4 décimales
            errors.append(f"resolved.csv : score {r['score']} au lieu de {score:.4f} pour {item}")
    return sorted(errors)


def verify(triples, claims, resolved=None):
    """Toutes les erreurs. `resolved` : lignes de resolved.csv, ou None avant résolution."""
    errors = check_structure(triples) + check_fidelity(triples, claims)
    if resolved is None:
        return errors + check_asserted(triples, set())
    return errors + check_resolved(resolved, claims) + check_asserted(triples, retained(claims))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Vérifie un graphe à partir des affirmations.")
    parser.add_argument("graph", help="graphe .ttl, .trig ou .nq")
    parser.add_argument("claims", nargs="+", help="fichiers d'affirmations .jsonl")
    parser.add_argument("--resolved", help="resolved.csv, pour vérifier le graphe final")
    args = parser.parse_args(argv)
    try:
        triples = load_graph(args.graph)
        claims = [c for path in args.claims for c in read_jsonl(path)]
        resolved = None
        if args.resolved:
            with open(args.resolved, encoding="utf-8", newline="") as f:
                resolved = list(csv.DictReader(f))
        errors = verify(triples, claims, resolved)
    except (OSError, SyntaxError, ValueError, KeyError) as error:
        errors = [f"fichier illisible : {error!r}"]
    else:
        print(f"{len(claims)} affirmations, {len(mono_source(claims))} faits mono-source, "
              f"{len(contradictions(claims))} contradictions, {len(changes(claims))} changements")
    for error in errors:
        print("ERREUR", error)
    print(f"ÉCHEC : {len(errors)} erreur(s)" if errors else "OK : le graphe est conforme")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
