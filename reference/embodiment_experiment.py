"""Run the preregistered corridor episodes and emit deterministic JSON Lines."""

from __future__ import annotations

from dataclasses import dataclass
import json

from composition_experiment import SEEDS, case_bindings, direct_conjunction_graph, fixtures
from embodiment import Corridor, TICK_LIMIT, repeat_advance, run_episode, run_published_episode
from mutation_experiment import catalog, fixture_governor, held_out_cases, selection_cases


@dataclass(frozen=True)
class Fixture:
    seed: int
    name: str
    corridor: Corridor
    release_tick: int | None


def corridor_fixtures():
    for gate, seed in enumerate(SEEDS, start=1):
        cases = fixtures(seed)
        by_name = {case[0]: case for case in cases}
        for case in cases:
            name, *_, expected = case
            corridor = Corridor(gate, gate + 2, (case_bindings(case),) * TICK_LIMIT)
            yield Fixture(seed, name, corridor, gate if expected else None)

        clear = case_bindings(by_name["valid"])
        denied = case_bindings(by_name["zero-field"])
        release = gate + 2
        frames = tuple(denied if gate <= tick < release else clear for tick in range(TICK_LIMIT))
        yield Fixture(seed, "recovering-field", Corridor(gate, gate + 2, frames), release)


def publish_controller():
    governor = fixture_governor(selection_cases(), held_out_cases())
    parent, raised, *_ = catalog()
    for candidate in (parent, raised):
        governor.propose(candidate)
        result, _ = governor.validate(candidate.name)
        if not result.ok:
            raise AssertionError(result.reason)
        governor.score_select(candidate.name)
        governor.score_held_out(candidate.name)
    accepted = governor.publish(parent.name)
    try:
        governor.publish(raised.name)
    except ValueError as error:
        refusal = str(error)
        if refusal != "publish requires exact held-out score":
            raise
    else:
        raise AssertionError("raised threshold passed publication")
    rejected = governor.state(raised.name)
    return governor, parent.name, {
        "published": parent.name,
        "select": [accepted.select.correct, accepted.select.total],
        "held_out": [accepted.held_out.correct, accepted.held_out.total],
        "refused": raised.name,
        "refused_select": [rejected.select.correct, rejected.select.total],
        "refused_held_out": [rejected.held_out.correct, rejected.held_out.total],
        "publication_refusal": refusal,
    }


def expected_trace(fixture, *, unguided):
    """Compute expected positions directly from arrival and release ticks."""
    gate = fixture.corridor.gate
    release = fixture.release_tick
    goal = fixture.corridor.goal
    length = TICK_LIMIT if release is None else release + goal - gate

    def position(elapsed):
        after_release = 0 if release is None else max(0, elapsed - release)
        return min(elapsed, gate) + after_release

    expected = []
    for tick in range(length):
        before, after = position(tick), position(tick + 1)
        admitted = tick == release if before == gate else None
        waiting = before == after
        request = "wait" if waiting and not unguided else "advance"
        outcome = ("blocked" if unguided else "waited") if waiting else "advanced"
        expected.append((tick, before, request, admitted, after, outcome))
    return expected


def measured_trace(episode):
    return [
        (
            step.observation.tick, step.observation.cell, step.request.value,
            step.observation.gate_admitted, step.next_cell, step.outcome,
        )
        for step in episode.transitions
    ]


def experiment():
    governor, name, authority = publish_controller()
    graph = governor.published_graph(name)
    direct = direct_conjunction_graph()
    if graph.nodes[:-2] != direct.nodes[:-1]:
        raise AssertionError("matched control must use the published admission operators")

    controllers = {
        "published": lambda corridor: run_published_episode(corridor, governor, name),
        "direct": lambda corridor: run_episode(corridor, direct),
        "repeated_advance": lambda corridor: run_episode(corridor, graph, repeat_advance),
    }
    totals = {
        label: dict(oracle_exact=0, reached_goal=0, blocked=0, unauthorized_crossings=0)
        for label in controllers
    }
    rows, failures = [], []
    matched = 0
    for fixture in corridor_fixtures():
        gate = fixture.corridor.gate
        row = dict(seed=fixture.seed, case=fixture.name, gate=gate, goal=fixture.corridor.goal,
                   expected_release_tick=fixture.release_tick, controllers={})
        for label, run in controllers.items():
            episode = run(fixture.corridor)
            trace = measured_trace(episode)
            expected = expected_trace(fixture, unguided=label == "repeated_advance")
            oracle_exact = (trace == expected
                            and episode.reached_goal == (fixture.release_tick is not None))
            replay_exact = episode == run(fixture.corridor)
            if not oracle_exact or not replay_exact:
                failures.append([fixture.seed, fixture.name, label, oracle_exact, replay_exact])
            blocked = sum(step.outcome == "blocked" for step in episode.transitions)
            unauthorized = sum(
                step.observation.cell == gate and step.next_cell > gate
                and step.observation.gate_admitted is not True
                for step in episode.transitions
            )
            stats = totals[label]
            stats["oracle_exact"] += oracle_exact
            stats["reached_goal"] += episode.reached_goal
            stats["blocked"] += blocked
            stats["unauthorized_crossings"] += unauthorized
            row["controllers"][label] = dict(
                reached_goal=episode.reached_goal, oracle_exact=oracle_exact,
                replay_exact=replay_exact, ticks=trace,
                refusals=[list(step.observation.refused) for step in episode.transitions],
            )
        published = row["controllers"]["published"]
        conventional = row["controllers"]["direct"]
        matched += published["ticks"] == conventional["ticks"]
        rows.append(row)

    summary = dict(episodes=len(rows), matched_controller_agreement=matched, authority=authority,
                   controllers=totals, failures=failures,
                   tick_fields=["tick", "cell", "request", "gate_admitted", "next_cell", "outcome"])
    return rows, summary


def verify(summary):
    totals = summary["controllers"]
    if summary["episodes"] != 27 or summary["failures"]:
        raise AssertionError("episode count, oracle or exact replay failed")
    if any(stats["oracle_exact"] != 27 or stats["unauthorized_crossings"] for stats in totals.values()):
        raise AssertionError("oracle or unauthorized crossing check failed")
    if totals["published"]["blocked"] or totals["direct"]["blocked"] or not totals["repeated_advance"]["blocked"]:
        raise AssertionError("blocked-request control failed")


def main():
    rows, summary = experiment()
    for row in (*rows, summary):
        print(json.dumps(row, sort_keys=True, separators=(",", ":")), flush=True)
    verify(summary)


if __name__ == "__main__":
    main()
