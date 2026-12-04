"""Chaîne multi-étapes sur données fictives (aucun réseau)."""

import json

import pytest
import requests

from factcheck.chain import (claim_tolerance, federation_query, federation_values, read_official,
                             resolution_query, run_chain)
from factcheck.chain_run import BudgetExceeded, make_client, publish
from factcheck.client import ServiceUnavailable, SparqlClient, SparqlError
from factcheck.export_web import ROOT

SPEC = {"roles": {"principal": {"libelle": "Ville", "classe": "Q484170", "departement": "Dep"}},
        "propriete": "P1082", "unite": "Q199", "valeur": 100, "symbole": "habitants",
        "annee": 2023, "ecrit": "100"}


def cell(value):
    return {"value": value}


def found(*items):
    return [{"key": cell("X/principal"), "item": cell(item), "insee": cell("99999")} for item in items]


STATEMENT = {"entity": cell("Q5"), "prop": cell("P1082"), "label": cell("Ville"),
             "statement": cell("s"), "rank": cell("NormalRank"), "raw": cell("104"),
             "rawUnit": cell("Q199"), "date": cell("2023-01-01")}


CLASSES = {"Q484170": ["commune de France"], "Q6465": ["département français"]}


def labels(*wrong):
    return [{"class": cell(q), "label": cell("autre" if q in wrong else names[0])}
            for q, names in CLASSES.items()]


class Fake:
    """Répond dans l'ordre ; une exception dans la liste est levée."""

    def __init__(self, *answers):
        self.answers, self.queries = list(answers), []

    def query(self, query):
        self.queries.append(query)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return {"rows": answer, "fetched_at": "2026-12-04"}


YEARS = [{"year": cell("2023")}]
OFFICIAL = [{"code": cell("99999"), "year": cell("2023"), "value": cell("100")}]


@pytest.mark.parametrize("items", [(), ("Q5", "Q6")])
def test_zero_or_several_elements_are_unverifiable(items):
    client = Fake(labels(), found(*items))
    results, steps = run_chain({"X": SPEC}, client, CLASSES)
    assert results["X"]["verdict"] == "inverifiable"
    assert f"{len(items)} élément(s)" in results["X"]["incertitudes"][0]
    assert len(client.queries) == 2 and steps["declarations"] is None


def test_unique_element_is_judged_then_federated():
    client = Fake(labels(), found("Q5"), [STATEMENT], YEARS, OFFICIAL)
    results, steps = run_chain({"X": SPEC}, client, CLASSES)
    assert "SERVICE" in client.queries[-1] and "wd:Q5" in steps["declarations"]
    assert (steps["federation"], steps["couverture"]) == ("fédération", [2023])
    crossing = results["X"]["croisement"]
    assert (results["X"]["verdict"], crossing["verdict"], crossing["accord"]) == ("nuance", "confirme", False)
    assert crossing["ecarts_wikidata"] == [pytest.approx(0.04)]


@pytest.mark.parametrize("federated", [[], ServiceUnavailable("panne")])
def test_empty_or_failed_federation_is_said_and_keeps_the_verdict(federated):
    client = Fake(labels(), found("Q5"), [STATEMENT], YEARS, federated)
    results, steps = run_chain({"X": SPEC}, client, CLASSES)
    assert steps["federation"] == "pas de fédération"
    assert (results["X"]["verdict"], results["X"]["croisement"]) == ("nuance", None)


def test_wrong_class_is_reported_and_not_resolved():
    client = Fake(labels("Q484170"))
    results, steps = run_chain({"X": SPEC}, client, CLASSES)
    assert results["X"]["verdict"] == "inverifiable" and steps["classes_fausses"] == ["Q484170"]
    assert "par notre requête" in results["X"]["incertitudes"][0] and len(client.queries) == 1


def test_resolution_runs_in_two_lots_and_six_queries_at_most():
    other = [{**row, "key": cell("Y/principal")} for row in found("Q7")]
    client = Fake(labels(), found("Q5"), other, [STATEMENT], YEARS, OFFICIAL)
    _, steps = run_chain({"X": SPEC, "Y": SPEC}, client, CLASSES)
    assert len(steps["resolutions"]) == 2 and len(client.queries) == 6
    assert 'hint:optimizer "None"' in steps["resolutions"][0]
    query = steps["resolutions"][0]
    assert query.index("rdfs:label ?label") < query.index("wdt:P31/wdt:P279*")


def test_department_crossing_is_announced_absent():
    spec = {**SPEC, "roles": {"principal": {"libelle": "Ville", "classe": "Q6465"}}}
    client = Fake(labels(), found("Q5"), [STATEMENT])
    results, steps = run_chain({"X": spec}, client, CLASSES)
    assert steps["federation"] == "non tentée" and "absent" in results["X"]["croisement"]["statut"]


class Session:
    def __init__(self):
        self.calls = 0

    def post(self, *args, **kwargs):
        self.calls += 1
        raise requests.ConnectionError("fictif")


def test_no_retry_and_hard_limit_of_nine_sends(tmp_path):
    session = Session()
    client = make_client(True, data=tmp_path, session=session)
    client.sleep = lambda seconds: None
    for number in range(12):
        with pytest.raises(SparqlError):
            client.query(f"SELECT {number}")
    assert (client.max_retries, session.calls, client.session.count()) == (0, 9, 9)
    # Le compteur survit à un nouveau lancement.
    with pytest.raises(BudgetExceeded):
        make_client(True, data=tmp_path, session=session).session.post("x")


def test_published_verdicts_are_kept_beside_the_chain():
    table = publish({"A": {"verdict": "infirme"}, "B": {"verdict": "non_verifie"}},
                    {"A": {"verdict": "confirme"}, "B": {"verdict": "confirme"}})
    assert (table["A"]["verdict_publie"], table["A"]["divergence"]) == ("confirme", True)
    assert table["B"]["divergence"] is False


def test_missing_cache_leaves_claims_unrun(tmp_path):
    results, _ = run_chain({"X": SPEC}, SparqlClient(cache_dir=tmp_path, state_dir=tmp_path), CLASSES)
    assert results["X"]["verdict"] == "non_verifie"


def test_queries_name_the_class_department_and_endpoint():
    query = resolution_query({"X": SPEC})
    assert "wd:Q484170 ." in query and '"Dep"@fr' in query and '"Ville"@mul' in query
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


def test_every_class_used_has_expected_labels():
    specs = json.loads((ROOT / "data" / "resolution.json").read_text(encoding="utf-8"))
    classes = json.loads((ROOT / "data" / "classes.json").read_text(encoding="utf-8"))
    used = {ref["classe"] for spec in specs.values() for ref in spec["roles"].values()}
    assert used | {"Q6465"} <= set(classes)
