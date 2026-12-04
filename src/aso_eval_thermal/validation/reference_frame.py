"""Validation check 4 — reference conditions and their status.

Answers: "do we know what frame these numbers are in, and who said so?"

The other checks ask whether a value is *plausible*. This one asks something
different and, in practice, more dangerous to get wrong: whether the reference
condition a value depends on was ever established.

Two real cases motivated this check:

* A meteorological mast reports wind at **10 m**; PET and mPET need **1.1 m**,
  UTCI needs **10 m**. A wind speed of 3 m/s is perfectly plausible at either
  height, so every range check passes whichever way it is misread.
* A globe thermometer measures **globe temperature**, not **Tmrt**, and the
  conversion depends on the globe's diameter and emissivity. Passing Tg as
  Tmrt, or converting with the wrong diameter, gives a plausible-looking,
  wrong answer.

These are *reference-condition* errors: in range, internally consistent, and
undetectable by bounds. The only defence is to require the condition to be
stated, and to keep a record of how it came to be stated.

Severity (changed in 0.3; contract clauses C-5 to C-7)
-------------------------------------------------------
* A reference condition with **no value** is an **error**. Up to 0.2.9 this
  was a warning and the framework continued on an assumption of its own; it no
  longer does. ``weather-prep`` already refuses such a record, so this branch
  is reached only by inputs that were built by hand.
* A reference condition with status ``assumed_default`` is a **warning**: the
  caller asked for the default explicitly, the result stands, and the finding
  forces the assumption into the report.
* ``declared`` and ``verified`` produce no finding.
"""

from __future__ import annotations

from ..interfaces import ThermalInputs
from ..weather.prep import (
    GLOBE_REFERENCE,
    REQUIRED_REFERENCE,
    STATUS_ASSUMED_DEFAULT,
    STATUSES,
)
from .sanity import Finding

_FIELD_OF = {
    "wind_height_m": "v",
    "tmrt_source": "Tmrt",
    "sensor_height_m": "sensor_height_m",
    "globe_diameter_m": "Tmrt",
    "globe_emissivity": "Tmrt",
}


def check_reference_frames(inputs: ThermalInputs) -> list[Finding]:
    """Flag reference conditions that are missing or rest on an assumption."""
    findings: list[Finding] = []
    declared = dict(inputs.extra or {})
    status = dict(inputs.status or {})

    names = REQUIRED_REFERENCE
    if declared.get("tmrt_source") == "globe":
        names = names + GLOBE_REFERENCE

    for name in names:
        if declared.get(name) is None:
            findings.append(Finding(
                check="reference_frame",
                field=_FIELD_OF[name],
                message=(
                    f"Reference condition '{name}' is not declared. The framework "
                    "does not fill it in: declare it, or name it in assume_defaults "
                    "so that the default is used and reported. Build the inputs "
                    "with prepare()."
                    if name != "tmrt_source" else
                    "Reference condition 'tmrt_source' is not declared. Declare it "
                    "as 'measured', 'globe' (with 'tg') or 'simulated' — a globe "
                    "reading passed as Tmrt yields a plausible but incorrect "
                    "result. Build the inputs with prepare()."
                ),
                severity="error",
            ))
            continue
        state = status.get(name)
        if state not in STATUSES:
            findings.append(Finding(
                check="reference_frame",
                field=_FIELD_OF[name],
                message=(
                    f"Reference condition '{name}' = {declared[name]!r} carries no "
                    f"status (expected one of {list(STATUSES)}); it cannot be told "
                    "whether it was declared or assumed. Build the inputs with "
                    "prepare()."
                ),
                severity="error",
            ))
        elif state == STATUS_ASSUMED_DEFAULT:
            findings.append(Finding(
                check="reference_frame",
                field=_FIELD_OF[name],
                message=(
                    f"Reference condition '{name}' was not declared; the default "
                    f"{declared[name]!r} is assumed at the caller's request. The "
                    "report must state this assumption."
                    if name != "tmrt_source" else
                    "Reference condition 'tmrt_source' was not declared; the value "
                    "given as Tmrt is taken as a measured Tmrt at the caller's "
                    "request. The report must state this assumption."
                ),
                severity="warning",
            ))

    return findings
