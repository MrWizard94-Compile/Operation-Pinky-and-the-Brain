import math
import unittest
from fixed_experiment import S, MIN, MAX, checked, div, mul, sigmoid, train
from xor_experiment import SEEDS


class FixedTests(unittest.TestCase):
    def test_signed_arithmetic_and_overflow(self):
        self.assertEqual(div(-7, 3), -2)
        self.assertEqual(div(7, -3), -2)
        self.assertEqual(mul(-S//2, 3*S), -3*S//2)
        for fn, args in [(checked, (MAX+1,)), (div, (MIN, -1)), (mul, (MAX, 2))]:
            with self.assertRaises(OverflowError):
                fn(*args)
        with self.assertRaises(ZeroDivisionError):
            div(1, 0)

    def test_sigmoid_grid(self):
        previous = -1
        for i in range(-1600, 1601):
            y = sigmoid(i*S//100)
            self.assertGreaterEqual(y, previous)
            self.assertLessEqual(abs(y/S - 1/(1+math.exp(-i/100))), 1e-5)
            previous = y
        self.assertEqual(sigmoid(0), S//2)
        self.assertEqual(sigmoid(-17*S), 0)
        self.assertEqual(sigmoid(17*S), S)

    def test_training_acceptance(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                r = train(seed)
                self.assertTrue(r['passed'], r)
                self.assertLessEqual(r['epochs'], 20000)
                a,b,c,d = r['outputs_whole']
                self.assertLessEqual(a, S//10)
                self.assertGreaterEqual(b, 9*S//10)
                self.assertGreaterEqual(c, 9*S//10)
                self.assertLessEqual(d, S//10)
