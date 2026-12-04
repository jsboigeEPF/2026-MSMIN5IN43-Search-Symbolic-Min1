"""Logique de verdict sur des lignes SPARQL fictives (aucun réseau)."""

import json
import re

import pytest

from factcheck import queries
from factcheck.client import ServiceUnavailable, SparqlClient
from factcheck.export_web import ROOT
from factcheck.verify import (entity_pairs, judge_comparison, judge_density, judge_difference, judge_ranking,
                              judge_value, verify_all)

WD = "http://www.wikidata.org/entity/"


def ref(entity="Q1", unit="Q11573", label="objet"):
    return {"entite": entity, "propriete": "P1", "libelle": label, "unite": unit}


SPEC = {**ref(), "type": "valeur", "valeur": 100, "symbole": "m"}


def cell(value):
    return {"value": str(value)}


def row(amount, name="s1", rank="NormalRank", entity="Q1", unit="Q11573", label="objet", **extra):
    return {"entity": cell(WD + entity), "prop": cell("http://www.wikidata.org/prop/P1"),
            "label": cell(label), "statement": cell(name),
            "rank": cell(f"http://wikiba.se/ontology#{rank}"),
            "raw": cell(amount), "rawUnit": cell(WD + unit),
            **{key: cell(value) for key, value in extra.items()}}


@pytest.mark.parametrize("amount,verdict", [(100, "confirme"), (103, "nuance"), (150, "infirme")])
def test_thresholds(amount, verdict):
    assert judge_value(SPEC, [row(amount)])["verdict"] == verdict


def test_normalized_value_wins_over_raw():
    rows = [row(0.1, norm=100, normUnit=WD + "Q11573")]
    assert judge_value(SPEC, rows)["verdict"] == "confirme"


def test_preferred_rank_wins_and_deprecated_is_ignored():
    rows = [row(50, "a"), row(100, "b", "PreferredRank"), row(7, "c", "DeprecatedRank")]
    assert judge_value(SPEC, rows)["valeur"] == "100 m"


def test_year_ignores_preferred_rank():
    rows = [row(200, "a", "PreferredRank", date="2020-01-01"), row(100, "b", date="2000-01-01")]
    assert judge_value({**SPEC, "annee": 2000}, rows)["verdict"] == "confirme"
    assert judge_value({**SPEC, "annee": 1900}, rows)["verdict"] == "inverifiable"


def test_partial_value_is_set_aside_or_reported():
    part = {"part": WD + "Q9", "partLabel": "antenne"}
    assert judge_value(SPEC, [row(100, "a"), row(20, "b", **part)])["valeur"] == "100 m"
    notes = " ".join(judge_value(SPEC, [row(100, "a", **part)])["incertitudes"])
    assert "antenne (Q9)" in notes


def test_competing_values_and_outlier():
    assert judge_value(SPEC, [row(100, "a"), row(150, "b")])["verdict"] == "nuance"
    result = judge_value({**SPEC, "valeur": 10000}, [row(100)])
    assert any("aberrante" in note for note in result["incertitudes"])


@pytest.mark.parametrize("rows", [[], [row(1, label="autre chose")]])
def test_wrong_entity_raises(rows):
    with pytest.raises(LookupError):
        judge_value(SPEC, rows)


def test_comparison_warns_when_perimeter_flips_conclusion():
    spec = {"gauche": ref("Q1"), "droite": ref("Q2"), "facteur": 1, "symbole": "m"}
    rows = [row(10, "a", "PreferredRank"), row(5, "b"), row(8, "c", entity="Q2")]
    result = judge_comparison(spec, rows)
    assert result["verdict"] == "confirme"
    assert any("s'inverse" in note for note in result["incertitudes"])


def test_density():
    spec = {"population": ref("Q1", "Q199"), "superficie": ref("Q2", "Q25343"), "seuil": 300}
    rows = [row(1000, unit="Q199"), row(2_000_000, "b", entity="Q2", unit="Q25343")]
    assert judge_density(spec, rows)["verdict"] == "confirme"  # 500 hab./km²


def item(qid, value, rank="NormalRank"):
    return {"item": cell(WD + qid), "label": cell(qid), "value": cell(value),
            "rank": cell(f"http://wikiba.se/ontology#{rank}")}


RANK = {"entite": "B", "libelle": "B", "position": 2, "facteur": 1, "symbole": "", "perimetre": "p"}


def test_ranking():
    rows = [item("A", 30), item("B", 20), item("C", 10)]
    assert judge_ranking(RANK, rows)["verdict"] == "confirme"
    assert judge_ranking({**RANK, "position": 1}, rows)["verdict"] == "infirme"
    assert judge_ranking({**RANK, "entite": "Z"}, rows)["verdict"] == "inverifiable"


def test_ranking_with_competing_values_is_nuanced():
    rows = [item("A", 30, "PreferredRank"), item("A", 15), item("B", 20)]
    assert judge_ranking(RANK, rows)["verdict"] == "nuance"


def test_service_failure_is_not_a_verdict_and_not_retried():
    class Down:
        calls = 0

        def query(self, query):
            Down.calls += 1
            raise ServiceUnavailable("panne")

    claims = [{"id": "A", "verification": SPEC}, {"id": "B", "verification": SPEC}]
    results = verify_all(claims, Down())
    assert [r["verdict"] for r in results.values()] == ["non_verifie"] * 2
    assert Down.calls == 1


def test_claims_file_needs_three_queries_at_most():
    claims = json.loads((ROOT / "data" / "claims_test.json").read_text(encoding="utf-8"))

    class Empty:
        queries = set()

        def query(self, query):
            Empty.queries.add(query)
            return {"rows": [], "fetched_at": "2000-01-01", "from_cache": True}

    results = verify_all(claims, Empty())
    assert len(Empty.queries) == 3
    assert {r["verdict"] for r in results.values()} == {"inverifiable"}
    assert ("Q243", "P2048") in set(entity_pairs(claims))


def test_square_kilometres_are_converted_without_normalized_value():
    spec = {**ref(unit="Q25343"), "valeur": 2_000_000, "symbole": "m²"}
    assert judge_value(spec, [row(2, unit="Q712226")])["verdict"] == "confirme"


def test_missing_year_shows_other_value_without_concluding():
    result = judge_value({**SPEC, "annee": 2026}, [row(100, date="2023-01-01")])
    assert result["verdict"] == "inverifiable"
    assert "autre période" in result["valeur"]


def test_difference():
    spec = {"gauche": ref("Q1"), "droite": ref("Q2"), "valeur": 19, "marge": 1, "symbole": "m"}
    rows = [row(343), row(330, "b", entity="Q2")]
    result = judge_difference(spec, rows)
    assert result["verdict"] == "infirme"
    assert any("dépassement" in note for note in result["incertitudes"])


def test_name_lookup_rejects_ambiguity():
    spec = {**SPEC, "nom": "objet"}
    one = {**row(100), "name": cell("objet")}
    assert judge_value(spec, [one])["verdict"] == "confirme"
    with pytest.raises(LookupError):
        judge_value(spec, [one, {**row(100, "b", entity="Q2"), "name": cell("objet")}])


def test_old_series_cannot_refute_a_claim_without_year():
    rows = [row(100, "a", date="2021-01-01"), row(80, "b", date="2019-01-01")]
    spec = {**SPEC, "valeur": 150, "consulte_en": 2026}
    result = judge_value(spec, rows)
    assert result["verdict"] == "inverifiable"
    assert "(valeur de 2021)" in result["valeur"] and "2021" in result["incertitudes"][0]
    assert judge_value({**spec, "valeur": 100}, rows)["verdict"] == "confirme"
    # 3 ans d'écart restent acceptés ; une mesure isolée non volatile infirme ; année citée.
    assert judge_value({**spec, "consulte_en": 2024}, rows)["verdict"] == "infirme"
    assert judge_value(spec, rows[:1])["verdict"] == "infirme"
    assert judge_value({**spec, "annee": 2021}, rows)["verdict"] == "infirme"


def test_numbers_and_tolerance_are_written_in_french():
    result = judge_value({**SPEC, "valeur": 4805.59, "tolerance": 0.0001}, [row(4805.59)])
    assert result["valeur"] == "4 805,59 m"
    assert "Écart relatif minimal : 0,00 % (tolérance : 0,01 %)." in result["incertitudes"]


def test_ranking_query_excludes_municipal_arrondissements_only():
    pattern = re.search(r'REGEX\(\?insee, "(.+?)"\)', queries.COMMUNES)[1]
    for code in ("75101", "75115", "75120", "13201", "13216", "69381", "69389"):
        assert re.search(pattern, code)
    for code in ("75056", "13055", "69123", "13202X", "97411"):
        assert not re.search(pattern, code)


def test_cached_ranking_contains_the_three_cities_and_no_arrondissement():
    rows = SparqlClient().query(queries.COMMUNES)["rows"]
    labels = [row["label"]["value"] for row in rows]
    assert {"Paris", "Marseille", "Lyon"} <= set(labels)
    assert not any("arrondissement" in label for label in labels)


@pytest.mark.parametrize("prop,claimed,verdict", [
    ("P1082", 150, "inverifiable"), ("P1174", 150, "inverifiable"), ("P1128", 150, "inverifiable"),
    ("P2048", 150, "infirme"), ("P1082", 200, "infirme"), ("P1082", 50, "infirme"),
])
def test_single_old_value_depends_on_volatility_and_size_of_gap(prop, claimed, verdict):
    old = {**row(100, date="2021-01-01"), "prop": cell("http://www.wikidata.org/prop/" + prop)}
    spec = {**SPEC, "propriete": prop, "valeur": claimed, "consulte_en": 2026}
    assert judge_value(spec, [old])["verdict"] == verdict
