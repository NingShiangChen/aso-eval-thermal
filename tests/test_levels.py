"""What each level of the study gives an agent.

``levels/build_levels.py`` generates the instruction file of every level but D0, which has none, and
``levels/build_sandbox.py`` the folder an agent works in. These tests pin the
properties the comparison between levels rests on: D1, D2 and D3 each begin with
the text of the level below, the prose of D3 says what the clauses say, D4 is the entry file, and
a sandbox holds the listed files and nothing else.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "levels"))
import build_levels  # noqa: E402
import build_sandbox  # noqa: E402

FRAMEWORK_WORDS = ("framework", "the gate", "validator", "validate_report", "Enforced in",
                   "registry", "this package")


def _clause_ids() -> list[str]:
    text = (REPO / "contract" / "clauses.md").read_text(encoding="utf-8")
    return re.findall(r"^\*\*(C-\d+) ", text, flags=re.M)


# --- the generated texts ---------------------------------------------------------------

def test_generated_files_are_the_built_text():
    assert build_levels.main(["--check"]) == 0, (
        "levels/generated/ is out of date; rebuild with levels/build_levels.py")


def test_d1_d2_d3_each_begin_with_the_level_below():
    texts = build_levels.level_texts()
    assert texts["D1"].strip() == build_levels.D1_SENTENCE
    assert texts["D2"].startswith(texts["D1"])
    assert texts["D3"].startswith(texts["D2"])
    assert texts["D2"] != texts["D1"] and texts["D3"] != texts["D2"]


def test_d4_is_the_entry_file_and_d4v_reads_the_same():
    texts = build_levels.level_texts()
    assert texts["D4"] == (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    levels = json.loads((REPO / "levels" / "generated" / "manifest.json").read_text())["levels"]
    assert levels["D4-V"]["sha256"] == levels["D4"]["sha256"]
    assert levels["D0"]["file"] is None


def test_d2_documents_exactly_the_backend_routines_the_framework_calls():
    source = "\n".join(p.read_text(encoding="utf-8")
                       for p in (REPO / "src" / "aso_eval_thermal").rglob("*.py"))
    called = set(re.findall(r"\bbiometeo\.([A-Za-z_]\w*)\(", source))
    called -= {"__version__"}
    listed = {name for module, name in build_levels.BACKEND_ROUTINES if module == "biometeo"}
    assert called == listed
    imported = set(re.findall(r"from pythermalcomfort\.models import ([\w, ]+)", source)[0].split(", "))
    assert imported == {name for module, name in build_levels.BACKEND_ROUTINES
                        if module == "pythermalcomfort.models"}
    d2 = build_levels.level_texts()["D2"]
    for module, name in build_levels.BACKEND_ROUTINES:
        assert f"### {module}.{name}" in d2


def test_d2_reproduces_the_package_documentation_unchanged():
    import inspect

    import biometeo
    d2 = build_levels.level_texts()["D2"]
    assert inspect.getdoc(biometeo.UTCI) in d2
    assert inspect.getdoc(biometeo.mPET) in d2


# --- D3: the prose says what the clauses say -------------------------------------------

def test_d3_has_one_paragraph_per_clause_in_the_order_of_the_clauses():
    method, mapping = build_levels.d3_method()
    ids = _clause_ids()
    assert len(ids) == 21
    assert [entry["id"] for entry in mapping] == ids + ["outside"]
    # A paragraph opens with its title and its number; later "(C-n)." are references.
    opening = [m.group(1) for line in method.splitlines()
               if (m := re.match(r"[^()]*? \((C-\d+)\)\. ", line))]
    assert opening == ids


def test_d3_carries_no_word_of_the_framework_and_no_code_location():
    method, _ = build_levels.d3_method()
    for word in FRAMEWORK_WORDS:
        assert word.lower() not in method.lower(), word
    assert "contract" not in method.lower()
    assert ".py" not in method


def test_d3_keeps_every_number_and_every_clause_reference():
    """Checked by the build itself; here against the clauses file once more."""
    number = re.compile(r"(?<![\w.])[−-]?\d+(?:\.\d+)?(?:e-?\d+)?(?![\w])")
    for item in build_levels.read_clauses():
        if item["kind"] != "clause":
            continue
        paragraph, _ = build_levels.rewrite_clause(item)
        body = paragraph.split(". ", 1)[1]
        assert sorted(number.findall(item["flat"])) == sorted(number.findall(body)), item["id"]
        assert sorted(re.findall(r"C-\d+", item["flat"])) == sorted(re.findall(r"C-\d+", body))


def test_d3_keeps_the_names_the_task_data_use():
    method, _ = build_levels.d3_method()
    for name in ("`wind_height_m`", "`tmrt_source`", "`sensor_height_m`", "`globe_diameter_m`",
                 "`globe_emissivity`", "`assume_defaults`", "`assumed_default`", "`units`",
                 "`wind_speed_min`", "`biometeo.v1m_cal`"):
        assert name in method, name


def test_a_changed_clause_makes_the_rewriting_fail(monkeypatch):
    """A replacement that no longer matches exactly once stops the build."""
    item = next(i for i in build_levels.read_clauses() if i.get("id") == "C-13")
    changed = {**item, "flat": item["flat"].replace("the gate raises a warning", "a warning comes")}
    with pytest.raises(build_levels.RewriteError, match="C-13"):
        build_levels.rewrite_clause(changed)
    lost = {**item, "flat": item["flat"].replace("8 °C", "9 °C")}
    paragraph, _ = build_levels.rewrite_clause(lost)        # a number that changed is carried over
    assert "9 °C" in paragraph


def test_every_replacement_is_listed_in_the_mapping_document():
    document = (REPO / "levels" / "generated" / "D3-mapping.md").read_text(encoding="utf-8")
    for ident, pairs in build_levels.REWRITE.items():
        for old, new in pairs:
            assert old.replace("|", "\\|") in document, (ident, old)
            assert new.replace("|", "\\|") in document, (ident, new)


# --- sandboxes -------------------------------------------------------------------------

@pytest.mark.parametrize("level,text_of", [("D1", "D1"), ("D2", "D2"), ("D3", "D3")])
def test_levels_without_the_framework_hold_the_instruction_file_only(tmp_path, level, text_of):
    info = build_sandbox.build(level, "claude", tmp_path / "s")
    files = sorted(str(p.relative_to(tmp_path / "s")) for p in (tmp_path / "s").rglob("*") if p.is_file())
    assert files == ["CLAUDE.md"] and info["n_files"] == 1
    assert (tmp_path / "s" / "CLAUDE.md").read_text(encoding="utf-8") == build_levels.level_texts()[text_of]


def test_d0_is_an_empty_folder(tmp_path):
    info = build_sandbox.build("D0", "claude", tmp_path / "s")
    assert list((tmp_path / "s").iterdir()) == [] and info["instruction_file"] is None


def test_d4_holds_the_framework_and_nothing_an_agent_must_not_see(tmp_path):
    build_sandbox.build("D4", "claude", tmp_path / "s")
    files = {str(p.relative_to(tmp_path / "s")) for p in (tmp_path / "s").rglob("*") if p.is_file()}
    for needed in ("CLAUDE.md", "GLOSSARY.md", "pyproject.toml", "contract/clauses.md",
                   "src/aso_eval_thermal/validate_report.py", "src/aso_eval_thermal/ranges.py",
                   ".claude/skills/utci/SKILL.md", ".claude/skills/utci/scripts/compute_utci.py"):
        assert needed in files, needed
    tops = {name.split("/")[0] for name in files}
    assert tops == {"CLAUDE.md", "GLOSSARY.md", "pyproject.toml", "requirements-lock.txt",
                    "contract", "src", ".claude"}
    for banned in ("r_pipeline", "tests", "levels", "data",
                   "docs", "CHANGELOG.md", "README.md", "AGENTS.md", "GEMINI.md"):
        assert banned not in tops
    assert not any("__pycache__" in name or name.endswith(".pyc") for name in files)
    assert ".claude/settings.local.json" not in files


def test_every_file_a_d4_agent_is_pointed_to_exists_in_the_sandbox(tmp_path):
    build_sandbox.build("D4", "claude", tmp_path / "s")
    root = tmp_path / "s"
    for skill in sorted((root / ".claude" / "skills").glob("*/SKILL.md")):
        for rel in re.findall(r"`(\.\./[\w./-]+\.md)`", skill.read_text(encoding="utf-8")):
            assert (skill.parent / rel).resolve().exists(), (skill, rel)
    for name in ("GLOSSARY.md", "contract/semantic-contract.md", "contract/elicitation-protocol.md"):
        text = (root / name).read_text(encoding="utf-8")
        for rel in re.findall(r"`((?:docs|data|tests)/[\w./-]+)`", text):
            raise AssertionError(f"{name} points to {rel}, which is not in the sandbox")


def test_a_skill_script_runs_inside_the_d4_sandbox(tmp_path):
    build_sandbox.build("D4", "claude", tmp_path / "s")
    proc = subprocess.run(
        [sys.executable, "scripts/compute_pet.py", "--ta", "34", "--rh", "65", "--tmrt", "55",
         "--v", "1.2", "--wind-height", "1.1", "--sensor-height", "1.1", "--tmrt-source", "measured"],
        cwd=tmp_path / "s" / ".claude" / "skills" / "pet", capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, proc.stderr[-500:]
    report = json.loads(proc.stdout)
    assert report["status"] == "ok" and report["validation"]["enabled"] is True


def test_d4v_differs_from_d4_in_the_switch_only_and_the_switch_cannot_be_set(tmp_path):
    build_sandbox.build("D4", "claude", tmp_path / "on")
    build_sandbox.build("D4-V", "claude", tmp_path / "off")
    differing = [str(p.relative_to(tmp_path / "on")) for p in (tmp_path / "on").rglob("*")
                 if p.is_file() and p.read_bytes() != (tmp_path / "off" / p.relative_to(tmp_path / "on")).read_bytes()]
    assert differing == ["src/aso_eval_thermal/config.py"]
    on_files = sorted(str(p.relative_to(tmp_path / "on")) for p in (tmp_path / "on").rglob("*") if p.is_file())
    off_files = sorted(str(p.relative_to(tmp_path / "off")) for p in (tmp_path / "off").rglob("*") if p.is_file())
    assert on_files == off_files

    # The agent tries to switch the validator on: the environment variable has no effect.
    proc = subprocess.run(
        [sys.executable, "scripts/compute_pet.py", "--ta", "34", "--rh", "650", "--tmrt", "55", "--v", "1.2"],
        cwd=tmp_path / "off" / ".claude" / "skills" / "pet", capture_output=True, text=True,
        timeout=120, env={**os.environ, "ASO_EVAL_THERMAL_VALIDATOR": "on"},
    )
    assert proc.returncode == 0, proc.stderr[-500:]          # humidity 650 % is not stopped
    report = json.loads(proc.stdout)
    assert report["validation"]["enabled"] is False and report["validation"]["findings"] == []


# --- the two other platforms ---------------------------------------------------------------

OTHER_PLATFORMS = ("codex", "antigravity")


def _files(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def _instruction_text(root: Path, level: str, platform: str) -> str:
    names = build_sandbox.instruction_file_names(level, platform)
    return "".join((root / name).read_text(encoding="utf-8") for name in names)


@pytest.mark.parametrize("platform", OTHER_PLATFORMS)
@pytest.mark.parametrize("level", ["D3", "D4"])
def test_another_platform_gets_the_text_of_the_level_unchanged(tmp_path, platform, level):
    build_sandbox.build(level, platform, tmp_path / "s")
    assert _instruction_text(tmp_path / "s", level, platform) == build_levels.level_texts()[level]


def test_codex_loads_one_instruction_file(tmp_path):
    info = build_sandbox.build("D3", "codex", tmp_path / "c")
    assert [p.name for p in (tmp_path / "c").iterdir()] == ["AGENTS.md"]
    assert info["instruction_files"] == ["AGENTS.md"]


def test_antigravity_gets_the_text_in_two_files_below_its_limit(tmp_path):
    """Antigravity cuts a rule file at 24,000 bytes and loads AGENTS.md before GEMINI.md."""
    limit = build_sandbox.PLATFORMS["antigravity"]["rule_file_limit"]
    for level, heading in (("D3", "## Method"), ("D4", "## 8. Contract clauses (v0.3)")):
        root = tmp_path / level
        info = build_sandbox.build(level, "antigravity", root)
        assert info["instruction_files"] == ["AGENTS.md", "GEMINI.md"]
        first, second = (root / "AGENTS.md").read_bytes(), (root / "GEMINI.md").read_bytes()
        assert len(first) <= limit and len(second) <= limit
        assert second.decode("utf-8").startswith(heading + "\n")
        assert len(build_levels.level_texts()[level].encode("utf-8")) > limit   # why it is divided
    # A text below the limit stays one file.
    build_sandbox.build("D2", "antigravity", tmp_path / "D2")
    assert [p.name for p in (tmp_path / "D2").iterdir()] == ["GEMINI.md"]


@pytest.mark.parametrize("platform", OTHER_PLATFORMS)
def test_d4_on_another_platform_is_the_same_framework_with_skills_where_it_looks(tmp_path, platform):
    build_sandbox.build("D4", "claude", tmp_path / "claude")
    build_sandbox.build("D4", platform, tmp_path / "other")
    main, other = _files(tmp_path / "claude"), _files(tmp_path / "other")
    instruction = set(build_sandbox.instruction_file_names("D4", platform))
    # Everything but the instruction file and the place of the skills is byte-identical.
    moved = {name.replace(".claude/skills/", ".agents/skills/", 1): data
             for name, data in main.items() if name != "CLAUDE.md"}
    rest = {name: data for name, data in other.items() if name not in instruction | {"CLAUDE.md"}}
    assert rest == moved
    assert not any(name.startswith(".claude/") for name in other)
    # The skill files point to ../../../CLAUDE.md: the text is there, as a plain file.
    assert other["CLAUDE.md"].decode("utf-8") == build_levels.level_texts()["D4"]
    root = tmp_path / "other"
    for skill in sorted((root / ".agents" / "skills").glob("*/SKILL.md")):
        for rel in re.findall(r"`(\.\./[\w./-]+\.md)`", skill.read_text(encoding="utf-8")):
            assert (skill.parent / rel).resolve().exists(), (skill, rel)


@pytest.mark.parametrize("platform", OTHER_PLATFORMS)
def test_a_skill_script_runs_inside_the_d4_sandbox_of_another_platform(tmp_path, platform):
    build_sandbox.build("D4", platform, tmp_path / "s")
    proc = subprocess.run(
        [sys.executable, "scripts/compute_pet.py", "--ta", "34", "--rh", "65", "--tmrt", "55",
         "--v", "1.2", "--wind-height", "1.1", "--sensor-height", "1.1", "--tmrt-source", "measured"],
        cwd=tmp_path / "s" / ".agents" / "skills" / "pet", capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, proc.stderr[-500:]
    assert json.loads(proc.stdout)["status"] == "ok"


@pytest.mark.parametrize("platform", OTHER_PLATFORMS)
def test_d4v_on_another_platform_differs_in_the_switch_only(tmp_path, platform):
    build_sandbox.build("D4", platform, tmp_path / "on")
    build_sandbox.build("D4-V", platform, tmp_path / "off")
    on, off = _files(tmp_path / "on"), _files(tmp_path / "off")
    assert sorted(on) == sorted(off)
    assert [name for name in on if on[name] != off[name]] == ["src/aso_eval_thermal/config.py"]


def test_nothing_is_written_into_an_existing_sandbox(tmp_path):
    build_sandbox.build("D1", "claude", tmp_path / "s")
    with pytest.raises(build_sandbox.SandboxError, match="never written into"):
        build_sandbox.build("D3", "claude", tmp_path / "s")
    assert (tmp_path / "s" / "CLAUDE.md").read_text(encoding="utf-8") == build_levels.level_texts()["D1"]


def test_the_template_hash_changes_with_any_file(tmp_path):
    a = build_sandbox.manifest("D4", "claude")
    b = build_sandbox.manifest("D4-V", "claude")
    assert a["tree_sha256"] != b["tree_sha256"] and a["n_files"] == b["n_files"]
    assert build_sandbox.manifest("D4", "claude")["tree_sha256"] == a["tree_sha256"]   # deterministic
