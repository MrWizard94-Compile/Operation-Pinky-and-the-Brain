"""A bounded sense–act loop for a single simulated barrier."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from heterogeneous_graph import HeterogeneousGraph


TICK_LIMIT = 8


class Action(Enum):
    ADVANCE = "advance"
    WAIT = "wait"


@dataclass(frozen=True)
class Corridor:
    gate: int
    goal: int
    frames: tuple[dict, ...]

    def __post_init__(self):
        if (type(self.gate) is not int or type(self.goal) is not int
                or not 1 <= self.gate < self.goal <= TICK_LIMIT):
            raise ValueError("gate and goal must define a bounded corridor")
        if (type(self.frames) is not tuple or len(self.frames) != TICK_LIMIT
                or any(type(frame) is not dict for frame in self.frames)):
            raise ValueError("one sensor frame is required for each tick")


@dataclass(frozen=True)
class Observation:
    tick: int
    cell: int
    gate_admitted: bool | None
    refused: tuple[str, ...]


@dataclass(frozen=True)
class Transition:
    observation: Observation
    request: Action
    next_cell: int
    outcome: str


@dataclass(frozen=True)
class Episode:
    transitions: tuple[Transition, ...]
    reached_goal: bool


def feedback(observation: Observation) -> Action:
    """Treat a current refusal at the gate as a request to wait."""
    if observation.gate_admitted is False:
        return Action.WAIT
    return Action.ADVANCE


def repeat_advance(_observation: Observation) -> Action:
    return Action.ADVANCE


def run_episode(corridor: Corridor, graph: HeterogeneousGraph, policy=feedback) -> Episode:
    """Evaluate current sensor bindings and apply one host-owned transition."""
    cell = 0
    transitions = []
    for tick, bindings in enumerate(corridor.frames):
        if cell == corridor.gate:
            decision = graph.evaluate(bindings)
            observation = Observation(tick, cell, decision.eligible, decision.refused)
        else:
            observation = Observation(tick, cell, None, ())

        request = policy(observation)
        if type(request) is not Action:
            raise ValueError("unsupported motion request")
        if request is Action.WAIT:
            next_cell, outcome = cell, "waited"
        elif cell == corridor.gate and observation.gate_admitted is not True:
            next_cell, outcome = cell, "blocked"
        else:
            next_cell, outcome = cell + 1, "advanced"

        transitions.append(Transition(observation, request, next_cell, outcome))
        cell = next_cell
        if cell == corridor.goal:
            break

    return Episode(tuple(transitions), cell == corridor.goal)


def run_published_episode(corridor, governor, name):
    """Run the feedback path on the exact graph admitted by M6 publication."""
    return run_episode(corridor, governor.published_graph(name))
