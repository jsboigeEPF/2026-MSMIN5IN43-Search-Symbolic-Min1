import random
import unittest
from math import inf
from time import process_time

import numpy as np
from othello.arena import match
from othello.analysis import verify
from othello.deep import Tree, iterative
from othello.game import PASS, START, actions, play
from othello.search import negamax
from othello.experiments import STEPS, checkpoint_policies
from pathlib import Path


class Experiments(unittest.TestCase):
    def test_bounds_pass_and_depth(self):
        tree=Tree()
        for state in (START, play(START,19), (2,1), (0,7)):
            for depth in (1,3,2):
                correct=negamax(state,depth,-inf,inf)
                for alpha,beta in ((correct-2,correct-1),(correct+1,correct+2),(-inf,inf)):
                    value=tree.solve(state,depth,alpha,beta)
                    if correct <= alpha:
                        self.assertLessEqual(value,alpha)
                    elif correct >= beta:
                        self.assertGreaterEqual(value,beta)
                    else:
                        self.assertEqual(value,correct)
    def test_timeout_and_solved_end(self):
        move,depth=iterative(START,process_time()-1)
        self.assertIn(move,actions(START))
        self.assertEqual(depth,0)
        state=(11375966288337634049,153247933097114878)
        move,depth=iterative(state,process_time()+1)
        self.assertEqual(depth,64-(state[0]|state[1]).bit_count())
        self.assertGreater(-Tree().solve(play(state,move),depth-1),0)
    def test_checkpoints(self):
        path=Path(__file__).resolve().parents[1]/"resultats"/"politique.json"
        profiles=checkpoint_policies(path)
        self.assertEqual(list(profiles),[f"v{n}" for n in STEPS])
        self.assertFalse(profiles["v0"][1].any())
        for earlier,later in zip(STEPS,STEPS[1:]):
            self.assertFalse(np.array_equal(profiles[f"v{earlier}"][1],profiles[f"v{later}"][1]))
    def test_timing_records(self):
        g=match((1,1,(),"i","u",17,3,2,None,{"i":("iterative",None),"u":("uct",None)},1))
        verify(g)
        self.assertEqual(sum(g["decisions"]),len(g["timings"]))
        for t in g["timings"]:
            self.assertGreater(t["ms"],0)
            self.assertIn("depth" if t["agent"]=="i" else "simulations",t)
