import random
import tempfile
import unittest
from pathlib import Path
import numpy as np
from othello.analysis import exact, load_games, paired, verify
from othello.arena import canonical, openings, standings, tournament
from othello.game import PASS, START, actions, parse, play
from othello.policy import FEATURES, features, load_weights, probabilities, train
from othello.search import alphabeta, mcts, negamax, rollout


class Search(unittest.TestCase):
    def test_terminal_and_pass_sign(self):
        for state, expected in [((1,2), 1), ((2,1), -1), ((0,7), -1), ((1,2**63), 0)]:
            self.assertEqual(rollout(state, random.Random(4)), expected)
        self.assertEqual(negamax((2,1), 1, -float('inf'), float('inf')), -10003)
        for mode in ('uct', 'uniform', 'puct'):
            self.assertEqual(mcts((2,1), 4, mode, np.zeros(len(FEATURES)), random.Random(1)), PASS)

    def test_one_winning_move(self):
        state = (11375966288337634049, 153247933097114878)
        best = [m for m in actions(state) if -exact(play(state,m)) > 0]
        self.assertEqual(best, [parse('h5')])
        self.assertEqual(alphabeta(state, 4, random.Random(1)), best[0])
        for mode in ('uct', 'uniform', 'puct'):
            self.assertEqual(mcts(state, 1200, mode, np.zeros(len(FEATURES)), random.Random(19)), best[0])

    def test_policy(self):
        moves = actions(START)
        x = features(START, moves)
        p = probabilities(x, np.arange(len(FEATURES)))
        np.testing.assert_allclose(p, np.full(4, .25))
        with tempfile.TemporaryDirectory() as d:
            model = Path(d)/"model.json"
            train(12, 4, model)
            before = load_weights(model)
            self.assertTrue(np.any(before))
            train(12, 4, model)
            np.testing.assert_array_equal(before, load_weights(model))

    def test_tournament_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            model = Path(d)/"model.json"
            train(1, 8, model)
            table = tournament(model, d, 1, 2, 1, 3, 1)
            games = load_games(d)
            self.assertEqual(len(games), 12)
            self.assertEqual(len({tuple(g["moves"][:6]) for g in games}), 1)
            self.assertEqual(len({(g["black"],g["white"]) for g in games}), 12)
            for g in games:
                verify(g)
            for row in table:
                self.assertEqual(row["games"], 6)
            self.assertAlmostEqual(sum(r["elo"] for r in table), 6000, delta=.2)
            self.assertEqual(sum(r["points"] for r in table), 12)
            self.assertEqual(paired(games, "puct", "uniform")["n"], 2)
            swapped = standings(list(reversed(games)))
            self.assertEqual([r["elo"] for r in swapped], [r["elo"] for r in table])

    def test_openings(self):
        starts = openings(16, random.Random(8))
        keys = set()
        for line in starts:
            s = START
            for m in line:
                s = play(s, m)
            keys.add(canonical(s))
        self.assertEqual(len(keys), 16)
