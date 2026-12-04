"""Validation check — range of application.

Answers: "was an index computed from an input outside the range its
calculation procedure is valid for, and if so, what was done about it?"

An index must not be extrapolated beyond its range of application. Where the
framework handles such an input in a declared way, this check turns the
handling into a finding, so that it reaches the report and cannot pass
unnoticed.

Currently covered:

* **UTCI, 10 m wind below 0.5 m/s** (contract clause C-4). The value is
  replaced by 0.5 m/s before the backend is called (``wind.wind_for_index``).
  The replacement is a *warning*: the result stands, and the report has to
  disclose the original value, the value used and the reason.
* **UTCI, relative humidity below 5 %** (contract clause C-4). The value is
  replaced by 5 % before the backend is called (``ranges.humidity_for_utci``).
  A *warning*, with the same disclosure.
* **Wind reading below the instrument's range** (contract clauses C-8, C-9).
  When the record declares the lower limit of the anemometer and the reading
  is below it, the reading is flagged: a *warning*, not a refusal — the
  indices are computed with the reading as given and the report says so.
  A reading of exactly 0 m/s with no declared range gets a notice.
"""

from __future__ import annotations

from collections.abc import Sequence

from ..interfaces import ThermalInputs, ThermalResult
from ..ranges import KEY_RH_REPLACED, KEY_RH_USED, UTCI_RELATIVE_HUMIDITY_LOWER_LIMIT
from ..wind import KEY_REPLACED, KEY_SPEED, UTCI_WIND_LOWER_LIMIT
from .sanity import Finding


def check_instrument_range(inputs: ThermalInputs) -> list[Finding]:
    """Flag a wind reading that the declared instrument cannot resolve."""
    wind = (inputs.provenance or {}).get("wind") or {}
    reading = wind.get("measured_ms")
    if reading is None:
        return []
    limit = ((inputs.provenance or {}).get("instrument_range") or {}).get("wind_speed_min_ms")
    if limit is not None:
        if reading < limit:
            return [Finding(
                check="applicability",
                field="v",
                message=(
                    f"The wind reading of {reading:g} m/s is below the declared lower "
                    f"limit of the instrument ({limit:g} m/s): the true wind speed is "
                    "only known to be below that limit. The indices are computed with "
                    "the reading as given; the report must carry this flag."
                ),
                severity="warning",
            )]
        return []
    if reading == 0:
        return [Finding(
            check="applicability",
            field="v",
            message=(
                "The wind reading is 0 m/s and no instrument range is declared. A "
                "reading of zero often means 'below the lower limit of the "
                "anemometer' rather than still air; declare the instrument's lower "
                "limit (wind_speed_min) if it is known."
            ),
            severity="warning",
        )]
    return []


def check_applicability(
    inputs: ThermalInputs, results: Sequence[ThermalResult]
) -> list[Finding]:
    """Flag results that rest on a declared handling of an out-of-range input."""
    findings: list[Finding] = []
    for result in results:
        replaced = result.details.get(KEY_REPLACED)
        if replaced is not None:
            findings.append(
                Finding(
                    check="applicability",
                    field="v10",
                    message=(
                        f"{result.index.value}: the wind at 10 m is {replaced:g} m/s, below "
                        f"the {UTCI_WIND_LOWER_LIMIT:g} m/s its calculation procedure is valid "
                        f"for; it was computed with "
                        f"{result.details.get(KEY_SPEED, UTCI_WIND_LOWER_LIMIT):g} "
                        f"m/s instead of being extrapolated. The report must disclose this."
                    ),
                    severity="warning",
                )
            )
        replaced = result.details.get(KEY_RH_REPLACED)
        if replaced is not None:
            used = result.details.get(KEY_RH_USED, UTCI_RELATIVE_HUMIDITY_LOWER_LIMIT)
            findings.append(
                Finding(
                    check="applicability",
                    field="RH",
                    message=(
                        f"{result.index.value}: the relative humidity is {replaced:g} %, below "
                        f"the {UTCI_RELATIVE_HUMIDITY_LOWER_LIMIT:g} % its calculation procedure "
                        f"is valid for; it was computed with {used:g} % instead of being "
                        f"extrapolated. The report must disclose this."
                    ),
                    severity="warning",
                )
            )
    return findings
