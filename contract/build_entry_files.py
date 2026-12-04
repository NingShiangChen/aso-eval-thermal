#!/usr/bin/env python3
"""Build the entry files of the three platforms from one source.

``CLAUDE.md`` (Claude Code), ``AGENTS.md`` (OpenAI Codex) and ``GEMINI.md``
(Google Antigravity) are the files an agent session loads at its start. They
carry the same text, so that what an agent has read before it begins does not
depend on the platform:

    contract/entry-file-body.md      sections 1-7: how to work in the repository
  + contract/clauses.md              section 8: the contract clauses, in full

Usage, from the repository root:

    python contract/build_entry_files.py --out-dir SOME/DIR    # write the three files there
    python contract/build_entry_files.py --check               # compare with the files in the root

``--check`` exits with status 1 and names the files that differ. Writing into
the repository root changes what agents read; do that only as a recorded
environment change.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NAMES = ("CLAUDE.md", "AGENTS.md", "GEMINI.md")


def entry_file_text() -> str:
    """The text all three entry files carry."""
    body = (HERE / "entry-file-body.md").read_text(encoding="utf-8").rstrip()
    clauses = (HERE / "clauses.md").read_text(encoding="utf-8")
    # The clauses file has its own title; here it is section 8 of a longer
    # file, so its title line is dropped and its headings go one level down.
    lines = clauses.split("\n")
    if not lines[0].startswith("# "):
        raise ValueError("contract/clauses.md must start with its title line")
    demoted = [("#" + line if line.startswith("## ") else line) for line in lines[1:]]
    return body + "\n" + "\n".join(demoted).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--out-dir", type=Path, help="directory to write the three files into")
    group.add_argument("--check", action="store_true",
                       help="compare the files in the repository root with the built text")
    ap.add_argument("--suffix", default="",
                    help="inserted before '.md' in the file names (e.g. '.draft')")
    args = ap.parse_args(argv)

    text = entry_file_text()
    if args.check:
        differing = [name for name in NAMES
                     if not (ROOT / name).exists()
                     or (ROOT / name).read_text(encoding="utf-8") != text]
        for name in differing:
            print(f"differs from the built text: {name}")
        return 1 if differing else 0

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        target = args.out_dir / name.replace(".md", f"{args.suffix}.md")
        target.write_text(text, encoding="utf-8")
        print(f"wrote {target} ({len(text.splitlines())} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
