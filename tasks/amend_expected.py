"""Write the expected answers into a new folder, under the packages now installed.

A folder of expected answers is never overwritten. This program computes the
expected answers of the task files and labels with the functions of
``tasks.expected`` into a new folder of the instances, with a manifest that
names the package versions.

    python -m tasks.amend_expected --instances tasks/instances --name NEW_FOLDER
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import expected
from .generate import GenerationError, dump, sha256_text


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--instances", type=Path, required=True)
    ap.add_argument("--name", required=True)
    args = ap.parse_args(argv)
    target = args.instances / args.name
    try:
        if target.exists():
            raise GenerationError(f"{target} exists; expected values are never overwritten.")
        built = expected.build(args.instances)
        target.mkdir()
        files = {}
        for tid, doc in built.items():
            text = dump(doc)
            (target / f"{tid}.expected.json").write_text(text, encoding="utf-8")
            files[f"{args.name}/{tid}.expected.json"] = sha256_text(text)
        manifest = {"format": "aso-eval-thermal-expected-set/1", "computed_with": expected.versions(),
                    "task_set_manifest_sha256": sha256_text(
                        (args.instances / "manifest.json").read_text(encoding="utf-8")),
                    "files": files}
        (target / "manifest.json").write_text(dump(manifest), encoding="utf-8")
    except GenerationError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    print(f"wrote {len(files)} expected answers to {target} with {manifest['computed_with']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
