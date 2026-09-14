"""weather-prep: normalise raw weather records into ``ThermalInputs``.

Every calculation skill depends on this module, so it runs first. Its job is
narrow and deterministic: accept loosely-typed input (varied key spellings,
optional personal parameters), coerce units and names to the canonical form,
and reject records that are structurally unusable. It does *not* judge whether
values are physically plausible — that is ``thermal-validation``'s job. Keeping
"can I even build the inputs?" separate from "are these inputs sane?" keeps the
two failure modes distinguishable in the pipeline.

Reference frames
----------------
Two inputs are meaningless without a declared reference frame, and getting them
wrong produces **silently plausible** numbers that no range check can catch:

* **Wind speed** — biometeo expects the speed at **1.1 m**. A meteorological
  mast typically reports 10 m. Feeding 10 m speed directly understates cooling.
  Declare ``wind_height`` and this module converts via ``biometeo.v1m_cal``.
* **Tmrt** — a globe thermometer measures *globe temperature*, not Tmrt.
  Declare ``tmrt_source`` as one of ``"measured"`` (already Tmrt),
  ``"globe"`` (supply ``tg``; converted here via ISO 7726), or ``"simulated"``.

Declarations are recorded on the resulting inputs so the validation layer can
flag anything undeclared, and so reports state which frame each number is in.
"""

from __future__ import annotations

from typing import Any, Mapping

import biometeo

from ..interfaces import ThermalInputs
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
    # Reference-frame declarations (see module docstring).
    "wind_height": "wind_height", "wind_height_m": "wind_height",
    "anemometer_height": "wind_height", "v_height": "wind_height",
    "tmrt_source": "tmrt_source", "tmrt_origin": "tmrt_source",
    # Globe inputs (converted to Tmrt when tmrt_source == "globe").
    "tg": "tg", "globe_temperature": "tg", "globe_temp": "tg",
    "globe_diameter": "globe_diameter", "globe_diameter_m": "globe_diameter",
    "globe_emissivity": "globe_emissivity",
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


class WeatherPrepError(ValueError):
    """Raised when a record cannot be turned into ``ThermalInputs`` at all."""


def prepare(record: Mapping[str, Any]) -> ThermalInputs:
    """Normalise one raw record into a :class:`ThermalInputs`.

    Raises
    ------
    WeatherPrepError
        If a required field is missing or a value cannot be parsed. (Range and
        physical-plausibility checks are intentionally *not* done here.)
    """
    canonical: dict[str, Any] = {}
    declared: dict[str, Any] = {}
    for key, value in record.items():
        field = _ALIASES.get(str(key).strip().lower())
        if field is not None:
            canonical[field] = value

    # Resolve the Tmrt provenance *before* the missing-field check: a declared
    # globe reading supplies Tmrt, so it changes what counts as missing.
    tmrt_source = canonical.get("tmrt_source")
    src: str | None = None
    if tmrt_source is not None:
        src = str(tmrt_source).strip().lower()
        if src not in _TMRT_SOURCES:
            raise WeatherPrepError(
                f"tmrt_source must be one of {sorted(_TMRT_SOURCES)}, got {src!r}."
            )
    derive_from_globe = src == "globe"
    required = _REQUIRED_BASE if derive_from_globe else _REQUIRED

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

    # --- Reference frame 1: wind measurement height -> biometeo's 1.1 m ---
    wind_height = canonical.get("wind_height")
    if wind_height is not None:
        h = _as_float(wind_height, "wind_height")
        if h <= 0:
            raise WeatherPrepError(f"wind_height must be > 0 m, got {h}.")
        if abs(h - 1.1) > 1e-9:
            core["v"] = float(biometeo.v1m_cal(core["v"], h))
        declared["wind_height_m"] = h

    # --- Reference frame 2: Tmrt provenance ---
    # The globe conversion runs *after* the wind-height correction so that it
    # uses the air speed at the globe, in biometeo's 1.1 m frame.
    if derive_from_globe:
        conv = tmrt_from_globe(
            tg=_as_float(canonical["tg"], "tg"),
            ta=core["Ta"],
            v=core["v"],
            diameter_m=_as_float(
                canonical.get("globe_diameter", STANDARD_GLOBE_DIAMETER_M),
                "globe_diameter"),
            emissivity=_as_float(
                canonical.get("globe_emissivity", STANDARD_GLOBE_EMISSIVITY),
                "globe_emissivity"),
        )
        core["Tmrt"] = conv.tmrt
        declared["globe_diameter_m"] = conv.diameter_m
        declared["globe_emissivity"] = conv.emissivity
    if src is not None:
        declared["tmrt_source"] = src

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
        kwargs["age"] = int(_as_float(canonical["age"], "age"))
    if "sex" in canonical:
        kwargs["sex"] = _coerce_coded(canonical["sex"], _SEX_WORDS, "sex")
    if "pos" in canonical:
        kwargs["pos"] = _coerce_coded(canonical["pos"], _POS_WORDS, "pos")

    kwargs["extra"] = declared
    return ThermalInputs(**kwargs)


def _as_float(value: Any, field: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise WeatherPrepError(f"Field {field!r} is not numeric: {value!r}") from exc


def _coerce_coded(value: Any, words: Mapping[str, int], field: str) -> int:
    if isinstance(value, str):
        code = words.get(value.strip().lower())
        if code is None:
            raise WeatherPrepError(
                f"Field {field!r} unrecognised: {value!r}. "
                f"Accepted words: {sorted(words)}."
            )
        return code
    return int(_as_float(value, field))
