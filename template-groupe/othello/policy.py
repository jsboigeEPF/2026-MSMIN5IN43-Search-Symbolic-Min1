"""Politique linéaire symétrique entraînée avec la récompense finale de self-play."""
import json
from pathlib import Path
import numpy as np
from .game import CORNERS, FULL, PASS, START, actions, legal, margin, place, sign

FEATURES = ("coin", "bord hors coin", "diagonale de coin vide", "voisin axial de coin vide",
            "mobilité adverse", "coins accessibles à l’adversaire", "prises en début", "prises en fin")
CORNER_OF = {}
for corner, dx, dy in ((0,1,8), (7,-1,8), (56,1,-8), (63,-1,-8)):
    for delta in (dx, dy, dx+dy):
        CORNER_OF[corner+delta] = (1 << corner, delta == dx+dy)


def features(state, moves):
    p, o = state
    empty = FULL ^ (p | o)
    phase = 1 - empty.bit_count() / 60
    rows = []
    for move in moves:
        enemy, own = place(p, o, move)
        replies = legal(enemy, own)
        gain = (o.bit_count() - enemy.bit_count()) / 8
        corner, diagonal = CORNER_OF.get(move, (0, False))
        near = bool(corner & empty)
        is_corner = bool((1 << move) & CORNERS)
        edge = move % 8 in (0,7) or move // 8 in (0,7)
        rows.append((is_corner, edge and not is_corner, near and diagonal, near and not diagonal,
                     replies.bit_count()/12, (replies & CORNERS).bit_count(),
                     gain*(1-phase), gain*phase))
    return np.asarray(rows, dtype=float)


def probabilities(matrix, weights):
    logits = matrix @ weights
    values = np.exp(logits - logits.max())
    return values / values.sum()


def load_weights(path):
    model = json.loads(Path(path).read_text(encoding="utf-8"))
    w = np.asarray(model["weights"], dtype=float)
    if model.get("features") != list(FEATURES) or w.shape != (len(FEATURES),) or not np.isfinite(w).all():
        raise ValueError("Modèle incompatible avec les caractéristiques")
    return w


def train(games, seed, output):
    if games < 1:
        raise ValueError("Nombre de parties strictement positif requis")
    rng = np.random.default_rng(seed)
    w = np.zeros(len(FEATURES))
    m, v = np.zeros_like(w), np.zeros_like(w)
    batch_gradient = np.zeros_like(w)
    history = []
    batch_start = updates = 0
    for number in range(1, games+1):
        state, colour = START, 1
        trace = np.zeros_like(w)
        while moves := actions(state):
            if moves == [PASS]:
                state = state[::-1]
            else:
                if len(moves) == 1:
                    move = moves[0]
                else:
                    x = features(state, moves)
                    probs = probabilities(x, w)
                    i = rng.choice(len(moves), p=probs)
                    trace += colour * (x[i] - probs @ x)
                    move = moves[i]
                state = place(*state, move)
            colour = -colour
        black_result = colour * sign(margin(state))
        batch_gradient += black_result * trace
        if number % 12 == 0 or number == games:
            updates += 1
            g = batch_gradient / (number - batch_start)
            m = .9*m + .1*g
            v = .999*v + .001*g*g
            w += .065 * (m / (1-.9**updates)) / (np.sqrt(v / (1-.999**updates)) + 1e-8)
            batch_gradient.fill(0)
            batch_start = number
            history.append({"games": number, "weights": w.tolist()})
    model = dict(features=FEATURES, weights=w.tolist(), games=games, seed=seed, history=history)
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(model, ensure_ascii=False, indent=2), encoding="utf-8")
    return model
