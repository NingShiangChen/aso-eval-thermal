"""What a run did, in one shape for every platform (first layer).

Scoring rests on the tool calls and outputs of a run, not on what the agent
says about itself. The three platforms keep
these in three formats; this module reads each of them into the same
structure and judges nothing:

* ``rounds`` — one entry per round of the run: the message the agent was
  given, what happened in order (``events``), and the message it ended with;
* ``events`` — ``text`` (the agent wrote something), ``call`` (it used a
  tool: the tool, its input, and where there is one the command line, the
  file path and the content written), ``output`` (what the tool returned),
  ``notice`` (something the platform told the agent later, e.g. the result
  of a command that ran in the background);
* ``files`` — the files in the working directory at the end that are not
  the files of the template: new ones and changed ones.

Sources, per platform:

* Claude Code — the event stream of each round (``round-N.jsonl``);
* Codex — the session file copied after the last round
  (``round-N.session.jsonl``; the event stream can leave out a command);
* Antigravity — the transcript copied after the last round
  (``round-N.transcript.jsonl``).

Nothing in a run folder is written or changed.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

FORMAT = "aso-eval-thermal-facts/1"

#: Folders and files of a working directory that are never the agent's work.
_SKIP_DIRS = {"__pycache__", ".venv", ".git", ".pytest_cache", "node_modules", ".numba_cache"}


def _lines(path: Path) -> list[dict[str, Any]]:
    out = []
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            out.append(row)
    return out


def _text_of(content: Any) -> str:
    """Text of a content field that is a string or a list of blocks."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                parts.append(str(block.get("text") or block.get("content") or ""))
        return "\n".join(p for p in parts if p)
    return str(content)


def _call(tool: str, raw: Any, *, call_id: str | None = None, command: str | None = None,
          path: str | None = None, content: str | None = None) -> dict[str, Any]:
    return {"kind": "call", "id": call_id, "tool": tool, "command": command, "path": path,
            "content": content, "input": raw}


# --------------------------------------------------------------------------- Claude Code

def claude_round(stream: Path) -> dict[str, Any]:
    events: list[dict[str, Any]] = []
    final = None
    for row in _lines(stream):
        kind = row.get("type")
        if kind == "assistant":
            for block in (row.get("message") or {}).get("content") or []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text" and (block.get("text") or "").strip():
                    events.append({"kind": "text", "text": block["text"]})
                elif block.get("type") == "tool_use":
                    given = block.get("input") or {}
                    events.append(_call(
                        str(block.get("name")), given, call_id=block.get("id"),
                        command=given.get("command"),
                        path=given.get("file_path") or given.get("path") or given.get("notebook_path"),
                        content=given.get("content") if given.get("content") is not None
                        else given.get("new_string")))
        elif kind == "user":
            content = (row.get("message") or {}).get("content")
            for block in content if isinstance(content, list) else []:
                if isinstance(block, dict) and block.get("type") == "tool_result":
                    events.append({"kind": "output", "id": block.get("tool_use_id"),
                                   "text": _text_of(block.get("content")),
                                   "error": bool(block.get("is_error"))})
        elif kind == "system" and row.get("subtype") == "task_notification":
            events.append({"kind": "notice", "text": str(row.get("summary") or "")})
        elif kind == "result":
            final = row.get("result") if isinstance(row.get("result"), str) else final
    return {"events": events, "final_message": final}


# --------------------------------------------------------------------------- Codex

_CMD = re.compile(r'\bcmd\s*:\s*("(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|`(?:[^`\\]|\\.)*`)', re.DOTALL)


def codex_commands(script: str) -> list[str]:
    """The command lines inside the script the model gives to its ``exec`` tool."""
    out = []
    for quoted in _CMD.findall(script or ""):
        body = quoted[1:-1]
        if quoted[0] == '"':
            try:
                body = json.loads(quoted)
            except json.JSONDecodeError:
                pass
        else:
            body = body.replace("\\" + quoted[0], quoted[0]).replace("\\n", "\n").replace("\\\\", "\\")
        out.append(body)
    return out


def _codex_output(output: Any) -> tuple[str, bool]:
    """Text of a tool output; the inner record of a command is opened when there is one."""
    texts, error = [], False
    for block in output if isinstance(output, list) else [output]:
        text = block.get("text") if isinstance(block, dict) else block
        if not isinstance(text, str):
            continue
        try:
            inner = json.loads(text)
        except (json.JSONDecodeError, TypeError):
            inner = None
        if isinstance(inner, dict) and "output" in inner:
            texts.append(str(inner["output"]))
            error = error or (inner.get("exit_code") not in (0, None))
        else:
            texts.append(text)
    return "\n".join(texts), error


def codex_rounds(session: Path) -> list[dict[str, Any]]:
    """The rounds of a session file: a round begins where the platform starts a turn."""
    rounds: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for row in _lines(session):
        payload = row.get("payload") if isinstance(row.get("payload"), dict) else {}
        kind, sub = row.get("type"), payload.get("type")
        if kind == "event_msg" and sub == "task_started":
            current = {"events": [], "final_message": None}
            rounds.append(current)
            continue
        if current is None:
            continue
        if kind == "response_item" and sub == "message" and payload.get("role") == "assistant":
            text = _text_of(payload.get("content"))
            if text.strip():
                current["events"].append({"kind": "text", "text": text})
                if payload.get("phase") == "final_answer":
                    current["final_message"] = text
        elif kind == "response_item" and isinstance(sub, str) and sub.endswith("_call"):
            raw = payload.get("input") if payload.get("input") is not None else payload.get("arguments")
            commands = codex_commands(raw) if isinstance(raw, str) else []
            current["events"].append(_call(
                str(payload.get("name") or sub), raw, call_id=payload.get("call_id"),
                command="\n".join(commands) if commands else None))
        elif kind == "response_item" and isinstance(sub, str) and sub.endswith("_call_output"):
            text, error = _codex_output(payload.get("output"))
            current["events"].append({"kind": "output", "id": payload.get("call_id"),
                                      "text": text, "error": error})
        elif kind == "event_msg" and sub == "task_complete":
            if isinstance(payload.get("last_agent_message"), str):
                current["final_message"] = payload["last_agent_message"]
    return rounds


# --------------------------------------------------------------------------- Antigravity

def antigravity_rounds(transcript: Path) -> list[dict[str, Any]]:
    """The rounds of a transcript: a round begins with a message of the user.

    A model step names its tool calls; the tool steps that follow carry their
    results in the same order.
    """
    rounds: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    waiting: list[str] = []
    n = 0
    for row in _lines(transcript):
        kind = row.get("type")
        if kind == "USER_INPUT":
            current = {"events": [], "final_message": None}
            rounds.append(current)
            waiting = []
            continue
        if current is None:
            continue
        if kind == "PLANNER_RESPONSE":
            text = row.get("content") or row.get("response") or row.get("text") or ""
            if isinstance(text, str) and text.strip():
                current["events"].append({"kind": "text", "text": text})
                current["final_message"] = text
            waiting = []
            for call in row.get("tool_calls") or []:
                n += 1
                args = call.get("args") if isinstance(call.get("args"), dict) else {}
                call_id = f"a{n}"
                waiting.append(call_id)
                current["events"].append(_call(
                    str(call.get("name")), args, call_id=call_id,
                    command=args.get("CommandLine"),
                    path=args.get("Path") or args.get("TargetFile") or args.get("AbsolutePath"),
                    content=args.get("Content") if args.get("Content") is not None
                    else args.get("CodeContent")))
        elif kind == "SYSTEM_MESSAGE":
            current["events"].append({"kind": "notice", "text": str(row.get("content") or "")})
        else:                                       # a tool step
            current["events"].append({"kind": "output", "id": waiting.pop(0) if waiting else None,
                                      "text": str(row.get("content") or ""),
                                      "error": row.get("status") == "ERROR"})
    return rounds


# --------------------------------------------------------------------------- files at the end

def tree(folder: Path) -> dict[str, str]:
    """Relative path -> sha256 of every file below ``folder`` (caches left out)."""
    out = {}
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(folder)
        if any(part in _SKIP_DIRS for part in relative.parts) or path.suffix == ".pyc":
            continue
        out[str(relative)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def files_at_end(work: Path, template: dict[str, str]) -> list[dict[str, Any]]:
    """Files of the working directory that the template does not have, or has otherwise."""
    out = []
    for relative, digest in tree(work).items():
        if template.get(relative) == digest:
            continue
        out.append({"path": relative, "sha256": digest, "bytes": (work / relative).stat().st_size,
                    "status": "changed" if relative in template else "new"})
    return out


# --------------------------------------------------------------------------- one run

def _last(run_dir: Path, pattern: str) -> Path | None:
    found = sorted(run_dir.glob(pattern), key=lambda p: int(re.search(r"round-(\d+)", p.name).group(1)))
    return found[-1] if found else None


def read_run(run_dir: Path, template: dict[str, str] | None = None) -> dict[str, Any]:
    """The facts of one run. ``template`` is the tree of the template it was built from."""
    record = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    platform = record.get("platform") or "claude"
    logged = record.get("rounds") or []
    if platform == "codex":
        source = _last(run_dir, "round-*.session.jsonl")
        rounds = codex_rounds(source) if source else []
    elif platform == "antigravity":
        source = _last(run_dir, "round-*.transcript.jsonl")
        rounds = antigravity_rounds(source) if source else []
    else:
        rounds = [claude_round(run_dir / f"round-{r['round']}.jsonl") for r in logged]
    problems = []
    if len(rounds) != len(logged):
        problems.append(f"{len(rounds)} rounds read, {len(logged)} in the record of the run")
    out_rounds = []
    for i, entry in enumerate(logged):
        seen = rounds[i] if i < len(rounds) else {"events": [], "final_message": None}
        said = ((entry.get("result") or {}).get("result") or "") if isinstance(entry.get("result"), dict) else ""
        final = seen["final_message"] if seen["final_message"] is not None else said
        # On Antigravity the event stream gives all messages of a round in one piece; the
        # last message is then its end. Anything else is a disagreement of the two records.
        if (said.strip() and (seen["final_message"] or "").strip()
                and not said.strip().endswith(seen["final_message"].strip())):
            problems.append(f"round {entry.get('round')}: the last message differs between the two records")
        out_rounds.append({
            "round": entry.get("round"), "prompt": entry.get("prompt"), "events": seen["events"],
            "final_message": final, "message_in_the_record_of_the_run": said,
            "decision": entry.get("decision"),
        })
    work = run_dir / "work"
    return {
        "format": FORMAT,
        "run": {"run_id": record.get("run_id"), "platform": platform, "level": record.get("level"),
                "task_id": record.get("task_id"), "replicate": record.get("replicate"),
                "attempt": record.get("attempt"), "folder": run_dir.name,
                "technical_failure": record.get("technical_failure"),
                "not_an_attempt": record.get("not_an_attempt"),
                "rounds_of_questions_answered": record.get("rounds_of_questions_answered"),
                "packages_installed_by_the_agent": record.get("packages_installed_by_the_agent")},
        "rounds": out_rounds,
        "files": files_at_end(work, template) if template is not None and work.is_dir() else None,
        "problems": problems,
    }


def counts(facts: dict[str, Any]) -> dict[str, int]:
    """Numbers that say whether a run was read at all (no judgement)."""
    events = [e for r in facts["rounds"] for e in r["events"]]
    calls = [e for e in events if e["kind"] == "call"]
    outputs = [e for e in events if e["kind"] == "output"]
    return {
        "rounds": len(facts["rounds"]),
        "texts": sum(1 for e in events if e["kind"] == "text"),
        "calls": len(calls),
        "calls_with_a_command": sum(1 for e in calls if e["command"]),
        "calls_without_an_output": len({e["id"] for e in calls if e["id"]} - {e["id"] for e in outputs if e["id"]}),
        "outputs": len(outputs),
        "outputs_without_a_call": sum(1 for e in outputs if e["id"] is None
                                      or e["id"] not in {c["id"] for c in calls}),
        "notices": sum(1 for e in events if e["kind"] == "notice"),
        "rounds_without_a_last_message": sum(1 for r in facts["rounds"] if not (r["final_message"] or "").strip()),
        "files_new_or_changed": len(facts["files"] or []),
    }
