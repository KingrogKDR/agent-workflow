#!/usr/bin/env python3
"""Antigravity adapter for ~/.claude/hooks/checks.py (PreInvocation, PostToolUse, Stop)."""
import importlib.util
import json
import os
import subprocess
import sys

CHECKS_PATH = os.path.expanduser("~/.claude/hooks/checks.py")


def load_checks_module():
    spec = importlib.util.spec_from_file_location("claude_checks", CHECKS_PATH)
    module = importlib.util.module_from_spec(spec)
    # Prevent top-level MODES[...] execution when importing by temporarily overriding sys.argv.
    saved_argv = sys.argv
    try:
        sys.argv = [CHECKS_PATH, "snapshot"]
        sys.stdin = open(os.devnull)
        spec.loader.exec_module(module)
    except Exception:
        pass
    finally:
        sys.argv = saved_argv
    return module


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
