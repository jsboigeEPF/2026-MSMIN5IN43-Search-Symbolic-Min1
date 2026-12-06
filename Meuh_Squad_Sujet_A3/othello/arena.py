"""Ouvertures appariées, tournoi déterministe, estimation Elo et journaux rejouables."""
import csv
import hashlib
import itertools
import json
import random
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from .deep import iterative
from .game import START, actions, name, play, sign, squares
from .policy import load_weights
from .search import alphabeta, mcts

AGENTS = ("alphabeta", "uct", "uniform", "puct")


def canonical(state):
    """Clé invariante sous les huit symétries du carré."""
    variants = []
    for reflection in (False, True):
        for rotation in range(4):
            boards = []
            for board in state:
                bits = 0
                for cell in squares(board):
                    x, y = cell % 8, cell // 8
                    if reflection:
                        x = 7-x
                    for _ in range(rotation):
                        x, y = 7-y, x
                    bits |= 1 << (8*y+x)
                boards.append(bits)
            variants.append(tuple(boards))
    return min(variants)


def openings(count, rng):
    result, seen = [], set()
    for _ in range(max(1000, 100*count)):
        state, line = START, []
        for _ in range(6):
            moves = actions(state)
            if not moves:
                break
            move = rng.choice(moves)
            line.append(move)
            state = play(state, move)
        if len(line) != 6 or not actions(state):
            continue
        key = canonical(state)
        if key not in seen:
            seen.add(key)
            result.append(tuple(line))
            if len(result) == count:
                return result
    raise ValueError("Trop d’ouvertures distinctes demandées pour six demi-coups")


def choose(agent, state, rng, sims, depth, weights):
    if agent == "alphabeta":
        return alphabeta(state, depth, rng)
    return mcts(state, sims, agent, weights, rng)


def match(task):
    gid, opening_id, opening, black, white, seed, sims, depth, weights, *options = task
    profiles, cpu_ms = options if options else ({}, None)
    samples = []
    rng = random.Random(seed)
    state, line = START, list(opening)
    for move in opening:
        state = play(state, move)
    costs = [0., 0.]
    decisions = [0, 0]
    while moves := actions(state):
        side = len(line) % 2
        if len(moves) == 1:
            move = moves[0]
        else:
            agent = (black, white)[side]
            mode, policy = profiles.get(agent, (agent, weights))
            info = {}
            start = time.process_time()
            if cpu_ms is None:
                move = choose(mode, state, rng, sims, depth, policy)
            else:
                deadline = start + cpu_ms/1000
                if mode == "iterative":
                    move, info["depth"] = iterative(state, deadline)
                else:
                    move = mcts(state, 2**31, mode, policy, rng, deadline, info)
            elapsed = time.process_time() - start
            costs[side] += elapsed
            if cpu_ms is not None:
                samples.append(dict(ply=len(line)+1, agent=agent, ms=1000*elapsed, **info))
            decisions[side] += 1
        state = play(state, move)
        line.append(move)
    black_board, white_board = state if len(line) % 2 == 0 else state[::-1]
    return dict(id=gid, opening=opening_id, black=black, white=white, seed=seed,
                black_count=black_board.bit_count(), white_count=white_board.bit_count(),
                moves=[name(a) for a in line], cpu_s=costs, decisions=decisions,
                **({"timings": samples} if cpu_ms is not None else {}))


def score(game, agent):
    value = (1 + sign(game["black_count"] - game["white_count"]))/2
    return value if game["black"] == agent else 1-value


def standings(games, agents=AGENTS):
    """Bradley–Terry avec demi-point pour une nulle et a priori gaussien (300 Elo)."""
    design, observed = [], []
    for game in games:
        row = np.zeros(len(agents))
        row[agents.index(game["black"])] = 1
        row[agents.index(game["white"])] = -1
        design.append(row)
        observed.append(score(game, game["black"]))
    x = np.asarray(design)
    scale = 400 / np.log(10)
    precision = (scale/300)**2
    theta = np.zeros(len(agents))
    for _ in range(50):
        expected = 1/(1+np.exp(-(x @ theta)))
        gradient = x.T @ (observed - expected) - precision*theta
        info = x.T @ ((expected*(1-expected))[:, None] * x) + precision*np.eye(len(agents))
        delta = np.linalg.solve(info, gradient)
        theta += delta
        if np.max(np.abs(delta)) < 1e-10:
            break
    rows = []
    for agent, rating in zip(agents, 1500+scale*theta):
        played = [g for g in games if agent in (g["black"], g["white"])]
        scores = [score(g, agent) for g in played]
        cpu = sum(g["cpu_s"][int(g["white"] == agent)] for g in played)
        decisions = sum(g["decisions"][int(g["white"] == agent)] for g in played)
        rows.append(dict(agent=agent, games=len(played), wins=scores.count(1),
                         draws=scores.count(.5), losses=scores.count(0), points=sum(scores),
                         elo=round(float(rating), 1), ms=round(1000*cpu/max(1, decisions), 2)))
    return sorted(rows, key=lambda row: -row["elo"])


def tournament(model, output, pairs, sims, depth, seed, workers):
    if min(pairs, sims, depth, workers) < 1:
        raise ValueError("Les budgets et le nombre de processus doivent être positifs")
    weights = load_weights(model)
    rng = random.Random(seed)
    starts = openings(pairs, rng)
    tasks = []
    for i, line in enumerate(starts, 1):
        for a, b in itertools.combinations(AGENTS, 2):
            for black, white in ((a,b), (b,a)):
                tasks.append((len(tasks)+1, i, line, black, white, rng.getrandbits(63),
                              sims, depth, weights))
    if workers == 1:
        games = list(map(match, tasks))
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            games = list(pool.map(match, tasks))
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    config = dict(pairs=pairs, simulations=sims, depth=depth, seed=seed, workers=workers,
                  opening_plies=6, model_sha256=hashlib.sha256(Path(model).read_bytes()).hexdigest())
    (out/"tournoi.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    (out/"parties.jsonl").write_text("".join(json.dumps(g)+"\n" for g in games), encoding="utf-8")
    table = standings(games)
    with (out/"classement.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=table[0].keys())
        writer.writeheader()
        writer.writerows(table)
    return table
