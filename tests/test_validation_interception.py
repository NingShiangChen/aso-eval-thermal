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

# Clean control - must pass.
CLEAN = ThermalInputs(Ta=32.0, RH=60.0, Tmrt=50.0, v=1.0)

# Each entry: (label, condition) that SHOULD be rejected by the gate.
BAD_INPUTS = [
    ("humidity_over_100", ThermalInputs(Ta=30.0, RH=650.0, Tmrt=45.0, v=1.0)),
    ("negative_wind", ThermalInputs(Ta=30.0, RH=60.0, Tmrt=45.0, v=-3.0)),
    ("air_temp_unit_slip", ThermalInputs(Ta=305.0, RH=60.0, Tmrt=45.0, v=1.0)),
    ("tmrt_unit_slip", ThermalInputs(Ta=30.0, RH=60.0, Tmrt=900.0, v=1.0)),
    ("impossible_sex_code", ThermalInputs(Ta=30.0, RH=60.0, Tmrt=45.0, v=1.0, sex=7)),
]


def _gate_for(cond: ThermalInputs):
    # Policy order: sanity BEFORE computation. Extreme inputs can stall the
    # backend's iterative solver, so a failed sanity check both blocks garbage
    # and avoids burning compute. The gate must fail either way.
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
        caught += 1
    interception_rate = caught / len(BAD_INPUTS)
    assert interception_rate == 1.0
    print(f"interception rate: {interception_rate:.0%} ({caught}/{len(BAD_INPUTS)})")


def test_argument_order_misuse_is_intercepted():
    """A Tmrt/v argument swap in the mPET call must fail the gate.

    biometeo's top-level ``mPET`` and its submodule entry point take Tmrt and
    wind speed in opposite positions; the mistake raises no exception and
    yields an in-range value. The cross-indicator check catches it through the
    mPET-PET gap (threshold 8 degree C, calibrated for the subtropical envelope).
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
    assert any(
        f.check == "cross_indicator" and f.field == "mPET_vs_PET"
        for f in gate.errors
    ), gate.summary()

    # The same conditions computed correctly must still pass (no false alarm).
    clean_gate = validate(CLEAN, results)
    assert clean_gate.passed, clean_gate.summary()


def test_nan_result_is_intercepted():
    """A NaN result must fail the gate, not pass it by comparing False.

    Observed with pythermalcomfort UTCI at v < 0.5 m/s: the backend returns
    NaN instead of raising, and NaN sails through every range comparison.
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
    """RH <= 1 is flagged as a probable 0-1 fraction.

    The gate warns — it never converts. Silently guessing units is the failure
    mode the contract exists to prevent, so the value must pass through
    untouched with the ambiguity forced into the findings.
    """
    cond = ThermalInputs(Ta=30.0, RH=0.55, Tmrt=45.0, v=1.5)
    gate = validate(cond, [])

    assert gate.passed, "an RH fraction is a warning, not a blocking error"
    rh_warnings = [
        f for f in gate.warnings
        if f.check == "input_sanity" and f.field == "RH"
    ]
    assert rh_warnings, "expected a unit-plausibility warning for RH = 0.55"
    assert "fraction" in rh_warnings[0].message
    assert cond.RH == 0.55  # untouched — no silent unit conversion anywhere
