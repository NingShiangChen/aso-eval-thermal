"""Validation layer (ASO-Val) — aggregates the four checks into one gate.

This package is the code behind the ``thermal-validation`` skill. The
orchestrator calls :func:`validate` after computing indices and before writing
any report; the policy that a report may not include a value whose gate did
not pass is *enforced* by ``reporting.build_report`` (it raises
``GateFailedError`` on a failed gate).

The checks (each in its own module):
    input_sanity          -> sanity.check_input_sanity
    physical_consistency  -> physical.check_physical_consistency
    cross_indicator       -> cross_indicator.check_cross_indicator
    reference_frame       -> reference_frame.check_reference_frames
    applicability         -> applicability.check_applicability   (added in 0.3)
    recomputation         -> recompute.check_recomputation       (added in 0.3)

The first three ask whether values are *plausible*; the fourth asks whether we
know what reference frame they are in. Reference-frame errors are in-range and
therefore invisible to the other three.

Two entry points (0.3)
----------------------
:func:`check_inputs` runs the checks that need only the inputs. It is called
*before* a backend is invoked (``compute`` does so itself), because a backend
must not be handed inputs that are out of range or whose reference conditions
are unknown — some such inputs make a backend's iterative solver run without
returning. :func:`validate` runs everything, on inputs and results, and is the
gate a report depends on.

With the validator switched off (``config.validator_enabled()`` is false) both
return a gate that is marked as not run and carries no findings.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from ..config import validator_enabled
from ..interfaces import ThermalInputs, ThermalResult
from .applicability import check_applicability, check_instrument_range
from .cross_indicator import check_cross_indicator
from .physical import check_physical_consistency
from .recompute import check_recomputation
from .reference_frame import check_reference_frames
from .sanity import Finding, check_input_sanity

__all__ = [
    "Finding",
    "GateReport",
    "InputGateError",
    "check_inputs",
    "validate",
    "check_input_sanity",
    "check_physical_consistency",
    "check_cross_indicator",
    "check_reference_frames",
    "check_applicability",
    "check_instrument_range",
    "check_recomputation",
]


@dataclass(frozen=True)
class GateReport:
    """Outcome of running the validation gate over one condition."""

    passed: bool                    # False if any error-severity finding exists
    findings: list[Finding]
    enabled: bool = True            # False: the validator was switched off

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "error"]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "warning"]

    def summary(self) -> str:
        if not self.enabled:
            return "NOT RUN - validator switched off."
        if self.passed and not self.warnings:
            return "PASS - no issues."
        parts = [f"{'PASS' if self.passed else 'FAIL'}"]
        if self.errors:
            parts.append(f"{len(self.errors)} error(s)")
        if self.warnings:
            parts.append(f"{len(self.warnings)} warning(s)")
        return " - ".join(parts)


class InputGateError(RuntimeError):
    """Raised when a computation is requested for inputs that fail their checks."""

    def __init__(self, gate: GateReport) -> None:
        self.gate = gate
        details = "; ".join(f"{f.field}: {f.message}" for f in gate.errors)
        super().__init__(
            f"Inputs failed the pre-computation checks ({gate.summary()}); no "
            f"backend was called. {details}"
        )


def _input_findings(inputs: ThermalInputs) -> list[Finding]:
    findings: list[Finding] = []
    findings.extend(check_input_sanity(inputs))
    findings.extend(check_reference_frames(inputs))
    findings.extend(check_instrument_range(inputs))
    return findings


def check_inputs(inputs: ThermalInputs) -> GateReport:
    """Run the checks that need only the inputs (before any index is computed)."""
    if not validator_enabled():
        return GateReport(passed=True, findings=[], enabled=False)
    findings = _input_findings(inputs)
    passed = not any(f.severity == "error" for f in findings)
    return GateReport(passed=passed, findings=findings)


def validate(
    inputs: ThermalInputs, results: Sequence[ThermalResult]
) -> GateReport:
    """Run all checks and return a combined gate report.

    Parameters
    ----------
    inputs:
        The (already prepared) inputs the results were computed from.
    results:
        One or more index results for the *same* condition.
    """
    if not validator_enabled():
        return GateReport(passed=True, findings=[], enabled=False)
    findings: list[Finding] = _input_findings(inputs)
    inputs_sound = not any(f.severity == "error" for f in findings)
    for result in results:
        findings.extend(check_physical_consistency(inputs, result))
    findings.extend(check_cross_indicator(results))
    findings.extend(check_applicability(inputs, results))
    # Recompute only when the inputs themselves are sound: a backend must not
    # be called with inputs that failed their checks (clause C-23).
    if inputs_sound:
        findings.extend(check_recomputation(inputs, results))

    passed = not any(f.severity == "error" for f in findings)
    return GateReport(passed=passed, findings=findings)
