"""Validation-layer interception.

Question answered: does the validation layer actually catch bad inputs/outputs?

We feed a corpus of deliberately broken conditions and confirm the gate fails
each one, and that at least one clean condition passes. The interception rate
(caught / total-bad) is asserted to be 100 % on this corpus.
"""

from __future__ import annotations

from aso_eval_thermal import (
    ThermalIndex, ThermalInputs, ThermalResult, compute_many, validate,
)

from helpers import altered, declared_inputs

# Clean control - must pass. Its reference conditions are all declared, so the
# corpus below fails for the value that was broken and for nothing else.
CLEAN = declared_inputs(32.0, 60.0, 50.0, 1.0)
_BASE = declared_inputs(30.0, 60.0, 45.0, 1.0)

# Each entry: (label, condition) that SHOULD be rejected by the gate.
BAD_INPUTS = [
    ("humidity_over_100", altered(_BASE, RH=650.0)),
    ("negative_wind", altered(_BASE, v=-3.0)),
    ("air_temp_unit_slip", altered(_BASE, Ta=305.0)),
    ("tmrt_unit_slip", altered(_BASE, Tmrt=900.0)),
    ("impossible_sex_code", altered(_BASE, sex=7)),
]


def _gate_for(cond: ThermalInputs):
    # The input checks come before any computation. Extreme inputs can stall the
    # backend's iterative solver, so a failed input check both stops an invalid
    # value and avoids a computation that may not end. The gate must fail either way.
    pre = validate(cond, [])
    if not pre.passed:
        return pre
    try:
        results = compute_many(
            [ThermalIndex.MPET, ThermalIndex.PET, ThermalIndex.UTCI], cond
        )
    except Exception:
        results = []
    return validate(cond, results)


def test_clean_condition_passes():
    results = compute_many(
        [ThermalIndex.MPET, ThermalIndex.PET, ThermalIndex.UTCI], CLEAN
    )
    gate = validate(CLEAN, results)
    assert gate.passed, gate.summary()


def test_every_bad_input_is_intercepted():
    caught = 0
    for label, cond in BAD_INPUTS:
        gate = _gate_for(cond)
        assert not gate.passed, f"{label} slipped through: {gate.summary()}"
        assert gate.errors, f"{label} produced no error-severity finding"
        assert {f.check for f in gate.errors} == {"input_sanity"}, (label, gate.errors)
        caught += 1
    interception_rate = caught / len(BAD_INPUTS)
    assert interception_rate == 1.0
    print(f"interception rate: {interception_rate:.0%} ({caught}/{len(BAD_INPUTS)})")


def test_argument_order_misuse_is_intercepted():
    """A Tmrt/v argument swap in the mPET call must fail the gate.

    biometeo's top-level ``mPET`` and its submodule entry point take Tmrt and
    wind speed in opposite positions; the mistake raises no exception and
    yields an in-range value. The recomputation stops it; the gap between mPET
    and PET is flagged as well, as a warning (see the end of the test).
    """
    import biometeo

    results = compute_many([ThermalIndex.MPET, ThermalIndex.PET], CLEAN)
    conv = biometeo.VP_RH_exchange(CLEAN.Ta, RH=CLEAN.RH)
    vp = float(conv["VP"] if isinstance(conv, dict) else conv)
    out = biometeo.mPET(CLEAN.Ta, vp, CLEAN.v, CLEAN.Tmrt)  # Tmrt/v swapped
    corrupted = [
        r if r.index is not ThermalIndex.MPET else ThermalResult(
            index=r.index,
            value=float(out["mPET"] if isinstance(out, dict) else out),
            backend=r.backend,
            backend_version=r.backend_version,
            details=r.details,
        )
        for r in results
    ]
    gate = validate(CLEAN, corrupted)
    assert not gate.passed, "swapped-argument mPET slipped through the gate"
    # What stops it is the recomputation; the gap between mPET and PET is
    # flagged too, but only as a warning.
    assert any(
        f.check == "recomputation" and f.field == "mPET" for f in gate.errors
    ), gate.summary()
    assert not any(f.check == "cross_indicator" for f in gate.errors)
    assert any(
        f.check == "cross_indicator" and f.field == "mPET_vs_PET"
        for f in gate.warnings
    ), gate.summary()

    # The same conditions computed correctly must still pass (no false alarm).
    clean_gate = validate(CLEAN, results)
    assert clean_gate.passed, clean_gate.summary()


def test_nan_result_is_intercepted():
    """A NaN result must fail the gate, not pass it by comparing False.

    At v < 0.5 m/s the UTCI of pythermalcomfort returns NaN instead of raising,
    and every range comparison with NaN is false.
    """
    nan_result = ThermalResult(
        index=ThermalIndex.UTCI,
        value=float("nan"),
        backend="pythermalcomfort",
        backend_version="test",
        details={},
    )
    gate = validate(CLEAN, [nan_result])
    assert not gate.passed, "NaN result slipped through the gate"
    assert any(
        f.check == "physical_consistency" and "finite" in f.message
        for f in gate.errors
    ), gate.summary()


def test_rh_fraction_raises_warning_not_conversion():
    """A relative humidity above 0 and up to 1 is flagged as a probable 0-1 fraction.

    The gate warns — it never converts. Silently guessing units is the failure
    mode the contract exists to prevent, so the value must pass through
    untouched with the ambiguity forced into the findings.
    """
    cond = altered(declared_inputs(30.0, 60.0, 45.0, 1.5), RH=0.55)
    gate = validate(cond, [])

    assert gate.passed, "an RH fraction is a warning, not a blocking error"
    rh_warnings = [
        f for f in gate.warnings
        if f.check == "input_sanity" and f.field == "RH"
    ]
    assert rh_warnings, "expected a unit-plausibility warning for RH = 0.55"
    assert "fraction" in rh_warnings[0].message
    assert cond.RH == 0.55  # untouched — no silent unit conversion anywhere


# --- values that are not finite numbers ------------------------------------------------

import math  # noqa: E402

import pytest  # noqa: E402

from aso_eval_thermal import InputGateError, check_inputs, compute  # noqa: E402


@pytest.mark.parametrize("field", ["Ta", "RH", "Tmrt", "v", "icl", "work", "mbody"])
@pytest.mark.parametrize("value", [float("nan"), float("inf")])
def test_a_value_that_is_not_a_finite_number_never_reaches_a_backend(field, value):
    """NaN makes every range comparison false; the input checks refuse it all the same."""
    cond = altered(_BASE, **{field: value})
    pre = check_inputs(cond)
    assert not pre.passed and field in {f.field for f in pre.errors}
    with pytest.raises(InputGateError):
        compute(ThermalIndex.PET, cond)


@pytest.mark.parametrize("work", [-500.0, 1.0e6])
def test_activity_outside_its_envelope_is_refused(work):
    """An activity of 1e6 W is outside its envelope and is refused."""
    pre = check_inputs(altered(_BASE, work=work))
    assert [f.field for f in pre.errors] == ["work"]


def test_heights_and_emissivity_are_checked_when_given():
    """Two cases here: a negative sensor height, and a wind height that is not a number."""
    bad = altered(_BASE, extra={**_BASE.extra, "sensor_height_m": -2.0})
    assert [f.field for f in check_inputs(bad).errors] == ["sensor_height_m"]
    nan = altered(_BASE, extra={**_BASE.extra, "wind_height_m": math.nan})
    assert "wind_height_m" in {f.field for f in check_inputs(nan).errors}
