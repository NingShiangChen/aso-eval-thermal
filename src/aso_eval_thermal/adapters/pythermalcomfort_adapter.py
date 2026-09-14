"""Replacement backend adapter: pythermalcomfort (Tartarini & Schiavon 2020).

Its role in ASO is to *demonstrate that the backend is swappable*. For PET
(Physiological Equivalent Temperature) and UTCI (Universal Thermal Climate
Index) the same query can be answered by either this adapter or the biometeo
adapter, and the framework can compare them.

Crucially, this adapter does **not** report ``ThermalIndex.MPET``: as of
pythermalcomfort 4.0.2 the package implements ``pet_steady``, ``utci``, SET,
PMV/PPD and adaptive models, but not mPET. This is the code-level counterpart
to the version-pinned "only biometeo computes mPET" statement —
if a future pythermalcomfort adds mPET, this set is the single place to update.

API facts verified for pythermalcomfort 4.0.2:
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

# NB: mPET intentionally absent — see module docstring.
_SUPPORTED = frozenset({ThermalIndex.PET, ThermalIndex.UTCI})

# biometeo's ``work`` is an added-work term in W; pythermalcomfort expects a
# metabolic rate in met. This adapter fixes met at 1.37 (light activity, roughly
# corresponding to biometeo's default work = 80 W). The two backends' person and
# activity assumptions are therefore not fully aligned; see README (Known
# limitations) and docs/person_reference.md.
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

        if index is ThermalIndex.PET:
            position = "standing" if inputs.pos == 1 else "sitting"
            res = pet_steady(
                tdb=inputs.Ta, tr=inputs.Tmrt, v=inputs.v, rh=inputs.RH,
                met=_DEFAULT_MET, clo=inputs.icl, position=position,
            )
            value = float(res.pet)

        else:  # ThermalIndex.UTCI
            res = utci(tdb=inputs.Ta, tr=inputs.Tmrt, v=inputs.v, rh=inputs.RH)
            value = float(res.utci)

        return ThermalResult(
            index=index,
            value=value,
            backend=self.name,
            backend_version=self._version,
            details={},
        )
