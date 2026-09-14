"""Validation check 2/4 — physical consistency of an output.

Answers: "is the computed index value physically possible given the inputs?"
This catches a corrupted pipeline or a backend misuse that yields, say, an
mPET of 300 degree C or an index far colder than the air on a hot still day.

The bounds here are deliberately loose envelopes derived from the physics of
these indices, not tight empirical expectations — a validation layer that
rejected unusual-but-valid values would be worse than none. Two rules:

1. Absolute envelope: the index value must sit in a broad plausible band.
2. Relative envelope: for a human-biometeorological index, the value cannot be
   arbitrarily far from the driving conditions. We bound it relative to Ta and
   Tmrt with a wide margin that comfortably contains strong radiant/wind effects.
"""

from __future__ import annotations

import math

from ..interfaces import ThermalIndex, ThermalInputs, ThermalResult
from .sanity import Finding

# Absolute plausible band per index [degree C]. Wide on purpose.
_ABSOLUTE: dict[ThermalIndex, tuple[float, float]] = {
    ThermalIndex.MPET: (-70.0, 90.0),
    ThermalIndex.PET: (-70.0, 90.0),
    ThermalIndex.UTCI: (-90.0, 90.0),
}

# How far above max(Ta, Tmrt) or below min(Ta, Tmrt) an index may fall
# before we flag it. Generous: strong sun can push PET/mPET well above air
# temperature; strong wind can pull it well below. [degree C]
_RELATIVE_MARGIN = 40.0


def check_physical_consistency(
    inputs: ThermalInputs, result: ThermalResult
) -> list[Finding]:
    """Return findings if ``result`` is physically implausible for ``inputs``."""
    findings: list[Finding] = []
    value = result.value

    # A non-finite value silently defeats every comparison below (NaN compares
    # False against any bound), so it must be rejected explicitly. Some
    # backends signal out-of-envelope inputs by returning NaN instead of
    # raising (observed: pythermalcomfort UTCI at v < 0.5 m/s).
    if not math.isfinite(value):
        findings.append(
            Finding(
                check="physical_consistency",
                field=result.index.value,
                message=(
                    f"{result.index.value} = {value} is not a finite number; "
                    f"the backend likely signalled an out-of-envelope input by "
                    f"returning it instead of raising."
                ),
                severity="error",
            )
        )
        return findings

    low, high = _ABSOLUTE[result.index]
    if value < low or value > high:
        findings.append(
            Finding(
                check="physical_consistency",
                field=result.index.value,
                message=(
                    f"{result.index.value} = {value:g} degree C is outside the "
                    f"physically plausible band [{low:g}, {high:g}] degree C."
                ),
                severity="error",
            )
        )

    hot_ref = max(inputs.Ta, inputs.Tmrt)
    cold_ref = min(inputs.Ta, inputs.Tmrt)
    if value > hot_ref + _RELATIVE_MARGIN:
        findings.append(
            Finding(
                check="physical_consistency",
                field=result.index.value,
                message=(
                    f"{result.index.value} = {value:g} degree C exceeds "
                    f"max(Ta, Tmrt) = {hot_ref:g} by more than "
                    f"{_RELATIVE_MARGIN:g} degree C."
                ),
                severity="error",
            )
        )
    if value < cold_ref - _RELATIVE_MARGIN:
        findings.append(
            Finding(
                check="physical_consistency",
                field=result.index.value,
                message=(
                    f"{result.index.value} = {value:g} degree C is below "
                    f"min(Ta, Tmrt) = {cold_ref:g} by more than "
                    f"{_RELATIVE_MARGIN:g} degree C."
                ),
                severity="error",
            )
        )

    return findings
