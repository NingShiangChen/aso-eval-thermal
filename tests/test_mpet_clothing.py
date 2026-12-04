"""mPET is computed with the clothing given for the person (contract clause C-22; MR-1.9).

The pinned backend's ``mPET`` has a switch, ``clo_auto``, that is on by
default. With it on, the model sets the clothing from the air temperature and
a clothing value passed to the call has no effect. The framework always calls
with the switch off, so that the clothing stated for the person is the one the
value is computed with, and the call on record shows both arguments.
"""

from __future__ import annotations

import biometeo
import pytest

from aso_eval_thermal import ThermalIndex, build_report, compute, prepare, validate

BASE = {"ta": 30.0, "rh": 50.0, "tmrt": 50.0, "tmrt_source": "measured", "v": 1.0,
        "wind_height": 1.1, "sensor_height": 1.1,
        "work": 80, "ht": 1.75, "mbody": 75, "age": 35, "sex": 1, "pos": 1}
PERSON = dict(work=80, ht=1.75, mbody=75, age=35, sex=1, pos=1)


def _direct(icl: float, **switch) -> dict:
    vp = float(biometeo.VP_RH_exchange(30.0, RH=50.0)["VP"])
    return biometeo.mPET(30.0, vp, 50.0, 1.0, icl=icl, **PERSON, **switch)


@pytest.mark.parametrize("icl", [0.5, 0.9, 1.5])
def test_mpet_is_computed_with_the_stated_clothing(icl):
    inp = prepare(dict(BASE, icl=icl))
    result = compute(ThermalIndex.MPET, inp)
    assert result.call["function"] == "biometeo.mPET"
    assert result.call["arguments"]["icl"] == icl
    assert result.call["arguments"]["clo_auto"] is False
    assert result.value == float(_direct(icl, clo_auto=False)["mPET"])

    report = build_report(inp, [result], validate(inp, [result]), rationale="test")
    assert report["inputs"]["icl"] == icl
    assert report["inputs"]["personal_parameter_status"]["icl"] == "declared"
    assert report["results"][0]["backend_call"]["arguments"]["clo_auto"] is False


def test_the_value_changes_with_the_stated_clothing():
    values = [compute(ThermalIndex.MPET, prepare(dict(BASE, icl=icl))).value for icl in (0.5, 0.9, 1.5)]
    assert values[0] < values[1] < values[2]


def test_what_the_backend_does_by_default():
    """Why the switch is passed: left out, the clothing passed to the call is
    ignored and the model's own value is used."""
    by_default = [_direct(icl) for icl in (0.5, 0.9, 1.5)]
    assert len({float(out["mPET"]) for out in by_default}) == 1          # same value for every clothing
    assert all(float(out["icl"]) != icl for out, icl in zip(by_default, (0.5, 0.9, 1.5)))
    stated = _direct(0.9, clo_auto=False)
    assert float(stated["icl"]) == 0.9
    assert float(stated["mPET"]) != float(by_default[1]["mPET"])
