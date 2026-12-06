"""Moissonneur Wikidata (lot A). Interface commune : harvest/__init__.py et CONTRATS.md §2.

    python -m provenance.harvest.wikidata [--films data/sample/films.csv] [--out …] [--cache …]
        les fiches d'aujourd'hui -> data/raw/claims/wikidata.jsonl
    python -m provenance.harvest.wikidata --as-of 2024-01-01
        les fiches telles qu'elles étaient ce jour-là à 0 h UTC -> data/raw/claims/wikidata_2024-01-01.jsonl

On lit les fiches avec l'API Wikidata (wbgetentities) et pas avec le service SPARQL, souvent saturé.
Cache : data/raw/wikidata/<qid>.json = {"as_of": …, "response": <fiche brute>}, et un sous-dossier par date passée.
Une fiche déjà en cache n'est jamais redemandée ; pour rafraîchir les données, supprimer le dossier.
"""
import argparse
import csv
import json
import sys
import time
from datetime import date
from pathlib import Path

import requests

from provenance.claims import EX, PROPERTIES, claim, person, utc_now, write_jsonl

ROOT = Path(__file__).resolve().parents[3]
API = "https://www.wikidata.org/w/api.php"
HEADERS = {"User-Agent": "provenance-kg/0.1 (student project; python-requests)"}
CACHE = ROOT / "data/raw/wikidata"
OUT = ROOT / "data/raw/claims/wikidata.jsonl"
FILMS = ROOT / "data/sample/films.csv"
BATCH = 20  # fiches par requête : l'API en accepte 50, mais une fiche de film pèse jusqu'à 350 ko
PAUSE = 1  # seconde entre deux appels réseau
RETRIES = 5  # nouveaux essais quand Wikimedia demande de ralentir (429) ou est surchargé (503)

# Propriétés Wikidata
IMDB_ID, RUNTIME, RELEASE_DATE, DIRECTOR, AWARD, CONFERRED_BY = "P345", "P2047", "P577", "P57", "P166", "P1027"
# Entités Wikidata
AMPAS = "Q212329"  # l'Académie qui décerne les Oscars
BEST_PICTURE = "Q102427"
SECONDS = {"Q11574": 1, "Q7727": 60, "Q25235": 3600}  # unités de durée : seconde, minute, heure


# --- 1. Télécharger ---------------------------------------------------------------------------

def get_json(url, params):
    """GET sur une API de Wikimedia. Si elle demande de ralentir, on attend le délai demandé (2 min au plus)."""
    for attempt in range(RETRIES + 1):
        time.sleep(PAUSE)
        response = requests.get(url, params=params, headers=HEADERS, timeout=60)
        if response.status_code not in (429, 503):
            break
        delay = response.headers.get("Retry-After", "")
        delay = int(delay) if delay.isdigit() else 10 * 2 ** attempt
        if attempt == RETRIES or delay > 120:
            break
        print(f"Wikimedia demande de ralentir, nouvel essai dans {delay} s", file=sys.stderr)
        time.sleep(delay)
    response.raise_for_status()
    data = response.json()
    if "error" in data:  # l'API signale ses erreurs avec un statut HTTP 200
        raise RuntimeError(f"Wikimedia : {data['error'].get('info', data['error'])}")
    return data


def save(path, as_of, response):
    """Écrit à côté puis renomme : une coupure ne laisse jamais une fiche à moitié écrite."""
    draft = path.with_suffix(".tmp")
    draft.write_text(json.dumps({"as_of": as_of, "response": response}, ensure_ascii=False), encoding="utf-8")
    draft.replace(path)


def fetch(qids, props, cache):
    """{qid: entrée de cache} ; n'appelle Wikidata que pour les fiches absentes du cache.

    Une fiche qui n'existe pas sur Wikidata est absente du résultat."""
    qids = list(dict.fromkeys(qids))  # sans doublons, dans l'ordre
    todo = [q for q in qids if not (cache / f"{q}.json").exists()]
    cache.mkdir(parents=True, exist_ok=True)
    for i in range(0, len(todo), BATCH):
        batch = todo[i:i + BATCH]
        # languagefallback : certains noms n'existent qu'en « mul » (toutes langues), pas en anglais
        data = get_json(API, {"action": "wbgetentities", "format": "json", "ids": "|".join(batch),
                              "props": props, "languages": "en", "languagefallback": 1})
        as_of, answered = utc_now(), set()
        for entity in data["entities"].values():
            # une fiche fusionnée revient sous son nouvel identifiant : on la range sous l'ancien
            names = {entity["id"], entity.get("redirects", {}).get("from")} & set(batch)
            answered |= names
            if "missing" not in entity:
                for qid in names:
                    save(cache / f"{qid}.json", as_of, entity)
        if answered != set(batch):
            raise RuntimeError(f"Wikidata : réponse incomplète, il manque {sorted(set(batch) - answered)}")
    paths = {q: cache / f"{q}.json" for q in qids}
    return {q: json.loads(p.read_text(encoding="utf-8")) for q, p in paths.items() if p.exists()}


def fetch_past(qids, day, cache):
    """Comme fetch(), mais chaque fiche est lue dans sa dernière révision avant `day` (AAAA-MM-JJ, 0 h UTC).

    as_of est la date de cette révision (CONTRATS.md §2). Une fiche créée plus tard est absente du résultat."""
    folder, entries = cache / day, {}
    folder.mkdir(parents=True, exist_ok=True)
    for qid in dict.fromkeys(qids):
        path = folder / f"{qid}.json"
        if not path.exists():
            # pour une date passée, l'API n'accepte qu'une fiche par requête
            page = get_json(API, {"action": "query", "format": "json", "formatversion": 2, "titles": qid,
                                  "prop": "revisions", "rvprop": "ids|timestamp|content", "rvslots": "main",
                                  "rvstart": f"{day}T00:00:00Z", "rvlimit": 1})["query"]["pages"][0]
            if page.get("revisions"):
                revision = page["revisions"][0]
                entity = json.loads(revision["slots"]["main"]["content"])
                save(path, revision["timestamp"], {**entity, "lastrevid": revision["revid"]})
            else:
                save(path, None, None)  # pas encore créée : on le note pour ne pas redemander
        entry = json.loads(path.read_text(encoding="utf-8"))
        if entry["response"]:
            entries[qid] = entry
    return entries


# --- 2. Lire une fiche ------------------------------------------------------------------------

def values(entity, prop, best=False):
    """Valeurs d'une propriété, sans celles que Wikidata marque comme obsolètes (« deprecated »).

    best=True : s'il y a des valeurs marquées « preferred », on ne garde qu'elles."""
    statements = [s for s in (entity.get("claims") or {}).get(prop, [])
                  if s["rank"] != "deprecated" and s["mainsnak"]["snaktype"] == "value"]
    if best:
        statements = [s for s in statements if s["rank"] == "preferred"] or statements
    return [s["mainsnak"]["datavalue"]["value"] for s in statements]


def items(entity, prop):
    """Comme values(), pour une propriété qui pointe vers d'autres fiches : leurs QID."""
    return [v["id"] for v in values(entity, prop)]


def runtimes(entity):
    """Durées en minutes entières. Il peut y en avoir plusieurs (version longue, etc.)."""
    durations = [(float(v["amount"]), v["unit"].rsplit("/", 1)[-1]) for v in values(entity, RUNTIME, best=True)]
    return {round(amount * SECONDS[unit] / 60) for amount, unit in durations if unit in SECONDS}


def release_year(entity):
    """Plus petite année de sortie, festivals compris (CONTRATS.md §2), ou None."""
    # "+2019-05-21T00:00:00Z" -> 2019 ; précision 9 = année, 10 = mois, 11 = jour
    return min((int(v["time"][1:5]) for v in values(entity, RELEASE_DATE) if v["precision"] >= 9), default=None)


# --- 3. Produire les affirmations -------------------------------------------------------------

def parse(film, entry, names, oscars):
    """Affirmations normalisées (C1) d'un film.

    names : {qid: nom} des réalisateurs ; oscars : QID des prix décernés par l'Académie."""
    entity, as_of = entry["response"], entry["as_of"]
    awards = set(items(entity, AWARD))
    facts = [("runtime", minutes) for minutes in sorted(runtimes(entity))]
    if year := release_year(entity):
        facts.append(("releaseYear", year))
    facts.append(("oscarsWon", len(awards & oscars)))  # 0 si la fiche ne cite aucun Oscar (CONTRATS.md §2)
    facts += [("director", iri) for iri in sorted({person(names[q]) for q in items(entity, DIRECTOR) if q in names})]
    if BEST_PICTURE in awards:
        facts.append(("award", EX + "OscarBestPicture"))
    return [claim(film["imdb_id"], prop, value, "wikidata", "structured_field", as_of, str(entity["lastrevid"]))
            for prop, value in facts]


def harvest(films, cache=None, as_of=None):
    """Affirmations Wikidata pour les films donnés (lignes de films.csv), aujourd'hui ou à une date passée (AAAA-MM-JJ).

    Pour une date passée, seules les fiches des films sont anciennes. Les noms des réalisateurs et la liste des
    Oscars restent ceux d'aujourd'hui : renommer une personne ne doit pas passer pour un changement du film."""
    cache = cache or CACHE
    qids = [f["qid"] for f in films]
    entries = fetch_past(qids, as_of, cache) if as_of else fetch(qids, "info|claims", cache)
    entities = [e["response"] for e in entries.values()]
    # Une fiche de film ne contient que les QID de ses réalisateurs et de ses prix : on va lire ces fiches aussi
    directors = fetch([q for e in entities for q in items(e, DIRECTOR)], "labels", cache)
    awards = fetch([q for e in entities for q in items(e, AWARD)], "claims", cache)
    names = {q: d["response"]["labels"]["en"]["value"] for q, d in directors.items() if d["response"].get("labels")}
    oscars = {q for q, a in awards.items() if AMPAS in items(a["response"], CONFERRED_BY)}
    claims = []
    for film in films:
        entry = entries.get(film["qid"])
        if entry is None or film["imdb_id"] not in values(entry["response"], IMDB_ID):
            when = f"au {as_of}, {film['qid']} n'était pas encore" if as_of else f"{film['qid']} n'est pas"
            print(f"wikidata : film ignoré, {when} la fiche de {film['imdb_id']}", file=sys.stderr)
            continue
        claims += parse(film, entry, names, oscars)
    return claims


def coverage(claims, films):
    """Part des films du périmètre couverts, au total et par propriété."""
    def share(cs):
        return len({c["entity_id"] for c in cs}) / len(films)
    return {"films": share(claims), **{p: share([c for c in claims if c["property"] == p]) for p in PROPERTIES}}


def past_day(text):
    """Vérifie une date de la ligne de commande : AAAA-MM-JJ, pas dans le futur."""
    if date.fromisoformat(text) > date.today():
        raise ValueError
    return date.fromisoformat(text).isoformat()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Moissonne Wikidata pour les films du périmètre (contrat C1).")
    parser.add_argument("--films", type=Path, default=FILMS)
    parser.add_argument("--as-of", type=past_day, metavar="AAAA-MM-JJ", help="lire les fiches telles qu'à cette date")
    parser.add_argument("--out", type=Path, help=f"défaut : {OUT.name}, ou wikidata_<date>.jsonl avec --as-of")
    parser.add_argument("--cache", type=Path, default=CACHE)
    args = parser.parse_args(argv)
    with open(args.films, encoding="utf-8") as f:
        films = list(csv.DictReader(f))
    try:
        claims = harvest(films, cache=args.cache, as_of=args.as_of)
    except (RuntimeError, requests.RequestException) as e:
        sys.exit(f"wikidata : arrêt, {e}. Les fiches déjà en cache sont conservées : relancer reprendra où on s'est arrêté.")
    out = args.out or (OUT.with_name(f"wikidata_{args.as_of}.jsonl") if args.as_of else OUT)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl(claims, out)
    print(f"wikidata : {len(claims)} affirmations -> {out}")
    print("couverture : " + ", ".join(f"{k} {v:.0%}" for k, v in coverage(claims, films).items()))


if __name__ == "__main__":
    main()
