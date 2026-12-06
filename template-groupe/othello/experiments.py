"""Reproduire les tournois entre versions, entre graines et à temps CPU égal."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
import hashlib
import json
from pathlib import Path
import random

import numpy as np
from .analysis import verify
from .arena import match, openings, standings
from .policy import load_weights, train

STEPS = (0, 120, 240, 480, 960)
SEEDS = (3107, 3108, 3109, 3110, 3111, 3112)


def checkpoint_policies(path):
    model = json.loads(path.read_text(encoding="utf-8"))
    final = load_weights(path)
    hist = {row["games"]: np.array(row["weights"]) for row in model["history"]}
    hist[0] = np.zeros_like(final)
    if model["games"] != 960 or not np.array_equal(hist[960], final):
        raise ValueError("Politique et historique à 960 parties requis")
    return {f"v{n}": ("puct", hist[n]) for n in STEPS}


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def series(folder, profiles, duels, pairs, seed, workers, ms=None):
    rng = random.Random(seed)
    tasks = []
    for i, line in enumerate(openings(pairs, rng), 1):
        for a,b in duels:
            for black,white in ((a,b),(b,a)):
                tasks.append((len(tasks)+1,i,line,black,white,rng.getrandbits(63),
                              48,3,None,profiles,ms))
    with ProcessPoolExecutor(workers) as pool:
        games = list(pool.map(match,tasks))
    for g in games:
        verify(g)
    folder.mkdir(exist_ok=True,parents=True)
    (folder/"parties.jsonl").write_text("".join(json.dumps(g)+"\n" for g in games),encoding="utf-8")
    config = dict(seed=seed, openings=pairs, opening_plies=6, duels=duels, cpu_ms=ms,
                  fixed_simulations=48 if ms is None else None, profiles={})
    for key,(mode,w) in profiles.items():
        config["profiles"][key] = dict(mode=mode, weights=w.tolist() if w is not None else None)
    if ms is None and any("alphabeta" in d for d in duels):
        config["depth"]=3
    dump(folder/"protocole.json",config)
    if len(duels) == len(profiles)*(len(profiles)-1)//2:
        dump(folder/"classement.json",standings(games,tuple(profiles)))
    print(folder,len(games),"parties relues",flush=True)


def run(stage, folder, model, workers):
    extension = folder/"extension"
    policies = checkpoint_policies(model)
    if stage == "versions":
        series(extension/"versions",policies,list(combinations(policies,2)),16,78121,workers)
    elif stage == "cpu":
        profiles={"iterative":("iterative",None),"uct":("uct",None),"puct":policies["v960"]}
        series(extension/"cpu",profiles,list(combinations(profiles,2)),12,78122,workers,18)
    elif stage == "seeds":
        for seed in SEEDS:
            if seed == SEEDS[0]:
                path=model
            else:
                path=extension/"modeles"/f"{seed}.json"
                train(960,seed,path)
            records=json.loads(path.read_text(encoding="utf-8"))
            if records["seed"] != seed or records["games"] != 960:
                raise ValueError("Métadonnées d’entraînement incompatibles")
            profiles={"puct":("puct",load_weights(path)),"uniform":("uniform",None),
                      "uct":("uct",None),"alphabeta":("alphabeta",None)}
            folder_seed=extension/"graines"/str(seed)
            series(folder_seed,profiles,[("puct",a) for a in profiles if a!="puct"],8,78123,workers)
            dump(folder_seed/"entrainement.json",dict(seed=seed,games=960,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    else:
        from .diagnostics import run_diagnostics
        run_diagnostics(folder,model,workers)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=["versions","cpu","seeds","analyse","tout"])
    parser.add_argument("--dir",type=Path,default=Path("resultats"))
    parser.add_argument("--model",type=Path,default=Path("resultats/politique.json"))
    parser.add_argument("--workers",type=int,default=4)
    args=parser.parse_args()
    if args.workers < 1:
        parser.error("--workers doit être positif")
    for stage in (["versions","cpu","seeds","analyse"] if args.stage=="tout" else [args.stage]):
        run(stage,args.dir,args.model,args.workers)


if __name__=="__main__":
    main()
