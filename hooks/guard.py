#!/usr/bin/env python3
"""PreToolUse guard: denies destructive git commands and asks the user before shortcuts land.

Reads the hook payload on stdin and prints a permission decision, or nothing to let the call through.
Rules come from CLAUDE.md (Root cause): a shortcut is the user's call, so it surfaces as a prompt.
"""
import fnmatch
import json
import os
import re
import subprocess
import sys

DENIED_COMMANDS = [
    (r"--no-verify\b", "skips the repo's hooks"),
    (r"\bgit\s+reset\b[^|;&]*--hard\b", "discards uncommitted work"),
    (r"\bgit\s+checkout\b[^|;&]*\s--\s+\.(\s|$)|\bgit\s+checkout\s+\.(\s|$)", "discards uncommitted work"),
    (r"\bgit\s+restore\b(?![^|;&]*--staged)[^|;&]*\s\.(\s|$)", "discards uncommitted work"),
    (r"\bgit\s+clean\b[^|;&]*\s-[a-zA-Z]*f", "deletes untracked files"),
]
GIT = r"\bgit\s+(?:-C\s+(?P<dir>\S+)\s+)?"
FORCE_PUSH = re.compile(GIT + r"push\b[^|;&]*(\s--force(-with-lease)?\b|\s-[a-zA-Z]*f\b|\s\+\S)")
COMMIT = re.compile(GIT + r"commit\b")
CD = re.compile(r"(?:^|[;&|]\s*)cd\s+(\S+)")

PROSE_EXTENSIONS = {".md", ".txt", ".rst"}
UNLINKED_TODO = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b(?!\(#\d+\)|\(https?://)")
SHORTCUT_MARKERS = {
    ".ts": r":\s*any\b|\bas\s+any\b|<any>|@ts-ignore|@ts-expect-error|eslint-disable",
    ".tsx": r":\s*any\b|\bas\s+any\b|<any>|@ts-ignore|@ts-expect-error|eslint-disable",
    ".js": r"@ts-ignore|eslint-disable",
    ".py": r"#\s*type:\s*ignore|#\s*noqa|except[^:\n]*:\s*\n?\s*pass\b",
    ".go": r"//\s*nolint",
    ".rs": r"#\[allow\(",
}
TEST_FILE = re.compile(r"(^|/)(tests?/|__tests__/)|[._-](test|spec)\.\w+$|_test\.go$|(^|/)test_\w+\.py$")
TEST_SHORTCUTS = r"\.skip\(|\bx(it|describe)\(|\.only\(|@pytest\.mark\.skip|\bt\.Skip\(|\bsleep\(|time\.sleep\(|setTimeout\("
ASSERTION = re.compile(r"\b(assert\w*|expect|require\.\w+|t\.(Error|Fatal)\w*)\b")


def warn(context):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": context}}))
    sys.exit(0)


def outside_scope(path):
    """True when the repo has an approved plan scope (`.scratch/scope`, one glob per line) that misses this file."""
    directory = os.path.dirname(os.path.abspath(path))
    while not os.path.isdir(directory):  # A new file may sit in folders the edit creates.
        directory = os.path.dirname(directory)
    repo = git(directory, "rev-parse", "--show-toplevel")
    scope_file = os.path.join(repo, ".scratch", "scope") if repo else ""
    if not os.path.exists(scope_file):
        return False
    relative = os.path.relpath(os.path.abspath(path), repo)
    globs = [line.strip() for line in open(scope_file) if line.strip()]
    return not any(fnmatch.fnmatch(relative, g) for g in globs)


def decide(decision, reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": reason,
    }}))
    sys.exit(0)


def git(cwd, *args):
    result = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def default_branch(cwd):
    origin_head = git(cwd, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if origin_head:
        return origin_head.split("/", 1)[1]
    return "main" if git(cwd, "rev-parse", "--verify", "--quiet", "main") else "master"


def check_command(command, cwd):
    for pattern, why in DENIED_COMMANDS:
        if re.search(pattern, command):
            decide("deny", f"Blocked by guard: this command {why}. Ask the user to run it themselves if it is really needed.")
    push = FORCE_PUSH.search(command)
    if push:
        repo = repo_of(push, command, cwd)
        target = default_branch(repo)
        on_default = git(repo, "branch", "--show-current") == target
        if on_default or re.search(rf"[\s:+]{re.escape(target)}(\s|$)", command):
            decide("deny", f"Blocked by guard: force-push to the default branch `{target}`.")
    commit = COMMIT.search(command)
    if commit:
        repo = repo_of(commit, command, cwd)
        allowed = git(repo, "config", "--get", "guard.commitToDefault") == "allow"
        if not allowed and git(repo, "branch", "--show-current") == default_branch(repo):
            decide("ask", "Commit on the default branch: approve, or have the agent branch first.")


def repo_of(match, command, cwd):
    """Where a matched git command runs: its `-C <dir>`, else the last `cd <dir>` before it, else the session's cwd."""
    cds = CD.findall(command[:match.start()])
    target = match.group("dir") or (cds[-1] if cds else "")
    return os.path.join(cwd, os.path.expanduser(target.strip("'\""))) if target else cwd


def added_text(tool_name, tool_input):
    """Returns (before, after) for the part of the file the call changes."""
    if tool_name == "Write":
        path = tool_input["file_path"]
        before = open(path).read() if os.path.exists(path) else ""
        return before, tool_input["content"]
    if tool_name == "MultiEdit":
        edits = tool_input["edits"]
        return "\n".join(e["old_string"] for e in edits), "\n".join(e["new_string"] for e in edits)
    return tool_input["old_string"], tool_input["new_string"]


def count(pattern, text):
    return len(re.findall(pattern, text))


def check_edit(tool_name, tool_input):
    path = tool_input["file_path"]
    extension = os.path.splitext(path)[1]
    if extension in PROSE_EXTENSIONS:
        return
    before, after = added_text(tool_name, tool_input)
    findings = []
    if count(UNLINKED_TODO, after) > count(UNLINKED_TODO, before):
        findings.append("a TODO without an issue link (write `TODO(#<n>): ...` after the user approves the shortcut)")
    markers = SHORTCUT_MARKERS.get(extension)
    if markers and count(markers, after) > count(markers, before):
        findings.append("a type or lint suppression")
    if TEST_FILE.search(path):
        if count(TEST_SHORTCUTS, after) > count(TEST_SHORTCUTS, before):
            findings.append("a skipped, focused or sleeping test")
        if count(ASSERTION, after) < count(ASSERTION, before):
            findings.append("fewer assertions")
    if findings:
        decide("ask", "Possible shortcut (CLAUDE.md, Root cause): " + "; ".join(findings) + ". Approve only if the full fix costs more than the problem.")


def check_scope(path):
    if outside_scope(path):
        warn(f"{path} is outside the approved plan's scope (.scratch/scope). If the plan was wrong, stop and re-plan with the user; if the file belongs, add it to the scope and say so.")


def main():
    payload = json.load(sys.stdin)
    tool_input = payload["tool_input"]
    if payload["tool_name"] == "Bash":
        check_command(tool_input["command"], payload["cwd"])
    else:
        check_edit(payload["tool_name"], tool_input)
        check_scope(tool_input["file_path"])


main()
