"""Alpha-bêta avec approfondissement itératif et table de transposition locale."""
from dataclasses import dataclass
from math import inf
from time import process_time

from .game import CORNERS, PASS, actions, margin, place, sign
from .search import evaluate


@dataclass
class Entry:
    value: float
    bound: str
    move: int


class Tree:
    def __init__(self, deadline=None):
        self.deadline = deadline
        self.entries = {}
        self.preferred = {}

    def solve(self, state, depth, alpha=-inf, beta=inf):
        if self.deadline is not None and process_time() >= self.deadline:
            raise TimeoutError
        key = (state, depth)
        initial_a, initial_b = alpha, beta
        hit = self.entries.get(key)
        if hit:
            if hit.bound == "exact":
                return hit.value
            if hit.bound == "lower":
                alpha = max(alpha, hit.value)
            else:
                beta = min(beta, hit.value)
            if alpha >= beta:
                return hit.value
        moves = actions(state)
        if not moves:
            delta = margin(state)
            return 10000*sign(delta) + delta
        if moves == [PASS]:
            return -self.solve(state[::-1], depth, -beta, -alpha)
        if depth == 0:
            return evaluate(state)
        preferred = self.preferred.get(state)
        moves.sort(key=lambda m: (m != preferred, not (CORNERS & (1 << m))))
        value, first = -inf, moves[0]
        for move in moves:
            candidate = -self.solve(place(*state, move), depth-1, -beta, -alpha)
            if candidate > value:
                first, value = move, candidate
            alpha = max(alpha, value)
            if alpha >= beta:
                break
        bound = "lower" if value >= initial_b else "upper" if value <= initial_a else "exact"
        self.entries[key] = Entry(value, bound, first)
        self.preferred[state] = first
        return value


def iterative(state, deadline):
    moves = actions(state)
    if not moves:
        raise ValueError("Position terminale")
    fallback = moves[0]
    if len(moves) == 1:
        return fallback, 0
    tree = Tree(deadline)
    completed = 0
    for depth in range(1, 65 - (state[0] | state[1]).bit_count()):
        try:
            tree.solve(state, depth)
        except TimeoutError:
            break
        fallback = tree.entries[(state,depth)].move
        completed = depth
    return fallback, completed
