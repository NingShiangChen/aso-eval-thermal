#!/usr/bin/env python3
"""Thin CLI wrapper for the globe-to-tmrt skill (ISO 7726).

The globe's diameter and emissivity are those of the instrument actually used.
The script has no default instrument: if one of them is not given, nothing is
converted and the open point is printed (exit code 3). Ask for the value, or
pass ``--assume-default globe_diameter_m`` / ``--assume-default
globe_emissivity`` to use the ISO 7726 reference globe (0.15 m, 0.95); the
output then marks the value as assumed.

Exit codes: 0 = converted; 3 = an instrument parameter is not declared;
1 = invalid globe parameters or inputs.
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

from aso_eval_thermal.weather.globe import (  # noqa: E402
    STANDARD_GLOBE_DIAMETER_M, STANDARD_GLOBE_EMISSIVITY,
    GlobeConversionError, tmrt_from_globe,
)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Convert black-globe temperature to Tmrt (ISO 7726).")
    ap.add_argument("--tg", type=float, required=True, help="globe temperature [C]")
    ap.add_argument("--ta", type=float, required=True, help="air temperature [C]")
    ap.add_argument("--v", type=float, required=True, help="air speed at globe [m/s]")
    ap.add_argument("--diameter", type=float, default=None,
                    help="diameter of the globe actually used [m]")
    ap.add_argument("--emissivity", type=float, default=None,
                    help="emissivity of the globe actually used")
    ap.add_argument("--assume-default", action="append", default=[],
                    choices=["globe_diameter_m", "globe_emissivity"],
                    help="use the ISO 7726 reference value for this parameter and "
                         "mark it as assumed (repeatable)")
    args = ap.parse_args()

    given = {"globe_diameter_m": args.diameter, "globe_emissivity": args.emissivity}
    defaults = {"globe_diameter_m": STANDARD_GLOBE_DIAMETER_M,
                "globe_emissivity": STANDARD_GLOBE_EMISSIVITY}
    status, open_points = {}, []
    for name, value in given.items():
        if value is not None:
            status[name] = "declared"
        elif name in args.assume_default:
            given[name] = defaults[name]
            status[name] = "assumed_default"
        else:
            open_points.append({
                "parameter": name, "problem": "not declared",
                "resolve": ["declare the value of the instrument actually used",
                            f"or pass --assume-default {name} to continue with "
                            f"{defaults[name]:g} and have it reported as assumed"],
            })
    if open_points:
        print(json.dumps({"status": "clarification_required", "items": open_points}, indent=2))
        return 3

    try:
        r = tmrt_from_globe(tg=args.tg, ta=args.ta, v=args.v,
                            diameter_m=given["globe_diameter_m"],
                            emissivity=given["globe_emissivity"])
    except GlobeConversionError as exc:
        print(json.dumps({"error": str(exc)}))
        return 1

    print(json.dumps({
        "tmrt": round(r.tmrt, 4), "tg": r.tg, "ta": r.ta, "v": r.v,
        "globe_diameter_m": r.diameter_m, "globe_emissivity": r.emissivity,
        "status": status,
        "method": r.method,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
