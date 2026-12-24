#!/usr/bin/env python3
"""OpenCode Stop adapter for hooks/checks.py.

The plugin supplies the turn summary from the session context; this adapter reuses
checks.py's repo commands and completion review, then reports whether the plugin
should send the agent back or stop with problems still open.
"""
import importlib.util
import json
import os
import sys

CHECKS_PATH = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hooks", "checks.py")
)


def load_checks_module():
    spec = importlib.util.spec_from_file_location("agent_workflow_checks", CHECKS_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def evaluate(payload, checks):
    session_id = payload.get("session_id", "default")
    state = checks.load_state(session_id)
    repo = state.get("repo")
    if not repo or checks.tree_fingerprint(repo) == state.get("fingerprint"):
        return {}
    script = checks.declared_checks(repo)
    if script:
        problems = checks.failures([[script, "stop"]], repo)
    else:
        roots = {checks.project_root(p, repo) for p in checks.changed_paths(repo, state.get("head"))} - {None}
        problems = [r for root in sorted(roots) for r in checks.failures(checks.stop_commands(root), root)]
    if not problems and payload.get("request"):
        summary = (
            payload.get("replied_to", "(none)"),
            payload["request"],
            payload.get("actions") or "(none)",
            payload.get("final") or "",
        )
        problems = ["Not finished: " + gap for gap in checks.review_completion(*summary)]
    if problems and state.get("blocks", 0) < checks.MAX_STOP_BLOCKS:
        state["blocks"] = state.get("blocks", 0) + 1
        checks.save_state(session_id, state)
        return {
            "decision": "continue",
            "reason": "The work is not done (CLAUDE.md, Done means proven). Fix the cause, or tell the user why you can't:\n\n"
            + "\n\n".join(problems),
        }
    state.update(fingerprint=checks.tree_fingerprint(repo), blocks=0)
    checks.save_state(session_id, state)
    if problems:
        return {
            "decision": "final",
            "reason": "Stop checks still fail after the agent's retry; it stopped with them open. Tell the user:\n\n"
            + "\n\n".join(problems),
        }
    return {}


def main():
    payload = json.load(sys.stdin)
    print(json.dumps(evaluate(payload, load_checks_module())))


if __name__ == "__main__":
    main()
