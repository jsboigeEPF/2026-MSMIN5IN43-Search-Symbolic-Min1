"""Recherche adversariale et Monte-Carlo. Chaque valeur a un point de vue explicite."""
from dataclasses import dataclass, field
from math import log, sqrt
from random import Random
from time import process_time

from .game import CORNERS, PASS, actions, legal, margin, place, sign, squares
from .policy import CORNER_OF, features, probabilities


def evaluate(state):
    p, o = state
    empties = 64 - (p | o).bit_count()
    vulnerable = sum(1 << cell for cell, (corner, _) in CORNER_OF.items() if not (p | o) & corner)
    corners = (p & CORNERS).bit_count() - (o & CORNERS).bit_count()
    mobility = legal(p, o).bit_count() - legal(o, p).bit_count()
    risk = (p & vulnerable).bit_count() - (o & vulnerable).bit_count()
    return 40*corners + 4*mobility - 8*risk + (3 if empties <= 12 else .25)*margin(state)


def negamax(state, depth, alpha, beta):
    p, o = state
    mask = legal(p, o)
    if not mask:
        if legal(o, p):
            return -negamax((o, p), depth, -beta, -alpha)
        diff = margin(state)
        return 10000*sign(diff) + diff
    if depth == 0:
        return evaluate(state)
    best = -float("inf")
    for group in (mask & CORNERS, mask & ~CORNERS):
        for move in squares(group):
            value = -negamax(place(p, o, move), depth-1, -beta, -alpha)
            best = max(best, value)
            alpha = max(alpha, best)
            if alpha >= beta:
                return best
    return best


def alphabeta(state, depth, rng):
    moves = actions(state)
    if not moves or depth < 1:
        raise ValueError("Position terminale ou profondeur invalide")
    if len(moves) == 1:
        return moves[0]
    rng.shuffle(moves)
    moves.sort(key=lambda i: not ((1 << i) & CORNERS))
    best, choice = -float("inf"), moves[0]
    for move in moves:
        value = -negamax(place(*state, move), depth-1, -float("inf"), -best)
        if value > best:
            best, choice = value, move
    return choice


def sample_square(mask, rng):
    # Choix uniforme parmi les bits actifs par rang.
    rank = rng.randrange(mask.bit_count())
    for _ in range(rank):
        mask &= mask-1
    return (mask & -mask).bit_length()-1


def rollout(state, rng):
    p, o = state
    colour = 1
    while True:
        moves = legal(p, o)
        if moves:
            p, o = place(p, o, sample_square(moves, rng))
        elif legal(o, p):
            p, o = o, p
        else:
            return colour * sign(margin((p, o)))
        colour = -colour


@dataclass
class Node:
    state: tuple[int, int]
    visits: int = 0
    total: int = 0  # Valeurs du point de vue du joueur au trait dans CE nœud.
    moves: list | None = None
    priors: dict = field(default_factory=dict)
    children: dict = field(default_factory=dict)

    def prepare(self, mode, weights, rng):
        moves = actions(self.state)
        rng.shuffle(moves)  # Départage reproductible, sans préférence géométrique.
        self.moves = moves
        if mode == "puct" and len(moves) > 1:
            priors = probabilities(features(self.state, moves), weights)
            self.priors = dict(zip(moves, priors))
        elif mode != "uct" and moves:
            self.priors = dict.fromkeys(moves, 1/len(moves))

    def select(self, mode):
        if mode == "uct":
            if len(self.children) < len(self.moves):
                return self.moves[len(self.children)]
            factor = sqrt(2*log(self.visits))
            return max(self.moves, key=lambda a: (
                -self.children[a].total/self.children[a].visits
                + factor/sqrt(self.children[a].visits)))
        factor = 1.5*sqrt(max(1, self.visits))
        def score(move):
            child = self.children.get(move)
            visits = child.visits if child else 0
            mean = -child.total/visits if visits else 0
            return mean + factor*self.priors[move]/(1+visits)
        return max(self.moves, key=score)


def mcts(state, simulations, mode, weights, rng: Random, deadline=None, diagnostics=None):
    if mode not in {"uct", "uniform", "puct"} or simulations < 1:
        raise ValueError("Mode MCTS ou budget invalide")
    root = Node(state)
    root.prepare(mode, weights, rng)
    if not root.moves:
        raise ValueError("Position terminale")
    if len(root.moves) == 1:
        return root.moves[0]
    for iteration in range(simulations):
        if deadline is not None and iteration and process_time() >= deadline:
            break
        node = root
        path = [node]
        while True:
            if node.moves is None:
                node.prepare(mode, weights, rng)
            if not node.moves:
                value = sign(margin(node.state))
                break
            move = node.select(mode)
            child = node.children.get(move)
            if child is None:
                child = Node(node.state[::-1] if move == PASS else place(*node.state, move))
                node.children[move] = child
                path.append(child)
                value = rollout(child.state, rng)
                break
            path.append(child)
            node = child
        for visited in reversed(path):
            visited.visits += 1
            visited.total += value
            value = -value
    if diagnostics is not None:
        diagnostics["simulations"] = root.visits
    return max(root.children, key=lambda a: (root.children[a].visits,
                                             -root.children[a].total/root.children[a].visits))
