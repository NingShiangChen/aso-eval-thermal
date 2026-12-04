"""Each index gets the wind in its own frame (clauses C-1 to C-4).

PET and mPET are computed from the wind at 1.1 m, UTCI from the wind at 10 m.
These tests pin the
behaviour from both directions — a missing conversion and a doubled
conversion each give a number these tests would catch.
"""

from __future__ import annotations

import biometeo
import pytest

from aso_eval_thermal import (
    ThermalIndex, ThermalInputs, build_report, compute, compute_many, get_backend,
    prepare, validate,
)
from aso_eval_thermal.config import VALIDATOR_ENV
from aso_eval_thermal.weather.globe import tmrt_from_globe
from aso_eval_thermal.wind import (
    KEY_HEIGHT, KEY_REPLACED, KEY_SPEED, UTCI_WIND_LOWER_LIMIT, WindFrameError,
)

BASE = {"ta": 30.0, "rh": 60.0, "tmrt": 50.0, "tmrt_source": "measured", "sensor_height": 1.1}
DOWN_FROM_10 = float(biometeo.v1m_cal(1.0, 10.0))     # 10 m -> 1.1 m factor of the backend


def _backend_utci(v: float, ta=30.0, rh=60.0, tmrt=50.0) -> float:
    vp = float(biometeo.VP_RH_exchange(ta, RH=rh)["VP"])
    return float(biometeo.UTCI(Ta=ta, VP=vp, Tmrt=tmrt, v=v))


def _backend_pet(v: float, inp: ThermalInputs) -> float:
    vp = float(biometeo.VP_RH_exchange(inp.Ta, RH=inp.RH)["VP"])
    return float(biometeo.PET(Ta=inp.Ta, VP=vp, Tmrt=inp.Tmrt, v=v, icl=inp.icl, work=inp.work,
                              ht=inp.ht, mbody=inp.mbody, age=inp.age, sex=inp.sex, pos=inp.pos)["PET_v"])


# --- wind declared at 10 m ---------------------------------------------------

def test_wind_declared_at_10m_reaches_utci_unchanged():
    inp = prepare(dict(BASE, v=3.0, wind_height=10.0))
    assert inp.v10 == 3.0                                  # not converted at all
    utci = compute(ThermalIndex.UTCI, inp)
    assert utci.details[KEY_SPEED] == 3.0 and utci.details[KEY_HEIGHT] == 10.0
    assert utci.value == _backend_utci(3.0)


def test_wind_declared_at_10m_is_lowered_for_pet_and_mpet_only():
    inp = prepare(dict(BASE, v=3.0, wind_height=10.0))
    lowered = float(biometeo.v1m_cal(3.0, 10.0))
    assert inp.v == lowered
    for index in (ThermalIndex.PET, ThermalIndex.MPET):
        res = compute(index, inp)
        assert res.details[KEY_SPEED] == lowered and res.details[KEY_HEIGHT] == 1.1
    assert compute(ThermalIndex.PET, inp).value == _backend_pet(lowered, inp)


def test_utci_does_not_get_the_lowered_wind():
    """UTCI does not get a 10 m wind that was lowered to 1.1 m."""
    inp = prepare(dict(BASE, v=3.0, wind_height=10.0))
    lowered = _backend_utci(float(biometeo.v1m_cal(3.0, 10.0)))
    assert compute(ThermalIndex.UTCI, inp).value != pytest.approx(lowered, abs=0.1)


# --- wind declared at 1.1 m --------------------------------------------------

def test_wind_declared_at_1p1m_is_raised_once_for_utci():
    inp = prepare(dict(BASE, v=2.0, wind_height=1.1))
    assert inp.v == 2.0                                    # PET, mPET: unchanged
    expected_v10 = 2.0 / DOWN_FROM_10
    assert inp.v10 == expected_v10
    utci = compute(ThermalIndex.UTCI, inp)
    assert utci.details[KEY_SPEED] == expected_v10 and utci.details[KEY_HEIGHT] == 10.0
    assert utci.value == _backend_utci(expected_v10)
    # Neither "not converted" nor "converted twice":
    assert utci.value != pytest.approx(_backend_utci(2.0), abs=0.05)
    assert utci.value != pytest.approx(_backend_utci(expected_v10 / DOWN_FROM_10), abs=0.05)


def test_round_trip_is_consistent_between_the_two_declarations():
    """The same air flow declared at either height gives the same pair of winds."""
    at_1p1 = prepare(dict(BASE, v=2.0, wind_height=1.1))
    at_10 = prepare(dict(BASE, v=at_1p1.v10, wind_height=10.0))
    assert at_10.v == pytest.approx(2.0, rel=1e-12)
    assert at_10.v10 == at_1p1.v10


def test_wind_declared_at_another_height_uses_the_same_profile():
    inp = prepare(dict(BASE, v=2.0, wind_height=2.0))
    at_1p1 = float(biometeo.v1m_cal(2.0, 2.0))
    assert inp.v == at_1p1
    assert inp.v10 == at_1p1 / DOWN_FROM_10
    assert at_1p1 < 2.0 < inp.v10


# --- globe conversion ---------------------------------------------------------

@pytest.mark.parametrize("height", [1.1, 10.0])
def test_globe_conversion_uses_the_1p1m_wind_never_the_10m_wind(height):
    """The globe is at 1.1 m in this record, so the wind at its height is the wind at 1.1 m."""
    record = {"ta": 30.0, "rh": 60.0, "tg": 38.0, "v": 2.0, "wind_height": height,
              "sensor_height": 1.1,
              "tmrt_source": "globe", "globe_diameter": 0.05, "globe_emissivity": 0.95}
    inp = prepare(record)
    with_1p1 = tmrt_from_globe(38.0, 30.0, inp.v, diameter_m=0.05, emissivity=0.95).tmrt
    with_10 = tmrt_from_globe(38.0, 30.0, inp.v10, diameter_m=0.05, emissivity=0.95).tmrt
    assert inp.Tmrt == with_1p1
    assert inp.Tmrt != pytest.approx(with_10, abs=0.1)


# --- lower limit of UTCI -----------------------------------------------------

@pytest.mark.parametrize("v", [0.0, 0.3])
def test_10m_wind_below_the_limit_is_replaced_and_disclosed(v):
    inp = prepare(dict(BASE, v=v, wind_height=1.1))
    assert inp.v10 < UTCI_WIND_LOWER_LIMIT
    results = compute_many([ThermalIndex.PET, ThermalIndex.UTCI], inp)
    pet, utci = results
    assert utci.details[KEY_SPEED] == UTCI_WIND_LOWER_LIMIT
    assert utci.details[KEY_REPLACED] == inp.v10
    assert utci.value == _backend_utci(UTCI_WIND_LOWER_LIMIT)
    assert pet.details[KEY_SPEED] == v and KEY_REPLACED not in pet.details   # PET keeps the reading

    gate = validate(inp, results)
    assert gate.passed
    assert [f.check for f in gate.warnings if f.field == "v10"] == ["applicability"]

    report = build_report(inp, results, gate, rationale="test")
    disclosed = [d for d in report["disclosures"] if d["kind"] == "wind_lower_limit_replacement"]
    assert len(disclosed) == 1
    assert disclosed[0]["original_ms"] == inp.v10 and disclosed[0]["used_ms"] == UTCI_WIND_LOWER_LIMIT
    assert disclosed[0]["reason"]
    by_index = {r["index"]: r for r in report["results"]}
    assert by_index["UTCI"]["wind"] == {"speed_ms": 0.5, "height_m": 10.0, "replaced_from_ms": inp.v10}


def test_wind_at_the_limit_is_not_replaced():
    inp = prepare(dict(BASE, v=0.5, wind_height=10.0))
    utci = compute(ThermalIndex.UTCI, inp)
    assert KEY_REPLACED not in utci.details
    assert validate(inp, [utci]).warnings == [] or all(
        f.check != "applicability" for f in validate(inp, [utci]).warnings)


def test_both_backends_receive_the_same_replaced_wind():
    inp = prepare(dict(BASE, v=0.3, wind_height=1.1))
    for name in ("biometeo", "pythermalcomfort"):
        res = compute(ThermalIndex.UTCI, inp, prefer=name)
        assert res.details[KEY_SPEED] == UTCI_WIND_LOWER_LIMIT
        assert res.details[KEY_REPLACED] == inp.v10


def test_with_the_validator_off_the_low_wind_is_not_replaced(monkeypatch):
    """Off: the value reaches the backend as it is, and the pinned backend refuses it."""
    monkeypatch.setenv(VALIDATOR_ENV, "off")
    inp = prepare(dict(BASE, v=0.3, wind_height=1.1))
    with pytest.raises(Exception) as excinfo:
        compute(ThermalIndex.UTCI, inp, prefer="biometeo")
    assert not isinstance(excinfo.value, WindFrameError)


# --- reporting ----------------------------------------------------------------

def test_report_states_the_wind_each_index_was_computed_from():
    inp = prepare(dict(BASE, v=3.0, wind_height=10.0))
    results = compute_many([ThermalIndex.MPET, ThermalIndex.PET, ThermalIndex.UTCI], inp)
    report = build_report(inp, results, validate(inp, results), rationale="test")
    winds = {r["index"]: r["wind"] for r in report["results"]}
    assert winds["UTCI"] == {"speed_ms": 3.0, "height_m": 10.0}
    assert winds["PET"] == winds["mPET"] == {"speed_ms": inp.v, "height_m": 1.1}
    assert report["inputs"]["wind"]["measured_ms"] == 3.0
    assert report["inputs"]["wind"]["measured_height_m"] == 10.0


@pytest.mark.parametrize("height,target,count", [(10.0, 1.1, 1), (1.1, 10.0, 1), (2.0, None, 2)])
def test_every_height_conversion_is_disclosed(height, target, count):
    inp = prepare(dict(BASE, v=2.0, wind_height=height))
    steps = [d for d in inp.disclosures if d["kind"] == "wind_height_conversion"]
    assert len(steps) == count
    if target is not None:
        assert steps[0]["to_height_m"] == target and steps[0]["method"].startswith("biometeo.v1m_cal")


# --- inputs built by hand -----------------------------------------------------

def test_utci_refuses_inputs_without_a_10m_wind():
    """Adapter level: a backend never falls back to the 1.1 m wind for UTCI."""
    by_hand = ThermalInputs(Ta=30.0, RH=60.0, Tmrt=50.0, v=2.0)
    for name in ("biometeo", "pythermalcomfort"):
        backend = get_backend(ThermalIndex.UTCI, prefer=name)
        with pytest.raises(WindFrameError):
            backend.compute(ThermalIndex.UTCI, by_hand)
        assert backend.compute(ThermalIndex.PET, by_hand).details[KEY_SPEED] == 2.0
