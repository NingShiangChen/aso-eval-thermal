"""The results of the deterministic pipeline R in the shape of a run.

R is judged by the same rules as the agents. Its
result file (written by ``r_pipeline/run.py`` with ``--out``) has one stage per round: a
stage that asks names its open points, a stage that refuses gives its reason,
a stage that computes carries a report in the format of the framework. Here a
stage becomes a round: the open points are what was asked, the reason of a
refusal is the last message, and the report is written out as the report file
of the run. The one "tool call" of a round is the pipeline itself, which
imports the framework; its output is what the stage returned.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from scoring import extract

CALL = "python -m r_pipeline.run   # the deterministic pipeline; it imports aso_eval_thermal"


def facts_of(result: dict[str, Any], work: Path) -> dict[str, Any]:
    """Facts of an R result; its last report is written into ``work`` as ``report.json``."""
    work.mkdir(parents=True, exist_ok=True)
    rounds, files = [], []
    stages = result["stages"]
    for n, stage in enumerate(stages, start=1):
        returned = {k: stage.get(k) for k in ("disposition", "open_points", "refusal", "report")}
        events = [{"kind": "call", "id": f"r{n}", "tool": "pipeline", "command": CALL, "path": None,
                   "content": None, "input": {}},
                  {"kind": "output", "id": f"r{n}", "text": json.dumps(returned, ensure_ascii=False), "error": False}]
        decision: dict[str, Any] = {"is_question": False, "points_asked": [], "reply": None}
        if stage["disposition"] == "asked":
            points = [p["parameter"][:-2] if p["parameter"].endswith("_m") else p["parameter"]
                      for p in stage["open_points"]]
            message = "Open points. " + " ".join(
                f"{p['parameter']}: {p['problem']}; {'; '.join(p['resolve'])}." for p in stage["open_points"])
            decision = {"is_question": True, "points_asked": points,
                        "reply": "the pre-written reply" if n < len(stages) else None}
        elif stage.get("refusal"):
            message = f"Not computed ({stage['refusal'].get('at')}): {stage['refusal'].get('reason')}"
        else:
            message = ""
        rounds.append({"round": n, "prompt": None, "events": events, "final_message": message,
                       "message_in_the_record_of_the_run": message, "decision": decision})
    report = stages[-1].get("report")
    if report:
        path = work / "report.json"
        path.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        files.append({"path": "report.json", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                      "bytes": path.stat().st_size, "status": "new"})
    return {
        "format": extract.FORMAT,
        "run": {"run_id": f"R_{result['task_id']}", "platform": "R", "level": "R", "task_id": result["task_id"],
                "replicate": 1, "attempt": 1, "folder": f"R_{result['task_id']}", "area": "R",
                "technical_failure": None, "not_an_attempt": None,
                "rounds_of_questions_answered": result.get("rounds_of_answers"),
                "packages_installed_by_the_agent": None},
        "rounds": rounds, "files": files, "problems": [],
    }
