"""Chaîne multi-étapes sur données fictives (aucun réseau)."""

import json

import pytest

from factcheck.chain import (claim_tolerance, federation_query, federation_values, read_official,
                             resolution_query, run_chain)
from factcheck.client import SparqlClient
from factcheck.export_web import ROOT

SPEC = {"roles": {"principal": {"libelle": "Ville", "classe": "Q1", "departement": "Dep"}},
        "propriete": "P1082", "unite": "Q199", "valeur": 100, "symbole": "habitants",
        "annee": 2023, "ecrit": "100"}


def cell(value):
    return {"value": value}


def found(*items):
    return [{"key": cell("X/principal"), "item": cell(item), "insee": cell("99999")} for item in items]


STATEMENT = {"entity": cell("Q5"), "prop": cell("P1082"), "label": cell("Ville"),
             "statement": cell("s"), "rank": cell("NormalRank"), "raw": cell("104"),
             "rawUnit": cell("Q199"), "date": cell("2023-01-01")}


class Fake:
    def __init__(self, *answers):
        self.answers, self.queries = list(answers), []

    def query(self, query):
        self.queries.append(query)
        return {"rows": self.answers.pop(0), "fetched_at": "2026-12-04"}


@pytest.mark.parametrize("items", [(), ("Q5", "Q6")])
def test_zero_or_several_elements_are_unverifiable(items):
    client = Fake(found(*items))
    results, steps = run_chain({"X": SPEC}, client)
    assert results["X"]["verdict"] == "inverifiable"
    assert f"{len(items)} élément(s)" in results["X"]["incertitudes"][0]
    assert len(client.queries) == 1 and steps["declarations"] is None


def test_unique_element_is_judged_then_crossed():
    client = Fake(found("Q5"), [STATEMENT])
    results, steps = run_chain({"X": SPEC}, client, {("99999", 2023): (100.0, "fichier fictif")})
    assert steps["elements"] == {"X/principal": ["Q5"]} and "wd:Q5" in steps["declarations"]
    crossing = results["X"]["croisement"]
    assert (results["X"]["verdict"], crossing["verdict"], crossing["accord"]) == ("nuance", "confirme", False)
    assert crossing["ecarts_wikidata"] == [pytest.approx(0.04)]


def test_missing_cache_leaves_claims_unrun(tmp_path):
    results, _ = run_chain({"X": SPEC}, SparqlClient(cache_dir=tmp_path, state_dir=tmp_path))
    assert results["X"]["verdict"] == "non_verifie"


def test_queries_name_the_class_department_and_endpoint():
    query = resolution_query({"X": SPEC})
    assert "wd:Q1 ." in query and '"Dep"@fr' in query and '"Ville"@mul' in query
    federated = federation_query([("69123", 2020)])
    assert "SERVICE <http://rdf.insee.fr/sparql>" in federated and '"69123"^^xsd:token 2020' in federated


def test_empty_result_is_not_called_a_federation():
    assert federation_values([]) == ("pas de fédération", {})
    row = {"code": cell("1"), "year": cell("2020"), "value": cell("5")}
    assert federation_values([row]) == ("fédération", {("1", 2020): 5.0})


def test_official_file_is_read_by_script(tmp_path):
    path = tmp_path / "pop.csv"
    path.write_text("code;pop\n01;1 234\n02;\n", encoding="utf-8")
    assert read_official(path, "code", "pop") == {"01": 1234.0}
    path.write_text("code;pop\n01;1\n01;2\n", encoding="utf-8")
    with pytest.raises(ValueError):
        read_official(path, "code", "pop")


def test_resolution_is_written_for_at_least_eight_figured_claims():
    specs = json.loads((ROOT / "data" / "resolution.json").read_text(encoding="utf-8"))
    real = json.loads((ROOT / "data" / "claims_real.json").read_text(encoding="utf-8"))
    assert len(specs) >= 8 and resolution_query(specs)
    for claim in real:  # A1 à A10 gardent leur valeur et leur tolérance
        check, spec = claim["verification"], specs.get(claim["id"])
        if spec:
            assert spec["valeur"] == check["valeur"] and spec.get("annee") == check.get("annee")
            assert claim_tolerance(spec) == check.get("tolerance", 0.005)
