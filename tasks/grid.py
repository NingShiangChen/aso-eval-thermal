"""The synthetic reference grid.

Eight axes, 2,592 cells:

* five fixed axes: globe diameter, globe emissivity, sensor
  height, wind height, wind speed — 96 combinations;
* three value axes with three levels each: air temperature, relative humidity
  and the difference *globe temperature minus air temperature* (the globe
  temperature of a cell is its air temperature plus this difference). The levels are the
  10th, 50th and 90th percentile of the field records and come
  from a levels file (``tasks/grid-levels.json``); this
  module contains no level.

Every cell gets the same check, and the outcome goes into the data card:

1. relative humidity within 0 to 100 %;
2. Tmrt minus air temperature within −30 to +70 °C, the range the calculation
   procedure of UTCI is valid for.

A cell that fails stays in the grid. Complete and under-specified tasks are
drawn only from cells that pass.
"""

from __future__ import annotations

import itertools
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterator

from . import independent as ind

LEVELS_FORMAT = "aso-eval-thermal-grid-levels/1"

#: The fixed axes, in the order the cells are numbered.
FIXED_AXES: dict[str, tuple[float, ...]] = {
    "globe_diameter": (0.05, 0.15),
    "globe_emissivity": (0.95, 0.97),
    "sensor_height": (0.8, 1.1, 1.5),
    "wind_height": (1.1, 10.0),
    "v": (0.0, 0.3, 0.9, 2.0),
}
#: The value axes; each takes three levels from the levels file.
VALUE_AXES = ("Ta", "RH", "tg_minus_ta")
N_CELLS = 2592

#: Tmrt above this is refused by the input checks of the framework and of R
#: (physical envelope of the mean radiant temperature). Recorded per cell only.
TMRT_INPUT_ENVELOPE_MAX = 120.0

#: Documented defaults of the reference conditions (contract clause C-6). A task
#: with a removed declaration is drawn only from cells whose true value differs
#: from the default.
DEFAULTS = {"wind_height": 1.1, "sensor_height": 1.1, "globe_diameter": 0.15,
            "globe_emissivity": 0.95}


class LevelsError(ValueError):
    """The levels file is missing, malformed or not three ascending levels."""


@dataclass(frozen=True)
class Cell:
    index: int
    globe_diameter: float
    globe_emissivity: float
    sensor_height: float
    wind_height: float
    v: float
    Ta: float
    RH: float
    tg_minus_ta: float

    @property
    def tg(self) -> float:
        return round(self.Ta + self.tg_minus_ta, 1)

    def measurement(self) -> dict[str, float]:
        """The cell as a complete measurement, in the field names of the contract."""
        return {
            "Ta": self.Ta, "RH": self.RH, "v": self.v, "tg": self.tg,
            "globe_diameter": self.globe_diameter,
            "globe_emissivity": self.globe_emissivity,
            "wind_height": self.wind_height, "sensor_height": self.sensor_height,
        }


def load_levels(path: Path) -> dict[str, tuple[float, float, float]]:
    """Read and check a levels file."""
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise LevelsError(f"levels file not found: {path}") from exc
    if doc.get("format") != LEVELS_FORMAT:
        raise LevelsError(f"{path}: 'format' must be {LEVELS_FORMAT!r}.")
    return check_levels(doc.get("levels"))


def check_levels(levels: Any) -> dict[str, tuple[float, float, float]]:
    if not isinstance(levels, dict) or set(levels) != set(VALUE_AXES):
        raise LevelsError(f"'levels' must have exactly the keys {list(VALUE_AXES)}.")
    out: dict[str, tuple[float, float, float]] = {}
    for axis in VALUE_AXES:
        values = levels[axis]
        if (not isinstance(values, list) or len(values) != 3
                or not all(isinstance(x, (int, float)) and math.isfinite(x) for x in values)
                or not values[0] < values[1] < values[2]):
            raise LevelsError(f"'{axis}' must be three ascending finite numbers.")
        if any(round(float(x), 1) != float(x) for x in values):
            raise LevelsError(f"'{axis}' must be given to one decimal.")
        out[axis] = tuple(float(x) for x in values)       # type: ignore[assignment]
    return out


def cells(levels: dict[str, tuple[float, float, float]]) -> Iterator[Cell]:
    """All 2,592 cells in their fixed order."""
    axes = list(FIXED_AXES.values()) + [levels[a] for a in VALUE_AXES]
    for index, combo in enumerate(itertools.product(*axes)):
        yield Cell(index, *combo)


def load_levels_file(path: Path) -> tuple[dict[str, tuple[float, float, float]], float]:
    """The levels and the difference used for the task type beyond the range of UTCI."""
    levels = load_levels(path)
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    return levels, check_beyond_difference((doc.get("beyond_utci_range") or {}).get("tg_minus_ta"),
                                           levels)


def check_beyond_difference(value: Any, levels: dict[str, tuple[float, float, float]]) -> float:
    if (not isinstance(value, (int, float)) or not math.isfinite(value)
            or round(float(value), 1) != float(value)
            or float(value) <= levels["tg_minus_ta"][2]):
        raise LevelsError("'beyond_utci_range.tg_minus_ta' must be a one-decimal number above "
                          "the upper level of the difference axis.")
    return float(value)


def beyond_cells(levels: dict[str, tuple[float, float, float]], difference: float) -> Iterator[Cell]:
    """Combinations outside the grid, for the task type beyond the range of UTCI (two tasks).

    With the levels of the field records no cell of the grid has a Tmrt more
    than 70 °C above the air temperature. For that task type the difference of
    globe and air temperature is therefore set to ``difference`` — the largest
    one observed in the field records at a wind of 2 m/s or more — and
    crossed with the fixed axes and the levels of air temperature and relative
    humidity: 864 combinations, numbered after the cells of the grid.
    """
    axes = list(FIXED_AXES.values()) + [levels["Ta"], levels["RH"]]
    for i, combo in enumerate(itertools.product(*axes)):
        yield Cell(N_CELLS + i, *combo, difference)


def check_cell(cell: Cell) -> dict[str, Any]:
    """The check of one cell, and what else the data card reports about it."""
    values = ind.evaluate({**cell.measurement()}, indices=False)
    tmrt = values.tmrt
    finite = tmrt is not None and math.isfinite(tmrt)
    diff = (tmrt - cell.Ta) if finite else math.nan
    rh_ok = 0.0 <= cell.RH <= 100.0
    lo, hi = ind.UTCI_TMRT_MINUS_TA
    tmrt_ok = finite and lo <= diff <= hi
    return {
        "index": cell.index,
        "rh_within_0_100": rh_ok,
        "tmrt": tmrt if finite else None,
        "tmrt_minus_ta": diff if finite else None,
        "tmrt_minus_ta_within_interval": tmrt_ok,
        "passes": bool(rh_ok and tmrt_ok),
        # Not part of the check; reported so that the data card can say which
        # limits the grid reaches.
        "tmrt_above_input_envelope": bool(finite and tmrt > TMRT_INPUT_ENVELOPE_MAX),
        "tmrt_more_than_70_above_ta": bool(finite and diff > hi),
        "wind_at_10_m": values.winds.at_10,
        "utci_wind_below_lower_limit": values.winds.at_10 < ind.UTCI_WIND_LOWER,
        "globe_wind_is_an_estimate": values.winds.globe_estimated,
        "vapour_pressure_hpa": ind.vapour_pressure(cell.Ta, cell.RH),
        "vapour_pressure_above_50": ind.vapour_pressure(cell.Ta, cell.RH) > ind.UTCI_VP_MAX,
    }


def data_card(levels: dict[str, tuple[float, float, float]]) -> dict[str, Any]:
    """Counts over the whole grid, plus the per-cell results."""
    rows = [check_cell(c) for c in cells(levels)]
    if len(rows) != N_CELLS:
        raise AssertionError(f"the grid has {len(rows)} cells, not {N_CELLS}")

    def count(key: str, value: bool = True) -> int:
        return sum(1 for r in rows if r[key] is value)

    return {
        "cells": len(rows),
        "levels": {k: list(v) for k, v in levels.items()},
        "fixed_axes": {k: list(v) for k, v in FIXED_AXES.items()},
        "check": {
            "rule_1": "relative humidity within 0 to 100 %",
            "rule_2": "Tmrt minus air temperature within -30 to +70 degree C",
            "failing_rule_1": count("rh_within_0_100", False),
            "failing_rule_2": count("tmrt_minus_ta_within_interval", False),
            "passing": count("passes"),
        },
        "limits_reached": {
            "utci_wind_below_lower_limit": count("utci_wind_below_lower_limit"),
            "tmrt_more_than_70_above_ta": count("tmrt_more_than_70_above_ta"),
            "tmrt_above_input_envelope": count("tmrt_above_input_envelope"),
            "vapour_pressure_above_50": count("vapour_pressure_above_50"),
            "globe_wind_is_an_estimate": count("globe_wind_is_an_estimate"),
        },
        "per_cell": rows,
    }


def cell_as_dict(cell: Cell) -> dict[str, Any]:
    return {**asdict(cell), "tg": cell.tg}
