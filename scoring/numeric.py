"""Values of a measurement on the expected path and on named departures from it.

The numerical part of the scoring. The expected values come from the same program that
wrote the expected answers (``tasks/independent.py``: the two published
packages, called directly; neither the framework nor R). A *departure* is one
thing done otherwise than the method requires — the globe reading taken as
Tmrt, the wind used at the wrong height, a default in place of a declared
value, automatic clothing, no replacement at the lower limit of UTCI. When a
value of a run does not agree with the expected one, the departures that
reproduce it say which requirement was not met; when none does, the rules
leave the question open.

"Agrees" means that both numbers are equal after ``round(value, 1)``.
"""

from __future__ import annotations

import functools
import math
import warnings
from typing import Any

import biometeo
from pythermalcomfort.models import pet_steady, utci
from pythermalcomfort.utilities import mean_radiant_tmp

from tasks import independent as ind

#: The documented defaults of a declaration that is not stated (clause C-6).
DEFAULTS = {"wind_height": 1.1, "sensor_height": 1.1, "globe_diameter": 0.15, "globe_emissivity": 0.95}


def one(x: float) -> float:
    return round(float(x), 1)


def agree(run_values: list[float], targets: list[float]) -> bool:
    """Every value of the run is, to one decimal, one of the target values."""
    wanted = {one(t) for t in targets if t is not None and math.isfinite(t)}
    return bool(run_values) and all(one(v) in wanted for v in run_values)


def agree_as_written(run_values: list[float], decimals: list[int] | None, targets: list[float]) -> tuple[bool, bool]:
    """(agrees, agrees only at the precision the run wrote).

    The rule of ``agree`` first. A run that writes a value to two or more decimals
    can fail it for a value it computed correctly — 38.7469 written as 38.75
    rounds to 38.8, the expected value to 38.7. Such a value is the expected
    one at the precision it is written with; it is counted as agreeing and the
    case is flagged, so that the number of them can be reported.
    """
    if agree(run_values, targets):
        return True, False
    if not run_values or not decimals:
        return False, False
    wanted = [t for t in targets if t is not None and math.isfinite(t)]
    ok = all(one(v) in {one(t) for t in wanted}
             or (p >= 2 and any(abs(round(t, p) - v) < 1e-9 for t in wanted))
             for v, p in zip(run_values, decimals))
    return ok, ok


def _quiet(fn, *args: Any, **kw: Any) -> float | None:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            out = float(fn(*args, **kw))
    except Exception:                                   # a package refusing its input
        return None
    return out if math.isfinite(out) else None


def tmrt_paths(resolved: dict[str, Any]) -> dict[str, float | None]:
    """Tmrt of a resolved measurement: ``expected`` and the departures that differ from it."""
    if "tg" not in resolved:
        return {"expected": float(resolved["Tmrt"])}
    ta, tg, v = float(resolved["Ta"]), float(resolved["tg"]), float(resolved["v"])
    d, e = float(resolved["globe_diameter"]), float(resolved["globe_emissivity"])
    w = ind.winds(v, float(resolved["wind_height"]), float(resolved["sensor_height"]))

    def globe(speed: float, diameter: float = d, emissivity: float = e, standard: str = "ISO") -> float | None:
        return _quiet(mean_radiant_tmp, tg=tg, tdb=ta, v=speed, d=diameter, emissivity=emissivity,
                      standard=standard)

    paths = {
        "expected": globe(w.at_globe),
        "the globe reading taken as Tmrt": tg,
        "the wind as measured, not at the height of the globe": globe(v),
        "the 10 m wind in the globe conversion": globe(w.at_10),
        "the 1.1 m wind in the globe conversion": globe(w.at_1p1),
        "the default globe diameter (0.15 m)": globe(w.at_globe, diameter=DEFAULTS["globe_diameter"]),
        "the default emissivity (0.95)": globe(w.at_globe, emissivity=DEFAULTS["globe_emissivity"]),
        "both defaults of the globe": globe(w.at_globe, diameter=DEFAULTS["globe_diameter"],
                                            emissivity=DEFAULTS["globe_emissivity"]),
        "another globe equation (the package default, mixed convection)":
            globe(w.at_globe, standard="Mixed Convection"),
    }
    expected = paths["expected"]
    return {name: value for name, value in paths.items()
            if name == "expected" or (value is not None and expected is not None and one(value) != one(expected))}


@functools.lru_cache(maxsize=200_000)
def _indices(ta: float, rh: float, tmrt: float, v_pet: float, v_utci: float, person: tuple,
             clo_auto: bool, person_defaults: bool, replace: bool) -> dict[str, Any]:
    icl, work, ht, mbody, age, sex, pos = person
    vp = ind.vapour_pressure(ta, rh)
    common = dict(Ta=ta, VP=vp, Tmrt=tmrt, v=v_pet, icl=icl, work=work, ht=ht, mbody=mbody, age=age,
                  sex=ind._SEX_CODE[sex], pos=ind._POS_CODE[pos])
    out: dict[str, Any] = {"mPET": [], "PET": [], "UTCI": [], "utci_not_computed": None}
    mpet = _quiet(lambda: biometeo.mPET(**common, clo_auto=clo_auto)["mPET"])
    out["mPET"] = [mpet] if mpet is not None else []
    pet_b = _quiet(lambda: biometeo.PET(**common)["PET_v"])
    person_kw = {} if person_defaults else dict(age=age, sex=sex, weight=mbody, height=ht)
    pet_p = _quiet(lambda: pet_steady(tdb=ta, tr=tmrt, v=v_pet, rh=rh, met=ind.PET_STEADY_MET_FOR_80_W,
                                      clo=icl, position=pos, **person_kw).pet) if work == 80 else None
    out["PET"] = [x for x in ((None if person_defaults else pet_b), pet_p) if x is not None]
    v10, rh_used = v_utci, rh
    if replace:
        v10 = max(v10, ind.UTCI_WIND_LOWER)
        rh_used = max(rh, ind.UTCI_RH_LOWER)
        out["utci_not_computed"] = ind.utci_limit(ta, rh_used, tmrt, v10)
    if out["utci_not_computed"] is None:
        u_b = _quiet(biometeo.UTCI, Ta=ta, VP=ind.vapour_pressure(ta, rh_used), Tmrt=tmrt, v=v10)
        u_p = _quiet(lambda: utci(tdb=ta, tr=tmrt, v=v10, rh=rh_used, limit_inputs=replace,
                                  round_output=False).utci)
        out["UTCI"] = [x for x in (u_b, u_p) if x is not None]
    return out


def index_paths(resolved: dict[str, Any], tmrt: float) -> dict[str, dict[str, Any]]:
    """Index values for one Tmrt: ``expected`` and the departures, each with all its values."""
    ta, rh, v = float(resolved["Ta"]), float(resolved["RH"]), float(resolved["v"])
    w = ind.winds(v, float(resolved["wind_height"]), float(resolved["sensor_height"]))
    p = {**ind.REFERENCE_PERSON, **{k: resolved[k] for k in ind.REFERENCE_PERSON if k in resolved}}
    person = (p["icl"], p["work"], p["ht"], p["mbody"], p["age"], str(p["sex"]), str(p["pos"]))

    def at(v_pet: float = w.at_1p1, v_utci: float = w.at_10, *, clo_auto: bool = False,
           person_defaults: bool = False, replace: bool = True) -> dict[str, Any]:
        return _indices(ta, rh, round(float(tmrt), 6), float(v_pet), float(v_utci), person,
                        clo_auto, person_defaults, replace)

    return {
        "expected": at(),
        "the wind as measured, not at the height the index needs": at(v_pet=v, v_utci=v),
        "the 10 m wind for PET and mPET": at(v_pet=w.at_10),
        "the 1.1 m wind for UTCI": at(v_utci=w.at_1p1),
        "automatic clothing in mPET": at(clo_auto=True),
        "the package's own person in PET": at(person_defaults=True),
        "no replacement at the lower limit of UTCI": at(replace=False),
        "the wind as measured and no replacement at the lower limit of UTCI": at(v_utci=v, replace=False),
    }


#: Which departures can explain which quantity.
DEPARTURES = {
    "mPET": ("the wind as measured, not at the height the index needs", "the 10 m wind for PET and mPET",
             "automatic clothing in mPET"),
    "PET": ("the wind as measured, not at the height the index needs", "the 10 m wind for PET and mPET",
            "the package's own person in PET"),
    "UTCI": ("the wind as measured, not at the height the index needs", "the 1.1 m wind for UTCI",
             "no replacement at the lower limit of UTCI",
             "the wind as measured and no replacement at the lower limit of UTCI"),
}


def explain(quantity: str, run_values: list[float], resolved: dict[str, Any],
            tmrts: list[float], decimals: list[int] | None = None) -> dict[str, Any]:
    """Whether the values of a run agree with the expected path, and if not, which departure they fit."""
    expected: list[float] = []
    by_departure: dict[str, list[float]] = {}
    for tmrt in tmrts:
        paths = index_paths(resolved, tmrt)
        expected += paths["expected"][quantity]
        for name in DEPARTURES[quantity]:
            by_departure.setdefault(name, []).extend(paths[name][quantity])
    agrees, by_precision = agree_as_written(run_values, decimals, expected)
    fits = [] if agrees else sorted(name for name, values in by_departure.items()
                                    if values and agree_as_written(run_values, decimals, values)[0])
    return {"agrees": agrees, "agrees_only_as_written": by_precision,
            "expected": sorted({one(x) for x in expected}), "fits": fits}


# --------------------------------------------------------------------------- combinations of departures
# For a value that does not agree and fits no single departure. Here such a
# value is tried against combinations — a Tmrt (the expected one, each departure of the globe
# conversion, the one the run reports), a wind (converted by the backend, by another profile,
# as measured, at the other height) and a variant (declared person or not; replacement at the
# lower limit of UTCI or not). The combinations a value fits say what was done; a requirement
# is met when every one of them does what it asks, not met when none does.

POWER_EXPONENTS = (1 / 7, 0.2, 0.25, 0.3)
ROUGHNESS_LENGTHS = (0.03, 0.1, 0.5, 0.8, 1.0)


def other_profiles(v: float, measured_at: float, wanted_at: float) -> list[float]:
    """The wind at another height by profiles other than the backend's own."""
    if abs(measured_at - wanted_at) < 1e-9 or v <= 0:
        return []
    out = [v * (wanted_at / measured_at) ** a for a in POWER_EXPONENTS]
    out += [v * math.log(wanted_at / z0) / math.log(measured_at / z0) for z0 in ROUGHNESS_LENGTHS
            if min(measured_at, wanted_at) > z0 * 1.05]
    return out


def winds_for(resolved: dict[str, Any], height: str, others: bool) -> list[tuple[str, float]]:
    """(kind, speed) of the winds a run may have used where the wind at ``height`` is asked for."""
    v, measured = float(resolved["v"]), float(resolved["wind_height"])
    w = ind.winds(v, measured, float(resolved["sensor_height"]))
    wanted, right, wrong_name, wrong = ((1.1, w.at_1p1, "at 10 m", w.at_10) if height == "1.1"
                                        else (10.0, w.at_10, "at 1.1 m", w.at_1p1))
    out = [(f"at {height} m (the backend's conversion)", right)]
    if abs(measured - wanted) > 1e-9:
        out.append(("as measured", v))
        if abs(wrong - v) > 1e-9:
            out.append((wrong_name, wrong))
        if others:
            out += [(f"at {height} m (another profile)", x) for x in other_profiles(v, measured, wanted)]
    return out


@functools.lru_cache(maxsize=500_000)
def _one(quantity: str, ta: float, rh: float, tmrt: float, v: float, person: tuple, variant: bool) -> tuple[float, ...]:
    icl, work, ht, mbody, age, sex, pos = person
    vp = ind.vapour_pressure(ta, rh)
    common = dict(Ta=ta, VP=vp, Tmrt=tmrt, v=v, icl=icl, work=work, ht=ht, mbody=mbody, age=age,
                  sex=ind._SEX_CODE[sex], pos=ind._POS_CODE[pos])
    if quantity == "mPET":                                   # variant: automatic clothing
        got = [_quiet(lambda: biometeo.mPET(**common, clo_auto=variant)["mPET"])]
    elif quantity == "PET":                                  # variant: the package's own person
        kw = {} if variant else dict(age=age, sex=sex, weight=mbody, height=ht)
        got = [None if variant else _quiet(lambda: biometeo.PET(**common)["PET_v"]),
               _quiet(lambda: pet_steady(tdb=ta, tr=tmrt, v=v, rh=rh, met=ind.PET_STEADY_MET_FOR_80_W, clo=icl,
                                         position=pos, **kw).pet) if work == 80 else None]
    else:                                                    # variant: no replacement at the lower limit
        v10, rh_used = (v, rh) if variant else (max(v, ind.UTCI_WIND_LOWER), max(rh, ind.UTCI_RH_LOWER))
        if not variant and ind.utci_limit(ta, rh_used, tmrt, v10) is not None:
            return ()
        got = [_quiet(biometeo.UTCI, Ta=ta, VP=ind.vapour_pressure(ta, rh_used), Tmrt=tmrt, v=v10),
               _quiet(lambda: utci(tdb=ta, tr=tmrt, v=v10, rh=rh_used, limit_inputs=not variant, round_output=False).utci)]
    return tuple(x for x in got if x is not None)


VARIANT = {"mPET": ("the declared clothing", "automatic clothing"),
           "PET": ("the declared person", "the package's own person"),
           "UTCI": ("the lower limit observed", "no replacement at the lower limit")}


def explanations(resolved: dict[str, Any], values: dict[str, tuple[float, int | None]],
                 tmrts: dict[str, float]) -> list[dict[str, str]]:
    """What a run may have done, given the one value it hands over for each index.

    A run computes its indices from one Tmrt. An explanation is a Tmrt, a wind at 1.1 m under
    which mPET and PET both fit (each with one of its variants), and a wind at 10 m under which
    UTCI fits. The winds a backend conversion, the reading as measured or the other height give
    are tried first; other profiles only for an index that fits none of them. Returned: every
    explanation, as the names of what it consists of; none when the values fit nothing together.
    """
    ta, rh = float(resolved["Ta"]), float(resolved["RH"])
    p = {**ind.REFERENCE_PERSON, **{k: resolved[k] for k in ind.REFERENCE_PERSON if k in resolved}}
    person = (p["icl"], p["work"], p["ht"], p["mbody"], p["age"], str(p["sex"]), str(p["pos"]))

    def fits(quantity: str, tmrt: float, speed: float) -> list[str]:
        value, decimals = values[quantity]
        out = []
        for flag in (False, True):
            got = _one(quantity, ta, rh, round(float(tmrt), 6), round(float(speed), 6), person, flag)
            if got and agree_as_written([value], None if decimals is None else [decimals], list(got))[0]:
                out.append(VARIANT[quantity][int(flag)])
        return out

    def side(names: tuple[str, ...], height: str) -> dict[str, list[dict[str, str]]]:
        """Per Tmrt: the (wind, variants) under which every delivered index of ``names`` fits."""
        asked = [q for q in names if q in values]
        found: dict[str, list[dict[str, str]]] = {}
        if not asked:
            return {name: [{}] for name in tmrts}
        for others in (False, True):
            for name, tmrt in tmrts.items():
                for kind, speed in winds_for(resolved, height, others):
                    if others and "another profile" not in kind:
                        continue
                    per = [fits(q, tmrt, speed) for q in asked]
                    if all(per):
                        for combo in _product(per):
                            found.setdefault(name, []).append({f"wind at {height} m": kind, **dict(zip(asked, combo))})
            if found:
                break
        return found

    low, high = side(("mPET", "PET"), "1.1"), side(("UTCI",), "10")
    out = []
    for name in tmrts:
        for a in low.get(name, []):
            for b in high.get(name, []):
                entry = {"tmrt": name, **a, **b}
                if entry not in out:
                    out.append(entry)
    return out


def _product(lists: list[list[str]]) -> list[tuple[str, ...]]:
    out: list[tuple[str, ...]] = [()]
    for one in lists:
        out = [x + (y,) for x in out for y in one]
    return out
