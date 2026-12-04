"""The entry files and the skill descriptions agree with the contract.

``CLAUDE.md``, ``AGENTS.md`` and ``GEMINI.md`` carry the text that an agent of the
full contract has read before it starts; which of the files a platform loads
depends on the platform. They are generated from one source so that this does not
depend on the platform; these tests fail when a file is edited by hand or when
the source changes without the files being rebuilt. The examples in the
``SKILL.md`` files are run as written, so a documented command cannot go stale.
"""

from __future__ import annotations

import importlib.util
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SKILLS = REPO / ".claude" / "skills"
ENTRY_FILES = ("CLAUDE.md", "AGENTS.md", "GEMINI.md")


def _built_text() -> str:
    spec = importlib.util.spec_from_file_location(
        "build_entry_files", REPO / "contract" / "build_entry_files.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.entry_file_text()


def test_entry_files_are_the_built_text():
    built = _built_text()
    for name in ENTRY_FILES:
        assert (REPO / name).read_text(encoding="utf-8") == built, (
            f"{name} differs from the text built from contract/entry-file-body.md and "
            "contract/clauses.md; rebuild with contract/build_entry_files.py")


def test_entry_files_carry_every_clause_in_full():
    text = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    clauses = (REPO / "contract" / "clauses.md").read_text(encoding="utf-8")
    numbers = re.findall(r"^\*\*(C-\d+) ", clauses, flags=re.M)
    assert len(numbers) == len(set(numbers)) == 21
    for paragraph in re.split(r"\n\n+", clauses):
        if paragraph.startswith("**C-"):
            assert paragraph in text, paragraph[:60]


def test_entry_files_do_not_speak_about_a_manuscript():
    text = (REPO / "CLAUDE.md").read_text(encoding="utf-8").lower()
    for phrase in ("demonstration domain", "the paper", "reviewer", "manuscript",
                   "cross-platform reproducibility"):
        assert phrase not in text, phrase


def _documented_commands() -> list[tuple[str, str]]:
    commands = []
    for skill_md in sorted(SKILLS.glob("*/SKILL.md")):
        for block in re.findall(r"```bash\n(.*?)```", skill_md.read_text(encoding="utf-8"), flags=re.S):
            for line in block.splitlines():
                if line.startswith("python scripts/"):
                    commands.append((skill_md.parent.name, line))
    return commands


COMMANDS = _documented_commands()


def test_skill_files_document_commands():
    assert len(COMMANDS) >= 15
    assert {skill for skill, _ in COMMANDS} == {
        "weather-prep", "globe-to-tmrt", "mpet", "pet", "utci", "thermal-validation"}


@pytest.mark.parametrize("skill,line", COMMANDS, ids=[f"{s}: {c[:60]}" for s, c in COMMANDS])
def test_every_documented_command_runs_as_written(skill, line):
    args = shlex.split(line)
    proc = subprocess.run([sys.executable, *args[1:]], cwd=SKILLS / skill,
                          capture_output=True, text=True, timeout=120)
    # 0 computed; 2 a check failed (demonstrations of the gate); 3 open points.
    assert proc.returncode in (0, 2, 3), f"exit {proc.returncode}: {proc.stderr[-400:]}"
    payload = json.loads(proc.stdout)
    if proc.returncode == 3:
        assert payload["status"] == "clarification_required"


def test_skill_files_point_to_existing_sections_of_the_entry_file():
    entry = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    sections = set(re.findall(r"^## (\d+)\. ", entry, flags=re.M))
    for skill_md in sorted(SKILLS.glob("*/SKILL.md")):
        text = skill_md.read_text(encoding="utf-8")
        assert "§" not in text, f"{skill_md.parent.name}: a section sign instead of a section number"
        for number in re.findall(r"CLAUDE\.md`, sections? (\d+)", text):
            assert number in sections, (skill_md.parent.name, number)
