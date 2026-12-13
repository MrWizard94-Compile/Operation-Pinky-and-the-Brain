"""Full permutation domain for a content-addressed, two-hop destination query."""
from itertools import permutations, product
from pathlib import Path
import tempfile

from memory_ledger import Ledger
from symbolic_reasoning import Horn, infer, replay


def routing():
    keys = [bytes([i >> j & 1 for j in range(32)]) for i in range(4)]
    orders = list(permutations(range(4)))
    correct = dict(join=0, homogeneous=0, conjunction=0, ledger_only=0, graph_only=0)
    counts = [[0]*4 for _ in range(4)]
    with tempfile.TemporaryDirectory() as folder:
        for index, bindings in enumerate(orders):
            ledger = Ledger(Path(folder)/str(index))
            ledger.create()
            ledger.remember_many(zip(keys, bindings))
            for key in range(4):
                entry = ledger.recall(keys[key])['hits'][0].value
                for route in orders:
                    # Reverse topological order requires propagation across passes.
                    rules = tuple(((i+4,), 8+route[i]) for i in range(4))
                    rules += tuple(((i,), i+4) for i in range(4))
                    graph = Horn(12, (entry,), rules)
                    exits = replay(graph, infer(graph))
                    # Pure Horn alternative can encode the binding edges too.
                    all_rules = rules+tuple(((12+i,), bindings[i]) for i in range(4))
                    full = Horn(16, (12+key,), all_rules)
                    direct = replay(full, infer(full))
                    for dest in range(4):
                        target = route[bindings[key]] == dest
                        needed = route.index(dest)
                        counts[entry][needed] += 1
                        correct['join'] += ((8+dest in exits) == target)
                        correct['homogeneous'] += ((8+dest in direct) == target)
                        correct['conjunction'] += ((entry == 0 and needed == 0) == target)
                        # Optimal one-view rule on the complete product is always false.
                        correct['ledger_only'] += int(not target)
                        correct['graph_only'] += int(not target)
    # All Boolean products on the equality table. Additive thresholds have
    # nested column sets after sorting by column score, so enumerate prefixes.
    def score(rows):
        return sum(((i == j) == bool(rows[i] & (1 << j))) for i,j in product(range(4),repeat=2))
    rectangle = max(score([b if a & (1 << i) else 0 for i in range(4)])
                    for a,b in product(range(16),repeat=2))
    nested = max(score([sum(1 << j for j in order[:n]) for n in lengths])
                 for order in orders for lengths in product(range(5),repeat=4))
    if (counts != [[576]*4 for _ in range(4)] or rectangle != 13 or nested != 13
            or correct != dict(join=9216, homogeneous=9216, conjunction=7488,
                               ledger_only=6912, graph_only=6912)):
        raise AssertionError((counts, correct, rectangle, nested))
    return dict(queries=9216, correct=correct, frequencies=counts,
                best_rectangle=rectangle, best_additive=nested, cells=16)


if __name__ == '__main__':
    print(routing())
