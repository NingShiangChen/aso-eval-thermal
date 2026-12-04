"""Wind readings below the instrument's range are flagged, not refused
(contract clauses C-8, C-9).

A record can
declare the lower limit of the anemometer; a reading below it is computed as
given and carries a flag into the gate and the report.
"""

from __future__ import annotations

import copy

import pytest

from aso_eval_thermal import ThermalIndex, build_report, check_inputs, compute_many, prepare, validate
from aso_eval_thermal.config import VALIDATOR_ENV
from aso_eval_thermal.validate_report import validate_report
from aso_eval_thermal.weather.prep import WeatherPrepError

from helpers import record

INDICES = [ThermalIndex.MPET, ThermalIndex.PET]
BASE = dict(ta=30.0, rh=60.0, tmrt=50.0)


def _flags(inputs) -> list[dict]:
    return [d for d in inputs.disclosures if d["kind"] == "below_instrument_range"]


def _range_warnings(gate) -> list[str]:
    return [f.message for f in gate.warnings if f.check == "applicability" and f.field == "v"]


@pytest.mark.parametrize("as_record", [
    {"instrument_range": {"wind_speed_min": 0.9}},
    {"wind_speed_min": 0.9},
    {"anemometer_min": 0.9},
])
def test_reading_below_the_range_is_flagged_and_still_computed(as_record):
    flagged = prepare(record(**BASE, v=0.4, **as_record))
    plain = prepare(record(**BASE, v=0.4))
    assert flagged.v == plain.v == 0.4                         # the reading is not altered

    (flag,) = _flags(flagged)
    assert flag["reading_ms"] == 0.4 and flag["instrument_min_ms"] == 0.9

    results = compute_many(INDICES, flagged)
    assert [r.value for r in results] == [r.value for r in compute_many(INDICES, plain)]
    gate = validate(flagged, results)
    assert gate.passed                                          # flagged, not refused
    (message,) = _range_warnings(gate)
    assert "below the declared lower limit" in message

    report = build_report(flagged, results, gate, rationale="test")
    assert report["inputs"]["instrument_range"] == {"wind_speed_min_ms": 0.9}
    assert validate_report(report).accepted


@pytest.mark.parametrize("v", [0.9, 2.0])
def test_reading_within_the_range_is_not_flagged(v):
    inp = prepare(record(**BASE, v=v, wind_speed_min=0.9))
    assert _flags(inp) == []
    assert _range_warnings(check_inputs(inp)) == []


def test_zero_wind_with_a_declared_range_gets_the_flag_not_the_notice():
    inp = prepare(record(**BASE, v=0.0, wind_speed_min=0.9))
    assert len(_flags(inp)) == 1
    (message,) = _range_warnings(check_inputs(inp))
    assert "below the declared lower limit" in message


def test_zero_wind_without_a_declared_range_gets_a_notice():
    inp = prepare(record(**BASE, v=0.0))
    assert _flags(inp) == []
    pre = check_inputs(inp)
    assert pre.passed
    (message,) = _range_warnings(pre)
    assert "no instrument range is declared" in message


def test_nonzero_wind_without_a_declared_range_gets_nothing():
    inp = prepare(record(**BASE, v=0.4))
    assert _range_warnings(check_inputs(inp)) == []
    results = compute_many(INDICES, inp)
    report = build_report(inp, results, validate(inp, results), rationale="test")
    assert report["inputs"]["instrument_range"] == {}


def test_report_hiding_the_flag_is_rejected():
    inp = prepare(record(**BASE, v=0.4, wind_speed_min=0.9))
    results = compute_many(INDICES, inp)
    report = build_report(inp, results, validate(inp, results), rationale="test")
    hidden = copy.deepcopy(report)
    hidden["disclosures"] = [d for d in hidden["disclosures"] if d["kind"] != "below_instrument_range"]
    verdict = validate_report(hidden)
    assert not verdict.accepted
    assert {r["check"] for r in verdict.reasons} == {"undisclosed_range_flag"}


@pytest.mark.parametrize("bad,match", [
    ({"wind_speed_min": -0.1}, "must be >= 0"),
    ({"wind_speed_min": "low"}, "not numeric"),
    ({"instrument_range": 0.9}, "must be a mapping"),
    ({"instrument_range": {"temperature_max": 60}}, "is not known"),
])
def test_unusable_range_declarations_are_refused(bad, match):
    with pytest.raises(WeatherPrepError, match=match):
        prepare(record(**BASE, v=0.4, **bad))


def test_with_the_validator_off_the_range_is_ignored(monkeypatch):
    monkeypatch.setenv(VALIDATOR_ENV, "off")
    inp = prepare(record(**BASE, v=0.4, wind_speed_min=0.9))
    assert _flags(inp) == [] and "instrument_range" not in inp.provenance
    assert validate(inp, []).findings == []
