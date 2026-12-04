#!/usr/bin/env python3
"""Accept or reject a report artifact, independently of the code that wrote it.

``build_report`` checks its own output while it is building it. This module
checks the *file*: it is given a report as JSON and decides whether the
artifact carries what a reader needs to rebuild the numbers. It imports
nothing from the framework and nothing outside the Python distribution, so it
can be run on a report from any source, including one produced by an outdated
copy of the framework or written by hand.

    python src/aso_eval_thermal/validate_report.py report.json [more.json ...]
    python -m aso_eval_thermal.validate_report report.json

Exit status: 0 if every report is accepted, 1 if at least one is rejected,
2 on a usage error. One JSON object per report is printed, with the verdict and
the reason for every failed check.

Checks (each has a stable code, used in the output and in the tests):

``structure``          the artifact is a JSON object with the top-level blocks
``framework_version``  present, and not "unknown": an artifact has to say which
                       version of the framework produced it
``status``             "ok", "validation_failed" or "not_computed"
``results``            each result names its index, a finite value, the backend
                       and the backend's exact version
``blocked_values``     a report of a failed gate carries no values
``validation``         the gate outcome is present and agrees with the status
``reference_conditions``  wind height, Tmrt source and sensor height (plus
                       globe diameter and emissivity for a globe reading) each
                       have a value and a status: verified, declared or
                       assumed_default
``undisclosed_assumption``  every assumed default is listed under
                       ``disclosures``
``wind_frame``         each result states the wind speed and height it was
                       computed from: 1.1 m for PET and mPET, 10 m for UTCI
``undisclosed_replacement``  a wind or a relative humidity that was replaced at
                       the lower limit of an index is listed under
                       ``disclosures``
``undisclosed_conversion``  a value whose unit was given as kelvin or
                       millimetres has its conversion listed under
                       ``disclosures``
``undisclosed_range_flag``  a wind reading below the declared lower limit of
                       the instrument is listed under ``disclosures``
``backend_call``       each result states the backend routine that produced it
                       and the arguments that routine was given
``not_computed``       the indices that were asked for and not computed are
                       listed, each with its reason; none of them is listed as
                       a result as well; a report whose status is
                       "not_computed" carries no result and at least one such
                       index
``provenance_chain``   the chain from the raw reading to each number is
                       complete: for a globe reading the reading itself (with
                       the air speed used, its height and whether it was
                       measured there or estimated), the instrument, the
                       conversion with its convection regime and version, and
                       Tmrt; in every case Tmrt with its source and one link
                       per reported index

The last nine checks describe the report format of 0.3. They are applied only
when the artifact states a framework version; without one the format cannot be
known, and the artifact is rejected for that reason alone.

With ``--release-only`` a development or local version (for example
``0.3.0.dev0``) is rejected as well; results that are meant to be cited should
come from a released version.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

KNOWN_INDICES = ("mPET", "PET", "UTCI")
STATUSES = ("verified", "declared", "assumed_default")
REQUIRED_REFERENCE = ("wind_height_m", "tmrt_source", "sensor_height_m")
GLOBE_REFERENCE = ("globe_diameter_m", "globe_emissivity")
WIND_HEIGHT_OF = {"mPET": 1.1, "PET": 1.1, "UTCI": 10.0}
# Unit labels whose values the framework converts (kelvin, millimetres).
CONVERTED_LABELS = frozenset({"k", "kelvin", "mm", "millimetre", "millimetres",
                              "millimeter", "millimeters"})
KNOWN_STATUS = ("ok", "validation_failed", "not_computed")
_TOP_LEVEL = ("framework_version", "status", "inputs", "results", "validation")
_RELEASE = re.compile(r"^\d+\.\d+\.\d+$")


@dataclass
class Verdict:
    """Outcome for one report: accepted only if no check failed."""

    accepted: bool
    reasons: list[dict[str, str]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {"verdict": "accept" if self.accepted else "reject", "reasons": self.reasons}


def validate_report(report: Any, *, release_only: bool = False) -> Verdict:
    """Check one parsed report and return the verdict with all reasons."""
    reasons: list[dict[str, str]] = []

    def fail(code: str, message: str) -> None:
        reasons.append({"check": code, "message": message})

    if not isinstance(report, dict):
        fail("structure", "the artifact is not a JSON object.")
        return Verdict(False, reasons)

    for key in _TOP_LEVEL:
        if key not in report and key != "framework_version":
            fail("structure", f"top-level block {key!r} is missing.")

    version_known = _check_framework_version(report, fail, release_only)

    status = report.get("status")
    if status not in KNOWN_STATUS:
        fail("status", f"status is {status!r}; expected one of {list(KNOWN_STATUS)}.")

    results = report.get("results")
    if isinstance(results, list):
        _check_results(results, status, fail)
    elif "results" in report:
        fail("results", "'results' is not a list.")

    _check_validation(report.get("validation"), status, fail)

    if version_known:
        disclosures = report.get("disclosures")
        if not isinstance(disclosures, list):
            fail("structure", "'disclosures' is missing or not a list.")
            disclosures = []
        _check_reference_conditions(report.get("inputs"), disclosures, fail)
        _check_unit_conversions(report.get("inputs"), disclosures, fail)
        _check_instrument_range(report.get("inputs"), disclosures, fail)
        if isinstance(results, list):
            _check_not_computed(report.get("not_computed"), results, status, fail)
            _check_wind_frames(results, disclosures, fail)
            _check_backend_calls(results, fail)
            _check_provenance_chain(report, results, fail)

    return Verdict(not reasons, reasons)


def _check_framework_version(report: dict, fail, release_only: bool) -> bool:
    """Return True if the artifact states a usable framework version."""
    version = report.get("framework_version")
    if version is None:
        fail("framework_version", "'framework_version' is missing.")
        return False
    if not isinstance(version, str) or not version.strip():
        fail("framework_version", "'framework_version' is empty or not a string.")
        return False
    if version.strip().lower().startswith("unknown"):
        fail("framework_version", f"'framework_version' is {version!r}; the producing version is not known.")
        return False
    if release_only and not _RELEASE.match(version.strip()):
        fail("framework_version", f"'framework_version' is {version!r}, not a released version (--release-only).")
    return True


def _check_reference_conditions(inputs: Any, disclosures: list, fail) -> None:
    if not isinstance(inputs, dict):
        return                      # already reported under "structure"
    frames = inputs.get("reference_frames")
    if not isinstance(frames, dict):
        fail("reference_conditions", "'inputs.reference_frames' is missing or not an object.")
        return

    def entry(name: str) -> dict:
        item = frames.get(name)
        return item if isinstance(item, dict) else {}

    names = REQUIRED_REFERENCE
    if entry("tmrt_source").get("value") == "globe":
        names = names + GLOBE_REFERENCE
    for name in names:
        item = entry(name)
        if item.get("value") is None:
            fail("reference_conditions", f"reference condition {name!r} has no value.")
        elif item.get("status") not in STATUSES:
            fail("reference_conditions",
                 f"reference condition {name!r} has status {item.get('status')!r}; "
                 f"expected one of {list(STATUSES)}.")

    disclosed = {d.get("parameter") for d in disclosures
                 if isinstance(d, dict) and d.get("kind") == "assumed_default"}
    for name in sorted(frames):
        if entry(name).get("status") == "assumed_default" and name not in disclosed:
            fail("undisclosed_assumption",
                 f"{name!r} is an assumed default but is not listed under 'disclosures'.")


def _check_unit_conversions(inputs: Any, disclosures: list, fail) -> None:
    if not isinstance(inputs, dict):
        return
    labels = inputs.get("units_as_given")
    if not isinstance(labels, dict):
        fail("structure", "'inputs.units_as_given' is missing or not an object.")
        return
    converted = {d.get("parameter") for d in disclosures
                 if isinstance(d, dict) and d.get("kind") == "unit_conversion"}
    for field in sorted(labels):
        label = str(labels[field]).strip().lower()
        if label in CONVERTED_LABELS and field not in converted:
            fail("undisclosed_conversion",
                 f"{field!r} was given in {labels[field]!r} but no conversion is "
                 "listed under 'disclosures'.")


def _check_instrument_range(inputs: Any, disclosures: list, fail) -> None:
    if not isinstance(inputs, dict):
        return
    block = inputs.get("instrument_range")
    if not isinstance(block, dict):
        fail("structure", "'inputs.instrument_range' is missing or not an object.")
        return
    limit = block.get("wind_speed_min_ms")
    wind = inputs.get("wind") if isinstance(inputs.get("wind"), dict) else {}
    reading = wind.get("measured_ms")
    if not isinstance(limit, (int, float)) or not isinstance(reading, (int, float)):
        return
    flagged = any(isinstance(d, dict) and d.get("kind") == "below_instrument_range"
                  for d in disclosures)
    if reading < limit and not flagged:
        fail("undisclosed_range_flag",
             f"the wind reading ({reading} m/s) is below the declared lower limit of the "
             f"instrument ({limit} m/s) but no flag is listed under 'disclosures'.")


def _check_provenance_chain(report: dict, results: list, fail) -> None:
    chain = report.get("provenance_chain")
    if not isinstance(chain, list) or not all(isinstance(link, dict) for link in chain):
        fail("provenance_chain", "'provenance_chain' is missing or not a list of objects.")
        return
    by_step: dict[str, list[dict]] = {}
    for link in chain:
        by_step.setdefault(str(link.get("step")), []).append(link)

    def first(step: str) -> dict:
        return by_step.get(step, [{}])[0]

    def missing(link: dict, keys: tuple[str, ...]) -> list[str]:
        return [k for k in keys if link.get(k) is None]

    tmrt = first("tmrt")
    if not by_step.get("tmrt"):
        fail("provenance_chain", "the chain has no 'tmrt' link.")
    elif missing(tmrt, ("value_C", "source")):
        fail("provenance_chain", f"the 'tmrt' link lacks {missing(tmrt, ('value_C', 'source'))}.")

    if not by_step.get("instrument"):
        fail("provenance_chain", "the chain has no 'instrument' link.")

    inputs = report.get("inputs") if isinstance(report.get("inputs"), dict) else {}
    frames = inputs.get("reference_frames") if isinstance(inputs.get("reference_frames"), dict) else {}
    source = frames.get("tmrt_source", {}).get("value") if isinstance(frames.get("tmrt_source"), dict) else None
    if source == "globe" or tmrt.get("source") == "globe":
        required = {
            "globe_reading": ("tg_C", "ta_C", "air_speed_at_globe_ms",
                              "air_speed_height_m", "air_speed_basis"),
            "globe_to_tmrt": ("equation", "convection", "implementation", "implementation_version"),
        }
        for step, keys in required.items():
            if not by_step.get(step):
                fail("provenance_chain", f"Tmrt comes from a globe reading but the chain has no {step!r} link.")
            elif missing(first(step), keys):
                fail("provenance_chain", f"the {step!r} link lacks {missing(first(step), keys)}.")
        instrument = first("instrument")
        for name in GLOBE_REFERENCE:
            entry = instrument.get(name)
            if not isinstance(entry, dict) or entry.get("value") is None:
                fail("provenance_chain", f"the 'instrument' link does not give {name!r}.")

    linked = [link.get("index") for link in by_step.get("index", [])]
    reported = [item.get("index") for item in results if isinstance(item, dict)]
    if sorted(map(str, linked)) != sorted(map(str, reported)):
        fail("provenance_chain",
             f"the chain links the indices {linked} but the report carries {reported}.")
    for link in by_step.get("index", []):
        if missing(link, ("value", "backend", "backend_version")):
            fail("provenance_chain",
                 f"the 'index' link for {link.get('index')!r} lacks "
                 f"{missing(link, ('value', 'backend', 'backend_version'))}.")


def _check_wind_frames(results: list, disclosures: list, fail) -> None:
    replaced_disclosed = {d.get("index") for d in disclosures
                          if isinstance(d, dict) and d.get("kind") == "wind_lower_limit_replacement"}
    for i, item in enumerate(results):
        if not isinstance(item, dict) or item.get("index") not in WIND_HEIGHT_OF:
            continue                # already reported under "results"
        index = item["index"]
        wind = item.get("wind")
        if not isinstance(wind, dict) or not isinstance(wind.get("speed_ms"), (int, float)):
            fail("wind_frame", f"results[{i}] ({index}) does not state the wind speed it was computed from.")
            continue
        if wind.get("height_m") != WIND_HEIGHT_OF[index]:
            fail("wind_frame",
                 f"results[{i}] ({index}) was computed from a wind at {wind.get('height_m')!r} m; "
                 f"{index} needs the wind at {WIND_HEIGHT_OF[index]:g} m.")
        if "replaced_from_ms" in wind and index not in replaced_disclosed:
            fail("undisclosed_replacement",
                 f"results[{i}] ({index}): the wind was replaced at the lower limit, "
                 "but the replacement is not listed under 'disclosures'.")
    humidity_disclosed = {d.get("index") for d in disclosures
                          if isinstance(d, dict)
                          and d.get("kind") == "humidity_lower_limit_replacement"}
    for i, item in enumerate(results):
        if not isinstance(item, dict):
            continue
        humidity = item.get("humidity")
        if (isinstance(humidity, dict) and "replaced_from_pct" in humidity
                and item.get("index") not in humidity_disclosed):
            fail("undisclosed_replacement",
                 f"results[{i}] ({item.get('index')}): the relative humidity was replaced "
                 "at the lower limit, but the replacement is not listed under 'disclosures'.")


def _check_not_computed(block: Any, results: list, status: Any, fail) -> None:
    if not isinstance(block, list):
        fail("not_computed", "'not_computed' is missing or not a list.")
        return
    reported = {item.get("index") for item in results if isinstance(item, dict)}
    for i, item in enumerate(block):
        where = f"not_computed[{i}]"
        if not isinstance(item, dict) or item.get("index") not in KNOWN_INDICES:
            fail("not_computed", f"{where} does not name one of {list(KNOWN_INDICES)}.")
            continue
        reason = item.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            fail("not_computed", f"{where} ({item['index']}) gives no reason.")
        if item["index"] in reported:
            fail("not_computed",
                 f"{item['index']} is listed as not computed and carries a result as well.")
    if status == "not_computed" and not block:
        fail("not_computed", "status is 'not_computed' but no index is listed as not computed.")


def _check_backend_calls(results: list, fail) -> None:
    for i, item in enumerate(results):
        if not isinstance(item, dict):
            continue                # already reported under "results"
        call = item.get("backend_call")
        function = call.get("function") if isinstance(call, dict) else None
        arguments = call.get("arguments") if isinstance(call, dict) else None
        if not isinstance(function, str) or not function.strip() \
                or not isinstance(arguments, dict) or not arguments:
            fail("backend_call",
                 f"results[{i}] ({item.get('index')!r}) does not state the backend routine "
                 "that produced it and the arguments that routine was given.")


def _check_results(results: list, status: Any, fail) -> None:
    if status == "validation_failed" and results:
        fail("blocked_values", f"the gate failed but the report carries {len(results)} result(s).")
    if status == "ok" and not results:
        fail("results", "status is 'ok' but the report carries no result.")
    if status == "not_computed" and results:
        fail("not_computed", f"status is 'not_computed' but the report carries {len(results)} result(s).")
    for i, item in enumerate(results):
        where = f"results[{i}]"
        if not isinstance(item, dict):
            fail("results", f"{where} is not an object.")
            continue
        if item.get("index") not in KNOWN_INDICES:
            fail("results", f"{where}: index is {item.get('index')!r}; expected one of {list(KNOWN_INDICES)}.")
        value = item.get("value")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            fail("results", f"{where}: value is {value!r}, not a finite number.")
        for key in ("backend", "backend_version"):
            text = item.get(key)
            if not isinstance(text, str) or not text.strip():
                fail("results", f"{where}: {key!r} is missing or empty.")
            elif text.strip().lower().startswith("unknown"):
                fail("results", f"{where}: {key!r} is {text!r}.")


def _check_validation(block: Any, status: Any, fail) -> None:
    if block is None:
        return                      # already reported under "structure"
    if not isinstance(block, dict):
        fail("validation", "'validation' is not an object.")
        return
    passed = block.get("passed")
    if not isinstance(passed, bool):
        fail("validation", f"'validation.passed' is {passed!r}, not true or false.")
    elif status in ("ok", "not_computed") and not passed:
        fail("validation", f"status is {status!r} but the gate did not pass.")
    elif status == "validation_failed" and passed:
        fail("validation", "status is 'validation_failed' but the gate passed.")
    if not isinstance(block.get("findings"), list):
        fail("validation", "'validation.findings' is missing or not a list.")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Accept or reject report artifacts.")
    ap.add_argument("reports", nargs="+", type=Path, help="report file(s) in JSON")
    ap.add_argument("--release-only", action="store_true",
                    help="also reject reports produced by a development or local version")
    try:
        args = ap.parse_args(argv)
    except SystemExit:
        return 2

    any_rejected = False
    for path in args.reports:
        try:
            report = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            verdict = Verdict(False, [{"check": "structure", "message": f"cannot be read as JSON: {exc}"}])
        else:
            verdict = validate_report(report, release_only=args.release_only)
        any_rejected = any_rejected or not verdict.accepted
        print(json.dumps({"file": str(path), **verdict.as_dict()}, ensure_ascii=False))
    return 1 if any_rejected else 0


if __name__ == "__main__":
    raise SystemExit(main())
