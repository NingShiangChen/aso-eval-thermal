"""Reporting tests: provenance, gate enforcement, and reference-frame round-trip."""

from __future__ import annotations

from importlib import metadata

import pytest

from aso_eval_thermal import (
    GateFailedError, ThermalIndex, build_failure_report,
    build_report, compute_many, validate,
)
from aso_eval_thermal.weather.prep import prepare

from helpers import altered, declared_inputs


def test_report_contains_provenance_and_gate():
    cond = declared_inputs(34.0, 65.0, 55.0, 1.2)
    results = compute_many([ThermalIndex.MPET, ThermalIndex.PET], cond)
    gate = validate(cond, results)
    report = build_report(cond, results, gate, rationale="triggered mpet+pet")

    assert report["status"] == "ok"
    assert report["validation"]["passed"] is True
    assert report["decision_rationale"] == "triggered mpet+pet"
    mpet_row = next(r for r in report["results"] if r["index"] == "mPET")
    assert mpet_row["backend"] == "biometeo"
    assert mpet_row["backend_version"]  # version pinned in the artifact
    # The framework's own version is provenance too: an artifact must say
    # which version of the framework produced it, not only which backend.
    # Not pinned to a literal; the claim is that
    # the artifact carries the real installed version, not a fallback string.
    assert report["framework_version"] == metadata.version("aso-eval-thermal")
    assert not report["framework_version"].startswith("unknown")


def test_failed_gate_blocks_normal_report():
    """A failed gate cannot yield a value-bearing report via the API."""
    cond = altered(declared_inputs(30.0, 60.0, 45.0, 1.0), RH=650.0)  # a relative humidity that cannot be
    gate = validate(cond, [])
    assert gate.passed is False

    with pytest.raises(GateFailedError):
        build_report(cond, [], gate)


def test_failure_report_carries_findings_but_never_values():
    cond = altered(declared_inputs(30.0, 60.0, 45.0, 1.0), RH=650.0)
    gate = validate(cond, [])
    report = build_failure_report(cond, gate, rationale="blocked at pre-gate")

    assert report["status"] == "validation_failed"
    assert report["results"] == []          # structurally value-free
    assert report["validation"]["passed"] is False
    assert any(f["severity"] == "error" for f in report["validation"]["findings"])
    # Not pinned to a literal; the claim is that
    # the artifact carries the real installed version, not a fallback string.
    assert report["framework_version"] == metadata.version("aso-eval-thermal")
    assert not report["framework_version"].startswith("unknown")


def test_failure_report_rejects_passing_gate():
    cond = declared_inputs(34.0, 65.0, 55.0, 1.2)
    gate = validate(cond, [])
    assert gate.passed is True
    with pytest.raises(ValueError):
        build_failure_report(cond, gate)


def test_reference_frames_round_trip_globe_route():
    """Frames declared at prepare() must appear in the final report."""
    inputs = prepare({
        "Ta": 33.54, "RH": 49.58, "v": 2.13,
        "tg": 40.353, "tmrt_source": "globe",
        "globe_diameter": 0.05, "globe_emissivity": 0.95,
        "wind_height": 1.1, "sensor_height": 1.1,
    })
    results = compute_many([ThermalIndex.MPET, ThermalIndex.PET], inputs)
    gate = validate(inputs, results)
    report = build_report(inputs, results, gate, rationale="round-trip test")

    frames = report["inputs"]["reference_frames"]
    assert frames["tmrt_source"] == {"value": "globe", "status": "declared"}
    assert frames["globe_diameter_m"] == {"value": 0.05, "status": "declared"}
    assert frames["globe_emissivity"] == {"value": 0.95, "status": "declared"}
    assert frames["wind_height_m"] == {"value": 1.1, "status": "declared"}
    assert frames["sensor_height_m"] == {"value": 1.1, "status": "declared"}


def test_reference_frames_round_trip_measured_route():
    inputs = prepare({
        "Ta": 30.0, "RH": 60.0, "Tmrt": 50.0, "v": 3.0,
        "tmrt_source": "measured", "wind_height": 10.0, "sensor_height": 1.1,
    })
    results = compute_many([ThermalIndex.MPET], inputs)
    gate = validate(inputs, results)
    report = build_report(inputs, results, gate, rationale="round-trip test")

    frames = report["inputs"]["reference_frames"]
    assert frames["tmrt_source"]["value"] == "measured"
    assert frames["wind_height_m"]["value"] == 10.0
    # The 10 m mast speed must have been converted down for the 1.1 m frame.
    assert report["inputs"]["v"] < 3.0
