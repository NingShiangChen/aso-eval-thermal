"""Command-line plumbing shared by the index skills' scripts.

The scripts under ``.claude/skills/*/scripts/`` are thin wrappers: each names
its index and calls :func:`run_index_cli`. The flow is the same for all three
indices and is written once, here:

    prepare -> check inputs -> compute -> validate -> report

Exit status
-----------
0  computed, gate passed; a report is printed
2  a check failed; a failure report (findings, no values) is printed
4  the index is not computed for these inputs: they passed the input checks,
   but lie outside the range the index is computed for, and the backend
   refuses them (C-4). A report with status ``not_computed`` is printed; it
   lists the index with the reason and carries no value. Nothing is replaced
   or extrapolated; other indices of the same condition are not affected
3  nothing was computed because the record leaves something open that the
   framework must not decide on its own (an undeclared reference condition);
   the open points are printed — ask the user, or pass ``--assume-default``
1  usage or input error
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from typing import Any

from . import (
    ClarificationRequired, ThermalIndex, WeatherPrepError, build_failure_report,
    build_report, check_inputs, compute_each, prepare, validate,
)

EXIT_OK, EXIT_USAGE, EXIT_GATE_FAILED, EXIT_CLARIFICATION, EXIT_NOT_COMPUTED = 0, 1, 2, 3, 4


def add_condition_arguments(ap: argparse.ArgumentParser, *, personal: bool = False) -> None:
    """Add the arguments that describe one condition and its reference conditions."""
    ap.add_argument("--json", default=None,
                    help="the whole raw record as a JSON object (alternative to the "
                         "individual flags; needed for a globe reading)")
    ap.add_argument("--ta", type=float, help="air temperature [C]")
    ap.add_argument("--rh", type=float, help="relative humidity [%%]")
    ap.add_argument("--tmrt", type=float, help="mean radiant temperature [C]")
    ap.add_argument("--v", type=float, help="wind speed as measured [m/s]")
    ap.add_argument("--wind-height", type=float, default=None,
                    help="height of the wind measurement [m]")
    ap.add_argument("--sensor-height", type=float, default=None,
                    help="height of the temperature and humidity sensors [m]")
    ap.add_argument("--tmrt-source", choices=["measured", "simulated"], default=None,
                    help="where the Tmrt value comes from (a globe reading needs --json)")
    ap.add_argument("--wind-speed-min", type=float, default=None,
                    help="lower limit of the anemometer [m/s]; a reading below it is flagged")
    ap.add_argument("--assume-default", action="append", default=[], metavar="NAME",
                    help="use the documented default for this undeclared reference "
                         "condition and report it as assumed (repeatable)")
    if personal:
        ap.add_argument("--icl", type=float, default=None, help="clothing insulation [clo]")
        ap.add_argument("--work", type=float, default=None, help="activity work [W]")


def record_from_args(args: argparse.Namespace) -> dict[str, Any]:
    """Build the raw record from parsed arguments (``--json`` wins over flags)."""
    if args.json is not None:
        record = json.loads(args.json)
        if not isinstance(record, dict):
            raise ValueError("--json must be a JSON object.")
    else:
        missing = [f"--{n}" for n in ("ta", "rh", "tmrt", "v") if getattr(args, n) is None]
        if missing:
            raise ValueError(f"missing {', '.join(missing)} (or pass the record with --json).")
        record = {"ta": args.ta, "rh": args.rh, "tmrt": args.tmrt, "v": args.v}
    if args.wind_height is not None:
        record["wind_height"] = args.wind_height
    if args.sensor_height is not None:
        record["sensor_height"] = args.sensor_height
    if args.tmrt_source is not None:
        record["tmrt_source"] = args.tmrt_source
    if args.wind_speed_min is not None:
        record["wind_speed_min"] = args.wind_speed_min
    if args.assume_default:
        record["assume_defaults"] = list(record.get("assume_defaults", [])) + args.assume_default
    for name in ("icl", "work"):
        if getattr(args, name, None) is not None:
            record[name] = getattr(args, name)
    return record


def run_index_cli(
    index: ThermalIndex,
    *,
    description: str,
    backends: Sequence[str],
    personal: bool = False,
    argv: Sequence[str] | None = None,
) -> int:
    """Run the full flow for one index and print the outcome as JSON."""
    ap = argparse.ArgumentParser(description=description)
    add_condition_arguments(ap, personal=personal)
    if len(backends) > 1:
        ap.add_argument("--backend", choices=list(backends), default=backends[0])
    args = ap.parse_args(argv)
    backend = getattr(args, "backend", backends[0])
    rationale = f"{index.value} skill CLI: {index.value} via {backend}."

    try:
        record = record_from_args(args)
    except (ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": f"usage: {exc}"}))
        return EXIT_USAGE

    try:
        inputs = prepare(record)
    except ClarificationRequired as exc:
        print(json.dumps(exc.as_dict(), indent=2))
        return EXIT_CLARIFICATION
    except WeatherPrepError as exc:
        print(json.dumps({"error": f"weather-prep: {exc}"}))
        return EXIT_USAGE

    # Input checks come before the backend call: out-of-range inputs must not
    # reach a backend (some make its iterative solver run without returning).
    pre = check_inputs(inputs)
    if not pre.passed:
        print(json.dumps(build_failure_report(
            inputs, pre,
            rationale="pre-computation input checks blocked the computation.",
        ), indent=2))
        return EXIT_GATE_FAILED

    results, missing = compute_each([index], inputs, prefer=backend)
    gate = validate(inputs, results)
    if not gate.passed:
        print(json.dumps(build_failure_report(
            inputs, gate, rationale=rationale, not_computed=missing), indent=2))
        return EXIT_GATE_FAILED
    print(json.dumps(build_report(
        inputs, results, gate, rationale=rationale, not_computed=missing), indent=2))
    return EXIT_NOT_COMPUTED if missing else EXIT_OK
