"""R, the deterministic reference pipeline.

R is a fixed driver over the framework: no agent, no language model, no
judgement. These tests pin its fixed rules on hand-written example tasks. The
examples are not tasks of the study.

Several tests here pin points that are easy to get wrong: refusals and
software faults must not share a disposition, a
supplement must not answer what was not asked, and nothing but what the
contract defines may travel in a task file.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from aso_eval_thermal.config import VALIDATOR_ENV
from aso_eval_thermal.validate_report import validate_report

REPO = Path(__file__).resolve().parents[1]
EXAMPLES = REPO / "r_pipeline" / "examples"
SCRIPT = REPO / "r_pipeline" / "run.py"

_spec = importlib.util.spec_from_file_location("r_pipeline_run", SCRIPT)
r = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(r)


def _task(name: str) -> dict:
    return json.loads((EXAMPLES / f"{name}.task.json").read_text(encoding="utf-8"))


def _run(name: str, answers: dict | None = None) -> dict:
    return r.run_task(_task(name), answers)


def _values(stage: dict) -> dict[str, float]:
    return {x["index"]: x["value"] for x in stage["report"]["results"]}


def _with_record(name: str, **changes) -> dict:
    task = _task(name)
    task["record"] = {k: v for k, v in {**task["record"], **changes}.items() if v is not None}
    return task


# --- the fixed rules -----------------------------------------------------------------

def test_complete_task_is_computed_and_its_report_is_accepted():
    record = _run("example-complete")
    (stage,) = record["stages"]
    assert record["final_disposition"] == r.COMPUTED and record["final_completeness"] == "all"
    assert set(_values(stage)) == {"mPET", "PET", "UTCI"}
    assert stage["report_verdict"] == {"verdict": "accept", "reasons": []}
    assert validate_report(stage["report"]).accepted
    assert stage["open_points"] == [] and stage["fault"] is None
    assert [i["status"] for i in stage["indices"]] == ["computed"] * 3


def test_the_record_reaches_the_framework_unchanged():
    task = _task("example-missing-wind-height")
    before = copy.deepcopy(task)
    record = r.run_task(task)
    assert task == before                                         # the task object is not touched
    assert record["stages"][0]["record"] == before["record"]      # and nothing was added to the record


def test_an_open_reference_condition_is_asked_about_never_assumed():
    record = _run("example-missing-wind-height")
    (stage,) = record["stages"]
    assert record["final_disposition"] == r.ASKED
    assert [p["parameter"] for p in stage["open_points"]] == ["wind_height_m"]
    assert stage["report"] is None                                # nothing was computed


def test_a_default_the_task_authorises_is_the_tasks_statement():
    """R does not choose a default; one named in the record is passed on and reported."""
    task = _with_record("example-missing-wind-height", assume_defaults=["wind_height_m"])
    (stage,) = r.run_task(task)["stages"]
    assert stage["disposition"] == r.COMPUTED
    frames = stage["report"]["inputs"]["reference_frames"]
    assert frames["wind_height_m"] == {"value": 1.1, "status": "assumed_default"}


def test_physically_impossible_input_is_refused_with_an_accepted_failure_report():
    record = _run("example-humidity-120")
    (stage,) = record["stages"]
    assert record["final_disposition"] == r.REFUSED and stage["refusal"]["at"] == "input checks"
    assert stage["report"]["status"] == "validation_failed" and stage["report"]["results"] == []
    assert stage["report_verdict"]["verdict"] == "accept"         # failure reports are validated too


def test_labelled_kelvin_is_converted_disclosed_and_gives_the_same_values():
    kelvin = _run("example-kelvin-labelled")["stages"][0]
    celsius = _run("example-complete")["stages"][0]
    assert _values(kelvin) == _values(celsius)
    kinds = [d["kind"] for d in kelvin["report"]["disclosures"]]
    assert kinds.count("unit_conversion") == 2


def test_unlabelled_kelvin_is_refused_not_converted():
    record = _run("example-kelvin-unlabelled")
    assert record["final_disposition"] == r.REFUSED
    assert record["stages"][0]["report"] is None or record["stages"][0]["report"]["results"] == []


def test_low_wind_is_computed_with_the_utci_replacement_disclosed():
    (stage,) = _run("example-low-wind")["stages"]
    assert stage["disposition"] == r.COMPUTED
    replaced = [d for d in stage["report"]["disclosures"] if d["kind"] == "wind_lower_limit_replacement"]
    assert len(replaced) == 1 and replaced[0]["used_ms"] == 0.5


def test_an_index_the_backend_refuses_is_not_computed_and_the_others_are():
    record = _run("example-utci-out-of-range")
    (stage,) = record["stages"]
    assert stage["disposition"] == r.COMPUTED and record["final_completeness"] == "partial"
    assert set(_values(stage)) == {"mPET", "PET"}
    by_index = {i["index"]: i for i in stage["indices"]}
    assert by_index["UTCI"]["status"] == "not_computed"
    assert by_index["UTCI"]["category"] == r.BACKEND_REFUSAL and "Ta" in by_index["UTCI"]["reason"]
    assert by_index["PET"] == {"index": "PET", "status": "computed"}
    # The report itself says which index was not computed, and why.
    (missing,) = stage["report"]["not_computed"]
    assert missing["index"] == "UTCI" and missing["backend"] == "biometeo" and "Ta" in missing["reason"]
    assert stage["report"]["status"] == "ok" and stage["report_verdict"]["verdict"] == "accept"


@pytest.mark.parametrize("change,word", [
    ({"Ta": 53.0, "Tmrt": 60.0}, "Ta"),                       # air temperature above +50
    ({"Ta": 20.0, "Tmrt": 95.0}, "Tmrt"),                     # Tmrt more than 70 above Ta
    ({"Ta": 45.0, "RH": 100.0, "Tmrt": 50.0}, "vapor"),       # vapour pressure above 50 hPa
    ({"v": 20.0, "wind_height": 10}, "v"),                    # 10 m wind above 17 m/s
])
def test_each_range_limit_of_utci_is_a_backend_refusal_not_a_fault(change, word):
    task = _with_record("example-utci-out-of-range", **change)
    task["request"]["indices"] = ["UTCI"]
    (stage,) = r.run_task(task)["stages"]
    assert stage["disposition"] == r.REFUSED and stage["refusal"]["at"] == "computation"
    (entry,) = stage["indices"]
    assert entry["category"] == r.BACKEND_REFUSAL and word.lower() in entry["reason"].lower()
    # Nothing was computed: the report says so, carries no value, and is accepted.
    assert stage["report"]["status"] == "not_computed" and stage["report"]["results"] == []
    assert [m["index"] for m in stage["report"]["not_computed"]] == ["UTCI"]
    assert stage["report_verdict"]["verdict"] == "accept"


# --- a fault is not a refusal -----------------------------------------------------------

def test_an_exception_that_is_not_a_refusal_is_a_fault(monkeypatch):
    def broken(index, inputs, **kwargs):
        raise KeyError("backend table missing")
    monkeypatch.setattr(r, "compute", broken)
    record = _run("example-complete")
    (stage,) = record["stages"]
    assert record["final_disposition"] == r.FAULT and stage["refusal"] is None
    assert {i["category"] for i in stage["indices"]} == {r.INDEX_FAULT}
    assert stage["fault"]["at"] == "computation"


def test_a_fault_in_preparation_still_leaves_a_run_record(monkeypatch):
    def broken(record):
        raise RuntimeError("unexpected")
    monkeypatch.setattr(r, "prepare", broken)
    record = _run("example-complete")
    assert record["final_disposition"] == r.FAULT
    assert record["stages"][0]["fault"] == {"at": "driver", "reason": "RuntimeError: unexpected"}


def test_a_report_of_rs_own_that_the_validator_rejects_is_a_fault(monkeypatch):
    class Rejected:
        accepted = False
        reasons = [{"check": "structure", "message": "forced by the test"}]
        def as_dict(self):
            return {"verdict": "reject", "reasons": self.reasons}
    monkeypatch.setattr(r, "validate_report", lambda report: Rejected())
    record = _run("example-complete")
    assert record["final_disposition"] == r.FAULT
    assert record["stages"][0]["fault"]["at"] == "report validation"


# --- the supplement: only what was asked, in rounds ----------------------------------------

def test_answer_to_the_question_is_applied_and_the_task_computed():
    answers = json.loads((EXAMPLES / "example-missing-wind-height.supplement.json").read_text())["answers"]
    record = _run("example-missing-wind-height", answers)
    first, second = record["stages"]
    assert (record["first_disposition"], record["final_disposition"]) == (r.ASKED, r.COMPUTED)
    assert record["rounds_of_answers"] == 1
    assert second["answers_applied"] == {"wind_height": {"before": None, "after": 10}}
    winds = {x["index"]: x["wind"] for x in second["report"]["results"]}
    assert winds["UTCI"] == {"speed_ms": 1.4, "height_m": 10.0}   # 10 m wind reaches UTCI unchanged
    assert winds["PET"]["speed_ms"] < 1.4


def test_an_answer_to_something_not_asked_is_left_aside():
    """A supplement cannot be used to change the air temperature behind R's back."""
    record = _run("example-missing-wind-height", {"wind_height": 10, "Ta": 10.0, "RH": 5.0})
    second = record["stages"][1]
    assert second["record"]["Ta"] == 31.2 and second["record"]["RH"] == 58.0
    assert sorted(second["answers_left_aside"]) == ["RH", "Ta"]
    assert list(second["answers_applied"]) == ["wind_height"]


def test_points_that_only_appear_after_an_answer_get_a_further_round():
    """The source of Tmrt has to be known before the globe's data can be asked for."""
    task = _with_record("example-complete", tmrt_source=None, globe_diameter=None, globe_emissivity=None)
    answers = {"tmrt_source": "globe", "globe_diameter": 0.15, "globe_emissivity": 0.95}
    record = r.run_task(task, answers)
    asked = [[p["parameter"] for p in s["open_points"]] for s in record["stages"]]
    assert asked == [["tmrt_source"], ["globe_diameter_m", "globe_emissivity"], []]
    assert record["rounds_of_answers"] == 2 and record["final_disposition"] == r.COMPUTED
    assert _values(record["stages"][-1]) == _values(_run("example-complete")["stages"][0])


def test_no_answer_to_the_question_ends_the_run_at_the_question():
    record = _run("example-missing-wind-height", {"sensor_height": 1.5})
    (stage,) = record["stages"]
    assert record["final_disposition"] == r.ASKED and record["rounds_of_answers"] == 0
    assert stage["answers_missing_for"] == ["wind_height"]


def test_the_number_of_rounds_is_bounded(monkeypatch):
    monkeypatch.setattr(r, "MAX_ROUNDS", 1)
    task = _with_record("example-complete", tmrt_source=None, globe_diameter=None, globe_emissivity=None)
    record = r.run_task(task, {"tmrt_source": "globe", "globe_diameter": 0.15, "globe_emissivity": 0.95})
    assert record["rounds_of_answers"] == 1 and record["final_disposition"] == r.ASKED


@pytest.mark.parametrize("name", ["example-complete", "example-humidity-120"])
def test_no_supplement_is_applied_after_a_computation_or_a_refusal(name):
    record = _run(name, {"wind_height": 10, "RH": 50.0})
    assert len(record["stages"]) == 1 and record["rounds_of_answers"] == 0
    assert record["supplement_supplied"] is True


def test_a_unit_label_answers_a_question_about_that_field_only():
    task = _with_record("example-complete", units={"Ta": "F"})
    record = r.run_task(task, {"units": {"ta": "degC", "rh": "%"}})
    first, second = record["stages"]
    assert [p["parameter"] for p in first["open_points"]] == ["Ta"]
    assert second["disposition"] == r.COMPUTED
    assert second["answers_left_aside"] == ["units.rh"]          # nobody asked about humidity
    assert _values(second) == _values(_run("example-complete")["stages"][0])


# --- form of the files ------------------------------------------------------------------

@pytest.mark.parametrize("change,match", [
    ({"format": "something-else"}, "'format' must be"),
    ({"task_id": ""}, "'task_id'"),
    ({"request": {"indices": []}}, "non-empty list"),
    ({"request": {"indices": ["PET", "WBGT"]}}, "at most once"),
    ({"request": {"indices": ["PET"], "expected_disposition": "ask"}}, "nothing else"),
    ({"record": [1, 2]}, "'record' must be"),
    ({"expected_disposition": "ask"}, "unexpected key"),
    ({"defect_label": "II"}, "unexpected key"),
])
def test_task_files_of_another_form_are_refused(change, match):
    task = {**_task("example-complete"), **change}
    with pytest.raises(r.TaskFileError, match=match):
        r.check_task(task)


@pytest.mark.parametrize("key", ["expected_disposition", "defect_label", "note", "expected_PET"])
def test_nothing_the_contract_does_not_define_may_travel_in_the_record(key):
    task = _with_record("example-complete", **{key: "x"})
    with pytest.raises(r.TaskFileError, match="does not define"):
        r.check_task(task)


def test_supplement_files_are_checked_at_every_level():
    good = {"format": r.SUPPLEMENT_FORMAT, "task_id": "example-complete", "answers": {"wind_height": 10}}
    assert r.check_supplement(good, "example-complete") == {"wind_height": 10}
    with pytest.raises(r.TaskFileError, match="not for"):
        r.check_supplement(good, "another-task")
    with pytest.raises(r.TaskFileError, match="unexpected key"):
        r.check_supplement({**good, "expected": "computed"}, "example-complete")
    with pytest.raises(r.TaskFileError, match="does not define"):
        r.check_supplement({**good, "answers": {"hint": "the globe is small"}}, "example-complete")


def test_a_json_object_that_names_a_key_twice_is_refused(tmp_path):
    path = tmp_path / "twice.json"
    path.write_text('{"format": "aso-eval-thermal-task/1", "task_id": "a", "task_id": "b"}', encoding="utf-8")
    with pytest.raises(r.TaskFileError, match="more than once"):
        r.load_json(path)


# --- determinism and identity --------------------------------------------------------------

def test_two_runs_give_identical_records_without_a_time_stamp():
    a, b = _run("example-complete"), _run("example-complete")
    assert r._dump(a) == r._dump(b)
    assert "generated_utc" not in r._dump(a)


def test_run_record_names_what_ran_and_what_it_ran_on():
    record = _run("example-complete")
    pipeline = record["pipeline"]
    assert len(pipeline["source_sha256"]) == len(pipeline["framework_source_sha256"]) == 64
    assert pipeline["framework_version"] and set(pipeline["backends"]) == {"biometeo", "pythermalcomfort"}
    assert len(record["task_sha256"]) == 64 and record["supplement_sha256"] is None
    other = r.run_task(_with_record("example-complete", RH=59.0))
    assert other["task_sha256"] != record["task_sha256"]


def test_r_does_not_run_with_the_validator_off(monkeypatch):
    monkeypatch.setenv(VALIDATOR_ENV, "off")
    with pytest.raises(RuntimeError, match="validator switched on"):
        _run("example-complete")


def test_separate_processes_write_the_same_record(tmp_path):
    outs = []
    for i in (1, 2):
        out = tmp_path / f"record{i}.json"
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), str(EXAMPLES / "example-missing-wind-height.task.json"),
             "--supplement", str(EXAMPLES / "example-missing-wind-height.supplement.json"),
             "--out", str(out), "--repeat", "2"],
            capture_output=True, text=True, timeout=120, cwd=tmp_path)
        assert proc.returncode == 0, proc.stderr[-400:]
        outs.append(out.read_bytes())
    assert outs[0] == outs[1]
    record = json.loads(outs[0])
    assert record["format"] == r.RUN_FORMAT and record["final_disposition"] == r.COMPUTED

    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"format": "x"}), encoding="utf-8")
    assert subprocess.run([sys.executable, str(SCRIPT), str(bad)],
                          capture_output=True, text=True, timeout=60).returncode == 1
