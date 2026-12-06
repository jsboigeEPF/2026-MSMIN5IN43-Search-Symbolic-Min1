"""Tests du moissonneur OMDb (lot B). Aucun appel réseau : requests.get est remplacé."""
import json
import shutil
from pathlib import Path

import pytest

from provenance.claims import EX, read_jsonl, validate
from provenance.harvest import omdb

FIXTURES = Path(__file__).parent / "fixtures" / "omdb"
PARASITE = {"imdb_id": "tt6751668", "qid": "Q61448040", "title": "Parasite", "enwiki": "Parasite (2019 film)"}
ROMA = {"imdb_id": "tt6155172", "qid": "Q27959455", "title": "Roma", "enwiki": "Roma (2018 film)"}


class FakeResponse:
    def __init__(self, data, status=200):
        self.data, self.status_code = data, status

    def json(self):
        return self.data

    def raise_for_status(self):
        pass


@pytest.fixture
def no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("appel réseau interdit dans ce test")
    monkeypatch.setattr(omdb.requests, "get", forbidden)


@pytest.fixture
def fake_api(monkeypatch):
    """Remplace OMDb : `responses[imdb_id]` est renvoyé, et chaque appel est noté dans `calls`."""
    responses, calls = {}, []

    def get(url, params, timeout):
        calls.append(params["i"])
        return FakeResponse(responses[params["i"]])
    monkeypatch.setattr(omdb.requests, "get", get)
    monkeypatch.setattr(omdb, "PAUSE", 0)
    return responses, calls


def entry(**response):
    return {"as_of": "2026-12-07T10:10:00Z", "response": {"imdbID": "tt6751668", "Response": "True", **response}}


def test_parse_parasite():
    claims = omdb.parse("tt6751668", json.loads((FIXTURES / "tt6751668.json").read_text()))
    for c in claims:
        validate(c)
    got = {(c["property"], c["value"], c["method"]) for c in claims}
    assert got == {
        ("runtime", "132", "structured_field"),
        ("releaseYear", "2019", "structured_field"),
        ("director", EX + "person_bong_joon_ho", "structured_field"),
        ("oscarsWon", "4", "free_text_regex"),
    }
    assert {c["source"] for c in claims} == {"omdb"}
    assert {c["as_of"] for c in claims} == {"2026-12-06T18:02:10Z"}  # date de la vraie requête


@pytest.mark.parametrize("awards, expected", [
    ("Won 4 Oscars. 310 wins & 271 nominations total", 4),
    ("Won 1 Oscar. 5 wins & 12 nominations total", 1),
    ("Nominated for 2 Oscars. 10 wins & 40 nominations total", 0),
    ("Nominated for 1 Oscar. 3 wins", 0),
    ("Won 2 BAFTA Awards. 12 wins & 30 nominations total", None),
    ("12 wins & 30 nominations", None),
    ("N/A", None),
    ("", None),
])
def test_oscars_won(awards, expected):
    assert omdb.oscars_won(awards) == expected


def test_parse_ignore_les_champs_absents():
    claims = omdb.parse("tt6751668", entry(Year="2019", Runtime="N/A", Director="N/A", Awards="N/A"))
    assert [(c["property"], c["value"]) for c in claims] == [("releaseYear", "2019")]


def test_parse_plusieurs_realisateurs():
    claims = omdb.parse("tt6751668", entry(Director="Joel Coen, Ethan Coen"))
    assert {c["value"] for c in claims} == {EX + "person_joel_coen", EX + "person_ethan_coen"}


def test_parse_refuse_une_reponse_pour_un_autre_film():
    with pytest.raises(omdb.FilmUnavailable):
        omdb.parse("tt0000001", entry(Year="2019"))


def test_harvest_hors_ligne_depuis_le_cache(no_network):
    claims = omdb.harvest([PARASITE, ROMA], key=None, cache=FIXTURES)
    assert {c["entity_id"] for c in claims} == {"tt6751668", "tt6155172"}
    assert ("tt6155172", "oscarsWon", "3") in {(c["entity_id"], c["property"], c["value"]) for c in claims}


def test_harvest_sans_cle_ni_cache_echoue_clairement(no_network, tmp_path, monkeypatch):
    monkeypatch.setattr(omdb, "api_key", lambda: None)  # ignorer le .env de la machine
    with pytest.raises(RuntimeError, match="OMDB_API_KEY"):
        omdb.harvest([PARASITE], key=None, cache=tmp_path)


def test_fetch_met_en_cache_et_ne_redemande_pas(fake_api, tmp_path):
    responses, calls = fake_api
    responses["tt6751668"] = entry(Year="2019")["response"]
    first = omdb.fetch("tt6751668", "cle", tmp_path)
    second = omdb.fetch("tt6751668", "cle", tmp_path)
    assert calls == ["tt6751668"]
    assert first == second and first["response"]["Year"] == "2019"
    validate({"entity_id": "tt6751668", "property": "releaseYear", "value": "2019", "source": "omdb",
              "as_of": first["as_of"], "method": "structured_field", "source_revision": None})


def test_film_inconnu_saute_sans_cache(fake_api, tmp_path):
    responses, _ = fake_api
    responses["tt0000001"] = {"Response": "False", "Error": "Incorrect IMDb ID."}
    responses["tt6751668"] = entry(Year="2019")["response"]
    claims = omdb.harvest([{"imdb_id": "tt0000001"}, PARASITE], key="cle", cache=tmp_path)
    assert {c["entity_id"] for c in claims} == {"tt6751668"}
    assert not (tmp_path / "tt0000001.json").exists()


@pytest.mark.parametrize("error", ["Invalid API key!", "Request limit reached!"])
def test_cle_refusee_ou_quota_arrete_tout(fake_api, tmp_path, error):
    responses, _ = fake_api
    responses["tt6751668"] = {"Response": "False", "Error": error}
    with pytest.raises(RuntimeError, match=error.rstrip("!")):
        omdb.harvest([PARASITE, ROMA], key="cle", cache=tmp_path)


def test_main_ecrit_un_jsonl_conforme(no_network, tmp_path, capsys):
    films = tmp_path / "films.csv"
    films.write_text("imdb_id,qid,title,enwiki\ntt6751668,Q61448040,Parasite,Parasite (2019 film)\n"
                     "tt6155172,Q27959455,Roma,Roma (2018 film)\n", encoding="utf-8")
    cache = tmp_path / "cache"
    shutil.copytree(FIXTURES, cache)
    out = tmp_path / "claims" / "omdb.jsonl"
    omdb.main(["--films", str(films), "--out", str(out), "--cache", str(cache)])
    assert len(read_jsonl(out)) == 8
    assert "films 100%" in capsys.readouterr().out


@pytest.mark.parametrize("failure", [
    omdb.requests.ConnectionError("Max retries exceeded with url: /?i=tt6751668&apikey=CLE_SECRETE"),
    omdb.requests.Timeout("Read timed out. (url: /?apikey=CLE_SECRETE)"),
    ValueError("réponse HTML illisible"),  # page d'erreur au lieu de JSON
])
def test_coupure_reseau_n_affiche_jamais_la_cle(monkeypatch, tmp_path, capsys, failure):
    def get(url, params, timeout):
        if isinstance(failure, ValueError):
            return type("Html", (), {"json": lambda self: (_ for _ in ()).throw(failure)})()
        raise failure
    monkeypatch.setattr(omdb.requests, "get", get)
    monkeypatch.setattr(omdb, "api_key", lambda: "CLE_SECRETE")
    with pytest.raises(RuntimeError) as error:
        omdb.fetch("tt6751668", "CLE_SECRETE", tmp_path)
    assert "CLE_SECRETE" not in str(error.value)
    assert error.value.__cause__ is None and error.value.__suppress_context__  # rien dans la trace
    films = tmp_path / "films.csv"
    films.write_text("imdb_id,qid,title,enwiki\ntt6751668,Q61448040,Parasite,Parasite (2019 film)\n", encoding="utf-8")
    with pytest.raises(SystemExit) as stop:
        omdb.main(["--films", str(films), "--out", str(tmp_path / "out.jsonl"), "--cache", str(tmp_path / "c")])
    assert "CLE_SECRETE" not in str(stop.value) + capsys.readouterr().err
