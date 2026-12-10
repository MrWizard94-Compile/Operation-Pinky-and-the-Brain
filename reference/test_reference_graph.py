import math
import unittest
from reference_graph import Graph, Node


class GraphTests(unittest.TestCase):
    def setUp(self):
        self.graph = Graph([Node("x", "input"), Node("w", "parameter"),
                            Node("z", "mul", ("x", "w")),
                            Node("q", "add", ("z", "z")),
                            Node("y", "sigmoid", ("q",))], "y")

    def test_analytic_and_numeric_gradient(self):
        for x, w in [(0.5, 0.7), (-2.0, 0.3), (1.0, 0.0)]:
            y, g = self.graph.differentiate({"x": x}, {"w": w})
            expected = 1 / (1 + math.exp(-2*x*w))
            self.assertAlmostEqual(y, expected, places=14)
            self.assertAlmostEqual(g["w"], 2*x*expected*(1-expected), places=13)
            h = 1e-5
            plus = self.graph.evaluate({"x": x}, {"w": w+h})["y"]
            minus = self.graph.evaluate({"x": x}, {"w": w-h})["y"]
            self.assertAlmostEqual(g["w"], (plus-minus)/(2*h), places=8)

    def test_shared_edge_and_disconnected_leaf(self):
        graph = Graph([Node("x", "input"), Node("unused", "input"),
                       Node("y", "mul", ("x", "x"))], "y")
        self.assertEqual(graph.differentiate({"x": 3, "unused": 4}, {}), (9.0, {"x": 6.0, "unused": 0.0}))

    def test_invalid_graphs(self):
        for nodes, out in [([Node("a", "add", ("b", "b"))], "a"),
                           ([Node("a", "input"), Node("a", "input")], "a"),
                           ([Node("a", "unknown")], "a"),
                           ([Node("a", "mul", ())], "a"),
                           ([Node("a", "input")], "b")]:
            with self.subTest(nodes=nodes, out=out), self.assertRaises(ValueError):
                Graph(nodes, out)

    def test_binding_rejections(self):
        for inputs, params in [({}, {"w": 1}), ({"x": 1, "extra": 0}, {"w": 1}),
                               ({"x": float("nan")}, {"w": 1}), ({"x": True}, {"w": 1}),
                               ({"x": 1e308}, {"w": 1e308})]:
            with self.subTest(inputs=inputs, params=params), self.assertRaises(ValueError):
                self.graph.evaluate(inputs, params)

    def test_repeatable_and_extremes(self):
        for x in [-1000, 1000]:
            a = self.graph.differentiate({"x": x}, {"w": 1})
            self.assertEqual(a, self.graph.differentiate({"x": x}, {"w": 1}))
            self.assertEqual(a[0], float(x > 0))


if __name__ == "__main__":
    unittest.main()
