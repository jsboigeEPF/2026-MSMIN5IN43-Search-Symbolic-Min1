"""Tests de la construction du graphe (lot A)."""
from pathlib import Path

import pytest
from pyoxigraph import RdfFormat, Store, parse

from provenance import build, resolve, verify
from provenance.claims import EX, film, read_jsonl

FIXTURES = Path(__file__).parent / "fixtures"
MINI = FIXTURES / "mini.jsonl"


@pytest.fixture
def claims():
    return read_jsonl(MINI)


def test_mini_jsonl_donne_exactement_mini_ttl(claims):
    expected = set(parse((FIXTURES / "mini.ttl").read_bytes(), format=RdfFormat.TURTLE))
    assert set(build.build(claims)) == expected


def test_une_affirmation_en_double_ne_compte_qu_une_fois(claims):
    assert build.build(claims + claims) == build.build(claims)


def test_le_graphe_final_ajoute_seulement_les_valeurs_retenues(claims):
    added = set(build.build(claims, resolve.resolve(claims))) - set(build.build(claims))
    facts = {(q.subject.value, q.predicate.value.removeprefix(EX), q.object.value) for q in added}
    parasite, oppenheimer, crash = film("tt6751668"), film("tt15398776"), film("tt0375679")
    assert {v for s, p, v in facts if (s, p) == (parasite, "runtime")} == {"132"}  # 131 reste seulement réifié
    assert {v for s, p, v in facts if (s, p) == (oppenheimer, "oscarsWon")} == {"7"}
    assert {v for s, p, v in facts if (s, p) == (crash, "director")} == {  # multi-valuée : tout est retenu
        EX + "person_paul_haggis", EX + "person_bobby_moresco"}


def test_deux_vues_dans_un_meme_graphe(claims):
    store = Store()
    store.extend(build.build(claims, resolve.resolve(claims)))
    prefixes = f"PREFIX ex: <{EX}> PREFIX imdb: <https://www.imdb.com/title/> "
    asserted = store.query(prefixes + "SELECT ?v { imdb:tt6751668 ex:runtime ?v }")
    claimed = store.query(prefixes + "SELECT DISTINCT ?v { << imdb:tt6751668 ex:runtime ?v >> ex:confidence ?c }")
    assert [r["v"].value for r in asserted] == ["132"]
    assert sorted(r["v"].value for r in claimed) == ["131", "132"]


def test_refuse_d_asserter_une_valeur_sans_source(claims):
    stale = [{"entity_id": "tt6751668", "property": "runtime", "value": "999", "score": "1", "strategy": "accu"}]
    with pytest.raises(ValueError, match="sans source.*999"):
        build.build(claims, stale)


@pytest.mark.parametrize("final", [False, True])
def test_main_ecrit_un_graphe_que_le_verificateur_accepte(tmp_path, final):
    graph, resolved = tmp_path / "graphe.ttl", tmp_path / "resolved.csv"
    options = []
    if final:
        resolve.main([str(MINI), "--out", str(resolved)])
        options = ["--resolved", str(resolved)]
    build.main([str(MINI), "--out", str(graph), *options])
    assert verify.main([str(graph), str(MINI), *options]) == 0
