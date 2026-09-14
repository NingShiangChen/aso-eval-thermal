"""Smoke checks for the documented skill CLI commands.

The `python scripts/*.py` examples in each SKILL.md are the "skills are
executable method artifacts" claim in its most copy-pasteable form. These
tests keep that claim true: every example script must (a) exist where the
documentation points, and (b) actually run from the skill's directory and emit
parseable JSON with the expected outcome.

Scripts run with the working directory set to their skill folder — the same
frame the SKILL.md examples assume (and now state).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SKILLS = REPO / ".claude" / "skills"

# One canonical invocation per documented script: (skill, script, args, expect).
# "expect" is a key that must appear in the JSON printed on stdout.
CASES = [
    ("weather-prep", "prep_weather.py",
     ["--json", '{"air_temperature":34,"humidity":65,"tmrt":55,"wind_speed":1.2}'],
     None),
    ("globe-to-tmrt", "globe_to_tmrt.py",
     ["--tg", "40", "--ta", "34", "--v", "1.2"], "tmrt"),
    ("mpet", "compute_mpet.py",
     ["--ta", "34", "--rh", "65", "--tmrt", "55", "--v", "1.2"], "results"),
    ("pet", "compute_pet.py",
     ["--ta", "34", "--rh", "65", "--tmrt", "55", "--v", "1.2",
      "--backend", "biometeo"], "results"),
    ("utci", "compute_utci.py",
     ["--ta", "34", "--rh", "65", "--tmrt", "55", "--v", "1.2",
      "--backend", "biometeo"], "results"),
    ("thermal-validation", "input_sanity.py",
     ["--ta", "30", "--rh", "650", "--tmrt", "45", "--v", "1"], None),
    ("thermal-validation", "physical_consistency.py",
     ["--index", "mPET", "--value", "300", "--ta", "30", "--tmrt", "45"], None),
    ("thermal-validation", "cross_indicator.py",
     ["--mpet", "41", "--pet", "43", "--utci", "42"], None),
    ("thermal-validation", "reference_frame.py",
     ["--json", '{"ta":34,"rh":65,"tmrt":55,"v":1.2}'], None),
]


def test_every_documented_script_path_exists():
    """Each `python scripts/…` line in every SKILL.md must point at a file."""
    referenced = []
    for skill_md in sorted(SKILLS.glob("*/SKILL.md")):
        for match in re.finditer(r"python (scripts/[\w.]+\.py)", skill_md.read_text()):
            referenced.append((skill_md.parent, match.group(1)))
    assert referenced, "no documented script commands found — did SKILL.md move?"
    missing = [f"{d.name}/{rel}" for d, rel in referenced if not (d / rel).exists()]
    assert not missing, f"SKILL.md references nonexistent scripts: {missing}"


@pytest.mark.parametrize(
    "skill,script,args,expect", CASES,
    ids=[f"{c[0]}/{c[1]}" for c in CASES],
)
def test_documented_command_runs_from_skill_dir(skill, script, args, expect):
    cwd = SKILLS / skill
    proc = subprocess.run(
        [sys.executable, f"scripts/{script}", *args],
        cwd=cwd, capture_output=True, text=True, timeout=120,
    )
    # Gate-failure demos legitimately exit 2; only 1 (usage error) is a bug.
    assert proc.returncode in (0, 2), (
        f"{skill}/{script} exited {proc.returncode}: {proc.stderr[-500:]}"
    )
    payload = json.loads(proc.stdout)
    if expect is not None:
        assert expect in payload
