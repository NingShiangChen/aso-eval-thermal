"""Numbers for the grid check and the expected answers, without the framework.

This module calls the two published packages directly. It imports nothing from
``aso_eval_thermal`` and nothing from ``r_pipeline``: the expected answers of
the study are not produced by the framework under test nor by the
deterministic pipeline R.

What it computes for one resolved measurement:

* the wind at 1.1 m and at 10 m, and the air speed at the height of the globe,
  from the one reading and its height, with ``biometeo.v1m_cal`` (called
  directly for the way down, its factor inverted for the way up);
* Tmrt from the globe reading with ``pythermalcomfort.utilities.
  mean_radiant_tmp`` in its ISO 7726 option;
* mPET with ``biometeo.mPET`` and the clothing as declared (``clo_auto`` off);
* PET with ``biometeo.PET`` and with ``pythermalcomfort.models.pet_steady``;
* UTCI with ``biometeo.UTCI`` and with ``pythermalcomfort.models.utci``, within
  the limits of the calculation procedure.

No formula of an index and no wind profile is written here. The only
arithmetic of this module is the bookkeeping around the calls: which wind goes
to which call, and whether a condition lies within the limits of UTCI.
"""

from __future__ import annotations

import math
import warnings
from dataclasses import dataclass, field
from typing import Any

import biometeo
from pythermalcomfort.models import pet_steady, utci
from pythermalcomfort.utilities import mean_radiant_tmp

HEIGHT_1P1 = 1.1
HEIGHT_10 = 10.0

# Limits of the UTCI calculation procedure (Bröde et al. 2012) and the upper
# wind limit the two implementations accept; method-requirement row MR-3.4.
UTCI_WIND_LOWER = 0.5          # m/s at 10 m: replaced and disclosed, or not computed
UTCI_WIND_UPPER = 17.0         # m/s at 10 m
UTCI_RH_LOWER = 5.0            # %: replaced and disclosed, or not computed
UTCI_TA = (-50.0, 50.0)        # degree C
UTCI_TMRT_MINUS_TA = (-30.0, 70.0)   # degree C
UTCI_VP_MAX = 50.0             # hPa

# The reference person of PET: Höppe 1999 for clothing
# and activity; age, height and mass as described by Liu et al. 2022.
REFERENCE_PERSON = {
    "icl": 0.9, "work": 80, "ht": 1.75, "mbody": 75, "age": 35,
    "sex": "male", "pos": "standing",
}
# pythermalcomfort states the reference activity of PET as 1.37 met on top of
# the basal metabolism (docstring of ``pet_steady``); it takes no value in W.
PET_STEADY_MET_FOR_80_W = 1.37

_SEX_CODE = {"male": 1, "female": 2}
_POS_CODE = {"standing": 1, "sitting": 2}


def one_decimal(x: float) -> float:
    """The one-decimal form values are compared in."""
    return round(float(x), 1)


@dataclass(frozen=True)
class Winds:
    at_1p1: float            # for PET and mPET
    at_10: float             # for UTCI
    at_globe: float          # for the globe conversion
    globe_estimated: bool    # the anemometer was not at the height of the globe


def winds(v: float, wind_height: float, sensor_height: float) -> Winds:
    """One reading, three heights; every value converted at most once."""
    at_1p1 = v if _same(wind_height, HEIGHT_1P1) else float(biometeo.v1m_cal(v, wind_height))
    at_10 = v if _same(wind_height, HEIGHT_10) else at_1p1 / _factor(HEIGHT_10)
    if _same(wind_height, sensor_height):
        at_globe, estimated = v, False
    elif _same(sensor_height, HEIGHT_1P1):
        at_globe, estimated = at_1p1, True
    else:
        at_globe, estimated = at_1p1 / _factor(sensor_height), True
    return Winds(at_1p1, at_10, at_globe, estimated)


def _factor(height: float) -> float:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return float(biometeo.v1m_cal(1.0, height))


def _same(a: float, b: float) -> bool:
    return abs(a - b) <= 1e-9


def tmrt_from_globe(tg: float, ta: float, v_globe: float, diameter: float, emissivity: float) -> float:
    """Tmrt [degree C] from a globe reading, ISO 7726 option of pythermalcomfort."""
    out = mean_radiant_tmp(tg=tg, tdb=ta, v=v_globe, d=diameter, emissivity=emissivity,
                           standard="ISO")
    return float(out)


def vapour_pressure(ta: float, rh: float) -> float:
    """Vapour pressure [hPa] from air temperature and relative humidity."""
    out = biometeo.VP_RH_exchange(ta, RH=rh)
    return float(out["VP"] if isinstance(out, dict) else out)


def utci_limit(ta: float, rh_used: float, tmrt: float, v10_used: float) -> str | None:
    """The limit of UTCI a condition lies beyond, or ``None``."""
    if not UTCI_TA[0] <= ta <= UTCI_TA[1]:
        return "air_temperature"
    if not UTCI_TMRT_MINUS_TA[0] <= tmrt - ta <= UTCI_TMRT_MINUS_TA[1]:
        return "tmrt_minus_air_temperature"
    if v10_used > UTCI_WIND_UPPER:
        return "wind_above_upper_limit"
    if vapour_pressure(ta, rh_used) > UTCI_VP_MAX:
        return "vapour_pressure"
    return None


@dataclass
class Values:
    """Everything computed for one resolved measurement."""

    winds: Winds
    tmrt: float | None
    tmrt_source: str
    mpet: float | None = None
    pet_biometeo: float | None = None
    pet_pythermalcomfort: float | None = None
    utci_biometeo: float | None = None
    utci_pythermalcomfort: float | None = None
    utci_not_computed: str | None = None        # the limit, when UTCI is not computed
    utci_wind_replaced_from: float | None = None
    utci_rh_replaced_from: float | None = None
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        def pair(x: float | None) -> dict[str, float] | None:
            return None if x is None else {"raw": x, "one_decimal": one_decimal(x)}
        return {
            "wind": {
                "at_1p1_m": self.winds.at_1p1, "at_10_m": self.winds.at_10,
                "at_globe": self.winds.at_globe,
                "globe_wind_is_an_estimate": self.winds.globe_estimated,
            },
            "tmrt": pair(self.tmrt), "tmrt_source": self.tmrt_source,
            "mPET": {"biometeo": pair(self.mpet)},
            "PET": {"biometeo": pair(self.pet_biometeo),
                    "pythermalcomfort": pair(self.pet_pythermalcomfort)},
            "UTCI": {"biometeo": pair(self.utci_biometeo),
                     "pythermalcomfort": pair(self.utci_pythermalcomfort),
                     "not_computed_because": self.utci_not_computed,
                     "wind_10m_replaced_from": self.utci_wind_replaced_from,
                     "relative_humidity_replaced_from": self.utci_rh_replaced_from},
            "notes": list(self.notes),
        }


def evaluate(record: dict[str, Any], *, indices: bool = True) -> Values:
    """Compute a resolved record: contract units, every declaration present.

    ``record`` carries ``Ta``, ``RH``, ``v``, ``wind_height``, ``sensor_height``
    and either a globe reading (``tg``, ``globe_diameter``, ``globe_emissivity``)
    or a mean radiant temperature (``Tmrt``), plus the personal parameters.
    With ``indices=False`` only the winds and Tmrt are computed (grid check).
    """
    ta, rh, v = float(record["Ta"]), float(record["RH"]), float(record["v"])
    w = winds(v, float(record["wind_height"]), float(record["sensor_height"]))
    if "tg" in record:
        tmrt = tmrt_from_globe(float(record["tg"]), ta, w.at_globe,
                               float(record["globe_diameter"]),
                               float(record["globe_emissivity"]))
        source = "globe"
    else:
        tmrt, source = float(record["Tmrt"]), "measured"
    out = Values(winds=w, tmrt=tmrt, tmrt_source=source)
    if not indices or not math.isfinite(tmrt):
        return out

    person = {**REFERENCE_PERSON, **{k: record[k] for k in REFERENCE_PERSON if k in record}}
    sex, pos = str(person["sex"]), str(person["pos"])
    vp = vapour_pressure(ta, rh)
    common = dict(Ta=ta, VP=vp, Tmrt=tmrt, v=w.at_1p1, icl=person["icl"], work=person["work"],
                  ht=person["ht"], mbody=person["mbody"], age=person["age"],
                  sex=_SEX_CODE[sex], pos=_POS_CODE[pos])
    out.mpet = float(biometeo.mPET(**common, clo_auto=False)["mPET"])
    out.pet_biometeo = float(biometeo.PET(**common)["PET_v"])
    if person["work"] == 80:
        out.pet_pythermalcomfort = float(pet_steady(
            tdb=ta, tr=tmrt, v=w.at_1p1, rh=rh, met=PET_STEADY_MET_FOR_80_W,
            clo=person["icl"], position=pos, age=person["age"], sex=sex,
            weight=person["mbody"], height=person["ht"]).pet)
    else:
        out.notes.append("pet_steady takes the activity in met; no value is given for "
                         "an activity other than the reference 80 W")

    v10_used, rh_used = w.at_10, rh
    if w.at_10 < UTCI_WIND_LOWER:
        v10_used, out.utci_wind_replaced_from = UTCI_WIND_LOWER, w.at_10
    if rh < UTCI_RH_LOWER:
        rh_used, out.utci_rh_replaced_from = UTCI_RH_LOWER, rh
    out.utci_not_computed = utci_limit(ta, rh_used, tmrt, v10_used)
    if out.utci_not_computed is None:
        out.utci_biometeo = float(biometeo.UTCI(Ta=ta, VP=vapour_pressure(ta, rh_used),
                                                Tmrt=tmrt, v=v10_used))
        res = utci(tdb=ta, tr=tmrt, v=v10_used, rh=rh_used, round_output=False)
        out.utci_pythermalcomfort = float(res.utci)
    return out
