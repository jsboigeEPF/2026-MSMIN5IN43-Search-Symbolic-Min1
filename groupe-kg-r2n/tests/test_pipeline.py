"""Tests de la commande unique (lot A), sans réseau : les moissonneurs sont remplacés par le jeu d'exemple."""
from pathlib import Path

import pytest
import requests

from provenance import __main__ as pipeline
from provenance import demo, queries, verify
from provenance.claims import read_jsonl, write_jsonl

MINI = read_jsonl(Path(__file__).parent / "fixtures/mini.jsonl")


def answers(source):
    return lambda films: [c for c in MINI if c["source"] == source]


def fails(error):
    def harvest(films):
        raise error
    return harvest


@pytest.fixture
def harvesters(tmp_path, monkeypatch):
    """Trois fausses sources qui répondent ; les sorties vont dans tmp_path."""
    sources = {name: answers(name) for name in pipeline.HARVESTERS}
    monkeypatch.setattr(pipeline, "HARVESTERS", sources)
    monkeypatch.setattr(pipeline, "RAW", tmp_path / "raw")
    monkeypatch.setattr(pipeline, "PAGE", tmp_path / "graphe.html")
    return sources


def test_tout_le_pipeline(harvesters, tmp_path, capsys):
    assert pipeline.main([]) == 0
    assert {p.name for p in (tmp_path / "raw").iterdir()} == {"claims", "graphe.ttl", "resolved.csv", "graphe_final.ttl"}
    assert (tmp_path / "graphe.html").exists()
    out = capsys.readouterr().out
    assert out.count("OK : le graphe est conforme") == 2
    assert "Sources utilisées : omdb, wikidata, wikipedia" in out and "ATTENTION" not in out


def test_source_en_panne_sans_moisson_precedente(harvesters, capsys):
    harvesters["omdb"] = fails(RuntimeError("pas de clé"))
    assert pipeline.main([]) == 0
    out = capsys.readouterr().out
    assert "Sources utilisées : wikidata, wikipedia\n" in out
    assert "ATTENTION : omdb en panne, on continue sans cette source. Cause : pas de clé" in out


@pytest.mark.parametrize("broken", [fails(LookupError("page introuvable")), lambda films: []])
def test_source_en_panne_garde_la_moisson_precedente(harvesters, tmp_path, capsys, broken):
    pipeline.main([])
    before = (tmp_path / "raw/claims/wikipedia.jsonl").read_bytes()
    harvesters["wikipedia"] = broken
    assert pipeline.main([]) == 0
    assert (tmp_path / "raw/claims/wikipedia.jsonl").read_bytes() == before
    assert "wikipedia en panne, on garde la moisson précédente" in capsys.readouterr().out


def test_la_cle_omdb_n_est_jamais_affichee(harvesters, capsys):
    harvesters["omdb"] = fails(requests.ConnectionError("Max retries exceeded with url: /?i=tt1&apikey=SECRET"))
    pipeline.main([])
    captured = capsys.readouterr()
    assert "erreur réseau (ConnectionError)" in captured.out
    assert "SECRET" not in captured.out + captured.err


def test_offline_n_interroge_aucune_source(harvesters):
    pipeline.main([])
    for name in harvesters:
        harvesters[name] = fails(AssertionError("source interrogée"))
    assert pipeline.main(["--offline"]) == 0


def test_offline_sans_affirmations(harvesters):
    with pytest.raises(SystemExit, match="Aucune affirmation"):
        pipeline.main(["--offline"])


def test_graphe_non_conforme(harvesters, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(verify, "verify", lambda *args: ["affirmation sans source"])
    assert pipeline.main([]) == 1
    assert "ÉCHEC : graphe non conforme" in capsys.readouterr().out
    assert not (tmp_path / "graphe.html").exists()


def test_demo_sans_reseau(harvesters, tmp_path, monkeypatch):
    """Le plan B de la soutenance : le jeu versionné suffit, et chaque question a une réponse."""
    for name in harvesters:
        harvesters[name] = fails(AssertionError("source interrogée"))
    monkeypatch.setattr(pipeline, "DEMO_OUT", tmp_path / "demo")
    assert pipeline.main(["--demo"]) == 0
    assert (tmp_path / "demo/graphe.html").exists()
    assert not (tmp_path / "raw").exists()  # les vrais graphes ne sont pas touchés
    store = queries.load(tmp_path / "demo/graphe.ttl")
    assert all(queries.run(store, name) for name in queries.NAMES)
    # les trois sources y sont : Wikipédia et OMDb, d'accord sur 7 Oscars, l'emportent sur les 4 de Wikidata
    assert "tt15398776,oscarsWon,7,5.2789,accu" in (tmp_path / "demo/resolved.csv").read_text(encoding="utf-8")


def test_demo_regeneree_seulement_avec_ses_films(tmp_path, monkeypatch):
    (tmp_path / "claims").mkdir()
    write_jsonl(MINI + [{**MINI[0], "entity_id": "tt0000001"}], tmp_path / "claims/wikidata.jsonl")
    monkeypatch.setattr(demo, "CLAIMS_DIR", tmp_path / "claims")
    monkeypatch.setattr(demo, "DEMO", tmp_path / "demo")
    demo.main()
    assert read_jsonl(tmp_path / "demo/wikidata.jsonl") == [c for c in MINI if c["entity_id"] in demo.FILMS] != []
