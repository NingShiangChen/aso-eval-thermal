#!/usr/bin/env python3
"""Thin CLI wrapper for the pet skill (dual-backend: biometeo default,
pythermalcomfort as the swappability demonstration).

Exit codes: 0 = computed and gate passed; 2 = gate failed; 1 = usage/input error.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _bootstrap() -> None:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "pyproject.toml").exists():
            src = str(parent / "src")
            if src not in sys.path:
                sys.path.insert(0, src)
            return


_bootstrap()

from aso_eval_thermal import (  # noqa: E402
    ThermalIndex, build_failure_report, build_report, compute, prepare,
    validate,
)
from aso_eval_thermal.weather.prep import WeatherPrepError  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Compute PET (backend selectable).")
    ap.add_argument("--ta", type=float, required=True)
    ap.add_argument("--rh", type=float, required=True)
    ap.add_argument("--tmrt", type=float, required=True)
    ap.add_argument("--v", type=float, required=True)
    ap.add_argument("--backend", choices=["biometeo", "pythermalcomfort"],
                    default="biometeo")
    args = ap.parse_args()

    try:
        inputs = prepare({"ta": args.ta, "rh": args.rh,
                          "tmrt": args.tmrt, "v": args.v})
    except WeatherPrepError as exc:
        print(json.dumps({"error": f"weather-prep: {exc}"}))
        return 1

    # Pre-computation sanity gate: never burn compute on insane inputs
    # (extreme values can also stall the backend's iterative solver).
    pre = validate(inputs, [])
    if not pre.passed:
        print(json.dumps(build_failure_report(
            inputs, pre,
            rationale="pre-computation input-sanity gate blocked computation.",
        ), indent=2))
        return 2

    result = compute(ThermalIndex.PET, inputs, prefer=args.backend)
    gate = validate(inputs, [result])
    if not gate.passed:
        print(json.dumps(build_failure_report(
            inputs, gate,
            rationale=f"pet skill CLI: PET via {args.backend} (adapter-swappable).",
        ), indent=2))
        return 2
    report = build_report(
        inputs, [result], gate,
        rationale=f"pet skill CLI: PET via {args.backend} (adapter-swappable).",
    )
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
