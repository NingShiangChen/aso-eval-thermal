"""Default backend adapter: biometeo (Chen 2023, Scientific Reports).

biometeo is an *outdoor thermal-comfort index calculation package*. Its name
derives from *biometeorology* (the effect of atmospheric conditions on human
thermal physiology); it has nothing to do with biology. Within ASO it is the
default — but replaceable — computational backend.

Why biometeo is the default adapter:
  * peer-reviewed (Chen 2023);
  * suited to Taiwan / subtropical conditions;
  * within the pinned backends implemented by this framework, the only one that
    computes **mPET**.

The last point is why this adapter is the *sole* reporter of ``ThermalIndex.MPET``
in :meth:`supports`. That makes the "only biometeo computes mPET" statement
verifiable at the code level rather than by assertion.

API facts verified for biometeo 0.5.2:
  * ``biometeo.mPET(Ta, VP, Tmrt, v, icl, work, ht, mbody, age, sex, pos,
     clo_auto)`` -> dict with key ``"mPET"``.
  * ``biometeo.PET(...)`` (same positional signature, no ``clo_auto``) -> dict
     with key ``"PET_v"``.
  * ``biometeo.UTCI(Ta, VP, Tmrt, v)`` -> float.
  * ``biometeo.VP_RH_exchange(Ta, RH=...)`` -> dict with key ``"VP"`` (used to
     convert relative humidity to vapour pressure, biometeo's native input).
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version as _pkg_version

import biometeo

from ..interfaces import (
    ThermalIndex,
    ThermalIndexBackend,
    ThermalInputs,
    ThermalResult,
)

_SUPPORTED = frozenset({ThermalIndex.MPET, ThermalIndex.PET, ThermalIndex.UTCI})


def _resolve_version() -> str:
    for dist in ("biometeo",):
        try:
            return _pkg_version(dist)
        except PackageNotFoundError:
            continue
    return getattr(biometeo, "__version__", "unknown")


class BiometeoAdapter(ThermalIndexBackend):
    """Wraps biometeo behind the :class:`ThermalIndexBackend` contract."""

    name = "biometeo"

    def __init__(self) -> None:
        self._version = _resolve_version()

    @property
    def version(self) -> str:
        return self._version

    def supports(self) -> frozenset[ThermalIndex]:
        return _SUPPORTED

    def compute(self, index: ThermalIndex, inputs: ThermalInputs) -> ThermalResult:
        self._require_support(index)
        vp = self._vapour_pressure(inputs.Ta, inputs.RH)

        if index is ThermalIndex.MPET:
            out = biometeo.mPET(
                Ta=inputs.Ta, VP=vp, Tmrt=inputs.Tmrt, v=inputs.v,
                icl=inputs.icl, work=inputs.work, ht=inputs.ht,
                mbody=inputs.mbody, age=inputs.age, sex=inputs.sex,
                pos=inputs.pos, clo_auto=False,
            )
            value = float(out["mPET"])
            details = {k: float(v) for k, v in out.items()
                       if k != "mPET" and _is_number(v)}

        elif index is ThermalIndex.PET:
            out = biometeo.PET(
                Ta=inputs.Ta, VP=vp, Tmrt=inputs.Tmrt, v=inputs.v,
                icl=inputs.icl, work=inputs.work, ht=inputs.ht,
                mbody=inputs.mbody, age=inputs.age, sex=inputs.sex,
                pos=inputs.pos,
            )
            value = float(out["PET_v"])
            details = {k: float(v) for k, v in out.items()
                       if k != "PET_v" and _is_number(v)}

        else:  # ThermalIndex.UTCI
            value = float(
                biometeo.UTCI(Ta=inputs.Ta, VP=vp, Tmrt=inputs.Tmrt, v=inputs.v)
            )
            details = {}

        return ThermalResult(
            index=index,
            value=value,
            backend=self.name,
            backend_version=self._version,
            details=details,
        )

    @staticmethod
    def _vapour_pressure(Ta: float, RH: float) -> float:
        """Convert relative humidity to vapour pressure [hPa] via biometeo."""
        conv = biometeo.VP_RH_exchange(Ta, RH=RH)
        return float(conv["VP"] if isinstance(conv, dict) else conv)


def _is_number(x: object) -> bool:
    try:
        float(x)  # type: ignore[arg-type]
        return True
    except (TypeError, ValueError):
        return False
