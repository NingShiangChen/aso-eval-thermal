"""ASO-Eval-Thermal: Agentic Skill Orchestration - Evaluation Layer - Thermal.

A natural-language-driven, reproducible agentic-skill framework for *evaluating*
outdoor thermal comfort. The contribution is the semantic contract and the
physical-consistency validation layer that make agent outputs auditable and
traceable - not the thermal indices themselves, and not the computational backend
(biometeo), which is a swappable adapter behind a capability interface.

Public API (stable surface for skill scripts):
    ThermalIndex, ThermalInputs, ThermalResult   - core types
    get_backend, available_backends              - backend resolution
    prepare                                      - weather-prep entry point
    validate, GateReport, Finding                - validation gate
    build_report                                 - final report assembly (passing gate only)
    build_failure_report, GateFailedError        - failure path: findings, never values
    compute                                      - convenience one-call pipeline
"""

from __future__ import annotations

from collections.abc import Sequence

from .interfaces import (
    ThermalIndex,
    ThermalIndexBackend,
    ThermalInputs,
    ThermalResult,
)
from .registry import all_backends, available_backends, get_backend
from .reporting.report import GateFailedError, build_failure_report, build_report
from .validation import Finding, GateReport, validate
from .weather.prep import prepare

__all__ = [
    "ThermalIndex",
    "ThermalIndexBackend",
    "ThermalInputs",
    "ThermalResult",
    "all_backends",
    "available_backends",
    "get_backend",
    "prepare",
    "validate",
    "GateReport",
    "Finding",
    "build_report",
    "build_failure_report",
    "GateFailedError",
    "compute",
    "compute_many",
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
    """
    backend = get_backend(index, prefer=prefer)
    return backend.compute(index, inputs)


def compute_many(
    indices: Sequence[ThermalIndex],
    inputs: ThermalInputs,
    *,
    prefer: str | None = None,
) -> list[ThermalResult]:
    """Compute several indices for one condition (order preserved)."""
    return [compute(i, inputs, prefer=prefer) for i in indices]
