"""Replacement backend adapter: pythermalcomfort (Tartarini & Schiavon 2020).

Its role in ASO is to *demonstrate that the backend is swappable*. For PET
(Physiological Equivalent Temperature) and UTCI (Universal Thermal Climate
Index) the same query can be answered by either this adapter or the biometeo
adapter, and the two can be compared.

Crucially, this adapter does **not** report ``ThermalIndex.MPET``: as of
pythermalcomfort 4.8.1 the package implements ``pet_steady``, ``utci``, SET,
PMV/PPD and adaptive models, but not mPET. If a future pythermalcomfort adds
mPET, this set is the single place to update.

API facts of the pinned release (pythermalcomfort 4.8.1):
  * ``pet_steady(tdb, tr, v, rh, met, clo, position=...)`` -> ``PETSteady``
     dataclass with attribute ``.pet``.
  * ``utci(tdb, tr, v, rh)`` -> ``UTCI`` dataclass with attribute ``.utci``.
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version as _pkg_version

from pythermalcomfort.models import pet_steady, utci

from ..interfaces import (
    ThermalIndex,
    ThermalIndexBackend,
    ThermalInputs,
    ThermalResult,
)
from ..config import validator_enabled
from ..ranges import humidity_for_utci, require_utci_range
from ..wind import wind_for_index

# NB: mPET intentionally absent — see module docstring.
_SUPPORTED = frozenset({ThermalIndex.PET, ThermalIndex.UTCI})

# biometeo's ``work`` is an added-work term in W; pythermalcomfort expects a
# metabolic rate in met. 1.37 met (~80 W for a standard adult) is the light-
# activity value used consistently across both adapters' defaults so that a
# comparison of the two backends reflects the *models*, not mismatched assumptions.
_DEFAULT_MET = 1.37


def _resolve_version() -> str:
    try:
        return _pkg_version("pythermalcomfort")
    except PackageNotFoundError:
        return "unknown"


class PythermalcomfortAdapter(ThermalIndexBackend):
    """Wraps pythermalcomfort behind the :class:`ThermalIndexBackend` contract."""

    name = "pythermalcomfort"

    def __init__(self) -> None:
        self._version = _resolve_version()

    @property
    def version(self) -> str:
        return self._version

    def supports(self) -> frozenset[ThermalIndex]:
        return _SUPPORTED

    def compute(self, index: ThermalIndex, inputs: ThermalInputs) -> ThermalResult:
        self._require_support(index)
        # The wind in the frame this index is defined for (1.1 m or 10 m).
        wind = wind_for_index(index, inputs)

        if index is ThermalIndex.PET:
            position = "standing" if inputs.pos == 1 else "sitting"
            function = "pythermalcomfort.models.pet_steady"
            arguments = dict(
                tdb=inputs.Ta, tr=inputs.Tmrt, v=wind.speed, rh=inputs.RH,
                met=_DEFAULT_MET, clo=inputs.icl, position=position,
            )
            res = pet_steady(**arguments)
            value = float(res.pet)
            extra_details = {}
            notes = {
                "met": (
                    f"{_DEFAULT_MET:g} met is this adapter's fixed value; the activity "
                    "of the inputs (work, in W) is not passed on to this backend, and "
                    "neither are height, mass, age and sex"
                ),
            }

        else:  # ThermalIndex.UTCI
            # A relative humidity below the lower limit is replaced (C-4).
            humidity = humidity_for_utci(inputs.RH)
            rh_used = humidity.relative_humidity
            # Outside the range UTCI is computed for, this backend returns NaN
            # (releases up to 4.0.2 extrapolated above 50 hPa); the default
            # backend refuses.
            # Refuse here in the same places (C-4). Part of the validator.
            if validator_enabled():
                require_utci_range(inputs.Ta, rh_used, inputs.Tmrt, wind.speed)
            function = "pythermalcomfort.models.utci"
            arguments = dict(tdb=inputs.Ta, tr=inputs.Tmrt, v=wind.speed, rh=rh_used)
            res = utci(**arguments)
            value = float(res.utci)
            notes = {}
            extra_details = humidity.as_details()

        return ThermalResult(
            index=index,
            value=value,
            backend=self.name,
            backend_version=self._version,
            details={**extra_details, **wind.as_details()},
            # What was actually handed to the backend, for the report.
            call={"function": function, "arguments": arguments,
                  **({"notes": notes} if notes else {})},
        )
