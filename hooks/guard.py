#!/usr/bin/env python3
"""PreToolUse guard: denies destructive git commands and asks the user before shortcuts land.

Reads the hook payload on stdin and prints a permission decision, or nothing to let the call through.
Rules come from CLAUDE.md (Root cause): a shortcut is the user's call, so it surfaces as a prompt.
"""
import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys

OPERATORS = set(";&|()")
SHELLS = {"bash", "sh", "zsh", "fish"}
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env"}
SHORT_FORCE = re.compile(r"^-[a-zA-Z]*f[a-zA-Z]*$")
SKIP_HOOKS = "--no-" + "verify"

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
    """Denies destructive git commands and asks before risky ones, per git invocation and the repo it runs in."""
    try:
        calls = list(invocations(command, cwd))
    except ValueError:
        if re.search(r"\bgit\b", command):
            decide("ask", "The guard could not parse this command, so it cannot check its git calls: approve only if it is safe.")
        return
    asks = [reason for directory, argv in calls for reason in check_call(directory, argv)]
    if asks:
        decide("ask", asks[0])


def invocations(command, cwd):
    """Yields (directory, argv) for each simple command, following cd, pushd, popd and subshells.

    The directory is None once a cd target can't be resolved (a variable, `cd -`, a missing path),
    so callers fail closed instead of checking the wrong repo. `bash -c '...'` is walked recursively.
    """
    lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    current, subshells, pushed, argv = cwd, [], [], []
    for token in list(lexer) + [";"]:
        if not set(token) <= OPERATORS:
            argv.append(token)
            continue
        while argv and re.match(r"^[A-Za-z_]\w*=", argv[0]):
            argv.pop(0)
        if argv and argv[0] in ("cd", "pushd"):
            if argv[0] == "pushd":
                pushed.append(current)
            current = change_directory(current, argv[1:])
        elif argv and argv[0] == "popd":
            current = pushed.pop() if pushed else None
        elif argv and os.path.basename(argv[0]) in SHELLS and "-c" in argv[:-1]:
            script = argv[argv.index("-c") + 1]
            yield from invocations(script, current) if current else [(None, argv)]
        elif argv:
            yield current, argv
        argv = []
        if token == "(":
            subshells.append(current)
        elif token == ")" and subshells:
            current = subshells.pop()


def change_directory(current, args):
    if current is None:
        return None
    target = args[0] if args else "~"
    if target == "-" or "$" in target or "`" in target:
        return None
    path = os.path.normpath(os.path.join(current, os.path.expanduser(target)))
    return path if os.path.isdir(path) else None


def check_call(directory, argv):
    """Denies outright; returns the reasons to ask for. Beyond the hook-skipping flag, only `git` calls are checked."""
    if SKIP_HOOKS in argv:
        decide("deny", f"Blocked by guard: {SKIP_HOOKS} skips the repo's hooks. Ask the user to run it themselves if it is really needed.")
    if os.path.basename(argv[0]) != "git":
        return []
    i, repo = 1, directory
    while i < len(argv) and argv[i].startswith("-"):
        if argv[i] == "-C" and i + 1 < len(argv):
            repo = os.path.join(repo, os.path.expanduser(argv[i + 1])) if repo else None
        i += 2 if argv[i] in GIT_OPTIONS_WITH_VALUE else 1
    if i >= len(argv):
        return []
    sub, args = argv[i], argv[i + 1:]
    keeps_worktree = {"--staged", "-S"} & set(args) and not {"--worktree", "-W"} & set(args)
    discards = (
        (sub == "reset" and "--hard" in args)
        or (sub == "checkout" and "." in args)
        or (sub == "restore" and "." in args and not keeps_worktree)
    )
    if discards:
        decide("deny", "Blocked by guard: this command discards uncommitted work. Ask the user to run it themselves if it is really needed.")
    if sub == "clean" and any(a == "--force" or SHORT_FORCE.match(a) for a in args):
        decide("deny", "Blocked by guard: this command deletes untracked files. Ask the user to run it themselves if it is really needed.")
    resolved = repo is not None and git(repo, "rev-parse", "--git-dir") != ""
    if sub == "push" and any(a.startswith("--force") or SHORT_FORCE.match(a) or a.startswith("+") for a in args):
        if not resolved:
            return ["Force-push from a directory the guard could not resolve: approve only if it does not target the default branch."]
        target = default_branch(repo)
        names_target = any(a.lstrip("+") == target or a.endswith(":" + target) for a in args)
        if names_target or git(repo, "branch", "--show-current") == target:
            decide("deny", f"Blocked by guard: force-push to the default branch `{target}`.")
    if sub == "commit":
        if not resolved:
            return ["Commit in a directory the guard could not resolve: approve, or rerun it from the repo."]
        allowed = git(repo, "config", "--get", "guard.commitToDefault") == "allow"
        if not allowed and git(repo, "branch", "--show-current") == default_branch(repo):
            return ["Commit on the default branch: approve, or have the agent branch first."]
    return []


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
