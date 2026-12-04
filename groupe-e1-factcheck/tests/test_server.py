"""Analyse des phrases et API locale (aucun appel à Wikidata)."""

import json
import socket
import threading
import urllib.error
import urllib.request

import pytest

from factcheck import queries
from factcheck.client import SparqlClient
from factcheck.export_web import ROOT
from factcheck.parse import parse
from factcheck.server import BadRequest, Handler, make_server, understand, verify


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


VALID = {"phrase": "La tour Eiffel mesure 330 m.", "entite": "Q243", "libelle": "tour Eiffel",
         "propriete": "hauteur", "valeur": 330}


@pytest.mark.parametrize("body", [
    json.dumps({**VALID, "valeur": 10 ** 400}).encode(),
    json.dumps({**VALID, "propriete": []}).encode(),
    '{"phrase": "été"}'.encode("latin-1"),
    b"[" * 3000,
    b"pas du json",
])
def test_malformed_input_gets_a_400(url, body):
    assert status(url + "/api/verifier", body, {"Content-Type": "application/json"}) == 400


def raw(url, request):
    with socket.create_connection(("127.0.0.1", int(url.rsplit(":", 1)[1])), timeout=5) as link:
        link.sendall(request)
        return link.recv(4096)


HEAD = b"POST /api/verifier HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\n"


def test_non_numeric_content_length(url):
    assert b"400" in raw(url, HEAD + b"Content-Length: abc\r\n\r\n").split(b"\r\n")[0]


def test_incomplete_body_times_out(url, monkeypatch):
    monkeypatch.setattr(Handler, "timeout", 0.2)
    assert b"400" in raw(url, HEAD + b"Content-Length: 50\r\n\r\n{").split(b"\r\n")[0]


def test_cached_answer_does_not_wait_for_the_network_lock(tmp_path):
    client = SparqlClient(cache_dir=tmp_path, state_dir=tmp_path, online=True)
    query = queries.entity_query([("Q243", "P2048")])
    client._write_json(client.cache_path(query), {"rows": [], "fetched_at": "2026-12-04"})
    server = make_server(client, port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with Handler.lock:  # une requête réseau est « en cours »
            assert status(f"http://127.0.0.1:{server.server_port}/api/verifier",
                          json.dumps(VALID).encode(), {"Content-Type": "application/json"}) == 200
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.parametrize("sentence", [
    "La tour Montparnasse culmine sous les 200 m.",
    "La tour Montparnasse mesure à peine 210 m.",
    "La ville a vu sa population croître de 3 000 habitants.",
    "Le Louvre attire 9 millions de visiteurs chaque année.",
    "Les deux tiers des 8 000 habitants travaillent.",
])
def test_holes_found_by_the_control_set(sentence):
    assert parse(sentence)["refus"]


@pytest.mark.parametrize("sentence,prop,year", [
    ("A1", "altitude", 2026), ("A2", "population", 2026), ("A3", "visiteurs", 2024),
    ("A4", "population", 2023), ("A5", "population", None), ("A7", "hauteur", None),
    ("A8", "population", 2020),
])
def test_real_claim_texts_are_still_read(sentence, prop, year):
    claims = json.loads((ROOT / "data" / "claims_real.json").read_text(encoding="utf-8"))
    found = parse(next(c["texte"] for c in claims if c["id"] == sentence))
    assert (found["refus"], found["propriete"], found["annee"]) == (None, prop, year)


def test_refusal_shows_accepted_wordings():
    assert "Formulations acceptées" in parse("Lyon compte 5 000 nouveaux habitants.")["refus"]


@pytest.mark.parametrize("sentence", ["Même Lyon compte 5 habitants.", "Info Lyon compte 5 habitants.",
                                      "Étudiants de Lyon a 5 000 habitants."])
def test_leading_word_is_not_absorbed_by_the_subject(sentence):
    assert parse(sentence)["refus"]


@pytest.mark.parametrize("sentence,subject,prop", [
    ("Les États-Unis comptent 335 millions d'habitants.", "États-Unis", "population"),
    ("Les Pays-Bas comptent 18 millions d'habitants.", "Pays-Bas", "population"),
    ("La France compte aujourd'hui 68 millions d'habitants.", "France", "population"),
    ("La statue de la Liberté a été inaugurée en 1886.", "statue de la Liberté", "ouverture"),
    ("Le mur de Berlin a été construit en 1961.", "mur de Berlin", "creation"),
    ("L'université de Bologne a été fondée en 1088.", "université de Bologne", "creation"),
    ("La chute du mur de Berlin a eu lieu en 1989.", "chute du mur de Berlin", "evenement"),
])
def test_correct_sentences_are_not_refused(sentence, subject, prop):
    found = parse(sentence)
    assert (found["refus"], found["sujet"], found["propriete"]) == (None, subject, prop)


@pytest.mark.parametrize("sentence", [
    "Les étudiants de Lyon comptent 5 000 habitants.",
    "Les Parisiens de Paris comptent 5 habitants.",
    "La France compte aujourd'hui 68 millions d'habitants en 2000.",
    "La chute de Lyon compte 5 000 habitants.",
    "Le mur de Berlin mesure 4 m.",
])
def test_new_wordings_open_no_hole(sentence):
    assert parse(sentence)["refus"]


def test_metropolitan_perimeter_is_kept_and_never_refutes():
    sentence = "Jakarta compte près de 42 millions d'habitants dans son aire métropolitaine."
    found = parse(sentence)
    assert (found["sujet"], found["perimetre"]) == ("Jakarta", "dans son aire métropolitaine")

    class City:
        def query(self, query):
            cell = lambda value: {"value": value}
            return {"fetched_at": "2026-12-04", "rows": [{
                "entity": cell("Q3630"), "prop": cell("P1082"), "label": cell("Jakarta"),
                "statement": cell("s"), "rank": cell("NormalRank"), "raw": cell("10000000"),
                "rawUnit": cell("Q199")}]}

    answer = verify(City(), {"phrase": sentence, "entite": "Q3630", "libelle": "Jakarta",
                             "propriete": "population", "valeur": 42_000_000, "approximatif": True})
    assert answer["verdict"] == "inverifiable"
    assert "périmètre" in answer["incertitudes"][0]


@pytest.mark.parametrize("sentence", [
    "La tour Eiffel mesurait 312 m.",
    "Lyon comptait 500 000 habitants.",
    "L'Inde comptera 2 milliards d'habitants.",
    "Le mont Blanc culminait à 4 807 m.",
    "La superficie de la France était de 643 801 km².",
    "Le mont Blanc a été mesuré à 4 807 m.",
])
def test_past_or_future_without_year_is_refused(sentence):
    assert "sans année" in parse(sentence)["refus"]


def test_past_with_year_is_still_read():
    assert parse("En 2020, Lyon comptait 522 228 habitants.")["annee"] == 2020


@pytest.mark.parametrize("sentence", [
    "Peut-être Lyon compte 500 000 habitants.",
    "Le Figaro Dément Que Lyon compte 500 000 habitants.",
    "La Femme de Paris compte 5 habitants.",
    "Les Jeunes comptent 5 000 habitants.",
    "Paris Hors Banlieue compte 2 millions d'habitants.",
    "Le Nord de la France compte 6 millions d'habitants.",
    "L'Everest mesure 8 849 m.",
    "Le Kilimandjaro mesure 5 895 m.",
])
def test_qualifiers_and_ambiguous_heights_are_refused(sentence):
    assert parse(sentence)["refus"]


class NoData:
    def query(self, query):
        return {"rows": [], "fetched_at": "2026-12-04", "from_cache": True}


@pytest.mark.parametrize("change,word", [
    ({"valeur": 300}, "valeur"), ({"propriete": "altitude"}, "propriété"),
    ({"annee": 2000}, "année"), ({"approximatif": True}, "approximatif"),
    ({"libelle": "mont Blanc"}, "entité"),
])
def test_corrected_fields_are_reported(change, word):
    answer = verify(NoData(), {**VALID, **change})
    assert len(answer["ecarts"]) == 1 and word in answer["ecarts"][0]


def test_faithful_fields_and_partial_entity_name():
    answer = verify(NoData(), VALID)
    assert (answer["ecarts"], answer["avertissement_entite"]) == ([], None)
    other = verify(NoData(), {**VALID, "libelle": "Gustave Eiffel"})
    assert other["ecarts"] == [] and "Gustave Eiffel" in other["avertissement_entite"]


@pytest.mark.parametrize("value", [2_100_000, 2_200_000, 9_000_000])
def test_unchecked_perimeter_gives_no_verdict_at_all(value):
    class City:
        def query(self, query):
            cell = lambda v: {"value": v}
            return {"fetched_at": "2026-12-04", "rows": [{
                "entity": cell("Q90"), "prop": cell("P1082"), "label": cell("Paris"),
                "statement": cell("s"), "rank": cell("NormalRank"), "raw": cell("2100000"),
                "rawUnit": cell("Q199")}]}

    sentence = f"Paris compte {value} habitants dans son aire métropolitaine."
    answer = verify(City(), {"phrase": sentence, "entite": "Q90", "libelle": "Paris",
                             "propriete": "population", "valeur": value})
    assert answer["verdict"] == "inverifiable"


@pytest.mark.parametrize("sentence,prop,value,label", [
    ("La tour Montparnasse mesure 330 m.", "hauteur", 330, "tour Eiffel"),
    ("Le mont Blanc culmine à 4478 m.", "altitude", 4478, "mont Cervin"),
    ("La tour Eiffel mesure 330 m.", "hauteur", 330, "pont Eiffel"),
])
def test_another_entity_sharing_a_generic_noun_is_not_judged(sentence, prop, value, label):
    answer = verify(NoData(), {"phrase": sentence, "entite": "Q1", "libelle": label,
                               "propriete": prop, "valeur": value})
    assert any(gap.startswith("entité") for gap in answer["ecarts"])


@pytest.mark.parametrize("sentence,label", [
    ("La Corée compte 51 millions d'habitants.", "Corée du Nord"),
    ("Le Louvre compte 51 millions d'habitants.", "musée du Louvre"),
])
def test_partial_entity_name_is_flagged(sentence, label):
    answer = verify(NoData(), {"phrase": sentence, "entite": "Q1", "libelle": label,
                               "propriete": "population", "valeur": 51_000_000})
    assert answer["ecarts"] == [] and answer["avertissement_entite"]


@pytest.mark.parametrize("sentence,subject,prop", [
    ("La cathédrale Notre-Dame de Paris mesure 96 m de haut.", "cathédrale Notre-Dame de Paris", "hauteur"),
    ("La basilique Saint-Pierre de Rome mesure 136 m de haut.", "basilique Saint-Pierre de Rome", "hauteur"),
    ("La Corée du Sud compte 51 millions d'habitants.", "Corée du Sud", "population"),
    ("L'Afrique du Sud compte 60 millions d'habitants.", "Afrique du Sud", "population"),
    ("La Côte d'Ivoire compte 29 millions d'habitants.", "Côte d'Ivoire", "population"),
    ("Le Centre Pompidou mesure 42 m de haut.", "Centre Pompidou", "hauteur"),
    ("Le Puy de Dôme culmine à 1465 m.", "Puy de Dôme", "altitude"),
    ("La Joconde de Vinci a été créée en 1503.", "Joconde de Vinci", "creation"),
])
def test_proper_names_are_not_refused(sentence, subject, prop):
    found = parse(sentence)
    assert (found["refus"], found["sujet"], found["propriete"]) == (None, subject, prop)


def test_perimeter_followed_by_a_year():
    found = parse("Jakarta compte 42 millions d'habitants dans son aire métropolitaine en 2025.")
    assert (found["sujet"], found["annee"], found["perimetre"]) == (
        "Jakarta", 2025, "dans son aire métropolitaine")


@pytest.mark.parametrize("sentence", [
    "Autrefois Lyon compte 500 000 habitants.",
    "Jadis la France compte 30 millions d'habitants.",
    "Autrefois, Lyon comptait 500 000 habitants en 1900.",
    "Le Sud de la France compte 6 millions d'habitants.",
    "Le Centre de Lyon compte 5 000 habitants.",
])
def test_old_times_and_leading_cardinal_points_are_refused(sentence):
    assert parse(sentence)["refus"]
