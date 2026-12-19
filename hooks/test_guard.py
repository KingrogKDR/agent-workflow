"""Runs guard.py as the harness does, a payload on stdin, and checks its decision for each command shape."""
import json
import os
import subprocess
import tempfile
import unittest

GUARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "guard.py")


def decision(command, cwd):
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": cwd})
    out = subprocess.run(["python3", GUARD], input=payload, capture_output=True, text=True, check=True).stdout
    return json.loads(out)["hookSpecificOutput"]["permissionDecision"] if out else "allow"


def make_repo(path, branch="main"):
    os.makedirs(path)
    subprocess.run(["git", "init", "-q", "-b", "main", path], check=True)
    subprocess.run(["git", "-C", path, "commit", "-q", "--allow-empty", "-m", "init"], check=True)
    if branch != "main":
        subprocess.run(["git", "-C", path, "checkout", "-q", "-b", branch], check=True)


class GuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cache = os.path.expanduser("~/.cache")  # Outside /tmp, which the guard leaves unchecked.
        os.makedirs(cache, exist_ok=True)
        cls.tmp = tempfile.TemporaryDirectory(dir=cache)
        cls.scratch = tempfile.TemporaryDirectory()
        cls.throwaway = os.path.join(cls.scratch.name, "repo")
        make_repo(cls.throwaway)
        root = cls.tmp.name
        cls.main = os.path.join(root, "main")
        cls.exempt = os.path.join(root, "exempt")
        cls.feature = os.path.join(root, "feature")
        cls.spaced = os.path.join(root, "with space")
        make_repo(cls.main)
        make_repo(cls.exempt)
        make_repo(cls.feature, branch="feat")
        make_repo(cls.spaced)
        subprocess.run(["git", "-C", cls.exempt, "config", "guard.commitToDefault", "allow"], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        cls.scratch.cleanup()

    def assertDecisions(self, cases):
        for command, cwd, want in cases:
            with self.subTest(command=command, cwd=os.path.basename(cwd)):
                self.assertEqual(decision(command, cwd), want)

    def test_commit_on_default_branch_asks_unless_the_repo_allows_it(self):
        self.assertDecisions([
            ("git commit -m x", self.main, "ask"),
            ("git commit -m x", self.exempt, "allow"),
            ("git commit -m x", self.feature, "allow"),
            ("git -c user.name=x commit -m y", self.main, "ask"),
            ("git --no-pager commit -m y", self.main, "ask"),
        ])

    def test_commit_is_judged_in_the_repo_it_runs_in(self):
        self.assertDecisions([
            (f"cd {self.exempt} && git commit -m x", self.main, "allow"),
            (f"cd {self.main} && git commit -m x", self.exempt, "ask"),
            (f"git -C {self.exempt} commit -m x", self.main, "allow"),
            (f"git -C {self.main} commit -m x", self.exempt, "ask"),
            (f"git -C '{self.spaced}' commit -m x", self.exempt, "ask"),
            (f"cd '{self.spaced}' && git commit -m x", self.exempt, "ask"),
            ("cd .. && cd main && git commit -m x", self.exempt, "ask"),
            (f"cd {os.path.dirname(self.main)} && git -C main commit -m x", self.exempt, "ask"),
            (f"(cd {self.main} && git commit -m x)", self.exempt, "ask"),
            (f"(cd {self.exempt}) && git commit -m x", self.main, "ask"),
            (f"pushd {self.main} && git commit -m x", self.exempt, "ask"),
            (f"git commit -m x && git -C {self.main} commit -m y", self.exempt, "ask"),
            (f"bash -c 'cd {self.main} && git commit -m x'", self.exempt, "ask"),
            ("git commit -m 'cd elsewhere; git status'", self.exempt, "allow"),
        ])

    def test_commit_in_an_unresolvable_directory_asks(self):
        self.assertDecisions([
            ("cd $REPO && git commit -m x", self.exempt, "ask"),
            ("cd - && git commit -m x", self.exempt, "ask"),
            ("cd /nonexistent && git commit -m x", self.exempt, "ask"),
        ])

    def test_force_push_to_the_default_branch_is_denied_everywhere(self):
        self.assertDecisions([
            ("git push --force", self.main, "deny"),
            ("git push --force", self.exempt, "deny"),
            ("git push --force origin main", self.feature, "deny"),
            ("git push origin +main", self.feature, "deny"),
            (f"git -C {self.main} push -f", self.feature, "deny"),
            (f"cd {self.main} && git push --force-with-lease", self.feature, "deny"),
            ("git push -f", self.feature, "allow"),
            ("git push origin feat", self.feature, "allow"),
        ])

    def test_destructive_commands_are_denied(self):
        hard = "--" + "hard"
        self.assertDecisions([
            (f"git reset {hard}", self.feature, "deny"),
            (f"git -C {self.feature} reset {hard} HEAD~1", self.main, "deny"),
            ("git checkout -- .", self.feature, "deny"),
            ("git checkout .", self.feature, "deny"),
            ("git restore .", self.feature, "deny"),
            ("git restore --staged --worktree .", self.feature, "deny"),
            ("git clean -fd", self.feature, "deny"),
            ("git -c core.x=y clean --force", self.feature, "deny"),
            ("git commit --no-" + "verify -m x", self.feature, "deny"),
            ("git restore --staged .", self.feature, "allow"),
            ("git checkout feat", self.feature, "allow"),
            ("git status && ls", self.feature, "allow"),
        ])

    def test_shell_shapes_an_agent_writes(self):
        hard, skip = "--" + "hard", "--no-" + "verify"
        fresh = os.path.join(os.path.dirname(self.main), "fresh")
        subprocess.run(["git", "init", "-q", "-b", "main", fresh], check=True)
        self.assertDecisions([
            ("git commit -F - <<'EOF'\ndon't do it\nEOF", self.exempt, "allow"),
            ("git commit -F - <<'EOF'\ngit push --force is blocked\nEOF", self.exempt, "allow"),
            (f"cat <<EOF\ngit reset {hard}\n{skip}\nEOF", self.exempt, "allow"),
            ("git commit -m \"$(cat <<'EOF'\nfix: don't break\nEOF\n)\"", self.exempt, "allow"),
            ("git commit -m \"$(cat <<'EOF'\nfix\nEOF\n)\"", self.main, "ask"),
            ("ls >/dev/null 2>&1 && git commit -m x", self.main, "ask"),
            ("env A=1 git commit -m x", self.main, "ask"),
            ("sudo -u me git commit -m x", self.main, "ask"),
            ("if true; then git commit -m x; fi", self.main, "ask"),
            (f"bash -lc 'git -C {self.main} commit -m x'", self.exempt, "ask"),
            (f"(cd {self.exempt})&&git commit -m x", self.main, "ask"),
            (f"git reset \\\n {hard}", self.feature, "deny"),
            (f"git --git-dir={self.main}/.git commit -m x", self.exempt, "ask"),
            ("echo \"$(git commit -m x)\"", self.main, "ask"),
            ("tee >(git commit -m x)", self.main, "ask"),
            ("xargs git commit -m x", self.exempt, "ask"),
            ("git commit -m x", fresh, "ask"),
            (f"cd -- {self.exempt} && git commit -m x", self.main, "allow"),
            ("git checkout ./", self.feature, "deny"),
            ("git commit -n -m x", self.feature, "deny"),
            ("git commit -am 'no -n here'", self.feature, "allow"),
            ("git push -f origin HEAD:refs/heads/main", self.feature, "deny"),
            ("git push --force --all", self.feature, "deny"),
            ("git push --force origin feat", self.main, "allow"),
            ("git clean -nfd", self.feature, "allow"),
            (f"echo {skip}", self.feature, "allow"),
            ("g=git; $g commit -m x", self.exempt, "ask"),
            ("echo $HOME", self.exempt, "allow"),
        ])

    def test_anything_under_tmp_is_left_alone(self):
        hard = "--" + "hard"
        self.assertDecisions([
            ("git commit -m x", self.throwaway, "allow"),
            (f"git reset {hard}", self.throwaway, "allow"),
            ("git push --force origin main", self.throwaway, "allow"),
            (f"git -C {self.throwaway} reset {hard}", self.main, "allow"),
            (f"git -C {self.feature} reset {hard}", self.throwaway, "deny"),
            (f"cd {self.main} && git commit -m x", self.throwaway, "ask"),
        ])

    def test_reported_review_shapes(self):
        hard, skip = "--" + "hard", "--no-" + "verify"
        self.assertDecisions([
            (f"# tidy up\ngit reset {hard}", self.feature, "deny"),
            (f"git status # note\ngit reset {hard}", self.feature, "deny"),
            ("# save\ngit add -A\ngit commit -m x", self.main, "ask"),
            (f"git commit -m 'docs: explain `git reset {hard}`'", self.exempt, "allow"),
            (f"git commit -m 'use $(git reset {hard})'", self.exempt, "allow"),
            (f"git commit -m '{skip}'", self.exempt, "allow"),
            (f"cd {self.main} && echo \"$(git commit -m x)\"", self.exempt, "ask"),
            (f"echo x | xargs -I{{}} sh -c 'git reset {hard}'", self.feature, "ask"),
            ("git push -f origin 'refs/heads/*:refs/heads/*'", self.feature, "deny"),
            ("git log --format=%H -n 5", self.main, "allow"),
            ("git checkout -b feat2", self.feature, "allow"),
            ("git push -u origin feat", self.feature, "allow"),
            (f"bash -c 'echo \"$(git reset {hard})\"'", self.feature, "deny"),
            (f"bash -c 'echo `git reset {hard}`'", self.feature, "deny"),
            ("bash -c '$g commit -m x'", self.main, "ask"),
            (f"git -C $HOME/x reset {hard}", self.throwaway, "deny"),
            (f"find {self.feature} -exec git reset {hard} \\;", self.throwaway, "ask"),
            (f"echo x | xargs sh -c 'git reset {hard}'", self.throwaway, "ask"),
            ("git commit -mnote", self.feature, "allow"),
            ('git commit -m"nothing"', self.feature, "allow"),
            ("git commit -nm x", self.feature, "deny"),
            ("find . -name '*.py' | xargs grep -n git", self.feature, "allow"),
            ("find . -name git -type d", self.feature, "allow"),
            ("xargs env git status", self.feature, "ask"),
            ("xargs -r timeout 5 git status", self.feature, "ask"),
            ("find . -exec env git status {} ;", self.feature, "ask"),
            ("xargs --max-args 1 git status", self.feature, "ask"),
            ("xargs --null git status", self.feature, "ask"),
            ("xargs --null grep git", self.feature, "allow"),
            ("parallel -j 4 git status ::: a", self.feature, "ask"),
            ("watch -d git status", self.feature, "ask"),
            ("xargs -n1 grep git", self.feature, "allow"),
            ("parallel --halt now,fail=1 --bar git status ::: x", self.feature, "ask"),
            ("xargs --foo x --bar git status", self.feature, "ask"),
            ("xargs --verbose grep git", self.feature, "allow"),
            ("watch -n1 -- git status", self.feature, "ask"),
        ])

    def test_unparseable_git_command_asks(self):
        self.assertDecisions([
            ("git commit -m 'unclosed", self.feature, "ask"),
            ("echo 'unclosed", self.feature, "allow"),
        ])


if __name__ == "__main__":
    unittest.main()
