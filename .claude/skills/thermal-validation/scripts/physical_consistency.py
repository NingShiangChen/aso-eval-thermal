#!/usr/bin/env python3
"""thermal-validation check 2/4 CLI: physical consistency of one output.

Exit codes: 0 = plausible; 2 = error-severity findings (block reporting).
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

from aso_eval_thermal import ThermalIndex, ThermalInputs, ThermalResult  # noqa: E402
from aso_eval_thermal.validation import check_physical_consistency  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Physical-consistency check.")
    ap.add_argument("--index", choices=["mPET", "PET", "UTCI"], required=True)
    ap.add_argument("--value", type=float, required=True)
    ap.add_argument("--ta", type=float, required=True)
    ap.add_argument("--tmrt", type=float, required=True)
    ap.add_argument("--rh", type=float, default=60.0)
    ap.add_argument("--v", type=float, default=1.0)
    args = ap.parse_args()

    inputs = ThermalInputs(Ta=args.ta, RH=args.rh, Tmrt=args.tmrt, v=args.v)
    result = ThermalResult(index=ThermalIndex(args.index), value=args.value,
                           backend="external", backend_version="n/a")
    findings = check_physical_consistency(inputs, result)
    blocked = any(f.severity == "error" for f in findings)
    print(json.dumps({"check": "physical_consistency", "passed": not blocked,
                      "findings": [f.__dict__ for f in findings]}, indent=2))
    return 2 if blocked else 0


if __name__ == "__main__":
    raise SystemExit(main())
