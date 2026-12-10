import unittest

from xor_experiment import network, initialize, metrics, step, train, SEEDS


class XORTests(unittest.TestCase):
    def test_network_and_initialization(self):
        graph = network()
        self.assertEqual(len(graph.parameters), 13)
        self.assertEqual(graph.inputs, {'x0', 'x1'})
        self.assertEqual(initialize(graph, 11), initialize(graph, 11))
        self.assertNotEqual(initialize(graph, 11), initialize(graph, 23))

    def test_gradient_update_against_independent_loss_difference(self):
        graph = network()
        params = initialize(graph, 11)
        updated = step(graph, params)
        for name in params:
            h = 1e-5
            plus = dict(params, **{name: params[name] + h})
            minus = dict(params, **{name: params[name] - h})
            derivative = (metrics(graph, plus)[0] - metrics(graph, minus)[0]) / (2*h)
            self.assertAlmostEqual(updated[name], params[name] - 2*derivative, places=9)

    def test_all_preregistered_seeds(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                result = train(seed)
                self.assertTrue(result['passed'], result)
                self.assertLess(result['final_loss'], result['initial_loss'])
                self.assertLessEqual(result['epochs'], 20000)
                a, b, c, d = result['outputs']
                self.assertLessEqual(a, 0.1)
                self.assertGreaterEqual(b, 0.9)
                self.assertGreaterEqual(c, 0.9)
                self.assertLessEqual(d, 0.1)


if __name__ == '__main__':
    unittest.main()
