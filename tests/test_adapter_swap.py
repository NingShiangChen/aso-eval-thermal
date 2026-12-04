"""Adapter swappability (PET only).

Question answered: is the backend really swappable?

For PET, the same query can be served by biometeo or by pythermalcomfort. We
compute both across a condition matrix and check that they *track* each other.
This is a framework claim (the adapter layer works), NOT a physics
re-validation - the two packages implement PET differently, so we expect a
consistent, bounded offset rather than identity. mPET has no second backend, so
it is deliberately excluded here.
"""

from __future__ import annotations

import numpy as np

from aso_eval_thermal import ThermalIndex, compute
from aso_eval_thermal.stats import agreement

from helpers import declared_inputs

CONDITIONS = [
    declared_inputs(ta, rh, tmrt, v)
    for ta in (22.0, 30.0, 36.0)
    for rh in (45.0, 75.0)
    for tmrt in (30.0, 60.0)
    for v in (0.5, 2.0)
]


def test_pet_tracks_across_backends():
    biom = np.array(
        [compute(ThermalIndex.PET, c, prefer="biometeo").value for c in CONDITIONS]
    )
    ptc = np.array(
        [compute(ThermalIndex.PET, c, prefer="pythermalcomfort").value
         for c in CONDITIONS]
    )
    stats = agreement(reference=biom, comparison=ptc)

    # They should be well-correlated (same underlying quantity)...
    assert stats.r_squared > 0.9
    # ...and agree to within a bounded offset, not diverge wildly.
    assert stats.mae < 8.0
    # The agreement statistics are what matters; expose them on failure too.
    print("PET cross-backend agreement:", stats.as_dict())


def test_mpet_has_no_alternate_backend():
    # Asking pythermalcomfort for mPET must fail - the swap is impossible here.
    import pytest
    with pytest.raises(ValueError):
        compute(ThermalIndex.MPET, CONDITIONS[0], prefer="pythermalcomfort")
