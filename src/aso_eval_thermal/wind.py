"""Which wind speed each index receives (contract clauses C-2 and C-4).

The three indices do not share one wind reference height:

* PET and mPET are computed from the wind at 1.1 m, the height the backend
  routines are written for.
* UTCI is defined for the wind at 10 m above ground.

``weather-prep`` derives both values from the one measured reading and its
declared height (``ThermalInputs.v`` at 1.1 m, ``ThermalInputs.v10`` at 10 m).
Adapters ask this module which of the two to hand to the backend, so both
backends behave identically and neither converts a second time.

Lower limit of UTCI
-------------------
The calculation procedure of UTCI is valid for a 10 m wind from 0.5 m/s
upwards. A lower value is not extrapolated: it is replaced by 0.5 m/s, and the
replacement is recorded with the result so that the report discloses it. This
handling belongs to the validator's range checks and is skipped when the
validator is switched off; the value then reaches the backend as it is. The
lower limit of the relative humidity is handled in the same way in ``ranges``.

No wind-profile formula is written here or anywhere else in the framework:
the height conversion itself is taken from the backend (see ``weather.prep``).
"""

from __future__ import annotations

from dataclasses import dataclass

from .config import validator_enabled
from .interfaces import ThermalIndex, ThermalInputs

#: Lower end of the 10 m wind range the UTCI calculation procedure is valid for [m/s].
UTCI_WIND_LOWER_LIMIT = 0.5

#: Reference heights [m].
HEIGHT_PET_MPET = 1.1
HEIGHT_UTCI = 10.0

# Keys under which the wind actually used travels in ``ThermalResult.details``.
KEY_SPEED = "wind_speed_used_ms"
KEY_HEIGHT = "wind_height_used_m"
KEY_REPLACED = "wind_before_lower_limit_ms"


class WindFrameError(ValueError):
    """Raised when an index is requested but its wind reference is unavailable."""


@dataclass(frozen=True)
class WindUse:
    """The wind speed handed to a backend for one index."""

    speed: float                   # value passed to the backend [m/s]
    height_m: float                # reference height of that value [m]
    replaced: float | None = None  # 10 m wind before the lower-limit replacement

    def as_details(self) -> dict[str, float]:
        out = {KEY_SPEED: self.speed, KEY_HEIGHT: self.height_m}
        if self.replaced is not None:
            out[KEY_REPLACED] = self.replaced
        return out


def wind_for_index(index: ThermalIndex, inputs: ThermalInputs) -> WindUse:
    """Return the wind speed ``index`` is computed from, in its own frame."""
    if index is not ThermalIndex.UTCI:
        return WindUse(speed=inputs.v, height_m=HEIGHT_PET_MPET)

    if inputs.v10 is None:
        raise WindFrameError(
            "UTCI needs the wind speed at 10 m, and these inputs carry only the "
            "1.1 m value. Build the inputs with prepare(), which derives both "
            "from the measured wind and its declared height."
        )
    v10 = float(inputs.v10)
    if validator_enabled() and 0.0 <= v10 < UTCI_WIND_LOWER_LIMIT:
        return WindUse(speed=UTCI_WIND_LOWER_LIMIT, height_m=HEIGHT_UTCI, replaced=v10)
    return WindUse(speed=v10, height_m=HEIGHT_UTCI)
