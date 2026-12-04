"""The provenance chain of a report (contract clause C-17).

The chain starts at the globe reading and names the convection regime of the
conversion. It makes every number rebuildable from the artifact alone.
"""

from __future__ import annotations

import copy

import biometeo
import pytest

from aso_eval_thermal import (
    ThermalIndex, build_failure_report, build_report, compute_many, prepare, validate,
)
from aso_eval_thermal.validate_report import validate_report
from aso_eval_thermal.weather.globe import tmrt_from_globe

from helpers import GLOBE, altered, record

READING = {"ta": 33.54, "rh": 49.58, "tg": 40.353, "v": 2.13}
INDICES = [ThermalIndex.MPET, ThermalIndex.PET, ThermalIndex.UTCI]


def _report(rec: dict) -> dict:
    inputs = prepare(rec)
    results = compute_many(INDICES, inputs)
    return build_report(inputs, results, validate(inputs, results), rationale="test")


def _steps(report: dict) -> list[str]:
    return [link["step"] for link in report["provenance_chain"]]


def _link(report: dict, step: str) -> dict:
    return next(link for link in report["provenance_chain"] if link["step"] == step)


def test_globe_route_chain_runs_from_the_reading_to_the_indices():
    report = _report({**READING, **GLOBE})
    assert _steps(report) == ["globe_reading", "instrument", "globe_to_tmrt", "tmrt",
                              "index", "index", "index"]
    assert validate_report(report).accepted


def test_tmrt_can_be_rebuilt_from_the_chain_alone():
    report = _report({**READING, **GLOBE})
    reading, instrument = _link(report, "globe_reading"), _link(report, "instrument")
    rebuilt = tmrt_from_globe(
        reading["tg_C"], reading["ta_C"], reading["air_speed_at_globe_ms"],
        diameter_m=instrument["globe_diameter_m"]["value"],
        emissivity=instrument["globe_emissivity"]["value"],
    )
    assert rebuilt.tmrt == _link(report, "tmrt")["value_C"] == report["inputs"]["Tmrt"]
    assert rebuilt.method == "ISO7726-" + _link(report, "globe_to_tmrt")["convection"]


@pytest.mark.parametrize("v,regime", [(0.0, "natural"), (2.13, "forced")])
def test_the_convection_regime_is_written_down(v, regime):
    report = _report({**READING, "v": v, **GLOBE})
    conversion = _link(report, "globe_to_tmrt")
    assert conversion["convection"] == regime
    assert conversion["equation"] == "ISO 7726 globe equation"
    assert conversion["implementation_version"] == report["framework_version"]


def test_instrument_link_carries_values_with_status():
    report = _report({**READING, **{k: v for k, v in GLOBE.items() if k != "globe_emissivity"},
                      "assume_defaults": ["globe_emissivity"]})
    instrument = _link(report, "instrument")
    assert instrument["globe_diameter_m"] == {"value": 0.05, "status": "declared"}
    assert instrument["globe_emissivity"] == {"value": 0.95, "status": "assumed_default"}
    assert instrument["sensor_height_m"]["value"] == 1.1


def test_index_links_carry_backend_version_and_wind():
    report = _report({**READING, **GLOBE})
    links = [link for link in report["provenance_chain"] if link["step"] == "index"]
    assert [link["index"] for link in links] == ["mPET", "PET", "UTCI"]
    for link in links:
        assert link["backend"] == "biometeo" and link["backend_version"]
        assert link["wind"]["height_m"] == (10.0 if link["index"] == "UTCI" else 1.1)


def test_globe_conversion_in_the_chain_uses_the_wind_at_the_globe():
    """Wind declared at 10 m, globe at 1.1 m: the chain shows the 1.1 m value, not
    the mast value, and says that it is an estimate."""
    report = _report({**READING, **GLOBE, "wind_height": 10.0})
    lowered = float(biometeo.v1m_cal(READING["v"], 10.0))
    reading = _link(report, "globe_reading")
    assert reading["air_speed_at_globe_ms"] == lowered
    assert reading["air_speed_height_m"] == 1.1
    assert reading["air_speed_basis"] == "estimated_from_another_height"
    conversions = [d for d in report["disclosures"] if d["kind"] == "wind_height_conversion"]
    assert [(d["from_height_m"], d["to_height_m"], d["used_for"]) for d in conversions] == [
        (10.0, 1.1, "PET and mPET"), (10.0, 1.1, "the globe conversion")]
    assert [d.get("estimate", False) for d in conversions] == [False, True]
    assert validate_report(report).accepted


# --- the air speed of the globe conversion is the one at the globe (C-3) -----------

@pytest.mark.parametrize("height", [0.8, 1.1, 1.5])
def test_anemometer_at_the_height_of_the_globe_the_reading_is_used_as_measured(height):
    rec = {**READING, **GLOBE, "wind_height": height, "sensor_height": height}
    inputs = prepare(rec)
    reading = _link(_report(rec), "globe_reading")
    assert reading["air_speed_at_globe_ms"] == READING["v"]
    assert reading["air_speed_height_m"] == height
    assert reading["air_speed_basis"] == "measured_at_globe_height"
    assert not [d for d in inputs.disclosures if d.get("used_for") == "the globe conversion"]
    expected = tmrt_from_globe(tg=READING["tg"], ta=READING["ta"], v=READING["v"],
                               diameter_m=GLOBE["globe_diameter"],
                               emissivity=GLOBE["globe_emissivity"])
    assert inputs.Tmrt == expected.tmrt


@pytest.mark.parametrize("wind_height,globe_height", [(1.1, 0.8), (1.1, 1.5), (10.0, 0.8), (2.0, 1.5)])
def test_anemometer_elsewhere_the_wind_is_brought_to_the_globe_and_marked_as_estimate(
        wind_height, globe_height):
    rec = {**READING, **GLOBE, "wind_height": wind_height, "sensor_height": globe_height}
    inputs = prepare(rec)
    report = _report(rec)
    at_1p1 = float(biometeo.v1m_cal(READING["v"], wind_height)) if wind_height != 1.1 else READING["v"]
    at_globe = at_1p1 / float(biometeo.v1m_cal(1.0, globe_height))
    reading = _link(report, "globe_reading")
    assert reading["air_speed_at_globe_ms"] == pytest.approx(at_globe, rel=1e-12)
    assert reading["air_speed_height_m"] == globe_height
    assert reading["air_speed_basis"] == "estimated_from_another_height"
    (step,) = [d for d in report["disclosures"] if d.get("used_for") == "the globe conversion"]
    assert step["estimate"] is True and "ln(z / z0)" in step["profile"]
    assert (step["from_height_m"], step["to_height_m"]) == (wind_height, globe_height)
    assert (step["from_ms"], step["to_ms"]) == (READING["v"], reading["air_speed_at_globe_ms"])
    # PET and mPET keep the 1.1 m wind; the 10 m wind of UTCI is never the globe's.
    assert inputs.v == pytest.approx(at_1p1, rel=1e-12)
    if wind_height != 10.0:
        assert reading["air_speed_at_globe_ms"] != inputs.v10
    assert validate_report(report).accepted


def test_a_lower_globe_gets_less_wind_and_a_lower_tmrt_than_the_1p1m_frame_would_give():
    """The size of what the rule changes, on one reading (anemometer at 1.1 m)."""
    at_1p1 = prepare({**READING, **GLOBE}).Tmrt
    lower = prepare({**READING, **GLOBE, "sensor_height": 0.8}).Tmrt
    higher = prepare({**READING, **GLOBE, "sensor_height": 1.5}).Tmrt
    assert lower < at_1p1 < higher


def test_a_globe_at_or_below_the_roughness_length_of_the_profile_is_refused():
    from aso_eval_thermal.weather.prep import WeatherPrepError
    for height in (0.01, 0.005):
        with pytest.raises(WeatherPrepError, match="cannot be brought to a globe"):
            prepare({**READING, **GLOBE, "sensor_height": height})


def test_a_chain_that_does_not_say_where_the_air_speed_comes_from_is_rejected():
    report = _report({**READING, **GLOBE, "sensor_height": 0.8})
    for key in ("air_speed_height_m", "air_speed_basis"):
        broken = copy.deepcopy(report)
        del _link(broken, "globe_reading")[key]
        verdict = validate_report(broken)
        assert not verdict.accepted
        assert {r["check"] for r in verdict.reasons} == {"provenance_chain"}


def test_with_the_validator_off_and_no_sensor_height_the_1p1m_value_is_used(monkeypatch):
    from aso_eval_thermal.config import VALIDATOR_ENV
    monkeypatch.setenv(VALIDATOR_ENV, "off")
    inputs = prepare({**READING, "tmrt_source": "globe", "wind_height": 10.0})
    globe = inputs.provenance["globe"]
    assert globe["air_speed_at_globe_ms"] == inputs.v
    assert globe["air_speed_basis"] == "frame_1p1m_globe_height_not_declared"


def test_measured_tmrt_chain_starts_at_tmrt_and_says_so():
    report = _report(record(ta=30.0, rh=60.0, tmrt=50.0, v=1.0))
    assert _steps(report) == ["instrument", "tmrt", "index", "index", "index"]
    assert _link(report, "tmrt") == {"step": "tmrt", "value_C": 50.0, "source": "measured"}
    assert validate_report(report).accepted


def test_failure_report_has_a_chain_without_index_links():
    inputs = altered(prepare({**READING, **GLOBE}), RH=650.0)
    gate = validate(inputs, [])
    report = build_failure_report(inputs, gate, rationale="test")
    assert _steps(report) == ["globe_reading", "instrument", "globe_to_tmrt", "tmrt"]
    assert validate_report(report).accepted


@pytest.mark.parametrize("step", ["globe_reading", "globe_to_tmrt", "tmrt", "instrument"])
def test_a_chain_with_a_missing_link_is_rejected(step):
    report = _report({**READING, **GLOBE})
    broken = copy.deepcopy(report)
    broken["provenance_chain"] = [l for l in broken["provenance_chain"] if l["step"] != step]
    verdict = validate_report(broken)
    assert not verdict.accepted
    assert {r["check"] for r in verdict.reasons} == {"provenance_chain"}


def test_a_chain_that_does_not_cover_every_result_is_rejected():
    report = _report({**READING, **GLOBE})
    broken = copy.deepcopy(report)
    broken["provenance_chain"] = [l for l in broken["provenance_chain"] if l.get("index") != "UTCI"]
    verdict = validate_report(broken)
    assert not verdict.accepted and {r["check"] for r in verdict.reasons} == {"provenance_chain"}


def test_a_conversion_link_without_its_regime_is_rejected():
    report = _report({**READING, **GLOBE})
    broken = copy.deepcopy(report)
    del _link(broken, "globe_to_tmrt")["convection"]
    del _link(broken, "instrument")["globe_diameter_m"]
    verdict = validate_report(broken)
    assert not verdict.accepted
    assert [r["check"] for r in verdict.reasons] == ["provenance_chain", "provenance_chain"]


def test_report_without_a_chain_is_rejected():
    report = _report({**READING, **GLOBE})
    del report["provenance_chain"]
    verdict = validate_report(report)
    assert not verdict.accepted and {r["check"] for r in verdict.reasons} == {"provenance_chain"}
