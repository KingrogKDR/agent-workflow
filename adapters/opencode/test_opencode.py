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
            checks.review_completion = lambda turn: ["forgot tests"]

            payload = {
                "session_id": session_id,
                "turn": {"request": "add feature", "repliedTo": "", "actions": [], "final": "done"},
            }
            first = checks_opencode.evaluate(payload, checks)
            self.assertEqual(first.get("decision"), "retry")
            self.assertIn("forgot tests", first.get("reason", ""))

            second = checks_opencode.evaluate(payload, checks)
            self.assertEqual(second.get("decision"), "give_up")
            self.assertIn("forgot tests", second.get("reason", ""))

            self.assertIsNone(checks_opencode.evaluate(payload, checks))

    def test_prose_note_on_clean_bad_retry_and_give_up(self):
        bad_reply = (
            "First note — with an aside (extra detail here). "
            "Second note — with another aside (more detail here). "
            "Third note (still more detail) continues with simple words today. "
            "Fourth note (even more detail) brings the text well past fifty words total. "
            "Fifth note keeps every line short and clear for the reader right now."
        )
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, "repo")
            make_repo(repo)
            checks = checks_opencode.load_checks_module()
            session_id = f"test-opencode-prose-{os.getpid()}"
            self.addCleanup(lambda: os.unlink(checks.state_path(session_id)))
            checks.snapshot({"session_id": session_id, "cwd": repo})

            def payload(final):
                return {"session_id": session_id, "turn": {"request": "explain", "repliedTo": "", "actions": [], "final": final}}

            self.assertIsNone(checks_opencode.evaluate(payload("Short clean reply."), checks))
            note_only = checks_opencode.evaluate(payload(bad_reply), checks)
            self.assertNotIn("decision", note_only)
            self.assertIn("em dashes", note_only["prose_note"])

            pathlib.Path(repo, "notes.txt").write_text("changed\n")
            checks.review_completion = lambda turn: ["forgot tests"]

            retry = checks_opencode.evaluate(payload(bad_reply), checks)
            self.assertEqual(retry.get("decision"), "retry")
            self.assertNotIn("prose_note", retry)

            give_up = checks_opencode.evaluate(payload(bad_reply), checks)
            self.assertEqual(give_up.get("decision"), "give_up")
            self.assertIn("em dashes", give_up["prose_note"])


if __name__ == "__main__":
    unittest.main()
