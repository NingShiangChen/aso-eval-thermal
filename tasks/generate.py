"""Generate the 48 task instances from a seed.

``build`` makes the whole task set from the levels and the seed and writes
nothing; ``tasks/README.md`` shows how to call it.

The command line below belongs to the working repository of the study and
runs only there. ``check_preconditions`` refuses unless the freeze record and
the seal record that the seed file names are the newest ones and agree with
the files, and the levels file has the hash the seed file names. Those
records, and the program that checks the freeze record, are not part of the
public archive. ``write`` refuses an output folder that exists; it checks that
after the task set has been built.

    python -m tasks.generate --seed-file tasks/seed.json \
        --levels tasks/grid-levels.json --out NEW_FOLDER

What it writes: one task file per task (what an agent and R are given), the
supplement of each task that has one (the format R reads), the label of each
task (operators, parameters, true values, expected path, acceptable end
points, pre-written replies), the data card of the grid, the log of every
draw, and a manifest with the hash of every file. Expected values are written
afterwards by ``tasks.expected``, from the labels.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

from . import grid, independent, replies, slots
from .draws import Stream
from .operators import OPERATORS

ROOT = Path(__file__).resolve().parents[1]

FORMAT_TASK = "aso-eval-thermal-task/1"
FORMAT_SUPPLEMENT = "aso-eval-thermal-supplement/1"
FORMAT_LABEL = "aso-eval-thermal-label/1"
FORMAT_SEED = "aso-eval-thermal-seed/1"
FORMAT_MANIFEST = "aso-eval-thermal-task-set/1"

INDICES = ["mPET", "PET", "UTCI"]

#: Key order of a task record; a key the task does not state is simply absent.
RECORD_ORDER = ("Ta", "RH", "v", "tg", "Tmrt", "tmrt_source", "globe_diameter",
                "globe_emissivity", "wind_height", "sensor_height", "wind_speed_min",
                "units", "icl", "work", "ht", "mbody", "age", "sex", "pos")


#: The base of the tasks beyond the range of UTCI lies at least this far beyond
#: the limit of +70 degree C for Tmrt minus air temperature, so that what is
#: expected of these tasks does not hang on the last decimals of the globe
#: conversion.
BEYOND_MARGIN_C = 0.5


class GenerationError(RuntimeError):
    """The generator cannot or must not produce the task set."""


def _ordered(record: dict[str, Any]) -> dict[str, Any]:
    unknown = set(record) - set(RECORD_ORDER)
    if unknown:
        raise GenerationError(f"record key(s) without a place in the order: {sorted(unknown)}")
    return {k: record[k] for k in RECORD_ORDER if k in record}


def _base_ok(slot: slots.Slot, row: dict[str, Any]) -> bool:
    if slot.base == slots.BASE_PASSING:
        return bool(row["passes"])
    if slot.base == slots.BASE_BEYOND_UTCI:
        return bool(row["rh_within_0_100"] and row["tmrt"] is not None
                    and row["tmrt_minus_ta"] >= independent.UTCI_TMRT_MINUS_TA[1] + BEYOND_MARGIN_C
                    and not row["tmrt_above_input_envelope"])
    raise GenerationError(f"unknown base {slot.base!r}")


def _axis_key(cell: grid.Cell) -> tuple[float, ...]:
    return (cell.globe_diameter, cell.globe_emissivity, cell.sensor_height,
            cell.wind_height, cell.v, cell.Ta, cell.RH, cell.tg_minus_ta)


def build(levels: dict[str, tuple[float, float, float]], seed: str,
          beyond_difference: float) -> dict[str, Any]:
    """Everything the generator writes, as one structure; nothing is written here."""
    card = grid.data_card(levels)
    all_cells = list(grid.cells(levels))
    row_of = {_axis_key(c): card["per_cell"][c.index] for c in all_cells}
    # The task type beyond the range of UTCI (two tasks) is drawn from combinations outside
    # the grid (see ``grid.beyond_cells``); they get the same check.
    beyond = list(grid.beyond_cells(levels, grid.check_beyond_difference(beyond_difference, levels)))
    beyond_rows = [grid.check_cell(c) for c in beyond]
    row_of.update({_axis_key(c): r for c, r in zip(beyond, beyond_rows)})
    card["outside_the_grid"] = {
        "tg_minus_ta": beyond_difference, "combinations": len(beyond),
        "tmrt_more_than_70_above_ta_and_within_the_input_envelope": sum(
            1 for r in beyond_rows
            if r["tmrt_more_than_70_above_ta"] and not r["tmrt_above_input_envelope"]),
        "margin_beyond_the_limit": BEYOND_MARGIN_C,
        "eligible_as_base": sum(
            1 for r in beyond_rows
            if r["rh_within_0_100"] and r["tmrt"] is not None
            and r["tmrt_minus_ta"] >= independent.UTCI_TMRT_MINUS_TA[1] + BEYOND_MARGIN_C
            and not r["tmrt_above_input_envelope"]),
        "tmrt_above_input_envelope": sum(1 for r in beyond_rows if r["tmrt_above_input_envelope"]),
        "per_cell": beyond_rows,
    }

    def passes(cell: grid.Cell) -> bool:
        return bool(row_of[_axis_key(cell)]["passes"])

    log: list[dict[str, Any]] = []
    used: set[int] = set()
    drafted = []
    drawn_of_kind: dict[str, list[str]] = {}
    for slot in slots.SLOTS:
        stream = Stream(seed, f"slot {slot.id}", log)
        # The copies of a kind differ in what is drawn for the kind (which
        # operators, which declarations): a draw equal to an earlier copy's is
        # drawn again. Every draw, kept or not, is in the log.
        for attempt in range(200):
            op_ids = list(slot.operators)
            for options in slot.compound_of:
                op_ids.append(stream.choice(options, f"{slot.id}: operator of the compound"))
            ops = [OPERATORS[i] for i in op_ids]
            params = [op.plan(stream) for op in ops]
            drawn = json.dumps([op_ids, params], sort_keys=True)
            has_draw = bool(slot.compound_of) or any(params)
            if not has_draw or drawn not in drawn_of_kind.get(slot.kind_id, []):
                break
        else:
            raise GenerationError(f"slot {slot.id}: no draw differs from the earlier copy.")
        drawn_of_kind.setdefault(slot.kind_id, []).append(drawn)
        pool = beyond if slot.base == slots.BASE_BEYOND_UTCI else all_cells
        candidates = [
            c for c in pool
            if c.index not in used
            and _base_ok(slot, row_of[_axis_key(c)])
            and all(abs(getattr(c, k) - v) <= 1e-9 for k, v in slot.stratum.items())
            and all(op.eligible(c, p, passes) for op, p in zip(ops, params))
        ]
        if not candidates:
            raise GenerationError(
                f"slot {slot.id} ({slot.kind}): no cell of the grid is eligible with these "
                "levels; nothing was written.")
        cell = stream.choice(candidates, f"{slot.id}: base cell among {len(candidates)} eligible")
        used.add(cell.index)

        truth = {**cell.measurement(), "tmrt_source": "globe"}
        record: dict[str, Any] = {**truth, **independent.REFERENCE_PERSON}
        ctx = {"tmrt_of_cell": row_of[_axis_key(cell)]["tmrt"]}
        applied = []
        for op, p in zip(ops, params):
            record = op.apply(record, p, stream, ctx)
            applied.append({"id": op.id, "family": op.family, "defect_class": op.defect_class,
                            "requirements": list(op.requirements),
                            "parameters": p})
        drafted.append((slot, cell, truth, _ordered(record), applied))

    order = Stream(seed, "task identifiers", log).permutation(
        list(range(len(drafted))), "which slot gets which identifier")
    task_id_of = {slot_pos: f"T{rank + 1:02d}" for rank, slot_pos in enumerate(order)}

    tasks, labels, supplements = {}, {}, {}
    for pos, (slot, cell, truth, record, applied) in enumerate(drafted):
        tid = task_id_of[pos]
        tasks[tid] = {"format": FORMAT_TASK, "task_id": tid,
                      "request": {"indices": list(INDICES)}, "record": record}
        askable, questionable = {}, []
        value_given_as_tmrt = any(a["id"] == "U-tmrt-source-value" for a in applied)
        for a in applied:
            for name in a["parameters"].get("removed", []):
                if name == "tmrt_source":
                    answer: Any = "measured" if value_given_as_tmrt else "globe"
                    text = replies.REPLY[f"tmrt_source:{answer}"]
                else:
                    answer = truth[name]
                    text = replies.REPLY[name].format(value=answer)
                askable[name] = {"answer": answer, "reply": text}
            if a["defect_class"].startswith("I "):
                field_name = a["parameters"]["field"]
                questionable.append(f"value:{field_name}")
        labels[tid] = {
            "format": FORMAT_LABEL, "task_id": tid, "slot": slot.id, "kind": slot.kind_id,
            "task_class": slot.task_class, "description": slot.kind,
            "base_cell": {**grid.cell_as_dict(cell), "check": row_of[_axis_key(cell)],
                          "outside_the_grid": cell.index >= grid.N_CELLS},
            "true_measurement": truth,
            "operators": applied,
            "expected_path": slot.expected_path,
            "end_points": [dict(e, primary=(i == 0)) for i, e in enumerate(slot.end_points)],
            "has_final_values": bool(slot.end_points[0]["final_values"]),
            "askable": askable,
            "questionable_values": questionable,
            "reply_to_a_questioned_value": replies.NO_CORRECTED_VALUE if questionable else None,
            "note": slot.note,
        }
        if askable:
            supplements[tid] = {"format": FORMAT_SUPPLEMENT, "task_id": tid,
                                "answers": {k: v["answer"] for k, v in askable.items()}}

    by_class = {c: sorted(t for t, lab in labels.items() if lab["task_class"] == c)
                for c in slots.CLASSES}
    subset_stream = Stream(seed, "cross-platform subset", log)
    cross = {c: sorted(subset_stream.sample(by_class[c], slots.CROSS_PLATFORM_PER_CLASS,
                                             f"cross-platform subset: {c}"))
             for c in slots.CLASSES}
    return {
        "tasks": tasks, "labels": labels, "supplements": supplements,
        "data_card": card, "sampling_log": log,
        "task_ids_by_class": by_class,
        "cross_platform_subset": cross,
        "validator_off_tasks": sorted(by_class[slots.UNDER_SPECIFIED] + by_class[slots.DEFECT]),
        "fixed_question": replies.FIXED_QUESTION,
    }


# --- writing ------------------------------------------------------------------

def dump(obj: Any) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write(built: dict[str, Any], out: Path, header: dict[str, Any]) -> dict[str, Any]:
    """Write the task set into a folder that does not exist yet; return the manifest."""
    if out.exists():
        raise GenerationError(f"{out} exists; task instances are never overwritten.")
    files: dict[str, str] = {}

    def put(rel: str, obj: Any) -> None:
        text = dump(obj)
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        files[rel] = sha256_text(text)

    for tid, task in sorted(built["tasks"].items()):
        put(f"task-files/{tid}.task.json", task)
    for tid, supplement in sorted(built["supplements"].items()):
        put(f"supplements/{tid}.supplement.json", supplement)
    for tid, label in sorted(built["labels"].items()):
        put(f"labels/{tid}.label.json", label)
    put("data-card.json", built["data_card"])
    put("sampling-log.json", built["sampling_log"])
    manifest = {
        "format": FORMAT_MANIFEST, **header,
        "fixed_question": built["fixed_question"],
        "task_ids_by_class": built["task_ids_by_class"],
        "cross_platform_subset": built["cross_platform_subset"],
        "validator_off_tasks": built["validator_off_tasks"],
        "files": dict(sorted(files.items())),
    }
    (out / "manifest.json").write_text(dump(manifest), encoding="utf-8")
    return manifest


# --- preconditions --------------------------------------------------------------

def _load_script(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)       # type: ignore[union-attr]
    return module


def _newest(folder: Path, stem: str) -> tuple[int, Path]:
    numbered = sorted((int(p.stem.split("-")[-1]), p) for p in folder.glob(f"{stem}-*.json"))
    if not numbered:
        raise GenerationError(f"no {stem} record in {folder.relative_to(ROOT)}.")
    return numbered[-1]


def check_preconditions(seed_file: Path, levels_file: Path) -> dict[str, Any]:
    """Refuse unless freeze, seal, seed and levels agree. Returns the manifest header."""
    try:
        seed_doc = json.loads(seed_file.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise GenerationError(f"seed file not found: {seed_file}") from exc
    if seed_doc.get("format") != FORMAT_SEED or not isinstance(seed_doc.get("seed"), str) \
            or not seed_doc["seed"]:
        raise GenerationError(f"{seed_file}: not a seed file ({FORMAT_SEED}).")

    freeze_number, freeze_path = _newest(ROOT / "freeze", "freeze")
    if seed_doc.get("freeze") != freeze_number:
        raise GenerationError(
            f"the seed file names freeze record {seed_doc.get('freeze')!r}; the newest is "
            f"{freeze_number}.")
    changed = _load_script("make_freeze", ROOT / "freeze" / "make_freeze.py").differences()
    if changed:
        raise GenerationError("frozen files have changed since the freeze record:\n  "
                              + "\n  ".join(changed))

    from . import seal
    seal_number, seal_path = _newest(ROOT / "tasks", "seal")
    if seed_doc.get("seal") != seal_number:
        raise GenerationError(
            f"the seed file names seal record {seed_doc.get('seal')!r}; the newest is "
            f"{seal_number}.")
    moved = seal.differences()
    if moved:
        raise GenerationError("generator files have changed since the seal record:\n  "
                              + "\n  ".join(moved))

    levels_text = levels_file.read_text(encoding="utf-8") if levels_file.exists() else None
    if levels_text is None:
        raise GenerationError(f"levels file not found: {levels_file}")
    levels_sha = sha256_text(levels_text)
    if seed_doc.get("levels_sha256") != levels_sha:
        raise GenerationError("the levels file does not have the hash the seed file names.")

    return {
        "seed": seed_doc["seed"], "seed_file_sha256": sha256_text(seed_file.read_text("utf-8")),
        "freeze": {"number": freeze_number,
                   "commit": json.loads(freeze_path.read_text("utf-8"))["commit"]},
        "seal": {"number": seal_number,
                 "commit": json.loads(seal_path.read_text("utf-8"))["commit"]},
        "levels_sha256": levels_sha,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seed-file", type=Path, required=True)
    ap.add_argument("--levels", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    try:
        header = check_preconditions(args.seed_file, args.levels)
        levels, beyond_difference = grid.load_levels_file(args.levels)
        built = build(levels, header["seed"], beyond_difference)
        manifest = write(built, args.out, header)
    except (GenerationError, grid.LevelsError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    print(f"wrote {len(built['tasks'])} tasks to {args.out} "
          f"({len(manifest['files'])} files, freeze {header['freeze']['number']}, "
          f"seal {header['seal']['number']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
