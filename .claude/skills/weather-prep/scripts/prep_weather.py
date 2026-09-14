#!/usr/bin/env python3
"""Thin CLI wrapper for the weather-prep skill: normalise one raw record.

Accepts a JSON object with loosely-spelled keys; prints the canonical
ThermalInputs as JSON. Exit codes: 0 = prepared; 1 = unusable record.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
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
from aso_eval_thermal.weather.prep import WeatherPrepError  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Normalise a raw weather record.")
    ap.add_argument("--json", required=True,
                    help='raw record, e.g. \'{"air_temperature":34,"humidity":65,"tmrt":55,"wind_speed":1.2}\'')
    args = ap.parse_args()

    try:
        raw = json.loads(args.json)
    except json.JSONDecodeError as exc:
        print(json.dumps({"error": f"invalid JSON: {exc}"}))
        return 1

    try:
        inputs = prepare(raw)
    except WeatherPrepError as exc:
        print(json.dumps({"error": f"weather-prep: {exc}"}))
        return 1

    payload = asdict(inputs)
    payload.pop("extra", None)
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
