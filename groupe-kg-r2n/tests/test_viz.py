"""Tests de la visualisation sur le jeu d'exemple."""
import json
import re
from pathlib import Path

import pytest

from provenance import viz

MINI = Path(__file__).parent / "fixtures/mini.ttl"


def facts(data, title):
    film = next(f for f in data["films"] if f["title"] == title)
    return {(f["property"], f["value"]): f for f in film["facts"]}


@pytest.fixture
def final_graph(tmp_path):
    """Le jeu d'exemple, avec une valeur retenue assertée."""
    path = tmp_path / "final.ttl"
    path.write_text(MINI.read_text(encoding="utf-8") + "\nimdb:tt6751668 ex:runtime 132 .\n", encoding="utf-8")
    return path


def test_films_et_sources():
    data = viz.graph_data(MINI)
    assert [f["title"] for f in data["films"]] == ["Crash", "Oppenheimer", "Parasite", "Roma"]
    assert [f["conflicts"] for f in data["films"]] == [1, 1, 1, 1]
    assert data["sources"] == ["Wikidata", "Wikipedia", "OMDb"]  # DBpedia est déclarée mais n'affirme rien
    assert sum(len(x["claims"]) for f in data["films"] for x in f["facts"]) == 39


@pytest.mark.parametrize("title, prop, value, status", [
    ("Parasite", "runtime", "131 min", "conflict"),
    ("Parasite", "runtime", "132 min", "conflict"),
    ("Parasite", "award", "Oscar du meilleur film", "multi"),
    ("Crash", "director", "Bobby Moresco", "single"),  # deux réalisateurs : pas une contradiction
    ("Oppenheimer", "oscarsWon", "0", "past"),
    ("Oppenheimer", "oscarsWon", "4", "conflict"),
])
def test_etat_des_faits(title, prop, value, status):
    assert facts(viz.graph_data(MINI), title)[prop, value]["status"] == status


def test_provenance_complete():
    claim = facts(viz.graph_data(MINI), "Oppenheimer")["oscarsWon", "4"]["claims"][0]
    assert claim == {"source": "Wikidata", "as_of": "2026-12-07T10:00:00Z", "method": "structured_field",
                     "confidence": "0.9", "revision": "2300000000", "current": True}


def test_valeur_retenue(final_graph):
    assert not viz.graph_data(MINI)["resolved"]
    data = viz.graph_data(final_graph)
    assert data["resolved"]
    assert [v for (p, v), f in facts(data, "Parasite").items() if f["retained"]] == ["132 min"]


def test_page_autonome():
    page = viz.render(MINI)
    assert "__DATA__" not in page
    assert not re.search(r"<link|<img|\ssrc=|@import|url\(|fetch\(", page)  # aucune ressource externe
    embedded = re.search(r'<script type="application/json" id="data">(.*?)</script>', page, re.S)[1]
    assert json.loads(embedded) == viz.graph_data(MINI)


def test_un_titre_ne_peut_pas_injecter_de_code(tmp_path):
    films = tmp_path / "films.csv"
    films.write_text("imdb_id,title\ntt6751668,</script><script>alert(1)</script>\n")
    assert "<script>alert(1)" not in viz.render(MINI, films)


def test_iframe_et_commande(tmp_path):
    assert viz.iframe(MINI).startswith('<iframe srcdoc="&lt;!DOCTYPE html&gt;')
    viz.main([str(MINI), "-o", str(tmp_path / "sous/dossier/page.html")])
    assert "Parasite" in (tmp_path / "sous/dossier/page.html").read_text(encoding="utf-8")
