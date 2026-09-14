"""Capability interface (能力介面) for thermal-index backends.

This module defines the abstract contract that every computational backend
adapter must satisfy. It is the code-level embodiment of the ASO
(Agentic Skill Orchestration) principle that the *computational backend is a
swappable adapter behind a capability interface* — not the contribution.

Design notes
------------
* The orchestrator (an agent platform such as Claude Code) never imports a
  concrete backend directly. It asks the registry for a backend that
  ``supports`` the requested index, then calls ``compute``. This is what makes
  the "backend-agnostic" claim inspectable rather than rhetorical.
* ``mPET`` (modified Physiological Equivalent Temperature) is deliberately
  reported as supported by *only one* adapter (biometeo). A reader can verify
  the "only biometeo computes mPET" statement by reading ``supports()``.

Units convention (screen-level unless noted), shared by all adapters:
    Ta   air temperature                    [degree C]
    RH   relative humidity                  [%]
    Tmrt mean radiant temperature           [degree C]   (an *input*, not output)
    v    wind speed at 1.1 m                 [m/s]
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Mapping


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
    extra: Mapping[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class ThermalResult:
    """Result of a computation, tagged with provenance for reproducibility."""

    index: ThermalIndex
    value: float                 # the index value [degree C]
    backend: str                 # adapter name, e.g. "biometeo"
    backend_version: str         # exact backend version (locks the number)
    details: Mapping[str, float] = field(default_factory=dict)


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
