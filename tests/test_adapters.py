"""Adapter-level tests: support sets, basic computation, and failure modes."""

from __future__ import annotations

import pytest

from aso_eval_thermal import ThermalIndex, ThermalInputs, available_backends
from aso_eval_thermal.adapters.biometeo_adapter import BiometeoAdapter
from aso_eval_thermal.adapters.pythermalcomfort_adapter import (
    PythermalcomfortAdapter,
)

# A representative Taiwan summer afternoon condition, reused across tests.
# ``v`` is the wind at 1.1 m (PET, mPET), ``v10`` the wind at 10 m (UTCI).
COND = ThermalInputs(Ta=34.0, RH=65.0, Tmrt=55.0, v=1.2, v10=1.8)


def test_biometeo_supports_all_three_indices():
    b = BiometeoAdapter()
    assert b.supports() == frozenset(
        {ThermalIndex.MPET, ThermalIndex.PET, ThermalIndex.UTCI}
    )


def test_pythermalcomfort_supports_pet_utci_but_not_mpet():
    p = PythermalcomfortAdapter()
    assert ThermalIndex.MPET not in p.supports()
    assert ThermalIndex.PET in p.supports()
    assert ThermalIndex.UTCI in p.supports()


def test_mpet_served_by_exactly_one_backend():
    # The code-level form of the "only biometeo computes mPET" claim.
    assert available_backends(ThermalIndex.MPET) == ["biometeo"]


def test_biometeo_computes_plausible_mpet():
    r = BiometeoAdapter().compute(ThermalIndex.MPET, COND)
    assert r.backend == "biometeo"
    assert r.backend_version  # non-empty version pin
    assert 25.0 < r.value < 60.0  # hot but physical for this condition


@pytest.mark.parametrize("index", [ThermalIndex.PET, ThermalIndex.UTCI])
def test_both_backends_compute_shared_indices(index):
    vb = BiometeoAdapter().compute(index, COND).value
    vp = PythermalcomfortAdapter().compute(index, COND).value
    assert 20.0 < vb < 60.0
    assert 20.0 < vp < 60.0


def test_pythermalcomfort_rejects_mpet_loudly():
    with pytest.raises(ValueError, match="does not support mPET"):
        PythermalcomfortAdapter().compute(ThermalIndex.MPET, COND)
