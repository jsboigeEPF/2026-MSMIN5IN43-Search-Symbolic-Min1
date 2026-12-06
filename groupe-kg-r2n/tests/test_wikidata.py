"""Tests du moissonneur Wikidata (lot A). Aucun appel réseau : requests.get est remplacé.

fixtures/wikidata/entities.json : vraies fiches Wikidata (CC0, 6 décembre 2026) de Parasite et d'Oppenheimer,
réduites aux champs que lit le moissonneur. On n'a gardé que leurs Oscars et un seul autre prix.
"""
import json
from pathlib import Path

import pytest
from pyoxigraph import Store

from provenance import build, queries
from provenance.claims import EX, read_jsonl
from provenance.harvest import wikidata

ENTITIES = json.loads((Path(__file__).parent / "fixtures/wikidata/entities.json").read_text(encoding="utf-8"))
PARASITE = {"imdb_id": "tt6751668", "qid": "Q61448040", "title": "Parasite", "enwiki": "Parasite (2019 film)"}
OPPENHEIMER = {"imdb_id": "tt15398776", "qid": "Q108839994", "title": "Oppenheimer", "enwiki": "Oppenheimer (film)"}
MINUTE, SECOND = "Q7727", "Q11574"


def revision(qid, revid, timestamp, **claims):
    """Ancienne révision d'une fiche, au format de l'API : la fiche d'aujourd'hui, avec d'autres valeurs."""
    entity = {"id": qid, "claims": {**ENTITIES[qid]["claims"], **claims}}
    return {"revid": revid, "timestamp": timestamp, "slots": {"main": {"content": json.dumps(entity)}}}


@pytest.fixture
def past():
    """{qid: révision} que renvoie la fausse API pour une date passée."""
    return {}


@pytest.fixture
def fake_api(monkeypatch, past):
    """Remplace Wikidata par `entities` ; chaque appel est noté dans `calls` (liste de QID)."""
    entities, calls = dict(ENTITIES), []

    class Response:
        status_code = 200

        def __init__(self, data):
            self.data = data

        def json(self):
            return self.data

        def raise_for_status(self):
            pass

    def get(url, params, headers, timeout):
        if params["action"] == "query":  # une fiche à une date passée
            calls.append((params["titles"], params["rvstart"]))
            revisions = {"revisions": [past[params["titles"]]]} if params["titles"] in past else {}
            return Response({"query": {"pages": [{"title": params["titles"], **revisions}]}})
        qids = params["ids"].split("|")
        calls.append(qids)
        return Response({"entities": {q: entities.get(q, {"id": q, "missing": ""}) for q in qids}})
    monkeypatch.setattr(wikidata.requests, "get", get)
    monkeypatch.setattr(wikidata, "PAUSE", 0)
    return entities, calls


def statement(value, rank="normal"):
    return {"rank": rank, "mainsnak": {"snaktype": "value", "datavalue": {"value": value}}}


def duration(amount, unit, rank="normal"):
    return statement({"amount": f"+{amount}", "unit": f"http://www.wikidata.org/entity/{unit}"}, rank)


def date(day, precision=11, rank="normal"):
    return statement({"time": f"+{day}T00:00:00Z", "precision": precision}, rank)


def facts(claims):
    return {(c["property"], c["value"]) for c in claims}


def test_parasite(fake_api, tmp_path):
    claims = wikidata.harvest([PARASITE], cache=tmp_path)
    assert facts(claims) == {
        ("runtime", "132"), ("releaseYear", "2019"), ("oscarsWon", "4"),
        ("director", EX + "person_bong_joon_ho"), ("award", EX + "OscarBestPicture"),
    }
    assert {(c["source"], c["method"]) for c in claims} == {("wikidata", "structured_field")}
    assert {c["source_revision"] for c in claims} == {str(ENTITIES["Q61448040"]["lastrevid"])}
    assert len({c["as_of"] for c in claims}) == 1  # une seule date par film


def test_oppenheimer_secondes_nom_multilingue_et_oscars_manquants(fake_api, tmp_path):
    got = facts(wikidata.harvest([OPPENHEIMER], cache=tmp_path))
    assert ("runtime", "180") in got  # 10 809 secondes sur Wikidata
    assert ("director", EX + "person_christopher_nolan") in got  # pas de libellé anglais, seulement « mul »
    assert ("oscarsWon", "4") in got  # 7 en réalité : on rapporte ce que dit la source


@pytest.mark.parametrize("statements, expected", [
    ([duration(201, MINUTE), duration(250, MINUTE)], {201, 250}),  # plusieurs versions : on garde tout
    ([duration(180, MINUTE), duration(10809, SECOND)], {180}),  # même durée en minutes et en secondes
    ([duration(90, MINUTE), duration(95, MINUTE, "preferred")], {95}),
    ([duration(90, MINUTE, "deprecated")], set()),
    ([duration(3, "Q573")], set()),  # unité inattendue (jour)
    ([], set()),
])
def test_runtimes(statements, expected):
    assert wikidata.runtimes({"claims": {"P2047": statements}}) == expected


@pytest.mark.parametrize("statements, expected", [
    ([date("2005-05-06"), date("2004-09-10")], 2004),  # festival avant la sortie en salle
    ([date("2005-05-06", rank="preferred"), date("2004-09-10")], 2004),  # même si la salle est « preferred »
    ([date("2000-00-00", precision=8), date("2004-00-00", precision=9)], 2004),  # « années 2000 » n'est pas une année
    ([], None),
])
def test_release_year(statements, expected):
    assert wikidata.release_year({"claims": {"P577": statements}}) == expected


def test_film_sans_oscar_vaut_zero(fake_api, tmp_path):
    entities, _ = fake_api
    entities["Q1"] = {"id": "Q1", "lastrevid": 1, "claims": {"P345": [statement("tt0000001")]}}
    claims = wikidata.harvest([{"imdb_id": "tt0000001", "qid": "Q1"}], cache=tmp_path)
    assert facts(claims) == {("oscarsWon", "0")}


def test_film_inconnu_ou_mauvais_identifiant_ignore(fake_api, tmp_path, capsys):
    films = [{**OPPENHEIMER, "imdb_id": "tt0000001"}, {"imdb_id": "tt0000002", "qid": "Q404"}, PARASITE]
    assert {c["entity_id"] for c in wikidata.harvest(films, cache=tmp_path)} == {"tt6751668"}
    assert capsys.readouterr().err.count("film ignoré") == 2


def test_fiche_fusionnee_rangee_sous_l_ancien_identifiant(fake_api, tmp_path):
    entities, _ = fake_api
    entities["Q2"] = {"id": "Q3", "redirects": {"from": "Q2", "to": "Q3"}}
    assert wikidata.fetch(["Q2"], "labels", tmp_path)["Q2"]["response"]["id"] == "Q3"


def test_relance_hors_ligne_depuis_le_cache(fake_api, tmp_path):
    _, calls = fake_api
    first = wikidata.harvest([PARASITE, OPPENHEIMER], cache=tmp_path)
    calls.clear()
    assert wikidata.harvest([PARASITE, OPPENHEIMER], cache=tmp_path) == first
    assert calls == []


def test_ecriture_interrompue_ne_laisse_pas_de_fiche_abimee(fake_api, tmp_path, monkeypatch):
    def interrupted(path, text, **kwargs):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text[:10])
        raise KeyboardInterrupt
    with monkeypatch.context() as m:
        m.setattr(Path, "write_text", interrupted)
        with pytest.raises(KeyboardInterrupt):
            wikidata.harvest([PARASITE], cache=tmp_path)
    assert wikidata.harvest([PARASITE], cache=tmp_path)  # la relance repart proprement


def test_fetch_decoupe_en_lots(fake_api, tmp_path, monkeypatch):
    _, calls = fake_api
    monkeypatch.setattr(wikidata, "BATCH", 2)
    wikidata.fetch(["Q1", "Q2", "Q1", "Q3"], "labels", tmp_path)
    assert calls == [["Q1", "Q2"], ["Q3"]]


@pytest.mark.parametrize("data, message", [
    ({"error": {"info": "maxlag"}}, "maxlag"),
    ({"entities": {}}, "incomplète"),
])
def test_erreur_de_l_api_arrete_tout(fake_api, tmp_path, monkeypatch, data, message):
    class Response:
        status_code = 200
        raise_for_status = staticmethod(lambda: None)
        json = staticmethod(lambda: data)
    monkeypatch.setattr(wikidata.requests, "get", lambda *a, **k: Response)
    with pytest.raises(RuntimeError, match=message):
        wikidata.harvest([PARASITE], cache=tmp_path)


def test_attend_le_delai_demande_puis_reessaie(monkeypatch):
    class Response:
        def __init__(self, status_code, headers=None):
            self.status_code, self.headers = status_code, headers or {}

        def json(self):
            return {"ok": True}

        def raise_for_status(self):
            if self.status_code >= 400:
                raise wikidata.requests.HTTPError(str(self.status_code))
    answers, waits = [Response(429, {"Retry-After": "7"}), Response(503), Response(200)], []
    monkeypatch.setattr(wikidata, "PAUSE", 0)
    monkeypatch.setattr(wikidata.time, "sleep", waits.append)
    monkeypatch.setattr(wikidata.requests, "get", lambda *a, **k: answers.pop(0))
    assert wikidata.get_json("url", {}) == {"ok": True}
    assert [w for w in waits if w] == [7, 20]
    answers[:] = [Response(429, {"Retry-After": "3600"})]  # trop long : on s'arrête, sans insister
    with pytest.raises(wikidata.requests.HTTPError):
        wikidata.get_json("url", {})


def test_main_ecrit_un_jsonl_conforme(fake_api, tmp_path, capsys):
    films = tmp_path / "films.csv"
    films.write_text("imdb_id,qid,title,enwiki\ntt6751668,Q61448040,Parasite,Parasite (2019 film)\n", encoding="utf-8")
    out = tmp_path / "claims" / "wikidata.jsonl"
    wikidata.main(["--films", str(films), "--out", str(out), "--cache", str(tmp_path / "cache")])
    assert len(read_jsonl(out)) == 5
    assert "films 100%" in capsys.readouterr().out


# --- Date passée (--as-of) ---

def test_date_passee(fake_api, past, tmp_path, capsys):
    """Oppenheimer avant ses Oscars ; la fiche de Parasite n'existe pas encore."""
    past["Q108839994"] = revision("Q108839994", 2039643879, "2023-12-29T07:02:57Z", P166=[])
    claims = wikidata.harvest([OPPENHEIMER, PARASITE], cache=tmp_path, as_of="2024-01-01")
    assert ("oscarsWon", "0") in facts(claims) and ("director", EX + "person_christopher_nolan") in facts(claims)
    assert {(c["entity_id"], c["as_of"], c["source_revision"]) for c in claims} == {
        ("tt15398776", "2023-12-29T07:02:57Z", "2039643879")}
    assert "au 2024-01-01, Q61448040 n'était pas encore la fiche de tt6751668" in capsys.readouterr().err


def test_date_passee_relance_hors_ligne_et_cache_separe(fake_api, past, tmp_path):
    _, calls = fake_api
    past["Q108839994"] = revision("Q108839994", 1, "2023-12-29T07:02:57Z", P166=[])
    first = wikidata.harvest([OPPENHEIMER, PARASITE], cache=tmp_path, as_of="2024-01-01")
    assert ("Q108839994", "2024-01-01T00:00:00Z") in calls
    calls.clear()
    assert wikidata.harvest([OPPENHEIMER, PARASITE], cache=tmp_path, as_of="2024-01-01") == first
    assert calls == []  # même la fiche inexistante n'est pas redemandée
    assert ("oscarsWon", "4") in facts(wikidata.harvest([OPPENHEIMER], cache=tmp_path))  # l'état actuel est intact


def test_la_requete_changements_voit_les_oscars_d_oppenheimer(fake_api, past, tmp_path):
    past["Q108839994"] = revision("Q108839994", 1, "2023-12-29T07:02:57Z", P166=[])
    store = Store()
    store.extend(build.build(wikidata.harvest([OPPENHEIMER], cache=tmp_path, as_of="2024-01-01")
                             + wikidata.harvest([OPPENHEIMER], cache=tmp_path)))
    changes = queries.run(store, "changements", prop="oscarsWon")
    assert [(r["change"], r["value"]) for r in changes] == [("disparue", "0"), ("apparue", "4")]


@pytest.mark.parametrize("day", ["2999-01-01", "01/01/2024"])
def test_date_refusee(day, capsys):
    with pytest.raises(SystemExit):
        wikidata.main(["--as-of", day])
    assert "--as-of" in capsys.readouterr().err


def test_main_date_passee_n_ecrase_pas_la_moisson_actuelle(fake_api, past, tmp_path, monkeypatch):
    monkeypatch.setattr(wikidata, "OUT", tmp_path / "wikidata.jsonl")
    past["Q61448040"] = revision("Q61448040", 1, "2023-12-29T07:02:57Z")
    films = tmp_path / "films.csv"
    films.write_text("imdb_id,qid,title,enwiki\ntt6751668,Q61448040,Parasite,Parasite (2019 film)\n", encoding="utf-8")
    wikidata.main(["--films", str(films), "--cache", str(tmp_path / "cache"), "--as-of", "2024-01-01"])
    assert [p.name for p in tmp_path.glob("*.jsonl")] == ["wikidata_2024-01-01.jsonl"]
