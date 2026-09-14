#!/usr/bin/env python3
"""thermal-validation check 1/4 CLI: input sanity.

Exit codes: 0 = clean; 2 = error-severity findings (block computation).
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

from aso_eval_thermal import ThermalInputs  # noqa: E402
from aso_eval_thermal.validation import check_input_sanity  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Input-sanity check.")
    ap.add_argument("--ta", type=float, required=True)
    ap.add_argument("--rh", type=float, required=True)
    ap.add_argument("--tmrt", type=float, required=True)
    ap.add_argument("--v", type=float, required=True)
    ap.add_argument("--sex", type=int, default=1)
    ap.add_argument("--pos", type=int, default=1)
    args = ap.parse_args()

    inputs = ThermalInputs(Ta=args.ta, RH=args.rh, Tmrt=args.tmrt, v=args.v,
                           sex=args.sex, pos=args.pos)
    findings = check_input_sanity(inputs)
    payload = [f.__dict__ for f in findings]
    blocked = any(f.severity == "error" for f in findings)
    print(json.dumps({"check": "input_sanity", "passed": not blocked,
                      "findings": payload}, indent=2))
    return 2 if blocked else 0


if __name__ == "__main__":
    raise SystemExit(main())
