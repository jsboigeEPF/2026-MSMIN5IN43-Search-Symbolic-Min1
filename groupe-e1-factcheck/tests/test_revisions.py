"""Lecture du contenu de révisions (réponses fictives)."""

import json

import pytest

from factcheck.client import ServiceUnavailable
from factcheck.revisions import changes, extract, load, parameters, rank_history, study


def claim(rank, amount="+6400", refs=()):
    return {"id": "Q1$AB", "rank": rank,
            "mainsnak": {"datavalue": {"value": {"amount": amount, "unit": "http://x/Q828224"}}},
            "references": [{"snaks": {"P854": [{"datavalue": {"value": url}}]}} for url in refs]}


def revision(revid, parent, *claims):
    return {"revid": revid, "parentid": parent, "timestamp": f"2020-01-{revid:02d}T00:00:00Z",
            "slots": {"main": {"content": json.dumps({"claims": {"P2043": list(claims)}})}}}


def payload(*revisions):
    return {"query": {"pages": [{"title": "Q1", "revisions": list(revisions)}]}}


def test_only_statements_are_kept():
    found = extract(payload({**revision(2, 1, claim("normal", refs=["http://a"])), "user": "x"}))
    assert "user" not in json.dumps(found)
    statement = found["2"]["declarations"][0]
    assert (statement["valeur"], statement["unite"], statement["rang"]) == ("6400", "Q828224", "normal")
    assert statement["references"] == [{"P854": ["http://a"]}]


def test_rank_change_is_exact_only_against_the_parent():
    found = extract(payload(revision(1, 0, claim("normal")), revision(2, 1, claim("preferred")),
                            revision(9, 8, claim("normal"))))
    assert changes(found)[0]["changement"] == ["rang"]
    assert [(r["vers"], r["exact"]) for r in rank_history(found)] == [("preferred", True),
                                                                      ("normal", False)]


@pytest.mark.parametrize("answer", [
    {"continue": {}, "query": {"pages": []}}, {"query": {"pages": []}},
    payload({"revid": 1, "timestamp": "t", "slots": {"main": {}}}),
])
def test_incomplete_answer_is_not_cached(answer):
    with pytest.raises(ServiceUnavailable):
        extract(answer)


def test_no_contributor_field_is_requested():
    assert parameters([2, 1])["rvprop"] == "ids|timestamp|content"
    assert parameters([2, 1])["revids"] == "1|2"


def test_cached_revisions_support_the_documented_rank_changes():
    found = study(load())
    assert [(e["date"], e["fleuve"], e["km"], e["revid"]) for e in found["rangs"]] == [
        ("2019-06-14", "Amazone", 6400, 962581756), ("2022-07-18", "Nil", 6650, 1681383524)]
