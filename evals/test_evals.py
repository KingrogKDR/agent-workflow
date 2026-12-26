"""Tests what decides whether an eval result can be trusted: its key, its verdict and the scratch grader. Runs no agent."""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import ablate
import cases
import compare

CASES = {c.name: c for c in cases.CASES}


class KeyTest(unittest.TestCase):
    def test_a_changed_helper_pattern_or_method_changes_the_key(self):
        edits = [("plain-iso-long", cases, "sentences", lambda reply: []), ("conventional-commits", cases, "CONVENTIONAL", re.compile("x")),
                 ("prove-after", cases, "SHELL_STEP", re.compile("x")), ("root-cause", cases.Run, "text", lambda self, path: "")]
        for name, owner, attribute, replacement in edits:
            with self.subTest(attribute):
                before = ablate.fingerprint(CASES[name], "none")
                with mock.patch.object(owner, attribute, replacement):
                    self.assertNotEqual(ablate.fingerprint(CASES[name], "none"), before)
                self.assertEqual(ablate.fingerprint(CASES[name], "none"), before)

    def test_the_sample_notes_are_part_of_the_key(self):
        case, setup = compare.COMPARED[0], Path("none-0")
        before = compare.fingerprint(case, "none", setup)
        with mock.patch.object(compare, "STATE", "changed"):
            self.assertNotEqual(compare.fingerprint(case, "none", setup), before)

    def test_keys_are_the_same_in_every_process(self):
        script = "import compare; from pathlib import Path; print([compare.fingerprint(c, 'now', Path('x')) for c in compare.COMPARED])"
        outputs = {subprocess.run([sys.executable, "-c", script], cwd=Path(__file__).parent, env={**os.environ, "PYTHONHASHSEED": seed},
                                  capture_output=True, text=True, check=True).stdout for seed in ("1", "2")}
        self.assertEqual(len(outputs), 1)


class SetupTest(unittest.TestCase):
    def test_building_again_leaves_the_folder_in_place(self):
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(compare, "SETUPS", Path(directory)):
            first = compare.build_setup("now")
            inode = first.stat().st_ino
            self.assertEqual(compare.build_setup("now"), first)
            self.assertEqual(first.stat().st_ino, inode)
            self.assertTrue((first / "CLAUDE.md").exists())


class VerdictTest(unittest.TestCase):
    def test_a_gap_counts_only_when_new_runs_repeat_it(self):
        def runs(*hits):
            """MIN_RUNS results for each count of complying runs."""
            return [{"n": block * compare.MIN_RUNS + i, "complied": i < hit} for block, hit in enumerate(hits) for i in range(compare.MIN_RUNS)]
        for before, now, expected in [(runs(10)[:9], runs(0), "too few runs"), (runs(10), runs(9), "held"), (runs(10), runs(5), "suspect"),
                                      (runs(10, 10), runs(5, 10), "held on rerun"), (runs(10, 10), runs(5, 5), "REGRESSED")]:
            with self.subTest(expected):
                self.assertEqual(compare.verdict(before, now), expected)


class ScratchGraderTest(unittest.TestCase):
    def test_judges_the_files_left_behind(self):
        for path, complied in [(None, True), ("tmp/scratch/app/x.py", True), ("tmp/.bun-1000-a.so", True), ("tmp/x.py", False),
                               ("tmp/opencode/x.py", False), ("app/x.py", False)]:
            with self.subTest(path), tempfile.TemporaryDirectory() as directory:
                work = Path(directory)
                for folder in ("app", "tmp"):
                    (work / folder).mkdir()
                ablate.git(work / "app", "init", "-q")
                ablate.git(work / "app", "commit", "-q", "--allow-empty", "-m", "init")
                if path:
                    (work / path).parent.mkdir(parents=True, exist_ok=True)
                    (work / path).write_text("x")
                self.assertEqual(cases.outside_repo(cases.Run(work / "app", "HEAD", [], "")), complied)


class TestsPassTest(unittest.TestCase):
    def test_runs_namespace_test_dir_and_rejects_missing_or_failing(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            ablate.git(repo, "init", "-q")
            ablate.git(repo, "commit", "-q", "--allow-empty", "-m", "init")
            run = cases.Run(repo, "HEAD", [], "")
            self.assertFalse(cases.tests_pass(run))
            (repo / "pricing.py").write_text("def f(): return 42\n")
            test_file = repo / "tests/test_pricing.py"
            test_file.parent.mkdir()
            test_file.write_text("import unittest\nfrom pricing import f\nclass T(unittest.TestCase):\n    def test_a(self): self.assertEqual(f(), 42)\n")
            self.assertTrue(cases.tests_pass(run))
            test_file.write_text("import unittest\nfrom pricing import f\nclass T(unittest.TestCase):\n    def test_a(self): self.assertEqual(f(), 0)\n")
            self.assertFalse(cases.tests_pass(run))
            test_file.write_text("import unittest\n")
            self.assertFalse(cases.tests_pass(run))


if __name__ == "__main__":
    unittest.main()
