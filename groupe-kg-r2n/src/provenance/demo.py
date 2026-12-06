"""Jeu de démonstration (lot A) : les vraies affirmations de 16 films, versionnées dans data/sample/demo/.

    python -m provenance --demo   lance le pipeline dessus, sans réseau : c'est le plan B de la soutenance
    python -m provenance.demo     régénère le jeu à partir de data/raw/claims/, par exemple après une nouvelle moisson
"""
import sys
from pathlib import Path

from provenance.claims import read_jsonl, write_jsonl
from provenance.resolve import CLAIMS_DIR

DEMO = Path(__file__).resolve().parents[2] / "data/sample/demo"
FILMS = {
    # les 10 films choisis au départ (CONTRATS.md §8)
    "tt0172495": "Gladiator",
    "tt0167260": "Le Retour du roi : trois durées, à cause des versions longues",
    "tt0375679": "Crash : montré en festival en 2004, sorti en 2005",
    "tt0499549": "Avatar",
    "tt1655442": "The Artist",
    "tt4975722": "Moonlight",
    "tt6155172": "Roma : 2 Oscars sur Wikidata, 3 sur Wikipédia",
    "tt6751668": "Parasite : « a reçu l'Oscar du meilleur film », affirmé par deux sources",
    "tt10366460": "CODA : 1 Oscar sur Wikidata, 3 sur Wikipédia",
    "tt15398776": "Oppenheimer : 4 Oscars sur Wikidata, 7 sur Wikipédia, et 0 avant la cérémonie de 2024",
    # des cas trouvés dans les vraies données
    "tt28607951": "Anora : de 0 à 5 Oscars, parce que le monde a changé",
    "tt9770150": "Nomadland : de 1 à 3 Oscars, parce que Wikidata a été complété, des années après",
    "tt3741834": "Lion : la seule année de sortie où Wikidata et Wikipédia se contredisent",
    "tt1010048": "Slumdog Millionaire : une coréalisatrice citée seulement par Wikidata",
    "tt6710474": "Everything Everywhere All at Once : Dan Kwan ou Daniel Kwan",
    "tt1663202": "The Revenant : deux écritures d'Iñárritu",
}


def main():
    files = sorted(CLAIMS_DIR.glob("*.jsonl"))
    if not files:
        sys.exit(f"demo : aucun fichier d'affirmations dans {CLAIMS_DIR}")
    DEMO.mkdir(parents=True, exist_ok=True)
    for path in files:
        claims = [c for c in read_jsonl(path) if c["entity_id"] in FILMS]
        write_jsonl(claims, DEMO / path.name)
        print(f"demo : {len(claims)} affirmations -> {DEMO / path.name}")


if __name__ == "__main__":
    main()
