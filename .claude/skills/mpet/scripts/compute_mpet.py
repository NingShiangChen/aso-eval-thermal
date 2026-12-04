#!/usr/bin/env python3
"""Thin CLI wrapper for the mpet skill.

Computes mPET (modified Physiological Equivalent Temperature) via the
deterministic core. The script never re-implements numerics; it prepares
inputs, checks them, resolves the backend (biometeo — the only mPET provider),
computes, runs the mandatory validation gate, and prints a JSON payload. The
flow is shared by the three index skills and lives in ``aso_eval_thermal.cli``.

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
        ThermalIndex.MPET,
        description="Compute mPET (backend: biometeo).",
        backends=("biometeo",),
        personal=True,
    )


if __name__ == "__main__":
    raise SystemExit(main())
