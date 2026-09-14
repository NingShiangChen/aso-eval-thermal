#!/usr/bin/env python3
"""thermal-validation check 4/4 CLI: reference-frame declaration.

Exit code 0 always (findings are warnings); prints the findings as JSON.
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

from aso_eval_thermal import prepare  # noqa: E402
from aso_eval_thermal.validation import check_reference_frames  # noqa: E402
from aso_eval_thermal.weather.prep import WeatherPrepError  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Reference-frame declaration check.")
    ap.add_argument("--json", required=True, help="raw weather record as JSON")
    args = ap.parse_args()

    try:
        inputs = prepare(json.loads(args.json))
    except (json.JSONDecodeError, WeatherPrepError) as exc:
        print(json.dumps({"error": str(exc)}))
        return 1

    findings = check_reference_frames(inputs)
    print(json.dumps({
        "check": "reference_frame",
        "declared": dict(inputs.extra or {}),
        "findings": [f.__dict__ for f in findings],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
