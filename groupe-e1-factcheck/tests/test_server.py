"""Analyse des phrases et API locale (aucun appel à Wikidata)."""

import json
import threading
import urllib.error
import urllib.request

import pytest

from factcheck.client import SparqlClient
from factcheck.parse import parse
from factcheck.server import BadRequest, make_server, verify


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
