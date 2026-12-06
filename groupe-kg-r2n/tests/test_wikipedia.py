"""Tests du moissonneur Wikipédia, sans réseau : extraits de pages dans fixtures/wikipedia/."""
import json
import shutil
from pathlib import Path

import pytest
import requests

from provenance.claims import EX, validate
from provenance.harvest import wikipedia as w

FIXTURES = Path(__file__).parent / "fixtures/wikipedia"
CRASH, ROMA, PARASITE, EEAAO, IRISHMAN = FILMS = [
    {"imdb_id": imdb_id, "title": title, "enwiki": title} for imdb_id, title in [
        ("tt0375679", "Crash (2004 film)"),
        ("tt6155172", "Roma (2018 film)"),
        ("tt6751668", "Parasite (2019 film)"),
        ("tt6710474", "Everything Everywhere All at Once"),
        ("tt1302006", "The Irishman"),
    ]]


class Response:
    def __init__(self, status=200, data=None, headers=None):
        self.status_code, self.data, self.headers = status, data, headers or {}

    def json(self):
        return self.data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


@pytest.fixture(autouse=True)
def offline(tmp_path, monkeypatch):
    """Cache temporaire rempli avec les extraits, réseau coupé, aucune attente."""
    def no_network(*args, **kwargs):
        raise requests.ConnectionError("réseau coupé")

    shutil.copytree(FIXTURES, tmp_path / "cache")
    monkeypatch.setattr(w, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(w.requests, "get", no_network)
    monkeypatch.setattr(w.time, "sleep", lambda seconds: None)


def edit_page(title, **changes):
    path = w.CACHE / (w.quote(title, safe="") + ".json")
    path.write_text(json.dumps({**json.loads(path.read_text()), **changes}))


def values(claims, film, prop):
    return [c["value"] for c in claims if (c["entity_id"], c["property"]) == (film["imdb_id"], prop)]


# --- Moisson complète ---

@pytest.mark.parametrize("film, runtime, year, oscars, best_picture, names", [
    (CRASH, "112", "2004", "3", True, ["paul_haggis"]),  # festival en 2004, salles en 2005
    (ROMA, "135", "2018", "3", False, ["alfonso_cuaron"]),  # nommé, pas lauréat
    (PARASITE, "132", "2019", "4", True, ["bong_joon_ho"]),
    (EEAAO, "139", "2022", "7", True, ["daniel_kwan", "daniel_scheinert"]),
    (IRISHMAN, "209", "2019", "0", False, ["martin_scorsese"]),  # a une page, aucun Oscar
])
def test_harvest(film, runtime, year, oscars, best_picture, names):
    claims = w.harvest(FILMS)
    assert values(claims, film, "runtime") == [runtime]
    assert values(claims, film, "releaseYear") == [year]
    assert values(claims, film, "oscarsWon") == [oscars]
    assert values(claims, film, "award") == ([EX + "OscarBestPicture"] if best_picture else [])
    assert values(claims, film, "director") == [EX + "person_" + name for name in names]


def test_affirmations_valides_datees_et_reproductibles():
    claims = w.harvest(FILMS)
    for c in claims:
        validate(c)
    page = w.get_page(PARASITE["enwiki"])
    runtime = next(c for c in claims if c["entity_id"] == PARASITE["imdb_id"] and c["property"] == "runtime")
    assert (runtime["as_of"], runtime["source_revision"]) == (page["fetched_at"], page["revid"])
    assert w.harvest(FILMS) == claims  # relire le cache ne change pas les dates


# --- Pas de faux zéro ---

def test_lien_du_tableau_vers_une_redirection():
    edit_page(IRISHMAN["enwiki"], redirects=["Hair Love"])
    assert values(w.harvest([IRISHMAN]), IRISHMAN, "oscarsWon") == ["1"]


def test_page_sans_infobox_de_film_ne_donne_aucune_affirmation():
    edit_page(IRISHMAN["enwiki"], wikitext="'''The Irishman''' may refer to:")
    assert w.harvest([IRISHMAN]) == []


def test_laureat_absent_de_la_liste_des_films_primes_est_une_erreur():
    text = w.get_page(w.WINNING_FILMS)["wikitext"]
    edit_page(w.WINNING_FILMS, wikitext=text.replace("Parasite (2019 film)", "Autre film"))
    with pytest.raises(ValueError, match="meilleur film mais absent"):
        w.harvest([PARASITE])


@pytest.mark.parametrize("text", ["", "{|\n|-\n|''[[Roma (2018 film)|Roma]]''||[[2018 in film|2018]]||?||10\n|}"])
def test_tableau_des_films_primes_illisible_est_une_erreur(text):
    with pytest.raises(ValueError):
        w.oscar_counts(text)


def test_nombre_de_laureats_different_du_nombre_de_ceremonies_est_une_erreur():
    text = w.get_page(w.BEST_PICTURE)["wikitext"]
    with pytest.raises(ValueError, match="4 lauréats pour 5 cérémonies"):
        w.best_picture_winners(text.replace("'''''[[Green Book", "''[[Green Book"))


def test_ecritures_du_tableau_des_films_primes():
    counts = w.oscar_counts(w.get_page(w.WINNING_FILMS)["wikitext"])
    assert counts["Hair Love"] == 1  # une cellule par ligne
    assert counts["The Lord of the Rings: The Return of the King"] == 11  # {{sortname}}
    assert counts["The French Connection (film)"] == 5  # {{sortname|dab=film}}
    assert counts["A Force in Readiness"] == 0  # « 0 (1) » : un prix spécial, hors compétition


# --- Champs de l'infobox ---

@pytest.mark.parametrize("field, expected", [
    ("132 minutes", ["132"]),
    ("{{ubl|201 minutes (theatrical)|251 minutes (extended)}}", ["201", "251"]),
    ("130–132 minutes", ["130", "132"]),
    ("2 hours 12 minutes", []),  # format non géré : rien, plutôt que 12
    ("", []),
])
def test_runtimes(field, expected):
    assert w.runtimes(field) == expected


@pytest.mark.parametrize("field, expected", [
    ("{{Film date|2004|09|10|[[2003 Festival|F]]|2005|05|06}}", ["2004"]),
    ("{{Film date|2005|5|6|US|2004|9|10|TIFF}}", ["2004"]),
    ("", []),
])
def test_release_years(field, expected):
    assert w.release_years(field) == expected


@pytest.mark.parametrize("field, expected", [
    ("{{Plain list|\n* [[Joel Coen]]\n* [[Ethan Coen]]\n}}", ["Joel Coen", "Ethan Coen"]),
    ("{{Plainlist}}\n* [[Joel Coen]]\n* Ethan Coen\n{{Endplainlist}}", ["Joel Coen", "Ethan Coen"]),
    ("{{ubl|[[Joel Coen]]|[[Ethan Coen]]}}", ["Joel Coen", "Ethan Coen"]),
    ("[[Joel Coen]] and [[Ethan Coen]]", ["Joel Coen", "Ethan Coen"]),
    ("{{inconnu|Joel Coen}}", []),
    ("", []),
])
def test_directors(field, expected):
    assert w.directors(field) == expected


def test_note_apres_le_realisateur():  # Bohemian Rhapsody
    box = w.infobox("{{Infobox film\n| director = [[Bryan Singer]]{{efn|name=Fletcher}}\n}}")
    assert w.directors(box["director"]) == ["Bryan Singer"]


# --- API ---

def test_api_indisponible_avec_cache():
    assert w.get_page(ROMA["enwiki"], refresh=True)["title"] == ROMA["enwiki"]


def test_api_indisponible_sans_cache():
    with pytest.raises(requests.ConnectionError):
        w.get_page("Page absente du cache")


def test_telechargement_attend_si_wikipedia_le_demande_puis_remplit_le_cache(monkeypatch):
    page = {"title": "Film", "revisions": [{"revid": 42, "slots": {"main": {"content": "texte"}}}]}
    responses = [Response(429, headers={"Retry-After": "7"}), Response(data={"query": {"pages": [page]}})]
    waits = []
    monkeypatch.setattr(w.requests, "get", lambda *args, **kwargs: responses.pop(0))
    monkeypatch.setattr(w.time, "sleep", waits.append)
    assert w.get_page("Film")["revid"] == "42"
    assert 7 in waits
    assert w.get_page("Film")["wikitext"] == "texte"  # plus aucune réponse disponible : lu dans le cache


def test_page_inexistante(monkeypatch):
    data = {"query": {"pages": [{"title": "X", "missing": True}]}}
    monkeypatch.setattr(w.requests, "get", lambda *args, **kwargs: Response(data=data))
    assert w.harvest([{"imdb_id": "tt0000001", "title": "X", "enwiki": "X"}]) == []
