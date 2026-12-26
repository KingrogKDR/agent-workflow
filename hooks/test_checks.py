"""Tests the stop decision in checks.py: when a turn may end, and which gaps send the agent back."""
import json
import os
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

import checks

REVIEW = "Skill: code-review"
EDIT = "Edit: /repo/app.py"
COMMIT = "Bash: cd /repo && git commit -qm x"


def turn(*actions, request="add it"):
    return checks.Turn("", request, list(actions), "done")


class MissingReviewTest(unittest.TestCase):
    def test_review_rule(self):
        cases = [
            ("never reviewed", turn(EDIT, COMMIT), True),
            ("reviewed", turn(EDIT, REVIEW), False),
            ("commit after the review", turn(EDIT, REVIEW, COMMIT), True),
            ("fixes reviewed", turn(EDIT, REVIEW, EDIT, REVIEW), False),
            ("fixes of the second review", turn(EDIT, REVIEW, EDIT, REVIEW, EDIT), False),
            ("one review read as several files", turn(EDIT, "read_file: /s/code-review/SKILL.md", "read_file: /s/code-review/SMELLS.md", EDIT), True),
            ("prose after the review", turn(EDIT, REVIEW, "Edit: /repo/STATE.md"), False),
            ("the user ran the review", turn(EDIT, request="/code-review main"), False),
        ]
        for name, judged, missing in cases:
            with self.subTest(name):
                self.assertEqual(bool(checks.missing_review(judged, checks.MIN_REVIEWED_LINES)), missing)

    def test_trivial_change_needs_no_review(self):
        self.assertEqual(checks.missing_review(turn(EDIT), checks.MIN_REVIEWED_LINES - 1), [])


class ClaudeTurnTest(unittest.TestCase):
    def test_a_background_notification_does_not_start_a_turn(self):
        def entry(kind, content, **extra):
            return json.dumps({"type": kind, "message": {"content": content}, **extra})
        edit = {"type": "tool_use", "name": "Edit", "input": {"file_path": "/repo/app.py"}}
        lines = [entry("user", "add it"), entry("assistant", [edit]),
                 entry("user", "<task-notification>done</task-notification>", origin={"kind": "task-notification"}),
                 entry("assistant", [{"type": "text", "text": "done"}])]
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl") as transcript:
            transcript.write("\n".join(lines))
            transcript.flush()
            judged = checks.claude_turn(transcript.name)
        self.assertEqual((judged.request, judged.actions), ("add it", [EDIT]))


class EvaluateStopTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = directory.name
        subprocess.run(["git", "init", "-q", self.repo], check=True)
        subprocess.run(["git", "-C", self.repo, "commit", "-q", "--allow-empty", "-m", "init"], check=True)
        self.session = f"test-checks-{os.getpid()}"
        self.addCleanup(lambda: os.unlink(checks.state_path(self.session)))
        checks.snapshot({"session_id": self.session, "cwd": self.repo})

    def judge(self, waiting=False, gaps=()):
        with mock.patch.object(checks, "review_completion", return_value=list(gaps)):
            return checks.evaluate_stop(self.session, lambda: turn(EDIT), waiting)

    def test_unchanged_repo_ends(self):
        self.assertIsNone(self.judge(gaps=["never asked"]))

    def test_background_work_defers_the_verdict(self):
        pathlib.Path(self.repo, "a.py").write_text("x = 1\n" * checks.MIN_REVIEWED_LINES)
        self.assertIsNone(self.judge(waiting=True))
        self.assertEqual(self.judge().decision, "retry")

    def test_code_that_was_already_there_needs_no_review(self):
        pathlib.Path(self.repo, "old.py").write_text("x = 1\n" * checks.MIN_REVIEWED_LINES)
        checks.snapshot({"session_id": self.session, "cwd": self.repo})
        pathlib.Path(self.repo, "notes.md").write_text("changed")
        self.assertIsNone(self.judge())

    def test_rewriting_uncommitted_code_needs_a_review(self):
        old = pathlib.Path(self.repo, "old.py")
        old.write_text("x = 1\n" * checks.MIN_REVIEWED_LINES)
        checks.snapshot({"session_id": self.session, "cwd": self.repo})
        old.write_text("y = 2\n" * checks.MIN_REVIEWED_LINES)
        self.assertEqual(self.judge().decision, "retry")

    def test_a_dangling_link_does_not_break_the_snapshot(self):
        pathlib.Path(self.repo, ".#a.py").symlink_to("nowhere")
        checks.snapshot({"session_id": self.session, "cwd": self.repo})
        self.assertIsNone(self.judge())

    def test_a_changed_binary_file_counts_no_lines(self):
        clip = pathlib.Path(self.repo, "clip.ts")
        clip.write_bytes(b"\0\1")
        subprocess.run(["git", "-C", self.repo, "add", "clip.ts"], check=True)
        subprocess.run(["git", "-C", self.repo, "commit", "-qm", "clip"], check=True)
        clip.write_bytes(b"\0\2")
        self.assertIsNone(self.judge())

    def test_one_retry_then_gives_up(self):
        pathlib.Path(self.repo, "notes.md").write_text("changed")
        self.assertEqual(self.judge(gaps=["gap"]).decision, "retry")
        self.assertEqual(self.judge(gaps=["gap"]).decision, "give_up")
        self.assertIsNone(self.judge(gaps=["gap"]))


if __name__ == "__main__":
    unittest.main()
