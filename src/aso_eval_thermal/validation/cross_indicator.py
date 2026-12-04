"""Validation check — cross-indicator comparison (warnings only).

Answers: "do the indices computed for the same condition differ by more than
they usually do?" A single index can look individually plausible yet be wrong;
comparing indices that share drivers can draw attention to that.

These indices are not identical (different reference conditions and body
models), so they are not required to be equal, and from 0.3 on a large
difference **does not block**. The two levels below are
not method requirements: no source says that mPET and PET, or the three
indices, must lie within a given distance of each other, and a level that
blocks would stop values that a backend computed correctly. What the levels
were introduced for — a value computed with arguments in the wrong places —
is caught directly by the recomputation check (``recompute.py``), which does
not rely on a gap. The findings here are therefore warnings: they reach the
report and ask the reader to look, and nothing more.
"""

from __future__ import annotations

from collections.abc import Sequence

from ..interfaces import ThermalIndex, ThermalResult
from .sanity import Finding

# Spread between any two indices of one condition above which the gate warns
# [degree C]. Wide: mPET, PET and UTCI legitimately differ, but rarely by this
# much.
_MAX_SPREAD = 25.0

# |mPET - PET| above which the gate warns [degree C]. Up to 0.2.9 this level
# blocked; from 0.3 on it only warns. How 8.0 was obtained is in the comment
# at the check below.
MPET_PET_GAP_WARNING = 8.0


def check_cross_indicator(results: Sequence[ThermalResult]) -> list[Finding]:
    """Return warnings if same-condition indices differ unusually much.

    ``results`` are index values computed for *one* condition. With fewer than
    two results there is nothing to compare, so the list is empty. Every
    finding is a warning; none blocks.
    """
    if len(results) < 2:
        return []

    findings: list[Finding] = []
    by_index = {r.index: r.value for r in results}

    values = list(by_index.values())
    spread = max(values) - min(values)
    if spread > _MAX_SPREAD:
        hottest = max(by_index, key=by_index.get)
        coldest = min(by_index, key=by_index.get)
        findings.append(
            Finding(
                check="cross_indicator",
                field="spread",
                message=(
                    f"Indices for one condition span {spread:g} degree C "
                    f"({coldest.value}={by_index[coldest]:g} .. "
                    f"{hottest.value}={by_index[hottest]:g}), more than the "
                    f"{_MAX_SPREAD:g} degree C the gate warns at. This does not block; "
                    "check the inputs."
                ),
                severity="warning",
            )
        )

    # mPET and PET share the PET lineage and track closely. The 8 degree C
    # level was derived empirically on subtropical conditions (air temperature
    # 22-38 degree C): there the gap between correctly computed values stayed
    # below 6 degree C, while a value computed with wind speed and mean
    # radiant temperature in each other's place usually differs by more.
    # Correct gaps grow toward cold conditions (6.8 degree C at -5 degree C).
    # That is one reason the level only warns: outside the conditions it was
    # derived for, a correct pair of values can exceed it.
    # A gap below the level is NOT evidence of correctness: a swapped value
    # can land near PET (48 of 180 did in a test matrix). Such a value is
    # caught by the recomputation check, which does not rely on a gap.
    if ThermalIndex.MPET in by_index and ThermalIndex.PET in by_index:
        gap = abs(by_index[ThermalIndex.MPET] - by_index[ThermalIndex.PET])
        if gap > MPET_PET_GAP_WARNING:
            findings.append(
                Finding(
                    check="cross_indicator",
                    field="mPET_vs_PET",
                    message=(
                        f"mPET and PET differ by {gap:g} degree C for the same "
                        f"condition, more than the {MPET_PET_GAP_WARNING:g} degree C "
                        "the gate warns at for their shared lineage. This does not "
                        "block; check the inputs."
                    ),
                    severity="warning",
                )
            )

    return findings
