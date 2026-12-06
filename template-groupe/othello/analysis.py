"""Relecture et expertise exhaustive des cinq dernières cases vides."""
import json
from functools import lru_cache
from pathlib import Path
import numpy as np
from .arena import AGENTS, score
from .game import PASS, START, actions, flips, margin, name, parse, play, sign


@lru_cache(maxsize=60000)
def exact(state):
    """Différence finale de disques garantie au joueur au trait."""
    moves = actions(state)
    return max(-exact(play(state, move)) for move in moves) if moves else margin(state)


def variation(state, first):
    """Ligne optimale après un premier coup imposé, avec passes."""
    line = [name(first)]
    state = play(state, first)
    while moves := actions(state):
        move = max(moves, key=lambda a: -exact(play(state, a)))
        line.append(name(move))
        state = play(state, move)
    return " ".join(line)


def verify(game):
    state = START
    for token in game["moves"]:
        state = play(state, parse(token))
    if actions(state):
        raise ValueError(f"Partie {game['id']} incomplète")
    black, white = state if len(game["moves"]) % 2 == 0 else state[::-1]
    if (black.bit_count(), white.bit_count()) != (game["black_count"], game["white_count"]):
        raise ValueError(f"Score incohérent pour la partie {game['id']}")


def paired(games, a, b):
    groups = {}
    for g in games:
        if {g["black"], g["white"]} == {a, b}:
            groups.setdefault(g["opening"], []).append(score(g, a))
    if not groups or any(len(pair) != 2 for pair in groups.values()):
        raise ValueError("Paires d'ouvertures incomplètes")
    means = np.mean(list(groups.values()), axis=1)
    rng = np.random.default_rng(2027)
    samples = rng.choice(means, size=(10000, len(means)), replace=True).mean(axis=1)
    low, high = np.quantile(samples, [.025, .975])
    return dict(n=2*len(means), points=float(means.sum()*2), low=float(low), high=float(high))


def investigate(games):
    stats = {a: dict(decisions=0, suboptimal=0, worsened=0, regret=0) for a in AGENTS}
    surprise, errors = None, {}
    for game in games:
        verify(game)
        state = START
        for ply, token in enumerate(game["moves"], 1):
            move = parse(token)
            empty = 64 - (state[0] | state[1]).bit_count()
            moves = actions(state) if empty <= 5 else []
            if len(moves) > 1:
                agent = game["black" if ply%2 else "white"]
                val = {a: -exact(play(state, a)) for a in moves}
                best = max(moves, key=val.get)
                gap = val[best] - val[move]
                status = sign(val[best]) - sign(val[move])
                s = stats[agent]
                s["decisions"] += 1
                s["suboptimal"] += int(gap > 0)
                s["worsened"] += int(status > 0)
                s["regret"] += gap
                used_flips = {a: flips(*state, a).bit_count() for a in moves}
                greedy = max(moves, key=lambda a: (used_flips[a], val[a]))
                case = dict(game=game["id"], ply=ply, agent=agent, black=ply%2==1,
                            state=state, move=move, best=best, greedy=greedy, values=val,
                            flips=used_flips, black_count=game["black_count"], white_count=game["white_count"])
                if gap and (agent not in errors or (status, gap) > errors[agent][0]):
                    errors[agent] = ((status, gap), case)
                if gap == 0 and used_flips[move] < used_flips[greedy] and val[move] > val[greedy]:
                    rank = (sign(val[move])-sign(val[greedy]), val[move]-val[greedy])
                    if surprise is None or rank > surprise[0]:
                        surprise = (rank, case)
            state = play(state, move)
    return stats, (surprise[1] if surprise else None), {a: obj[1] for a,obj in errors.items()}


def load_games(folder):
    return [json.loads(line) for line in (Path(folder)/"parties.jsonl").read_text(
        encoding="utf-8").splitlines() if line.strip()]
