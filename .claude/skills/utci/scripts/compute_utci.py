#!/usr/bin/env python3
"""Thin CLI wrapper for the utci skill (dual-backend).

UTCI is computed from the wind at 10 m. Pass the wind as measured together
with ``--wind-height``; the framework derives the 10 m value and reports it.

Exit codes: 0 = computed and gate passed; 2 = a check failed (a failure report
carrying findings and *no values* is printed); 3 = nothing computed because a
reference condition (wind height, Tmrt source, sensor height, globe data) is
not declared — the open points are printed: ask the user, or pass
``--assume-default NAME`` to use the documented default and have it reported;
1 = usage or input error.
"""
from __future__ import annotations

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

from aso_eval_thermal import ThermalIndex  # noqa: E402
from aso_eval_thermal.cli import run_index_cli  # noqa: E402


def main() -> int:
    return run_index_cli(
        ThermalIndex.UTCI,
        description="Compute UTCI (backend selectable).",
        backends=("biometeo", "pythermalcomfort"),
    )


if __name__ == "__main__":
    raise SystemExit(main())
