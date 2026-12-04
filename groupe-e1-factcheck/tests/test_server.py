"""Analyse des phrases et API locale (aucun appel à Wikidata)."""

import json
import threading
import urllib.error
import urllib.request

import pytest

from factcheck.client import SparqlClient
from factcheck.parse import parse
from factcheck.server import BadRequest, make_server, understand, verify


@pytest.mark.parametrize("sentence,subject,prop,value,year", [
    ("La tour Eiffel mesure 330 m.", "tour Eiffel", "hauteur", 330, None),
    ("Le mont Blanc culmine à 4 810 m.", "mont Blanc", "altitude", 4810, None),
    ("La France compte 69,1 millions d'habitants au 1er janvier 2026.", "France", "population", 69_100_000, 2026),
    ("En 2020, Lyon comptait 522 228 habitants.", "Lyon", "population", 522_228, 2020),
    ("Le Louvre a reçu 8,7 millions de visiteurs en 2024.", "Louvre", "visiteurs", 8_700_000, 2024),
    ("La superficie de la France est de 643 801 km².", "France", "superficie", 643_801, None),
])
def test_parse(sentence, subject, prop, value, year):
    found = parse(sentence)
    assert (found["sujet"], found["propriete"], found["valeur"], found["annee"]) == (subject, prop, value, year)


def test_sentence_without_figure():
    assert parse("Paris est une belle ville.")["valeur"] is None


@pytest.mark.parametrize("change", [{"entite": "Q1 } UNION {"}, {"propriete": "P1"},
                                    {"valeur": -1}, {"valeur": "330"}, {"annee": "2020"}])
def test_invalid_input_is_rejected_before_any_query(change):
    body = {"entite": "Q243", "libelle": "tour Eiffel", "propriete": "hauteur", "valeur": 330, **change}
    with pytest.raises(BadRequest):
        verify(None, body)


@pytest.fixture
def url(tmp_path):
    server = make_server(SparqlClient(cache_dir=tmp_path, state_dir=tmp_path), port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def status(url, data=None, headers=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data, headers or {})) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def test_api(url):
    body = json.dumps({"phrase": "La tour Eiffel mesure 330 m."}).encode()
    assert status(url + "/api/etat") == 200
    assert status(url + "/") == status(url + "/results.js") == 200
    assert status(url + "/api/comprendre", body, {"Content-Type": "application/json"}) == 503  # hors ligne
    assert status(url + "/api/comprendre", body, {"Content-Type": "text/plain"}) == 403
    assert status(url + "/api/etat", headers={"Host": "exemple.org"}) == 403
    assert status(url + "/../../data/results.json") == 404


@pytest.mark.parametrize("sentence", [
    "La tour Eiffel ne mesure pas 330 m.",
    "La tour Eiffel mesure au moins 330 m.",
    "Lyon compte plus de 500 000 habitants.",
    "La population de Lyon est de moins de 500 000 habitants.",
    "La tour Eiffel a été inaugurée avant 1890.",
    "La population de Lyon a augmenté de 5 000 habitants.",
    "La tour Eiffel, inaugurée en 1889, mesure 330 m.",
    "La Première Guerre mondiale, commencée en 1914, s'est terminée en 1918.",
    "Jules César est né en 100 av. J.-C.",
    "La tour Eiffel a été inaugurée il y a 130 ans.",
    "La guerre a duré 4 ans.",
    "La tour Eiffel mesure 1083 pieds.",
    "Le nombre d'atomes dans l'univers est de 8 milliards.",
    "La tour Eiffel mesure 330.",
    "Le viaduc de Millau mesure 2460 m.",
    "La mer Morte est à une altitude de -430 m.",
    "L'Inde compte 1.429 milliard d'habitants.",
])
def test_refused_sentences(sentence):
    found = parse(sentence)
    assert found["refus"] and found["propriete"] is None and found["valeur"] is None


@pytest.mark.parametrize("sentence,prop,value,year", [
    ("La France compte 68.6 millions d'habitants.", "population", 68_600_000, None),
    ("La France compte 68,6 M d'habitants.", "population", 68_600_000, None),
    ("L'Inde compte 1,4 Md d'habitants.", "population", 1_400_000_000, None),
    ("La tour Eiffel mesure 33000 cm.", "hauteur", 330, None),
    ("La tour Eiffel mesure 0,33 km de haut.", "hauteur", 330, None),
    ("La Loire fait 1006 kilomètres.", "longueur", 1006, None),
    ("Le pont de Normandie a une longueur de 2141 m.", "longueur", 2.141, None),
    ("La superficie de Paris est de 10540 hectares.", "superficie", 105.4, None),
    ("La superficie du Vatican est de 440 000 m².", "superficie", 0.44, None),
    ("Le Louvre a reçu 8,7 millions de visiteurs durant l'année 2024.", "visiteurs", 8_700_000, 2024),
    ("Lyon compte près de 520 000 habitants.", "population", 520_000, None),
])
def test_units_and_notations(sentence, prop, value, year):
    found = parse(sentence)
    assert found["refus"] is None
    assert (found["propriete"], found["valeur"], found["annee"]) == (prop, value, year)


def test_refusal_is_applied_by_the_server():
    sentence = "La tour Eiffel ne mesure pas 330 m."
    # Client None : aucune recherche ni requête ne doit être tentée.
    answer = understand(None, {"phrase": sentence})
    assert answer["refus"] and answer["candidats"] == []
    body = {"phrase": sentence, "entite": "Q243", "libelle": "tour Eiffel",
            "propriete": "hauteur", "valeur": 330}
    for change in ({}, {"phrase": ""}):
        with pytest.raises(BadRequest):
            verify(None, {**body, **change})


def test_answer_states_what_was_checked():
    class Empty:
        def query(self, query):
            return {"rows": [], "fetched_at": "2026-12-04", "from_cache": True}

    body = {"phrase": "La tour Eiffel mesure 330 m.", "entite": "Q243", "libelle": "tour Eiffel",
            "propriete": "hauteur", "valeur": 330, "annee": None}
    checked = verify(Empty(), body)["verifie"]
    assert (checked["entite"], checked["pid"], checked["valeur"], checked["unite"], checked["annee"]) == (
        "Q243", ["P2048"], 330, "m", None)
