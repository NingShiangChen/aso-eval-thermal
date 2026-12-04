"""Default backend adapter: biometeo (Chen 2023, Scientific Reports).

biometeo is an *outdoor thermal-comfort index calculation package*. Its name
derives from *biometeorology* (the effect of atmospheric conditions on human
thermal physiology); it has nothing to do with biology. Within ASO it is the
default — but replaceable — computational backend.

Why biometeo is the default adapter:
  * peer-reviewed (Chen 2023);
  * suited to Taiwan / subtropical conditions;
  * the only Python package (given supporting tools) that computes **mPET**.

The last point is why this adapter is the *sole* reporter of ``ThermalIndex.MPET``
in :meth:`supports`, where it can be checked in the code.

API facts of the pinned release (biometeo 0.5.2):
  * ``biometeo.mPET(Ta, VP, Tmrt, v, icl, work, ht, mbody, age, sex, pos,
     clo_auto)`` -> dict with key ``"mPET"``.
  * ``biometeo.PET(...)`` (same positional signature, no ``clo_auto``) -> dict
     with key ``"PET_v"``.
  * ``biometeo.UTCI(Ta, VP, Tmrt, v)`` -> float. The pinned release hands ``v``
     to the regression unchanged and accepts 0.5-17.0 m/s; it does not convert
     the wind to 10 m itself (measured on this release), so
     the caller must pass the 10 m value. It computes with any humidity it is
     given; a relative humidity below 5 % is replaced before the call
     (``ranges.humidity_for_utci``, contract clause C-4).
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
from ..ranges import humidity_for_utci
from ..wind import wind_for_index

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
        # The relative humidity the vapour pressure is derived from: the value
        # of the inputs, except for UTCI below its lower limit (C-4).
        rh_used = inputs.RH
        vp = self._vapour_pressure(inputs.Ta, rh_used)
        # The wind in the frame this index is defined for (1.1 m or 10 m).
        wind = wind_for_index(index, inputs)

        if index is ThermalIndex.MPET:
            function = "biometeo.mPET"
            arguments = dict(
                Ta=inputs.Ta, VP=vp, Tmrt=inputs.Tmrt, v=wind.speed,
                icl=inputs.icl, work=inputs.work, ht=inputs.ht,
                mbody=inputs.mbody, age=inputs.age, sex=inputs.sex,
                pos=inputs.pos, clo_auto=False,
            )
            out = biometeo.mPET(**arguments)
            value = float(out["mPET"])
            details = {k: float(v) for k, v in out.items()
                       if k != "mPET" and _is_number(v)}

        elif index is ThermalIndex.PET:
            function = "biometeo.PET"
            arguments = dict(
                Ta=inputs.Ta, VP=vp, Tmrt=inputs.Tmrt, v=wind.speed,
                icl=inputs.icl, work=inputs.work, ht=inputs.ht,
                mbody=inputs.mbody, age=inputs.age, sex=inputs.sex,
                pos=inputs.pos,
            )
            out = biometeo.PET(**arguments)
            value = float(out["PET_v"])
            details = {k: float(v) for k, v in out.items()
                       if k != "PET_v" and _is_number(v)}

        else:  # ThermalIndex.UTCI
            humidity = humidity_for_utci(inputs.RH)
            rh_used = humidity.relative_humidity
            vp = self._vapour_pressure(inputs.Ta, rh_used)
            function = "biometeo.UTCI"
            arguments = dict(Ta=inputs.Ta, VP=vp, Tmrt=inputs.Tmrt, v=wind.speed)
            value = float(biometeo.UTCI(**arguments))
            details = humidity.as_details()

        return ThermalResult(
            index=index,
            value=value,
            backend=self.name,
            backend_version=self._version,
            details={**details, **wind.as_details()},
            # What was actually handed to the backend, for the report.
            call={
                "function": function,
                "arguments": arguments,
                "derived_arguments": {
                    "VP": {
                        "function": "biometeo.VP_RH_exchange",
                        "arguments": {"Ta": inputs.Ta, "RH": rh_used},
                        "unit": "hPa",
                    },
                },
            },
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
