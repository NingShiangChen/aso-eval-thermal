"""Validation layer (ASO-Val) — aggregates the four checks into one gate.

This package is the code behind the ``thermal-validation`` skill. The
orchestrator calls :func:`validate` after computing indices and before writing
any report; the policy that a report may not include a value whose gate did
not pass is *enforced* by ``reporting.build_report`` (it raises
``GateFailedError`` on a failed gate).

The four checks (each in its own module):
    input_sanity          -> sanity.check_input_sanity
    physical_consistency  -> physical.check_physical_consistency
    cross_indicator       -> cross_indicator.check_cross_indicator
    reference_frame       -> reference_frame.check_reference_frames

The first three ask whether values are *plausible*; the fourth asks whether we
know what reference frame they are in. Reference-frame errors are in-range and
therefore invisible to the other three.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from ..interfaces import ThermalInputs, ThermalResult
from .cross_indicator import check_cross_indicator
from .physical import check_physical_consistency
from .reference_frame import check_reference_frames
from .sanity import Finding, check_input_sanity

__all__ = [
    "Finding",
    "GateReport",
    "validate",
    "check_input_sanity",
    "check_physical_consistency",
    "check_cross_indicator",
    "check_reference_frames",
]


@dataclass(frozen=True)
class GateReport:
    """Outcome of running the validation gate over one condition."""

    passed: bool                    # False if any error-severity finding exists
    findings: list[Finding]

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "error"]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "warning"]

    def summary(self) -> str:
        if self.passed and not self.warnings:
            return "PASS - no issues."
        parts = [f"{'PASS' if self.passed else 'FAIL'}"]
        if self.errors:
            parts.append(f"{len(self.errors)} error(s)")
        if self.warnings:
            parts.append(f"{len(self.warnings)} warning(s)")
        return " - ".join(parts)


def validate(
    inputs: ThermalInputs, results: Sequence[ThermalResult]
) -> GateReport:
    """Run all four checks and return a combined gate report.

    Parameters
    ----------
    inputs:
        The (already prepared) inputs the results were computed from.
    results:
        One or more index results for the *same* condition.
    """
    findings: list[Finding] = []
    findings.extend(check_input_sanity(inputs))
    for result in results:
        findings.extend(check_physical_consistency(inputs, result))
    findings.extend(check_cross_indicator(results))
    findings.extend(check_reference_frames(inputs))

    passed = not any(f.severity == "error" for f in findings)
    return GateReport(passed=passed, findings=findings)
