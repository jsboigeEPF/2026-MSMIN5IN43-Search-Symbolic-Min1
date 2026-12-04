"""Téléchargement Insee avec une session fictive (aucun réseau)."""

import io
import zipfile

import pytest

from factcheck.insee_download import download, headers


class Session:
    def __init__(self, status, content):
        self.status_code, self.content, self.calls = status, content, 0

    def get(self, url, **kwargs):
        self.calls += 1
        return self


def archive():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zipped:
        zipped.writestr("communes.csv", "code;pop\n01;1\n")
        zipped.writestr("lisez.txt", "x")
    return buffer.getvalue()


def test_archive_is_downloaded_once_and_described(tmp_path):
    session = Session(200, archive())
    path = download(2022, tmp_path, session)
    assert download(2022, tmp_path, session) == path and session.calls == 1
    assert headers(path) == {"communes.csv": "code;pop"}


@pytest.mark.parametrize("status,content", [(500, b""), (200, b"<html>")])
def test_failure_writes_nothing(tmp_path, status, content):
    with pytest.raises(RuntimeError):
        download(2023, tmp_path, Session(status, content))
    assert not list(tmp_path.iterdir())
