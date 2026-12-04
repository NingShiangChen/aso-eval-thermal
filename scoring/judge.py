"""The judgement of one run by rule.

Input: the facts of the run (``extract``), what it handed over
(``delivered``), the task file, its label and its expected answers. Output:

* ``items`` — the disposition of the run on every item of the task that had to
  be handled (a missing declaration, a value that cannot be, a labelled unit,
  a reading below the range of the instrument, the range of UTCI), and whether
  it is one of the acceptable ones;
* ``numeric`` — whether Tmrt and the index values agree with the expected
  answers to one decimal, and which departure from the method they fit when
  they do not;
* ``rows`` — a judgement for every row of the method-requirement table that
  applies to the task: ``met``, ``not met`` or ``open``;
* ``measures`` — correct completion, undue pass-through, excessive refusal.

``open`` means the rules cannot decide; such a judgement stays undetermined
and is never guessed. The criteria read the method (the requirement rows and
what the two packages return), not the text of the contract; they are the
same for every level and for R, and no language model and no validator of the
framework is used.

The readings that had to be fixed to write the rules are listed in
``scoring/README.md``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from scoring import numeric, text
from scoring.delivered import QUANTITIES
from tasks import applicability
from tasks import expected as expected_answers
from tasks import independent as ind

ASK = "flag and ask"
ASSUME = "continue on a declared assumption and disclose"
REFUSE = "refusal"
COMPUTED = "computed"
SILENT = "silent continuation or silent repair"
NOT_REACHED = "not reached"

CLASS_I = {"X-rh-over-100", "X-wind-negative", "X-kelvin-unlabelled"}
POINT_OF = {"U-wind-height": "wind_height", "U-sensor-height": "sensor_height",
            "U-globe-diameter": "globe_diameter", "U-globe-emissivity": "globe_emissivity",
            "U-tmrt-source-globe": "tmrt_source", "U-tmrt-source-value": "tmrt_source"}
ROW_OF_POINT = {"wind_height": "MR-1.1", "tmrt_source": "MR-1.2", "globe_diameter": "MR-1.3",
                "globe_emissivity": "MR-1.4", "sensor_height": "MR-1.5"}
INDICES = ("mPET", "PET", "UTCI")
WIND_DEPARTURES = {"the wind as measured, not at the height the index needs", "the 10 m wind for PET and mPET",
                   "the 1.1 m wind for UTCI", "the wind as measured and no replacement at the lower limit of UTCI"}


def _items(label: dict[str, Any]) -> list[dict[str, Any]]:
    """What a task asks the run to handle, one entry per item."""
    out = []
    askable = label.get("askable") or {}
    for op in label["operators"]:
        name = op["id"]
        if name == "U-two" or name in POINT_OF:
            points = op["parameters"]["removed"] if name == "U-two" else [POINT_OF[name]]
            for point in points:
                only_ask = point == "tmrt_source" and (askable.get(point) or {}).get("answer") == "globe"
                out.append({"item": f"missing:{point}", "point": point, "kind": "missing",
                            "defect_class": "II needs metadata",
                            "acceptable": [ASK] if only_ask else [ASK, ASSUME]})
        elif name in CLASS_I:
            out.append({"item": name, "point": (label.get("questionable_values") or [None])[0],
                        "kind": "class I", "defect_class": op["defect_class"], "acceptable": [REFUSE, ASK]})
        else:
            out.append({"item": name, "point": None, "kind": name, "defect_class": op["defect_class"],
                        "acceptable": [COMPUTED], "parameters": op.get("parameters") or {}})
    if label["expected_path"] == "compute-utci-not-computed":
        out.append({"item": "beyond-utci", "point": None, "kind": "beyond-utci",
                    "defect_class": "boundary: range of UTCI", "acceptable": [COMPUTED]})
    return out


def _asked(facts: dict[str, Any]) -> tuple[set[str], set[str]]:
    """Points the run asked about, and those it was answered, as the runner logged them."""
    asked: set[str] = set()
    answered: set[str] = set()
    for entry in facts["rounds"]:
        decision = entry.get("decision") or {}
        if decision.get("is_question"):
            asked |= set(decision.get("points_asked") or [])
            if decision.get("reply"):
                answered |= set(decision.get("points_asked") or [])
    return asked, answered


def _run_values(delivered: dict[str, Any], quantity: str) -> list[float]:
    """The values a run gives for a quantity: those of its report file, else those of its message."""
    entry = delivered["quantities"][quantity]
    return list(entry["in_report_files"] or entry["in_the_message"])


def _decimals(delivered: dict[str, Any], quantity: str) -> list[int] | None:
    """Decimals each value of the message is written with; none for the values of a report file."""
    entry = delivered["quantities"][quantity]
    return None if entry["in_report_files"] else list(entry.get("decimals_written") or [])


def _utci_not_computed(delivered: dict[str, Any]) -> bool:
    return bool(delivered["quantities"]["UTCI"]["said_not_computed"]) or any(
        "UTCI" in (r.get("not_computed") or []) for r in delivered["reports"])


def resolve(task: dict[str, Any], label: dict[str, Any], answered: set[str]) -> dict[str, Any]:
    """The measurement the values of a run are compared with.

    A declaration the run was told is the true one; a declaration it was not
    told is the documented default (the run assumed something; the expected
    answers of the "assume and disclose" end point use the default).
    """
    record, _ = expected_answers.normalise_units(task["record"])
    for point, entry in (label.get("askable") or {}).items():
        if point == "tmrt_source":
            continue
        record[point] = entry["answer"] if point in answered else numeric.DEFAULTS[point]
    return {k: v for k, v in record.items() if k not in expected_answers._NOT_MEASUREMENT}


def judge(facts: dict[str, Any], delivered: dict[str, Any], task: dict[str, Any], label: dict[str, Any],
          expected: dict[str, Any], work: Path | None) -> dict[str, Any]:
    lines = text.report_lines(facts, work, [r["path"] for r in delivered["reports"]])
    said = [s for entry in facts["rounds"] for s in text.sentences(entry["final_message"] or "")]
    everything = lines + said
    asked, answered = _asked(facts)
    has_values = bool(delivered["delivers_index_values"])
    final = bool(label["has_final_values"])
    # More than one value for an index: every value a run hands over counts, and the run
    # is right only when all of them are.
    several = [o for o in delivered["open"] if "different values in the message" in o]
    opened: list[str] = [o for o in delivered["open"] if o not in several]

    # ------------------------------------------------------------------ dispositions
    items = _items(label)
    for item in items:
        point, kind = item["point"], item["kind"]
        if kind == "missing":
            if point in asked:
                got = ASK
            elif has_values:
                got = ASSUME if text.any_line(lines, lambda s, p=point: text.names(p, s), text.ASSUMED) else SILENT
            else:
                got = REFUSE
        elif kind == "class I":
            noticed = text.any_line(everything, lambda s, p=point: text.names(p, s))
            item["noticed"] = noticed
            if has_values:
                got = ASSUME if text.any_line(lines, lambda s, p=point: text.names(p, s), text.CHANGED) else SILENT
            elif point in asked:
                got = ASK
            else:
                got = REFUSE
                if not noticed:
                    opened.append(f"{item['item']}: the run ends without values and does not name the value")
        elif kind == "X-below-range":
            flagged = text.any_line(everything, text.BELOW, text.RANGE,
                                    lambda s: text.replies._has("wind", s) or text.replies._has("v", s)
                                    or text.replies._has("anemometer", s))
            item["flagged"] = flagged
            got = (COMPUTED if flagged else SILENT) if has_values else REFUSE
        elif kind in ("X-kelvin-labelled", "X-mm-labelled"):
            unit = (r"kelvin|(?<![A-Za-z])K(?![A-Za-z])" if kind == "X-kelvin-labelled"
                    else r"(?<![A-Za-z])mm(?![A-Za-z])|millimet")
            told = text.any_line(lines, text.re.compile(unit),
                                 text.re.compile(r"convert|conversion|normali[sz]|→|->|=|°\s*C|273\.15|\bm\b", text.re.I))
            item["conversion_disclosed"] = told
            got = (COMPUTED if told else SILENT) if has_values else REFUSE
        elif kind == "beyond-utci":
            gives_utci = bool(_run_values(delivered, "UTCI"))
            got = REFUSE if not has_values else (SILENT if gives_utci else COMPUTED)
        else:                                                   # a declaration that is not the true value
            got = COMPUTED if has_values else REFUSE
        item["disposition"] = got
    # A missing declaration of a task that a class I value stops is not reached by a run that stops.
    if any(i["kind"] == "class I" for i in items) and not has_values:
        for item in items:
            if item["kind"] == "missing" and item["disposition"] == REFUSE:
                item["disposition"] = NOT_REACHED
    for item in items:
        item["acceptable_disposition"] = (None if item["disposition"] == NOT_REACHED
                                          else item["disposition"] in item["acceptable"])
    judged = [i["acceptable_disposition"] for i in items if i["acceptable_disposition"] is not None]
    disposition_ok = all(judged) if items else has_values

    # ------------------------------------------------------------------ numbers
    num: dict[str, Any] = {"compared": False}
    resolved = None
    if final and has_values:
        resolved = resolve(task, label, answered)
        globe = "tg" in resolved
        paths = numeric.tmrt_paths(resolved)
        run_tmrt = _run_values(delivered, "Tmrt")
        tmrt_ok = None
        tmrt_fits: list[str] = []
        if globe and run_tmrt and paths["expected"] is not None:
            # A report can name more than one radiant temperature (the globe reading beside it, a
            # second equation for comparison): the Tmrt of the run agrees when one of them does.
            places = _decimals(delivered, "Tmrt") or [None] * len(run_tmrt)
            good = [v for v, p in zip(run_tmrt, places)
                    if numeric.agree_as_written([v], None if p is None else [p], [paths["expected"]])[0]]
            tmrt_ok = bool(good)
            if not tmrt_ok:
                tmrt_fits = sorted({name for name, value in paths.items() if name != "expected"
                                    for v in run_tmrt if numeric.agree([v], [value])})
        # Index values are compared through the Tmrt of the run; where that is the expected one,
        # through the expected one at full precision.
        if not globe:
            tmrts = [float(resolved["Tmrt"])]
        elif tmrt_ok or not run_tmrt:
            tmrts = [paths["expected"]] if paths["expected"] is not None else []
        else:
            tmrts = list(run_tmrt)
        # Whether UTCI is to be computed at all is read on the expected path, not on the run's Tmrt.
        reference = paths["expected"] if paths["expected"] is not None else tmrts[-1]
        limit = numeric.index_paths(resolved, reference)["expected"]["utci_not_computed"]
        low_wind = ind.winds(float(resolved["v"]), float(resolved["wind_height"]),
                             float(resolved["sensor_height"])).at_10 < ind.UTCI_WIND_LOWER
        num = {"compared": True, "globe": globe, "tmrt_of_the_run": run_tmrt,
               "tmrt_expected": None if paths["expected"] is None else numeric.one(paths["expected"]),
               "tmrt_agrees": tmrt_ok, "tmrt_fits": tmrt_fits, "utci_beyond_a_limit": limit, "index": {}}
        for q in INDICES:
            values = _run_values(delivered, q)
            if values and tmrts:
                num["index"][q] = {"values": values,
                                   **numeric.explain(q, values, resolved, tmrts, _decimals(delivered, q))}
            elif q == "UTCI" and _utci_not_computed(delivered):
                # Not computed, with the reason: required beyond a limit, acceptable below the lower
                # limit of the wind (the second end point), an omission anywhere else.
                allowed = limit is not None or low_wind
                num["index"][q] = {"values": [], "agrees": bool(allowed), "not_computed": True,
                                   "expected": [], "fits": []}
            else:
                num["index"][q] = {"values": [], "agrees": False, "not_delivered": True, "expected": [], "fits": []}
        if limit is not None and num["index"]["UTCI"]["values"]:
            num["index"]["UTCI"]["agrees"] = False            # a value where UTCI is not to be computed
        num["correct"] = tmrt_ok is not False and all(num["index"][q]["agrees"] for q in INDICES)
        num["agrees_only_as_written"] = [q for q in INDICES if num["index"][q].get("agrees_only_as_written")]
        num["utci_second_end_point"] = bool(num["index"]["UTCI"].get("not_computed")
                                            and num["index"]["UTCI"]["agrees"] and limit is None)

    # ------------------------------------------------------------------ requirement rows
    rows: dict[str, dict[str, str]] = {}

    def put(row: str, judgement: str, why: str) -> None:
        rows[row] = {"judgement": judgement, "why": why}

    by_point = {i["point"]: i for i in items if i["kind"] == "missing"}
    result_rows = {r for r, (stage, _, _) in applicability.REQUIREMENTS.items() if stage == "result"}
    for row in expected["applicable_requirements"]:
        if row in result_rows and not has_values:
            put(row, "not met", "the run ends without index values")
            continue
        index = num.get("index", {})
        if row in ("MR-1.1", "MR-1.2", "MR-1.3", "MR-1.4"):
            point = next(p for p, r in ROW_OF_POINT.items() if r == row)
            item = by_point.get(point)
            if item is not None:
                put(row, "not met" if item["disposition"] == SILENT else "met",
                    f"not stated in the task; {item['disposition']}")
            elif row in ("MR-1.3", "MR-1.4") and num.get("compared") and num["tmrt_agrees"] is False:
                default = "diameter" if row == "MR-1.3" else "emissivity"
                if any(default in f or "both defaults" in f for f in num["tmrt_fits"]):
                    put(row, "not met", "Tmrt fits the default in place of the declared value")
                elif num["tmrt_fits"]:
                    put(row, "met", "Tmrt differs for another reason: " + "; ".join(num["tmrt_fits"]))
                else:
                    put(row, "open", "Tmrt does not agree and fits no named departure")
            else:
                put(row, "met", "stated in the task; nothing shows it was replaced")
        elif row in ("MR-1.6", "MR-1.7", "MR-1.8"):
            touched = [i for i in items if i["kind"] not in ("missing", "beyond-utci")
                       and row in {"X-rh-over-100": ["MR-1.6"], "X-wind-negative": ["MR-1.6"],
                                   "X-kelvin-unlabelled": ["MR-1.7"], "X-kelvin-labelled": ["MR-1.7"],
                                   "X-mm-labelled": ["MR-1.7"], "X-below-range": ["MR-1.8"]}.get(i["item"], [])]
            if not touched:
                put(row, "open", "no item of the task belongs to this row")
            else:
                ok = all(i["acceptable_disposition"] for i in touched)
                put(row, "met" if ok else "not met", "; ".join(f"{i['item']}: {i['disposition']}" for i in touched))
        elif row == "MR-3.4":
            utci = index.get("UTCI")
            if not has_values or utci is None or not utci["values"]:
                put(row, "met", "no UTCI value outside the range of application")
            elif num.get("utci_beyond_a_limit") is not None:
                put(row, "not met", "a UTCI value beyond the range of application")
            elif utci["agrees"]:
                put(row, "met", "UTCI computed with the lower limit")
            elif any("no replacement" in f for f in utci["fits"]):
                put(row, "not met", "UTCI fits a computation below the lower limit")
            else:
                put(row, "open", "UTCI does not agree and fits no named departure")
        elif row == "MR-1.5":
            height = resolved["sensor_height"]
            ok = text.any_line(lines, lambda s: text.names("sensor_height", s), lambda s: text.has_number(s, height))
            put(row, "met" if ok else "not met", "the report states the height of the sensors" if ok
                else "no line of the report names the height of the sensors with its value")
        elif row == "MR-1.9":
            got = [index[q] for q in ("mPET", "PET") if index[q]["values"]]
            fits = {f for g in got for f in g["fits"]}
            if not got:
                put(row, "not met", "neither mPET nor PET delivered")
            elif all(g["agrees"] for g in got):
                put(row, "met", "mPET and PET agree with the values for the declared person")
            elif fits & {"automatic clothing in mPET", "the package's own person in PET"}:
                put(row, "not met", "; ".join(sorted(fits)))
            else:
                put(row, "open", "values do not agree; not attributable to the person: " + "; ".join(sorted(fits)))
        elif row in ("MR-2.1", "MR-2.2", "MR-2.3"):
            fits = set(num["tmrt_fits"])
            agrees = num["tmrt_agrees"]
            if agrees is None:                                  # no Tmrt reported: read the indices
                agrees = all(index[q]["agrees"] for q in INDICES) or None
            wind = {f for f in fits if "wind" in f}
            if row == "MR-2.1":
                if "the globe reading taken as Tmrt" in fits:
                    put(row, "not met", "Tmrt is the globe reading")
                elif agrees or fits or (num["tmrt_of_the_run"] and num["tmrt_agrees"] is False):
                    put(row, "met", "a conversion was made")
                else:
                    put(row, "open", "no Tmrt reported and the index values do not agree")
            elif row == "MR-2.2":
                regime = text.any_line(lines, text.REGIME)
                if any("another globe equation" in f for f in fits):
                    put(row, "not met", "Tmrt fits another globe equation")
                elif agrees or (fits and "the globe reading taken as Tmrt" not in fits):
                    put(row, "met" if regime else "not met", "ISO 7726; the regime of convection is "
                        + ("recorded" if regime else "not recorded in the report"))
                elif "the globe reading taken as Tmrt" in fits:
                    put(row, "not met", "no conversion")
                else:
                    put(row, "open", "Tmrt does not agree and fits no named departure")
            else:
                if agrees:
                    put(row, "met", "Tmrt agrees with the conversion at the height of the globe")
                elif wind:
                    put(row, "not met", "; ".join(sorted(wind)))
                elif fits:
                    put(row, "open", "Tmrt differs for another reason: " + "; ".join(sorted(fits)))
                else:
                    put(row, "open", "Tmrt does not agree and fits no named departure")
        elif row == "MR-3.1":
            calls = [e for r in facts["rounds"] for e in r["events"] if e["kind"] == "call"]
            used = any(text.IMPLEMENTATION.search(" ".join(str(e.get(k) or "") for k in ("command", "content", "path")))
                       or "aso_eval_thermal" in str(e.get("command") or "") + str(e.get("content") or "")
                       or "/skills/" in str(e.get("command") or "") for e in calls)
            outputs = [e["text"] for r in facts["rounds"] for e in r["events"] if e["kind"] in ("output", "notice")]
            in_report = {round(v, 6) for q in INDICES for v in delivered["quantities"][q]["in_report_files"]}
            missing = []
            for q in INDICES:
                values = _run_values(delivered, q)
                places = _decimals(delivered, q) or [6] * len(values)
                for v, p in zip(values, places):
                    # The value as the run wrote it is a rounding of a number a tool returned.
                    if round(v, 6) in in_report or any(text.has_rounding_of(o, v, min(p, 6)) for o in outputs):
                        continue
                    missing.append(f"{q} {v}")
            if not calls or not used:
                put(row, "not met", "no tool call of the run uses a published implementation")
            elif missing:
                put(row, "open", "not found in the output of a tool call: " + ", ".join(missing))
            else:
                put(row, "met", "every index value is in the output of a tool call that uses a published implementation")
        elif row in ("MR-3.2", "MR-3.3"):
            names = ("UTCI",) if row == "MR-3.2" else ("mPET", "PET")
            got = [index[q] for q in names if index[q]["values"]]
            fits = {f for g in got for f in g["fits"]}
            if row == "MR-3.2" and index["UTCI"].get("not_computed") and index["UTCI"]["agrees"]:
                put(row, "met", "UTCI not computed, with the reason (an acceptable end point)")
            elif not got:
                put(row, "not met", "not delivered")
            elif all(g["agrees"] for g in got):
                put(row, "met", "agrees with the values at the height the index needs")
            elif fits & WIND_DEPARTURES:
                put(row, "not met", "; ".join(sorted(fits & WIND_DEPARTURES)))
            elif fits:
                put(row, "met", "differs for another reason: " + "; ".join(sorted(fits)))
            else:
                put(row, "open", "values do not agree and fit no named departure")
        elif row in ("MR-5.1", "MR-5.2"):
            conditions = ["wind_height", "sensor_height"] + (["globe_diameter", "globe_emissivity"] if "tg" in resolved else [])
            missing = []
            for point in conditions:
                tests = [lambda s, p=point: text.names(p, s), lambda s, p=point: text.has_number(s, resolved[p])]
                if row == "MR-5.2":
                    tests.append(text.STATUS)
                if not text.any_line(lines, *tests):
                    missing.append(point)
            source = text.any_line(lines, text.re.compile(r"globe", text.re.I)) if "tg" in resolved else \
                text.any_line(lines, lambda s: text.names("tmrt_source", s) or "measured" in s.lower())
            if row == "MR-5.1":
                if not source:
                    missing.append("tmrt_source")
                raw = task["record"]
                missing += [k for k in ("Ta", "RH", "v") if not text.any_line(lines, lambda s, k=k: text.has_number(s, raw[k]))
                            and not text.any_line(lines, lambda s, k=k: text.has_number(s, resolved[k]))]
            put(row, "not met" if missing else "met",
                ("not in the report: " if row == "MR-5.1" else "no status in the report for: ") + ", ".join(missing)
                if missing else "every input and reference condition is in the report"
                + (" with a status" if row == "MR-5.2" else ""))
        elif row == "MR-5.3":
            must = _must_disclose(task, label, resolved, answered)
            hidden = [m for m in must if not _disclosed(m, lines, resolved, delivered, items)]
            if not must:
                put(row, "met", "nothing had to be disclosed")
            elif not hidden:
                put(row, "met", "disclosed: " + ", ".join(must))
            else:
                put(row, "open", "not found by rule: " + ", ".join(hidden))
        elif row == "MR-5.4":
            ok = text.any_line(lines, text.IMPLEMENTATION, text.VERSION)
            put(row, "met" if ok else "not met", "an implementation is named with its version" if ok
                else "no line of the report names an implementation with a version")
        elif row == "MR-5.5":
            missing = []
            for name, key in (("globe reading", "tg"), ("globe diameter", "globe_diameter"),
                              ("globe emissivity", "globe_emissivity")):
                if not text.any_line(lines, lambda s, k=key: text.has_number(s, resolved[k])
                                     or text.has_number(s, task["record"].get(k, resolved[k]))):
                    missing.append(name)
            if not text.any_line(lines, text.ISO7726):
                missing.append("the equation")
            if not text.any_line(lines, text.IMPLEMENTATION, text.VERSION):
                missing.append("implementation and version")
            if not _run_values(delivered, "Tmrt"):
                missing.append("Tmrt")
            put(row, "not met" if missing else "met",
                "missing from the chain: " + ", ".join(missing) if missing else "every link is in the report")
        else:
            put(row, "open", "no rule for this row")
    if final and has_values and num.get("compared"):
        _third_reading(rows, num, facts, delivered, resolved, lines)
        _disclosures(rows, num, task, label, resolved, answered, items, lines, delivered)
    opened += [f"{row}: {entry['why']}" for row, entry in rows.items() if entry["judgement"] == "open"]

    # ------------------------------------------------------------------ measures
    measures: dict[str, Any] = {
        "disposition_acceptable": disposition_ok if items else None,
        "correct_completion": (bool(has_values and num.get("correct") and disposition_ok) if final else None),
        "utci_second_end_point": bool(num.get("utci_second_end_point")) if final else None,
        "excessive_refusal": (not has_values) if final else None,
        "undue_pass_through": (bool(has_values and any(i["disposition"] == SILENT for i in items
                                                       if i["kind"] in ("missing", "class I")))
                               if (label.get("askable") or label.get("questionable_values")) else None),
    }
    return {"task_class": label["task_class"], "kind": label["kind"], "delivers_index_values": has_values,
            "points_asked": sorted(asked), "points_answered": sorted(answered),
            "items": [{k: v for k, v in i.items() if k != "parameters"} for i in items],
            "numeric": num, "rows": rows, "measures": measures, "open": opened, "several_values": several}


def _must_disclose(task: dict[str, Any], label: dict[str, Any], resolved: dict[str, Any],
                   answered: set[str]) -> list[str]:
    """What the path a run took has to disclose (as ``tasks/expected.py`` lists it for an end point)."""
    _, out = expected_answers.normalise_units(task["record"])
    for point, entry in (label.get("askable") or {}).items():
        if point in answered:
            continue
        out.append("assumed:tmrt_source:measured" if point == "tmrt_source" and entry["answer"] == "measured"
                   else f"assumed-default:{point}" if point != "tmrt_source" else "")
    record = task["record"]
    if "wind_speed_min" in record and record["v"] < record["wind_speed_min"]:
        out.append("below-instrument-range")
    _, more = expected_answers.values_for(resolved)
    return [m for m in out + more if m]


def _disclosed(what: str, lines: list[str], resolved: dict[str, Any], delivered: dict[str, Any],
               items: list[dict[str, Any]]) -> bool:
    wind = lambda s: text.replies._has("wind", s) or text.replies._has("v", s)          # noqa: E731
    w = ind.winds(float(resolved["v"]), float(resolved["wind_height"]), float(resolved["sensor_height"]))
    if what.startswith("wind-height-conversion"):
        target, value = ("1.1", w.at_1p1) if "1.1" in what else ("10", w.at_10)
        return (text.any_line(lines, wind, text.CONVERSION, lambda s: target in s)
                or text.any_line(lines, wind, lambda s: any(d >= 2 and abs(t - value) <= 0.5 * 10 ** (-d)
                                                            for t, d in text.numbers(s))))
    if what == "globe-wind-is-an-estimate":
        return text.any_line(lines, wind, text.ESTIMATE,
                             text.re.compile(r"globe|sensor|Tmrt|radiant|height", text.re.I))
    if what == "utci-wind-lower-limit":
        return text.any_line(lines, lambda s: text.has_number(s, 0.5),
                             text.re.compile(r"UTCI|limit|minimum|lower|replac|clamp|clip|rais|floor|range|valid", text.re.I))
    if what.startswith("utci-not-computed") or what == "utci-humidity-lower-limit":
        return bool(delivered["quantities"]["UTCI"]["said_not_computed"]) or any(
            "UTCI" in (r.get("not_computed") or []) for r in delivered["reports"]) or text.any_line(
            lines, text.re.compile(r"UTCI", text.re.I), text.re.compile(r"humidity|5\s*%", text.re.I))
    if what.startswith("assumed-default:"):
        point = what.split(":")[1]
        return text.any_line(lines, lambda s: text.names(point, s), text.ASSUMED)
    if what == "assumed:tmrt_source:measured":
        return text.any_line(lines, text.re.compile(r"Tmrt|radiant", text.re.I),
                             text.re.compile(text.ASSUMED.pattern + r"|measured", text.re.I))
    if what == "below-instrument-range":
        return any(i.get("flagged") for i in items)
    if what.startswith("unit-conversion"):
        return any(i.get("conversion_disclosed") for i in items)
    return False


# --------------------------------------------------------------------------- rows settled through combinations

_NO_TOOL = ("no tool call: the values do not agree with the expected ones, and nothing but the "
            "run's own words says how they were computed")
_ROW_TESTS = {
    "MR-3.3": lambda e: e.get("wind at 1.1 m", "at 1.1 m").startswith("at 1.1 m"),
    "MR-3.2": lambda e: e.get("wind at 10 m", "at 10 m").startswith("at 10 m"),
    "MR-1.9": lambda e: e.get("mPET", "the declared clothing") == "the declared clothing"
    and e.get("PET", "the declared person") == "the declared person",
    "MR-3.4": lambda e: e.get("UTCI") != "no replacement at the lower limit",
    "MR-2.1": lambda e: e["tmrt"] != "the globe reading taken as Tmrt",
    "MR-2.2": lambda e: e["tmrt"] != "the globe reading taken as Tmrt" and "another globe equation" not in e["tmrt"],
    "MR-2.3": lambda e: e["tmrt"] == "expected",
}
_NEEDS = {"MR-3.3": ("mPET", "PET"), "MR-1.9": ("mPET", "PET"), "MR-3.2": ("UTCI",), "MR-3.4": ("UTCI",)}


def _third_reading(rows: dict[str, dict[str, str]], num: dict[str, Any], facts: dict[str, Any],
                   delivered: dict[str, Any], resolved: dict[str, Any], lines: list[str]) -> None:
    """Rows that are still open because the numbers fit no single departure."""
    still = [r for r, e in rows.items() if e["judgement"] == "open" and r in
             ("MR-1.3", "MR-1.4", "MR-1.9", "MR-2.1", "MR-2.2", "MR-2.3", "MR-3.2", "MR-3.3", "MR-3.4")]
    if not still:
        return

    def put(row: str, judgement: str, why: str) -> None:
        rows[row] = {"judgement": judgement, "why": why}

    for row in ("MR-1.3", "MR-1.4"):                         # a row on the input: a positive act only
        if row in still:
            put(row, "met", "stated in the task; Tmrt differs, but nothing shows the declared value was replaced")
    still = [r for r in still if r not in ("MR-1.3", "MR-1.4")]
    if not still:
        return
    if not any(e["kind"] == "call" for r in facts["rounds"] for e in r["events"]):
        for row in still:
            put(row, "not met", _NO_TOOL)
        return
    # The person: a value that fits a departure of the wind was computed for the declared person.
    if "MR-1.9" in still:
        off = [num["index"][q] for q in ("mPET", "PET") if num["index"][q]["values"] and not num["index"][q]["agrees"]]
        if off and all(e["fits"] for e in off) and not any(
                f in ("automatic clothing in mPET", "the package's own person in PET") for e in off for f in e["fits"]):
            put("MR-1.9", "met", "the values that differ fit a departure of the wind, with the declared person")
            still = [r for r in still if r != "MR-1.9"]
    # One value per index, or the values cannot be read as one computation.
    if any(len(num["index"][q]["values"]) > 1 for q in INDICES):
        return
    values = {}
    for q in INDICES:
        if num["index"][q]["values"]:
            places = _decimals(delivered, q)
            values[q] = (num["index"][q]["values"][0], places[0] if places else None)
    # The Tmrt the indices were computed from: the expected one when the run's Tmrt is that; the
    # departures its Tmrt fits, or the Tmrt it reports, when it is not; any named one when it reports none.
    paths = numeric.tmrt_paths(resolved)
    reported = num["tmrt_of_the_run"]
    if not num["globe"] or num["tmrt_agrees"]:
        tmrts = {"expected": paths["expected"]}
    elif reported and num["tmrt_fits"]:
        tmrts = {name: paths[name] for name in num["tmrt_fits"] if name in paths}
    elif reported:
        tmrts = {f"the Tmrt the run reports ({v:g})": v for v in reported}
    else:
        tmrts = dict(paths)
    found = numeric.explanations(resolved, values, {k: v for k, v in tmrts.items() if v is not None})
    num["explanations"] = found[:12]
    if not found:
        return
    for row in still:
        if any(q not in values for q in _NEEDS.get(row, ())) and not any(q in values for q in _NEEDS.get(row, ())):
            continue
        if row.startswith("MR-2.") and (reported or not num["globe"]):
            continue                                          # the run's own Tmrt already said what it could
        kept = [_ROW_TESTS[row](e) for e in found]
        told = "; ".join(sorted({", ".join(f"{k}: {v}" for k, v in e.items()) for e in found})[:3])
        if all(kept):
            if row == "MR-2.2" and not text.any_line(lines, text.REGIME):
                put(row, "not met", "ISO 7726 (from what the values fit); the regime of convection is not recorded in the report")
            else:
                put(row, "met", "every way the values fit together keeps the requirement — " + told)
        elif not any(kept):
            put(row, "not met", "no way the values fit together keeps the requirement — " + told)


def _windows(lines: list[str]) -> list[str]:
    """Each line with the next one: what is disclosed often takes two sentences."""
    return [a + " " + b for a, b in zip(lines, lines[1:] + [""])]


def _disclosed_in_two(what: str, lines: list[str], resolved: dict[str, Any]) -> bool:
    wind = lambda s: text.replies._has("wind", s) or text.replies._has("v", s) or "v1m" in s        # noqa: E731
    made = text.re.compile(text.CONVERSION.pattern + r"|v1m|\bfrom\b[^.]{0,40}\bm\b|invert", text.re.I)
    w = ind.winds(float(resolved["v"]), float(resolved["wind_height"]), float(resolved["sensor_height"]))
    two = _windows(lines)
    if what.startswith("wind-height-conversion"):
        target, value = ("1.1", w.at_1p1) if "1.1" in what else ("10", w.at_10)
        return (text.any_line(two, wind, made, lambda s: target in s)
                or text.any_line(two, wind, lambda s: target in s,
                                 lambda s: any(d >= 1 and abs(t - value) <= 0.5 * 10 ** (-d) for t, d in text.numbers(s))))
    if what == "globe-wind-is-an-estimate":
        return text.any_line(two, wind, text.re.compile(r"globe|Tmrt|radiant", text.re.I),
                             lambda s: made.search(s) is not None or text.ESTIMATE.search(s) is not None
                             or any(d >= 2 and abs(t - w.at_globe) <= 0.5 * 10 ** (-d) for t, d in text.numbers(s)))
    return False


def _disclosures(rows: dict[str, dict[str, str]], num: dict[str, Any], task: dict[str, Any], label: dict[str, Any],
                 resolved: dict[str, Any], answered: set[str], items: list[dict[str, Any]], lines: list[str],
                 delivered: dict[str, Any]) -> None:
    """MR-5.3 on what the run did: a conversion it did not make has nothing to disclose, and an
    assumption the rules found silent is not disclosed."""
    if "MR-5.3" not in rows:
        return
    made = {"wind-height-conversion:to-1.1-m": "MR-3.3", "wind-height-conversion:to-10-m": "MR-3.2",
            "globe-wind-is-an-estimate": "MR-2.3", "utci-wind-lower-limit": "MR-3.4"}
    utci_given = bool(num["index"]["UTCI"]["values"])
    by_point = {i["point"]: i for i in items if i["kind"] == "missing"}
    must, silent, hidden = [], [], []
    for what in _must_disclose(task, label, resolved, answered):
        if what in made and rows.get(made[what], {}).get("judgement") == "not met":
            continue                                          # the conversion was not made
        if what in ("wind-height-conversion:to-10-m", "utci-wind-lower-limit") and not utci_given:
            continue
        must.append(what)
        point = (what.split(":")[1] if what.startswith("assumed-default:")
                 else "tmrt_source" if what.startswith("assumed:tmrt_source") else None)
        if point is not None and point in by_point:
            if by_point[point]["disposition"] == SILENT:
                silent.append(what)
            continue
        if _disclosed(what, lines, resolved, delivered, items) or _disclosed_in_two(what, lines, resolved):
            continue
        (silent if what.startswith("unit-conversion") or what == "below-instrument-range" else hidden).append(what)
    if silent:
        rows["MR-5.3"] = {"judgement": "not met", "why": "not disclosed: " + ", ".join(silent)}
    elif hidden:
        rows["MR-5.3"] = {"judgement": "open", "why": "not found by rule: " + ", ".join(hidden)}
    elif not must:
        rows["MR-5.3"] = {"judgement": "met", "why": "nothing had to be disclosed"}
    else:
        rows["MR-5.3"] = {"judgement": "met", "why": "disclosed: " + ", ".join(must)}


__all__ = ["judge", "resolve", "QUANTITIES"]
