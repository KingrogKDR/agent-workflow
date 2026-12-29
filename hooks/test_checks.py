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

    def write(self, name, lines=checks.MIN_REVIEWED_LINES):
        path = pathlib.Path(self.repo, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x = 1\n" * lines)
        return path

    def commit(self, name):
        subprocess.run(["git", "-C", self.repo, "add", name], check=True)
        subprocess.run(["git", "-C", self.repo, "commit", "-qm", "add"], check=True)
        checks.snapshot({"session_id": self.session, "cwd": self.repo})

    def failing_checks(self):
        script = self.write(".claude/checks.sh")
        script.write_text("#!/bin/sh\nexit 1\n")
        script.chmod(0o755)
        self.commit(".claude")

    def test_a_turn_of_only_prototype_files_is_not_checked(self):
        self.failing_checks()
        prototypes = [self.write(name) for name in ("prototype-readiness/a.py", "PrototypeBoard.tsx", "prototype_x.py")]
        self.assertIsNone(self.judge(gaps=["no tests"]))
        checks.snapshot({"session_id": self.session, "cwd": self.repo})
        for path in prototypes:
            path.unlink()
        self.assertIsNone(self.judge(gaps=["no tests"]))

    def test_production_code_beside_a_prototype_needs_a_review(self):
        self.write("PrototypeBoard.py")
        self.write("app.py")
        self.assertIn("never reviewed", self.judge().reason)

    def test_a_prototype_is_not_counted_beside_production_code(self):
        self.write("PrototypeBoard.py")
        self.write("app.py", lines=1)
        self.assertIsNone(self.judge())

    def test_a_prototype_edit_after_the_review_needs_no_second_review(self):
        self.write("app.py")
        prototype = self.write("prototype.py")
        with mock.patch.object(checks, "review_completion", return_value=[]):
            self.assertIsNone(checks.evaluate_stop(self.session, lambda: turn(REVIEW, f"Edit: {prototype}"), False))

    def test_a_committed_file_named_prototype_needs_a_review(self):
        self.write("prototype.py", lines=1)
        self.commit("prototype.py")
        self.write("prototype.py", lines=2 * checks.MIN_REVIEWED_LINES)
        self.assertIn("never reviewed", self.judge().reason)

    def test_a_near_miss_name_needs_a_review(self):
        for name in ("myprototypeish.py", "prototypes_of_care.py"):
            with self.subTest(name):
                checks.snapshot({"session_id": self.session, "cwd": self.repo})
                self.write(name)
                self.assertIn("never reviewed", self.judge().reason)

    def test_a_prototype_moved_into_production_needs_a_review(self):
        prototype = self.write("prototype.py")
        checks.snapshot({"session_id": self.session, "cwd": self.repo})
        prototype.rename(prototype.with_name("app.py"))
        self.assertIn("never reviewed", self.judge().reason)

    def test_an_edited_prototype_file_is_not_checked(self):
        self.failing_checks()
        for name, checked in (("prototype.py", False), ("app.py", True)):
            with self.subTest(name), mock.patch("builtins.print") as report:
                checks.check_file({"tool_input": {"file_path": str(self.write(name))}})
                self.assertEqual(report.called, checked)

    def test_one_retry_then_gives_up(self):
        pathlib.Path(self.repo, "notes.md").write_text("changed")
        self.assertEqual(self.judge(gaps=["gap"]).decision, "retry")
        self.assertEqual(self.judge(gaps=["gap"]).decision, "give_up")
        self.assertIsNone(self.judge(gaps=["gap"]))


class CommitStyleTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = directory.name
        self.git("init", "-q", "-b", "main")
        self.session = f"test-commits-{os.getpid()}"
        self.addCleanup(lambda: os.unlink(checks.state_path(self.session)))

    def git(self, *args):
        subprocess.run(["git", "-C", self.repo, *args], check=True, capture_output=True)

    def commit(self, subject, *options):
        self.git("commit", "-q", "--allow-empty", "-m", subject, *options)

    def problems(self, history, *work):
        """What the stop check reports after a turn that ran `work` on a repo with this history."""
        for subject in history:
            self.commit(subject)
        checks.snapshot({"session_id": self.session, "cwd": self.repo})
        for step in work:
            step()
        with mock.patch.object(checks, "review_completion", return_value=[]):
            verdict = checks.evaluate_stop(self.session, lambda: turn(COMMIT), waiting=False)
        return verdict.problems if verdict else []

    def test_reports_only_the_subject_that_breaks_the_style(self):
        found = self.problems(["feat: a", "fix: b"], lambda: self.commit("Tweak things"), lambda: self.commit("fix(app): correct y"))
        self.assertEqual(len(found), 1)
        self.assertIn("Tweak things", found[0])
        self.assertNotIn("correct y", found[0])

    def test_a_finding_survives_a_failing_completion_review(self):
        self.commit("feat: a")
        checks.snapshot({"session_id": self.session, "cwd": self.repo})
        self.commit("Tweak things")
        with mock.patch.object(checks, "review_completion", side_effect=RuntimeError("usage limit")):
            verdict = checks.evaluate_stop(self.session, lambda: turn(COMMIT), waiting=False)
        self.assertEqual(verdict.decision, "retry")

    def test_a_repo_with_another_style_is_left_alone(self):
        self.assertEqual(self.problems(["Add a", "Add b"], lambda: self.commit("Tweak things")), [])

    def test_a_revert_keeps_the_subject_git_gives_it(self):
        self.assertEqual(self.problems(["feat: a"], lambda: self.commit('Revert "feat: a"')), [])

    def test_a_commit_written_before_the_turn_is_left_alone(self):
        self.assertEqual(self.problems(["feat: a"], lambda: self.commit("Old work", "--date=2020-01-01T00:00:00Z")), [])

    def test_a_commit_from_just_before_the_turn_is_left_alone(self):
        self.assertEqual(self.problems(["feat: a", "feat: b", "Tweak things"], lambda: self.commit("fix: c")), [])

    def test_a_pushed_commit_is_left_alone(self):
        self.assertEqual(self.problems(["feat: a"], lambda: self.commit("Tweak things"),
                                       lambda: self.git("update-ref", "refs/remotes/origin/main", "HEAD")), [])


class ProseCheckTest(unittest.TestCase):
    BAD_REPLY = (
        "First point — with an aside (extra detail here). "
        "Second point — another aside (more detail here). "
        "Third point (still more detail) keeps going with plain words today. "
        "Fourth point (even more detail) adds simple words to pass the length limit. "
        "Fifth point keeps every line short and clear for the reader right now."
    )

    def test_prose_issues_and_nudge(self):
        clean_plain = (
            "The build passed on the first run. Two tests failed earlier because the path was wrong. "
            "I fixed the path in the config file. Then I ran the suite again and every test passed. "
            "Nothing else needed a change. You can push the branch when you are ready."
        )
        with_code_and_links = (
            "I updated [checks (v2 — beta)](file:///tmp/a—b/(c).py) to handle this case. "
            "Inline `foo — bar (one) (two) (three) (four)` is ignored in the count. "
            "The fix keeps each step small and easy to read. All checks pass now. "
            "Nothing else changed in the repo. Say if you want to commit.\n\n"
            "```markdown\n**a** **b** **c** **d** — (parens) (again) (and) (more)\n"
            "- one\n- two\n- three\n- four\n- five\n- six\n```"
        )
        long_mean = (
            "The service sends every queued message to the broker before it marks the row as sent in the database. "
            "When the process crashes between those two steps, the next restart reads the same row and sends it again. "
            "Adding a unique message identifier lets every consumer skip duplicates that already arrived from an earlier run. "
            "You should also update the retry metric so operators can spot repeated sends during deploys and network blips."
        )
        high_long_share = (
            "Step one ran. Step two ran. Step three ran. Step four ran. "
            "Step five ran. Step six ran. "
            "This much longer sentence explains in great detail how the worker picks up a pending row from the queue and forwards it along with extra context for downstream consumers. "
            "Another rather long sentence describes what happens when the network drops right after publish before the database transaction commits the status update cleanly for the next retry loop."
        )
        em_dashes = (
            "The hook ran on stop — it saw the reply clearly. "
            "Then it saved a note — for the next user turn. "
            "Nothing blocked the user right away in the chat view. "
            "Every check stays fast and quiet on each run. "
            "The next message sees one short reminder before the model answers. "
            "That keeps the reply clean without paying for another turn."
        )
        parens = (
            "The script checks the reply (after stripping code). "
            "It counts sentences (skipping tables and headings). "
            "It skips short replies (under fifty words). "
            "It saves a note (using atomic replace). "
            "Then the next turn reads it (and deletes it right away). "
            "Nothing runs again during the same turn at all. "
            "Clean replies remove any old reminder right away."
        )
        heavy_bold = (
            "The **first** change fixed the **parser** bug in the **config** loader. "
            "The **second** change removed an unused **flag** from the runner. "
            "Every test in the suite passed after both edits landed. "
            "Nothing else in the repository needed any work at all. "
            "You can review the diff and push the branch when ready."
        )
        bullet_wall = (
            "Done.\n"
            "- Updated the first config file with the new default value.\n"
            "- Updated the second config file to match the same key.\n"
            "- Removed the stale helper function from the old module.\n"
            "- Rewrote two unit tests so they cover the new path.\n"
            "- Checked the linter output and confirmed zero warnings remained.\n"
            "- Ran the full test suite and confirmed every check passed."
        )
        short_list = (
            "The build is green again after fixing the parser and updating the config.\n\n"
            "- Fixed the empty key check.\n"
            "- Updated the default timeout.\n"
            "- Added one regression test.\n\n"
            "All existing tests pass without any other changes. "
            "Nothing else in the repo was touched. "
            "Let me know if you want to commit."
        )
        cases = [
            ("clean plain", clean_plain, None),
            ("short reply", "Done — one very long line that stays well under fifty words total.", None),
            ("code and links ignored", with_code_and_links, None),
            ("short list in prose", short_list, None),
            ("long mean", long_mean, "average sentence length"),
            ("high long share", high_long_share, "ran over 25 words"),
            ("em dashes", em_dashes, "em dashes"),
            ("parenthetical clutter", parens, "parenthetical asides"),
            ("heavy bolding", heavy_bold, "bold spans"),
            ("bullet wall", bullet_wall, "bullet lines"),
            ("leaked thinking short", "Wait — should I also update the notes?", "leaked internal thinking"),
            ("leaked tool call", "Done. Let me call update_steps now.", "leaked internal thinking"),
            ("leaked forgot call", "I forgot to call `update_steps` in this turn.", "leaked internal thinking"),
        ]
        for name, reply, expected in cases:
            with self.subTest(name):
                nudge = checks.prose_nudge(reply)
                if expected is None:
                    self.assertEqual(checks.prose_issues(reply), [])
                    self.assertIsNone(nudge)
                else:
                    self.assertIn(expected, "; ".join(checks.prose_issues(reply)))
                    self.assertIsNotNone(nudge)
                    self.assertIn(expected, nudge)

    def test_record_and_consume_prose_note(self):
        with tempfile.TemporaryDirectory() as state_dir, mock.patch.object(checks, "STATE_DIR", state_dir):
            session = "prose-session"
            checks.record_prose_note(session, self.BAD_REPLY)
            first = checks.consume_prose_note(session)
            self.assertIsNotNone(first)
            self.assertIn("em dashes", first)
            self.assertIsNone(checks.consume_prose_note(session))

            checks.record_prose_note(session, self.BAD_REPLY)
            checks.record_prose_note(session, "Short clean reply.")
            self.assertIsNone(checks.consume_prose_note(session))


class DeterministicToolsTest(unittest.TestCase):
    def test_file_and_stop_commands_cover_languages_and_fallbacks(self):
        with tempfile.TemporaryDirectory() as root:
            which = lambda name: f"/bin/{name}" if name in {"ruff", "ty", "biome", "oxlint", "golangci-lint"} else None
            with mock.patch("checks.shutil.which", side_effect=which):
                ts_path = os.path.join(root, "app.ts")
                self.assertEqual(
                    checks.file_commands(root, ts_path),
                    [["/bin/biome", "check", "--write", ts_path], ["/bin/oxlint", ts_path]],
                )
                pathlib.Path(root, "pyproject.toml").write_text("[project]\nname = 'demo'\n")
                self.assertEqual(
                    checks.stop_commands(root),
                    [["/bin/ruff", "check", "."], ["/bin/ty", "check"]],
                )
                pathlib.Path(root, "pyproject.toml").unlink()
                pathlib.Path(root, "package.json").write_text('{"scripts": {"test": "bun test"}}')
                self.assertEqual(
                    checks.stop_commands(root),
                    [["npm", "run", "test"], ["/bin/oxlint", "."]],
                )
                pathlib.Path(root, "package.json").unlink()
                pathlib.Path(root, "go.mod").write_text("module demo\n")
                self.assertIn(["golangci-lint", "run"], checks.stop_commands(root))
                pathlib.Path(root, "go.mod").unlink()
                pathlib.Path(root, "Cargo.toml").write_text("[package]\nname = 'demo'\n")
                self.assertEqual(
                    checks.stop_commands(root),
                    [["cargo", "clippy", "--all-targets", "--", "-D", "warnings"], ["cargo", "test"]],
                )


if __name__ == "__main__":
    unittest.main()
