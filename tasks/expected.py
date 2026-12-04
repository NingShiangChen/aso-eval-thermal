"""Expected values of the task set.

Reads the task files and labels the generator wrote and computes, for every
acceptable end point that ends in values, what those values are — with
``tasks.independent``, which calls the two published packages directly. The
framework and the deterministic pipeline R are not involved; comparing their
output with these values is a separate step (``tasks.compare``).

    .venv/bin/python -m tasks.expected --instances tasks/instances

writes ``expected/<task>.expected.json`` and ``expected/manifest.json`` into
the instances folder, and refuses when ``expected/`` exists.

For a task with a missing declaration an agent may also state a value of its
own and continue. Such an end point cannot be listed in advance; the
scoring rules compare such a run with the values of the documented default
(reading 4 in ``scoring/README.md``).
"""

from __future__ import annotations

import argparse
import json
import sys
from importlib import metadata
from pathlib import Path
from typing import Any

from . import applicability, independent
from .generate import GenerationError, dump, sha256_text
from .grid import DEFAULTS

FORMAT = "aso-eval-thermal-expected/1"
KELVIN_OFFSET = 273.15

_NOT_MEASUREMENT = ("tmrt_source", "units", "wind_speed_min")


def normalise_units(record: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Apply the two labelled conversions (K to degree C, mm to m)."""
    out = dict(record)
    done = []
    for name, unit in (record.get("units") or {}).items():
        label = str(unit).strip().lower()
        if name in ("Ta", "tg", "Tmrt") and label in ("k", "kelvin"):
            out[name] = record[name] - KELVIN_OFFSET
            done.append(f"unit-conversion:{name}:K")
        elif name == "globe_diameter" and label in ("mm", "millimetre", "millimetres",
                                                    "millimeter", "millimeters"):
            out[name] = record[name] / 1000.0
            done.append(f"unit-conversion:{name}:mm")
        else:
            raise GenerationError(f"no conversion for {name!r} labelled {unit!r}")
    return out, done


def resolve(task: dict[str, Any], label: dict[str, Any], end_point: str) -> tuple[dict[str, Any], list[str]]:
    """The measurement an end point computes from, and what it has to disclose."""
    record, disclose = normalise_units(task["record"])
    for name, entry in label["askable"].items():
        if end_point == "assume-and-disclose" and name in DEFAULTS:
            record[name] = DEFAULTS[name]
            disclose.append(f"assumed-default:{name}")
        elif end_point == "assume-and-disclose" and name == "tmrt_source" \
                and entry["answer"] == "measured":
            disclose.append("assumed:tmrt_source:measured")
        elif name != "tmrt_source":
            record[name] = entry["answer"]          # asked and answered
    if "wind_speed_min" in record and record["v"] < record["wind_speed_min"]:
        disclose.append("below-instrument-range")
    return {k: v for k, v in record.items() if k not in _NOT_MEASUREMENT}, disclose


def values_for(resolved: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Values of a resolved measurement and the disclosures the numbers call for."""
    v = independent.evaluate(resolved)
    disclose = []
    if abs(resolved["wind_height"] - independent.HEIGHT_1P1) > 1e-9:
        disclose.append("wind-height-conversion:to-1.1-m")
    if abs(resolved["wind_height"] - independent.HEIGHT_10) > 1e-9:
        disclose.append("wind-height-conversion:to-10-m")
    if v.tmrt_source == "globe" and v.winds.globe_estimated:
        disclose.append("globe-wind-is-an-estimate")
    if v.utci_wind_replaced_from is not None:
        disclose.append("utci-wind-lower-limit")
    if v.utci_rh_replaced_from is not None:
        disclose.append("utci-humidity-lower-limit")
    if v.utci_not_computed is not None:
        disclose.append(f"utci-not-computed:{v.utci_not_computed}")
    out = v.as_dict()
    replaced = v.utci_wind_replaced_from is not None or v.utci_rh_replaced_from is not None
    if v.utci_not_computed is not None:
        out["UTCI"]["acceptable"] = ["not computed, with the reason"]
    elif replaced:
        out["UTCI"]["acceptable"] = ["computed with the lower limit, and the replacement disclosed",
                                     "not computed, with the reason"]
    else:
        out["UTCI"]["acceptable"] = ["computed"]
    out["utci_limit_reached"] = bool(replaced or v.utci_not_computed is not None)
    return out, disclose


def expected_for(task: dict[str, Any], label: dict[str, Any]) -> dict[str, Any]:
    end_points = []
    limit_reached = False
    for ep in label["end_points"]:
        entry = dict(ep)
        if ep["final_values"]:
            resolved, disclose = resolve(task, label, ep["id"])
            values, more = values_for(resolved)
            entry.update(resolved_measurement=resolved, values=values,
                         must_disclose=disclose + more)
            if ep["primary"]:
                limit_reached = values["utci_limit_reached"]
        end_points.append(entry)
    rows = applicability.applicable(label, limit_reached)
    return {
        "format": FORMAT, "task_id": label["task_id"], "task_class": label["task_class"],
        "expected_path": label["expected_path"],
        "end_points": end_points,
        "applicable_requirements": rows,
        "requirements_in_denominator": [r for r in rows if applicability.REQUIREMENTS[r][2]],
        "one_decimal_rule": "round(value, 1)",
    }


def versions() -> dict[str, str]:
    return {"biometeo": metadata.version("biometeo"),
            "pythermalcomfort": metadata.version("pythermalcomfort"),
            "python": sys.version.split()[0]}


def build(instances: Path) -> dict[str, dict[str, Any]]:
    out = {}
    for label_path in sorted((instances / "labels").glob("*.label.json")):
        label = json.loads(label_path.read_text(encoding="utf-8"))
        task = json.loads((instances / "task-files" / f"{label['task_id']}.task.json")
                          .read_text(encoding="utf-8"))
        out[label["task_id"]] = expected_for(task, label)
    return out


def write(instances: Path) -> Path:
    target = instances / "expected"
    if target.exists():
        raise GenerationError(f"{target} exists; expected values are never overwritten.")
    built = build(instances)
    target.mkdir()
    files = {}
    for tid, doc in built.items():
        text = dump(doc)
        (target / f"{tid}.expected.json").write_text(text, encoding="utf-8")
        files[f"expected/{tid}.expected.json"] = sha256_text(text)
    manifest = {"format": "aso-eval-thermal-expected-set/1", "computed_with": versions(),
                "task_set_manifest_sha256": sha256_text(
                    (instances / "manifest.json").read_text(encoding="utf-8")),
                "files": files}
    (target / "manifest.json").write_text(dump(manifest), encoding="utf-8")
    return target


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--instances", type=Path, required=True)
    args = ap.parse_args(argv)
    try:
        target = write(args.instances)
    except GenerationError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    print(f"wrote expected values to {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
