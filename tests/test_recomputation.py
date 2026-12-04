"""The recomputation check and the warning level of the mPET-PET gap
(contract clauses C-13, C-14).

The mPET-PET gap alone does not catch a backend called with arguments in the
wrong places: it misses the cases where the wrong value happens to land near
PET. The recomputation check compares each value with what the named
backend returns for the prepared inputs, so it does not depend on a gap.
"""

from __future__ import annotations

import csv
from dataclasses import replace
from pathlib import Path

import biometeo
import pytest

from aso_eval_thermal import ThermalIndex, ThermalResult, compute_many, validate
from aso_eval_thermal.validation import check_recomputation, cross_indicator
from aso_eval_thermal.validation.cross_indicator import (
    MPET_PET_GAP_WARNING, check_cross_indicator,
)

from helpers import altered, declared_inputs

MATRIX = Path(__file__).resolve().parents[1] / "data" / "validation" / "conditions_matrix.csv"


def _swapped_mpet(inp) -> float:
    """mPET from biometeo's top-level entry with v and Tmrt in each other's place."""
    vp = float(biometeo.VP_RH_exchange(Ta=inp.Ta, RH=inp.RH)["VP"])
    return float(biometeo.mPET(inp.Ta, vp, inp.v, inp.Tmrt, icl=inp.icl, work=inp.work,
                               ht=inp.ht, mbody=inp.mbody, age=inp.age, sex=inp.sex,
                               pos=inp.pos, clo_auto=False)["mPET"])


def _with_swapped_mpet(inp, results):
    return [r if r.index is not ThermalIndex.MPET else replace(r, value=_swapped_mpet(inp))
            for r in results]


def _recompute_errors(gate):
    return [f for f in gate.errors if f.check == "recomputation"]


# --- recomputation ----------------------------------------------------------------

def test_values_from_compute_are_reproduced_exactly():
    inp = declared_inputs(34.0, 65.0, 55.0, 1.2)
    results = compute_many([ThermalIndex.MPET, ThermalIndex.PET, ThermalIndex.UTCI], inp)
    assert check_recomputation(inp, results) == []
    assert validate(inp, results).passed


def test_swapped_arguments_are_caught_even_when_the_gap_looks_fine():
    """A case the gap check cannot see: the swapped mPET lands next to PET."""
    inp = declared_inputs(38.0, 70.0, 38.0, 0.5)
    results = compute_many([ThermalIndex.MPET, ThermalIndex.PET], inp)
    corrupted = _with_swapped_mpet(inp, results)
    gap = abs(corrupted[0].value - corrupted[1].value)
    assert gap < MPET_PET_GAP_WARNING                        # far inside the tolerance
    assert check_cross_indicator(corrupted) == []            # the gap check passes it

    gate = validate(inp, corrupted)
    assert not gate.passed
    (finding,) = _recompute_errors(gate)
    assert finding.field == "mPET" and "wrong places" in finding.message


def test_swapped_values_on_a_sample_of_the_matrix_are_caught_by_recomputation():
    """Every 12th row of the 180-row matrix (15 rows)."""
    with MATRIX.open() as fh:
        rows = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(fh)]
    assert len(rows) == 180
    sample = rows[::12]
    missed_by_gap = 0
    for row in sample:
        inp = declared_inputs(row["ta"], row["rh"], row["tmrt"], row["v"])
        results = compute_many([ThermalIndex.MPET, ThermalIndex.PET], inp)
        corrupted = _with_swapped_mpet(inp, results)
        if not check_cross_indicator(corrupted):           # the gap check says nothing
            missed_by_gap += 1
        assert check_recomputation(inp, corrupted[:1]), row    # the tampered value is caught
        assert check_recomputation(inp, results) == []         # the legal ones are not
    assert missed_by_gap > 0                                   # the gap check does miss some


def test_a_value_altered_by_hand_is_caught():
    inp = declared_inputs(34.0, 65.0, 55.0, 1.2)
    (pet,) = compute_many([ThermalIndex.PET], inp)
    gate = validate(inp, [replace(pet, value=pet.value + 0.01)])
    assert [f.field for f in _recompute_errors(gate)] == ["PET"]


def test_a_result_naming_another_version_cannot_be_verified():
    inp = declared_inputs(34.0, 65.0, 55.0, 1.2)
    (pet,) = compute_many([ThermalIndex.PET], inp)
    (finding,) = check_recomputation(inp, [replace(pet, backend_version="0.2.9")])
    assert finding.severity == "error" and "is installed" in finding.message


def test_a_result_naming_an_unknown_backend_cannot_be_verified():
    inp = declared_inputs(34.0, 65.0, 55.0, 1.2)
    by_hand = ThermalResult(index=ThermalIndex.PET, value=40.0, backend="spreadsheet",
                            backend_version="1", details={})
    (finding,) = check_recomputation(inp, [by_hand])
    assert finding.severity == "error" and "not registered" in finding.message


def test_recomputation_uses_the_backend_the_result_names():
    inp = declared_inputs(34.0, 65.0, 55.0, 1.2)
    for name in ("biometeo", "pythermalcomfort"):
        results = compute_many([ThermalIndex.PET, ThermalIndex.UTCI], inp, prefer=name)
        assert check_recomputation(inp, results) == []


def test_no_backend_is_called_for_inputs_that_failed_their_checks(monkeypatch):
    inp = altered(declared_inputs(30.0, 60.0, 45.0, 1.0), RH=650.0)
    fake = ThermalResult(index=ThermalIndex.PET, value=40.0, backend="biometeo",
                         backend_version="x", details={})

    def fail(*args, **kwargs):
        raise AssertionError("recomputation ran on inputs that failed their checks")
    monkeypatch.setattr("aso_eval_thermal.validation.check_recomputation", fail)
    gate = validate(inp, [fake])
    assert not gate.passed and _recompute_errors(gate) == []


# --- the comparisons between indices warn; they do not block -----------------------

def test_the_warning_level_is_8():
    assert MPET_PET_GAP_WARNING == 8.0
    assert not hasattr(cross_indicator, "MPET_PET_GAP_ERROR")    # there is no blocking level


def _pair(mpet: float, pet: float) -> list[ThermalResult]:
    return [ThermalResult(index=i, value=v, backend="biometeo", backend_version="t", details={})
            for i, v in ((ThermalIndex.MPET, mpet), (ThermalIndex.PET, pet))]


@pytest.mark.parametrize("gap,expected", [(7.9, None), (8.1, "warning"), (20.0, "warning")])
def test_a_gap_between_mpet_and_pet_only_warns(gap, expected):
    findings = [f for f in check_cross_indicator(_pair(40.0 + gap, 40.0)) if f.field == "mPET_vs_PET"]
    assert [f.severity for f in findings] == ([] if expected is None else [expected])


def test_a_wide_spread_between_indices_only_warns():
    results = _pair(40.0, 40.0) + [ThermalResult(index=ThermalIndex.UTCI, value=10.0,
                                                 backend="biometeo", backend_version="t", details={})]
    (finding,) = [f for f in check_cross_indicator(results) if f.field == "spread"]
    assert finding.severity == "warning"


def test_a_gap_above_the_level_does_not_block_values_the_backend_computed(monkeypatch):
    """With the level lowered to zero every pair is flagged — and still passes the gate."""
    monkeypatch.setattr(cross_indicator, "MPET_PET_GAP_WARNING", 0.0)
    inp = declared_inputs(34.0, 65.0, 55.0, 1.2)
    results = compute_many([ThermalIndex.MPET, ThermalIndex.PET], inp)
    gate = validate(inp, results)
    assert gate.passed
    assert [f.field for f in gate.warnings if f.check == "cross_indicator"] == ["mPET_vs_PET"]
