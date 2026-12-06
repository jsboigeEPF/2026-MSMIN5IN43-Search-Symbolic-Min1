"""Tests de l'évaluation (lot B) sur le jeu d'exemple, avec un jeu de référence fictif."""
from pathlib import Path

import pytest

from provenance import evaluate, resolve
from provenance.claims import read_jsonl

FIXTURES = Path(__file__).parent / "fixtures"
ROOT = Path(__file__).parents[1]
# Valeurs « vraies » fictives pour les 4 contradictions du jeu d'exemple
GOLD = [
    {"entity_id": "tt6751668", "property": "runtime", "true_value": "132", "type": "erreur"},
    {"entity_id": "tt15398776", "property": "oscarsWon", "true_value": "7", "type": "erreur"},
    {"entity_id": "tt0375679", "property": "releaseYear", "true_value": "2004", "type": "date"},
    {"entity_id": "tt6155172", "property": "oscarsWon", "true_value": "3", "type": "erreur"},
]


@pytest.fixture(scope="module")
def claims():
    return read_jsonl(FIXTURES / "mini.jsonl")


@pytest.fixture(scope="module")
def films():
    return evaluate.read_csv(ROOT / "data/sample/films.csv")


def test_feuille_d_annotation(claims, films):
    rows = evaluate.annotation_sheet(claims, films)
    assert sorted((r["entity_id"], r["property"]) for r in rows) == sorted((g["entity_id"], g["property"]) for g in GOLD)
    parasite = next(r for r in rows if r["entity_id"] == "tt6751668")
    assert parasite["candidates"] == "131 (wikidata) | 132 (omdb, wikipedia)"
    assert parasite["title"] == "Parasite"
    assert parasite["wikipedia"] == "https://en.wikipedia.org/wiki/Parasite_(2019_film)"
    assert all(r["true_value"] == r["type"] == "" for r in rows)


def test_echantillon_deterministe(claims, films):
    first = evaluate.annotation_sheet(claims, films, size=2, seed=0)
    assert len(first) == 2
    assert first == evaluate.annotation_sheet(claims, films, size=2, seed=0)


@pytest.mark.parametrize("a, b, kappa", [
    (["x", "x", "y", "y"], ["x", "y", "y", "y"], 0.5),
    (["x", "y"], ["x", "y"], 1.0),
    (["x", "x"], ["x", "x"], 1.0),
    (["x", "y"], ["y", "x"], -1.0),
])
def test_kappa_de_cohen(a, b, kappa):
    assert evaluate.cohen_kappa(a, b) == pytest.approx(kappa)


def sheet(values):
    return [{"entity_id": e, "property": p, "true_value": v, "type": t} for e, p, v, t in values]


def test_accord_entre_annotateurs():
    a = sheet([("tt1", "runtime", "132", "erreur"), ("tt2", "runtime", "90", "format"),
               ("tt3", "runtime", "?", "date"), ("tt4", "runtime", "", "")])
    b = sheet([("tt1", "runtime", "132", "erreur"), ("tt2", "runtime", "91", "format"),
               ("tt3", "runtime", "?", "erreur"), ("tt4", "runtime", "100", "")])
    result = evaluate.agreement(a, b)
    assert result["annotated"] == 3  # tt4 n'est annoté que par b
    assert result["value_agreement"] == pytest.approx(2 / 3)
    assert result["gold"] == [{"entity_id": "tt1", "property": "runtime", "true_value": "132", "type": "erreur"}]
    assert result["disagreements"] == [("tt2", "runtime", "90", "91")]


def test_wilson():
    low, high = evaluate.wilson(8, 10)
    assert (round(low, 3), round(high, 3)) == (0.490, 0.943)
    assert evaluate.wilson(0, 0) == (0.0, 1.0)


def test_scores_sur_le_jeu_d_exemple(claims):
    table = {t["strategy"]: t for t in evaluate.scores(resolve.resolve(claims), GOLD)}
    assert table["majority"]["correct"] == 3 and table["majority"]["decided"] == 3  # abstention sur Roma
    assert table["majority"]["accuracy"] == 0.75 and table["majority"]["precision"] == 1.0
    assert table["accu"]["accuracy"] == 0.75  # se trompe sur Roma
    assert table["noisy_or"]["accuracy"] == 0.5  # se trompe sur Oppenheimer et Roma
    assert table["most_recent"]["accuracy"] == 1.0


def test_chaine_complete_en_ligne_de_commande(tmp_path, capsys):
    claims_file, template = FIXTURES / "mini.jsonl", tmp_path / "template.csv"
    evaluate.main(["sheet", str(claims_file), "--out", str(template)])
    rows = evaluate.read_csv(template)
    truth = {(g["entity_id"], g["property"]): g for g in GOLD}
    for annotator in ("a", "b"):
        for r in rows:
            r.update(true_value=truth[(r["entity_id"], r["property"])]["true_value"],
                     type=truth[(r["entity_id"], r["property"])]["type"])
        evaluate.write_csv(rows, tmp_path / f"{annotator}.csv", evaluate.SHEET_FIELDS)
    gold, resolved = tmp_path / "gold.csv", tmp_path / "resolved.csv"
    evaluate.main(["agree", str(tmp_path / "a.csv"), str(tmp_path / "b.csv"), "--out", str(gold)])
    resolve.main([str(claims_file), "--out", str(resolved)])
    capsys.readouterr()
    evaluate.main(["score", "--resolved", str(resolved), "--gold", str(gold)])
    out = capsys.readouterr().out
    assert "| `most_recent` | 100% (4/4)" in out and "| `majority` | 75% (3/4)" in out
