"""Désaccords en milieu de partie et première position durablement défavorable."""
from concurrent.futures import ProcessPoolExecutor
from math import inf
import random

from .analysis import exact, load_games
from .arena import score
from .experiments import dump
from .game import CORNERS, START, actions, flips, legal, name, parse, play
from .search import alphabeta, negamax


def explain(state, move):
    after = play(state,move)
    replies = legal(*after)
    return dict(move=name(move), d5=-negamax(after,4,-inf,inf), flips=flips(*state,move).bit_count(),
                replies=replies.bit_count(), corner_replies=(replies & CORNERS).bit_count())


def positions(game):
    state = START
    yield state
    for move in game["moves"]:
        state = play(state,parse(move))
        yield state


def midgame(game):
    """Deux observations prévues, après les demi-coups 22 et 32 ou un demi-coup plus tard."""
    states = list(positions(game))
    samples = []
    for base in (22,32):
        n = base + int(game["white"] == "puct")
        if n >= len(states)-1 or len(actions(states[n])) < 2:
            continue
        state = states[n]
        rng = random.Random(90137 + game["id"]*100+n)
        ab = alphabeta(state,3,rng)
        learned = parse(game["moves"][n])
        row=dict(game=game["id"],ply=n+1,state=state,black=(n%2==0),
                 puct=name(learned),alphabeta=name(ab))
        if ab != learned:
            row.update(learned=explain(state,learned), reference=explain(state,ab))
        samples.append(row)
    return samples


def estimate(state, own_turn, depth):
    exact_end = (state[0]|state[1]).bit_count() >= 58
    if exact_end:
        value = exact(state)
    else:
        value = negamax(state,depth,-inf,inf)
    return dict(value=value if own_turn else -value, method="exact" if exact_end else f"D{depth}")


def loss(game):
    states = list(positions(game))
    side = int(game["white"] == "puct")
    trace = [dict(ply=n, **estimate(states[n],n%2==side,3)) for n in range(6,len(states))]
    nonnegative = [r["ply"] for r in trace if r["value"] >= 0]
    onset = nonnegative[-1]+1 if nonnegative else None
    row=dict(game=game["id"], opponent=game["black"] if side else game["white"],
             onset=onset, trace=trace, black=not side)
    if onset is not None:
        row.update(move=game["moves"][onset-1], mover="puct" if (onset-1)%2==side else row["opponent"],
                   before5=estimate(states[onset-1],(onset-1)%2==side,5),
                   after5=estimate(states[onset],onset%2==side,5))
    return row


def run_diagnostics(folder,model,workers):
    import json
    from hashlib import sha256
    config=json.loads((folder/"tournoi.json").read_text(encoding="utf-8"))
    if config["model_sha256"] != sha256(model.read_bytes()).hexdigest():
        raise ValueError("Le modèle doit correspondre au tournoi à analyser")
    games=load_games(folder)
    duels=[g for g in games if {g["black"],g["white"]}=={"alphabeta","puct"}]
    defeats=[g for g in games if "puct" in (g["black"],g["white"]) and score(g,"puct")==0]
    with ProcessPoolExecutor(workers) as pool:
        mid=[r for group in pool.map(midgame,duels) for r in group]
        losses=list(pool.map(loss,defeats))
    out=folder/"extension"
    out.mkdir(exist_ok=True,parents=True)
    dump(out/"desaccords.json",mid)
    dump(out/"defaites.json",losses)
    print(len(mid),"positions de milieu et",len(losses),"défaites analysées",flush=True)
