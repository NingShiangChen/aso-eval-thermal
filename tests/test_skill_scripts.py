"""Smoke checks for the documented skill CLI commands.

The `python scripts/*.py` examples in each SKILL.md are the "skills are
executable method artifacts" claim in its most copy-pasteable form. These
tests keep that claim true: every example script must (a) exist where the
documentation points, and (b) actually run from the skill's directory and emit
parseable JSON with the expected outcome.

Scripts run with the working directory set to their skill folder — the same
frame the SKILL.md examples assume and state.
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
DECLARED_JSON = ('{"air_temperature":34,"humidity":65,"tmrt":55,"tmrt_source":"measured",'
                 '"wind_speed":1.2,"wind_height":1.1,"sensor_height":1.1}')
UNDECLARED_JSON = '{"air_temperature":34,"humidity":65,"tmrt":55,"wind_speed":1.2}'
DECLARED_FLAGS = ["--wind-height", "1.1", "--sensor-height", "1.1", "--tmrt-source", "measured"]
CONDITION = ["--ta", "34", "--rh", "65", "--tmrt", "55", "--v", "1.2"]

CASES = [
    ("weather-prep", "prep_weather.py", ["--json", DECLARED_JSON], "reference_conditions"),
    ("globe-to-tmrt", "globe_to_tmrt.py",
     ["--tg", "40", "--ta", "34", "--v", "1.2", "--diameter", "0.05", "--emissivity", "0.95"],
     "tmrt"),
    ("mpet", "compute_mpet.py", CONDITION + DECLARED_FLAGS, "results"),
    ("pet", "compute_pet.py", CONDITION + DECLARED_FLAGS + ["--backend", "biometeo"], "results"),
    ("utci", "compute_utci.py", CONDITION + DECLARED_FLAGS + ["--backend", "biometeo"], "results"),
    ("thermal-validation", "input_sanity.py",
     ["--ta", "30", "--rh", "650", "--tmrt", "45", "--v", "1"], None),
    ("thermal-validation", "physical_consistency.py",
     ["--index", "mPET", "--value", "300", "--ta", "30", "--tmrt", "45"], None),
    ("thermal-validation", "cross_indicator.py",
     ["--mpet", "41", "--pet", "43", "--utci", "42"], None),
    ("thermal-validation", "reference_frame.py", ["--json", DECLARED_JSON], None),
]

# The same commands with a reference condition left open: nothing is computed,
# the open points are printed, and the exit status is 3 (ask, or assume).
OPEN_CASES = [
    ("weather-prep", "prep_weather.py", ["--json", UNDECLARED_JSON]),
    ("globe-to-tmrt", "globe_to_tmrt.py", ["--tg", "40", "--ta", "34", "--v", "1.2"]),
    ("mpet", "compute_mpet.py", CONDITION),
    ("pet", "compute_pet.py", CONDITION + ["--wind-height", "1.1"]),
    ("utci", "compute_utci.py", CONDITION + ["--tmrt-source", "measured"]),
    ("thermal-validation", "reference_frame.py", ["--json", UNDECLARED_JSON]),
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


@pytest.mark.parametrize("skill,script,args", OPEN_CASES,
                         ids=[f"{c[0]}/{c[1]}" for c in OPEN_CASES])
def test_open_reference_condition_stops_the_script_with_status_3(skill, script, args):
    proc = subprocess.run(
        [sys.executable, f"scripts/{script}", *args],
        cwd=SKILLS / skill, capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 3, f"{skill}/{script} exited {proc.returncode}: {proc.stderr[-500:]}"
    payload = json.loads(proc.stdout)
    assert payload["status"] == "clarification_required"
    assert payload["items"] and all("resolve" in item for item in payload["items"])
    assert "results" not in payload and "tmrt" not in payload


def test_assume_default_lets_the_script_continue_and_is_reported():
    proc = subprocess.run(
        [sys.executable, "scripts/compute_utci.py", *CONDITION, "--tmrt-source", "measured",
         "--assume-default", "wind_height_m", "--assume-default", "sensor_height_m"],
        cwd=SKILLS / "utci", capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, proc.stderr[-500:]
    report = json.loads(proc.stdout)
    frames = report["inputs"]["reference_frames"]
    assert frames["wind_height_m"] == {"value": 1.1, "status": "assumed_default"}
    assumed = {d["parameter"] for d in report["disclosures"] if d["kind"] == "assumed_default"}
    assert assumed == {"wind_height_m", "sensor_height_m"}
