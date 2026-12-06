"""Tests du périmètre (contrat C2, lot A). Aucun appel réseau."""
import csv
import re

import pytest

from provenance.harvest import films

# Extrait simplifié de la page Wikipédia : le lauréat et son producteur sont en gras, les films en italique
PAGE = """
{| class="wikitable"
|- style="background:#FAEB86"
! rowspan="2"| [[2000 in film|2000]]<br />{{small|[[73rd Academy Awards|(73rd)]]}}
| '''''[[Gladiator (2000 film)|Gladiator]]'''''
| '''[[Douglas Wick]] and [[Branko Lustig]]'''
|-
| ''[[Chocolat (2000 film)|Chocolat]]''
| [[David Brown (producer)|David Brown]]
|- style="background:#FAEB86"
! rowspan="1"| [[2001 in film|2001]]<br />{{small|[[74th Academy Awards|(74th)]]}}
| '''''[[A Beautiful Mind]]'''''
| '''[[Brian Grazer]]'''
|}
==Age superlatives==
| ''[[American Sniper]]''
"""


def test_nominees():
    assert films.nominees(PAGE, 73, 74) == {
        73: ["Gladiator (2000 film)", "Chocolat (2000 film)"], 74: ["A Beautiful Mind"]}
    assert list(films.nominees(PAGE, 74, 74)) == [74]


def test_nominees_refuse_une_liste_incomplete():
    with pytest.raises(ValueError, match="1 films lus, 2 annoncés"):
        films.nominees(PAGE.replace("''[[Chocolat (2000 film)|Chocolat]]''", "Chocolat"), 73, 74)
    with pytest.raises(ValueError, match="introuvables.*75"):
        films.nominees(PAGE, 73, 75)


def test_wikidata_ids_suit_les_redirections(monkeypatch):
    monkeypatch.setattr(films, "query", lambda **p: {
        "redirects": [{"from": "Coda (film)", "to": "CODA (2021 film)"}],
        "pages": [{"title": "Up", "pageprops": {"wikibase_item": "Q2"}},
                  {"title": "CODA (2021 film)", "pageprops": {"wikibase_item": "Q1"}}]})
    assert films.wikidata_ids(["Coda (film)", "Up"]) == [("CODA (2021 film)", "Q1"), ("Up", "Q2")]


def test_films_csv():
    with open(films.FILMS, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert list(rows[0]) == ["imdb_id", "qid", "title", "enwiki"]
    assert len(rows) == 201
    for column in ("imdb_id", "qid", "enwiki"):
        assert len({r[column] for r in rows}) == 201, f"doublon dans {column}"
    assert all(re.fullmatch(r"tt\d{7,9}", r["imdb_id"]) and re.fullmatch(r"Q\d+", r["qid"]) and r["title"] for r in rows)
