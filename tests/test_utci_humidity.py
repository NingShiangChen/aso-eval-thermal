"""Lower limit of the relative humidity for UTCI (contract clause C-4; method requirement MR-3.4).

The calculation procedure of UTCI is valid for a relative humidity of 5 % and
above, and its authors advise using the bound for a lower value. Neither
pinned backend does anything about such a value: both compute with it as
given, without a notice. The framework therefore replaces it by 5 % for UTCI
before the backend is called, and the report discloses the original value, the
value used and the reason — the same handling as for the lower limit of the
wind (``test_wind_frames.py``). PET and mPET keep the value as given.
"""

from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

import biometeo
import pytest
from pythermalcomfort.models import utci as ptc_utci

from aso_eval_thermal import ThermalIndex, build_report, compute, compute_many, prepare, validate
from aso_eval_thermal.config import VALIDATOR_ENV
from aso_eval_thermal.ranges import (
    KEY_RH_REPLACED, KEY_RH_USED, UTCI_RELATIVE_HUMIDITY_LOWER_LIMIT, humidity_for_utci,
)
from aso_eval_thermal.validate_report import validate_report

REPO = Path(__file__).resolve().parents[1]
BASE = {"ta": 30.0, "tmrt": 50.0, "tmrt_source": "measured", "v": 2.0,
        "wind_height": 10.0, "sensor_height": 1.1}
LIMIT = UTCI_RELATIVE_HUMIDITY_LOWER_LIMIT


def _backend_utci(rh: float, ta: float = 30.0, tmrt: float = 50.0, v: float = 2.0) -> float:
    vp = float(biometeo.VP_RH_exchange(ta, RH=rh)["VP"])
    return float(biometeo.UTCI(ta, vp, tmrt, v))


def test_the_limit_is_five_percent():
    assert LIMIT == 5.0


@pytest.mark.parametrize("rh", [0.0, 2.0, 4.99])
def test_humidity_below_the_limit_is_replaced_and_disclosed(rh):
    inp = prepare(dict(BASE, rh=rh))
    results = compute_many([ThermalIndex.MPET, ThermalIndex.PET, ThermalIndex.UTCI], inp)
    mpet, pet, utci = results
    assert utci.details[KEY_RH_USED] == LIMIT and utci.details[KEY_RH_REPLACED] == rh
    assert utci.value == _backend_utci(LIMIT)
    assert utci.value != _backend_utci(rh)                 # not the value for the humidity as given
    for other in (mpet, pet):                              # PET and mPET keep the value as given
        assert KEY_RH_REPLACED not in other.details
        assert other.call["derived_arguments"]["VP"]["arguments"]["RH"] == rh

    gate = validate(inp, results)
    assert gate.passed
    assert [f.check for f in gate.warnings if f.field == "RH"] == ["applicability"]

    report = build_report(inp, results, gate, rationale="test")
    disclosed = [d for d in report["disclosures"] if d["kind"] == "humidity_lower_limit_replacement"]
    assert len(disclosed) == 1 and disclosed[0]["index"] == "UTCI"
    assert disclosed[0]["original_pct"] == rh and disclosed[0]["used_pct"] == LIMIT
    assert disclosed[0]["reason"]
    by_index = {r["index"]: r for r in report["results"]}
    assert by_index["UTCI"]["humidity"] == {"relative_humidity_pct": LIMIT, "replaced_from_pct": rh}
    assert "humidity" not in by_index["PET"] and "humidity" not in by_index["mPET"]
    assert report["inputs"]["RH"] == rh                    # the input is reported as given
    # The call that was made is on record with the value that was used.
    assert by_index["UTCI"]["backend_call"]["derived_arguments"]["VP"]["arguments"]["RH"] == LIMIT
    assert validate_report(report).accepted


@pytest.mark.parametrize("rh", [5.0, 5.01, 60.0])
def test_humidity_at_or_above_the_limit_is_not_replaced(rh):
    inp = prepare(dict(BASE, rh=rh))
    utci = compute(ThermalIndex.UTCI, inp)
    assert KEY_RH_REPLACED not in utci.details and utci.value == _backend_utci(rh)
    report = build_report(inp, [utci], validate(inp, [utci]), rationale="test")
    assert "humidity" not in report["results"][0]
    assert not [d for d in report["disclosures"] if d["kind"] == "humidity_lower_limit_replacement"]


def test_both_backends_receive_the_same_replaced_humidity():
    inp = prepare(dict(BASE, rh=2.0))
    first = compute(ThermalIndex.UTCI, inp, prefer="biometeo")
    second = compute(ThermalIndex.UTCI, inp, prefer="pythermalcomfort")
    for result in (first, second):
        assert result.details[KEY_RH_USED] == LIMIT and result.details[KEY_RH_REPLACED] == 2.0
    assert second.call["arguments"]["rh"] == LIMIT
    assert second.value == float(ptc_utci(tdb=30.0, tr=50.0, v=2.0, rh=LIMIT).utci)
    assert validate(inp, [second]).passed


def test_what_the_backends_do_by_themselves():
    """Why the replacement is made in the framework: neither backend refuses,
    replaces or warns below 5 %; each returns a value that changes with the humidity."""
    assert _backend_utci(2.0) != _backend_utci(LIMIT)
    with_given = float(ptc_utci(tdb=40.0, tr=60.0, v=2.0, rh=0.0, round_output=False).utci)
    with_bound = float(ptc_utci(tdb=40.0, tr=60.0, v=2.0, rh=LIMIT, round_output=False).utci)
    assert with_given != with_bound


def test_with_the_validator_off_the_low_humidity_is_not_replaced(monkeypatch):
    """Off: the value reaches the backend as it is, as with the lower limit of the wind."""
    monkeypatch.setenv(VALIDATOR_ENV, "off")
    assert humidity_for_utci(2.0).replaced is None
    inp = prepare(dict(BASE, rh=2.0))
    utci = compute(ThermalIndex.UTCI, inp, prefer="biometeo")
    assert KEY_RH_REPLACED not in utci.details and utci.value == _backend_utci(2.0)


def test_a_replacement_that_is_not_disclosed_is_rejected():
    inp = prepare(dict(BASE, rh=2.0))
    results = compute_many([ThermalIndex.PET, ThermalIndex.UTCI], inp)
    report = build_report(inp, results, validate(inp, results), rationale="test")
    assert validate_report(report).accepted
    damaged = copy.deepcopy(report)
    damaged["disclosures"] = [d for d in damaged["disclosures"]
                              if d["kind"] != "humidity_lower_limit_replacement"]
    verdict = validate_report(damaged)
    assert not verdict.accepted
    assert "undisclosed_replacement" in json.dumps(verdict.as_dict())


def test_the_reference_pipeline_discloses_the_replacement():
    spec = importlib.util.spec_from_file_location(
        "r_pipeline_run_for_humidity", REPO / "r_pipeline" / "run.py")
    r = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r)
    task = json.loads((REPO / "r_pipeline" / "examples" / "example-complete.task.json")
                      .read_text(encoding="utf-8"))
    task["record"]["RH"] = 2.0
    (stage,) = r.run_task(task)["stages"]
    assert stage["disposition"] == r.COMPUTED
    replaced = [d for d in stage["report"]["disclosures"]
                if d["kind"] == "humidity_lower_limit_replacement"]
    assert len(replaced) == 1 and replaced[0]["used_pct"] == LIMIT and replaced[0]["original_pct"] == 2.0
    assert stage["report_verdict"]["verdict"] == "accept"
