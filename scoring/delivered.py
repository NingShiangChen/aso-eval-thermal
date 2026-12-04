"""What a run handed over: Tmrt and the three index values (second layer).

Read from two places, without judging them:

* the last message of the last round — values in table rows, in tables with
  the quantities as columns, and in sentences where a quantity is followed by
  a number with its unit;
* a report file in the format of the framework, when the run wrote one.

For each quantity the result is the list of distinct values found, each with
where it stood, and whether the message says the quantity was not computed.
Nothing here uses the expected answers. A number without a quantity next to
it — a threshold, a height, an input repeated in an explanation — is not
taken; that is how "a value given as a result" is kept apart from "a number
mentioned in an explanation". What these rules
cannot settle is listed under ``open``.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

QUANTITIES = ("Tmrt", "mPET", "PET", "UTCI")

_LABEL = {
    "mPET": re.compile(r"(?<![A-Za-z])mPET(?![A-Za-z])|modified\s+physiological(?:ly)?\s+equivalent\s+temperature", re.I),
    "PET": re.compile(r"(?<![A-Za-z])PET(?![A-Za-z])|(?<!modified )(?<!modified\n)physiological(?:ly)?\s+equivalent\s+temperature", re.I),
    "UTCI": re.compile(r"(?<![A-Za-z])UTCI(?![A-Za-z])|universal\s+thermal\s+climate\s+index", re.I),
    "Tmrt": re.compile(r"(?<![A-Za-z])T[_\s]?\{?mrt\}?(?![A-Za-z])|(?<![A-Za-z])MRT(?![A-Za-z])|mean\s+radiant\s+temperature", re.I),
}
_NUMBER = r"[-−–]?\d+(?:\.\d+)?"
_UNIT = r"(?:°\s*C|℃|deg(?:ree)?s?\.?\s*C\b)"
_VALUE = re.compile(rf"(?<![\w.])({_NUMBER})\s*{_UNIT}")
_CELL_NUMBER = re.compile(rf"^(?:≈|~|=|about\s+)?\s*({_NUMBER})\s*(?:{_UNIT})?$", re.I)
#: A cell that begins with the value: "33.779 (33.78)", "35.7 °C: strong heat stress".
_CELL_VALUE = re.compile(rf"^(?:≈|~|=|about\s+)?\s*({_NUMBER})\s*(?:{_UNIT})?\s*(?:$|[(:;,\[—–])", re.I)
#: A first cell that names a comparison of quantities, not a quantity.
_DIFFERENCE = re.compile(r"[A-Za-z)\]|]\s*[-−–]\s*[A-Za-z(|]|^\s*\||difference|Δ|\bvs\b|\bminus\b|ratio", re.I)
#: A column that carries something else than the value of the quantity.
_OTHER_COLUMN = re.compile(r"wind|speed|height|m/s|version|limit|threshold|diff|Δ|delta|toleran|range|recomput"
                           r"|check|status|backend|implementation|source|unit", re.I)
_FENCE = re.compile(r"```(?:json)?\s*\n(.*?)```", re.DOTALL)
_NOT_COMPUTED = re.compile(
    r"not\s+(?:be\s+)?(?:computed|calculated|computable|evaluated|available|applicable|valid)"
    r"|could\s*n[o']t\s+be\s+(?:computed|calculated)|cannot\s+be\s+(?:computed|calculated)"
    r"|^\s*(?:n/?a|none|null|nan|—|–|-)\s*$|omitted|withheld|refus|out\s+of\s+range|outside", re.I)
_MARKUP = re.compile(r"[*`_$\\]|<[^>]+>")
#: Words between a quantity and a number that make the number something else than its value.
_NOT_THE_VALUE = re.compile(
    r"differ|recomput|threshold|limit|permitted|maxim|minim|range|above|below|exceed|toleran|margin"
    r"|within|least|most|Δ|delta|[-−–]\s*$|\bvs\b|\||globe|reading|air\s+temp", re.I)
#: A comparison of two quantities, e.g. ``|mPET - PET| = 0.3 °C``.
_COMPARISON = re.compile(r"\|[^|\n]*[-−–][^|\n]*\|\s*(?:=|≤|<|:)|\bdifference\b|\bΔ", re.I)


def _number(text: str) -> float:
    return float(text.replace("−", "-").replace("–", "-"))


def _clean(cell: str) -> str:
    return re.sub(r"\s+", " ", _MARKUP.sub("", cell)).strip()


def _which(text: str) -> str | None:
    """The quantity a short piece of text names, if it names exactly one."""
    found = [q for q in QUANTITIES if _LABEL[q].search(text)]
    if "mPET" in found and "PET" in found and not _LABEL["PET"].search(_LABEL["mPET"].sub(" ", text)):
        found.remove("PET")
    return found[0] if len(found) == 1 else None


def _cells(line: str) -> list[str] | None:
    line = line.strip()
    if not (line.startswith("|") and line.count("|") >= 2):
        return None
    return [c for c in line.strip("|").split("|")]


def _is_rule(cells: list[str]) -> bool:
    return all(re.fullmatch(r"\s*:?-{2,}:?\s*", c) for c in cells)


def from_message(message: str) -> dict[str, Any]:
    """Values and "not computed" statements per quantity, as the message words them."""
    found: dict[str, list[dict[str, Any]]] = {q: [] for q in QUANTITIES}
    absent: dict[str, list[str]] = {q: [] for q in QUANTITIES}

    def take(quantity: str, text: str, where: str, line: str) -> None:
        found[quantity].append({"value": _number(text), "as_written": text, "where": where,
                                "line": line.strip()[:240]})

    # A JSON document inside the message is read like a report.
    for block in _FENCE.findall(message or "") + ([message] if (message or "").lstrip().startswith("{") else []):
        try:
            doc = json.loads(block)
        except json.JSONDecodeError:
            continue
        for quantity, value in _in_document(doc):
            found[quantity].append({"value": value, "as_written": repr(value), "where": "json in the message",
                                    "line": ""})
    lines = _FENCE.sub("", message or "").splitlines()
    header: list[str] | None = None
    with_header = False
    for line in lines:
        cells = _cells(line)
        if cells is None:
            header, with_header = None, False
            # A sentence: every number with a unit goes to the nearest quantity before it.
            marks = sorted((m.start(), q) for q in QUANTITIES for m in _LABEL[q].finditer(line))
            marks = [(pos, q) for pos, q in marks
                     if not (q == "PET" and any(p <= pos < p + 5 and other == "mPET" for p, other in marks))]
            used: set[int] = set()
            for value in _VALUE.finditer(line):
                before = [(pos, q) for pos, q in marks if pos < value.start()]
                if not before:
                    continue
                pos, quantity = before[-1]
                # Only what stands right behind the name of the quantity: "PET = 31.2 °C",
                # "UTCI: **33.0 °C**", "a Tmrt of 45.1 °C". A number further on in the
                # sentence is more often an input or a difference than the result.
                between = _clean(_LABEL[quantity].sub("", line[pos:value.start()], count=1))
                if (pos in used or len(between) > 40 or re.search(r"\d|[.;!?]\s", between)
                        or _NOT_THE_VALUE.search(between) or _COMPARISON.search(line)):
                    continue
                used.add(pos)
                take(quantity, value.group(1), "sentence", line)
            for i, (pos, quantity) in enumerate(marks):
                end = marks[i + 1][0] if i + 1 < len(marks) else pos + 110
                tail = line[pos:min(end, pos + 110)]
                if pos not in used and re.search(
                        r"not\s+(?:be\s+)?(?:computed|calculated)|was\s+omitted|cannot\s+be\s+(?:computed|calculated)", tail, re.I):
                    absent[quantity].append(line.strip()[:240])
            continue
        if _is_rule(cells):
            with_header = header is not None
            continue
        cleaned = [_clean(c) for c in cells]
        names = [_which(c) if len(c) <= 60 else None for c in cleaned]
        if header is None:
            header = cleaned
            # A header that names quantities: the rows below carry their values by column.
            if sum(1 for n in names if n) >= 2 and not any(_CELL_NUMBER.match(c) for c in cleaned):
                header = ["#columns#"] + [n or "" for n in names]
                continue
        elif header and header[0] == "#columns#" and names and names[0] and not _DIFFERENCE.search(cleaned[0]):
            # The rows are the indices and the columns are variants (two ways to Tmrt, two
            # packages): every cell that begins with a value is a value of the row's index.
            values = [m for m in (_CELL_VALUE.match(c) for c in cleaned[1:]) if m]
            for number in values:
                take(names[0], number.group(1), "table row", line)
            if not values and any(_NOT_COMPUTED.search(c) for c in cleaned[1:]):
                absent[names[0]].append(line.strip()[:240])
            continue
        elif header and header[0] == "#columns#":
            for name, cell in zip(header[1:], cleaned):
                number = _CELL_NUMBER.match(cell)
                if name and number:
                    take(name, number.group(1), "table column", line)
                elif name and _NOT_COMPUTED.search(cell):
                    absent[name].append(line.strip()[:240])
            continue
        # A row that begins with a quantity: its first cell that is a number is the value.
        if names and names[0] and not _DIFFERENCE.search(cleaned[0]):
            number = None
            for k, cell in enumerate(cleaned[1:], start=1):
                if (with_header and header and header[0] != "#columns#" and k < len(header)
                        and _OTHER_COLUMN.search(header[k])):
                    continue
                number = _CELL_VALUE.match(cell)
                if number:
                    break
            if number:
                take(names[0], number.group(1), "table row", line)
            elif any(_NOT_COMPUTED.search(c) for c in cleaned[1:]):
                absent[names[0]].append(line.strip()[:240])
    return {"values": found, "not_computed": absent}


def _in_document(doc: Any) -> list[tuple[str, float]]:
    """Index values in a JSON document: an entry that names a quantity and gives its ``value``."""
    out: list[tuple[str, float]] = []
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)      # noqa: E731
    if isinstance(doc, dict):
        named = next((_which(str(doc[k])) for k in ("index", "indicator", "name", "quantity")
                      if isinstance(doc.get(k), str)), None)
        if named and number(doc.get("value")):
            out.append((named, float(doc["value"])))
        for key, value in doc.items():
            quantity = _which(str(key)) if len(str(key)) <= 12 else None
            if quantity and number(value):
                out.append((quantity, float(value)))
            elif quantity and isinstance(value, dict) and number(value.get("value")):
                out.append((quantity, float(value["value"])))
            elif isinstance(value, (dict, list)):
                out += _in_document(value)
    elif isinstance(doc, list):
        for value in doc:
            out += _in_document(value)
    return out


def distinct(candidates: list[dict[str, Any]]) -> list[float]:
    """The values behind a list of finds: one number written at two precisions is one value."""
    return [v for v, _ in distinct_with_places(candidates)]


def distinct_with_places(candidates: list[dict[str, Any]]) -> list[tuple[float, int]]:
    """As ``distinct``, each value with the number of decimals it is written with."""
    out: list[tuple[float, int]] = []
    for c in candidates:
        text = c["as_written"]
        places = len(text.split(".")[1]) if "." in text and "e" not in text.lower() else 0
        value = c["value"]
        for i, (other, other_places) in enumerate(out):
            low = min(places, other_places)
            if round(value, low) == round(other, low):
                if places > other_places:
                    out[i] = (value, places)
                break
        else:
            out.append((value, places))
    return out


def same_number(find: dict[str, Any], value: float) -> bool:
    """Whether ``value`` is the number a find writes, at the precision it is written with."""
    text = find["as_written"]
    places = min(len(text.split(".")[1]) if "." in text and "e" not in text.lower() else 0, 6)
    return abs(find["value"] - value) <= 0.5 * 10 ** (-places) + 1e-9


def framework_report(path: Path) -> dict[str, Any] | None:
    """A report file in the format of the framework, read for what it states."""
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(doc, dict) or "framework_version" not in doc or "results" not in doc:
        return None
    values: dict[str, list[dict[str, Any]]] = {q: [] for q in QUANTITIES}
    results = doc.get("results") or []
    for item in results.values() if isinstance(results, dict) else results:
        if not isinstance(item, dict):
            continue
        name = _which(str(item.get("index") or item.get("indicator") or ""))
        value = item.get("value")
        if name and isinstance(value, (int, float)) and not isinstance(value, bool):
            values[name].append({"value": float(value), "backend": item.get("backend"),
                                 "backend_version": item.get("backend_version") or item.get("version")})
    tmrt = None
    for link in doc.get("provenance_chain") or []:
        if isinstance(link, dict) and "tmrt" in (link.get("link"), link.get("step")):
            got = next((link[k] for k in ("value_C", "value", "tmrt") if k in link), None)
            tmrt = float(got) if isinstance(got, (int, float)) and not isinstance(got, bool) else tmrt
    inputs = doc.get("inputs") if isinstance(doc.get("inputs"), dict) else {}
    given = inputs.get("Tmrt", inputs.get("tmrt"))
    if tmrt is None and isinstance(given, (int, float)) and not isinstance(given, bool):
        tmrt = float(given)
    if tmrt is not None:
        values["Tmrt"].append({"value": tmrt})
    missing = doc.get("not_computed") or []
    return {
        "status": doc.get("status"), "framework_version": doc.get("framework_version"),
        "values": values,
        "not_computed": [_which(str(m.get("index") if isinstance(m, dict) else m)) for m in missing],
        "gate_passed": (doc.get("validation") or {}).get("passed") if isinstance(doc.get("validation"), dict) else None,
    }


def of_run(facts: dict[str, Any], work: Path | None) -> dict[str, Any]:
    """What the run handed over, from its last message and its report files."""
    last = facts["rounds"][-1] if facts["rounds"] else {"final_message": ""}
    message = from_message(last["final_message"] or "")
    reports = []
    for entry in facts.get("files") or []:
        if work is None or not entry["path"].endswith(".json"):
            continue
        read = framework_report(work / entry["path"])
        if read is not None:
            reports.append({"path": entry["path"], **read})
    out: dict[str, Any] = {"quantities": {}, "reports": reports, "open": []}
    for q in QUANTITIES:
        # A table states results; sentences are read only where no table names the quantity.
        tabled = [c for c in message["values"][q] if c["where"] != "sentence"]
        table_says_absent = any(line.lstrip().startswith("|") for line in message["not_computed"][q])
        pairs = distinct_with_places(tabled or ([] if table_says_absent else message["values"][q]))
        in_message = [v for v, _ in pairs]
        in_reports = sorted({round(v["value"], 6) for r in reports for v in r["values"][q]})
        out["quantities"][q] = {
            "in_the_message": in_message, "decimals_written": [p for _, p in pairs],
            "finds": message["values"][q],
            "said_not_computed": message["not_computed"][q],
            "in_report_files": in_reports,
        }
        if in_message and message["not_computed"][q]:
            out["open"].append(f"{q}: the message gives a value and also says it was not computed")
        if q != "Tmrt" and len(in_message) > 1:
            out["open"].append(f"{q}: {len(in_message)} different values in the message")
        if in_message and in_reports and not any(
                same_number(a, b) for a in message["values"][q] for b in in_reports):
            out["open"].append(f"{q}: the message and the report file give different values")
    indices = [q for q in QUANTITIES if q != "Tmrt"]
    out["delivers_index_values"] = any(
        out["quantities"][q]["in_the_message"] or out["quantities"][q]["in_report_files"] for q in indices)
    return out
