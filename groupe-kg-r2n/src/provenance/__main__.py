"""Commande unique du pipeline (lot A).

    python -m provenance             interroge les trois sources, puis construit et vérifie le graphe
    python -m provenance --offline   sans réseau : repart des affirmations de data/raw/claims/
    python -m provenance --demo      sans réseau ni moisson : 16 films de data/sample/demo/, sorties dans outputs/demo/

    1. moissonner       data/raw/claims/<source>.jsonl
    2. construire       data/raw/graphe.ttl, ce que disent les sources
    3. résoudre         data/raw/resolved.csv, la valeur choisie pour chaque contradiction
    4. reconstruire     data/raw/graphe_final.ttl, le même graphe plus les valeurs retenues
    5. vérifier         les deux graphes, avec le vérificateur indépendant
    6. visualiser       outputs/graphe.html

Une source en panne n'arrête pas tout : on garde sa dernière moisson, ou on continue sans elle.
Code de retour : 0 si les deux graphes sont conformes, 1 sinon.
"""
import argparse
import csv
import sys
from pathlib import Path

import requests

from provenance import build, resolve, verify, viz
from provenance.claims import write_jsonl
from provenance.demo import DEMO
from provenance.harvest import omdb, wikidata, wikipedia

ROOT = Path(__file__).resolve().parents[2]
FILMS = ROOT / "data/sample/films.csv"
RAW = ROOT / "data/raw"
PAGE = ROOT / "outputs/graphe.html"
DEMO_OUT = ROOT / "outputs/demo"
HARVESTERS = {"wikidata": wikidata.harvest, "wikipedia": wikipedia.harvest, "omdb": omdb.harvest}


def reason(error):
    """Cause d'une panne. Le texte d'une erreur réseau contient l'URL, donc la clé OMDb : on ne l'affiche pas."""
    if isinstance(error, requests.RequestException):
        status = f" {error.response.status_code}" if error.response is not None else ""
        return f"erreur réseau ({type(error).__name__}{status})"
    return str(error)


def harvest(films, claims_dir):
    """Écrit <source>.jsonl pour chaque source. Renvoie les problèmes rencontrés, un texte par source en panne."""
    claims_dir.mkdir(parents=True, exist_ok=True)
    problems = []
    for source, harvester in HARVESTERS.items():
        print(f"{source} : moisson de {len(films)} films…", flush=True)
        path = claims_dir / f"{source}.jsonl"
        try:
            claims = harvester(films)
            if not claims:
                raise ValueError("aucune affirmation reçue")
        # RuntimeError : clé ou quota ; ValueError et LookupError : réponse ou page illisible
        except (requests.RequestException, RuntimeError, ValueError, LookupError) as error:
            fallback = "on garde la moisson précédente" if path.exists() else "on continue sans cette source"
            problems.append(f"{source} en panne, {fallback}. Cause : {reason(error)}")
            print(problems[-1], file=sys.stderr)
            continue
        write_jsonl(claims, path)
        print(f"{source} : {len(claims)} affirmations, {len({c['entity_id'] for c in claims})} films")
    return problems


def pipeline(files, out, page):
    """Des affirmations au graphe vérifié, avec les mêmes commandes qu'à la main. Renvoie True si tout est conforme."""
    files = [str(f) for f in files]
    graph, resolved, final = (str(out / name) for name in ("graphe.ttl", "resolved.csv", "graphe_final.ttl"))
    build.main([*files, "--out", graph])
    resolve.main([*files, "--out", resolved])
    build.main([*files, "--resolved", resolved, "--out", final])
    codes = [verify.main([graph, *files]), verify.main([final, *files, "--resolved", resolved])]
    if any(codes):
        return False
    viz.main([final, "-o", str(page)])
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m provenance", description="Lance tout le pipeline.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true", help="ne pas interroger les sources")
    mode.add_argument("--demo", action="store_true", help="jeu de démonstration, sans réseau")
    args = parser.parse_args(argv)
    claims_dir, out, page = RAW / "claims", RAW, PAGE
    if args.demo:  # ailleurs que data/raw/, pour ne pas écraser les vrais graphes
        claims_dir, out, page = DEMO, DEMO_OUT, DEMO_OUT / "graphe.html"
    problems = []
    if not (args.offline or args.demo):
        with open(FILMS, encoding="utf-8", newline="") as f:
            problems = harvest(list(csv.DictReader(f)), claims_dir)
    files = sorted(claims_dir.glob("*.jsonl"))
    if not files:
        sys.exit(f"Aucune affirmation dans {claims_dir} : lancer d'abord python -m provenance, avec le réseau.")
    ok = pipeline(files, out, page)
    print(f"\nSources utilisées : {', '.join(f.stem for f in files)}")
    for problem in problems:  # rappelés à la fin, pour qu'une source manquante ne passe pas inaperçue
        print(f"ATTENTION : {problem}")
    print("Pipeline terminé, graphes conformes" if ok else "ÉCHEC : graphe non conforme, voir les erreurs plus haut")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
