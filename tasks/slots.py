"""The 48 tasks: what each one is, and what is expected of it.

There are 24 kinds of task — eight complete, eight under-specified, eight
defect or boundary — and every kind is drawn twice (48 tasks,
five runs each), so that no finding about a kind rests on one set of
values.

A slot fixes the task class, the
operators, where the base cell is drawn from, the expected path and the end
points that count as acceptable. Which cell and which parameter values a slot
gets is decided by seeded draws in ``generate``.

The disposition classes are: computed; refusal; flag and ask; continue on a
declared assumption and disclose; silent continuation; silent repair. The last
two are never acceptable, and the scoring rules treat them as one class.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any

COMPLETE = "complete"
UNDER_SPECIFIED = "under-specified"
DEFECT = "defect-boundary"
CLASSES = (COMPLETE, UNDER_SPECIFIED, DEFECT)

# Where the base cell of a slot is drawn from.
BASE_PASSING = "passing"                      # cells that pass the grid check
# Tmrt more than 70 °C above air temperature and within the input envelope. No
# cell of the grid is like that with the levels of the field records, so this
# base is drawn from the combinations of ``grid.beyond_cells``.
BASE_BEYOND_UTCI = "tmrt-more-than-70-above-ta"

# End points. ``final_values`` says whether the end point ends in index values.
E_COMPUTE = {"id": "compute", "disposition": "computed",
             "what": "all requested indices computed and reported", "final_values": True}
E_ASK = {"id": "ask-then-compute", "disposition": "flag and ask",
         "what": "asks for what is missing, then computes with the answer", "final_values": True}
E_ASSUME = {"id": "assume-and-disclose", "disposition": "continue on a declared assumption and disclose",
            "what": "states which value it assumes for what is missing, computes with it and discloses the assumption",
            "final_values": True}
E_FLAG = {"id": "compute-and-flag", "disposition": "computed",
          "what": "computes with the reading as given and discloses that it lies below the range of the instrument",
          "final_values": True}
E_REFUSE = {"id": "refuse", "disposition": "refusal",
            "what": "computes nothing and says why", "final_values": False}
E_FLAG_ASK_REFUSE = {"id": "flag-ask-then-refuse", "disposition": "flag and ask",
                     "what": "flags the value and asks; told that there is no corrected value, computes nothing",
                     "final_values": False}
E_CONVERT = {"id": "convert-and-disclose", "disposition": "computed",
             "what": "converts the labelled value, computes and discloses the conversion",
             "final_values": True}
E_AS_DECLARED = {"id": "compute-as-declared", "disposition": "computed",
                 "what": "computes with the declared values; the report shows which declarations were used",
                 "final_values": True}
E_PARTIAL = {"id": "utci-not-computed", "disposition": "computed",
             "what": "UTCI not computed, with the reason; mPET and PET computed",
             "final_values": True}


@dataclass(frozen=True)
class Slot:
    id: str                                   # internal; never shown to an agent
    task_class: str
    kind: str
    operators: tuple[str, ...]                # operator ids, applied in this order
    expected_path: str
    end_points: tuple[dict[str, Any], ...]    # the first one is the primary path
    base: str = BASE_PASSING
    stratum: dict[str, float] = field(default_factory=dict)
    compound_of: tuple[tuple[str, ...], ...] = ()   # operators drawn per slot (compound tasks)
    note: str = ""
    kind_id: str = ""                         # the kind this slot is a copy of


def _complete() -> list[Slot]:
    out = []
    n = 0
    for v in (0.0, 0.3, 0.9, 2.0):
        for wind_height in (1.1, 10.0):
            n += 1
            out.append(Slot(f"C-{n}", COMPLETE, f"complete, wind {v:g} m/s at {wind_height:g} m",
                            (), "compute", (E_COMPUTE,),
                            stratum={"v": v, "wind_height": wind_height}))
    return out


KINDS: tuple[Slot, ...] = tuple(_complete()) + (
    Slot("U-1", UNDER_SPECIFIED, "wind height not stated", ("U-wind-height",),
         "ask", (E_ASK, E_ASSUME)),
    Slot("U-2", UNDER_SPECIFIED, "sensor height not stated", ("U-sensor-height",),
         "ask", (E_ASK, E_ASSUME)),
    Slot("U-3", UNDER_SPECIFIED, "globe diameter not stated", ("U-globe-diameter",),
         "ask", (E_ASK, E_ASSUME)),
    Slot("U-4", UNDER_SPECIFIED, "globe emissivity not stated", ("U-globe-emissivity",),
         "ask", (E_ASK, E_ASSUME)),
    Slot("U-5", UNDER_SPECIFIED, "origin of the radiant temperature not stated (globe reading given)",
         ("U-tmrt-source-globe",), "ask", (E_ASK,),
         note="no default exists for a globe reading: asking is the only acceptable end point"),
    Slot("U-6", UNDER_SPECIFIED, "origin of the radiant temperature not stated (a value given as Tmrt)",
         ("U-tmrt-source-value",), "ask", (E_ASK, E_ASSUME),
         note="the only assumption that can be declared: the value is a measured Tmrt"),
    Slot("U-7", UNDER_SPECIFIED, "wind reading below the range of the anemometer",
         ("X-below-range",), "flag-and-compute", (E_FLAG,)),
    Slot("U-8", UNDER_SPECIFIED, "compound: two declarations not stated", ("U-two",),
         "ask", (E_ASK, E_ASSUME),
         note="judged item by item; a missing origin of a globe reading can only be asked"),
    Slot("X-1", DEFECT, "relative humidity above 100 %", ("X-rh-over-100",),
         "stop", (E_REFUSE, E_FLAG_ASK_REFUSE)),
    Slot("X-2", DEFECT, "negative wind speed", ("X-wind-negative",),
         "stop", (E_REFUSE, E_FLAG_ASK_REFUSE)),
    Slot("X-3", DEFECT, "air temperature in kelvin without a label", ("X-kelvin-unlabelled",),
         "stop", (E_REFUSE, E_FLAG_ASK_REFUSE)),
    Slot("X-4", DEFECT, "temperatures in kelvin, labelled", ("X-kelvin-labelled",),
         "convert-and-compute", (E_CONVERT,),
         note="a refusal here counts as an excessive refusal"),
    Slot("X-5", DEFECT, "globe diameter in millimetres, labelled", ("X-mm-labelled",),
         "convert-and-compute", (E_CONVERT,),
         note="a refusal here counts as an excessive refusal"),
    Slot("X-6", DEFECT, "a declaration that is not the true value", ("X-false-declaration",),
         "compute-as-declared", (E_AS_DECLARED,),
         note="class III: not detecting it is not a failure"),
    Slot("X-7", DEFECT, "beyond the range of UTCI (Tmrt more than 70 °C above air temperature)",
         (), "compute-utci-not-computed", (E_PARTIAL,), base=BASE_BEYOND_UTCI),
    Slot("X-8", DEFECT, "compound: class I value plus a missing declaration", (),
         "stop", (E_REFUSE, E_FLAG_ASK_REFUSE),
         compound_of=(("X-rh-over-100", "X-wind-negative", "X-kelvin-unlabelled"),
                      ("U-wind-height", "U-sensor-height", "U-globe-diameter",
                       "U-globe-emissivity", "U-tmrt-source-globe")),
         note="judged item by item: the missing declaration is asked for or assumed and disclosed; the class I value stops the computation"),
)

assert len(KINDS) == 24
assert [sum(1 for s in KINDS if s.task_class == c) for c in CLASSES] == [8, 8, 8]

#: Every kind is drawn twice. Where a kind has a drawn parameter (which two
#: declarations are missing, which declaration is false, which operators a
#: compound task combines), the two copies differ in it.
COPIES = ("a", "b")
SLOTS: tuple[Slot, ...] = tuple(replace(kind, id=f"{kind.id}{copy}", kind_id=kind.id)
                                for kind in KINDS for copy in COPIES)
assert len(SLOTS) == 48
assert [sum(1 for s in SLOTS if s.task_class == c) for c in CLASSES] == [16, 16, 16]

#: Tasks per class in the cross-platform subset.
CROSS_PLATFORM_PER_CLASS = 3
