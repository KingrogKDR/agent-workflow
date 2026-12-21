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


def describe_tool_call(call):
    args = call.get("args") or {}
    target = args.get("Path") or args.get("CommandLine") or args.get("Pattern") or ""
    return f"{call.get('name', '')}: {str(target)[:200]}"


def turn_summary(transcript_path, limits):
    """Returns (replied_to, request, actions, final) for the latest user turn in an Antigravity transcript."""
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
        "(none)",
    )
    actions, final = [], ""
    for entry in entries[turn_start + 1:]:
        if entry.get("type") != "PLANNER_RESPONSE":
            continue
        actions += [describe_tool_call(call) for call in entry.get("tool_calls") or []]
        if (entry.get("content") or "").strip():
            final = entry["content"]
    request = entries[turn_start]["content"]
    return (
        replied_to[-limits["request"]:],
        request[-limits["request"]:],
        "\n".join(actions[-limits["actions"]:]) or "(none)",
        final[-limits["final"]:],
    )


def run_snapshot(payload):
    if payload.get("invocationNum", 0) != 0:
        print("{}")
        return
    claude_payload = {
        "session_id": payload.get("conversationId", "default"),
        "cwd": payload.get("cwd", os.getcwd()),
    }
    subprocess.run(
        [sys.executable, CHECKS_PATH, "snapshot"],
        input=json.dumps(claude_payload),
        capture_output=True,
        text=True,
    )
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
    if payload.get("continuationActive") or payload.get("terminationReason") in ("USER_CANCELED", "ERROR"):
        print("{}")
        return
    session_id = payload.get("conversationId", "default")
    checks = load_checks_module()
    state = checks.load_state(session_id)
    repo = state.get("repo")
    if not repo or checks.tree_fingerprint(repo) == state.get("fingerprint"):
        print("{}")
        return
    script = checks.declared_checks(repo)
    if script:
        problems = checks.failures([[script, "stop"]], repo)
    else:
        roots = {checks.project_root(p, repo) for p in checks.changed_paths(repo, state.get("head"))} - {None}
        problems = [r for root in sorted(roots) for r in checks.failures(checks.stop_commands(root), root)]
    transcript_path = payload.get("transcriptPath")
    if not problems and transcript_path and os.path.exists(transcript_path):
        summary = turn_summary(transcript_path, checks.REVIEW_LIMITS)
        if summary:
            problems = ["Not finished: " + gap for gap in checks.review_completion(*summary)]
    if problems and state.get("blocks", 0) < checks.MAX_STOP_BLOCKS:
        state["blocks"] = state.get("blocks", 0) + 1
        checks.save_state(session_id, state)
        print(json.dumps({
            "decision": "continue",
            "reason": "The work is not done. Fix the cause, or tell the user why you can't:\n\n" + "\n\n".join(problems),
        }))
        return
    state.update(fingerprint=checks.tree_fingerprint(repo), blocks=0)
    checks.save_state(session_id, state)
    print("{}")


MODES = {"snapshot": run_snapshot, "file": run_file, "stop": run_stop}


def main():
    mode = sys.argv[1]
    payload = json.load(sys.stdin)
    MODES[mode](payload)


if __name__ == "__main__":
    main()
