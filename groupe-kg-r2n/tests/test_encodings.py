"""Tests de la comparaison des encodages (lot B) : les trois encodages du jeu d'exemple
doivent donner les réponses attendues (mini_expected.json), et les mêmes entre eux."""
import json
from pathlib import Path

import pytest

from provenance import encodings
from provenance.claims import EX, SOURCES, film, read_jsonl

FIXTURES = Path(__file__).parent / "fixtures"
EXPECTED = json.loads((FIXTURES / "mini_expected.json").read_text())


@pytest.fixture(scope="module")
def claims():
    return read_jsonl(FIXTURES / "mini.jsonl")


@pytest.fixture(scope="module")
def stores(claims):
    return {"rdf-star": encodings.load_turtle(FIXTURES / "mini.ttl"),
            "reification": encodings.store_of(encodings.reification(claims)),
            "named-graphs": encodings.store_of(encodings.named_graphs(claims))}


ENCODINGS = ["rdf-star", "reification", "named-graphs"]


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_qui_affirme(stores, encoding):
    got = encodings.answers(stores[encoding], encodings.queries(encoding)["qui affirme"])
    name = {iri: n for n, (iri, _) in SOURCES.items()}
    assert [{"source": name[s], "as_of": d, "confidence": float(c)} for s, d, c in got] == \
        EXPECTED["who_asserts"]["answer"]


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_mono_source(stores, encoding):
    got = encodings.answers(stores[encoding], encodings.queries(encoding)["mono-source"])
    expected = sorted((film(m["entity_id"]), EX + m["property"], m["value"], SOURCES[m["source"]][0])
                      for m in EXPECTED["mono_source"])
    assert got == expected


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_contradictions(stores, encoding):
    got = encodings.answers(stores[encoding], encodings.queries(encoding)["contradictions"])
    expected = sorted((film(c["entity_id"]), EX + c["property"], str(len(c["values"])))
                      for c in EXPECTED["contradictions"])
    assert got == expected


def test_reification_ajoute_trois_quads_par_affirmation(stores, claims):
    assert len(stores["reification"]) == len(stores["rdf-star"]) + 3 * len(claims)


def test_un_graphe_nomme_par_lot_de_metadonnees(stores, claims):
    batches = {(c["source"], c["method"], c["as_of"], c["source_revision"]) for c in claims}
    assert encodings.sizes(stores)["named-graphs"]["named_graphs"] == len(batches)


def test_rapport(stores):
    text = encodings.report(stores, runs=1)
    assert "| reification | 322 |" in text
    assert text.count("| mono-source |") == 3


def test_rapport_refuse_des_encodages_incoherents(stores, claims):
    broken = dict(stores, reification=encodings.store_of(encodings.reification(claims[1:])))
    with pytest.raises(ValueError, match="même réponse"):
        encodings.report(broken, runs=1)


def test_ligne_de_commande(capsys):
    encodings.main([str(FIXTURES / "mini.jsonl"), "--rdfstar", str(FIXTURES / "mini.ttl"), "--runs", "1"])
    assert "| named-graphs |" in capsys.readouterr().out
