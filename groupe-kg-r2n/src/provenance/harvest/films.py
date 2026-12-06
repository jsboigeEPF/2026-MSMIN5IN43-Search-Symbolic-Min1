"""Périmètre du projet (contrat C2) : écrit data/sample/films.csv (lot A).

    python -m provenance.harvest.films

Les films nommés à l'Oscar du meilleur film, cérémonies 73 (2001) à 98 (2026). Trois étapes :
    1. la page Wikipédia « Academy Award for Best Picture » donne la liste des films ;
    2. Wikipédia donne la fiche Wikidata (QID) de chaque film ;
    3. la fiche Wikidata donne son identifiant IMDb.

La liste ne vient pas de Wikidata, où il manque des nominations récentes : le périmètre écarterait
justement des films sur lesquels Wikidata est incomplet, et fausserait la comparaison des sources.

films.csv est un contrat : le régénérer demande une PR approuvée par les trois membres.
"""
import csv
import re

from provenance.harvest.wikidata import CACHE, FILMS, IMDB_ID, fetch, get_json, values

API = "https://en.wikipedia.org/w/api.php"
PAGE = "Academy Award for Best Picture"
FIRST, LAST = 73, 98
BATCH = 50  # titres par requête, le maximum de l'API


def query(**params):
    return get_json(API, {"action": "query", "format": "json", "formatversion": 2, "redirects": 1, **params})["query"]


def nominees(wikitext, first=FIRST, last=LAST):
    """{cérémonie: [pages Wikipédia des films]}, lauréat en premier.

    Un bloc de tableau commence par « ! rowspan="5"| … (73rd) », puis chaque film est une ligne
    « | ''[[Page|Titre]]'' ». Le rowspan annonce le nombre de films : on vérifie qu'on les a tous."""
    ceremonies = {}
    for block in re.split(r"^!\s*(?=rowspan)", wikitext, flags=re.M)[1:]:
        head = re.match(r'rowspan="?(\d+)"?.*\((\d+)(?:st|nd|rd|th)\)', block)
        if not head or not first <= int(head[2]) <= last:
            continue
        block = block.split("\n|}")[0]  # fin du tableau
        # italique ('' ou ''''') = film ; gras seul (''') = producteur du lauréat
        films = re.findall(r"^\|\s*(?:'''''|'')\[\[([^\]|#]+)", block, re.M)
        if len(films) != int(head[1]):
            raise ValueError(f"cérémonie {head[2]} : {len(films)} films lus, {head[1]} annoncés")
        ceremonies[int(head[2])] = films
    if missing := set(range(first, last + 1)) - set(ceremonies):
        raise ValueError(f"cérémonies introuvables dans « {PAGE} » : {sorted(missing)}")
    return ceremonies


def wikidata_ids(titles):
    """[(titre actuel de la page, QID)], dans l'ordre des titres demandés."""
    found = []
    for i in range(0, len(titles), BATCH):
        batch = titles[i:i + BATCH]
        answer = query(titles="|".join(batch), prop="pageprops", ppprop="wikibase_item")
        renamed = {r["from"]: r["to"] for key in ("normalized", "redirects") for r in answer.get(key, [])}
        qids = {p["title"]: p.get("pageprops", {}).get("wikibase_item") for p in answer["pages"]}
        for title in batch:
            while title in renamed:
                title = renamed[title]
            if not qids.get(title):
                raise ValueError(f"pas de fiche Wikidata pour la page « {title} »")
            found.append((title, qids[title]))
    return found


def rows(pages, cache=CACHE):
    """Lignes de films.csv pour ces pages Wikipédia."""
    found = wikidata_ids(pages)
    entries = fetch([qid for _, qid in found], "info|claims", cache)  # même cache que le moissonneur
    result = []
    for title, qid in found:
        imdb = [v for v in values(entries[qid]["response"], IMDB_ID, best=True) if v.startswith("tt")]
        if len(imdb) != 1:
            raise ValueError(f"{title} ({qid}) : un identifiant IMDb attendu, {imdb} trouvé")
        result.append({"imdb_id": imdb[0], "qid": qid, "title": re.sub(r" \([^)]*film\)$", "", title), "enwiki": title})
    return result


def main():
    page = query(titles=PAGE, prop="revisions", rvprop="content", rvslots="main")["pages"][0]
    ceremonies = nominees(page["revisions"][0]["slots"]["main"]["content"])
    films = rows([film for number in sorted(ceremonies) for film in ceremonies[number]])
    with open(FILMS, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, ["imdb_id", "qid", "title", "enwiki"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(films)
    print(f"{len(films)} films, {len(ceremonies)} cérémonies -> {FILMS}")


if __name__ == "__main__":
    main()
