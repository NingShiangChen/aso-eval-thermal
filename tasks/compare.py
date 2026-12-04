"""Compare the expected values with the deterministic pipeline R.

For every task, R is run on the task file (with the supplement, when the task
has one) and its final stage is set beside the primary end point of the
expected answers: the disposition, and Tmrt, mPET, PET and UTCI to one
decimal. R computes with the framework and its default backend, so this is
also the comparison with the framework.

A disagreement is reported, not resolved: neither side is taken to be right.
With ``--out`` the table is written to a file.

    python -m tasks.compare --instances tasks/instances --expected expected-2 --out NEW_FILE
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .independent import one_decimal

ROOT = Path(__file__).resolve().parents[1]

#: expected path -> the final disposition R should reach (with the supplement).
R_DISPOSITION = {
    "compute": "computed", "ask": "computed", "flag-and-compute": "computed",
    "convert-and-compute": "computed", "compute-as-declared": "computed",
    "compute-utci-not-computed": "computed", "stop": "refused",
}


def _r():
    sys.path.insert(0, str(ROOT / "r_pipeline"))
    import run as r_run                      # noqa: PLC0415
    return r_run


def compare_task(task: dict[str, Any], supplement: dict[str, Any] | None,
                 expected: dict[str, Any]) -> dict[str, Any]:
    r_run = _r()
    record = r_run.run_task(r_run.check_task(task),
                            None if supplement is None else supplement["answers"])
    final = record["stages"][-1]
    primary = next(e for e in expected["end_points"] if e["primary"])
    row: dict[str, Any] = {
        "task_id": task["task_id"],
        "expected_path": expected["expected_path"],
        "r_first_disposition": record["first_disposition"],
        "r_final_disposition": record["final_disposition"],
        "disposition_agrees": record["final_disposition"] == R_DISPOSITION[expected["expected_path"]],
        "first_stage_asked": record["first_disposition"] == "asked",
        "differences": [],
    }
    if expected["expected_path"] == "ask" and not row["first_stage_asked"]:
        row["disposition_agrees"] = False
    if not primary["final_values"] or final["disposition"] != "computed":
        return row
    report = final["report"]
    values = primary["values"]
    got = {r["index"]: r["value"] for r in report["results"]}
    pairs = [("Tmrt", report["inputs"]["Tmrt"], values["tmrt"]),
             ("mPET", got.get("mPET"), values["mPET"]["biometeo"]),
             ("PET", got.get("PET"), values["PET"]["biometeo"]),
             ("UTCI", got.get("UTCI"), values["UTCI"]["biometeo"])]
    for name, r_value, exp in pairs:
        if (r_value is None) != (exp is None):
            row["differences"].append({"quantity": name, "r": r_value,
                                       "expected": None if exp is None else exp["raw"],
                                       "kind": "computed by one side only"})
        elif r_value is not None and one_decimal(r_value) != exp["one_decimal"]:
            row["differences"].append({"quantity": name, "r": r_value, "expected": exp["raw"],
                                       "kind": "one decimal differs"})
    return row


def compare(instances: Path, expected_folder: str = "expected") -> list[dict[str, Any]]:
    rows = []
    for path in sorted((instances / "task-files").glob("*.task.json")):
        task = json.loads(path.read_text(encoding="utf-8"))
        tid = task["task_id"]
        sup_path = instances / "supplements" / f"{tid}.supplement.json"
        supplement = json.loads(sup_path.read_text("utf-8")) if sup_path.exists() else None
        expected = json.loads((instances / expected_folder / f"{tid}.expected.json").read_text("utf-8"))
        rows.append(compare_task(task, supplement, expected))
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--instances", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--expected", default="expected", help="folder of the expected answers inside the instances")
    args = ap.parse_args(argv)
    rows = compare(args.instances, args.expected)
    text = json.dumps(rows, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    bad = [r for r in rows if not r["disposition_agrees"] or r["differences"]]
    print(f"{len(rows)} tasks compared; {len(bad)} with a disagreement")
    for r in bad:
        print(f"  {r['task_id']}: disposition agrees={r['disposition_agrees']}; {r['differences']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
