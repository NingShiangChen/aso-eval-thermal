"""The range UTCI is specified for (contract clause C-4; method requirement MR-3.4).

Below its lower limits of wind (0.5 m/s) and of relative humidity (5 %) UTCI is
computed with the limit and the replacement is disclosed
(``test_wind_frames.py``, ``test_utci_humidity.py``). At its other limits nothing is replaced
and nothing is extrapolated: UTCI is not computed for that condition, whichever
backend was asked, and the other indices are computed as usual.

The default backend refuses such inputs by itself. The second backend does
not: beyond a limit it returns NaN.
These tests pin that its adapter refuses in the same places.
"""

from __future__ import annotations

import json
import math
import warnings
import subprocess
import sys
from pathlib import Path

import pytest

from aso_eval_thermal import (
    InputGateError, NotComputed, ThermalIndex, build_failure_report, build_report,
    check_inputs, compute, compute_each, prepare, validate,
)
from aso_eval_thermal.config import VALIDATOR_ENV
from aso_eval_thermal.ranges import OutsideRangeError, utci_range_violation
from aso_eval_thermal.validate_report import validate_report

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / ".claude" / "skills" / "utci"

MAST = {"wind_height": 10, "sensor_height": 1.1, "tmrt_source": "measured"}
OUTSIDE = {
    "wind above 17 m/s": dict(ta=30, rh=50, tmrt=40, v=20),
    "air temperature above 50": dict(ta=55, rh=10, tmrt=60, v=3),
    "Tmrt more than 70 above air temperature": dict(ta=30, rh=50, tmrt=110, v=3),
    "vapour pressure above 50 hPa": dict(ta=38, rh=80, tmrt=45, v=3),
}
INSIDE = dict(ta=34, rh=65, tmrt=55, v=3)


@pytest.mark.parametrize("name", OUTSIDE)
@pytest.mark.parametrize("backend", ["biometeo", "pythermalcomfort"])
def test_outside_its_range_utci_is_not_computed_by_either_backend(name, backend):
    inputs = prepare({**MAST, **OUTSIDE[name]})
    assert check_inputs(inputs).passed                # physically possible; not an input error
    with pytest.raises(ValueError):                   # a refusal, not a value
        compute(ThermalIndex.UTCI, inputs, prefer=backend)


@pytest.mark.parametrize("name", OUTSIDE)
def test_the_other_indices_are_computed_as_usual(name):
    inputs = prepare({**MAST, **OUTSIDE[name]})
    pet = compute(ThermalIndex.PET, inputs)
    assert math.isfinite(pet.value)


@pytest.mark.parametrize("backend", ["biometeo", "pythermalcomfort"])
def test_inside_the_range_both_backends_compute(backend):
    inputs = prepare({**MAST, **INSIDE})
    result = compute(ThermalIndex.UTCI, inputs, prefer=backend)
    assert math.isfinite(result.value) and validate(inputs, [result]).passed


def test_the_second_backend_refuses_with_the_limit_it_exceeded():
    inputs = prepare({**MAST, **OUTSIDE["vapour pressure above 50 hPa"]})
    with pytest.raises(OutsideRangeError, match="above 50 hPa"):
        compute(ThermalIndex.UTCI, inputs, prefer="pythermalcomfort")


def test_what_the_check_prevents(monkeypatch):
    """With the validator off the second backend's own behaviour shows: beyond
    a limit it returns NaN — above 50 hPa as well as outside the wind range."""
    monkeypatch.setenv(VALIDATOR_ENV, "off")
    humid = prepare({**MAST, **OUTSIDE["vapour pressure above 50 hPa"]})
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert math.isnan(compute(ThermalIndex.UTCI, humid, prefer="pythermalcomfort").value)
    windy = prepare({**MAST, **OUTSIDE["wind above 17 m/s"]})
    with pytest.warns(UserWarning):
        assert math.isnan(compute(ThermalIndex.UTCI, windy, prefer="pythermalcomfort").value)


def test_the_limits_are_inclusive():
    assert utci_range_violation(50.0, 10.0, 60.0, 17.0) is None
    assert utci_range_violation(50.1, 10.0, 60.0, 17.0) is not None
    assert utci_range_violation(30.0, 50.0, 100.0, 3.0) is None        # Tmrt - Ta = 70
    assert utci_range_violation(30.0, 50.0, 100.1, 3.0) is not None
    assert utci_range_violation(30.0, 50.0, 40.0, 17.1) is not None


@pytest.mark.parametrize("backend", ["biometeo", "pythermalcomfort"])
def test_the_script_says_not_computed_with_status_4(backend):
    case = OUTSIDE["vapour pressure above 50 hPa"]
    proc = subprocess.run(
        [sys.executable, "scripts/compute_utci.py", "--ta", str(case["ta"]), "--rh", str(case["rh"]),
         "--tmrt", str(case["tmrt"]), "--v", str(case["v"]), "--wind-height", "10",
         "--sensor-height", "1.1", "--tmrt-source", "measured", "--backend", backend],
        cwd=SKILL, capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 4, proc.stderr[-500:]
    report = json.loads(proc.stdout)
    assert report["status"] == "not_computed" and report["results"] == []
    (entry,) = report["not_computed"]
    assert entry["index"] == "UTCI" and entry["backend"] == backend and entry["reason"]
    from aso_eval_thermal.validate_report import validate_report
    assert validate_report(report).accepted


# --- the report says which index was not computed, and why -------------------------------

ALL = [ThermalIndex.MPET, ThermalIndex.PET, ThermalIndex.UTCI]


def test_compute_each_computes_the_others_and_returns_the_refused_index_with_its_reason():
    inputs = prepare({**MAST, **OUTSIDE["vapour pressure above 50 hPa"]})
    results, missing = compute_each(ALL, inputs)
    assert [r.index for r in results] == [ThermalIndex.MPET, ThermalIndex.PET]
    (item,) = missing
    assert item.index is ThermalIndex.UTCI and item.backend == "biometeo" and "50" in item.reason

    report = build_report(inputs, results, validate(inputs, results), rationale="test",
                          not_computed=missing)
    assert report["status"] == "ok"
    assert [r["index"] for r in report["results"]] == ["mPET", "PET"]
    assert report["not_computed"] == [
        {"index": "UTCI", "backend": "biometeo", "reason": item.reason}]
    assert [l["index"] for l in report["provenance_chain"] if l["step"] == "index"] == ["mPET", "PET"]
    assert validate_report(report).accepted


def test_when_nothing_can_be_computed_the_report_says_so_and_carries_no_value():
    inputs = prepare({**MAST, **OUTSIDE["wind above 17 m/s"]})
    results, missing = compute_each([ThermalIndex.UTCI], inputs, prefer="pythermalcomfort")
    assert results == [] and missing[0].backend == "pythermalcomfort"
    report = build_report(inputs, results, validate(inputs, results), rationale="test",
                          not_computed=missing)
    assert report["status"] == "not_computed" and report["results"] == []
    assert validate_report(report).accepted


def test_a_report_with_nothing_in_it_cannot_be_built():
    inputs = prepare({**MAST, **INSIDE})
    with pytest.raises(ValueError, match="Nothing to report"):
        build_report(inputs, [], validate(inputs, []), rationale="test")


def test_inputs_that_fail_their_checks_still_stop_everything():
    inputs = prepare({**MAST, **INSIDE, "rh": 650})
    with pytest.raises(InputGateError):
        compute_each(ALL, inputs)


def test_a_report_without_the_list_is_fine_when_everything_was_computed():
    """The report carries an empty ``not_computed`` list here, and it is accepted."""
    inputs = prepare({**MAST, **INSIDE})
    results, missing = compute_each(ALL, inputs)
    assert missing == [] and len(results) == 3
    report = build_report(inputs, results, validate(inputs, results), rationale="test")
    assert report["not_computed"] == [] and validate_report(report).accepted


def test_a_failure_report_carries_the_list_too():
    inputs = prepare({**MAST, **OUTSIDE["vapour pressure above 50 hPa"]})
    results, missing = compute_each(ALL, inputs)
    tampered = [results[0].__class__(**{**results[0].__dict__, "value": results[0].value + 1})]
    gate = validate(inputs, tampered)
    assert not gate.passed
    report = build_failure_report(inputs, gate, rationale="test", not_computed=missing)
    assert report["results"] == [] and report["not_computed"][0]["index"] == "UTCI"
    assert validate_report(report).accepted


@pytest.mark.parametrize("damage,code", [
    ("no_list", "not_computed"), ("no_reason", "not_computed"), ("both", "not_computed"),
    ("status_with_results", "not_computed"), ("status_without_entries", "not_computed"),
    ("unknown_index", "not_computed"),
])
def test_the_report_validator_checks_the_list(damage, code):
    inputs = prepare({**MAST, **OUTSIDE["vapour pressure above 50 hPa"]})
    results, missing = compute_each(ALL, inputs)
    report = build_report(inputs, results, validate(inputs, results), rationale="test",
                          not_computed=missing)
    if damage == "no_list":
        del report["not_computed"]
    elif damage == "no_reason":
        report["not_computed"][0]["reason"] = " "
    elif damage == "both":
        report["not_computed"][0]["index"] = "PET"
    elif damage == "status_with_results":
        report["status"] = "not_computed"
    elif damage == "status_without_entries":
        report["status"], report["results"], report["not_computed"] = "not_computed", [], []
        report["provenance_chain"] = [l for l in report["provenance_chain"] if l["step"] != "index"]
    elif damage == "unknown_index":
        report["not_computed"][0]["index"] = "WBGT"
    verdict = validate_report(report)
    assert not verdict.accepted
    assert code in {r["check"] for r in verdict.reasons}
