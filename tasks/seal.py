"""Seal the operator families and the generator.

A seal is a list of hashes of the generator's files at one commit, written
before the seed is fixed and before any task instance is generated. The
generator refuses to run when a sealed file has changed (``generate``).

The two commands belong to the working repository of the study, which holds
the seal records (``tasks/seal-N.json``). The public archive holds none, and
``--check`` says so there.

    python -m tasks.seal --write     # needs a clean working tree
    python -m tasks.seal --check     # no output: nothing has changed

``operator_families_sha256`` is the hash of ``operators.py`` alone, the file
that defines the two families; the other files are the grid, the composition
of the task set, the draws, the replies and the programs that write the
instances and the expected values. Old seal records are kept.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FORMAT = "aso-eval-thermal-task-seal/1"
SEALED = ("__init__.py", "applicability.py", "draws.py", "expected.py", "generate.py",
          "grid.py", "independent.py", "operators.py", "replies.py", "seal.py", "slots.py")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def current() -> dict[str, str]:
    return {f"tasks/{name}": _sha(HERE / name) for name in SEALED}


def records() -> list[Path]:
    return sorted(HERE.glob("seal-*.json"), key=lambda p: int(p.stem.split("-")[-1]))


def differences() -> list[str]:
    """Sealed files that differ from the newest seal record."""
    found = records()
    if not found:
        return ["no seal record exists"]
    sealed = json.loads(found[-1].read_text(encoding="utf-8"))["files"]
    now = current()
    out = [f"{found[-1].name}: changed: {name}" for name in sorted(sealed)
           if now.get(name) != sealed[name]]
    out += [f"{found[-1].name}: not in the record: {name}" for name in sorted(set(now) - set(sealed))]
    return out


def _git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True,
                          text=True).stdout.strip()


def write() -> int:
    if _git("status", "--porcelain"):
        print("error: the working tree is not clean; commit first, then seal.", file=sys.stderr)
        return 2
    number = (int(records()[-1].stem.split("-")[-1]) + 1) if records() else 1
    files = current()
    record = {
        "format": FORMAT, "number": number,
        "date": _dt.date.today().isoformat(),
        "commit": _git("rev-parse", "HEAD"),
        "operator_families_sha256": files["tasks/operators.py"],
        "files": files,
    }
    target = HERE / f"seal-{number}.json"
    target.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"wrote tasks/{target.name}: {len(files)} files at commit {record['commit'][:7]}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    if args.write:
        return write()
    found = differences()
    for line in found:
        print(line)
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
