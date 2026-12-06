"""Pose une question au graphe et affiche la réponse.

    python -m provenance.queries contradictions
    python -m provenance.queries qui_affirme --film tt15398776 --property oscarsWon
"""
import argparse
import csv
from pathlib import Path

from provenance.claims import EX, FILM, PROPERTIES
from provenance.queries import NAMES, load, run

ROOT = Path(__file__).resolve().parents[3]
GRAPH = ROOT / "data/raw/graphe.ttl"
FILMS = ROOT / "data/sample/films.csv"


def readable(column, value, titles):
    """IRI raccourcies, titre du film à la place de son identifiant."""
    if column == "film":
        imdb_id = value.removeprefix(FILM)
        return titles.get(imdb_id, imdb_id)
    if column == "values":  # SPARQL ne garantit pas l'ordre des valeurs regroupées
        return " ; ".join(sorted(value.split(" ; ")))
    return value.removeprefix(EX).removeprefix("person_")


def table(rows):
    """Colonnes alignées, avec les noms des variables SPARQL en tête."""
    lines = [list(rows[0]), *(list(row.values()) for row in rows)]
    widths = [max(map(len, column)) for column in zip(*lines)]
    return "\n".join("  ".join(cell.ljust(width) for cell, width in zip(line, widths)).rstrip() for line in lines)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m provenance.queries", description="Interroge le graphe RDF-star.")
    parser.add_argument("question", choices=NAMES)
    parser.add_argument("--graph", type=Path, default=GRAPH, help="défaut : data/raw/graphe.ttl")
    parser.add_argument("--film", help="identifiant IMDb (tt…)")
    parser.add_argument("--property", choices=list(PROPERTIES))
    args = parser.parse_args(argv)
    if not args.graph.exists():
        parser.error(f"graphe introuvable : {args.graph}. Le construire avec python -m provenance.build")
    with open(FILMS, encoding="utf-8", newline="") as f:
        titles = {row["imdb_id"]: row["title"] for row in csv.DictReader(f)}
    rows = [{column: readable(column, value, titles) for column, value in row.items()}
            for row in run(load(args.graph), args.question, args.film, args.property)]
    if rows:
        print(table(rows))
    print(f"{len(rows)} ligne(s)")


if __name__ == "__main__":
    main()
