#!/usr/bin/env python3
"""Antigravity PreToolUse adapter for ~/.claude/hooks/guard.py."""
import json
import os
import subprocess
import sys

GUARD_PATH = os.path.expanduser("~/.claude/hooks/guard.py")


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


def main():
    payload = json.load(sys.stdin)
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
    out = result.stdout.strip()
    if not out:
        print("{}")
        return
    hook_out = json.loads(out).get("hookSpecificOutput") or {}
    if "permissionDecision" in hook_out:
        print(json.dumps({
            "decision": hook_out["permissionDecision"],
            "reason": hook_out.get("permissionDecisionReason", ""),
        }))
        return
    if "additionalContext" in hook_out:
        print(json.dumps({
            "decision": "ask",
            "reason": hook_out["additionalContext"],
        }))
        return
    print("{}")


if __name__ == "__main__":
    main()
