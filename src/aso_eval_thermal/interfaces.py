"""Capability interface (能力介面) for thermal-index backends.

This module defines the abstract contract that every computational backend
adapter must satisfy. It is the code-level embodiment of the ASO
(Agentic Skill Orchestration) principle that the *computational backend is a
swappable adapter behind a capability interface* — not the contribution.

Design notes
------------
* The orchestrator (an agent platform such as Claude Code) never imports a
  concrete backend directly. It asks the registry for a backend that
  ``supports`` the requested index, then calls ``compute``. That keeps the
  backends interchangeable in a way that can be read off the code.
* ``mPET`` (modified Physiological Equivalent Temperature) is deliberately
  reported as supported by *only one* adapter (biometeo). That only biometeo
  computes mPET can be checked by reading ``supports()``.

Units convention (screen-level unless noted), shared by all adapters:
    Ta   air temperature                    [degree C]
    RH   relative humidity                  [%]
    Tmrt mean radiant temperature           [degree C]   (an *input*, not output)
    v    wind speed at 1.1 m                 [m/s]   (PET, mPET)
    v10  wind speed at 10 m                  [m/s]   (UTCI)

The two wind speeds are the same measurement expressed at the two reference
heights the indices are defined for; ``weather-prep`` derives both. Which one
an index receives is decided in ``wind.wind_for_index``, not in the adapters.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping


class ThermalIndex(str, Enum):
    """Thermal indices addressable through the framework.

    Full names (kept here so the code is self-documenting):
        MPET  modified Physiological Equivalent Temperature (修正生理等效溫度)
        PET   Physiological Equivalent Temperature          (生理等效溫度)
        UTCI  Universal Thermal Climate Index               (通用熱氣候指標)
    """

    MPET = "mPET"
    PET = "PET"
    UTCI = "UTCI"


@dataclass(frozen=True)
class ThermalInputs:
    """Standardised inputs for a single-point thermal-index computation.

    ``weather-prep`` is responsible for producing well-formed instances of this
    type; downstream skills should never construct raw dicts. Personal /
    posture parameters carry neutral defaults for an adult standing subject and
    are ignored by indices that do not use them (e.g. UTCI).
    """

    Ta: float                     # air temperature [degree C]
    RH: float                     # relative humidity [%]
    Tmrt: float                   # mean radiant temperature [degree C]
    v: float                      # wind speed at 1.1 m [m/s]
    # Personal / activity parameters (used by mPET & PET; ignored by UTCI):
    icl: float = 0.5              # clothing insulation [clo]
    work: float = 80.0           # activity / added metabolic work [W]
    ht: float = 1.75             # height [m]
    mbody: float = 70.0          # body mass [kg]
    age: int = 35                # age [years]
    sex: int = 1                 # 1 = male, 2 = female
    pos: int = 1                 # 1 = standing, 2 = sitting
    # Reference conditions of the measurement and their values: wind height,
    # Tmrt source, sensor height, globe diameter and emissivity.
    extra: Mapping[str, Any] = field(default_factory=dict)
    # Parameter -> "verified" | "declared" | "assumed_default". Covers the
    # reference conditions in ``extra`` and the personal parameters above. The
    # framework never sets a reference condition on its own: a value is here
    # because it was declared, or because the caller asked for the default.
    status: Mapping[str, str] = field(default_factory=dict)
    # Wind speed at 10 m [m/s], used by UTCI only. ``None`` means it was not
    # derived (inputs built by hand); UTCI then refuses rather than fall back
    # to the 1.1 m value.
    v10: float | None = None
    # How derived inputs were obtained: the measured wind and its conversions,
    # the globe conversion. Facts for the report, never used in a computation.
    provenance: Mapping[str, Any] = field(default_factory=dict)
    # Conversions and replacements that a report must disclose.
    disclosures: tuple[Mapping[str, Any], ...] = ()


@dataclass(frozen=True)
class ThermalResult:
    """Result of a computation, tagged with provenance for reproducibility."""

    index: ThermalIndex
    value: float                 # the index value [degree C]
    backend: str                 # adapter name, e.g. "biometeo"
    backend_version: str         # exact backend version (locks the number)
    details: Mapping[str, float] = field(default_factory=dict)
    # The backend routine that produced the value and the arguments it was
    # actually given, written by the adapter at the moment of the call. A fact
    # for the report (provenance chain, contract clause C-17); never used in a
    # computation. Empty for a result that was not produced by an adapter.
    call: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class NotComputed:
    """An index that was asked for and not computed for these inputs, and why.

    The inputs passed their own checks, but the backend refuses them for this
    index — typically because they lie outside the range the index is
    computed for (contract clause C-4). Nothing is replaced or extrapolated;
    the report lists the index with the reason.
    """

    index: ThermalIndex
    backend: str                 # the backend that refused
    reason: str                  # its reason, as it gave it


class ThermalIndexBackend(ABC):
    """Abstract backend. Concrete adapters wrap one computational library."""

    #: Human-readable adapter name (e.g. "biometeo").
    name: str = "abstract"

    @property
    @abstractmethod
    def version(self) -> str:
        """Exact version string of the wrapped library."""

    @abstractmethod
    def supports(self) -> frozenset[ThermalIndex]:
        """Return the set of indices this backend can compute."""

    @abstractmethod
    def compute(self, index: ThermalIndex, inputs: ThermalInputs) -> ThermalResult:
        """Compute ``index`` from ``inputs``.

        Raises
        ------
        ValueError
            If ``index`` is not in :meth:`supports`.
        """

    # Shared guard so every adapter fails identically on unsupported indices.
    def _require_support(self, index: ThermalIndex) -> None:
        if index not in self.supports():
            raise ValueError(
                f"{self.name} (v{self.version}) does not support {index.value}. "
                f"Supported: {sorted(i.value for i in self.supports())}."
            )
