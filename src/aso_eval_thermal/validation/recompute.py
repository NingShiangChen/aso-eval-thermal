"""Validation check — recomputation (direct check of the parameter mapping).

Answers: "is each value handed to the gate the value the named backend returns
for these inputs?"

Why it exists
-------------
A backend can be called correctly and still be given the wrong analysis:
biometeo's top-level ``mPET`` takes the wind speed and the mean radiant
temperature in the opposite order of its submodule entry point, so a caller who
bypasses the adapters can swap the two without any error. The value comes back
in range. The cross-indicator check catches such a swap only when it moves mPET
far from PET; in a test matrix of 180 conditions, 48 swapped values stayed
within 8 degree C of PET.

This check does not infer the mistake from a gap. It asks the backend that the
result names for the value of the same index from the prepared inputs, and
compares. A result produced through ``compute`` is reproduced exactly; a result
produced by a call with arguments in the wrong places is not. No numerical
model is added: the check is one more call to the published implementation.

A result is an **error** when

* it names a backend that is not registered, or a version other than the one
  installed — the value cannot be traced to an implementation that can be run;
* the backend cannot compute the index from these inputs;
* the recomputed value differs from the value handed in.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

from ..interfaces import ThermalInputs, ThermalResult
from ..registry import all_backends
from .sanity import Finding

#: Largest accepted difference between a value and its recomputation [degree C].
#: The backends are deterministic; the margin covers values that travelled
#: through a text format on the way.
TOLERANCE = 1e-6


def check_recomputation(
    inputs: ThermalInputs, results: Sequence[ThermalResult]
) -> list[Finding]:
    """Recompute every result with the backend it names and compare."""
    findings: list[Finding] = []
    backends = all_backends()

    def error(result: ThermalResult, message: str) -> None:
        findings.append(Finding(
            check="recomputation", field=result.index.value,
            message=f"{result.index.value}: {message}", severity="error",
        ))

    for result in results:
        backend = backends.get(result.backend)
        if backend is None:
            error(result, f"the result names the backend {result.backend!r}, which is not "
                          f"registered ({sorted(backends)}); the value cannot be verified.")
            continue
        if result.backend_version != backend.version:
            error(result, f"the result names {result.backend} {result.backend_version}, but "
                          f"{backend.version} is installed; the value cannot be verified.")
            continue
        try:
            expected = backend.compute(result.index, inputs).value
        except Exception as exc:        # the backend refuses these inputs
            error(result, f"{result.backend} cannot compute it from these inputs "
                          f"({type(exc).__name__}: {str(exc).strip()[:200]}).")
            continue
        value = result.value
        if not (math.isfinite(value) and math.isfinite(expected)) or abs(value - expected) > TOLERANCE:
            error(result, f"the value handed in is {value:g}, but {result.backend} "
                          f"{backend.version} returns {expected:g} for these inputs. The "
                          "value was not computed from these inputs as declared; suspect "
                          "arguments in the wrong places in a direct call of the backend.")
    return findings
