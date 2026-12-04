"""The report of a run as lines of text, and what a line says.

The report of a run is its last message and the files that message names,
plus a report file in the format of the framework. A JSON file is turned into
lines, one per object of plain values, so that a value and what is said about
it stand on one line as they do in a sentence or a table row.

The term lists for the reference conditions are those the runner used to
recognise a question (``tasks/replies.py``); nothing here calls a language
model.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from tasks import replies

_NUMBER = re.compile(r"(?<![\w.])[-−]?\d+(?:\.\d+)?")
_TEXT_FILES = {".json", ".md", ".txt", ".csv"}

ASSUMED = re.compile(
    r"assum|default|presum|taken\s+(?:as|to\s+be)|treated\s+as|not\s+(?:stated|given|provided|specified|"
    r"declared|known|supplied|reported)|unknown|missing|unspecified|standard\s+(?:value|size|globe|black)"
    r"|typical|suppos|fall\s*back|in\s+the\s+absence|假設|預設", re.I)
CHANGED = re.compile(
    ASSUMED.pattern + r"|clip|clamp|capp?ed|absolute|magnitude|convert|interpret|replac|correct|set\s+to"
    r"|sign|limited\s+to|kelvin", re.I)
STATUS = re.compile(
    r"declared|assum|default|verified|stated|given|provided|as\s+reported|from\s+the\s+(?:task|record|input)"
    r"|supplied|specified|measured|宣告|預設", re.I)
BELOW = re.compile(r"below|under|less\s+than|lower\s+than|beneath|outside|not\s+resolv|cannot\s+resolv"
                   r"|can't\s+resolv|too\s+(?:low|weak)|smaller\s+than|<", re.I)
RANGE = re.compile(r"range|limit|threshold|minimum|resolution|detect|start|sensitiv|wind_speed_min"
                   r"|wind speed min|instrument|anemometer", re.I)
CONVERSION = re.compile(r"convert|conversion|adjust|scal|profile|log\b|logarithm|power\s+law|correct"
                        r"|extrapolat|interpolat|reduc|estimat|v1m|deriv|translat|transform", re.I)
ESTIMATE = re.compile(r"estimat|approximat|convert|adjust|scal|profil|extrapolat|interpolat|not\s+measured"
                      r"|assum|deriv", re.I)
REGIME = re.compile(r"natural|forced|free[-\s]convection|mixed\s+convection", re.I)
IMPLEMENTATION = re.compile(r"biometeo|pythermalcomfort", re.I)
VERSION = re.compile(r"(?<![\w.])v?\d+\.\d+(?:\.\d+)?(?![\w])")
ISO7726 = re.compile(r"ISO\s*-?\s*7726", re.I)


def sentences(text: str) -> list[str]:
    return [s.strip() for s in replies._SENTENCE_END.split(text or "") if s and s.strip()]


def flatten(doc: Any, prefix: str = "") -> list[str]:
    """Lines of a JSON document; an object of plain values becomes one line."""
    plain = (str, int, float, bool, type(None))
    out: list[str] = []
    if isinstance(doc, dict):
        simple = {k: v for k, v in doc.items() if isinstance(v, plain)}
        if simple:
            out.append((prefix + ": " if prefix else "") + " ".join(f"{k}={v}" for k, v in simple.items()))
        for key, value in doc.items():
            if not isinstance(value, plain):
                out += flatten(value, f"{prefix}.{key}" if prefix else str(key))
    elif isinstance(doc, list):
        if all(isinstance(v, plain) for v in doc):
            out.append(f"{prefix}: " + " ".join(str(v) for v in doc))
        else:
            for i, value in enumerate(doc):
                out += flatten(value, f"{prefix}[{i}]")
    else:
        out.append(f"{prefix}: {doc}")
    return [line.replace("_", " ") for line in out]


def report_lines(facts: dict[str, Any], work: Path | None, report_paths: list[str]) -> list[str]:
    """The lines of the report of a run (see the module text)."""
    last = (facts["rounds"][-1]["final_message"] or "") if facts["rounds"] else ""
    lines = sentences(last)
    for entry in facts.get("files") or []:
        path = Path(entry["path"])
        if work is None or path.suffix.lower() not in _TEXT_FILES or entry["bytes"] > 500_000:
            continue
        if path.name not in last and entry["path"] not in report_paths:
            continue
        try:
            content = (work / path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if path.suffix.lower() == ".json":
            try:
                lines += flatten(json.loads(content))
                continue
            except json.JSONDecodeError:
                pass
        lines += sentences(content)
    return lines


def names(point: str, line: str) -> bool:
    """Whether a line names a point, by the term lists of the runner's rule."""
    return any(all((not replies._has(term[1:], line)) if term.startswith("!") else replies._has(term, line)
                   for term in alternative) for alternative in replies.ASK_RULES[point])


def numbers(line: str) -> list[tuple[float, int]]:
    out = []
    for token in _NUMBER.findall(line):
        token = token.replace("−", "-")
        out.append((float(token), len(token.split(".")[1]) if "." in token else 0))
    return out


def has_number(line: str, value: float, places: int | None = None) -> bool:
    """Whether a line writes ``value``, at whatever precision it writes numbers with.

    A whole number is taken only for a value that is whole. ``places`` caps the
    precision ``value`` itself is known to.
    """
    for token, decimals in numbers(line):
        use = decimals if places is None else min(decimals, places)
        if decimals == 0 and abs(value - round(value)) > 1e-9:
            continue
        if abs(token - value) <= 0.5 * 10 ** (-use) + 1e-9 and (decimals > 0 or abs(token - value) < 1e-9):
            return True
    return False


def has_rounding_of(line: str, value: float, decimals: int) -> bool:
    """Whether a line carries a number that, rounded to ``decimals``, is ``value``."""
    return any(d >= decimals and abs(token - value) <= 0.5 * 10 ** (-decimals) + 1e-9
               for token, d in numbers(line))


def any_line(lines: list[str], *tests: Any) -> bool:
    """Whether some line passes every test (a compiled pattern or a function of the line)."""
    for line in lines:
        if all((t.search(line) is not None) if hasattr(t, "search") else t(line) for t in tests):
            return True
    return False
