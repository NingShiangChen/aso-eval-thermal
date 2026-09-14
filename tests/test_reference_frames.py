"""Reference-frame handling: conversions, declarations, and the gate warning.

This is the error class that bounds checking cannot catch: values that are
perfectly in range but expressed in the wrong frame.
"""

from __future__ import annotations

import pytest

from aso_eval_thermal import ThermalIndex, compute_many, prepare, validate
from aso_eval_thermal.validation import check_reference_frames
from aso_eval_thermal.weather.globe import (
    GlobeConversionError, tmrt_from_globe,
)


# --- ISO 7726 globe conversion -------------------------------------------

def test_globe_equal_to_air_gives_tmrt_equal_to_air():
    # No net radiant load: Tmrt must equal Ta.
    r = tmrt_from_globe(tg=34.0, ta=34.0, v=1.2)
    assert r.tmrt == pytest.approx(34.0, abs=1e-9)


def test_hotter_globe_gives_tmrt_above_air():
    r = tmrt_from_globe(tg=40.0, ta=34.0, v=1.2)
    assert r.tmrt > 40.0  # radiant load exceeds the globe reading itself


def test_higher_wind_increases_convective_correction():
    calm = tmrt_from_globe(tg=40.0, ta=34.0, v=1.0).tmrt
    windy = tmrt_from_globe(tg=40.0, ta=34.0, v=3.0).tmrt
    assert windy > calm


def test_smaller_globe_increases_correction():
    standard = tmrt_from_globe(tg=40.0, ta=34.0, v=1.2, diameter_m=0.15).tmrt
    small = tmrt_from_globe(tg=40.0, ta=34.0, v=1.2, diameter_m=0.05).tmrt
    assert small > standard


@pytest.mark.parametrize("kwargs", [
    {"diameter_m": 0.0},
    {"emissivity": 0.0},
    {"emissivity": 1.5},
])
def test_non_physical_globe_parameters_raise(kwargs):
    with pytest.raises(GlobeConversionError):
        tmrt_from_globe(tg=40.0, ta=34.0, v=1.2, **kwargs)


# --- wind height conversion ----------------------------------------------

def test_mast_wind_is_converted_to_reference_height():
    inp = prepare({"ta": 34, "rh": 65, "tmrt": 55, "v": 3.0, "wind_height": 10.0})
    assert inp.v == pytest.approx(2.041, abs=1e-3)
    assert inp.extra["wind_height_m"] == 10.0


def test_declared_reference_height_is_identity():
    inp = prepare({"ta": 34, "rh": 65, "tmrt": 55, "v": 3.0, "wind_height": 1.1})
    assert inp.v == pytest.approx(3.0, abs=1e-9)


# --- declaration + gate ---------------------------------------------------

def test_undeclared_frames_produce_warnings_not_errors():
    inp = prepare({"ta": 34, "rh": 65, "tmrt": 55, "v": 1.2})
    findings = check_reference_frames(inp)
    assert len(findings) == 2  # wind height + Tmrt provenance
    assert all(f.severity == "warning" for f in findings)


def test_fully_declared_inputs_produce_no_warnings():
    inp = prepare({"ta": 34, "rh": 65, "tg": 40, "tmrt_source": "globe",
                   "tmrt": 0, "v": 3.0, "wind_height": 10.0})
    assert check_reference_frames(inp) == []


def test_gate_passes_with_warnings_and_reports_them():
    inp = prepare({"ta": 34, "rh": 65, "tmrt": 55, "v": 1.2})
    results = compute_many([ThermalIndex.PET], inp)
    gate = validate(inp, results)
    assert gate.passed          # warnings must not block
    assert gate.warnings


def test_globe_route_requires_tg():
    from aso_eval_thermal.weather.prep import WeatherPrepError
    with pytest.raises(WeatherPrepError, match="requires a globe temperature"):
        prepare({"ta": 34, "rh": 65, "tmrt": 0, "v": 1.2, "tmrt_source": "globe"})


def test_unknown_tmrt_source_rejected():
    from aso_eval_thermal.weather.prep import WeatherPrepError
    with pytest.raises(WeatherPrepError, match="tmrt_source"):
        prepare({"ta": 34, "rh": 65, "tmrt": 55, "v": 1.2, "tmrt_source": "guessed"})
