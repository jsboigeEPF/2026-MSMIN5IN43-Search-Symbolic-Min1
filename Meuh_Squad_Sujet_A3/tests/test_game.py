import random
import unittest
from othello.game import FULL, PASS, START, actions, flips, legal, margin, name, parse, play


def reference(state):
    """Oracle indépendant, grille avec contrôle explicite des deux coordonnées."""
    p, o = state
    grid = [[1 if p & (1 << (8*y+x)) else -1 if o & (1 << (8*y+x)) else 0
             for x in range(8)] for y in range(8)]
    captures = {}
    for y in range(8):
        for x in range(8):
            if grid[y][x]:
                continue
            captured = set()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == dy == 0:
                        continue
                    cx, cy = x+dx, y+dy
                    line = []
                    while 0 <= cx < 8 and 0 <= cy < 8 and grid[cy][cx] == -1:
                        line.append(8*cy+cx)
                        cx, cy = cx+dx, cy+dy
                    if 0 <= cx < 8 and 0 <= cy < 8 and grid[cy][cx] == 1:
                        captured.update(line)
            if captured:
                captures[8*y+x] = sum(1 << cell for cell in captured)
    return captures


class Rules(unittest.TestCase):
    def test_initial_and_coordinates(self):
        self.assertEqual({name(m) for m in actions(START)}, {"d3", "c4", "f5", "e6"})
        for m in range(-1, 64):
            self.assertEqual(parse(name(m)), m)
        for token in ("z3", "b0", "33", "d10"):
            with self.assertRaises(ValueError):
                parse(token)

    def test_illegal(self):
        for move in (-2, PASS, 0, 27, 64):
            with self.assertRaises(ValueError):
                play(START, move)

    def test_eight_directions(self):
        center = 27
        ds = (-9, -8, -7, -1, 1, 7, 8, 9)
        p, o = (sum(1 << (center+2*d) for d in ds), sum(1 << (center+d) for d in ds))
        self.assertEqual(play((p, o), center), (0, p | o | (1 << center)))

    def test_pass_and_early_end(self):
        self.assertEqual(actions((2, 1)), [PASS])
        self.assertEqual(play((2, 1), PASS), (1, 2))
        end = play((1, 2), 2)
        self.assertEqual(actions(end), [])
        self.assertEqual(margin(end), -3)
        with self.assertRaises(ValueError):
            play(end, PASS)
        self.assertEqual(margin((0xffffffff, FULL ^ 0xffffffff)), 0)

    def test_perft(self):
        def count(s, depth):
            return sum(count(play(s, a), depth-1) for a in actions(s)) if depth else 1
        self.assertEqual([count(START, i) for i in range(6)], [1, 4, 12, 56, 244, 1396])

    def test_independent_oracle(self):
        rng = random.Random(12)
        for _ in range(12):
            state = START
            while True:
                moves = reference(state)
                self.assertEqual(legal(*state), sum(1 << m for m in moves))
                for m, captured in moves.items():
                    self.assertEqual(flips(*state, m), captured)
                if moves:
                    state = play(state, rng.choice(list(moves)))
                elif reference(state[::-1]):
                    state = play(state, PASS)
                else:
                    self.assertEqual(actions(state), [])
                    break
