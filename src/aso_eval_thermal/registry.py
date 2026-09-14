"""Backend registry — resolves an index request to a concrete backend.

The orchestrator asks the registry, "who can compute mPET?" and receives a
backend, rather than importing ``BiometeoAdapter`` directly. This indirection
is the runtime expression of backend-agnosticism: swapping the default, or
adding a third adapter, happens here and nowhere else.

Resolution rules
----------------
* ``get_backend(index)`` returns the *preferred* backend that supports ``index``.
  Preference order is ``_PREFERENCE`` (biometeo first).
* ``get_backend(index, prefer="pythermalcomfort")`` forces a specific backend,
  used for backend comparisons.
* ``available_backends(index)`` lists every backend that supports ``index`` —
  the data behind the "mPET is served by exactly one backend" table.
"""

from __future__ import annotations

from .adapters.biometeo_adapter import BiometeoAdapter
from .adapters.pythermalcomfort_adapter import PythermalcomfortAdapter
from .interfaces import ThermalIndex, ThermalIndexBackend

# Instantiated once; adapters are cheap and hold only a version string.
_BACKENDS: dict[str, ThermalIndexBackend] = {
    "biometeo": BiometeoAdapter(),
    "pythermalcomfort": PythermalcomfortAdapter(),
}

# Default preference order when a query does not force a backend.
_PREFERENCE: tuple[str, ...] = ("biometeo", "pythermalcomfort")


def all_backends() -> dict[str, ThermalIndexBackend]:
    """Return the registered backends keyed by name."""
    return dict(_BACKENDS)


def available_backends(index: ThermalIndex) -> list[str]:
    """Names of every backend that supports ``index``, in preference order."""
    return [n for n in _PREFERENCE if index in _BACKENDS[n].supports()]


def get_backend(
    index: ThermalIndex, prefer: str | None = None
) -> ThermalIndexBackend:
    """Resolve ``index`` to a backend.

    Parameters
    ----------
    index:
        The thermal index requested.
    prefer:
        Force a specific backend by name. If it cannot compute ``index`` (or is
        unknown), a ``ValueError`` is raised — callers asking for mPET from
        pythermalcomfort should fail loudly, not silently fall back.
    """
    if prefer is not None:
        if prefer not in _BACKENDS:
            raise ValueError(
                f"Unknown backend {prefer!r}. Known: {sorted(_BACKENDS)}."
            )
        backend = _BACKENDS[prefer]
        if index not in backend.supports():
            raise ValueError(
                f"Backend {prefer!r} cannot compute {index.value}. "
                f"Backends that can: {available_backends(index) or 'none'}."
            )
        return backend

    for name in _PREFERENCE:
        backend = _BACKENDS[name]
        if index in backend.supports():
            return backend

    raise ValueError(
        f"No registered backend supports {index.value}. "
        f"Registered: {sorted(_BACKENDS)}."
    )
