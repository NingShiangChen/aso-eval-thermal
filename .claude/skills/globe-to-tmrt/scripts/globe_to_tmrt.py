#!/usr/bin/env python3
"""Thin CLI wrapper for the globe-to-tmrt skill (ISO 7726).

Exit codes: 0 = converted; 1 = invalid globe parameters or inputs.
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
    ap.add_argument("--diameter", type=float, default=STANDARD_GLOBE_DIAMETER_M,
                    help="globe diameter [m] (default: ISO standard 0.15)")
    ap.add_argument("--emissivity", type=float, default=STANDARD_GLOBE_EMISSIVITY,
                    help="globe emissivity (default: ISO standard 0.95)")
    args = ap.parse_args()

    try:
        r = tmrt_from_globe(tg=args.tg, ta=args.ta, v=args.v,
                            diameter_m=args.diameter, emissivity=args.emissivity)
    except GlobeConversionError as exc:
        print(json.dumps({"error": str(exc)}))
        return 1

    print(json.dumps({
        "tmrt": round(r.tmrt, 4), "tg": r.tg, "ta": r.ta, "v": r.v,
        "globe_diameter_m": r.diameter_m, "globe_emissivity": r.emissivity,
        "method": r.method,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
