"""Constitue le cache de démonstration à partir de réponses déjà présentes sur disque.

Usage : PYTHONPATH=src python -m factcheck.demo_cache      (aucun appel réseau)

Les scénarios sont rejoués hors ligne sur le cache local de la saisie libre
(data/state/web_cache) puis data/cache ; seuls les fichiers lus sont copiés.
"""

import shutil

from factcheck.client import DATA_DIR, SparqlClient
from factcheck.server import DEMO_CACHE, understand, verify

# (phrase saisie, entité choisie)
SCENARIOS = [
    ("La tour Eiffel mesure 330 m.", "Q243"),
    ("La tour Eiffel mesure 300 m.", "Q243"),
    ("Bruxelles compte 190 000 habitants.", "Q239"),
    ("La révolution française a eu lieu en 1482.", "Q6534"),
    ("La révolution française a eu lieu en 1789.", "Q6534"),
]


def replay(client, sentence, entity):
    """Les deux étapes de la page : comprendre, puis vérifier avec l'entité choisie."""
    found = understand(client, {"phrase": sentence})
    label = next(c["libelle"] for c in found["candidats"] if c["id"] == entity)
    return verify(client, {"phrase": sentence, "entite": entity, "libelle": label,
                           "propriete": found["propriete"], "valeur": found["valeur"],
                           "annee": found["annee"], "approximatif": found["approximatif"]})


class _Recorder(SparqlClient):
    used = None

    def cached_path(self, query):
        path = super().cached_path(query)
        self.used.add(path)
        return path


def build(source=DATA_DIR / "state" / "web_cache", target=DEMO_CACHE):
    client = _Recorder(cache_dir=source, fallback_dir=DATA_DIR / "cache")
    client.used = set()
    for sentence, entity in SCENARIOS:
        print(replay(client, sentence, entity)["verdict"], "|", sentence)
    target.mkdir(parents=True, exist_ok=True)
    for path in sorted(client.used):
        shutil.copyfile(path, target / path.name)
    print(f"{len(client.used)} fichier(s) dans {target}")


if __name__ == "__main__":
    build()
