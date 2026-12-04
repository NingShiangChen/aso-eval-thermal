"""Range of application of UTCI (contract clause C-4).

The calculation procedure of UTCI is valid, according to its authors (Bröde et
al. 2012), for:

* air temperature from -50 to +50 degree C;
* mean radiant temperature from 30 degree C below to 70 degree C above the air
  temperature;
* wind speed at 10 m from 0.5 to 30.3 m/s;
* relative humidity from 5 to 100 %, with a vapour pressure below 50 hPa.

Both backends accept the wind only up to 17 m/s, the upper limit of the online
calculator as later literature transcribes it. UTCI is computed here within
the limits of the procedure, with 17 m/s as the upper limit of the wind.

For the two lower limits the authors advise using the bound itself. There the
value is replaced and the replacement is disclosed: a wind below 0.5 m/s is
replaced by 0.5 m/s (``wind.wind_for_index``), a relative humidity below 5 %
by 5 % (``humidity_for_utci`` in this module). At every other limit nothing is
replaced and nothing is extrapolated: the index is not computed.

What the backends do by themselves differs, which is why this module exists:

* Beyond the limits of air temperature, radiant temperature, wind and vapour
  pressure the default backend (biometeo) refuses the inputs, with its own
  message. The second backend (pythermalcomfort 4.8.1) does not refuse: beyond
  any of the four limits it returns NaN, which would fail the gate and with it
  block the other indices of the same condition. (Releases up to at least
  4.0.2 returned a finite value above 50 hPa — an extrapolation that passed
  every other check: 38 degree C and 80 % gave 52.8 hPa and a UTCI of 52.5.)
  Its adapter therefore asks this module first and refuses where the default
  backend would.
* Below a relative humidity of 5 % neither backend does anything: both compute
  with the value as given, without a notice (measured on both releases). The
  replacement is therefore made here, before either backend is called.

This is a handling of input ranges, not a numerical model; the vapour pressure
is obtained with the default backend's own conversion.
"""

from __future__ import annotations

from dataclasses import dataclass

import biometeo

from .config import validator_enabled

#: Limits within which UTCI is computed.
UTCI_AIR_TEMPERATURE_C = (-50.0, 50.0)
UTCI_TMRT_MINUS_TA_C = (-30.0, 70.0)
UTCI_WIND_10M_MS = (0.5, 17.0)
UTCI_VAPOUR_PRESSURE_MAX_HPA = 50.0

#: Lower end of the relative humidity the calculation procedure is valid for [%].
UTCI_RELATIVE_HUMIDITY_LOWER_LIMIT = 5.0

# Keys under which a replaced humidity travels in ``ThermalResult.details``.
KEY_RH_USED = "relative_humidity_used_pct"
KEY_RH_REPLACED = "relative_humidity_before_lower_limit_pct"


class OutsideRangeError(ValueError):
    """UTCI is not computed: an input lies outside the range it is computed for."""


@dataclass(frozen=True)
class HumidityUse:
    """The relative humidity handed to a backend for UTCI."""

    relative_humidity: float       # value the backend call is made with [%]
    replaced: float | None = None  # the value before the lower-limit replacement

    def as_details(self) -> dict[str, float]:
        if self.replaced is None:
            return {}
        return {KEY_RH_USED: self.relative_humidity, KEY_RH_REPLACED: self.replaced}


def humidity_for_utci(rh: float) -> HumidityUse:
    """Return the relative humidity UTCI is computed from.

    A value below 5 % is not extrapolated: it is replaced by 5 %, and the
    replacement is recorded with the result so that the report discloses it.
    Like the lower limit of the wind, this handling belongs to the validator's
    range checks and is skipped when the validator is switched off; the value
    then reaches the backend as it is. PET and mPET are not affected.
    """
    rh = float(rh)
    if validator_enabled() and 0.0 <= rh < UTCI_RELATIVE_HUMIDITY_LOWER_LIMIT:
        return HumidityUse(relative_humidity=UTCI_RELATIVE_HUMIDITY_LOWER_LIMIT, replaced=rh)
    return HumidityUse(relative_humidity=rh)


def utci_range_violation(ta: float, rh: float, tmrt: float, v10: float) -> str | None:
    """Say which limit of UTCI these inputs exceed, or ``None`` if none."""
    low, high = UTCI_AIR_TEMPERATURE_C
    if not low <= ta <= high:
        return (f"air temperature {ta:g} degree C is outside {low:g} to {high:g} degree C")
    low, high = UTCI_TMRT_MINUS_TA_C
    if not low <= tmrt - ta <= high:
        return (f"Tmrt minus air temperature is {tmrt - ta:g} degree C, outside "
                f"{low:g} to {high:g} degree C")
    low, high = UTCI_WIND_10M_MS
    if not low <= v10 <= high:
        return f"wind speed at 10 m {v10:g} m/s is outside {low:g} to {high:g} m/s"
    conv = biometeo.VP_RH_exchange(ta, RH=rh)
    vp = float(conv["VP"] if isinstance(conv, dict) else conv)
    if vp > UTCI_VAPOUR_PRESSURE_MAX_HPA:
        return (f"vapour pressure {vp:.1f} hPa (from {ta:g} degree C and {rh:g} %) is above "
                f"{UTCI_VAPOUR_PRESSURE_MAX_HPA:g} hPa")
    return None


def require_utci_range(ta: float, rh: float, tmrt: float, v10: float) -> None:
    """Raise :class:`OutsideRangeError` if UTCI is not computed for these inputs."""
    reason = utci_range_violation(ta, rh, tmrt, v10)
    if reason is not None:
        raise OutsideRangeError(
            f"UTCI is not computed: {reason}, the range UTCI is computed for. "
            "Nothing is replaced or extrapolated (C-4)."
        )
