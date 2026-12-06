"""Tests des contrats C1 et C3 (CONTRATS.md). Ils tournent sans réseau."""
import json
from pathlib import Path

import pytest
from pyoxigraph import Literal, NamedNode, Quad, RdfFormat, Store, Triple

from provenance.claims import (EX, PROV, PROPERTIES, SOURCES, claim, claim_iri, confidence,
                               film, person, read_jsonl, validate)

FIXTURES = Path(__file__).parent / "fixtures"
XSD = "http://www.w3.org/2001/XMLSchema#"
RDF_REIFIES = NamedNode("http://www.w3.org/1999/02/22-rdf-syntax-ns#reifies")


def load(path):
    store = Store()
    store.load(path.read_bytes(), format=RdfFormat.TURTLE)
    return store


def value_term(c):
    kind = PROPERTIES[c["property"]][1]
    if kind == "iri":
        return NamedNode(c["value"])
    return Literal(c["value"], datatype=NamedNode(XSD + kind.removeprefix("xsd:")))


def claim_quads(c):
    """Les quads qu'une affirmation doit produire dans le graphe (forme fixée par C3)."""
    node = NamedNode(claim_iri(c))
    fact = Triple(NamedNode(film(c["entity_id"])), NamedNode(EX + c["property"]), value_term(c))
    quads = [
        Quad(node, RDF_REIFIES, fact),
        Quad(node, NamedNode(PROV + "wasDerivedFrom"), NamedNode(SOURCES[c["source"]][0])),
        Quad(node, NamedNode(PROV + "generatedAtTime"), Literal(c["as_of"], datatype=NamedNode(XSD + "dateTime"))),
        Quad(node, NamedNode(EX + "method"), Literal(c["method"])),
        Quad(node, NamedNode(EX + "confidence"), Literal(str(confidence(c)), datatype=NamedNode(XSD + "decimal"))),
    ]
    if c["source_revision"]:
        quads.append(Quad(node, NamedNode(EX + "sourceRevision"), Literal(c["source_revision"])))
    return quads


def test_mini_jsonl_respecte_le_contrat():
    claims = read_jsonl(FIXTURES / "mini.jsonl")
    assert len({claim_iri(c) for c in claims}) == len(claims), "deux affirmations identiques"


def test_mini_ttl_contient_exactement_les_affirmations_de_mini_jsonl():
    claims = read_jsonl(FIXTURES / "mini.jsonl")
    store = load(FIXTURES / "mini.ttl")
    sources = {q for q in store if q.subject.value in {iri for iri, _ in SOURCES.values()}}
    assert len(sources) == 2 * len(SOURCES)  # chaque source : a ex:Source ; rdfs:label
    assert set(store) - sources == {q for c in claims for q in claim_quads(c)}


def test_les_faits_des_sources_ne_sont_pas_assertes():
    store = load(FIXTURES / "mini.ttl")
    assert not store.query("ASK { ?s ?p ?o FILTER(STRSTARTS(STR(?s), 'https://www.imdb.com/')) }")


def test_requete_qui_affirme_quoi():
    expected = json.loads((FIXTURES / "mini_expected.json").read_text())["who_asserts"]
    rows = load(FIXTURES / "mini.ttl").query(f"""
        PREFIX prov: <http://www.w3.org/ns/prov#> PREFIX ex: <{EX}>
        SELECT ?src ?date ?conf WHERE {{
          << <{film(expected["entity_id"])}> ex:{expected["property"]} <{expected["value"]}> ~ ?c >>
             prov:wasDerivedFrom ?src ; prov:generatedAtTime ?date ; ex:confidence ?conf .
        }} ORDER BY ?src""")
    name = {iri: n for n, (iri, _) in SOURCES.items()}
    got = [{"source": name[r["src"].value], "as_of": r["date"].value, "confidence": float(r["conf"].value)}
           for r in rows]
    assert got == expected["answer"]


def test_person_normalise_les_noms():
    assert person("Bong Joon-ho") == person("Bong Joon Ho") == EX + "person_bong_joon_ho"
    assert person("Alfonso Cuarón") == EX + "person_alfonso_cuaron"


@pytest.mark.parametrize("override", [
    {"entity_id": "Q61448040"},  # un QID au lieu d'un identifiant IMDb
    {"property": "budget"},  # propriété hors contrat
    {"source": "imdb"},  # source hors contrat
    {"method": "guess"},
    {"value": "132 min"},  # durée non normalisée
    {"as_of": "2026-12-07"},  # date sans heure
    {"source_revision": 123},  # révision qui n'est pas une chaîne
    {"property": "award", "value": EX + "GoldenGlobe"},  # prix hors de AWARDS
    {"extra": "x"},  # champ en trop
])
def test_validate_refuse_une_affirmation_hors_contrat(override):
    good = claim("tt6751668", "runtime", 132, "omdb", "structured_field", "2026-12-07T10:00:00Z")
    with pytest.raises(ValueError):
        validate({**good, **override})
