"""Reporting — assemble results + validation + rationale into one record.

The report is the orchestrator's final artifact. It exists to make outputs
*auditable*: every value carries the backend and version that produced it, the
inputs carry their declared reference frames, and the validation gate outcome
travels with the numbers. This is the concrete mechanism that makes agent
output auditable and traceable — a reader can see what was
computed, from inputs in which measurement frame, by what backend, at what
version, and whether it passed the physical-consistency gate.

Gate enforcement
----------------
The validation policy ("no value whose gate failed may enter a report") is
enforced *here*, not merely stated: :func:`build_report` raises
:class:`GateFailedError` when ``gate.passed`` is false, so a normal report
containing blocked values cannot be produced through the public API. To record
a failure, use :func:`build_failure_report`, which structurally cannot carry
computed values — it takes no results at all.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timezone
from importlib import metadata
from typing import Any

from ..interfaces import ThermalInputs, ThermalResult
from ..validation import GateReport

# The framework's own version is provenance too: without it, an artifact built
# by an outdated copy of this package is indistinguishable from a current one.
try:
    _FRAMEWORK_VERSION = metadata.version("aso-eval-thermal")
except metadata.PackageNotFoundError:  # running from an uninstalled tree
    _FRAMEWORK_VERSION = "unknown (package not installed)"


class GateFailedError(RuntimeError):
    """Raised when a normal report is requested for a failed validation gate."""


def build_report(
    inputs: ThermalInputs,
    results: Sequence[ThermalResult],
    gate: GateReport,
    *,
    rationale: str = "",
) -> dict[str, Any]:
    """Return a structured, JSON-serialisable report for a *passing* gate.

    Parameters
    ----------
    inputs, results, gate:
        The condition, its computed indices, and the validation outcome.
    rationale:
        Free-text decision rationale the orchestrator supplies (which skills it
        triggered and why). Kept as a field so the "report decision reasoning"
        requirement is a structural part of the artifact, not an afterthought.

    Raises
    ------
    GateFailedError
        If ``gate.passed`` is false. Blocked values must not appear in a
        normal report; record the failure with :func:`build_failure_report`.
    """
    if not gate.passed:
        raise GateFailedError(
            f"Validation gate failed ({gate.summary()}); the computed values "
            "are blocked from normal reports. Record the failure with "
            "build_failure_report() instead."
        )
    return {
        "generated_utc": _now(),
        "status": "ok",
        "framework_version": _FRAMEWORK_VERSION,
        "inputs": _inputs_block(inputs),
        "results": [
            {
                "index": r.index.value,
                "value": round(r.value, 4),
                "backend": r.backend,
                "backend_version": r.backend_version,
            }
            for r in results
        ],
        "validation": _validation_block(gate),
        "decision_rationale": rationale,
    }


def build_failure_report(
    inputs: ThermalInputs,
    gate: GateReport,
    *,
    rationale: str = "",
) -> dict[str, Any]:
    """Return a report for a *failed* gate: findings only, never values.

    The function takes no results, so a failure report cannot leak blocked
    numbers by construction. A failed gate is a successful interception — this
    artifact records what was intercepted and why.
    """
    if gate.passed:
        raise ValueError(
            "Gate passed; use build_report() for a normal report."
        )
    return {
        "generated_utc": _now(),
        "status": "validation_failed",
        "framework_version": _FRAMEWORK_VERSION,
        "inputs": _inputs_block(inputs),
        "results": [],
        "validation": _validation_block(gate),
        "decision_rationale": rationale,
    }


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _inputs_block(inputs: ThermalInputs) -> dict[str, Any]:
    return {
        "Ta": inputs.Ta, "RH": inputs.RH, "Tmrt": inputs.Tmrt, "v": inputs.v,
        "icl": inputs.icl, "work": inputs.work, "ht": inputs.ht,
        "mbody": inputs.mbody, "age": inputs.age, "sex": inputs.sex,
        "pos": inputs.pos,
        # Reference-frame / provenance declarations recorded by weather-prep
        # (tmrt_source, wind_height_m, globe diameter & emissivity, ...).
        # An empty dict means nothing was declared — the gate's fourth check
        # will have raised warnings, and those travel in the validation block.
        "reference_frames": {k: inputs.extra[k] for k in sorted(inputs.extra)},
    }


def _validation_block(gate: GateReport) -> dict[str, Any]:
    return {
        "passed": gate.passed,
        "summary": gate.summary(),
        "findings": [
            {
                "check": f.check,
                "field": f.field,
                "severity": f.severity,
                "message": f.message,
            }
            for f in gate.findings
        ],
    }
