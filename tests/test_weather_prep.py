"""weather-prep tests: alias normalisation, unit coercion, rejection, and the
two reference-frame declarations (wind height, Tmrt provenance).

The globe->Tmrt conversion itself lives in ``weather.globe``; here we test that
``prepare`` routes to it **only when declared**, and records the provenance.
"""

from __future__ import annotations

import pytest

from aso_eval_thermal import prepare
from aso_eval_thermal.weather.globe import tmrt_from_globe
from aso_eval_thermal.weather.prep import WeatherPrepError


def test_aliases_and_word_codes_normalise():
    raw = {
        "T_air": 33.0, "Humidity": 62.0, "mean_radiant_temperature": 52.0,
        "ws": 1.5, "gender": "female", "posture": "sitting",
    }
    inp = prepare(raw)
    assert inp.Ta == 33.0 and inp.RH == 62.0 and inp.Tmrt == 52.0 and inp.v == 1.5
    assert inp.sex == 2 and inp.pos == 2


def test_missing_required_field_raises():
    with pytest.raises(WeatherPrepError, match="Missing required"):
        prepare({"Ta": 30.0, "RH": 60.0, "v": 1.0})  # no Tmrt


def test_non_numeric_core_field_raises():
    with pytest.raises(WeatherPrepError):
        prepare({"Ta": "hot", "RH": 60.0, "Tmrt": 45.0, "v": 1.0})


def test_unrecognised_sex_word_raises():
    with pytest.raises(WeatherPrepError, match="sex"):
        prepare({"Ta": 30.0, "RH": 60.0, "Tmrt": 45.0, "v": 1.0, "sex": "yes"})


# --- ISO 7726 globe -> Tmrt (weather.globe) ---


def test_globe_equals_air_gives_tmrt_equal_globe():
    # Radiative equilibrium: no globe-air gradient means Tmrt == Tg exactly.
    assert tmrt_from_globe(30.0, 30.0, 1.5).tmrt == pytest.approx(30.0, abs=1e-9)


def test_globe_conversion_known_value():
    # Standard globe (D=0.15, eps=0.95), Ta 30 / Tg 40 / v 1.0. Forced
    # convection dominates (h_forced 13.46 vs h_natural 4.00) and ISO 7726
    # gives 58.61 degree C.
    res = tmrt_from_globe(40.0, 30.0, 1.0)
    assert res.tmrt == pytest.approx(58.61, abs=0.01)
    assert res.method == "ISO7726-forced"


def test_globe_conversion_calm_air_uses_natural_convection():
    # At v = 0 the forced term vanishes; the standard's max() rule must fall
    # back to natural convection rather than reporting Tmrt == Tg.
    res = tmrt_from_globe(40.0, 30.0, 0.0)
    assert res.method == "ISO7726-natural"
    assert res.tmrt == pytest.approx(45.88, abs=0.01)
    assert res.tmrt > 40.0


def test_smaller_globe_amplifies_the_correction():
    # The project's instrument (Tenmars TM-188D) uses a 50 mm globe, not the
    # ISO standard 150 mm. Diameter is not a detail: it shifts Tmrt by degrees.
    standard = tmrt_from_globe(40.0, 30.0, 1.0, diameter_m=0.15).tmrt
    small = tmrt_from_globe(40.0, 30.0, 1.0, diameter_m=0.05).tmrt
    assert small > standard
    assert small - standard == pytest.approx(9.06, abs=0.05)


def test_non_physical_globe_parameters_raise():
    from aso_eval_thermal.weather.globe import GlobeConversionError

    with pytest.raises(GlobeConversionError, match="diameter"):
        tmrt_from_globe(40.0, 30.0, 1.0, diameter_m=0.0)
    with pytest.raises(GlobeConversionError, match="emissivity"):
        tmrt_from_globe(40.0, 30.0, 1.0, emissivity=1.5)


# --- Reference frame 2: Tmrt provenance must be declared ---


def test_prepare_derives_tmrt_from_declared_globe_with_provenance():
    raw = {"air_temperature": 30.0, "humidity": 60.0, "globe_temperature": 40.0,
           "wind_speed": 1.0, "tmrt_source": "globe", "globe_diameter": 0.05}
    inp = prepare(raw)
    assert inp.Tmrt == pytest.approx(67.67, abs=0.01)
    assert inp.extra["tmrt_source"] == "globe"
    assert inp.extra["globe_diameter_m"] == 0.05
    assert inp.extra["globe_emissivity"] == 0.95


def test_undeclared_globe_is_not_silently_converted():
    # A globe reading without ``tmrt_source`` must NOT be quietly treated as
    # Tmrt: that is exactly the silent-error mode the declaration prevents.
    with pytest.raises(WeatherPrepError, match="Missing required"):
        prepare({"Ta": 30.0, "RH": 60.0, "globe_temperature": 40.0, "v": 1.0})


def test_declared_globe_without_tg_raises():
    with pytest.raises(WeatherPrepError, match="requires a globe temperature"):
        prepare({"Ta": 30.0, "RH": 60.0, "v": 1.0, "tmrt_source": "globe"})


def test_invalid_tmrt_source_raises():
    with pytest.raises(WeatherPrepError, match="tmrt_source must be one of"):
        prepare({"Ta": 30.0, "RH": 60.0, "Tmrt": 45.0, "v": 1.0,
                 "tmrt_source": "guessed"})


def test_explicit_tmrt_is_kept_when_declared_measured():
    raw = {"Ta": 30.0, "RH": 60.0, "Tmrt": 45.0, "tg": 40.0, "v": 1.0,
           "tmrt_source": "measured"}
    inp = prepare(raw)
    assert inp.Tmrt == 45.0
    assert inp.extra["tmrt_source"] == "measured"
    assert "globe_diameter_m" not in inp.extra


# --- Reference frame 1: wind measurement height ---


def test_declared_mast_height_is_converted_to_1p1m():
    mast = prepare({"Ta": 30.0, "RH": 60.0, "Tmrt": 45.0, "v": 3.0,
                    "wind_height": 10.0, "tmrt_source": "measured"})
    assert mast.v < 3.0                      # 10 m speed must be reduced
    assert mast.extra["wind_height_m"] == 10.0


def test_declared_1p1m_height_passes_through_unchanged():
    inp = prepare({"Ta": 30.0, "RH": 60.0, "Tmrt": 45.0, "v": 3.0,
                   "wind_height": 1.1, "tmrt_source": "measured"})
    assert inp.v == 3.0
    assert inp.extra["wind_height_m"] == 1.1


def test_non_positive_wind_height_raises():
    with pytest.raises(WeatherPrepError, match="wind_height"):
        prepare({"Ta": 30.0, "RH": 60.0, "Tmrt": 45.0, "v": 3.0,
                 "wind_height": 0.0})
