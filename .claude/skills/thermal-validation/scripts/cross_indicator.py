#!/usr/bin/env python3
"""thermal-validation check 3/4 CLI: cross-indicator consistency.

Exit codes: 0 = consistent; 2 = error-severity findings (block reporting).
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

from aso_eval_thermal import ThermalIndex, ThermalResult  # noqa: E402
from aso_eval_thermal.validation import check_cross_indicator  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Cross-indicator consistency check.")
    ap.add_argument("--mpet", type=float, default=None)
    ap.add_argument("--pet", type=float, default=None)
    ap.add_argument("--utci", type=float, default=None)
    args = ap.parse_args()

    results = []
    for idx, val in ((ThermalIndex.MPET, args.mpet),
                     (ThermalIndex.PET, args.pet),
                     (ThermalIndex.UTCI, args.utci)):
        if val is not None:
            results.append(ThermalResult(index=idx, value=val,
                                         backend="external", backend_version="n/a"))
    if len(results) < 2:
        print(json.dumps({"error": "need at least two of --mpet/--pet/--utci"}))
        return 1

    findings = check_cross_indicator(results)
    blocked = any(f.severity == "error" for f in findings)
    print(json.dumps({"check": "cross_indicator", "passed": not blocked,
                      "findings": [f.__dict__ for f in findings]}, indent=2))
    return 2 if blocked else 0


if __name__ == "__main__":
    raise SystemExit(main())
