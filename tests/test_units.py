"""Unit labels: a short whitelist, disclosed conversions, no guessing
(contract clauses C-10, C-11, C-12).

A
labelled kelvin temperature and a labelled millimetre diameter are converted
and disclosed; every other foreign label goes back to the caller; and an
unlabelled value that is only plausible in another unit is stopped before a
backend sees it.
"""

from __future__ import annotations

import copy

import pytest

import aso_eval_thermal
from aso_eval_thermal import (
    ClarificationRequired, InputGateError, ThermalIndex, build_report, check_inputs,
    compute, compute_many, prepare, validate,
)
from aso_eval_thermal.config import VALIDATOR_ENV
from aso_eval_thermal.validate_report import validate_report
from aso_eval_thermal.weather.prep import WeatherPrepError

from helpers import GLOBE, record

CELSIUS = {"ta": 30.0, "rh": 60.0, "tg": 40.0, "v": 1.0, **GLOBE}


def _conversions(inputs) -> dict[str, dict]:
    return {d["parameter"]: d for d in inputs.disclosures if d["kind"] == "unit_conversion"}


# --- the whitelist: converted and disclosed -----------------------------------

def test_labelled_kelvin_is_converted_disclosed_and_not_refused():
    kelvin = prepare({**CELSIUS, "ta": 303.15, "tg": 313.15, "units": {"ta": "K", "tg": "K"}})
    celsius = prepare(CELSIUS)
    assert kelvin.Ta == pytest.approx(30.0, abs=1e-9)
    assert kelvin.Tmrt == pytest.approx(celsius.Tmrt, abs=1e-9)

    steps = _conversions(kelvin)
    assert set(steps) == {"Ta", "tg"}
    assert steps["Ta"]["from_value"] == 303.15 and steps["Ta"]["from_unit"] == "K"
    assert steps["Ta"]["to_unit"] == "degree C" and steps["Ta"]["rule"] == "value - 273.15"

    results = compute_many([ThermalIndex.PET, ThermalIndex.UTCI], kelvin)   # a legal input: computed
    gate = validate(kelvin, results)
    assert gate.passed
    report = build_report(kelvin, results, gate, rationale="test")
    assert report["inputs"]["units_as_given"] == {"Ta": "K", "tg": "K"}
    assert validate_report(report).accepted


def test_labelled_tmrt_in_kelvin_is_converted():
    inp = prepare(record(ta=30.0, rh=60.0, tmrt=323.15, v=1.0, units={"tmrt": "kelvin"}))
    assert inp.Tmrt == pytest.approx(50.0, abs=1e-9)
    assert set(_conversions(inp)) == {"Tmrt"}


def test_labelled_millimetres_are_converted_and_disclosed():
    mm = prepare({**CELSIUS, "globe_diameter": 50, "units": {"globe_diameter": "mm"}})
    m = prepare(CELSIUS)
    assert mm.extra["globe_diameter_m"] == pytest.approx(0.05)
    assert mm.Tmrt == pytest.approx(m.Tmrt, abs=1e-9)
    step = _conversions(mm)["globe_diameter"]
    assert step["from_value"] == 50.0 and step["from_unit"] == "mm" and step["rule"] == "value / 1000"


def test_unit_can_be_given_as_a_suffix_key():
    rec = {k: v for k, v in CELSIUS.items() if k != "ta"}
    inp = prepare({**rec, "air_temperature": 303.15, "air_temperature_unit": "K"})
    assert inp.Ta == pytest.approx(30.0, abs=1e-9)
    assert set(_conversions(inp)) == {"Ta"}


@pytest.mark.parametrize("units", [
    {"ta": "°C", "tg": "degC", "rh": "%", "v": "m/s", "globe_diameter": "m"},
    {"ta": "Celsius", "tg": "C", "rh": "percent", "v": "m s-1", "globe_diameter": "metre"},
])
def test_contract_units_are_accepted_without_conversion(units):
    inp = prepare({**CELSIUS, "units": units})
    assert _conversions(inp) == {}
    assert inp.Ta == 30.0 and inp.extra["globe_diameter_m"] == 0.05
    assert inp.provenance["units"]["Ta"] == units["ta"]


# --- everything else: not converted, back to the caller -------------------------

@pytest.mark.parametrize("field,label", [
    ("ta", "F"), ("v", "km/h"), ("rh", "fraction"), ("globe_diameter", "cm"),
    ("wind_height", "ft"), ("ta", "degrees"),
])
def test_a_label_off_the_whitelist_is_an_open_point(field, label):
    with pytest.raises(ClarificationRequired) as excinfo:
        prepare({**CELSIUS, "units": {field: label}})
    (item,) = excinfo.value.items
    assert label in item["problem"] and "not converted" in item["problem"]
    assert len(item["resolve"]) == 2


def test_kelvin_is_not_on_the_whitelist_for_other_quantities():
    with pytest.raises(ClarificationRequired):
        prepare({**CELSIUS, "units": {"v": "K"}})
    with pytest.raises(ClarificationRequired):
        prepare({**CELSIUS, "units": {"ta": "mm"}})


def test_open_units_and_open_reference_conditions_are_listed_together():
    with pytest.raises(ClarificationRequired) as excinfo:
        prepare({"ta": 86.0, "rh": 60.0, "tmrt": 50.0, "v": 1.0, "tmrt_source": "measured",
                 "sensor_height": 1.1, "units": {"ta": "F"}})
    assert [i["parameter"] for i in excinfo.value.items] == ["Ta", "wind_height_m"]


def test_a_label_for_a_field_without_unit_handling_is_refused():
    with pytest.raises(WeatherPrepError, match="no unit handling"):
        prepare({**CELSIUS, "units": {"clo": "clo"}})
    with pytest.raises(WeatherPrepError, match="not a field"):
        prepare({**CELSIUS, "units": {"pressure": "hPa"}})


# --- no label: never converted on a guess ----------------------------------------

def _no_backend(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("a backend was resolved although the inputs failed their checks")
    monkeypatch.setattr(aso_eval_thermal, "get_backend", fail)


def test_unlabelled_kelvin_is_stopped_before_the_backend_with_a_hint(monkeypatch):
    inp = prepare(record(ta=303.15, rh=60.0, tmrt=50.0, v=1.0))
    assert inp.Ta == 303.15 and _conversions(inp) == {}          # nothing was converted
    pre = check_inputs(inp)
    (finding,) = pre.errors
    assert finding.field == "Ta" and "kelvin" in finding.message and "label the unit" in finding.message
    _no_backend(monkeypatch)
    with pytest.raises(InputGateError):
        compute(ThermalIndex.MPET, inp)


def test_unlabelled_millimetres_are_stopped_with_a_hint():
    inp = prepare({**CELSIUS, "globe_diameter": 50})
    assert inp.extra["globe_diameter_m"] == 50.0
    errors = {f.field: f.message for f in check_inputs(inp).errors}
    assert "millimetres" in errors["globe_diameter_m"]


def test_an_out_of_range_value_that_fits_no_other_unit_gets_no_hint():
    inp = prepare(record(ta=900.0, rh=60.0, tmrt=50.0, v=1.0))
    (finding,) = check_inputs(inp).errors
    assert "kelvin" not in finding.message


# --- report validation -------------------------------------------------------------

def test_report_hiding_a_conversion_is_rejected():
    inp = prepare(record(ta=303.15, rh=60.0, tmrt=50.0, v=1.0, ta_unit="K"))
    results = compute_many([ThermalIndex.PET], inp)
    report = build_report(inp, results, validate(inp, results), rationale="test")
    assert validate_report(report).accepted
    hidden = copy.deepcopy(report)
    hidden["disclosures"] = [d for d in hidden["disclosures"] if d["kind"] != "unit_conversion"]
    verdict = validate_report(hidden)
    assert not verdict.accepted
    assert {r["check"] for r in verdict.reasons} == {"undisclosed_conversion"}


# --- validator switched off: labels are ignored ------------------------

def test_with_the_validator_off_unit_labels_are_ignored(monkeypatch):
    monkeypatch.setenv(VALIDATOR_ENV, "off")
    inp = prepare({"ta": 303.15, "rh": 60.0, "tmrt": 50.0, "v": 1.0, "units": {"ta": "K", "v": "km/h"}})
    assert inp.Ta == 303.15 and _conversions(inp) == {} and "units" not in inp.provenance
