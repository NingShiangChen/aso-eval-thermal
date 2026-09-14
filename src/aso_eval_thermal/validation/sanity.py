"""Validation check 1/4 — input sanity.

Answers: "are these inputs physically meaningful before we compute anything?"
This is distinct from ``weather-prep`` (which only asks whether inputs are
*parseable*). Here we bound each field to a generous but physical envelope and
flag violations. Bounds are intentionally wide — the goal is to catch genuine
errors (a humidity of 650 %, a negative wind speed, a Tmrt of 900 degree C from
a unit slip), not to enforce a narrow "typical" range.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

from ..interfaces import ThermalInputs


@dataclass(frozen=True)
class Finding:
    """A single validation issue."""

    check: str          # which check produced this ("input_sanity")
    field: str          # the offending field or quantity
    message: str        # human-readable description
    severity: str       # "error" (block) or "warning" (annotate)


# (field, human label, low, high, unit). Wide physical envelopes.
_BOUNDS: tuple[tuple[str, str, float, float, str], ...] = (
    ("Ta", "air temperature", -90.0, 60.0, "degree C"),
    ("RH", "relative humidity", 0.0, 100.0, "%"),
    ("Tmrt", "mean radiant temperature", -90.0, 120.0, "degree C"),
    ("v", "wind speed", 0.0, 75.0, "m/s"),
    ("icl", "clothing insulation", 0.0, 5.0, "clo"),
    ("ht", "height", 0.5, 2.5, "m"),
    ("mbody", "body mass", 20.0, 250.0, "kg"),
    ("age", "age", 0.0, 120.0, "years"),
)


def check_input_sanity(inputs: ThermalInputs) -> list[Finding]:
    """Return findings for out-of-envelope inputs (empty list == clean)."""
    return list(_iter_findings(inputs))


def _iter_findings(inputs: ThermalInputs) -> Iterator[Finding]:
    for field, label, low, high, unit in _BOUNDS:
        value = float(getattr(inputs, field))
        if value < low or value > high:
            yield Finding(
                check="input_sanity",
                field=field,
                message=(
                    f"{label} = {value:g} {unit} is outside the physical range "
                    f"[{low:g}, {high:g}] {unit}."
                ),
                severity="error",
            )

    # Coded categoricals.
    if inputs.sex not in (1, 2):
        yield Finding(
            check="input_sanity", field="sex",
            message=f"sex code {inputs.sex} is not 1 (male) or 2 (female).",
            severity="error",
        )
    if inputs.pos not in (1, 2):
        yield Finding(
            check="input_sanity", field="pos",
            message=f"position code {inputs.pos} is not 1 (standing) or 2 (sitting).",
            severity="error",
        )

    # Unit-plausibility warning: RH is percent throughout this framework. A
    # value at or below 1 almost certainly means the record carries a 0-1
    # fraction (a real outdoor RH of <= 1 % is vanishingly rare). The gate
    # does NOT convert — silently guessing units is exactly the failure mode
    # the contract exists to prevent — it forces the ambiguity into the report.
    if 0.0 < inputs.RH <= 1.0:
        yield Finding(
            check="input_sanity", field="RH",
            message=(
                f"RH = {inputs.RH:g} % is at or below 1 %; this looks like a "
                f"0-1 fraction rather than percent. Declare the unit and "
                f"convert explicitly before reporting."
            ),
            severity="warning",
        )

    # Cross-field warning: Tmrt far below Ta at night is possible, but Tmrt
    # wildly above Ta with no radiant load hint is worth annotating, not blocking.
    if inputs.Tmrt - inputs.Ta > 50.0:
        yield Finding(
            check="input_sanity", field="Tmrt",
            message=(
                f"Tmrt exceeds Ta by {inputs.Tmrt - inputs.Ta:g} degree C; "
                f"verify the radiant-load inputs."
            ),
            severity="warning",
        )
