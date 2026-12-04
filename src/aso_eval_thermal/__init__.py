"""ASO-Eval-Thermal: Agentic Skill Orchestration - Evaluation Layer - Thermal.

A natural-language-driven, reproducible agentic-skill framework for *evaluating*
outdoor thermal comfort. The contribution is the semantic contract and the
physical-consistency validation layer that make agent outputs auditable and
citable - not the thermal indices themselves, and not the computational backend
(biometeo), which is a swappable adapter behind a capability interface.

Public API (stable surface for skill scripts and experiments):
    ThermalIndex, ThermalInputs, ThermalResult   - core types
    get_backend, available_backends              - backend resolution
    prepare, ClarificationRequired               - weather-prep entry point
    check_inputs, InputGateError                 - input checks, run before any index is computed
    validate, GateReport, Finding                - validation gate
    build_report                                 - final report assembly (passing gate only)
    build_failure_report, GateFailedError        - failure path: findings, never values
    compute                                      - convenience one-call pipeline
"""

from __future__ import annotations

from collections.abc import Sequence

from .interfaces import (
    NotComputed,
    ThermalIndex,
    ThermalIndexBackend,
    ThermalInputs,
    ThermalResult,
)
from .registry import all_backends, available_backends, get_backend
from .reporting.report import GateFailedError, build_failure_report, build_report
from .config import validator_enabled
from .validation import Finding, GateReport, InputGateError, check_inputs, validate
from .weather.prep import ClarificationRequired, WeatherPrepError, prepare

__all__ = [
    "ThermalIndex",
    "ThermalIndexBackend",
    "ThermalInputs",
    "ThermalResult",
    "all_backends",
    "available_backends",
    "get_backend",
    "prepare",
    "WeatherPrepError",
    "ClarificationRequired",
    "check_inputs",
    "InputGateError",
    "validate",
    "GateReport",
    "Finding",
    "build_report",
    "build_failure_report",
    "GateFailedError",
    "compute",
    "compute_many",
    "compute_each",
    "NotComputed",
]


def compute(
    index: ThermalIndex,
    inputs: ThermalInputs,
    *,
    prefer: str | None = None,
) -> ThermalResult:
    """Resolve a backend for ``index`` and compute one result.

    This is the deterministic core that a skill script wraps. The orchestrator
    decides *which* index and *why*; the numeric work happens here.

    The inputs are checked first, and a backend is called only if they pass
    (:class:`InputGateError` otherwise): out-of-range values and unknown
    reference conditions must not reach a backend.
    """
    if validator_enabled():
        pre = check_inputs(inputs)
        if not pre.passed:
            raise InputGateError(pre)
    backend = get_backend(index, prefer=prefer)
    return backend.compute(index, inputs)


def compute_many(
    indices: Sequence[ThermalIndex],
    inputs: ThermalInputs,
    *,
    prefer: str | None = None,
) -> list[ThermalResult]:
    """Compute several indices for one condition (order preserved).

    Raises if a backend refuses one of them; :func:`compute_each` instead
    returns such an index as not computed and computes the others.
    """
    return [compute(i, inputs, prefer=prefer) for i in indices]


def compute_each(
    indices: Sequence[ThermalIndex],
    inputs: ThermalInputs,
    *,
    prefer: str | None = None,
) -> tuple[list[ThermalResult], list[NotComputed]]:
    """Compute several indices one by one; a refused index does not stop the others.

    An index that the backend refuses for these inputs — they passed the input
    checks, but lie outside the range the index is computed for (contract
    clause C-4) — is returned in the second list with the backend's reason.
    Nothing is replaced or extrapolated. Hand that list to ``build_report`` so
    that the report states which index was not computed and why.

    Inputs that fail their own checks still stop everything
    (:class:`InputGateError`), as in :func:`compute`.
    """
    results: list[ThermalResult] = []
    missing: list[NotComputed] = []
    for index in indices:
        try:
            results.append(compute(index, inputs, prefer=prefer))
        except ValueError as exc:
            try:
                backend = get_backend(index, prefer=prefer).name
            except ValueError:
                backend = prefer or "none"
            missing.append(NotComputed(index=index, backend=backend, reason=str(exc).strip()))
    return results, missing
