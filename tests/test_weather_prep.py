"""weather-prep tests: alias normalisation, rejection, and the routing of a
globe reading.

The globe->Tmrt conversion itself lives in ``weather.globe``; here we test that
``prepare`` routes to it **only when declared**, and records the provenance.
What happens when a reference condition is not declared is tested in
``test_reference_conditions.py``.
"""

from __future__ import annotations

import pytest

from aso_eval_thermal import ClarificationRequired, prepare
from aso_eval_thermal.weather.globe import tmrt_from_globe
from aso_eval_thermal.weather.prep import WeatherPrepError

from helpers import DECLARED, GLOBE, ISO_GLOBE, record


def test_aliases_and_word_codes_normalise():
    raw = record(**{
        "T_air": 33.0, "Humidity": 62.0, "mean_radiant_temperature": 52.0,
        "ws": 1.5, "gender": "female", "posture": "sitting",
    })
    inp = prepare(raw)
    assert inp.Ta == 33.0 and inp.RH == 62.0 and inp.Tmrt == 52.0 and inp.v == 1.5
    assert inp.sex == 2 and inp.pos == 2


def test_missing_required_field_raises():
    with pytest.raises(WeatherPrepError, match="Missing required"):
        prepare(record(Ta=30.0, RH=60.0, v=1.0))  # no Tmrt


def test_non_numeric_core_field_raises():
    with pytest.raises(WeatherPrepError):
        prepare(record(Ta="hot", RH=60.0, Tmrt=45.0, v=1.0))


def test_unrecognised_sex_word_raises():
    with pytest.raises(WeatherPrepError, match="sex"):
        prepare(record(Ta=30.0, RH=60.0, Tmrt=45.0, v=1.0, sex="yes"))


# --- ISO 7726 globe -> Tmrt (weather.globe) ---


def test_globe_equals_air_gives_tmrt_equal_globe():
    # Radiative equilibrium: no globe-air gradient means Tmrt == Tg exactly.
    assert tmrt_from_globe(30.0, 30.0, 1.5, **ISO_GLOBE).tmrt == pytest.approx(30.0, abs=1e-9)


def test_globe_conversion_known_value():
    # ISO reference globe (D=0.15, eps=0.95), Ta 30 / Tg 40 / v 1.0. Forced
    # convection dominates (h_forced 13.46 vs h_natural 4.00) and the ISO 7726
    # equation gives 58.61 degree C.
    res = tmrt_from_globe(40.0, 30.0, 1.0, **ISO_GLOBE)
    assert res.tmrt == pytest.approx(58.61, abs=0.01)
    assert res.method == "ISO7726-forced"


def test_globe_conversion_calm_air_uses_natural_convection():
    # At v = 0 the forced term vanishes; the larger-coefficient rule must fall
    # back to natural convection rather than reporting Tmrt == Tg.
    res = tmrt_from_globe(40.0, 30.0, 0.0, **ISO_GLOBE)
    assert res.method == "ISO7726-natural"
    assert res.tmrt == pytest.approx(45.88, abs=0.01)
    assert res.tmrt > 40.0


def test_smaller_globe_amplifies_the_correction():
    # A small globe (50 mm here) is not the ISO reference of 150 mm.
    # Diameter is not a detail: it shifts Tmrt by degrees.
    reference = tmrt_from_globe(40.0, 30.0, 1.0, diameter_m=0.15, emissivity=0.95).tmrt
    small = tmrt_from_globe(40.0, 30.0, 1.0, diameter_m=0.05, emissivity=0.95).tmrt
    assert small > reference
    assert small - reference == pytest.approx(9.06, abs=0.05)


def test_non_physical_globe_parameters_raise():
    from aso_eval_thermal.weather.globe import GlobeConversionError

    with pytest.raises(GlobeConversionError, match="diameter"):
        tmrt_from_globe(40.0, 30.0, 1.0, diameter_m=0.0, emissivity=0.95)
    with pytest.raises(GlobeConversionError, match="emissivity"):
        tmrt_from_globe(40.0, 30.0, 1.0, diameter_m=0.15, emissivity=1.5)


def test_the_conversion_has_no_default_instrument():
    """The diameter and emissivity of the globe must be passed."""
    with pytest.raises(TypeError):
        tmrt_from_globe(40.0, 30.0, 1.0)                     # type: ignore[call-arg]
    with pytest.raises(TypeError):
        tmrt_from_globe(40.0, 30.0, 1.0, diameter_m=0.15)    # type: ignore[call-arg]


# --- Tmrt provenance must be declared ---


def test_prepare_derives_tmrt_from_declared_globe_with_provenance():
    raw = {"air_temperature": 30.0, "humidity": 60.0, "globe_temperature": 40.0,
           "wind_speed": 1.0, **GLOBE}
    inp = prepare(raw)
    assert inp.Tmrt == pytest.approx(67.67, abs=0.01)
    assert inp.extra["tmrt_source"] == "globe"
    assert inp.extra["globe_diameter_m"] == 0.05
    assert inp.extra["globe_emissivity"] == 0.95


def test_undeclared_globe_is_not_silently_converted():
    # A globe reading without ``tmrt_source`` must NOT be quietly treated as
    # Tmrt: that is exactly the silent-error mode the declaration prevents.
    # Nothing is built; the caller is told that the source is open.
    with pytest.raises(ClarificationRequired) as excinfo:
        prepare({"Ta": 30.0, "RH": 60.0, "globe_temperature": 40.0, "v": 1.0,
                 "wind_height": 1.1, "sensor_height": 1.1})
    assert [i["parameter"] for i in excinfo.value.items] == ["tmrt_source"]


def test_declared_globe_without_tg_raises():
    with pytest.raises(WeatherPrepError, match="requires a globe temperature"):
        prepare({"Ta": 30.0, "RH": 60.0, "v": 1.0, **GLOBE})


def test_invalid_tmrt_source_raises():
    with pytest.raises(WeatherPrepError, match="tmrt_source must be one of"):
        prepare({"Ta": 30.0, "RH": 60.0, "Tmrt": 45.0, "v": 1.0,
                 **DECLARED, "tmrt_source": "guessed"})


def test_explicit_tmrt_is_kept_when_declared_measured():
    raw = record(Ta=30.0, RH=60.0, Tmrt=45.0, tg=40.0, v=1.0)
    inp = prepare(raw)
    assert inp.Tmrt == 45.0
    assert inp.extra["tmrt_source"] == "measured"
    assert "globe_diameter_m" not in inp.extra


# --- wind measurement height ---


def test_declared_mast_height_is_converted_to_1p1m():
    mast = prepare(record(Ta=30.0, RH=60.0, Tmrt=45.0, v=3.0, wind_height=10.0))
    assert mast.v < 3.0                      # 10 m speed must be reduced
    assert mast.extra["wind_height_m"] == 10.0


def test_declared_1p1m_height_passes_through_unchanged():
    inp = prepare(record(Ta=30.0, RH=60.0, Tmrt=45.0, v=3.0, wind_height=1.1))
    assert inp.v == 3.0
    assert inp.extra["wind_height_m"] == 1.1


def test_non_positive_wind_height_raises():
    with pytest.raises(WeatherPrepError, match="wind_height"):
        prepare(record(Ta=30.0, RH=60.0, Tmrt=45.0, v=3.0, wind_height=0.0))


# --- nothing is decided silently -----------------------------------------------------------


def test_one_field_under_two_spellings_with_different_values_is_refused():
    """Otherwise the result would depend on the order of the keys."""
    with pytest.raises(WeatherPrepError, match="twice with different values"):
        prepare({**record(Ta=30.0, RH=60.0, Tmrt=45.0, v=3.0, wind_height=1.1), "wind_height_m": 10.0})
    with pytest.raises(WeatherPrepError, match="twice with different values"):
        prepare({"wind_height_m": 10.0, **record(Ta=30.0, RH=60.0, Tmrt=45.0, v=3.0, wind_height=1.1)})
    same = prepare({**record(Ta=30.0, RH=60.0, Tmrt=45.0, v=3.0, wind_height=1.1), "wind_height_m": 1.1})
    assert same.extra["wind_height_m"] == 1.1                 # the same value twice is no conflict


@pytest.mark.parametrize("field,value", [("age", 35.9), ("sex", 1.9), ("pos", 1.2), ("age", float("nan"))])
def test_whole_number_fields_are_not_cut_down_silently(field, value):
    """An age of 35.9 does not become 35, and a sex code of 1.9 does not become 1."""
    with pytest.raises(WeatherPrepError, match="whole number"):
        prepare(record(Ta=30.0, RH=60.0, Tmrt=45.0, v=1.0, **{field: value}))
    assert prepare(record(Ta=30.0, RH=60.0, Tmrt=45.0, v=1.0, age=35.0)).age == 35


def test_a_conversion_that_overflows_is_an_unusable_record_not_a_crash():
    with pytest.raises(WeatherPrepError, match="cannot be converted"):
        prepare({"Ta": 30.0, "RH": 60.0, "tg": 1e200, "v": 1.0, **GLOBE})


def test_height_conversions_state_the_profile_in_both_directions():
    """Each disclosed conversion names the roughness length of the profile (z0 = 0.01 m)."""
    for height in (10.0, 1.1, 2.0):
        inp = prepare(record(Ta=30.0, RH=60.0, Tmrt=45.0, v=2.0, wind_height=height))
        steps = [d for d in inp.disclosures if d["kind"] == "wind_height_conversion"]
        assert steps and all("z0 = 0.01 m" in d["profile"] for d in steps)
