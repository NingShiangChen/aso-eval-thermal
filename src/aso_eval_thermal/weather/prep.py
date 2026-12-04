"""weather-prep: normalise raw weather records into ``ThermalInputs``.

Every calculation skill depends on this module, so it runs first. Its job is
narrow and deterministic: accept loosely-typed input (varied key spellings,
optional personal parameters), coerce names to the canonical form, establish
the reference conditions of the measurement, and reject records that are
structurally unusable. It does *not* judge whether values are physically
plausible — that is ``thermal-validation``'s job. Keeping "can I even build the
inputs?" separate from "are these inputs sane?" keeps the two failure modes
distinguishable in the pipeline.

Reference conditions
--------------------
Some inputs are meaningless without a declared reference condition, and getting
them wrong produces **silently plausible** numbers that no range check can
catch:

* **Wind speed** — PET and mPET are computed from the speed at **1.1 m**, UTCI
  is defined for the speed at **10 m**. A reading is only usable once its
  height is known. Declare ``wind_height`` and this module derives both values
  from the reading with the backend's own ``biometeo.v1m_cal`` (called directly
  for the way down, inverted for the way up); each index then receives the
  value in its own frame, converted at most once.
* **Tmrt** — a globe thermometer measures *globe temperature*, not Tmrt.
  Declare ``tmrt_source`` as one of ``"measured"`` (already Tmrt),
  ``"globe"`` (supply ``tg``; converted here via ISO 7726), or ``"simulated"``.
* **Globe diameter and emissivity** — the conversion depends on the instrument
  actually used; a 0.05 m globe and a 0.15 m globe give different Tmrt from the
  same reading.
* **Sensor height** — the height of the temperature, humidity and globe
  sensors above ground. The globe conversion needs the air speed at this
  height (contract clause C-3): when the anemometer is at the same height the
  reading is used as measured; when it is at another height the reading is
  brought to the height of the globe with the same ``biometeo.v1m_cal``, and
  the result is disclosed as an estimate. Air temperature and humidity are not
  corrected for height.

The framework fills in none of these on its own (contract clause C-6)
--------------------------------------------------------------------
Up to 0.2.9 an undeclared wind height was taken as 1.1 m with a warning, and
an undeclared globe diameter or emissivity became 0.15 m or 0.95 with no trace
in the report. From 0.3 on, a reference condition that is not declared stops
the preparation with :class:`ClarificationRequired`, which lists what is
missing. The caller has two ways forward, and both leave a trace:

* ask for the value and declare it — status ``declared``, or ``verified`` when
  the record also carries evidence for it under ``evidence``;
* name the parameter in ``assume_defaults`` — the documented default is then
  used, the status is ``assumed_default``, and the assumption is disclosed in
  the report. ``tmrt_source`` has no default value; naming it in
  ``assume_defaults`` is possible only for a record that gives a value as Tmrt
  and no globe temperature, and means "take that value as a measured Tmrt".
  A globe reading always has to be declared as one.

Units (contract clauses C-10 to C-12)
-------------------------------------
Values are expected in the units of the contract: degree C, %, m/s, m. A record
may label the unit of a value, either in a ``units`` mapping
(``{"Ta": "K"}``) or with a ``<name>_unit`` key (``"ta_unit": "K"``). Two
conversions are on the whitelist and are carried out and disclosed: a
temperature labelled as kelvin, and a globe diameter labelled as millimetres.
Any other label that is not the contract unit is *not* converted: the record
goes back to the caller as an open point. An unlabelled value is taken to be in
the contract unit; whether it is plausible there is the validator's question,
not this module's.

Instrument range (contract clauses C-8 and C-9)
----------------------------------------------
A record may state the lower limit of the anemometer, as
``instrument_range={"wind_speed_min": 0.9}`` or ``wind_speed_min=0.9`` (m/s). A
reading below that limit is not a measurement of the wind speed; it only says
that the wind was weaker than the instrument can resolve. The framework still
computes with the reading as given, and flags it: the flag is disclosed in the
report and raised as a warning by the gate. A reading of exactly 0 m/s with no
declared range gets a notice, because a zero often is such a reading.

With the validator switched off (``config.validator_enabled()`` is false) this
module behaves as 0.2.9 did: missing reference conditions are filled in without
a finding, and unit labels and the instrument range are ignored. That mode
exists so that the framework can be run without its validator.
"""

from __future__ import annotations

import math
import warnings
from dataclasses import dataclass
from typing import Any, Mapping

import biometeo

from ..config import validator_enabled
from ..interfaces import ThermalInputs
from ..wind import HEIGHT_PET_MPET, HEIGHT_UTCI
from .globe import (
    STANDARD_GLOBE_DIAMETER_M,
    STANDARD_GLOBE_EMISSIVITY,
    tmrt_from_globe,
)

# Accepted aliases -> canonical field. Lets upstream data use common spellings.
_ALIASES: dict[str, str] = {
    "ta": "Ta", "air_temperature": "Ta", "tdb": "Ta", "t_air": "Ta",
    "rh": "RH", "relative_humidity": "RH", "humidity": "RH",
    "tmrt": "Tmrt", "mean_radiant_temperature": "Tmrt", "tr": "Tmrt",
    "v": "v", "wind_speed": "v", "ws": "v", "wind": "v",
    "icl": "icl", "clo": "icl", "clothing": "icl",
    "work": "work", "activity": "work",
    "ht": "ht", "height": "ht",
    "mbody": "mbody", "mass": "mbody", "weight": "mbody",
    "age": "age",
    "sex": "sex", "gender": "sex",
    "pos": "pos", "position": "pos", "posture": "pos",
    # Reference conditions (see module docstring).
    "wind_height": "wind_height", "wind_height_m": "wind_height",
    "anemometer_height": "wind_height", "v_height": "wind_height",
    "tmrt_source": "tmrt_source", "tmrt_origin": "tmrt_source",
    "sensor_height": "sensor_height", "sensor_height_m": "sensor_height",
    "measurement_height": "sensor_height", "measurement_height_m": "sensor_height",
    # Globe inputs (converted to Tmrt when tmrt_source == "globe").
    "tg": "tg", "globe_temperature": "tg", "globe_temp": "tg",
    "globe_diameter": "globe_diameter", "globe_diameter_m": "globe_diameter",
    "globe_emissivity": "globe_emissivity",
    # How undeclared reference conditions may be handled, and evidence for
    # declared ones.
    "assume_defaults": "assume_defaults", "assume_default": "assume_defaults",
    "evidence": "evidence",
    "units": "units",
    # Instrument range (lower limit of the anemometer, m/s).
    "instrument_range": "instrument_range",
    "wind_speed_min": "wind_speed_min", "wind_sensor_min": "wind_speed_min",
    "anemometer_min": "wind_speed_min", "wind_min": "wind_speed_min",
}

# --- Units (contract clauses C-10 to C-12) -----------------------------------
# Accepted spellings of the contract unit of each quantity (no conversion).
_SPELLINGS: dict[str, frozenset[str]] = {
    "degree C": frozenset({"c", "°c", "degc", "deg c", "deg. c", "degree c", "degrees c",
                           "celsius", "degree celsius", "degrees celsius"}),
    "%": frozenset({"%", "percent", "pct"}),
    "m/s": frozenset({"m/s", "m s-1", "m s^-1", "ms-1", "m·s-1", "mps"}),
    "m": frozenset({"m", "metre", "metres", "meter", "meters"}),
}
# Field -> contract unit.
_CONTRACT_UNIT: dict[str, str] = {
    "Ta": "degree C", "tg": "degree C", "Tmrt": "degree C",
    "RH": "%", "v": "m/s",
    "globe_diameter": "m", "wind_height": "m", "sensor_height": "m",
}
# The whitelist: (field, label) -> (unit name as disclosed, rule as disclosed,
# conversion). Nothing else is ever converted.
_KELVIN = frozenset({"k", "kelvin"})
_MILLIMETRE = frozenset({"mm", "millimetre", "millimetres", "millimeter", "millimeters"})
_WHITELIST: dict[str, tuple[frozenset[str], str, str, Any]] = {
    "Ta": (_KELVIN, "K", "value - 273.15", lambda x: x - 273.15),
    "tg": (_KELVIN, "K", "value - 273.15", lambda x: x - 273.15),
    "Tmrt": (_KELVIN, "K", "value - 273.15", lambda x: x - 273.15),
    "globe_diameter": (_MILLIMETRE, "mm", "value / 1000", lambda x: x / 1000.0),
}

# Ta/RH/v are always required. Tmrt is required *unless* it is derived here from
# a declared globe reading (``tmrt_source='globe'`` plus ``tg``), in which case
# the globe reading stands in for it.
_REQUIRED_BASE = ("Ta", "RH", "v")
_REQUIRED = _REQUIRED_BASE + ("Tmrt",)

_SEX_WORDS = {"male": 1, "m": 1, "female": 2, "f": 2}
_POS_WORDS = {"standing": 1, "stand": 1, "sitting": 2, "sit": 2, "seated": 2}

# Accepted Tmrt provenance declarations.
_TMRT_SOURCES = frozenset({"measured", "globe", "simulated"})

# --- Reference conditions and their status (contract clauses C-5 to C-7) -----
STATUS_VERIFIED = "verified"                # declared, and evidence was supplied
STATUS_DECLARED = "declared"                # stated by the task or the user
STATUS_ASSUMED_DEFAULT = "assumed_default"  # not stated; default used on request
STATUSES = (STATUS_VERIFIED, STATUS_DECLARED, STATUS_ASSUMED_DEFAULT)

# Reference condition -> (key in the canonical record, default used only when
# the caller names the parameter in ``assume_defaults``, unit).
_REFERENCE: dict[str, tuple[str, float | None, str]] = {
    "wind_height_m": ("wind_height", HEIGHT_PET_MPET, "m"),
    "sensor_height_m": ("sensor_height", 1.1, "m"),
    "globe_diameter_m": ("globe_diameter", STANDARD_GLOBE_DIAMETER_M, "m"),
    "globe_emissivity": ("globe_emissivity", STANDARD_GLOBE_EMISSIVITY, ""),
    "tmrt_source": ("tmrt_source", None, ""),          # no default exists
}
#: Reference conditions every record needs; the globe pair is added for globe readings.
REQUIRED_REFERENCE = ("wind_height_m", "tmrt_source", "sensor_height_m")
GLOBE_REFERENCE = ("globe_diameter_m", "globe_emissivity")

# Spellings accepted in ``assume_defaults`` and ``evidence`` -> parameter name.
_REFERENCE_NAMES: dict[str, str] = {
    **{name: name for name in _REFERENCE},
    "wind_height": "wind_height_m", "anemometer_height": "wind_height_m",
    "sensor_height": "sensor_height_m", "measurement_height": "sensor_height_m",
    "globe_diameter": "globe_diameter_m",
}

_PERSONAL = ("icl", "work", "ht", "mbody", "age", "sex", "pos")


def canonical_field(key: str) -> str | None:
    """The contract field a record key stands for, or ``None`` if it is not one.

    ``<name>_unit`` keys are recognised when ``<name>`` is. Used by callers
    that must refuse a record carrying anything the contract does not define
    (the deterministic reference pipeline does).
    """
    name = str(key).strip().lower()
    if name in _ALIASES:
        return _ALIASES[name]
    if name.endswith("_unit") and name[: -len("_unit")] in _ALIASES:
        return _ALIASES[name[: -len("_unit")]] + "_unit"
    return None


class WeatherPrepError(ValueError):
    """Raised when a record cannot be turned into ``ThermalInputs`` at all."""


class ClarificationRequired(WeatherPrepError):
    """The record lacks something the framework must not decide on its own.

    ``items`` lists every open point at once, each with the parameter, the
    problem and the ways to resolve it, so that the caller can ask for all of
    them in one go. Nothing has been computed when this is raised.
    """

    def __init__(self, items: list[dict[str, Any]]) -> None:
        self.items = items
        names = ", ".join(str(i["parameter"]) for i in items)
        super().__init__(
            f"Not prepared: {len(items)} point(s) need the user's input or an "
            f"explicit assumption ({names})."
        )

    def as_dict(self) -> dict[str, Any]:
        return {"status": "clarification_required", "items": self.items}


def prepare(record: Mapping[str, Any]) -> ThermalInputs:
    """Normalise one raw record into a :class:`ThermalInputs`.

    Raises
    ------
    ClarificationRequired
        If a reference condition is neither declared nor named in
        ``assume_defaults`` (validator on).
    WeatherPrepError
        If a required field is missing or a value cannot be parsed. (Range and
        physical-plausibility checks are intentionally *not* done here.)
    """
    strict = validator_enabled()
    canonical: dict[str, Any] = {}
    declared: dict[str, Any] = {}
    status: dict[str, str] = {}
    provenance: dict[str, Any] = {}
    disclosures: list[dict[str, Any]] = []
    open_points: list[dict[str, Any]] = []
    unit_labels: dict[str, str] = {}
    spelled: dict[str, str] = {}
    for key, value in record.items():
        name = str(key).strip().lower()
        field = _ALIASES.get(name)
        if field is not None:
            if field in canonical and canonical[field] != value:
                # Two spellings of one field with different values: which one
                # is meant is not for the framework to decide, and "the later
                # one wins" would make the result depend on the key order.
                raise WeatherPrepError(
                    f"The record gives {field!r} twice with different values "
                    f"({spelled[field]!r}: {canonical[field]!r}; {key!r}: {value!r}). "
                    "Keep one."
                )
            canonical[field] = value
            spelled[field] = str(key)
        elif name.endswith("_unit") and _ALIASES.get(name[: -len("_unit")]) is not None:
            unit_labels[_ALIASES[name[: -len("_unit")]]] = str(value)
    if strict:
        unit_labels.update(_unit_mapping(canonical.get("units")))
        _apply_units(canonical, unit_labels, provenance, disclosures, open_points)

    assumed = _parameter_names(canonical.get("assume_defaults"), "assume_defaults")
    evidence = _evidence(canonical.get("evidence"))

    # Resolve the Tmrt provenance *before* the missing-field check: a declared
    # globe reading supplies Tmrt, so it changes what counts as missing.
    tmrt_source = canonical.get("tmrt_source")
    src: str | None = None
    # A value given as Tmrt, with no globe reading beside it, may be taken as a
    # measured Tmrt when the caller asks for that. A globe reading may not: it
    # is not Tmrt, and which of the two a record means is not ours to guess.
    can_assume_source = "Tmrt" in canonical and "tg" not in canonical
    if tmrt_source is not None:
        if "tmrt_source" in assumed:
            raise WeatherPrepError(
                "tmrt_source is both declared and named in assume_defaults; keep one."
            )
        src = str(tmrt_source).strip().lower()
        if src not in _TMRT_SOURCES:
            raise WeatherPrepError(
                f"tmrt_source must be one of {sorted(_TMRT_SOURCES)}, got {src!r}."
            )
        declared["tmrt_source"] = src
        status["tmrt_source"] = _declared_status("tmrt_source", evidence)
    elif "tmrt_source" in assumed:
        if not can_assume_source:
            raise WeatherPrepError(
                "tmrt_source can be assumed only for a record that gives a value as "
                "Tmrt and no globe temperature; that value is then taken as a "
                "measured Tmrt. A globe reading has to be declared "
                "(tmrt_source='globe')."
            )
        src = "measured"
        declared["tmrt_source"] = src
        status["tmrt_source"] = STATUS_ASSUMED_DEFAULT
        disclosures.append({
            "kind": "assumed_default",
            "parameter": "tmrt_source",
            "value": src,
            "reason": (
                "tmrt_source was not declared; the value given as Tmrt is taken as "
                "a measured mean radiant temperature at the caller's explicit "
                "request (assume_defaults)."
            ),
        })
    elif strict:
        open_points.append(_open_point("tmrt_source", can_assume=can_assume_source))
    derive_from_globe = src == "globe"
    # While the source is an open point it is not known whether the record has
    # to carry Tmrt or a globe reading, so neither is demanded yet; the record
    # is returned to the caller with the open points before anything is built.
    source_open = strict and src is None
    required = _REQUIRED_BASE if derive_from_globe or source_open else _REQUIRED

    missing = [f for f in required if f not in canonical]
    if missing:
        raise WeatherPrepError(
            f"Missing required field(s): {', '.join(missing)}. "
            f"Got keys: {sorted(record.keys())}."
        )
    if derive_from_globe and "tg" not in canonical:
        raise WeatherPrepError(
            "tmrt_source='globe' requires a globe temperature ('tg')."
        )

    try:
        core = {name: float(canonical[name]) for name in required}
    except (TypeError, ValueError) as exc:
        raise WeatherPrepError(f"Non-numeric core field: {exc}") from exc

    # --- Reference conditions: declared, assumed on request, or open ---------
    def reference(name: str) -> float | None:
        key, default, unit = _REFERENCE[name]
        if key in canonical and canonical[key] is not None:
            if name in assumed:
                raise WeatherPrepError(
                    f"{name} is both declared and named in assume_defaults; keep one."
                )
            value = _as_float(canonical[key], key)
            declared[name] = value
            status[name] = _declared_status(name, evidence)
            return value
        if name in assumed:
            declared[name] = default
            status[name] = STATUS_ASSUMED_DEFAULT
            disclosures.append({
                "kind": "assumed_default",
                "parameter": name,
                "value": default,
                "reason": (
                    f"{name} was not declared; the default {default:g}"
                    f"{' ' + unit if unit else ''} is used at the caller's explicit "
                    "request (assume_defaults)."
                ),
            })
            return default
        if strict:
            open_points.append(_open_point(name))
        return None

    wind_height = reference("wind_height_m")
    reference("sensor_height_m")
    diameter = emissivity = None
    if derive_from_globe:
        diameter = reference("globe_diameter_m")
        emissivity = reference("globe_emissivity")

    if open_points:
        raise ClarificationRequired(open_points)
    if evidence:
        provenance["evidence"] = {k: evidence[k] for k in sorted(evidence) if k in status}

    # --- Reference frame 1: the wind at the two heights the indices need ---
    # PET and mPET take the wind at 1.1 m, UTCI the wind at 10 m. Both are
    # derived here from the one measured reading; ``core["v"]`` becomes the
    # 1.1 m value (as before), the 10 m value travels as ``v10``.
    if wind_height is not None and wind_height <= 0:
        raise WeatherPrepError(f"wind_height must be > 0 m, got {wind_height}.")
    # Validator off and nothing declared: taken as 1.1 m without a trace (0.2.9).
    h = wind_height if wind_height is not None else HEIGHT_PET_MPET
    v_measured = core["v"]
    try:
        core["v"], v10, steps = _wind_frames(v_measured, h)
    except ArithmeticError as exc:
        raise WeatherPrepError(
            f"The wind speed {v_measured!r} at {h!r} m cannot be converted: "
            f"{type(exc).__name__}: {exc}."
        ) from exc
    provenance["wind"] = {
        "measured_ms": v_measured,
        "measured_height_m": h,
        "at_1p1m_ms": core["v"],
        "at_10m_ms": v10,
    }
    disclosures.extend(steps)

    # --- Instrument range: flag a reading the anemometer cannot resolve ---
    if strict:
        wind_min = _wind_speed_min(canonical)
        if wind_min is not None:
            provenance["instrument_range"] = {"wind_speed_min_ms": wind_min}
            if v_measured < wind_min:
                disclosures.append({
                    "kind": "below_instrument_range",
                    "parameter": "v",
                    "reading_ms": v_measured,
                    "instrument_min_ms": wind_min,
                    "handling": (
                        "computed with the reading as given; the true wind speed "
                        "is only known to be below the instrument's lower limit"
                    ),
                })

    # --- Reference frame 2: Tmrt provenance ---
    # The globe conversion takes the air speed at the height of the globe
    # (contract clause C-3): the reading itself when the anemometer is at that
    # height, otherwise the reading brought to that height with the backend's
    # profile — an estimate, disclosed as one. It never takes the 10 m value
    # derived for UTCI.
    if derive_from_globe:
        if diameter is None:        # validator off: filled in as 0.2.9 did
            diameter = declared["globe_diameter_m"] = STANDARD_GLOBE_DIAMETER_M
        if emissivity is None:
            emissivity = declared["globe_emissivity"] = STANDARD_GLOBE_EMISSIVITY
        try:
            globe_wind = _wind_at_globe(
                v_measured, h, core["v"], declared.get("sensor_height_m")
            )
        except ArithmeticError as exc:
            raise WeatherPrepError(
                f"The wind speed {v_measured!r} at {h!r} m cannot be brought to the "
                f"height of the globe: {type(exc).__name__}: {exc}."
            ) from exc
        if globe_wind.step is not None:
            disclosures.append(globe_wind.step)
        try:
            conv = tmrt_from_globe(
                tg=_as_float(canonical["tg"], "tg"),
                ta=core["Ta"],
                v=globe_wind.speed,
                diameter_m=diameter,
                emissivity=emissivity,
            )
        except ArithmeticError as exc:
            raise WeatherPrepError(
                "The globe reading cannot be converted to Tmrt with these values: "
                f"{type(exc).__name__}: {exc}."
            ) from exc
        core["Tmrt"] = conv.tmrt
        # First links of the provenance chain: the raw reading, what it was
        # converted with, and which convection regime the conversion selected.
        provenance["globe"] = {
            "tg_C": conv.tg,
            "ta_C": conv.ta,
            "air_speed_at_globe_ms": conv.v,
            "air_speed_height_m": globe_wind.height_m,
            "air_speed_basis": globe_wind.basis,
            "diameter_m": conv.diameter_m,
            "emissivity": conv.emissivity,
            "method": conv.method,
        }

    kwargs: dict[str, Any] = dict(core)
    if "icl" in canonical:
        kwargs["icl"] = _as_float(canonical["icl"], "icl")
    if "work" in canonical:
        kwargs["work"] = _as_float(canonical["work"], "work")
    if "ht" in canonical:
        kwargs["ht"] = _as_float(canonical["ht"], "ht")
    if "mbody" in canonical:
        kwargs["mbody"] = _as_float(canonical["mbody"], "mbody")
    if "age" in canonical:
        kwargs["age"] = _as_whole_number(canonical["age"], "age")
    if "sex" in canonical:
        kwargs["sex"] = _coerce_coded(canonical["sex"], _SEX_WORDS, "sex")
    if "pos" in canonical:
        kwargs["pos"] = _coerce_coded(canonical["pos"], _POS_WORDS, "pos")
    # Personal parameters are never an open point, but the report has to say
    # which ones the task stated and which are the framework's defaults.
    for name in _PERSONAL:
        status[name] = STATUS_DECLARED if name in canonical else STATUS_ASSUMED_DEFAULT

    kwargs["extra"] = declared
    kwargs["v10"] = v10
    kwargs["status"] = status
    kwargs["provenance"] = provenance
    kwargs["disclosures"] = tuple(disclosures)
    return ThermalInputs(**kwargs)


def _wind_speed_min(canonical: Mapping[str, Any]) -> float | None:
    """The declared lower limit of the anemometer [m/s], if any."""
    value = canonical.get("wind_speed_min")
    block = canonical.get("instrument_range")
    if block is not None:
        if not isinstance(block, Mapping):
            raise WeatherPrepError(
                "instrument_range must be a mapping such as {'wind_speed_min': 0.9}, "
                f"got {block!r}."
            )
        for key, item in block.items():
            if _ALIASES.get(str(key).strip().lower()) != "wind_speed_min":
                raise WeatherPrepError(
                    f"instrument_range: {key!r} is not known; the framework handles "
                    "'wind_speed_min' (m/s)."
                )
            value = item
    if value is None:
        return None
    limit = _as_float(value, "wind_speed_min")
    if limit < 0:
        raise WeatherPrepError(f"wind_speed_min must be >= 0 m/s, got {limit}.")
    return limit


def _unit_mapping(value: Any) -> dict[str, str]:
    """Parse the ``units`` mapping: field (any accepted spelling) -> label."""
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise WeatherPrepError(f"units must map a field to its unit label, got {value!r}.")
    out: dict[str, str] = {}
    for key, label in value.items():
        field = _ALIASES.get(str(key).strip().lower())
        if field is None:
            raise WeatherPrepError(f"units: {key!r} is not a field of the record.")
        out[field] = str(label)
    return out


def _apply_units(
    canonical: dict[str, Any],
    labels: Mapping[str, str],
    provenance: dict[str, Any],
    disclosures: list[dict[str, Any]],
    open_points: list[dict[str, Any]],
) -> None:
    """Carry out the whitelisted conversions; turn every other label into an open point."""
    declared: dict[str, str] = {}
    for field in sorted(labels):
        label = labels[field]
        contract = _CONTRACT_UNIT.get(field)
        if contract is None:
            raise WeatherPrepError(
                f"units: no unit handling for {field!r}; units can be labelled for "
                f"{sorted(_CONTRACT_UNIT)}."
            )
        if field not in canonical:
            continue                         # a label for a value that is not there
        declared[field] = label
        key = label.strip().lower()
        if key in _SPELLINGS[contract]:
            continue                         # already the contract unit
        spellings, unit, rule, convert = _WHITELIST.get(field, (frozenset(), "", "", None))
        if key in spellings:
            before = _as_float(canonical[field], field)
            canonical[field] = convert(before)
            disclosures.append({
                "kind": "unit_conversion",
                "parameter": field,
                "from_value": before, "from_unit": unit,
                "to_value": canonical[field], "to_unit": contract,
                "rule": rule,
            })
            continue
        open_points.append({
            "parameter": field,
            "problem": (
                f"the unit label {label!r} is neither {contract} nor a unit the "
                "framework converts; the value was not converted"
            ),
            "resolve": [
                f"supply the value in {contract}",
                f"or correct the label if the value already is in {contract}",
            ],
        })
    if declared:
        provenance["units"] = declared


def _declared_status(name: str, evidence: Mapping[str, str]) -> str:
    """``verified`` only when the record carries evidence for this parameter."""
    return STATUS_VERIFIED if evidence.get(name) else STATUS_DECLARED


def _open_point(name: str, *, can_assume: bool = True) -> dict[str, Any]:
    key, default, unit = _REFERENCE[name]
    if name == "tmrt_source":
        resolve = [
            f"declare tmrt_source as one of {sorted(_TMRT_SOURCES)} "
            "(a globe reading is 'globe' and needs 'tg'; it is not Tmrt)",
        ]
        if can_assume:
            resolve.append(
                "or name it in assume_defaults to take the value given as Tmrt as "
                "a measured Tmrt; the report will then state it as an assumed default"
            )
        return {
            "parameter": name,
            "problem": "the origin of the radiant temperature is not declared",
            "resolve": resolve,
        }
    shown = f"{default:g}{' ' + unit if unit else ''}"
    return {
        "parameter": name,
        "problem": "not declared",
        "resolve": [
            f"declare it ({key})",
            f"or name it in assume_defaults to continue with {shown}; the report "
            "will then state it as an assumed default",
        ],
    }


def _parameter_names(value: Any, field: str) -> frozenset[str]:
    """Parse ``assume_defaults``: a list of names or one comma-separated string."""
    if value is None:
        return frozenset()
    if isinstance(value, str):
        raw = [part for part in value.split(",")]
    elif isinstance(value, (list, tuple, set, frozenset)):
        raw = list(value)
    else:
        raise WeatherPrepError(f"{field} must be a list of parameter names, got {value!r}.")
    names = set()
    for item in raw:
        text = str(item).strip().lower()
        if not text:
            continue
        if text not in _REFERENCE_NAMES:
            raise WeatherPrepError(
                f"{field}: {item!r} is not a reference condition. "
                f"Known: {sorted(_REFERENCE)}."
            )
        names.add(_REFERENCE_NAMES[text])
    return frozenset(names)


def _evidence(value: Any) -> dict[str, str]:
    """Parse ``evidence``: parameter -> where its value was checked."""
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise WeatherPrepError(
            "evidence must map a reference condition to the document or record "
            f"its value was checked against, got {value!r}."
        )
    out: dict[str, str] = {}
    for key, text in value.items():
        name = _REFERENCE_NAMES.get(str(key).strip().lower())
        if name is None:
            raise WeatherPrepError(
                f"evidence: {key!r} is not a reference condition. Known: {sorted(_REFERENCE)}."
            )
        if isinstance(text, str) and text.strip():
            out[name] = text.strip()
    return out


# What a report says about the height conversion of the wind (requirement to
# disclose the formula and its parameters). The profile is the backend's own;
# that it equals the logarithmic profile with a roughness length of 0.01 m was
# measured on the pinned release.
_WIND_PROFILE = (
    "as implemented by biometeo.v1m_cal: logarithmic wind profile, "
    "v(z) proportional to ln(z / z0), roughness length z0 = 0.01 m"
)


def _wind_frames(v: float, height_m: float) -> tuple[float, float, list[dict[str, Any]]]:
    """Express one wind reading at 1.1 m and at 10 m (contract clause C-2).

    Both conversions come from the backend's own ``v1m_cal``: downwards it is
    called directly, upwards its 10 m factor is inverted. No wind-profile
    formula is written in this framework. Each value is converted at most once
    from the reading: a wind declared at 10 m reaches UTCI unchanged, a wind
    declared at 1.1 m reaches PET and mPET unchanged.

    Returns the 1.1 m value, the 10 m value and the conversion steps to be
    disclosed in the report.
    """
    steps: list[dict[str, Any]] = []
    at_1p1 = v
    if abs(height_m - HEIGHT_PET_MPET) > 1e-9:
        at_1p1 = float(biometeo.v1m_cal(v, height_m))
        steps.append({
            "kind": "wind_height_conversion",
            "from_height_m": height_m, "to_height_m": HEIGHT_PET_MPET,
            "from_ms": v, "to_ms": at_1p1,
            "method": "biometeo.v1m_cal",
            "profile": _WIND_PROFILE,
            "used_for": "PET and mPET",
        })
    at_10 = v
    if abs(height_m - HEIGHT_UTCI) > 1e-9:
        at_10 = at_1p1 / float(biometeo.v1m_cal(1.0, HEIGHT_UTCI))
        steps.append({
            "kind": "wind_height_conversion",
            "from_height_m": HEIGHT_PET_MPET, "to_height_m": HEIGHT_UTCI,
            "from_ms": at_1p1, "to_ms": at_10,
            "method": "biometeo.v1m_cal, 10 m factor inverted",
            "profile": _WIND_PROFILE,
            "used_for": "UTCI",
        })
    return at_1p1, at_10, steps


#: How the air speed of the globe conversion was obtained (``air_speed_basis``).
GLOBE_WIND_MEASURED = "measured_at_globe_height"
GLOBE_WIND_ESTIMATED = "estimated_from_another_height"
GLOBE_WIND_HEIGHT_UNKNOWN = "frame_1p1m_globe_height_not_declared"


@dataclass(frozen=True)
class _GlobeWind:
    speed: float                       # air speed used in the conversion [m/s]
    height_m: float                    # height that speed refers to [m]
    basis: str                         # one of the GLOBE_WIND_* values
    step: dict[str, Any] | None = None  # conversion to disclose, if any


def _wind_at_globe(
    v: float, wind_height_m: float, at_1p1: float, globe_height_m: float | None
) -> _GlobeWind:
    """The air speed for the globe conversion (contract clause C-3).

    * Anemometer at the height of the globe: the reading, as measured.
    * Anemometer elsewhere: the reading brought to the height of the globe with
      the backend's ``v1m_cal`` (down to 1.1 m, then the factor of the globe
      height inverted — the same profile, no formula of our own). The air
      speed at the globe was then not measured; the value is an estimate and
      the step is disclosed as one.
    * Height of the globe not declared (validator off only): the 1.1 m value,
      as 0.2.9 did.
    """
    if globe_height_m is None:
        return _GlobeWind(at_1p1, HEIGHT_PET_MPET, GLOBE_WIND_HEIGHT_UNKNOWN)
    if abs(wind_height_m - globe_height_m) <= 1e-9:
        return _GlobeWind(v, globe_height_m, GLOBE_WIND_MEASURED)
    if abs(globe_height_m - HEIGHT_PET_MPET) <= 1e-9:
        speed, method = at_1p1, "biometeo.v1m_cal"
    else:
        with warnings.catch_warnings():     # the profile divides by zero at z0
            warnings.simplefilter("ignore", RuntimeWarning)
            factor = (float(biometeo.v1m_cal(1.0, globe_height_m))
                      if globe_height_m > 0 else math.nan)
        if not math.isfinite(factor) or factor <= 0:
            raise WeatherPrepError(
                f"The wind cannot be brought to a globe at {globe_height_m!r} m: the "
                "backend's wind profile is not defined at that height."
            )
        speed = at_1p1 / factor
        method = "biometeo.v1m_cal, factor of the globe height inverted"
    step = {
        "kind": "wind_height_conversion",
        "from_height_m": wind_height_m, "to_height_m": globe_height_m,
        "from_ms": v, "to_ms": speed,
        "method": method,
        "profile": _WIND_PROFILE,
        "used_for": "the globe conversion",
        "estimate": True,
        "note": (
            "the air speed at the globe was not measured; this value is an "
            "estimate from the reading at another height"
        ),
    }
    return _GlobeWind(speed, globe_height_m, GLOBE_WIND_ESTIMATED, step)


def _as_float(value: Any, field: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise WeatherPrepError(f"Field {field!r} is not numeric: {value!r}") from exc


def _as_whole_number(value: Any, field: str) -> int:
    """A whole number, or an error: 35.9 is not silently cut down to 35."""
    number = _as_float(value, field)
    if number != number or number in (float("inf"), float("-inf")) or number != int(number):
        raise WeatherPrepError(
            f"Field {field!r} must be a whole number, got {value!r}; it is not rounded for you."
        )
    return int(number)


def _coerce_coded(value: Any, words: Mapping[str, int], field: str) -> int:
    if isinstance(value, str):
        code = words.get(value.strip().lower())
        if code is None:
            raise WeatherPrepError(
                f"Field {field!r} unrecognised: {value!r}. "
                f"Accepted words: {sorted(words)}."
            )
        return code
    return _as_whole_number(value, field)
