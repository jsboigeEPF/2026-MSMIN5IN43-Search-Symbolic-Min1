"""Tests des requêtes SPARQL-star (lot A) : réponses connues du jeu d'exemple, puis accord avec le
vérificateur, qui calcule les mêmes réponses en Python pur, sur des affirmations tirées au hasard."""
import json
import random
from pathlib import Path

import pytest
from pyoxigraph import Store

from provenance import build, queries, verify
from provenance.claims import EX, FILM, PROPERTIES, SOURCES, claim, claim_iri, person, read_jsonl
from provenance.queries.__main__ import main

FIXTURES = Path(__file__).parent / "fixtures"
EXPECTED = json.loads((FIXTURES / "mini_expected.json").read_text(encoding="utf-8"))
SOURCE_NAMES = {iri: name for name, (iri, _) in SOURCES.items()}


@pytest.fixture(scope="module")
def mini():
    return queries.load(FIXTURES / "mini.ttl")


def item(row):
    return row["film"].removeprefix(FILM), row["property"].removeprefix(EX)


# Les réponses des requêtes et celles de mini_expected.json / verify.py, ramenées à une même forme

def mono_source(store):
    return {(*item(r), r["value"], SOURCE_NAMES[r["source"]]) for r in queries.run(store, "mono_source")}


def contradictions(store):
    rows = queries.run(store, "contradictions")
    found = {item(r): {v.split(" (")[0] for v in r["values"].split(" ; ")} for r in rows}
    assert all(int(r["count"]) == len(found[item(r)]) for r in rows)
    return found


def changes(store):
    return {(*item(r), SOURCE_NAMES[r["source"]], r["before"], r["after"], r["change"], r["value"])
            for r in queries.run(store, "changements")}


def expected_mono_source(answers):
    return {(a["entity_id"], a["property"], a["value"], a["source"]) for a in answers}


def expected_contradictions(answers):
    return {(a["entity_id"], a["property"]): set(a["values"]) for a in answers}


def expected_changes(answers):
    result = set()
    for a in answers:
        before, after = set(a["before"]["values"]), set(a["after"]["values"])
        key = a["entity_id"], a["property"], a["source"], a["before"]["as_of"], a["after"]["as_of"]
        result |= {(*key, "disparue", v) for v in before - after} | {(*key, "apparue", v) for v in after - before}
    return result


def test_qui_affirme(mini):
    fact = EXPECTED["who_asserts"]
    rows = queries.run(mini, "qui_affirme", fact["entity_id"], fact["property"])
    assert {r["value"] for r in rows} == {fact["value"]}
    assert [{"source": SOURCE_NAMES[r["source"]], "as_of": r["date"], "confidence": float(r["confidence"])}
            for r in rows] == fact["answer"]


def test_qui_affirme_sans_filtre_donne_toutes_les_affirmations(mini):
    assert len(queries.run(mini, "qui_affirme")) == len(read_jsonl(FIXTURES / "mini.jsonl"))


def test_reponses_attendues_sur_le_jeu_d_exemple(mini):
    assert mono_source(mini) == expected_mono_source(EXPECTED["mono_source"])
    assert contradictions(mini) == expected_contradictions(EXPECTED["contradictions"])
    assert changes(mini) == expected_changes(EXPECTED["changed"])


def random_claims(rng):
    """Peu de films, de valeurs et de dates, pour provoquer beaucoup d'accords, de conflits et de changements."""
    values = {"runtime": ["100", "101", "102"], "releaseYear": ["2004", "2005"], "oscarsWon": ["0", "1", "2"],
              "director": [person("A"), person("B")], "award": [EX + "OscarBestPicture"]}
    claims = {}
    for _ in range(rng.randint(1, 120)):
        prop = rng.choice(list(PROPERTIES))
        c = claim(f"tt000000{rng.randint(1, 3)}", prop, rng.choice(values[prop]), rng.choice(list(SOURCES)),
                  "structured_field", f"202{rng.randint(4, 6)}-01-01T00:00:00Z")
        claims[claim_iri(c)] = c
    return list(claims.values())


@pytest.mark.parametrize("seed", range(40))
def test_accord_avec_le_verificateur(seed):
    claims = random_claims(random.Random(seed))
    store = Store()
    store.extend(build.build(claims))
    assert mono_source(store) == expected_mono_source(verify.mono_source(claims))
    assert contradictions(store) == expected_contradictions(verify.contradictions(claims))
    assert changes(store) == expected_changes(verify.changes(claims))


@pytest.mark.parametrize("name", queries.NAMES)
def test_fixer_le_film_et_la_propriete_revient_a_filtrer(mini, name):
    def key(row):
        return sorted((k, sorted(v.split(" ; "))) for k, v in row.items())
    everything = [key(r) for r in queries.run(mini, name) if item(r) == ("tt15398776", "oscarsWon")]
    assert everything and [key(r) for r in queries.run(mini, name, "tt15398776", "oscarsWon")] == everything


def test_contradictions_couvre_les_proprietes_fonctionnelles():
    listed = queries.text("contradictions").split("FILTER(?property IN (")[1].split(")")[0]
    assert set(listed.split(", ")) == {f"ex:{p}" for p, (functional, _) in PROPERTIES.items() if functional}


def test_format_de_graphe_inconnu(tmp_path):
    with pytest.raises(ValueError, match="format de graphe inconnu"):
        queries.load(tmp_path / "graphe.csv")


def test_ligne_de_commande(capsys):
    main(["contradictions", "--graph", str(FIXTURES / "mini.ttl"), "--film", "tt15398776"])
    out = capsys.readouterr().out
    assert "Oppenheimer  oscarsWon  2      4 (Wikidata) ; 7 (OMDb) ; 7 (Wikipedia)" in out
    assert "1 ligne(s)" in out
