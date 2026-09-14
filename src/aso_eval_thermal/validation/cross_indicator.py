"""Validation check 3/4 — cross-indicator consistency.

Answers: "do the indices computed for the same condition agree with each other
in the ways physics requires?" A single index can look individually plausible
yet be wrong; comparing indices that share drivers catches that.

These indices are not identical (different reference conditions and body
models), so we do *not* require them to be equal. We require only that their
pairwise differences stay within a wide band — a divergence of many tens of
degrees between mPET, PET and UTCI for the same condition signals that one of
them was corrupted somewhere in the pipeline.
"""

from __future__ import annotations

from collections.abc import Sequence

from ..interfaces import ThermalIndex, ThermalResult
from .sanity import Finding

# Maximum tolerated spread between any two indices for the same condition
# [degree C]. Wide: mPET/PET/UTCI legitimately differ, but not by ~40 degree C.
_MAX_SPREAD = 25.0

# Maximum tolerated |mPET - PET| gap [degree C]; derivation in the comment at
# the check below. Introduced in 0.2.2.
_MAX_MPET_PET_GAP = 8.0


def check_cross_indicator(results: Sequence[ThermalResult]) -> list[Finding]:
    """Return findings if same-condition indices diverge implausibly.

    ``results`` are index values computed for *one* condition. With fewer than
    two results there is nothing to cross-check, so the list is empty.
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
                    f"{hottest.value}={by_index[hottest]:g}), exceeding the "
                    f"{_MAX_SPREAD:g} degree C tolerance; suspect a corrupted value."
                ),
                severity="error",
            )
        )

    # mPET and PET share the PET lineage and track closely. The 8 degree C
    # error threshold is empirically calibrated for the subtropical envelope
    # (Ta 22-38 degree C): within it, legitimate mPET-PET gaps stay well below
    # the threshold, while an argument-order corruption of the mPET call pushes
    # the gap well above it. Legal gaps grow toward cold conditions, so extending
    # the framework beyond this envelope requires re-deriving the threshold.
    # A gap below threshold is NOT evidence of correctness: on a synthetic
    # matrix some corrupted values coincidentally land near PET.
    if ThermalIndex.MPET in by_index and ThermalIndex.PET in by_index:
        gap = abs(by_index[ThermalIndex.MPET] - by_index[ThermalIndex.PET])
        if gap > _MAX_MPET_PET_GAP:
            findings.append(
                Finding(
                    check="cross_indicator",
                    field="mPET_vs_PET",
                    message=(
                        f"mPET and PET differ by {gap:g} degree C for the same "
                        f"condition, exceeding the {_MAX_MPET_PET_GAP:g} degree C "
                        f"tolerance for their shared lineage; suspect a corrupted "
                        f"value (e.g. argument-order misuse)."
                    ),
                    severity="error",
                )
            )

    return findings
