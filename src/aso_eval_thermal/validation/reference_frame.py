"""Validation check 4/4 — reference-frame declaration.

Answers: "do we know what frame these numbers are in?"

The other three checks all ask whether a value is *plausible*. This one asks
something different and, in practice, more dangerous to get wrong: whether the
value's reference frame was ever declared.

Two real cases motivated this check:

* A meteorological mast reports wind at **10 m**; biometeo expects **1.1 m**.
  Feeding 10 m speed directly gives a materially wrong index —
  and 3 m/s is perfectly plausible, so every range check passes.
* A globe thermometer measures **globe temperature**, not **Tmrt**. Passing Tg
  as Tmrt likewise produces a plausible-looking, wrong answer.

Both are *reference-frame* errors: in-range, internally consistent, and
undetectable by bounds. The only defence is to require the frame to be
declared, which is what ``weather-prep`` records in ``ThermalInputs.extra``.

Severity rationale: undeclared frames are **warnings**, not errors. A researcher
supplying an already-correct Tmrt at 1.1 m is doing nothing wrong; the framework
simply cannot verify it. The finding forces the assumption into the report
rather than blocking the computation.
"""

from __future__ import annotations

from ..interfaces import ThermalInputs
from .sanity import Finding

# Frames the framework can verify when declared.
_WIND_KEY = "wind_height_m"
_TMRT_KEY = "tmrt_source"

# biometeo's expected wind reference height [m].
_EXPECTED_WIND_HEIGHT = 1.1


def check_reference_frames(inputs: ThermalInputs) -> list[Finding]:
    """Flag inputs whose measurement reference frame was not declared."""
    findings: list[Finding] = []
    declared = dict(inputs.extra or {})

    if _WIND_KEY not in declared:
        findings.append(
            Finding(
                check="reference_frame",
                field="v",
                message=(
                    f"Wind measurement height not declared; assuming the value is "
                    f"already at {_EXPECTED_WIND_HEIGHT:g} m. Supply 'wind_height' "
                    f"if it came from a mast (e.g. 10 m) so it can be converted."
                ),
                severity="warning",
            )
        )

    if _TMRT_KEY not in declared:
        findings.append(
            Finding(
                check="reference_frame",
                field="Tmrt",
                message=(
                    "Tmrt provenance not declared; assuming a true mean radiant "
                    "temperature. Supply 'tmrt_source' as 'measured', 'globe' "
                    "(with 'tg'), or 'simulated' — a globe reading passed as Tmrt "
                    "yields a plausible but incorrect result."
                ),
                severity="warning",
            )
        )

    return findings
