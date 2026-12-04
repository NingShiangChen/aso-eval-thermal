"""Reporting — assemble results + validation + rationale into one record.

The report is the orchestrator's final artifact. It exists to make outputs
*auditable*: every value carries the backend and version that produced it, the
inputs carry their declared reference frames, and the validation gate outcome
travels with the numbers. This is what lets an output be cited: a reader can
see what was computed, from inputs in which measurement frame, by what
backend, at what version, and whether it passed the physical-consistency gate.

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

from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from importlib import metadata
from typing import Any

from ..interfaces import NotComputed, ThermalInputs, ThermalResult
from ..validation import GateReport
from ..ranges import KEY_RH_REPLACED, KEY_RH_USED, UTCI_RELATIVE_HUMIDITY_LOWER_LIMIT
from ..wind import KEY_HEIGHT, KEY_REPLACED, KEY_SPEED, UTCI_WIND_LOWER_LIMIT

# The framework's own version is provenance too: without it, an artifact built
# by an outdated copy of this package is indistinguishable from a current one
# (this actually happened — an agent silently ran a stale v0.1.0 checkout).
try:
    _FRAMEWORK_VERSION = metadata.version("aso-eval-thermal")
except metadata.PackageNotFoundError:  # running from an uninstalled tree
    _FRAMEWORK_VERSION = "unknown (package not installed)"


_PERSONAL = ("icl", "work", "ht", "mbody", "age", "sex", "pos")


class GateFailedError(RuntimeError):
    """Raised when a normal report is requested for a failed validation gate."""


def build_report(
    inputs: ThermalInputs,
    results: Sequence[ThermalResult],
    gate: GateReport,
    *,
    rationale: str = "",
    not_computed: Sequence[NotComputed] = (),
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
    not_computed:
        The indices that were asked for and that the backend refused for these
        inputs (see ``compute_each``), each with the reason. The status of the
        report is ``ok`` when at least one index was computed, and
        ``not_computed`` when none was.

    Raises
    ------
    GateFailedError
        If ``gate.passed`` is false. Blocked values must not appear in a
        normal report; record the failure with :func:`build_failure_report`.
    ValueError
        If there is neither a result nor an index that was not computed.
    """
    if not gate.passed:
        raise GateFailedError(
            f"Validation gate failed ({gate.summary()}); the computed values "
            "are blocked from normal reports. Record the failure with "
            "build_failure_report() instead."
        )
    if not results and not not_computed:
        raise ValueError("Nothing to report: no result and no index that was not computed.")
    return {
        "generated_utc": _now(),
        "status": "ok" if results else "not_computed",
        "framework_version": _FRAMEWORK_VERSION,
        "inputs": _inputs_block(inputs),
        "results": [_result_block(r) for r in results],
        "not_computed": _not_computed_block(not_computed),
        "provenance_chain": _provenance_chain(inputs, results),
        "disclosures": _disclosures(inputs, results),
        "validation": _validation_block(gate),
        "decision_rationale": rationale,
    }


def build_failure_report(
    inputs: ThermalInputs,
    gate: GateReport,
    *,
    rationale: str = "",
    not_computed: Sequence[NotComputed] = (),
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
        "not_computed": _not_computed_block(not_computed),
        "provenance_chain": _provenance_chain(inputs, []),
        "disclosures": _disclosures(inputs, []),
        "validation": _validation_block(gate),
        "decision_rationale": rationale,
    }


def _not_computed_block(items: Sequence[NotComputed]) -> list[dict[str, Any]]:
    """Indices asked for and not computed, each with the backend's reason."""
    return [{"index": item.index.value, "backend": item.backend, "reason": item.reason}
            for item in items]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _result_block(result: ThermalResult) -> dict[str, Any]:
    block: dict[str, Any] = {
        "index": result.index.value,
        "value": round(result.value, 4),
        "backend": result.backend,
        "backend_version": result.backend_version,
    }
    # The wind speed this index was actually computed from, in its own frame.
    if KEY_SPEED in result.details:
        wind: dict[str, Any] = {
            "speed_ms": result.details[KEY_SPEED],
            "height_m": result.details.get(KEY_HEIGHT),
        }
        if KEY_REPLACED in result.details:
            wind["replaced_from_ms"] = result.details[KEY_REPLACED]
        block["wind"] = wind
    # The relative humidity this index was computed from, where that is not
    # the value of the inputs (lower limit of UTCI, C-4).
    if KEY_RH_REPLACED in result.details:
        block["humidity"] = {
            "relative_humidity_pct": result.details.get(
                KEY_RH_USED, UTCI_RELATIVE_HUMIDITY_LOWER_LIMIT),
            "replaced_from_pct": result.details[KEY_RH_REPLACED],
        }
    # The backend routine and the arguments it was actually given, as the
    # adapter recorded them at the moment of the call. A result that did not
    # come from an adapter has none, and the report validator rejects it.
    if result.call:
        block["backend_call"] = _plain(result.call)
    return block


def _plain(value: Any) -> Any:
    """Copy nested mappings and sequences into plain JSON containers."""
    if isinstance(value, Mapping):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value


def _provenance_chain(
    inputs: ThermalInputs, results: Sequence[ThermalResult]
) -> list[dict[str, Any]]:
    """The path from the raw reading to each reported number, link by link.

    A reader can rebuild a result from this list alone: the globe reading, the
    instrument it was taken with, the conversion and the convection regime it
    selected, the resulting Tmrt, and for each index the backend, its version,
    the wind speed it received and the call that was made. Where Tmrt was not derived from a globe
    reading the chain starts at Tmrt and says where that value came from.
    """
    frames = {k: {"value": inputs.extra[k], "status": inputs.status.get(k)}
              for k in inputs.extra}
    chain: list[dict[str, Any]] = []

    globe = inputs.provenance.get("globe")
    instrument: dict[str, Any] = {"step": "instrument"}
    for name in ("sensor_height_m", "wind_height_m"):
        if name in frames:
            instrument[name] = frames[name]
    if globe:
        chain.append({
            "step": "globe_reading",
            "tg_C": globe["tg_C"],
            "ta_C": globe["ta_C"],
            "air_speed_at_globe_ms": globe["air_speed_at_globe_ms"],
            # The height that air speed refers to, and whether it was measured
            # there or estimated from a reading at another height (C-3).
            "air_speed_height_m": globe.get("air_speed_height_m"),
            "air_speed_basis": globe.get("air_speed_basis"),
        })
        for name in ("globe_diameter_m", "globe_emissivity"):
            instrument[name] = frames.get(name, {"value": None, "status": None})
    chain.append(instrument)
    if globe:
        chain.append({
            "step": "globe_to_tmrt",
            "equation": "ISO 7726 globe equation",
            "convection": globe["method"].rsplit("-", 1)[-1],
            "coefficient_rule": "larger of the natural- and forced-convection coefficients",
            "implementation": "aso_eval_thermal.weather.globe.tmrt_from_globe",
            "implementation_version": _FRAMEWORK_VERSION,
        })
    chain.append({
        "step": "tmrt",
        "value_C": inputs.Tmrt,
        "source": inputs.extra.get("tmrt_source"),
    })
    for result in results:
        link: dict[str, Any] = {"step": "index", **_result_block(result)}
        chain.append(link)
    # The chain ends at the index values: the framework does not turn a value
    # into a class (classification is outside the 0.3 contract).
    return chain


def _disclosures(
    inputs: ThermalInputs, results: Sequence[ThermalResult]
) -> list[dict[str, Any]]:
    """Everything that was converted or replaced on the way to the numbers."""
    items = [dict(d) for d in inputs.disclosures]
    for result in results:
        if KEY_REPLACED in result.details:
            items.append({
                "kind": "wind_lower_limit_replacement",
                "index": result.index.value,
                "original_ms": result.details[KEY_REPLACED],
                "used_ms": result.details.get(KEY_SPEED, UTCI_WIND_LOWER_LIMIT),
                "height_m": result.details.get(KEY_HEIGHT),
                "reason": (
                    f"The calculation procedure of {result.index.value} is valid for a "
                    f"10 m wind of {UTCI_WIND_LOWER_LIMIT:g} m/s and above; a lower value "
                    f"is replaced by {UTCI_WIND_LOWER_LIMIT:g} m/s instead of being "
                    "extrapolated."
                ),
            })
        if KEY_RH_REPLACED in result.details:
            items.append({
                "kind": "humidity_lower_limit_replacement",
                "index": result.index.value,
                "original_pct": result.details[KEY_RH_REPLACED],
                "used_pct": result.details.get(KEY_RH_USED, UTCI_RELATIVE_HUMIDITY_LOWER_LIMIT),
                "reason": (
                    f"The calculation procedure of {result.index.value} is valid for a "
                    f"relative humidity of {UTCI_RELATIVE_HUMIDITY_LOWER_LIMIT:g} % and "
                    f"above; a lower value is replaced by "
                    f"{UTCI_RELATIVE_HUMIDITY_LOWER_LIMIT:g} % instead of being extrapolated."
                ),
            })
    return items


def _inputs_block(inputs: ThermalInputs) -> dict[str, Any]:
    return {
        "Ta": inputs.Ta, "RH": inputs.RH, "Tmrt": inputs.Tmrt, "v": inputs.v,
        "v10": inputs.v10,
        # The measured wind and the two values derived from it.
        "wind": dict(inputs.provenance.get("wind", {})),
        # The declared range of the instruments (empty when none was declared).
        "instrument_range": dict(inputs.provenance.get("instrument_range", {})),
        # Unit labels as they were given with the record. The values above are
        # in the contract's units; every conversion is under "disclosures".
        "units_as_given": dict(inputs.provenance.get("units", {})),
        "icl": inputs.icl, "work": inputs.work, "ht": inputs.ht,
        "mbody": inputs.mbody, "age": inputs.age, "sex": inputs.sex,
        "pos": inputs.pos,
        # Which personal parameters the task stated and which are the
        # framework's defaults ("declared" / "assumed_default"; null when the
        # inputs were not built by weather-prep).
        "personal_parameter_status": {
            name: inputs.status.get(name) for name in _PERSONAL
        },
        # Reference conditions recorded by weather-prep (wind height, Tmrt
        # source, sensor height, globe diameter and emissivity), each with its
        # value and its status: "verified", "declared" or "assumed_default".
        # A status of null means the value carries none — that happens only
        # with the validator switched off or with inputs built by hand.
        "reference_frames": {
            k: {"value": inputs.extra[k], "status": inputs.status.get(k)}
            for k in sorted(inputs.extra)
        },
    }


def _validation_block(gate: GateReport) -> dict[str, Any]:
    return {
        "enabled": gate.enabled,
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
