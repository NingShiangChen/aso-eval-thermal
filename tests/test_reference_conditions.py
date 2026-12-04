"""Reference conditions carry a status, and the framework fills in none of them
(contract clauses C-1, C-5, C-6, C-7, C-22).

These
tests pin the behaviour: an open reference condition stops everything, an
explicit assumption is possible and always visible, and inputs are checked
before a backend is called.
"""

from __future__ import annotations

import copy

import pytest

import aso_eval_thermal
from aso_eval_thermal import (
    ClarificationRequired, InputGateError, ThermalIndex, ThermalInputs, build_report,
    check_inputs, compute, compute_many, prepare, validate,
)
from aso_eval_thermal.config import VALIDATOR_ENV
from aso_eval_thermal.validate_report import validate_report
from aso_eval_thermal.weather.prep import WeatherPrepError

from helpers import DECLARED, GLOBE, altered, declared_inputs, record

CONDITION = {"ta": 30.0, "rh": 60.0, "tmrt": 50.0, "v": 1.0}
GLOBE_READING = {"ta": 30.0, "rh": 60.0, "tg": 40.0, "v": 1.0}


def _open(rec: dict) -> list[str]:
    with pytest.raises(ClarificationRequired) as excinfo:
        prepare(rec)
    assert all(item["resolve"] for item in excinfo.value.items)
    return [item["parameter"] for item in excinfo.value.items]


# --- an open reference condition stops the preparation ------------------------

def test_every_open_point_is_listed_at_once():
    assert _open(CONDITION) == ["tmrt_source", "wind_height_m", "sensor_height_m"]


@pytest.mark.parametrize("left_out,parameter", [
    ("wind_height", "wind_height_m"),
    ("sensor_height", "sensor_height_m"),
    ("tmrt_source", "tmrt_source"),
])
def test_each_reference_condition_is_required(left_out, parameter):
    rec = {**CONDITION, **{k: v for k, v in DECLARED.items() if k != left_out}}
    assert _open(rec) == [parameter]


@pytest.mark.parametrize("left_out,parameter", [
    ("globe_diameter", "globe_diameter_m"),
    ("globe_emissivity", "globe_emissivity"),
])
def test_globe_reading_needs_the_instrument(left_out, parameter):
    rec = {**GLOBE_READING, **{k: v for k, v in GLOBE.items() if k != left_out}}
    assert _open(rec) == [parameter]


def test_measured_tmrt_does_not_need_globe_data():
    inp = prepare(record(**CONDITION))
    assert "globe_diameter_m" not in inp.extra and "globe_emissivity" not in inp.extra


# --- an explicit assumption is possible, and always visible --------------------

def test_assumed_default_is_used_marked_and_disclosed():
    rec = {**GLOBE_READING, **{k: v for k, v in GLOBE.items() if k != "globe_diameter"},
           "assume_defaults": ["globe_diameter_m"]}
    inp = prepare(rec)
    assert inp.extra["globe_diameter_m"] == 0.15
    assert inp.status["globe_diameter_m"] == "assumed_default"
    assert inp.status["globe_emissivity"] == "declared"
    assert [d["parameter"] for d in inp.disclosures if d["kind"] == "assumed_default"] == ["globe_diameter_m"]

    results = compute_many([ThermalIndex.PET], inp)
    gate = validate(inp, results)
    assert gate.passed and [f.check for f in gate.warnings] == ["reference_frame"]
    report = build_report(inp, results, gate, rationale="test")
    assert report["inputs"]["reference_frames"]["globe_diameter_m"] == {
        "value": 0.15, "status": "assumed_default"}
    assert validate_report(report).accepted


def test_assumed_and_declared_reports_can_be_told_apart():
    """The prepared inputs give an assumed default and a declared value a different status."""
    base = {**GLOBE_READING, **{k: v for k, v in GLOBE.items() if k != "globe_diameter"}}
    assumed = prepare({**base, "assume_defaults": "globe_diameter"})
    declared = prepare({**base, "globe_diameter": 0.15})
    assert assumed.Tmrt == declared.Tmrt                     # same number ...
    assert assumed.status["globe_diameter_m"] != declared.status["globe_diameter_m"]  # ... not the same claim
    assert declared.disclosures == () or all(
        d["kind"] != "assumed_default" for d in declared.disclosures)


def test_report_with_an_undisclosed_assumption_is_rejected():
    rec = {**CONDITION, "tmrt_source": "measured", "sensor_height": 1.1,
           "assume_defaults": ["wind_height"]}
    inp = prepare(rec)
    results = compute_many([ThermalIndex.PET], inp)
    report = build_report(inp, results, validate(inp, results), rationale="test")
    assert validate_report(report).accepted
    hidden = copy.deepcopy(report)
    hidden["disclosures"] = [d for d in hidden["disclosures"] if d["kind"] != "assumed_default"]
    verdict = validate_report(hidden)
    assert not verdict.accepted
    assert {r["check"] for r in verdict.reasons} == {"undisclosed_assumption"}


def test_report_without_a_status_is_rejected():
    inp = declared_inputs(30.0, 60.0, 50.0, 1.0)
    results = compute_many([ThermalIndex.PET], inp)
    report = build_report(inp, results, validate(inp, results), rationale="test")
    del report["inputs"]["reference_frames"]["sensor_height_m"]
    report["inputs"]["reference_frames"]["wind_height_m"]["status"] = None
    verdict = validate_report(report)
    assert not verdict.accepted
    assert {r["check"] for r in verdict.reasons} == {"reference_conditions"}
    assert len(verdict.reasons) == 2


def test_a_value_given_as_tmrt_can_be_taken_as_measured_on_request():
    """The one assumption there is for tmrt_source: "take this Tmrt as measured"."""
    rec = {**CONDITION, "wind_height": 1.1, "sensor_height": 1.1,
           "assume_defaults": ["tmrt_source"]}
    inp = prepare(rec)
    assert inp.extra["tmrt_source"] == "measured"
    assert inp.status["tmrt_source"] == "assumed_default"
    (note,) = [d for d in inp.disclosures if d["kind"] == "assumed_default"]
    assert note["parameter"] == "tmrt_source" and note["value"] == "measured"

    results = compute_many([ThermalIndex.PET], inp)
    gate = validate(inp, results)
    assert gate.passed
    assert any("'tmrt_source'" in f.message and f.severity == "warning" for f in gate.findings)
    report = build_report(inp, results, gate, rationale="test")
    assert report["inputs"]["reference_frames"]["tmrt_source"] == {
        "value": "measured", "status": "assumed_default"}
    assert validate_report(report).accepted
    hidden = copy.deepcopy(report)
    hidden["disclosures"] = [d for d in hidden["disclosures"] if d.get("parameter") != "tmrt_source"]
    assert {r["check"] for r in validate_report(hidden).reasons} == {"undisclosed_assumption"}


@pytest.mark.parametrize("rec", [
    {**GLOBE_READING},                       # a globe reading is not Tmrt
    {**GLOBE_READING, "tmrt": 50.0},         # both: which one is meant is not ours to guess
])
def test_tmrt_source_cannot_be_assumed_for_a_globe_reading(rec):
    with pytest.raises(WeatherPrepError, match="can be assumed only"):
        prepare({**rec, "wind_height": 1.1, "sensor_height": 1.1,
                 "assume_defaults": ["tmrt_source"]})


def test_tmrt_source_declared_and_assumed_at_once_is_refused():
    with pytest.raises(WeatherPrepError, match="both declared and named"):
        prepare(record(**CONDITION, assume_defaults=["tmrt_source"]))


def test_the_open_point_offers_the_assumption_only_where_it_applies():
    def ways(rec: dict) -> int:
        with pytest.raises(ClarificationRequired) as excinfo:
            prepare({**rec, "wind_height": 1.1, "sensor_height": 1.1})
        (item,) = [i for i in excinfo.value.items if i["parameter"] == "tmrt_source"]
        return len(item["resolve"])
    assert ways(CONDITION) == 2              # declare it, or take the Tmrt as measured
    assert ways(GLOBE_READING) == 1          # a globe reading can only be declared


def test_declared_and_assumed_at_once_is_refused():
    with pytest.raises(WeatherPrepError, match="both declared and named"):
        prepare(record(**CONDITION, assume_defaults=["wind_height_m"]))


def test_unknown_name_in_assume_defaults_is_refused():
    with pytest.raises(WeatherPrepError, match="not a reference condition"):
        prepare(record(**CONDITION, assume_defaults=["air_temperature"]))


# --- declared and verified -----------------------------------------------------

def test_declared_values_have_status_declared():
    inp = prepare(record(**CONDITION))
    assert {inp.status[k] for k in ("wind_height_m", "sensor_height_m", "tmrt_source")} == {"declared"}


def test_verified_needs_evidence_supplied_with_the_record():
    rec = {**GLOBE_READING, **GLOBE,
           "evidence": {"globe_diameter": "instrument data sheet, serial 0421", "globe_emissivity": "  "}}
    inp = prepare(rec)
    assert inp.status["globe_diameter_m"] == "verified"
    assert inp.status["globe_emissivity"] == "declared"       # blank evidence is no evidence
    assert inp.provenance["evidence"] == {"globe_diameter_m": "instrument data sheet, serial 0421"}


def test_evidence_for_an_unknown_parameter_is_refused():
    with pytest.raises(WeatherPrepError, match="not a reference condition"):
        prepare(record(**CONDITION, evidence={"air_temperature": "logger file"}))


# --- personal parameters: never an open point, but reported --------------------

def test_personal_parameters_are_marked_declared_or_default():
    inp = prepare(record(**CONDITION, clo=0.9, mass=75.0))
    assert inp.status["icl"] == inp.status["mbody"] == "declared"
    assert inp.status["work"] == inp.status["age"] == "assumed_default"
    results = compute_many([ThermalIndex.PET], inp)
    report = build_report(inp, results, validate(inp, results), rationale="test")
    marks = report["inputs"]["personal_parameter_status"]
    assert marks["icl"] == "declared" and marks["ht"] == "assumed_default"
    assert set(marks) == {"icl", "work", "ht", "mbody", "age", "sex", "pos"}


# --- inputs are checked before a backend is called -----------------------------

def _no_backend(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("a backend was resolved although the inputs failed their checks")
    monkeypatch.setattr(aso_eval_thermal, "get_backend", fail)


def test_inputs_built_by_hand_are_not_computed(monkeypatch):
    by_hand = ThermalInputs(Ta=30.0, RH=60.0, Tmrt=50.0, v=1.0, v10=1.5)
    pre = check_inputs(by_hand)
    assert not pre.passed and {f.check for f in pre.errors} == {"reference_frame"}
    _no_backend(monkeypatch)
    with pytest.raises(InputGateError) as excinfo:
        compute(ThermalIndex.PET, by_hand)
    assert excinfo.value.gate.errors


def test_out_of_range_input_never_reaches_a_backend(monkeypatch):
    """An air temperature of 303.15 without a unit label is stopped by the input checks; no backend is called."""
    kelvin = altered(declared_inputs(30.0, 60.0, 50.0, 1.0), Ta=303.15)
    _no_backend(monkeypatch)
    with pytest.raises(InputGateError) as excinfo:
        compute(ThermalIndex.MPET, kelvin)
    assert [f.field for f in excinfo.value.gate.errors] == ["Ta"]


# --- validator switched off: defaults are filled in, and the artifact says so -----

def test_with_the_validator_off_nothing_is_asked_and_nothing_is_flagged(monkeypatch):
    monkeypatch.setenv(VALIDATOR_ENV, "off")
    inp = prepare({**GLOBE_READING, "tmrt_source": "globe"})      # no height, no instrument
    assert inp.extra == {"tmrt_source": "globe", "globe_diameter_m": 0.15, "globe_emissivity": 0.95}
    assert "globe_diameter_m" not in inp.status                    # filled in without a trace
    assert all(d["kind"] != "assumed_default" for d in inp.disclosures)

    results = compute_many([ThermalIndex.PET], inp)
    gate = validate(inp, results)
    assert gate.passed and gate.findings == [] and gate.enabled is False
    report = build_report(inp, results, gate, rationale="test")
    assert report["validation"]["enabled"] is False
    assert report["validation"]["summary"].startswith("NOT RUN")
    assert report["inputs"]["reference_frames"]["globe_diameter_m"] == {"value": 0.15, "status": None}
    # The independent validator rejects such an artifact, because the status of
    # the conditions is unknown.
    assert not validate_report(report).accepted


def test_with_the_validator_off_a_record_without_any_declaration_is_computed(monkeypatch):
    monkeypatch.setenv(VALIDATOR_ENV, "off")
    inp = prepare(CONDITION)
    assert inp.extra == {} and inp.v == 1.0
    assert compute(ThermalIndex.PET, inp).value == compute(
        ThermalIndex.PET, ThermalInputs(Ta=30.0, RH=60.0, Tmrt=50.0, v=1.0)).value
