import copy
import json
import unittest

import numpy as np

from .boundary import PLAN, Q, draw, examples, register, score, diagnostics, train, contrast


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(PLAN.read_text())

    def test_split(self):
        seen = set()
        a, b = draw(71, seen).values()
        np.testing.assert_array_equal(a[:72], b[:72])
        np.testing.assert_array_equal(a[96:], b[96:])
        for pairs in (a, b):
            self.assertEqual(len(set(map(tuple, pairs))), 224)
            self.assertFalse((5*pairs[:160] > 4*Q).all(1).any())
            self.assertTrue((5*pairs[160:] > 4*Q).all())
        for i in range(2):
            side = b[72+i*12:84+i*12]
            self.assertTrue((10*side[:, i] > 7*Q).all())
            self.assertTrue((5*side[:, i] <= 4*Q).all())
            self.assertTrue((5*side[:, 1-i] > 4*Q).all())
        with self.assertRaises(ValueError):
            draw(71, seen)

    def test_frozen_controls(self):
        for key in self.plan:
            with self.assertRaises(ValueError):
                register({**self.plan, key: None})

    def test_trace(self):
        x, y = examples(draw(72, set())["boundary"], "product")
        arms = {m: train(x, y, 72, 96, m, inspect_model=diagnostics) for m in self.plan["models"]}
        rows = [dict(family=t, seed=s, boundary=arms, uniform=arms) for t, s in register(self.plan)]
        self.assertFalse(score(self.plan, rows)["product"]["corner"]["linked"]["passed"])
        with self.assertRaises(ValueError):
            score(self.plan, rows[:-1])
        with self.assertRaises(ValueError):
            score(self.plan, rows[:-1]+rows[:1])
        bad = copy.deepcopy(rows)
        del bad[-1]["uniform"]["fixed"]
        with self.assertRaises(ValueError):
            score(self.plan, bad)
        arms["linked"]["reset"]["corner"] = float("nan")
        with self.assertRaises(ValueError):
            score(self.plan, rows)

    def test_one_loss_blocks_pass(self):
        rows = [dict(seed=i, boundary={"linked": {"fresh": .9}}) for i in range(10)]
        def check():
            return contrast(rows, "fresh", "linked", lambda r: {"fresh": 1.})
        self.assertTrue(check()["passed"])
        rows[2]["boundary"]["linked"]["fresh"] = 3.
        self.assertFalse(check()["passed"])
        self.assertEqual(check()["worst_seed"], 2)
