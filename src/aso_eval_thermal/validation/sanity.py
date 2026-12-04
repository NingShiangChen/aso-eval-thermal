"""Validation check 1/4 — input sanity.

Answers: "are these inputs physically meaningful before we compute anything?"
This is distinct from ``weather-prep`` (which only asks whether inputs are
*parseable*). Here we bound each field to a generous but physical envelope and
flag violations. Bounds are intentionally wide — the goal is to catch genuine
errors (a humidity of 650 %, a negative wind speed, a Tmrt of 900 degree C from
a unit slip), not to enforce a narrow "typical" range.
"""

from __future__ import annotations

import math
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
    ("work", "activity (added metabolic work)", 0.0, 1000.0, "W"),
    ("ht", "height", 0.5, 2.5, "m"),
    ("mbody", "body mass", 20.0, 250.0, "kg"),
    ("age", "age", 0.0, 120.0, "years"),
)


# Envelope for the diameter of a globe thermometer [m].
_GLOBE_DIAMETER_BOUNDS_M = (0.005, 1.0)

# (key in the reference conditions, label, exclusive low, inclusive high, unit).
_REFERENCE_BOUNDS: tuple[tuple[str, str, float, float, str], ...] = (
    ("wind_height_m", "height of the wind measurement", 0.0, 1000.0, "m"),
    ("sensor_height_m", "sensor height", 0.0, 1000.0, "m"),
    ("globe_emissivity", "globe emissivity", 0.0, 1.0, ""),
)


def check_input_sanity(inputs: ThermalInputs) -> list[Finding]:
    """Return findings for out-of-envelope inputs (empty list == clean)."""
    return list(_iter_findings(inputs))


def _iter_findings(inputs: ThermalInputs) -> Iterator[Finding]:
    for field, label, low, high, unit in _BOUNDS:
        value = float(getattr(inputs, field))
        # A value that is not a finite number is refused outright. NaN makes
        # every comparison false, so without this test it would pass the
        # envelope below and reach a backend (0.3: it did).
        if not math.isfinite(value):
            yield Finding(
                check="input_sanity",
                field=field,
                message=f"{label} = {value} is not a finite number.",
                severity="error",
            )
            continue
        if value < low or value > high:
            hint = ""
            # A temperature that is out of range in degree C but in range once
            # read as kelvin: say so, and never convert on a guess.
            if unit == "degree C" and low <= value - 273.15 <= high:
                hint = (
                    " The value would be in range if it were in kelvin; if it "
                    "is, label the unit ('K') so that it is converted and the "
                    "conversion is disclosed."
                )
            yield Finding(
                check="input_sanity",
                field=field,
                message=(
                    f"{label} = {value:g} {unit} is outside the physical range "
                    f"[{low:g}, {high:g}] {unit}.{hint}"
                ),
                severity="error",
            )

    # The 10 m wind derived for UTCI, when present.
    if inputs.v10 is not None and not (math.isfinite(float(inputs.v10)) and float(inputs.v10) >= 0.0):
        yield Finding(
            check="input_sanity", field="v10",
            message=f"wind speed at 10 m = {float(inputs.v10)} m/s is not a non-negative finite number.",
            severity="error",
        )

    # Heights and the globe's emissivity, where they were given: finite and
    # physically possible. (weather-prep refuses a wind height <= 0 itself.)
    for key, label, low, high, unit in _REFERENCE_BOUNDS:
        raw = (inputs.extra or {}).get(key)
        if raw is None:
            continue
        number = float(raw)
        if not math.isfinite(number) or not low < number <= high:
            yield Finding(
                check="input_sanity", field=key,
                message=f"{label} = {number} {unit} is outside the range ({low:g}, {high:g}] {unit}.".replace("  ", " "),
                severity="error",
            )

    # Globe diameter (present only for a globe reading). The envelope is wide;
    # its purpose is to catch a diameter given in millimetres without a label.
    diameter = (inputs.extra or {}).get("globe_diameter_m")
    if diameter is not None:
        d_low, d_high = _GLOBE_DIAMETER_BOUNDS_M
        if not math.isfinite(float(diameter)):
            yield Finding(
                check="input_sanity", field="globe_diameter_m",
                message=f"globe diameter = {float(diameter)} is not a finite number.",
                severity="error",
            )
        elif not d_low <= float(diameter) <= d_high:
            hint = ""
            if d_low <= float(diameter) / 1000.0 <= d_high:
                hint = (
                    " The value would be in range if it were in millimetres; "
                    "if it is, label the unit ('mm') so that it is converted "
                    "and the conversion is disclosed."
                )
            yield Finding(
                check="input_sanity",
                field="globe_diameter_m",
                message=(
                    f"globe diameter = {float(diameter):g} m is outside the range "
                    f"[{d_low:g}, {d_high:g}] m.{hint}"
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
