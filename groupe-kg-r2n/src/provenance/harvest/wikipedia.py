"""Moissonneur Wikipédia en anglais (lot C). Contrat : CONTRATS.md §2.

Trois types de pages, lues en wikitexte par l'API MediaWiki :
    la page du film                        infobox -> runtime, releaseYear, director
    List of Academy Award-winning films    tableau -> oscarsWon
    Academy Award for Best Picture         tableaux -> award

    python -m provenance.harvest.wikipedia            lit le cache, télécharge ce qui manque
    python -m provenance.harvest.wikipedia --refresh  retélécharge tout
"""
import argparse
import csv
import html
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote

import requests

from provenance.claims import EX, PROPERTIES, claim, person, utc_now, write_jsonl

ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / "data/raw/wikipedia"
OUTPUT = ROOT / "data/raw/claims/wikipedia.jsonl"
FILMS = ROOT / "data/sample/films.csv"

API = "https://en.wikipedia.org/w/api.php"
USER_AGENT = "film-provenance-harvester/0.1 (student project) python-requests"
PAUSE = 2  # secondes avant chaque requête
RETRIES = 4  # nouveaux essais quand Wikipédia demande de ralentir (429) ou est surchargée (503)

WINNING_FILMS = "List of Academy Award-winning films"
BEST_PICTURE = "Academy Award for Best Picture"


# --- Téléchargement et cache -------------------------------------------------

def request(params):
    """GET sur l'API, en attendant le délai demandé par Wikipédia si on va trop vite."""
    for attempt in range(RETRIES + 1):
        time.sleep(PAUSE)
        response = requests.get(API, params=params, headers={"User-Agent": USER_AGENT}, timeout=30)
        if response.status_code not in (429, 503) or attempt == RETRIES:
            return response
        delay = response.headers.get("Retry-After", "")
        delay = int(delay) if delay.isdigit() else 10 * 2 ** attempt
        if delay > 120:  # trop long : on abandonne au lieu de réessayer trop tôt
            return response
        print(f"Wikipédia demande de ralentir, nouvel essai dans {delay} s", file=sys.stderr)
        time.sleep(delay)


def download(title):
    """Page au format du cache. `fetched_at` deviendra le `as_of` des affirmations."""
    response = request({
        "action": "query", "format": "json", "formatversion": 2, "titles": title, "redirects": 1,
        "prop": "revisions|redirects", "rvprop": "ids|content", "rvslots": "main", "rdlimit": "max"})
    response.raise_for_status()
    data = response.json()
    if "query" not in data:  # l'API signale ses erreurs avec un statut HTTP 200
        raise requests.RequestException(f"réponse inattendue de l'API : {data.get('error')}")
    page = data["query"]["pages"][0]
    if "revisions" not in page:
        raise LookupError(f"page Wikipédia introuvable : {title}")
    revision = page["revisions"][0]
    return {"title": page["title"], "redirects": [r["title"] for r in page.get("redirects", [])],
            "revid": str(revision["revid"]), "fetched_at": utc_now(),
            "wikitext": revision["slots"]["main"]["content"]}


def get_page(title, refresh=False):
    """Page depuis le cache, sinon depuis l'API. Si l'API tombe, on garde l'ancien cache."""
    path = CACHE / (quote(title, safe="") + ".json")
    if refresh or not path.exists():
        try:
            page = download(title)
        except requests.RequestException as error:
            if not path.exists():
                raise
            print(f"API indisponible, cache utilisé pour {title} : {error}", file=sys.stderr)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(page, ensure_ascii=False, indent=1), encoding="utf-8")
    return json.loads(path.read_text(encoding="utf-8"))


# --- Wikitexte ---------------------------------------------------------------

def clean(wikitext):
    """Retire les commentaires, les références et les notes, qui contiennent des nombres parasites."""
    wikitext = re.sub(r"<!--.*?-->", "", wikitext, flags=re.S)
    wikitext = re.sub(r"<ref\b[^>]*/>", "", wikitext, flags=re.I)
    wikitext = re.sub(r"<ref\b[^>]*>.*?</ref\s*>", "", wikitext, flags=re.S | re.I)
    wikitext = re.sub(r"\{\{\s*efn\b[^{}]*\}\}", "", wikitext, flags=re.I)
    return html.unescape(wikitext).replace("\xa0", " ")


def template_args(text, name):
    """Arguments du premier modèle {{name|…}}, sans couper dans les modèles ou liens imbriqués."""
    start = re.search(r"\{\{\s*(?:" + name + r")\s*(?=[|}])", text, re.I)
    if not start:
        return None
    args, depth, current = [], 0, ""
    for token in re.findall(r"\{\{|\}\}|\[\[|\]\]|.", text[start.end():], re.S):
        if token == "}}" and depth == 0:
            return (args + [current])[1:]  # avant le premier « | », il n'y a rien
        if token == "|" and depth == 0:
            args.append(current)
            current = ""
            continue
        depth += (token in ("{{", "[[")) - (token in ("}}", "]]"))
        current += token
    return None  # modèle jamais refermé


def infobox(wikitext):
    """Champs de l'infobox film : {"runtime": "132 minutes", …}."""
    args = template_args(clean(wikitext), "Infobox film") or []
    fields = (arg.split("=", 1) for arg in args if "=" in arg)
    return {key.strip().lower(): value.strip() for key, value in fields}


def normalize_title(title):
    title = " ".join(title.replace("_", " ").split())
    return title[:1].upper() + title[1:]


# --- Extraction. Un format non reconnu donne une liste vide, jamais une valeur devinée. ---

def runtimes(field):
    """« 132 minutes » -> ["132"]. Plusieurs durées donnent plusieurs valeurs."""
    if re.search(r"hour|\dh", field, re.I):
        return []
    groups = re.findall(r"((?:\d+\s*(?:[-–/]|or|to)\s*)*\d+)[\s-]*min", field, re.I)
    return list(dict.fromkeys(n for group in groups for n in re.findall(r"\d+", group)))


def release_years(field):
    """La plus petite année de {{Film date|2004|09|10|Toronto|2005|05|06}} (CONTRATS.md §2)."""
    args = template_args(field, "Film ?date|Release date|Start date") or []
    years = [arg.strip() for arg in args if re.fullmatch(r"\s*(?:19|20)\d\d\s*", arg)]
    return [min(years)] if years else []


def directors(field):
    """Noms affichés, un par réalisateur."""
    text = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", field)
    text = re.sub(r"\{\{\s*(?:plain ?list|unbulleted list|ubl|nowrap)\s*\|", "\n", text, flags=re.I)
    text = re.sub(r"\{\{\s*(?:end ?)?plain ?list\s*\}\}", "\n", text, flags=re.I)
    if "{{" in text:
        return []
    text = re.sub(r"<br\s*/?>|\}\}|[|*]|\s(?:and|&)\s", "\n", text)
    text = re.sub(r"<[^>]+>|\([^)]*\)|'{2,}", "", text)
    return list(dict.fromkeys(line.strip() for line in text.split("\n") if line.strip()))


def linked_title(cell):
    """Page visée par [[Page|texte]] ou {{sortname|The|Artist|The Artist (film)}}, sinon le texte."""
    args = template_args(cell, "sortname")
    if args:
        names = [arg.strip() for arg in args if "=" not in arg]
        if len(names) > 2 and names[2]:
            return normalize_title(names[2])
        dab = next((f" ({arg.split('=', 1)[1].strip()})" for arg in args if re.match(r"\s*dab\s*=\s*\S", arg)), "")
        return normalize_title(" ".join(names[:2]) + dab)
    link = re.search(r"\[\[([^\]|#]+)", cell)
    return normalize_title(link[1] if link else cell.strip("' "))


def oscar_counts(wikitext):
    """{titre de la page du film: nombre d'Oscars}, lu dans la colonne Awards.

    Une ligne illisible lève une erreur : l'ignorer donnerait un faux 0 à son film.
    """
    counts = {}
    for row in re.split(r"^\|-.*$", clean(wikitext), flags=re.M):
        if not re.match(r"\s*\|[^}]", row):  # introduction, en-têtes, ligne vide
            continue
        # cellules séparées par « || » ou par un « | » en début de ligne, selon les lignes
        cells = [c.strip() for c in re.split(r"\|\|+|^\|", row, flags=re.M) if c.strip()]
        title = linked_title(cells[0])
        number = re.match(r"\d+", cells[2]) if len(cells) >= 4 else None
        if not title or not number:
            raise ValueError(f"ligne illisible dans « {WINNING_FILMS} » : {row.strip()[:200]}")
        counts[title] = int(number[0])
    if not counts:
        raise ValueError(f"tableau introuvable dans « {WINNING_FILMS} »")
    return counts


def best_picture_winners(wikitext):
    """Titres des pages des lauréats : les films en gras de la section « Winners and nominees »."""
    section = re.search(r"^==\s*Winners and nominees\s*==$(.*?)(?=^==[^=])", clean(wikitext), re.S | re.M)
    text = section[1] if section else ""
    winners = {normalize_title(t) for t in re.findall(r"^\|+\s*'''''\[\[([^\]|#]+)", text, re.M)}
    ceremonies = set(re.findall(r"\((\d+)(?:st|nd|rd|th)\)", text))
    if not winners or len(winners) != len(ceremonies):
        raise ValueError(f"{BEST_PICTURE} : {len(winners)} lauréats pour {len(ceremonies)} cérémonies")
    return winners


# --- Moissonneur -------------------------------------------------------------

def harvest(films, refresh=False):
    """Affirmations de Wikipédia sur ces films (lignes de films.csv)."""
    winning_page, picture_page = get_page(WINNING_FILMS, refresh), get_page(BEST_PICTURE, refresh)
    counts = oscar_counts(winning_page["wikitext"])
    winners = best_picture_winners(picture_page["wikitext"])
    claims = []
    for film in films:
        try:
            page = get_page(film["enwiki"], refresh)
            box = infobox(page["wikitext"])
            if not box:
                raise LookupError(f"pas d'infobox de film, mauvaise page ? {film['enwiki']}")
        except LookupError as error:  # sans page de film, Wikipédia ne dit rien : aucune affirmation
            print(error, file=sys.stderr)
            continue

        def add(prop, value, method, origin):
            claims.append(claim(film["imdb_id"], prop, value, "wikipedia", method,
                                origin["fetched_at"], origin["revid"]))

        for value in runtimes(box.get("runtime", "")):
            add("runtime", value, "infobox_field", page)
        for value in release_years(box.get("released", "")):
            add("releaseYear", value, "infobox_field", page)
        for iri in dict.fromkeys(person(name) for name in directors(box.get("director", ""))):
            add("director", iri, "infobox_field", page)

        # Les tableaux peuvent pointer vers une redirection : on compare tous les noms de la page.
        names = {normalize_title(t) for t in [film["enwiki"], page["title"], *page["redirects"]]}
        # Film qui a une page mais absent de la liste des films primés : 0 Oscar.
        oscars = max((counts[name] for name in names & counts.keys()), default=0)
        won_best_picture = bool(names & winners)
        if won_best_picture and oscars == 0:
            raise ValueError(f"{film['enwiki']} : meilleur film mais absent de « {WINNING_FILMS} »")
        add("oscarsWon", oscars, "table_parsing", winning_page)
        if won_best_picture:
            add("award", EX + "OscarBestPicture", "table_parsing", picture_page)
    return claims


def print_coverage(films, claims):
    for prop in PROPERTIES:
        found = {c["entity_id"] for c in claims if c["property"] == prop}
        missing = [f["title"] for f in films if f["imdb_id"] not in found]
        print(f"{prop:12} {len(films) - len(missing)}/{len(films)}"
              + (f"  sans valeur : {', '.join(missing[:10])}" if missing else "")
              + (f" et {len(missing) - 10} autres" if len(missing) > 10 else ""))


def main():
    parser = argparse.ArgumentParser(description="Moissonne Wikipédia en anglais.")
    parser.add_argument("--refresh", action="store_true", help="retélécharger les pages en cache")
    args = parser.parse_args()
    with open(FILMS, encoding="utf-8", newline="") as f:
        films = list(csv.DictReader(f))
    claims = harvest(films, args.refresh)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl(claims, OUTPUT)
    print(f"{len(claims)} affirmations -> {OUTPUT.relative_to(ROOT)}")
    print_coverage(films, claims)


if __name__ == "__main__":
    main()
