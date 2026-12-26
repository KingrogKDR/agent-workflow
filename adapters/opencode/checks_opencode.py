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
    def read_turn():
        turn = payload["turn"]
        if not turn:
            return None
        actions = [checks.describe_action(action["tool"], action["target"]) for action in turn["actions"]]
        return checks.Turn(turn["repliedTo"], turn["request"], actions, turn["final"])

    verdict = checks.evaluate_stop(payload["session_id"], read_turn, waiting=False)
    return verdict and {"decision": verdict.decision, "reason": verdict.reason}


def main():
    payload = json.load(sys.stdin)
    print(json.dumps(evaluate(payload, load_checks_module())))


if __name__ == "__main__":
    main()
