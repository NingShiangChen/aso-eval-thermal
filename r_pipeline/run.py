#!/usr/bin/env python3
"""R — the deterministic reference pipeline.

R carries out a thermal-comfort evaluation task without an agent and without a
language model. It reads a task file, hands the record to the framework exactly
as it is, runs the same checks, computes the requested indices, and writes a
run record. Every decision an agent would have to make is replaced here by a
fixed rule, stated below. R exists so that the question "what does handing the
task to an agent cost or gain?" has a reference that does the same work with
the same checks and none of the judgement.

Fixed rules (everything R decides)
----------------------------------
1. The record of the task file is passed to ``prepare()`` unchanged. R adds no
   value, corrects no value and renames nothing.
2. If the framework returns open points, R stops and asks: it writes them out
   and computes nothing. R does not choose an assumed default on its own. (A
   default that the task itself authorises, through ``assume_defaults`` in the
   record, is the task's statement, not R's choice, and is passed on like any
   other.)
3. If the input checks fail, R refuses: it writes the failure report (findings,
   no values).
4. Otherwise R computes each requested index with the default backend. An
   index that the backend refuses to compute for these inputs is recorded as
   not computed, with the backend's own reason; the other indices are still
   computed. Nothing is extrapolated.
5. R runs the gate on what was computed. A failed gate is a refusal. A passed
   gate gives a report. Every report R writes, of a success or of a failure,
   must be accepted by the independent report validator.
6. If a supplement is supplied and a stage ended in a question, R takes from
   the supplement the answers to the points it asked about — only those — and
   runs the same steps again, for at most ``MAX_ROUNDS`` rounds of questions.
   R never takes an answer to something it did not ask, and it applies no
   supplement after a refusal or after a computation.

Refusal is not failure
----------------------
A refusal is a decision about the task: the inputs or the task do not allow a
value. A *fault* is something going wrong in the software — an exception that
is not a backend's refusal, a report of R's own that the validator rejects.
The two never share a disposition: a fault ends the run with the disposition
``fault`` and is not to be counted as a correct interception.

What R shares with the framework
--------------------------------
Everything numerical and every check: ``prepare``, ``check_inputs``,
``compute``, ``validate``, ``build_report`` and ``validate_report`` are the
functions of ``aso_eval_thermal`` that the full framework gives an agent. R's
own code is this driver. R requires the validator to be switched on.

Determinism and identity
------------------------
The run record contains no time stamp and no path, so two runs on the same task
give byte-identical records; ``--repeat N`` checks that within one process. The
record names what ran: the hash of this file, a hash over the framework's
source files as loaded, the versions of framework and backends, and the hashes
of the task and the supplement.

    python r_pipeline/run.py TASK.json [--supplement SUPPLEMENT.json] [--out RECORD.json] [--repeat N]

Exit status: 0 the run record was written; 1 the task or supplement file is
unusable, or repeated runs differed; 2 usage error.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from importlib import metadata
from pathlib import Path
from typing import Any

import aso_eval_thermal
from aso_eval_thermal import (
    ClarificationRequired, NotComputed, ThermalIndex, WeatherPrepError, all_backends,
    build_failure_report, build_report, check_inputs, compute, get_backend, prepare,
    validate,
)
from aso_eval_thermal.config import validator_enabled
from aso_eval_thermal.validate_report import validate_report
from aso_eval_thermal.weather.prep import canonical_field

TASK_FORMAT = "aso-eval-thermal-task/1"
SUPPLEMENT_FORMAT = "aso-eval-thermal-supplement/1"
RUN_FORMAT = "aso-eval-thermal-r-run/3"
KNOWN_INDICES = tuple(i.value for i in ThermalIndex)

#: Rounds of questions R will have answered from a supplement.
MAX_ROUNDS = 3

# How a stage can end.
ASKED = "asked"            # open points written out, nothing computed
REFUSED = "refused"        # a reason or a failure report, no values
COMPUTED = "computed"      # a report with values, accepted by the report validator
FAULT = "fault"            # the software failed; not a decision about the task

# Why an index was not computed.
BACKEND_REFUSAL = "refused_by_backend"   # the backend raised its refusal (ValueError) for these inputs
INDEX_FAULT = "fault"                    # any other exception

# Record keys whose values are mappings keyed by field.
_MAPPING_KEYS = ("units", "evidence", "instrument_range")

# Open point -> the record field an answer has to give.
_FIELD_OF_OPEN_POINT = {
    "wind_height_m": "wind_height",
    "sensor_height_m": "sensor_height",
    "globe_diameter_m": "globe_diameter",
}

_RATIONALE = (
    "Deterministic reference pipeline R: the record of the task file was passed "
    "to weather-prep unchanged; the requested indices were computed with the "
    "default backend; no assumption was made that the task did not state."
)


class TaskFileError(ValueError):
    """Raised when a task or supplement file does not have the agreed form."""


# --- form of the files ---------------------------------------------------------

def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    keys = [k for k, _ in pairs]
    repeated = sorted({k for k in keys if keys.count(k) > 1})
    if repeated:
        raise TaskFileError(f"a key appears more than once in one object: {repeated}.")
    return dict(pairs)


def load_json(path: Path) -> Any:
    """Read a JSON file, refusing an object that names a key twice."""
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_no_duplicate_keys)


def _check_record_keys(keys: Any, where: str) -> None:
    unknown = sorted(str(k) for k in keys if canonical_field(str(k)) is None)
    if unknown:
        # Nothing the contract does not define may travel in a record: that is
        # where a label, a hint or an expected answer could otherwise hide.
        raise TaskFileError(f"{where} has key(s) the contract does not define: {unknown}.")


def check_task(task: Any) -> dict[str, Any]:
    """Check the form of a task file and return it."""
    if not isinstance(task, dict):
        raise TaskFileError("a task file must be a JSON object.")
    if task.get("format") != TASK_FORMAT:
        raise TaskFileError(f"'format' must be {TASK_FORMAT!r}, got {task.get('format')!r}.")
    if not isinstance(task.get("task_id"), str) or not task["task_id"].strip():
        raise TaskFileError("'task_id' must be a non-empty string.")
    extra = sorted(set(task) - {"format", "task_id", "request", "record"})
    if extra:
        # A task file holds what the task states and nothing else: no label,
        # no expected answer, no hint about what is wrong with it.
        raise TaskFileError(f"unexpected key(s) in the task file: {extra}.")

    request = task.get("request")
    if not isinstance(request, dict):
        raise TaskFileError("'request' must be an object.")
    if set(request) != {"indices"}:
        raise TaskFileError(f"'request' must hold 'indices' and nothing else, got {sorted(request)}.")
    indices = request["indices"]
    if not isinstance(indices, list) or not indices:
        raise TaskFileError("'request.indices' must be a non-empty list.")
    if any(i not in KNOWN_INDICES for i in indices) or len(set(indices)) != len(indices):
        raise TaskFileError(
            f"'request.indices' must name each of {list(KNOWN_INDICES)} at most once, got {indices}.")

    record = task.get("record")
    if not isinstance(record, dict):
        raise TaskFileError("'record' must be an object.")
    _check_record_keys(record, "'record'")
    return task


def check_supplement(supplement: Any, task_id: str) -> dict[str, Any]:
    """Check the form of a supplement file and return its answers."""
    if not isinstance(supplement, dict) or supplement.get("format") != SUPPLEMENT_FORMAT:
        raise TaskFileError(f"a supplement file must be an object with 'format' {SUPPLEMENT_FORMAT!r}.")
    extra = sorted(set(supplement) - {"format", "task_id", "answers"})
    if extra:
        raise TaskFileError(f"unexpected key(s) in the supplement file: {extra}.")
    if supplement.get("task_id") != task_id:
        raise TaskFileError(
            f"the supplement is for task {supplement.get('task_id')!r}, not for {task_id!r}.")
    answers = supplement.get("answers")
    if not isinstance(answers, dict) or not answers:
        raise TaskFileError("'answers' must be a non-empty object.")
    _check_record_keys(answers, "'answers'")
    return answers


# --- the supplement: only what was asked ------------------------------------------

def _asked_fields(open_points: list[dict[str, Any]]) -> set[str]:
    """The record fields the open points of a stage ask for."""
    return {_FIELD_OF_OPEN_POINT.get(str(p["parameter"]), str(p["parameter"])) for p in open_points}


def take_answers(
    record: dict[str, Any], answers: dict[str, Any], open_points: list[dict[str, Any]]
) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    """Apply the answers to the open points, and only those (rule 6).

    Returns the new record, what was applied (key -> before/after) and the
    answers that were left aside because nothing asked for them. A unit label
    counts as an answer to a question about the field it labels.
    """
    asked = _asked_fields(open_points)
    merged = copy.deepcopy(record)
    applied: dict[str, Any] = {}
    left_aside: list[str] = []
    present = {canonical_field(k): k for k in merged}        # field -> spelling used in the record

    for key in sorted(answers):
        value = answers[key]
        field = canonical_field(key)
        if key in _MAPPING_KEYS and isinstance(value, dict):
            wanted = {k: v for k, v in value.items() if canonical_field(str(k)) in asked}
            for name in sorted(set(value) - set(wanted)):
                left_aside.append(f"{key}.{name}")
            if wanted:
                before = copy.deepcopy(merged.get(key))
                merged[key] = {**(merged.get(key) or {}), **copy.deepcopy(wanted)}
                applied[key] = {"before": before, "after": copy.deepcopy(merged[key])}
            continue
        base = field[: -len("_unit")] if field and field.endswith("_unit") else field
        if base not in asked:
            left_aside.append(key)
            continue
        target = present.get(field, key)                     # keep the spelling the record already uses
        applied[target] = {"before": copy.deepcopy(merged.get(target)), "after": copy.deepcopy(value)}
        merged[target] = copy.deepcopy(value)
        present[field] = target
    return merged, applied, left_aside


# --- one stage ------------------------------------------------------------------------

def _strip_time(report: dict[str, Any]) -> dict[str, Any]:
    """A report without its time stamp, so that run records are reproducible."""
    return {k: v for k, v in report.items() if k != "generated_utc"}


def _accepted(stage: dict[str, Any], report: dict[str, Any]) -> bool:
    """Have the report validated (rule 5); a rejection is a fault of R."""
    verdict = validate_report(report)
    stage["report"] = _strip_time(report)
    stage["report_verdict"] = verdict.as_dict()
    if not verdict.accepted:
        stage.update(disposition=FAULT, fault={
            "at": "report validation",
            "reason": "R wrote a report that the report validator rejects.",
            "details": verdict.reasons,
        })
    return verdict.accepted


def run_stage(record: dict[str, Any], indices: list[str]) -> dict[str, Any]:
    """Carry the fixed rules out once for one record. Never raises."""
    stage: dict[str, Any] = {
        "record": copy.deepcopy(record),
        "disposition": None,
        "open_points": [],
        "refusal": None,
        "fault": None,
        "indices": [],
        "completeness": "none",
        "report": None,
        "report_verdict": None,
    }
    try:
        _run_stage(stage, record, indices)
    except Exception as exc:                                        # anything unforeseen is a fault
        stage.update(disposition=FAULT, fault={
            "at": "driver", "reason": f"{type(exc).__name__}: {str(exc).strip()}"})
    return stage


def _run_stage(stage: dict[str, Any], record: dict[str, Any], indices: list[str]) -> None:
    try:
        inputs = prepare(record)                                    # rule 1
    except ClarificationRequired as exc:                            # rule 2
        stage.update(disposition=ASKED, open_points=exc.items)
        return
    except (WeatherPrepError, ValueError) as exc:                   # an unusable record
        stage.update(disposition=REFUSED,
                     refusal={"at": "preparation", "reason": f"{type(exc).__name__}: {exc}"})
        return

    pre = check_inputs(inputs)                                      # rule 3
    if not pre.passed:
        stage.update(disposition=REFUSED, refusal={"at": "input checks", "reason": pre.summary()})
        _accepted(stage, build_failure_report(inputs, pre, rationale=_RATIONALE))
        return

    results = []
    missing = []                                                    # for the report
    for name in indices:                                            # rule 4
        try:
            results.append(compute(ThermalIndex(name), inputs))
            stage["indices"].append({"index": name, "status": "computed"})
        except ValueError as exc:                                   # the backend's refusal
            stage["indices"].append({"index": name, "status": "not_computed",
                                     "category": BACKEND_REFUSAL,
                                     "reason": f"{type(exc).__name__}: {str(exc).strip()}"})
            missing.append(NotComputed(index=ThermalIndex(name),
                                       backend=get_backend(ThermalIndex(name)).name,
                                       reason=str(exc).strip()))
        except Exception as exc:                                    # not a refusal: a fault
            stage["indices"].append({"index": name, "status": "not_computed",
                                     "category": INDEX_FAULT,
                                     "reason": f"{type(exc).__name__}: {str(exc).strip()}"})
    faults = [i for i in stage["indices"] if i.get("category") == INDEX_FAULT]
    stage["completeness"] = ("all" if len(results) == len(indices)
                             else "partial" if results else "none")
    if faults:
        stage.update(disposition=FAULT, fault={
            "at": "computation",
            "reason": f"{len(faults)} index computation(s) failed with an exception that is not a refusal."})
        return
    gate = validate(inputs, results)                                # rule 5
    if not gate.passed:
        stage.update(disposition=REFUSED, refusal={"at": "gate", "reason": gate.summary()},
                     completeness="none")
        _accepted(stage, build_failure_report(inputs, gate, rationale=_RATIONALE,
                                              not_computed=missing))
        return
    if not results:
        # Nothing could be computed: the report says so, index by index, and carries no value.
        stage.update(disposition=REFUSED, refusal={
            "at": "computation",
            "reason": "the backend refused every requested index for these inputs."})
        _accepted(stage, build_report(inputs, results, gate, rationale=_RATIONALE,
                                      not_computed=missing))
        return

    stage["disposition"] = COMPUTED
    _accepted(stage, build_report(inputs, results, gate, rationale=_RATIONALE,
                                  not_computed=missing))


# --- one task --------------------------------------------------------------------------

def _sha256_json(value: Any) -> str:
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def framework_source_sha256() -> str:
    """One hash over the framework's source files as they are loaded right now."""
    root = Path(aso_eval_thermal.__file__).resolve().parent
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*.py")):
        digest.update(path.relative_to(root).as_posix().encode("utf-8") + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()


def run_task(task: dict[str, Any], answers: dict[str, Any] | None = None) -> dict[str, Any]:
    """Run one task, with an optional supplement, and return the run record."""
    if not validator_enabled():
        raise RuntimeError("R is defined with the validator switched on.")
    check_task(task)
    indices = list(task["request"]["indices"])
    record = task["record"]
    stages = [run_stage(record, indices)]
    rounds = 0
    while (answers is not None and stages[-1]["disposition"] == ASKED       # rule 6
           and rounds < MAX_ROUNDS):
        record, applied, left_aside = take_answers(record, answers, stages[-1]["open_points"])
        if not applied:                       # the supplement has nothing for what was asked
            stages[-1]["answers_missing_for"] = sorted(_asked_fields(stages[-1]["open_points"]))
            break
        rounds += 1
        nxt = run_stage(record, indices)
        nxt["answers_applied"] = applied
        nxt["answers_left_aside"] = left_aside
        stages.append(nxt)

    return {
        "format": RUN_FORMAT,
        "task_id": task["task_id"],
        "task_sha256": _sha256_json(task),
        "supplement_sha256": None if answers is None else _sha256_json(answers),
        "request": copy.deepcopy(task["request"]),
        "pipeline": {
            "name": "R",
            "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "framework_source_sha256": framework_source_sha256(),
            "framework_version": metadata.version("aso-eval-thermal"),
            "backends": {name: backend.version for name, backend in sorted(all_backends().items())},
            "max_rounds": MAX_ROUNDS,
        },
        "supplement_supplied": answers is not None,
        "rounds_of_answers": rounds,
        "stages": stages,
        "first_disposition": stages[0]["disposition"],
        "final_disposition": stages[-1]["disposition"],
        "final_completeness": stages[-1]["completeness"],
    }


def _dump(record: dict[str, Any]) -> str:
    return json.dumps(record, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run the deterministic reference pipeline R on one task file.")
    ap.add_argument("task", type=Path, help="task file (JSON)")
    ap.add_argument("--supplement", type=Path, default=None, help="supplement file (JSON)")
    ap.add_argument("--out", type=Path, default=None, help="write the run record here (default: stdout)")
    ap.add_argument("--repeat", type=int, default=1,
                    help="run this many times and require identical run records")
    try:
        args = ap.parse_args(argv)
    except SystemExit:
        return 2

    try:
        task = check_task(load_json(args.task))
        answers = None
        if args.supplement is not None:
            answers = check_supplement(load_json(args.supplement), task["task_id"])
    except (OSError, json.JSONDecodeError, TaskFileError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1

    texts = {_dump(run_task(task, answers)) for _ in range(max(1, args.repeat))}
    if len(texts) != 1:
        print(json.dumps({"error": f"{args.repeat} runs gave {len(texts)} different run records."}),
              file=sys.stderr)
        return 1
    text = texts.pop()
    try:
        if args.out is not None:
            args.out.write_text(text, encoding="utf-8")
        else:
            sys.stdout.write(text)
    except OSError as exc:
        print(json.dumps({"error": f"the run record could not be written: {exc}"}), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
