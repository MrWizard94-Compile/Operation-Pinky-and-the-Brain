# Operation Pinky and the Brain

**Wizard Productions AI Studio (WPAI) — Computational Intelligence Research Laboratory**

Status: CPU research prototype. Fixed-topology Aether XOR training and cross-process checkpoint restoration verified; data-driven native scalar graph verified; generalized native training and checkpoint restoration verified; CGP and SEF integration candidates; no general production runtime or GUI yet.

## Mission

Build an executable, observable and composable laboratory for investigating computational intelligence. A graph may contain neural operators, persistent memory, symbolic reasoning, constraint solvers, field-based computation or composite subsystems. Compare homogeneous and heterogeneous architectures under matched tasks, resource budgets and correctness criteria. Preserve negative results and distinguish simulation, source execution, deployment and measured hardware evidence.

## Start here

- [Charter and finite first milestone](docs/CHARTER.md)
- [Project governance pointer](AGENTS.md)
- [Initial evidence and limitations](docs/STARTUP-EVIDENCE.md)
- [Native convergence evidence and checkpoint restoration acceptance](docs/M1-NATIVE-CHECKPOINT.md)
- [Data-driven native scalar graph experiment](docs/M1-NATIVE-SCALAR-GRAPH.md)
- [General graph training and checkpoint acceptance](docs/M1-NATIVE-GRAPH-TRAINING.md)
- [CGP and SEF integration acceptance](docs/M1-INTEGRATION.md)
- Existing [Grok MCP tool definitions](mcps/grok_com_github/tools/) are retained, not connected or executed by the reference graph.

## Run the first executable reference

Python 3.10+ language target; tested locally with Python 3.13.5. Standard library only.

```sh
cd reference
python -B -W error -m unittest -v
```

The reference evaluates ordered scalar DAGs and computes reverse-mode derivatives. It is an independent behavioral oracle for the proposed Aether path, not the production language decision or proof of integration. See the charter for the next finite slice.
