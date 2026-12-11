"""Bounded ground Horn closure and finite Boolean constraints; no code execution."""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path

MAX_ATOMS, MAX_RULES = 32, 64
MAX_VARIABLES, MAX_CLAUSES, MAX_ASSIGNMENTS = 8, 32, 256
MAX_REQUEST_BYTES = 8192


def count(value, lo, hi, name):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f"{name} outside {lo}..{hi}")
    return value


@dataclass(frozen=True)
class Horn:
    n: int
    facts: tuple[int, ...]
    rules: tuple[tuple[tuple[int, ...], int], ...]

    def __post_init__(self):
        count(self.n, 1, MAX_ATOMS, "atoms")
        if type(self.facts) is not tuple or len(self.facts) > self.n:
            raise ValueError("facts must be a bounded tuple")
        for atom in self.facts:
            count(atom, 0, self.n-1, "fact")
        if tuple(sorted(set(self.facts))) != self.facts:
            raise ValueError("facts must be sorted and unique")
        if type(self.rules) is not tuple or len(self.rules) > MAX_RULES:
            raise ValueError("rules must be a bounded tuple")
        for rule in self.rules:
            if type(rule) is not tuple or len(rule) != 2:
                raise ValueError("rule shape")
            premises, head = rule
            if type(premises) is not tuple or not 1 <= len(premises) <= 2:
                raise ValueError("rule requires one or two premises")
            for atom in premises:
                count(atom, 0, self.n-1, "premise")
            if tuple(sorted(set(premises))) != premises:
                raise ValueError("premises must be sorted and distinct")
            count(head, 0, self.n-1, "head")


@dataclass(frozen=True)
class HornResult:
    known: tuple[int, ...]
    steps: tuple[tuple[int, int], ...]  # head, ordered rule ordinal
    evaluations: int
    passes: int


def infer(problem: Horn) -> HornResult:
    known = set(problem.facts)
    proof = []
    evaluations = passes = 0
    while True:
        changed = False
        passes += 1
        for ordinal, (premises, head) in enumerate(problem.rules):
            evaluations += 1
            if head not in known and all(p in known for p in premises):
                known.add(head)
                proof.append((head, ordinal))
                changed = True
        if not changed:
            break
    return HornResult(tuple(sorted(known)), tuple(proof), evaluations, passes)


def replay(problem: Horn, result: HornResult) -> tuple[int, ...]:
    """Validate derivation order, each provenance edge and terminal fixed point."""
    if type(result) is not HornResult or type(result.steps) is not tuple or len(result.steps)>problem.n-len(problem.facts):
        raise ValueError("proof shape or capacity")
    known = set(problem.facts)
    for step in result.steps:
        if type(step) is not tuple or len(step) != 2:
            raise ValueError("proof step shape")
        head, ordinal = step
        count(head, 0, problem.n-1, "proof head")
        count(ordinal, 0, len(problem.rules)-1, "proof rule")
        premises, expected_head = problem.rules[ordinal]
        if head != expected_head or head in known or not set(premises) <= known:
            raise ValueError("unjustified or repeated proof step")
        known.add(head)
    if tuple(sorted(known)) != result.known or any(
            set(premises) <= known and head not in known for premises,head in problem.rules):
        raise ValueError("proof does not establish complete least closure")
    return tuple(sorted(known))


def closure_oracle(problem: Horn) -> tuple[int, ...]:
    # Independent synchronous set expansion, not the ordered mutation schedule.
    current = frozenset(problem.facts)
    for _ in range(problem.n+1):
        expanded = current | frozenset(head for premises,head in problem.rules if current.issuperset(premises))
        if expanded == current:
            return tuple(sorted(expanded))
        current = expanded
    raise AssertionError("finite monotone bound exceeded")


@dataclass(frozen=True)
class CNF:
    n: int
    clauses: tuple[tuple[int, ...], ...]
    budget: int

    def __post_init__(self):
        count(self.n, 1, MAX_VARIABLES, "variables")
        count(self.budget, 1, MAX_ASSIGNMENTS, "assignment budget")
        if type(self.clauses) is not tuple or len(self.clauses)>MAX_CLAUSES:
            raise ValueError("clauses must be bounded tuple")
        for clause in self.clauses:
            if type(clause) is not tuple or len(clause)>3:
                raise ValueError("clause width")
            for literal in clause:
                count(literal, -self.n, self.n, "literal")
                if literal == 0:
                    raise ValueError("zero is not a literal")


@dataclass(frozen=True)
class CNFResult:
    status: str
    mask: int
    tested: int


def satisfies(problem: CNF, mask: int) -> bool:
    count(mask, 0, (1<<problem.n)-1, "assignment mask")
    return all(any(bool(mask & (1 << (abs(lit)-1))) == (lit>0)
                   for lit in clause) for clause in problem.clauses)


def solve(problem: CNF) -> CNFResult:
    total = 1 << problem.n
    limit = min(total, problem.budget)
    for mask in range(limit):
        if satisfies(problem, mask):
            return CNFResult("SAT", mask, mask+1)
    return CNFResult("UNSAT" if limit==total else "UNKNOWN", -1, limit)


def cnf_oracle(problem: CNF) -> CNFResult:
    # Independent assignment tuples, reversed variable order to enumerate masks.
    from itertools import product
    tested = 0
    for vals in product((False,True), repeat=problem.n):
        if tested >= problem.budget:
            return CNFResult("UNKNOWN", -1, tested)
        values = dict(enumerate(reversed(vals), 1))
        ok = all(any(values[abs(lit)] if lit>0 else not values[abs(lit)]
                     for lit in clause) for clause in problem.clauses)
        tested += 1
        if ok:
            return CNFResult("SAT", sum(int(v)*(2**(i-1)) for i,v in values.items()), tested)
    return CNFResult("UNSAT", -1, tested)


def unique_object(pairs):
    result = {}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def decode_request(raw: bytes):
    if type(raw) is not bytes or len(raw)>MAX_REQUEST_BYTES:
        raise ValueError("request exceeds byte envelope")
    try:
        value=json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    except (UnicodeError, RecursionError, json.JSONDecodeError) as exc:
        raise ValueError("malformed request") from exc
    if type(value) is not dict:
        raise ValueError("request is an object")
    if value.get("schema")=="pinky.horn/v1" and set(value)=={"schema","n","facts","rules"}:
        if type(value["facts"]) is not list or type(value["rules"]) is not list or len(value["rules"])>MAX_RULES:
            raise ValueError("Horn list envelope")
        rules=[]
        for r in value["rules"]:
            if type(r) is not list or len(r)!=2 or type(r[0]) is not list:
                raise ValueError("rule JSON shape")
            rules.append((tuple(r[0]),r[1]))
        return Horn(value["n"],tuple(value["facts"]),tuple(rules))
    if value.get("schema")=="pinky.cnf/v1" and set(value)=={"schema","n","clauses","budget"}:
        if type(value["clauses"]) is not list or len(value["clauses"])>MAX_CLAUSES or any(type(c) is not list for c in value["clauses"]):
            raise ValueError("clause JSON shape")
        return CNF(value["n"],tuple(map(tuple,value["clauses"])),value["budget"])
    raise ValueError("unsupported request schema or fields")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request",type=Path)
    args=parser.parse_args()
    try:
        with args.request.open("rb") as f:
            problem=decode_request(f.read(MAX_REQUEST_BYTES+1))
        result=infer(problem) if isinstance(problem,Horn) else solve(problem)
        if isinstance(problem,Horn):
            replay(problem,result)
        print(json.dumps(asdict(result),sort_keys=True))
    except (ValueError,OSError) as exc:
        parser.exit(2, f"reasoning refused: {exc}\n")


if __name__=="__main__":
    main()
