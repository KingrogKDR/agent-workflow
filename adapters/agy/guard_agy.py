#!/usr/bin/env python3
"""Antigravity PreToolUse adapter for hooks/guard.py."""
import json
import os
import subprocess
import sys

GUARD_PATH = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hooks", "guard.py")
)


def translate_tool_call(tool_call):
    name = tool_call.get("name", "")
    args = tool_call.get("args") or {}
    if name == "run_command":
        return "Bash", {"command": args.get("CommandLine", "")}
    if name == "read_file":
        return "Read", {"file_path": args.get("Path", "")}
    if name == "write_file":
        return "Write", {"file_path": args.get("Path", ""), "content": args.get("Content", "")}
    if name == "edit_file":
        path = args.get("Path", "")
        if "Edits" in args and isinstance(args["Edits"], list):
            edits = [
                {"old_string": e.get("Target", ""), "new_string": e.get("Replacement", "")}
                for e in args["Edits"]
            ]
            return "MultiEdit", {"file_path": path, "edits": edits}
        return "Edit", {
            "file_path": path,
            "old_string": args.get("Target", ""),
            "new_string": args.get("Replacement", ""),
        }
    return name, args


def evaluate(payload):
    tool_name, tool_input = translate_tool_call(payload.get("toolCall") or {})
    claude_payload = {
        "tool_name": tool_name,
        "tool_input": tool_input,
        "cwd": payload.get("cwd", os.getcwd()),
    }
    result = subprocess.run(
        [sys.executable, GUARD_PATH],
        input=json.dumps(claude_payload),
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"guard exited {result.returncode}: {result.stderr.strip()}")
    out = result.stdout.strip()
    if not out:
        return {}
    hook_out = json.loads(out).get("hookSpecificOutput") or {}
    # Antigravity has no non-blocking note, and an advisory one is not worth a prompt, so notes are dropped.
    # Antigravity's "ask" yields to cached and auto approvals; "force_ask" forces a prompt.
    if "permissionDecision" in hook_out:
        decision = hook_out["permissionDecision"]
        return {
            "decision": "force_ask" if decision == "ask" else decision,
            "reason": hook_out.get("permissionDecisionReason", ""),
        }
    return {}


def main():
    try:
        print(json.dumps(evaluate(json.load(sys.stdin))))
    except Exception as error:
        # User PreToolUse hooks fail open on error in Antigravity, so catch and force a prompt explicitly.
        print(json.dumps({
            "decision": "force_ask",
            "reason": f"The guard adapter crashed ({type(error).__name__}: {error}), so it could not check this: approve only if it is safe.",
        }))


if __name__ == "__main__":
    main()
