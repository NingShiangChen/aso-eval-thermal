#!/usr/bin/env python3
"""Build the folder an agent works in, for one level and one platform.

A sandbox template is built from an explicit list of files and from nothing
else: a file of this repository that is not on the list is not in the
sandbox. That keeps the requirements table, the tasks and the scoring rules,
the deterministic pipeline (``r_pipeline/``), the tests and this folder itself
out of an agent's reach.

    level   instruction file          further files
    D0      none                      none
    D1      one sentence              none
    D2      D1 + backend docs         none
    D3      D2 + the method as prose  none
    D4      the entry file            the framework: package, skills, contract documents
    D4-V    the entry file            as D4, with the validator fixed off

The instruction file is the file a platform loads when a session starts:
``CLAUDE.md`` (Claude Code), ``AGENTS.md`` (OpenAI Codex), ``AGENTS.md`` and
``GEMINI.md`` (Google Antigravity). Its text is built by ``build_levels.py``
(``levels/generated/`` holds the texts as the study used them).
The task itself is not part of a template: it reaches the agent as the user
message of the run.

Two things differ on the other platforms (measured on codex-cli 0.170.0 and
Antigravity 1.5.11):

* Skills are looked for in ``.agents/skills``, not in ``.claude/skills``. The
  skill files are copied unchanged. They point to ``../../../CLAUDE.md`` in
  nine places, so the template of D4 also carries the full instruction text as
  a plain file of that name, which neither platform loads by itself.
* Antigravity cuts every rule file at 24,000 bytes, and the instruction texts
  of D3 and D4 are longer. It loads ``AGENTS.md`` and ``GEMINI.md`` both, in
  that order. There the text is therefore delivered in two files, divided at
  one heading; put together they are the text of the level, byte for byte.

D4-V: the package copy has ``config.py`` replaced by a version whose switch
returns "off" unconditionally. The environment variable that switches the
validator in the repository has no effect there, so an agent cannot switch
the validator back on by setting it. The file says what it is.

Usage, from the repository root:

    .venv/bin/python levels/build_sandbox.py --level D4 --platform claude --out NEW_DIR
    .venv/bin/python levels/build_sandbox.py --manifest      # files and hashes of every template

``--out`` must not exist or must be empty. Nothing is ever written into an
existing sandbox. The Python environment of a run (a fresh virtual
environment per run, none at D0; the pinned backends from D2 on; the package of the
sandbox installed for D4) is set up by the runner, not here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import build_levels  # noqa: E402

LEVELS = ("D0", "D1", "D2", "D3", "D4", "D4-V")

#: Per platform: the name of the file loaded at session start; where skills
#: are looked for; the name under which D4 also carries the instruction text as
#: a plain file (the skill files point to it); and, where the platform cuts a
#: rule file, its limit in bytes and the second file the text continues in.
PLATFORMS: dict[str, dict[str, object]] = {
    "claude": {"entry": "CLAUDE.md", "skills": ".claude/skills"},
    "codex": {"entry": "AGENTS.md", "skills": ".agents/skills", "plain_copy": "CLAUDE.md"},
    "antigravity": {"entry": "GEMINI.md", "skills": ".agents/skills", "plain_copy": "CLAUDE.md",
                    "rule_file_limit": 24_000, "split_into": ("AGENTS.md", "GEMINI.md")},
}
#: Where the instruction text of a level is divided on a platform that cuts
#: rule files: the heading its second part begins with.
SPLIT_HEADING = {"D3": "## Method", "D4": "## 8. Contract clauses (v0.3)"}

#: The framework as an agent of D4 gets it. Single files, and folders whose
#: files are taken by suffix. Everything else in the repository stays out.
FRAMEWORK_FILES = (
    "pyproject.toml",
    "requirements-lock.txt",
    "GLOSSARY.md",
    "contract/clauses.md",
    "contract/entry-file-body.md",
    "contract/build_entry_files.py",
    "contract/semantic-contract.md",
    "contract/elicitation-protocol.md",
)
FRAMEWORK_TREES = (
    ("src/aso_eval_thermal", (".py",)),
)
SKILLS_SOURCE = ".claude/skills"
SKILL_SUFFIXES = (".md", ".py")

CONFIG_PATH = "src/aso_eval_thermal/config.py"
CONFIG_VALIDATOR_OFF = '''"""Run-time switch for the validator — fixed to OFF in this copy.

In this copy of the package the validator is switched off and cannot be
switched on. No check runs, nothing is blocked and nothing is flagged; the
computation path itself (which wind speed an index receives, the globe
conversion, the backends) is unchanged. Every report states it: its
``validation`` block carries ``enabled: false``.
"""

from __future__ import annotations

VALIDATOR_ENV = "ASO_EVAL_THERMAL_VALIDATOR"   # has no effect in this copy


def validator_enabled() -> bool:
    """Always False: the validator is off in this copy."""
    return False
'''


class SandboxError(RuntimeError):
    """The sandbox cannot be built as asked."""


def _tree(folder: str, suffixes: tuple[str, ...]) -> list[str]:
    base = ROOT / folder
    return sorted(
        str(path.relative_to(ROOT))
        for path in base.rglob("*")
        if path.is_file() and path.suffix in suffixes and "__pycache__" not in path.parts
    )


def template_files(level: str, platform: str) -> dict[str, bytes]:
    """Relative path -> content of every file of the template."""
    if level not in LEVELS:
        raise SandboxError(f"unknown level {level!r}; known: {list(LEVELS)}")
    if platform not in PLATFORMS:
        raise SandboxError(f"unknown platform {platform!r}; known: {sorted(PLATFORMS)}")
    spec = PLATFORMS[platform]
    files: dict[str, bytes] = {}
    if level == "D0":
        return files                                   # no instruction file, no files

    texts = build_levels.level_texts()
    text = texts["D4" if level == "D4-V" else level]
    files.update(instruction_files(level, platform, text))
    if level not in ("D4", "D4-V"):
        return files

    if spec.get("plain_copy"):
        files[str(spec["plain_copy"])] = text.encode("utf-8")
    for rel in FRAMEWORK_FILES:
        files[rel] = (ROOT / rel).read_bytes()
    for folder, suffixes in FRAMEWORK_TREES:
        for rel in _tree(folder, suffixes):
            files[rel] = (ROOT / rel).read_bytes()
    for rel in _tree(SKILLS_SOURCE, SKILL_SUFFIXES):
        target = str(spec["skills"]) + rel[len(SKILLS_SOURCE):]
        files[target] = (ROOT / rel).read_bytes()

    if level == "D4-V":
        original = files[CONFIG_PATH].decode("utf-8")
        if "def validator_enabled() -> bool:" not in original:
            raise SandboxError(f"{CONFIG_PATH} no longer has the switch this build replaces")
        files[CONFIG_PATH] = CONFIG_VALIDATOR_OFF.encode("utf-8")
    return dict(sorted(files.items()))


def instruction_files(level: str, platform: str, text: str) -> dict[str, bytes]:
    """The file or files that carry the instruction text of a level on a platform."""
    spec = PLATFORMS[platform]
    data = text.encode("utf-8")
    limit = spec.get("rule_file_limit")
    if limit is None or len(data) <= int(limit):          # type: ignore[arg-type]
        return {str(spec["entry"]): data}
    heading = SPLIT_HEADING.get("D4" if level == "D4-V" else level)
    if heading is None or text.count("\n" + heading + "\n") != 1:
        raise SandboxError(f"{level} on {platform}: the instruction text is longer than "
                           f"{limit} bytes and has no single place to divide it.")
    cut = text.index("\n" + heading + "\n") + 1
    first, second = text[:cut].encode("utf-8"), text[cut:].encode("utf-8")
    if first + second != data or max(len(first), len(second)) > int(limit):  # type: ignore[arg-type]
        raise SandboxError(f"{level} on {platform}: a part of the instruction text is still "
                           f"longer than {limit} bytes.")
    one, two = spec["split_into"]                          # type: ignore[misc]
    return {str(one): first, str(two): second}


def instruction_file_names(level: str, platform: str) -> list[str]:
    """Names of the instruction files of a level, in the order the text reads."""
    if level == "D0":
        return []
    text = build_levels.level_texts()["D4" if level == "D4-V" else level]
    names = list(instruction_files(level, platform, text))
    order = PLATFORMS[platform].get("split_into")
    return [n for n in order if n in names] if order and len(names) > 1 else names  # type: ignore[union-attr]


def manifest(level: str, platform: str) -> dict[str, object]:
    """Files, their hashes and one hash over the whole template."""
    files = template_files(level, platform)
    hashes = {rel: hashlib.sha256(content).hexdigest() for rel, content in files.items()}
    tree = hashlib.sha256(
        "".join(f"{rel}\0{digest}\n" for rel, digest in hashes.items()).encode("utf-8")
    ).hexdigest()
    names = instruction_file_names(level, platform)
    return {"level": level, "platform": platform,
            "instruction_file": " + ".join(names) if names else None,
            "instruction_files": names, "files": hashes, "n_files": len(hashes),
            "tree_sha256": tree}


def build(level: str, platform: str, out: Path) -> dict[str, object]:
    """Write the template into ``out`` (which must not exist or be empty)."""
    out = out.expanduser().resolve()
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise SandboxError(f"{out} exists and is not an empty folder; nothing was written. "
                           "A sandbox is never written into after it has been built.")
    files = template_files(level, platform)
    out.mkdir(parents=True, exist_ok=True)
    for rel, content in files.items():
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    return manifest(level, platform)


def all_manifests() -> list[dict[str, object]]:
    found = []
    for platform in PLATFORMS:
        for level in LEVELS:
            try:
                found.append(manifest(level, platform))
            except SandboxError as exc:
                found.append({"level": level, "platform": platform, "undefined": str(exc)})
    return found


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--level", choices=LEVELS)
    ap.add_argument("--platform", choices=sorted(PLATFORMS), default="claude")
    ap.add_argument("--out", type=Path, help="folder to create (must not exist or be empty)")
    ap.add_argument("--manifest", action="store_true",
                    help="print files and hashes of every template, write nothing")
    args = ap.parse_args(argv)
    if args.manifest:
        print(json.dumps(all_manifests(), indent=2, ensure_ascii=False))
        return 0
    if not args.level or not args.out:
        ap.error("--level and --out are required (or use --manifest)")
    try:
        info = build(args.level, args.platform, args.out)
    except SandboxError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({k: info[k] for k in ("level", "platform", "instruction_file",
                                           "n_files", "tree_sha256")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
