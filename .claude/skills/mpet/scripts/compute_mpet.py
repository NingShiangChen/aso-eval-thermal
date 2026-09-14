#!/usr/bin/env python3
"""Thin CLI wrapper for the mpet skill.

Computes mPET (modified Physiological Equivalent Temperature) via the
deterministic core. The script never re-implements numerics; it prepares
inputs, resolves the backend (biometeo — the only mPET provider), computes,
runs the mandatory validation gate, and prints a JSON payload.

Exit codes: 0 = computed and gate passed; 2 = gate failed (a failure report
carrying findings and *no values* is printed — build_report refuses failed
gates by design); 1 = usage or input error.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _bootstrap() -> None:
    """Make the package importable from a fresh checkout (no pip install)."""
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
    ap = argparse.ArgumentParser(description="Compute mPET (backend: biometeo).")
    ap.add_argument("--ta", type=float, required=True, help="air temperature [C]")
    ap.add_argument("--rh", type=float, required=True, help="relative humidity [%%]")
    ap.add_argument("--tmrt", type=float, required=True, help="mean radiant temperature [C]")
    ap.add_argument("--v", type=float, required=True, help="wind speed at 1.1 m [m/s]")
    ap.add_argument("--icl", type=float, default=None, help="clothing insulation [clo]")
    ap.add_argument("--work", type=float, default=None, help="activity work [W]")
    args = ap.parse_args()

    raw = {"ta": args.ta, "rh": args.rh, "tmrt": args.tmrt, "v": args.v}
    if args.icl is not None:
        raw["icl"] = args.icl
    if args.work is not None:
        raw["work"] = args.work

    try:
        inputs = prepare(raw)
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

    result = compute(ThermalIndex.MPET, inputs, prefer="biometeo")
    gate = validate(inputs, [result])
    if not gate.passed:
        print(json.dumps(build_failure_report(
            inputs, gate,
            rationale="mpet skill CLI: single-condition mPET via biometeo.",
        ), indent=2))
        return 2
    report = build_report(
        inputs, [result], gate,
        rationale="mpet skill CLI: single-condition mPET via biometeo.",
    )
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
