"""Télécharge quelques instances DIMACS de coloration dans data/raw/ (non commité).

Source : https://mat.tepper.cmu.edu/COLOR/instances.html (M. Trick). Les nombres chromatiques
ci-dessous sont recopiés de la colonne « optimal coloring » de cette page ; ils servent de
vérité terrain et ne sont jamais utilisés pour fabriquer un résultat.

Usage : python -m cartago.fetch_dimacs [--all]
"""
from __future__ import annotations

import argparse
import pathlib
import urllib.request

from .graph import Graph, parse_dimacs

BASE = "https://mat.tepper.cmu.edu/COLOR/instances/"
RAW_DIR = pathlib.Path(__file__).resolve().parents[2] / "data" / "raw"

# nom -> nombre chromatique annoncé par la page source
KNOWN_CHI = {
    "myciel3": 4, "myciel4": 5, "myciel5": 6, "myciel6": 7,
    "queen5_5": 5, "queen6_6": 7, "queen7_7": 7, "queen8_8": 9,
    "anna": 11, "david": 11, "huck": 11, "jean": 10, "games120": 9,
    "miles250": 8, "miles500": 20, "miles750": 31,
    "le450_5a": 5, "le450_15a": 15, "mulsol.i.1": 49, "zeroin.i.1": 49,
}
DEFAULT = ["myciel3", "myciel4", "myciel5", "myciel6", "queen5_5", "queen6_6", "queen7_7",
           "queen8_8", "anna", "david", "huck", "jean", "games120", "miles250", "miles500",
           "le450_5a", "mulsol.i.1"]


def fetch(name: str, dest: pathlib.Path = RAW_DIR) -> pathlib.Path:
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / f"{name}.col"
    if not path.exists():
        with urllib.request.urlopen(f"{BASE}{name}.col", timeout=30) as r:  # noqa: S310
            data = r.read()
        path.write_bytes(data)
    return path


def load(name: str, raw_dir: pathlib.Path = RAW_DIR) -> Graph:
    g = parse_dimacs((pathlib.Path(raw_dir) / f"{name}.col").read_text(), name=name)
    g.meta.update({"family": "dimacs", "known_chi": KNOWN_CHI.get(name)})
    return g


def available(raw_dir: pathlib.Path = RAW_DIR) -> list[str]:
    return [n for n in KNOWN_CHI if (pathlib.Path(raw_dir) / f"{n}.col").exists()]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--all", action="store_true", help="toutes les instances de KNOWN_CHI")
    args = ap.parse_args()
    for name in (KNOWN_CHI if args.all else DEFAULT):
        p = fetch(name)
        g = load(name)
        print(f"{name:12s} n={g.n:4d} m={g.m:6d} chi(source)={KNOWN_CHI[name]}  -> {p}")


if __name__ == "__main__":
    main()
