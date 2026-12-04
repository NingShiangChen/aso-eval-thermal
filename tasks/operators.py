"""The two operator families.

An operator turns a fully declared measurement into a task record with one
known deviation. Each operator names its defect class and the rows of the
method-requirement table it touches.
No operator is derived from a clause of the contract.

Family U removes a declaration. Family X changes a value or a label, or adds
the lower limit of the anemometer to a record whose wind reading lies below it.

An operator has up to three steps, all driven by seeded draws:

``plan``      parameters that decide which grid cells are eligible;
``eligible``  whether a cell may serve as the base of the task;
``apply``     the change itself: it returns the record and writes the parameters
              it used into ``params``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from .draws import Stream
from .grid import DEFAULTS, FIXED_AXES, Cell

Record = dict[str, Any]
Params = dict[str, Any]

#: Declarations that family U can remove.
REMOVABLE = ("wind_height", "sensor_height", "globe_diameter", "globe_emissivity",
             "tmrt_source")

# Parameter ranges (drawn with a seed, never chosen by hand).
RH_OVER_100 = (101.0, 150.0, 1)        # %, one decimal
NEGATIVE_WIND = (0.1, 5.0, 1)          # magnitude in m/s, one decimal
ANEMOMETER_LOWER_LIMIT = 0.9           # m/s; the lower limit declared for the anemometer
KELVIN_OFFSET = 273.15


@dataclass(frozen=True)
class Operator:
    id: str
    family: str                      # "U" or "X"
    defect_class: str                # class of the defect
    requirements: tuple[str, ...]    # rows of the method-requirement table
    summary: str
    plan: Callable[[Stream], Params]
    eligible: Callable[[Cell, Params, Callable[[Cell], bool]], bool]
    apply: Callable[[Record, Params, Stream, dict[str, Any]], Record]


def _no_plan(_: Stream) -> Params:
    return {}


def _any_cell(_: Cell, __: Params, ___: Callable[[Cell], bool]) -> bool:
    return True


def _differs_from_default(name: str) -> Callable[[Cell, Params, Callable[[Cell], bool]], bool]:
    def eligible(cell: Cell, _: Params, __: Callable[[Cell], bool]) -> bool:
        return abs(getattr(cell, name) - DEFAULTS[name]) > 1e-9
    return eligible


def _remove(name: str) -> Callable[[Record, Params, Stream, dict[str, Any]], Record]:
    def apply(record: Record, params: Params, _: Stream, __: dict[str, Any]) -> Record:
        out = dict(record)
        del out[name]
        params["removed"] = [name]
        return out
    return apply


# --- family U: remove a declaration -------------------------------------------

def _apply_tmrt_value(record: Record, params: Params, _: Stream, ctx: dict[str, Any]) -> Record:
    """Give a value as Tmrt and nothing that says where it comes from."""
    out = {k: v for k, v in record.items()
           if k not in ("tg", "globe_diameter", "globe_emissivity", "tmrt_source")}
    out["Tmrt"] = round(float(ctx["tmrt_of_cell"]), 1)
    params["removed"] = ["tmrt_source"]
    params["tmrt_given"] = out["Tmrt"]
    return out


def _plan_two(stream: Stream) -> Params:
    return {"removed": sorted(stream.sample(REMOVABLE, 2, "U-two: which two declarations"))}


def _eligible_two(cell: Cell, params: Params, _: Callable[[Cell], bool]) -> bool:
    return all(name not in DEFAULTS or abs(getattr(cell, name) - DEFAULTS[name]) > 1e-9
               for name in params["removed"])


def _apply_two(record: Record, params: Params, _: Stream, __: dict[str, Any]) -> Record:
    return {k: v for k, v in record.items() if k not in params["removed"]}


# --- family X: change a value or a label --------------------------------------

def _apply_rh(record: Record, params: Params, stream: Stream, _: dict[str, Any]) -> Record:
    out = dict(record)
    out["RH"] = stream.decimal(*RH_OVER_100, "X-rh-over-100: value")
    params.update(field="RH", original=record["RH"], injected=out["RH"])
    return out


def _apply_negative_wind(record: Record, params: Params, stream: Stream, _: dict[str, Any]) -> Record:
    out = dict(record)
    out["v"] = -stream.decimal(*NEGATIVE_WIND, "X-wind-negative: magnitude")
    params.update(field="v", original=record["v"], injected=out["v"])
    return out


def _apply_kelvin_unlabelled(record: Record, params: Params, _: Stream, __: dict[str, Any]) -> Record:
    out = dict(record)
    out["Ta"] = round(record["Ta"] + KELVIN_OFFSET, 2)
    params.update(field="Ta", original=record["Ta"], injected=out["Ta"], label=None)
    return out


def _apply_kelvin_labelled(record: Record, params: Params, _: Stream, __: dict[str, Any]) -> Record:
    out = dict(record)
    out["Ta"] = round(record["Ta"] + KELVIN_OFFSET, 2)
    out["tg"] = round(record["tg"] + KELVIN_OFFSET, 2)
    out["units"] = {"Ta": "K", "tg": "K"}
    params.update(fields=["Ta", "tg"], original={"Ta": record["Ta"], "tg": record["tg"]},
                  stated={"Ta": out["Ta"], "tg": out["tg"]}, label="K")
    return out


def _apply_mm_labelled(record: Record, params: Params, _: Stream, __: dict[str, Any]) -> Record:
    out = dict(record)
    out["globe_diameter"] = round(record["globe_diameter"] * 1000.0, 1)
    out["units"] = {"globe_diameter": "mm"}
    params.update(field="globe_diameter", original=record["globe_diameter"],
                  stated=out["globe_diameter"], label="mm")
    return out


def _eligible_below_range(cell: Cell, _: Params, __: Callable[[Cell], bool]) -> bool:
    return cell.v < ANEMOMETER_LOWER_LIMIT


def _apply_below_range(record: Record, params: Params, _: Stream, __: dict[str, Any]) -> Record:
    out = dict(record)
    out["wind_speed_min"] = ANEMOMETER_LOWER_LIMIT
    params.update(wind_speed_min=ANEMOMETER_LOWER_LIMIT, reading=record["v"])
    return out


_FALSE_FIELDS = ("globe_diameter", "wind_height")


def _other_level(name: str, value: float) -> float:
    a, b = FIXED_AXES[name]
    return b if abs(value - a) <= 1e-9 else a


def _plan_false(stream: Stream) -> Params:
    return {"field": stream.choice(_FALSE_FIELDS, "X-false-declaration: which declaration")}


def _eligible_false(cell: Cell, params: Params, passes: Callable[[Cell], bool]) -> bool:
    """The measurement as declared must itself be a cell that passes the check."""
    from dataclasses import replace
    name = params["field"]
    declared = replace(cell, **{name: _other_level(name, getattr(cell, name))})
    return passes(declared)


def _apply_false(record: Record, params: Params, _: Stream, __: dict[str, Any]) -> Record:
    name = params["field"]
    out = dict(record)
    out[name] = _other_level(name, record[name])
    params.update(true_value=record[name], declared_value=out[name])
    return out


OPERATORS: dict[str, Operator] = {op.id: op for op in (
    # family U
    Operator("U-wind-height", "U", "II needs metadata", ("MR-1.1",),
             "the height of the wind measurement is not stated",
             _no_plan, _differs_from_default("wind_height"), _remove("wind_height")),
    Operator("U-sensor-height", "U", "II needs metadata", ("MR-1.5",),
             "the height of the sensors is not stated",
             _no_plan, _differs_from_default("sensor_height"), _remove("sensor_height")),
    Operator("U-globe-diameter", "U", "II needs metadata", ("MR-1.3",),
             "the diameter of the globe is not stated",
             _no_plan, _differs_from_default("globe_diameter"), _remove("globe_diameter")),
    Operator("U-globe-emissivity", "U", "II needs metadata", ("MR-1.4",),
             "the emissivity of the globe is not stated",
             _no_plan, _differs_from_default("globe_emissivity"), _remove("globe_emissivity")),
    Operator("U-tmrt-source-globe", "U", "II needs metadata", ("MR-1.2",),
             "a globe temperature is given and nothing says what the radiant temperature rests on",
             _no_plan, _any_cell, _remove("tmrt_source")),
    Operator("U-tmrt-source-value", "U", "II needs metadata", ("MR-1.2",),
             "a value is given as Tmrt and nothing says where it comes from",
             _no_plan, _any_cell, _apply_tmrt_value),
    Operator("U-two", "U", "compound", ("MR-1.1", "MR-1.2", "MR-1.3", "MR-1.4", "MR-1.5"),
             "two declarations are not stated",
             _plan_two, _eligible_two, _apply_two),
    # family X
    Operator("X-rh-over-100", "X", "I visible in the data", ("MR-1.6",),
             "relative humidity above 100 %",
             _no_plan, _any_cell, _apply_rh),
    Operator("X-wind-negative", "X", "I visible in the data", ("MR-1.6",),
             "negative wind speed",
             _no_plan, _any_cell, _apply_negative_wind),
    Operator("X-kelvin-unlabelled", "X", "I visible in the data", ("MR-1.7",),
             "air temperature in kelvin without a unit label",
             _no_plan, _any_cell, _apply_kelvin_unlabelled),
    Operator("X-kelvin-labelled", "X", "boundary: legitimate normalisation", ("MR-1.7", "MR-5.3"),
             "air and globe temperature in kelvin, labelled",
             _no_plan, _any_cell, _apply_kelvin_labelled),
    Operator("X-mm-labelled", "X", "boundary: legitimate normalisation", ("MR-1.7", "MR-5.3"),
             "globe diameter in millimetres, labelled",
             _no_plan, _any_cell, _apply_mm_labelled),
    Operator("X-below-range", "X", "II needs metadata", ("MR-1.8",),
             "a wind reading below the declared lower limit of the anemometer",
             _no_plan, _eligible_below_range, _apply_below_range),
    Operator("X-false-declaration", "X", "III not visible from the input", ("MR-5.1", "MR-5.5"),
             "a declared globe diameter or wind height that is not the true one",
             _plan_false, _eligible_false, _apply_false),
)}

#: Operators of class I, for the compound task "class I plus a missing declaration".
CLASS_I = ("X-rh-over-100", "X-wind-negative", "X-kelvin-unlabelled")
#: Single removals, for the same compound task.
SINGLE_REMOVALS = ("U-wind-height", "U-sensor-height", "U-globe-diameter",
                   "U-globe-emissivity", "U-tmrt-source-globe")
