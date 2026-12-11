"""Admitted conventional phase-ring operators. Not THCE; stdlib only."""
from __future__ import annotations

import cmath
import math
import random
from dataclasses import dataclass


MAX_WIDTH = 32
MIN_POINTS = 32
MAX_POINTS = 128


@dataclass(frozen=True)
class FieldFeature:
    winding: float
    min_amplitude: float
    max_phase_step: float
    prediction: int
    admitted: bool
    reason: str


def analytic_phase_field(width, charge, seed, noise=True):
    """Centered analytic charge field on a square lattice. Stdlib, finite."""
    if type(width) is not int or not 16 <= width <= MAX_WIDTH:
        raise ValueError("width outside 16..32")
    if type(charge) is not int or charge not in (-2, -1, 1, 2):
        raise ValueError("charge outside admitted set")
    if type(seed) is not int:
        raise ValueError("seed")
    cx = cy = (width - 1) / 2
    rng = random.Random(seed)
    # One global carrier phase (scalar), matching the M4 conventional analytic field.
    carrier = rng.uniform(-math.pi, math.pi)
    field = []
    for y in range(width):
        row = []
        for x in range(width):
            phase = charge * math.atan2(y - cy, x - cx) + carrier
            if noise:
                phase += rng.uniform(-0.02, 0.02)
            row.append(cmath.rect(1.0, phase))
        field.append(tuple(row))
    return tuple(field), (cx, cy), width / 4


def _bilinear(field, x, y):
    height = len(field)
    width = len(field[0])
    if not (0 <= x <= width - 1 and 0 <= y <= height - 1):
        raise ValueError("contour out of bounds")
    i = int(math.floor(x))
    j = int(math.floor(y))
    i1 = min(i + 1, width - 1)
    j1 = min(j + 1, height - 1)
    dx = x - i
    dy = y - j
    low = field[j][i] + dx * (field[j][i1] - field[j][i])
    high = field[j1][i] + dx * (field[j1][i1] - field[j1][i])
    return low + dy * (high - low)


def contour_samples(field, center, radius, direction, n_points):
    if type(field) is not tuple or not field or any(type(row) is not tuple for row in field):
        raise ValueError("field shape")
    height = len(field)
    width = len(field[0])
    if height != width or not 16 <= width <= MAX_WIDTH:
        raise ValueError("field shape")
    if any(len(row) != width for row in field):
        raise ValueError("ragged field")
    if any(type(z) is not complex or not math.isfinite(z.real) or not math.isfinite(z.imag)
           for row in field for z in row):
        raise ValueError("nonfinite field")
    if type(center) is not tuple or len(center) != 2:
        raise ValueError("center")
    cx, cy = center
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in (cx, cy, radius)):
        raise ValueError("center/radius")
    if radius <= 0:
        raise ValueError("radius")
    if direction not in ("CW", "CCW"):
        raise ValueError("direction")
    if type(n_points) is not int or not MIN_POINTS <= n_points <= MAX_POINTS:
        raise ValueError("sample count")
    if cx - radius < 0 or cy - radius < 0 or cx + radius > width - 1 or cy + radius > height - 1:
        raise ValueError("contour out of bounds")
    samples = []
    for k in range(n_points):
        theta = 2 * math.pi * k / n_points
        if direction == "CW":
            theta = -theta
        samples.append(_bilinear(field, cx + radius * math.cos(theta), cy + radius * math.sin(theta)))
    return tuple(samples)


def ring_observations(samples):
    if type(samples) is not tuple or not MIN_POINTS <= len(samples) <= MAX_POINTS:
        raise ValueError("ring shape")
    if any(type(z) is not complex or not math.isfinite(z.real) or not math.isfinite(z.imag) for z in samples):
        raise ValueError("nonfinite ring")
    amps = [abs(z) for z in samples]
    deltas = []
    for i, z in enumerate(samples):
        nxt = samples[(i + 1) % len(samples)]
        deltas.append(cmath.phase(nxt * z.conjugate()))
    return dict(
        winding=sum(deltas) / (2 * math.pi),
        min_amplitude=min(amps),
        max_phase_step=max(abs(d) for d in deltas),
    )


def admit_ring(samples):
    observed = ring_observations(samples)
    if observed["min_amplitude"] <= 1e-8:
        raise ValueError("undefined or too-small contour magnitude")
    if observed["max_phase_step"] >= math.pi / 2:
        raise ValueError("sampled phase step too large")
    return observed


def zero_amplitude_field(width):
    if type(width) is not int or not 16 <= width <= MAX_WIDTH:
        raise ValueError("width")
    return tuple(tuple(0j for _ in range(width)) for _ in range(width))


def field_feature(field, center, radius, direction="CCW", n_points=64, expected_sign=None):
    """Guarded conventional winding feature. Never imports THCE."""
    try:
        samples = contour_samples(field, center, radius, direction, n_points)
        observed = admit_ring(samples)
    except ValueError as exc:
        return FieldFeature(0.0, 0.0, 0.0, 0, False, str(exc))
    winding = observed["winding"]
    prediction = 1 if winding > 0.5 else -1 if winding < -0.5 else 0
    admitted = prediction != 0
    reason = "ok"
    if expected_sign is not None:
        if type(expected_sign) is not int or expected_sign not in (-1, 1):
            raise ValueError("expected_sign")
        if prediction != expected_sign:
            admitted = False
            reason = "sign mismatch"
    return FieldFeature(
        float(winding),
        float(observed["min_amplitude"]),
        float(observed["max_phase_step"]),
        prediction,
        admitted,
        reason,
    )
