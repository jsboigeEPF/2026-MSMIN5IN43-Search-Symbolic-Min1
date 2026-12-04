"""Tests du client : aucune requête réelle, session et horloge simulées."""

import pytest
import requests

from factcheck.client import (CacheMiss, QueryError, RateLimited, ServiceUnavailable,
                              SparqlClient, SparqlError)

ROWS = [{"x": {"type": "literal", "value": "1"}}]


class Response:
    def __init__(self, status=200, rows=ROWS, headers=None, body=None):
        self.status_code = status
        self.headers = headers or {}
        self.text = "erreur"
        self._body = {"results": {"bindings": rows}} if body is None else body

    def json(self):
        if isinstance(self._body, Exception):
            raise self._body
        return self._body


class Session:
    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0

    def post(self, *args, **kwargs):
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class Clock:
    def __init__(self):
        self.now = 1_000_000.0
        self.sleeps = []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


@pytest.fixture
def make(tmp_path):
    clock = Clock()

    def build(*outcomes, online=True, **kwargs):
        session = Session(*outcomes)
        client = SparqlClient(cache_dir=tmp_path / "cache", state_dir=tmp_path / "state",
                              online=online, session=session, clock=clock,
                              sleep=clock.sleep, **kwargs)
        return client, session

    build.clock = clock
    return build


def test_second_call_comes_from_cache(make):
    client, session = make(Response())
    assert client.query("SELECT 1")["from_cache"] is False
    assert client.query("SELECT 1")["from_cache"] is True
    assert session.calls == 1


def test_offline_by_default_never_calls_network(make):
    client, session = make(online=False)
    with pytest.raises(CacheMiss):
        client.query("SELECT 1")
    assert session.calls == 0
    assert SparqlClient().online is False


def test_offline_reads_existing_cache(make):
    make(Response())[0].query("SELECT 1")
    assert make(online=False)[0].query("SELECT 1")["rows"] == ROWS


def test_missing_data_is_a_cached_empty_result(make):
    client, session = make(Response(rows=[]))
    assert client.query("SELECT 1")["rows"] == []
    assert client.query("SELECT 1")["rows"] == []
    assert session.calls == 1


def test_minimum_interval_holds_across_instances(make):
    make(Response())[0].query("SELECT 1")
    make(Response())[0].query("SELECT 2")
    assert make.clock.sleeps == [5.0]


def test_retry_after_is_respected(make):
    client, session = make(Response(429, headers={"Retry-After": "30"}), Response())
    assert client.query("SELECT 1")["rows"] == ROWS
    assert session.calls == 2
    assert sum(make.clock.sleeps) == pytest.approx(30)


def test_long_retry_after_stops_and_is_remembered(make):
    client, session = make(Response(429, headers={"Retry-After": "3600"}))
    with pytest.raises(RateLimited):
        client.query("SELECT 1")
    restarted, session2 = make(Response())
    with pytest.raises(RateLimited):
        restarted.query("SELECT 2")
    assert (session.calls, session2.calls) == (1, 0)


@pytest.mark.parametrize("failure", [requests.Timeout(), requests.ConnectionError(), Response(503)])
def test_unavailable_service_gives_up_after_retries(make, failure):
    client, session = make(failure, failure, failure)
    with pytest.raises(ServiceUnavailable):
        client.query("SELECT 1")
    assert session.calls == 3
    assert not client.cache_path("SELECT 1").exists()


@pytest.mark.parametrize("status", [400, 403, 500])
def test_non_retryable_status(make, status):
    client, session = make(Response(status))
    with pytest.raises(QueryError):
        client.query("SELECT 1")
    assert session.calls == 1


def test_truncated_response_is_not_cached(make):
    client, _ = make(Response(body=ValueError("tronqué")))
    with pytest.raises(ServiceUnavailable):
        client.query("SELECT 1")
    assert not client.cache_path("SELECT 1").exists()


def test_corrupted_cache_is_reported(make):
    client, _ = make(online=False)
    path = client.cache_path("SELECT 1")
    path.parent.mkdir(parents=True)
    path.write_text("{", encoding="utf-8")
    with pytest.raises(SparqlError, match="Cache illisible"):
        client.query("SELECT 1")
