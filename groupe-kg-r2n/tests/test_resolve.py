"""Tests de la résolution (lot B) sur le jeu d'exemple. Les valeurs attendues sont celles de l'exemple
travaillé du README (section « Règle de résolution (C4) »), calculées à la main."""
import csv
import math
import random
from pathlib import Path

import pytest

from provenance import resolve
from provenance.claims import claim, read_jsonl

MINI = Path(__file__).parent / "fixtures" / "mini.jsonl"
STRATEGIES = ["majority", "source_priority", "max_confidence", "weighted_vote",
              "noisy_or", "most_recent", "accu", "accu_learned"]

# (film, propriété) en contradiction -> valeur retenue par chaque stratégie (None = abstention)
EXPECTED = {
    ("tt6751668", "runtime"): ["132", "131", "131", "132", "132", "132", "132", "132"],
    ("tt15398776", "oscarsWon"): ["7", "4", "4", "7", "4", "7", "7", "7"],
    ("tt0375679", "releaseYear"): ["2004"] * 8,
    ("tt6155172", "oscarsWon"): [None, "2", "2", "2", "2", "3", "2", "2"],
}


@pytest.fixture(scope="module")
def claims():
    return read_jsonl(MINI)


@pytest.fixture(scope="module")
def rows(claims):
    return resolve.resolve(claims)


def chosen(rows, entity_id, prop):
    return {r["strategy"]: r["value"] for r in rows if (r["entity_id"], r["property"]) == (entity_id, prop)}


@pytest.mark.parametrize("item", EXPECTED)
def test_contradictions_du_jeu_d_exemple(rows, item):
    got = chosen(rows, *item)
    assert [got.get(name) for name in STRATEGIES] == EXPECTED[item]


def test_sans_contradiction_toutes_les_strategies_sont_d_accord(rows):
    assert chosen(rows, "tt6751668", "releaseYear") == {name: "2019" for name in STRATEGIES}


def test_une_ligne_par_item_et_strategie_sauf_abstention(claims, rows):
    items = resolve.candidates(claims)
    assert len(items) == 9
    assert len(rows) == 9 * len(STRATEGIES) - 1  # seule abstention : majority sur Roma
    assert len({(r["entity_id"], r["property"], r["strategy"]) for r in rows}) == len(rows)
    assert list(resolve.strategies(items)) == STRATEGIES


def test_vue_courante_ignore_les_etats_anciens(claims):
    values = resolve.candidates(claims)[("tt15398776", "oscarsWon")]
    assert set(values) == {"4", "7"}  # le 0 de Wikidata en février 2024 n'est plus courant


def test_proprietes_multivaluees_absentes(rows):
    assert {r["property"] for r in rows} <= {"runtime", "releaseYear", "oscarsWon"}


def test_score_accu(rows):
    row = next(r for r in rows if (r["entity_id"], r["property"], r["strategy"]) == ("tt6751668", "runtime", "accu"))
    expected = math.log(10 * 0.765 / 0.235) + math.log(10 * 0.8 / 0.2)  # Wikipédia (infobox) + OMDb
    assert row["score"] == round(expected, 4)


def test_precision_apprise_baisse_pour_wikidata_sur_les_oscars(claims):
    accuracy, _ = resolve.learn_accuracy(resolve.candidates(claims))
    assert accuracy[("wikidata", "oscarsWon")] < 0.9 < accuracy[("wikidata", "releaseYear")]


def test_contradiction_interne_a_une_source():
    t = "2026-12-07T10:00:00Z"
    claims = [claim("tt0167260", "runtime", 201, "wikidata", "structured_field", t),
              claim("tt0167260", "runtime", 263, "wikidata", "structured_field", t)]
    got = chosen(resolve.resolve(claims), "tt0167260", "runtime")
    assert "majority" not in got and "source_priority" not in got and "accu" not in got


def test_ordre_des_affirmations_sans_effet(claims, rows):
    shuffled = claims[:]
    random.Random(0).shuffle(shuffled)
    assert resolve.resolve(shuffled) == rows


def test_main_ecrit_resolved_csv(tmp_path, capsys):
    out = tmp_path / "resolved.csv"
    resolve.main([str(MINI), "--out", str(out)])
    with open(out, encoding="utf-8") as f:
        written = list(csv.DictReader(f))
    assert len(written) == 9 * len(STRATEGIES) - 1
    assert set(written[0]) == {"entity_id", "property", "value", "score", "strategy"}
    assert "dont 4 en contradiction" in capsys.readouterr().out


def test_main_sans_affirmations(tmp_path, monkeypatch):
    monkeypatch.setattr(resolve, "CLAIMS_DIR", tmp_path)
    with pytest.raises(SystemExit):
        resolve.main([])
