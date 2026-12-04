"""Historique : réponses d'API fictives, aucun réseau."""

import pytest

from factcheck.client import ServiceUnavailable, SparqlClient
from factcheck.history import extract, history, redact


@pytest.mark.parametrize("comment", [
    "Reverted edits by [[Special:Contributions/Jean|Jean]] ([[User talk:Jean|talk]])",
    "last revision by [[User:Jean|Jean]]",
    "/* undo:0||123|Jean */",
    "/* restore:0||123|Jean */ retour",
    "par 192.168.10.20",
])
def test_contributors_are_removed(comment):
    cleaned = redact(comment)
    assert "Jean" not in cleaned and "192.168" not in cleaned


def payload(comment, cursor=None):
    data = {"query": {"pages": [{"revisions": [
        {"revid": 1, "timestamp": "2020-01-02T00:00:00Z", "comment": comment}]}]}}
    if cursor:
        data["continue"] = {"rvcontinue": cursor}
    return data


def test_only_the_property_is_kept():
    assert extract(payload("[[Property:P2043]]: 1"))["matches"][0]["date"] == "2020-01-02"
    assert extract(payload("[[Property:P20430]]: 1"))["matches"] == []


class Response:
    status_code, headers, text = 200, {}, ""

    def __init__(self, body):
        self.body = body

    def json(self):
        return self.body


class Session:
    def __init__(self, *bodies):
        self.bodies = list(bodies)

    def get(self, *args, **kwargs):
        return Response(self.bodies.pop(0))


def client(tmp_path, *bodies, online=True):
    return SparqlClient(cache_dir=tmp_path / "c", state_dir=tmp_path / "s", online=online,
                        session=Session(*bodies), sleep=lambda s: None)


def test_pagination_then_offline_replay(tmp_path):
    first = history(client(tmp_path, payload("[[Property:P2043]]", "x"), payload("autre")), "Q1")
    assert (first["scanned"], len(first["matches"]), first["complete"]) == (2, 1, True)
    assert history(client(tmp_path, online=False), "Q1") == first


def test_page_cap_is_reported(tmp_path):
    result = history(client(tmp_path, payload("a", "x")), "Q1", max_pages=1)
    assert result["complete"] is False


def test_api_error_is_not_cached(tmp_path):
    with pytest.raises(ServiceUnavailable):
        history(client(tmp_path, {"error": {"code": "maxlag"}}), "Q1")
    assert not list((tmp_path / "c").glob("*.json"))
