"""Pipeline consistency.

Question answered: does the orchestration layer corrupt the numbers?

We compare the value obtained through the framework's public ``compute`` path
(what a skill script calls) against a *direct* call to the backend library.
They must be exactly equal - the framework is a transparent conduit, so any
difference is a bug in the pipeline, not physics.
"""

from __future__ import annotations

import biometeo
import numpy as np
import pytest

from aso_eval_thermal import ThermalIndex, ThermalInputs, compute
from aso_eval_thermal.stats import agreement

from helpers import declared_inputs

# A small matrix of conditions spanning cool->hot, humid->dry, calm->windy.
CONDITIONS = [
    # Wind declared at 1.1 m: ``c.v`` is what PET and mPET must receive,
    # ``c.v10`` (derived by weather-prep) what UTCI must receive.
    declared_inputs(ta, rh, tmrt, v)
    for ta in (20.0, 28.0, 34.0)
    for rh in (40.0, 70.0)
    for tmrt in (25.0, 55.0)
    for v in (0.5, 2.5)
]


def _direct_biometeo(index: ThermalIndex, c: ThermalInputs) -> float:
    vp = float(biometeo.VP_RH_exchange(c.Ta, RH=c.RH)["VP"])
    if index is ThermalIndex.MPET:
        return float(biometeo.mPET(
            Ta=c.Ta, VP=vp, Tmrt=c.Tmrt, v=c.v, icl=c.icl, work=c.work,
            ht=c.ht, mbody=c.mbody, age=c.age, sex=c.sex, pos=c.pos,
            clo_auto=False,
        )["mPET"])
    if index is ThermalIndex.PET:
        return float(biometeo.PET(
            Ta=c.Ta, VP=vp, Tmrt=c.Tmrt, v=c.v, icl=c.icl, work=c.work,
            ht=c.ht, mbody=c.mbody, age=c.age, sex=c.sex, pos=c.pos,
        )["PET_v"])
    return float(biometeo.UTCI(Ta=c.Ta, VP=vp, Tmrt=c.Tmrt, v=c.v10))


@pytest.mark.parametrize(
    "index", [ThermalIndex.MPET, ThermalIndex.PET, ThermalIndex.UTCI]
)
def test_pipeline_matches_direct_backend_exactly(index):
    for c in CONDITIONS:
        via_pipeline = compute(index, c, prefer="biometeo").value
        direct = _direct_biometeo(index, c)
        assert via_pipeline == pytest.approx(direct, abs=0.0, rel=0.0), (
            f"{index.value} mismatch at {c}: pipeline={via_pipeline} direct={direct}"
        )


def test_pipeline_consistency_stats_are_zero_error():
    # Aggregate form: the whole panel should show zero error for mPET.
    pipeline = np.array(
        [compute(ThermalIndex.MPET, c, prefer="biometeo").value for c in CONDITIONS]
    )
    direct = np.array([_direct_biometeo(ThermalIndex.MPET, c) for c in CONDITIONS])
    stats = agreement(reference=direct, comparison=pipeline)
    assert stats.rmse == 0.0
    assert stats.max_abs_diff == 0.0
    assert stats.bias == 0.0
