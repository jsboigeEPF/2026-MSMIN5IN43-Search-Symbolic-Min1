"""Moissonneur OMDb (lot B). Interface commune : harvest/__init__.py et CONTRATS.md §2.

    python -m provenance.harvest.omdb [--films data/sample/films.csv] [--out …] [--cache …]

Clé : variable d'environnement OMDB_API_KEY, ou ligne OMDB_API_KEY=… dans groupe-kg-r2n/.env.
Cache : data/raw/omdb/<imdb_id>.json = {"as_of": …, "response": <réponse OMDb brute>}.
Un film déjà en cache n'est jamais redemandé : relancer la commande sans réseau redonne le même résultat.
"""
import argparse
import csv
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

from provenance.claims import PROPERTIES, claim, person, utc_now, write_jsonl

ROOT = Path(__file__).resolve().parents[3]
API = "https://www.omdbapi.com/"
CACHE = ROOT / "data/raw/omdb"
OUT = ROOT / "data/raw/claims/omdb.jsonl"
FILMS = ROOT / "data/sample/films.csv"
PAUSE = 0.1  # secondes entre deux appels réseau


class FilmUnavailable(Exception):
    """OMDb n'a pas ce film (ou pas sous cet identifiant) : on le saute et on continue."""


def api_key():
    if os.environ.get("OMDB_API_KEY"):
        return os.environ["OMDB_API_KEY"]
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "OMDB_API_KEY" and value.strip():
                return value.strip()
    return None


def fetch(imdb_id, key, cache):
    """Entrée de cache du film ; appelle OMDb seulement si le film n'y est pas encore.

    Lève FilmUnavailable pour un film inconnu d'OMDb, RuntimeError pour un problème qui
    bloque tout le moissonnage (pas de clé, clé refusée, quota épuisé)."""
    path = cache / f"{imdb_id}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    if not key:
        raise RuntimeError(f"{imdb_id} absent du cache et pas de clé : renseigner OMDB_API_KEY dans .env")
    try:
        response = requests.get(API, params={"i": imdb_id, "apikey": key}, timeout=15)
        data = response.json()
    except (requests.RequestException, ValueError) as e:
        # Le message de requests contient l'URL, donc la clé : on ne le montre jamais, et `from None`
        # l'enlève aussi de la trace d'erreur.
        raise RuntimeError(f"{imdb_id} : OMDb injoignable ou réponse illisible ({type(e).__name__})") from None
    time.sleep(PAUSE)
    if data.get("Response") != "True":
        error = data.get("Error", "réponse vide")
        if "key" in error.lower() or "limit" in error.lower():
            raise RuntimeError(f"OMDb : {error}")
        raise FilmUnavailable(f"{imdb_id} : {error}")
    entry = {"as_of": utc_now(), "response": data}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entry, ensure_ascii=False, indent=1), encoding="utf-8")
    return entry


def oscars_won(awards):
    """« Won 4 Oscars. … » -> 4 ; « Nominated for 2 Oscars. … » -> 0 ; pas d'Oscar cité -> None."""
    if m := re.search(r"\bWon (\d+) Oscars?\b", awards):
        return int(m[1])
    if re.search(r"\bNominated for \d+ Oscars?\b", awards):
        return 0
    return None


def parse(imdb_id, entry):
    """Affirmations normalisées (C1) tirées d'une entrée de cache."""
    r, as_of = entry["response"], entry["as_of"]
    if r.get("imdbID") != imdb_id:
        raise FilmUnavailable(f"{imdb_id} : OMDb a répondu pour {r.get('imdbID')}")
    claims = []

    def add(prop, value, method="structured_field"):
        claims.append(claim(imdb_id, prop, value, "omdb", method, as_of))

    if m := re.fullmatch(r"(\d+) min", r.get("Runtime", "")):
        add("runtime", m[1])
    if m := re.match(r"\d{4}", r.get("Year", "")):
        add("releaseYear", m[0])
    for name in r.get("Director", "").split(","):
        if name.strip() not in ("", "N/A"):
            add("director", person(name))
    won = oscars_won(r.get("Awards", ""))
    if won is not None:
        add("oscarsWon", won, "free_text_regex")
    return claims


def harvest(films, key=None, cache=None):
    """Affirmations OMDb pour les films donnés (lignes de films.csv)."""
    key, cache = key or api_key(), cache or CACHE
    claims = []
    for film in films:
        try:
            claims += parse(film["imdb_id"], fetch(film["imdb_id"], key, cache))
        except FilmUnavailable as e:
            print(f"omdb : film ignoré, {e}", file=sys.stderr)
    return claims


def coverage(claims, films):
    """Part des films du périmètre couverts, au total et par propriété."""
    def share(cs):
        return len({c["entity_id"] for c in cs}) / len(films)
    return {"films": share(claims), **{p: share([c for c in claims if c["property"] == p]) for p in PROPERTIES}}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Moissonne OMDb pour les films du périmètre (contrat C1).")
    parser.add_argument("--films", type=Path, default=FILMS)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--cache", type=Path, default=CACHE)
    args = parser.parse_args(argv)
    with open(args.films, encoding="utf-8") as f:
        films = list(csv.DictReader(f))
    try:
        claims = harvest(films, cache=args.cache)
    except (RuntimeError, requests.RequestException) as e:
        sys.exit(f"omdb : arrêt, {e}. Les films déjà en cache sont conservés : relancer reprendra où on s'est arrêté.")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl(claims, args.out)
    print(f"omdb : {len(claims)} affirmations -> {args.out}")
    print("couverture : " + ", ".join(f"{k} {v:.0%}" for k, v in coverage(claims, films).items()))


if __name__ == "__main__":
    main()
