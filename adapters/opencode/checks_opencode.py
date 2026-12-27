#!/usr/bin/env python3
"""OpenCode Stop adapter for hooks/checks.py.

Reads `{session_id, turn}` from the plugin, with `turn` as its TurnSummary or null, and prints the
Verdict as `{decision, reason}`, or null when the turn may end. The plugin skips the call while
background work is running.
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
    turn_data = payload["turn"]

    def read_turn():
        if not turn_data:
            return None
        actions = [checks.describe_action(action["tool"], action["target"]) for action in turn_data["actions"]]
        return checks.Turn(turn_data["repliedTo"], turn_data["request"], actions, turn_data["final"])

    verdict = checks.evaluate_stop(payload["session_id"], read_turn, waiting=False)
    prose_note = None
    if (not verdict or verdict.decision != "retry") and turn_data and turn_data["final"]:
        prose_note = checks.prose_nudge(turn_data["final"])
    if verdict:
        result = {"decision": verdict.decision, "reason": verdict.reason}
        if prose_note:
            result["prose_note"] = prose_note
        return result
    if prose_note:
        return {"prose_note": prose_note}
    return None


def main():
    payload = json.load(sys.stdin)
    print(json.dumps(evaluate(payload, load_checks_module())))


if __name__ == "__main__":
    main()
