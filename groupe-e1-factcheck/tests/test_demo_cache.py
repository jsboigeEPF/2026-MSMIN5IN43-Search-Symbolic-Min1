"""La démonstration de la saisie libre doit fonctionner avec le seul cache commité."""

from factcheck.client import SparqlClient
from factcheck.demo_cache import SCENARIOS, replay
from factcheck.server import DEMO_CACHE


def test_demo_scenarios_run_offline_from_committed_cache(tmp_path):
    client = SparqlClient(cache_dir=tmp_path, state_dir=tmp_path, fallback_dir=DEMO_CACHE)
    verdicts = [replay(client, sentence, entity)["verdict"] for sentence, entity in SCENARIOS]
    assert verdicts == ["confirme", "infirme", "nuance", "infirme", "confirme"]
