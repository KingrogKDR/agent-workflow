"""Tests for the OpenCode stop adapter (checks_opencode.py)."""
import importlib.util
import os
import pathlib
import subprocess
import tempfile
import unittest

ADAPTER_DIR = os.path.dirname(os.path.abspath(__file__))


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


checks_opencode = load_module("checks_opencode", os.path.join(ADAPTER_DIR, "checks_opencode.py"))


def make_repo(path):
    os.makedirs(path)
    subprocess.run(["git", "init", "-q", "-b", "main", path], check=True)
    subprocess.run(["git", "-C", path, "commit", "-q", "--allow-empty", "-m", "init"], check=True)


class StopTest(unittest.TestCase):
    def test_continue_then_final_then_noop(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, "repo")
            make_repo(repo)
            checks = checks_opencode.load_checks_module()
            session_id = f"test-opencode-stop-{os.getpid()}"
            self.addCleanup(lambda: os.unlink(checks.state_path(session_id)))
            checks.snapshot({"session_id": session_id, "cwd": repo})
            pathlib.Path(repo, "notes.txt").write_text("changed\n")
            checks.review_completion = lambda *summary: ["forgot tests"]

            payload = {
                "session_id": session_id,
                "request": "add feature",
                "replied_to": "(none)",
                "actions": "(none)",
                "final": "done",
            }
            first = checks_opencode.evaluate(payload, checks)
            self.assertEqual(first.get("decision"), "continue")
            self.assertIn("forgot tests", first.get("reason", ""))

            second = checks_opencode.evaluate(payload, checks)
            self.assertEqual(second.get("decision"), "final")
            self.assertIn("forgot tests", second.get("reason", ""))

            self.assertEqual(checks_opencode.evaluate(payload, checks), {})


if __name__ == "__main__":
    unittest.main()
