#!/usr/bin/env python3
"""Antigravity adapter for hooks/checks.py (PreInvocation, PostToolUse, Stop)."""
import importlib.util
import json
import os
import subprocess
import sys

CHECKS_PATH = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hooks", "checks.py")
)


def load_checks_module():
    spec = importlib.util.spec_from_file_location("agent_workflow_checks", CHECKS_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_turn(transcript_path, checks):
    """The latest user turn in an Antigravity transcript, or None without one."""
    with open(transcript_path) as transcript:
        entries = [json.loads(line) for line in transcript if line.strip()]
    user_turns = [
        i for i, e in enumerate(entries)
        if e.get("type") == "USER_INPUT" and e.get("source") == "USER_EXPLICIT" and (e.get("content") or "").strip()
    ]
    if not user_turns:
        return None
    turn_start = user_turns[-1]
    replied_to = next(
        (e["content"] for e in reversed(entries[:turn_start])
         if e.get("type") == "PLANNER_RESPONSE" and (e.get("content") or "").strip()),
        "",
    )
    actions, final = [], ""
    for entry in entries[turn_start + 1:]:
        if entry.get("type") != "PLANNER_RESPONSE":
            continue
        for call in entry.get("tool_calls") or []:
            args = call.get("args") or {}
            raw = args.get("Path") or args.get("CommandLine") or args.get("Pattern") or ""
            # Antigravity transcripts JSON-encode tool arg values as strings; compact ones truncate long values without a closing quote.
            if isinstance(raw, str) and raw.startswith('"') and raw.endswith('"'):
                try:
                    target = json.loads(raw)
                except json.JSONDecodeError as error:
                    raise ValueError(f"decode tool arg for {call.get('name', '')} in {transcript_path}: {error}") from error
            else:
                target = raw
            actions.append(checks.describe_action(call.get("name", ""), target))
        if (entry.get("content") or "").strip():
            final = entry["content"]
    return checks.Turn(replied_to, entries[turn_start]["content"], actions, final)


def run_snapshot(payload):
    if payload.get("invocationNum", 0) != 0:
        print("{}")
        return
    session_id = payload.get("conversationId", "default")
    checks = load_checks_module()
    checks.snapshot({"session_id": session_id, "cwd": payload.get("cwd", os.getcwd())})
    note = checks.consume_prose_note(session_id)
    if note:
        print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": note}}]}))
        return
    print("{}")


def run_file(payload):
    args = (payload.get("toolCall") or {}).get("args") or {}
    path = args.get("Path")
    if not path:
        print("{}")
        return
    result = subprocess.run(
        [sys.executable, CHECKS_PATH, "file"],
        input=json.dumps({"tool_input": {"file_path": path}}),
        capture_output=True,
        text=True,
    )
    out = result.stdout.strip()
    if out:
        data = json.loads(out)
        if data.get("decision") == "block" and data.get("reason"):
            print(json.dumps({"overwriteResult": data["reason"]}))
            return
    print("{}")


def run_stop(payload):
    if payload.get("terminationReason") in ("USER_CANCELED", "ERROR"):
        print("{}")
        return
    session_id = payload.get("conversationId", "default")
    waiting = payload.get("fullyIdle") is False
    checks = load_checks_module()
    cached_turn = []

    def get_turn():
        if not cached_turn:
            path = payload.get("transcriptPath")
            cached_turn.append(read_turn(path, checks) if path else None)
        return cached_turn[0]

    verdict = None
    if not payload.get("continuationActive"):
        verdict = checks.evaluate_stop(session_id, get_turn, waiting=waiting)
    retry = bool(verdict and verdict.decision == "retry")
    if not retry and not waiting:
        turn = get_turn()
        if turn and turn.final:
            checks.record_prose_note(session_id, turn.final)
    print(json.dumps({"decision": "continue", "reason": verdict.reason} if retry else {}))


MODES = {"snapshot": run_snapshot, "file": run_file, "stop": run_stop}


def main():
    mode = sys.argv[1]
    payload = json.load(sys.stdin)
    MODES[mode](payload)


if __name__ == "__main__":
    main()
