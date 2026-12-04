"""Reference-frame handling: conversions, declarations, and the gate.

This is the error class that bounds checking cannot catch: values that are
perfectly in range but expressed in the wrong frame.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from aso_eval_thermal import ThermalIndex, ThermalInputs, compute_many, prepare, validate
from aso_eval_thermal.validation import check_reference_frames
from aso_eval_thermal.weather.globe import (
    GlobeConversionError, tmrt_from_globe,
)

from helpers import DECLARED, GLOBE, ISO_GLOBE, record


# --- ISO 7726 globe conversion -------------------------------------------

def test_globe_equal_to_air_gives_tmrt_equal_to_air():
    # No net radiant load: Tmrt must equal Ta.
    r = tmrt_from_globe(tg=34.0, ta=34.0, v=1.2, **ISO_GLOBE)
    assert r.tmrt == pytest.approx(34.0, abs=1e-9)


def test_hotter_globe_gives_tmrt_above_air():
    r = tmrt_from_globe(tg=40.0, ta=34.0, v=1.2, **ISO_GLOBE)
    assert r.tmrt > 40.0  # radiant load exceeds the globe reading itself


def test_higher_wind_increases_convective_correction():
    calm = tmrt_from_globe(tg=40.0, ta=34.0, v=1.0, **ISO_GLOBE).tmrt
    windy = tmrt_from_globe(tg=40.0, ta=34.0, v=3.0, **ISO_GLOBE).tmrt
    assert windy > calm


def test_smaller_globe_increases_correction():
    reference = tmrt_from_globe(tg=40.0, ta=34.0, v=1.2, diameter_m=0.15, emissivity=0.95).tmrt
    small = tmrt_from_globe(tg=40.0, ta=34.0, v=1.2, diameter_m=0.05, emissivity=0.95).tmrt
    assert small > reference


@pytest.mark.parametrize("kwargs", [
    {"diameter_m": 0.0},
    {"emissivity": 0.0},
    {"emissivity": 1.5},
])
def test_non_physical_globe_parameters_raise(kwargs):
    with pytest.raises(GlobeConversionError):
        tmrt_from_globe(tg=40.0, ta=34.0, v=1.2, **{**ISO_GLOBE, **kwargs})


# --- wind height conversion ----------------------------------------------

def test_mast_wind_is_converted_to_reference_height():
    inp = prepare(record(ta=34, rh=65, tmrt=55, v=3.0, wind_height=10.0))
    assert inp.v == pytest.approx(2.041, abs=1e-3)
    assert inp.extra["wind_height_m"] == 10.0


def test_declared_reference_height_is_identity():
    inp = prepare(record(ta=34, rh=65, tmrt=55, v=3.0, wind_height=1.1))
    assert inp.v == pytest.approx(3.0, abs=1e-9)


# --- declaration + gate ---------------------------------------------------

def test_undeclared_frames_are_errors():
    """An undeclared frame is an error, not a warning."""
    by_hand = ThermalInputs(Ta=34.0, RH=65.0, Tmrt=55.0, v=1.2, v10=1.8)
    findings = check_reference_frames(by_hand)
    assert len(findings) == 3  # wind height, Tmrt source, sensor height
    assert all(f.severity == "error" for f in findings)
    assert not validate(by_hand, []).passed


def test_fully_declared_inputs_produce_no_findings():
    inp = prepare({"ta": 34, "rh": 65, "tg": 40, "tmrt": 0, "v": 3.0,
                   **GLOBE, "wind_height": 10.0})
    assert check_reference_frames(inp) == []


def test_a_value_without_status_is_an_error():
    inp = prepare(record(ta=34, rh=65, tmrt=55, v=1.2))
    stripped = replace(inp, status={})
    findings = check_reference_frames(stripped)
    assert findings and all(f.severity == "error" for f in findings)
    assert all("no status" in f.message for f in findings)


def test_assumed_default_passes_the_gate_with_a_warning():
    declared = {k: v for k, v in DECLARED.items() if k != "wind_height"}
    inp = prepare({"ta": 34, "rh": 65, "tmrt": 55, "v": 1.2, **declared,
                   "assume_defaults": ["wind_height_m"]})
    results = compute_many([ThermalIndex.PET], inp)
    gate = validate(inp, results)
    assert gate.passed          # an explicit assumption must not block
    assert [f.check for f in gate.warnings] == ["reference_frame"]


def test_globe_route_requires_tg():
    from aso_eval_thermal.weather.prep import WeatherPrepError
    with pytest.raises(WeatherPrepError, match="requires a globe temperature"):
        prepare({"ta": 34, "rh": 65, "tmrt": 0, "v": 1.2, **GLOBE})


def test_unknown_tmrt_source_rejected():
    from aso_eval_thermal.weather.prep import WeatherPrepError
    with pytest.raises(WeatherPrepError, match="tmrt_source"):
        prepare(record(ta=34, rh=65, tmrt=55, v=1.2, tmrt_source="guessed"))
