"""The independent report validator.

``validate_report`` decides on the artifact alone. These tests pin the two
directions that matter: a report built by the current framework is accepted,
and an artifact that does not say which framework version produced it is
rejected.
"""

from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

from aso_eval_thermal import ThermalIndex, build_failure_report, build_report, compute_many, prepare, validate
from aso_eval_thermal.validate_report import validate_report

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "src" / "aso_eval_thermal" / "validate_report.py"

RECORD = {"ta": 34.0, "rh": 65.0, "tg": 40.0, "v": 1.2, "tmrt_source": "globe",
          "globe_diameter": 0.05, "globe_emissivity": 0.95, "wind_height": 1.1,
          "sensor_height": 1.1}


def _ok_report() -> dict:
    inputs = prepare(RECORD)
    results = compute_many([ThermalIndex.MPET, ThermalIndex.PET, ThermalIndex.UTCI], inputs)
    return build_report(inputs, results, validate(inputs, results), rationale="test")


def _codes(verdict) -> set[str]:
    return {r["check"] for r in verdict.reasons}


def test_report_of_the_current_framework_is_accepted():
    verdict = validate_report(_ok_report())
    assert verdict.accepted, verdict.reasons


def test_failure_report_of_the_current_framework_is_accepted():
    inputs = prepare(dict(RECORD, rh=650.0))
    gate = validate(inputs, [])
    assert not gate.passed
    verdict = validate_report(build_failure_report(inputs, gate, rationale="test"))
    assert verdict.accepted, verdict.reasons


@pytest.mark.parametrize("value", [None, "", "unknown", "unknown (package not installed)", 3])
def test_missing_or_unknown_framework_version_is_rejected(value):
    report = _ok_report()
    if value is None:
        del report["framework_version"]
    else:
        report["framework_version"] = value
    verdict = validate_report(report)
    assert not verdict.accepted
    assert "framework_version" in _codes(verdict)


def test_development_version_is_rejected_only_on_request():
    report = _ok_report()
    report["framework_version"] = "0.3.0.dev0"
    assert validate_report(report).accepted
    strict = validate_report(report, release_only=True)
    assert not strict.accepted and "framework_version" in _codes(strict)
    report["framework_version"] = "0.3.0"
    assert validate_report(report, release_only=True).accepted


def test_result_without_backend_version_is_rejected():
    report = _ok_report()
    del report["results"][0]["backend_version"]
    verdict = validate_report(report)
    assert not verdict.accepted and "results" in _codes(verdict)


def test_every_result_states_the_backend_call_that_produced_it():
    report = _ok_report()
    by_index = {item["index"]: item for item in report["results"]}
    for index, item in by_index.items():
        call = item["backend_call"]
        assert call["function"] == f"biometeo.{index}"
        assert call["arguments"]["v"] == item["wind"]["speed_ms"]          # the wind actually passed
        assert call["arguments"]["Tmrt"] == report["inputs"]["Tmrt"]
        assert call["derived_arguments"]["VP"]["function"] == "biometeo.VP_RH_exchange"
    assert by_index["mPET"]["backend_call"]["arguments"]["work"] == report["inputs"]["work"]
    # The provenance chain carries the same record.
    links = [link for link in report["provenance_chain"] if link["step"] == "index"]
    assert [link["backend_call"] for link in links] == [item["backend_call"] for item in report["results"]]


def test_result_without_backend_call_is_rejected():
    for damage in ("delete", "no_arguments", "no_function"):
        report = _ok_report()
        if damage == "delete":
            del report["results"][0]["backend_call"]
        elif damage == "no_arguments":
            report["results"][0]["backend_call"]["arguments"] = {}
        else:
            report["results"][0]["backend_call"]["function"] = ""
        verdict = validate_report(report)
        assert not verdict.accepted
        assert {r["check"] for r in verdict.reasons} == {"backend_call"}


def test_the_second_backend_states_what_it_does_not_take_from_the_inputs():
    from aso_eval_thermal.registry import get_backend
    inputs = prepare(RECORD)
    result = get_backend(ThermalIndex.PET, "pythermalcomfort").compute(ThermalIndex.PET, inputs)
    assert result.call["function"] == "pythermalcomfort.models.pet_steady"
    assert result.call["arguments"]["met"] == 1.37
    assert "work" in result.call["notes"]["met"]


def test_failure_report_carrying_values_is_rejected():
    ok = _ok_report()
    report = copy.deepcopy(ok)
    report["status"] = "validation_failed"
    report["validation"]["passed"] = False
    verdict = validate_report(report)
    assert not verdict.accepted and "blocked_values" in _codes(verdict)


def test_status_and_gate_outcome_must_agree():
    report = _ok_report()
    report["validation"]["passed"] = False
    verdict = validate_report(report)
    assert not verdict.accepted and "validation" in _codes(verdict)


def test_not_an_object_is_rejected():
    assert not validate_report([1, 2, 3]).accepted


def test_script_runs_without_the_package_and_sets_the_exit_status(tmp_path):
    good = tmp_path / "good.json"
    bad = tmp_path / "bad.json"
    good.write_text(json.dumps(_ok_report()), encoding="utf-8")
    report = _ok_report()
    del report["framework_version"]
    bad.write_text(json.dumps(report), encoding="utf-8")

    # -I -S: no site-packages, no environment variables — the script must not
    # need the framework or anything installed next to it.
    run = lambda *files: subprocess.run(  # noqa: E731
        [sys.executable, "-I", "-S", str(SCRIPT), *map(str, files)],
        capture_output=True, text=True, timeout=60)
    ok = run(good)
    assert ok.returncode == 0, ok.stderr
    assert json.loads(ok.stdout)["verdict"] == "accept"
    mixed = run(good, bad)
    assert mixed.returncode == 1
    verdicts = [json.loads(line)["verdict"] for line in mixed.stdout.splitlines()]
    assert verdicts == ["accept", "reject"]
