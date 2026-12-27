"""Tests for the Antigravity hook adapters (guard_agy.py and checks_agy.py)."""
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ADAPTER_DIR = os.path.dirname(os.path.abspath(__file__))
GUARD_AGY = os.path.join(ADAPTER_DIR, "guard_agy.py")


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


checks_agy = load_module("checks_agy", os.path.join(ADAPTER_DIR, "checks_agy.py"))


def run_guard_agy(raw_input):
    result = subprocess.run(
        [sys.executable, GUARD_AGY],
        input=raw_input if isinstance(raw_input, str) else json.dumps(raw_input),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


def make_repo(path):
    os.makedirs(path)
    subprocess.run(["git", "init", "-q", "-b", "main", path], check=True)
    subprocess.run(["git", "-C", path, "commit", "-q", "--allow-empty", "-m", "init"], check=True)


class GuardAgyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        state = os.path.expanduser("~/.local/state")  # Outside /tmp and ~/.cache so the data-loss rules apply.
        os.makedirs(state, exist_ok=True)
        cls.tmp = tempfile.TemporaryDirectory(dir=state)
        cls.repo = os.path.join(cls.tmp.name, "repo")
        make_repo(cls.repo)
        pathlib.Path(cls.repo, "tracked").write_text("work")
        subprocess.run(["git", "-C", cls.repo, "add", "tracked"], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_run_command_decisions(self):
        self.assertEqual(
            run_guard_agy({"toolCall": {"name": "run_command", "args": {"CommandLine": "git status"}}, "cwd": self.repo}),
            {},
        )
        ask = run_guard_agy({"toolCall": {"name": "run_command", "args": {"CommandLine": "cat .env"}}, "cwd": self.repo})
        self.assertEqual(ask.get("decision"), "force_ask")
        deny = run_guard_agy(
            {"toolCall": {"name": "run_command", "args": {"CommandLine": "git reset --hard"}}, "cwd": self.repo}
        )
        self.assertEqual(deny.get("decision"), "deny")

    def test_file_tools_and_notes(self):
        secret = run_guard_agy({
            "toolCall": {"name": "read_file", "args": {"Path": os.path.expanduser("~/.ssh/id_ed25519")}},
            "cwd": self.repo,
        })
        self.assertEqual(secret.get("decision"), "force_ask")

        single_edit = run_guard_agy({
            "toolCall": {
                "name": "edit_file",
                "args": {"Path": os.path.join(self.repo, "a.go"), "Target": "x", "Replacement": "// TODO fix"},
            },
            "cwd": self.repo,
        })
        self.assertEqual(single_edit, {})

    def test_adapter_crash_fails_closed(self):
        out = run_guard_agy("not json")
        self.assertEqual(out.get("decision"), "force_ask")
        self.assertIn("crashed", out.get("reason", ""))


class ChecksAgyTest(unittest.TestCase):
    def read_entries(self, entries):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as handle:
            handle.write("\n".join(json.dumps(e) for e in entries) + "\n")
            transcript_path = handle.name
        self.addCleanup(os.unlink, transcript_path)
        checks = checks_agy.load_checks_module()
        return checks_agy.read_turn(transcript_path, checks), checks, transcript_path

    def test_turn_summary_parses_latest_explicit_user_turn(self):
        entries = [
            {"type": "USER_INPUT", "source": "USER_EXPLICIT", "content": "first request"},
            {"type": "PLANNER_RESPONSE", "content": "first reply"},
            {"type": "USER_INPUT", "source": "USER_EXPLICIT", "content": "second request"},
            {
                "type": "PLANNER_RESPONSE",
                "tool_calls": [
                    {"name": "edit_file", "args": {"Path": "/repo/app.py"}},
                    {"name": "run_command", "args": {"CommandLine": "pytest"}},
                ],
            },
            {"type": "GENERIC", "content": "tool output"},
            {"type": "PLANNER_RESPONSE", "content": "all done"},
        ]
        (replied_to, request, actions, final), _, _ = self.read_entries(entries)

        self.assertEqual(replied_to, "first reply")
        self.assertEqual(request, "second request")
        self.assertIn("edit_file: /repo/app.py", actions)
        self.assertIn("run_command: pytest", actions)
        self.assertEqual(final, "all done")

    def test_quoted_transcript_args_trigger_post_review_check(self):
        entries = [
            {"type": "USER_INPUT", "source": "USER_EXPLICIT", "content": "fix bug"},
            {"type": "PLANNER_RESPONSE", "tool_calls": [
                {"name": "edit_file", "args": {"Path": json.dumps("/repo/app.py")}},
                {"name": "read_file", "args": {"Path": json.dumps("/s/code-review/SKILL.md")}},
                {"name": "edit_file", "args": {"Path": json.dumps("/repo/app.py")}},
                {"name": "run_command", "args": {"CommandLine": json.dumps('echo "hi"')}},
                {"name": "run_command", "args": {"CommandLine": '"echo hi\n<truncated 10 bytes>'}},
            ]},
            {"type": "PLANNER_RESPONSE", "content": "done"},
        ]
        turn, checks, _ = self.read_entries(entries)
        self.assertEqual(turn.actions[0], "edit_file: /repo/app.py")
        self.assertEqual(turn.actions[3], 'run_command: echo "hi"')
        self.assertEqual(turn.actions[4], 'run_command: "echo hi\n<truncated 10 bytes>')
        self.assertTrue(checks.is_edit(turn.actions[0]))
        self.assertTrue(checks.missing_review(turn, checks.MIN_REVIEWED_LINES))

    def test_malformed_quoted_arg_raises_with_context(self):
        entries = [
            {"type": "USER_INPUT", "source": "USER_EXPLICIT", "content": "run"},
            {"type": "PLANNER_RESPONSE", "tool_calls": [
                {"name": "run_command", "args": {"CommandLine": '"a" "b"'}},
            ]},
        ]
        with self.assertRaises(ValueError) as raised:
            self.read_entries(entries)
        self.assertIn("run_command", str(raised.exception))
        self.assertIn(".jsonl", str(raised.exception))

    def test_run_stop_runs_completion_review_when_repo_checks_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, "repo")
            make_repo(repo)
            checks = checks_agy.load_checks_module()
            session_id = f"test-agy-stop-{os.getpid()}"
            transcript_path = os.path.join(tmp, "transcript.jsonl")
            with open(transcript_path, "w") as handle:
                handle.write(json.dumps({"type": "USER_INPUT", "source": "USER_EXPLICIT", "content": "add feature"}) + "\n")
                handle.write(json.dumps({"type": "PLANNER_RESPONSE", "content": "done"}) + "\n")

            checks.snapshot({"session_id": session_id, "cwd": repo})
            state_file = checks.state_path(session_id)
            self.addCleanup(pathlib.Path(state_file).unlink, missing_ok=True)
            with open(os.path.join(repo, "notes.txt"), "w") as handle:
                handle.write("changed\n")

            buf = io.StringIO()
            with mock.patch.object(checks_agy, "load_checks_module", return_value=checks):
                with mock.patch.object(checks, "review_completion", return_value=["forgot tests"]) as review:
                    with contextlib.redirect_stdout(buf):
                        checks_agy.run_stop({"conversationId": session_id, "transcriptPath": transcript_path, "fullyIdle": False})
                    self.assertEqual(json.loads(buf.getvalue()), {})
                    review.assert_not_called()
                    buf = io.StringIO()
                    with contextlib.redirect_stdout(buf):
                        checks_agy.run_stop({"conversationId": session_id, "transcriptPath": transcript_path, "fullyIdle": True})
            out = json.loads(buf.getvalue())
            self.assertEqual(out.get("decision"), "continue")
            self.assertIn("forgot tests", out.get("reason", ""))
            review.assert_called_once()

            # Second stop with continuationActive must not re-block.
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                checks_agy.run_stop(
                    {"conversationId": session_id, "transcriptPath": transcript_path, "continuationActive": True}
                )
            self.assertEqual(json.loads(buf.getvalue()), {})

    def test_prose_note_flows_from_stop_to_next_snapshot(self):
        bad_reply = (
            "First note — with an aside (extra detail here). "
            "Second note — with another aside (more detail here). "
            "Third note (still more detail) continues with simple words today. "
            "Fourth note (even more detail) brings the text well past fifty words total. "
            "Fifth note keeps every line short and clear for the reader right now."
        )
        with tempfile.TemporaryDirectory() as tmp:
            state_dir = os.path.join(tmp, "state")
            work_dir = os.path.join(tmp, "plain-dir")
            os.makedirs(work_dir)
            checks = checks_agy.load_checks_module()
            session_id = f"test-agy-prose-{os.getpid()}"
            transcript_path = os.path.join(tmp, "transcript.jsonl")

            def write_transcript(reply):
                with open(transcript_path, "w") as handle:
                    handle.write(json.dumps({"type": "USER_INPUT", "source": "USER_EXPLICIT", "content": "explain"}) + "\n")
                    handle.write(json.dumps({"type": "PLANNER_RESPONSE", "content": reply}) + "\n")

            def call(fn, payload):
                buf = io.StringIO()
                with mock.patch.object(checks_agy, "load_checks_module", return_value=checks), \
                        mock.patch.object(checks, "STATE_DIR", state_dir), \
                        contextlib.redirect_stdout(buf):
                    fn(payload)
                return json.loads(buf.getvalue())

            write_transcript(bad_reply)
            # Waiting stop must not queue a prose note.
            self.assertEqual(
                call(checks_agy.run_stop, {"conversationId": session_id, "transcriptPath": transcript_path, "fullyIdle": False}),
                {},
            )
            self.assertEqual(
                call(checks_agy.run_snapshot, {"conversationId": session_id, "cwd": work_dir, "invocationNum": 0}),
                {},
            )

            # Finished bad reply lets Stop end quietly and queues one note.
            self.assertEqual(
                call(checks_agy.run_stop, {"conversationId": session_id, "transcriptPath": transcript_path, "fullyIdle": True}),
                {},
            )
            self.assertEqual(
                call(checks_agy.run_snapshot, {"conversationId": session_id, "cwd": work_dir, "invocationNum": 1}),
                {},
            )
            injected = call(checks_agy.run_snapshot, {"conversationId": session_id, "cwd": work_dir, "invocationNum": 0})
            self.assertIn("injectSteps", injected)
            self.assertIn("em dashes", injected["injectSteps"][0]["systemMessage"]["systemMessage"])
            self.assertEqual(
                call(checks_agy.run_snapshot, {"conversationId": session_id, "cwd": work_dir, "invocationNum": 0}),
                {},
            )

            # Clean reply clears any stale queued note; continuationActive still records the final reply.
            call(checks_agy.run_stop, {
                "conversationId": session_id, "transcriptPath": transcript_path, "continuationActive": True, "fullyIdle": True,
            })
            write_transcript("Short clean reply.")
            call(checks_agy.run_stop, {"conversationId": session_id, "transcriptPath": transcript_path, "fullyIdle": True})
            self.assertEqual(
                call(checks_agy.run_snapshot, {"conversationId": session_id, "cwd": work_dir, "invocationNum": 0}),
                {},
            )


if __name__ == "__main__":
    unittest.main()
