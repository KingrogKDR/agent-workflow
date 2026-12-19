#!/usr/bin/env python3
"""PreToolUse guard: denies destructive git commands and asks the user before shortcuts land.

Reads the hook payload on stdin and prints a permission decision, or nothing to let the call through.
Rules come from CLAUDE.md (Root cause): a shortcut is the user's call, so it surfaces as a prompt.
A commit on a repo's default branch asks too, unless the repo sets `git config guard.commitToDefault allow`.

Commands are checked against an agent's mistakes, not deliberate evasion: the guard follows the shell
shapes an agent writes (cd chains, subshells, heredocs, wrappers, `bash -c`) and asks when it can't.
"""
import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys

COMMIT_POLICY = "guard.commitToDefault"
SKIP_HOOKS = "--no-" + "verify"
SHELL_PUNCTUATION = set(";&|()<>")
REDIRECTS = {"<", ">", ">>", "<<", "<<<", ">&", "<&", "&>", "&>>", ">|", "<>"}
HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)(\w+)\1([^\n]*)\n.*?^[ \t]*\2[ \t]*$", re.S | re.M)
ASSIGNMENT = re.compile(r"^[A-Za-z_]\w*=")
KEYWORDS = {"if", "then", "else", "elif", "do", "while", "until", "{", "!", "and", "or", "not", "begin"}
WRAPPERS = {"env", "command", "builtin", "sudo", "time", "nice", "nohup", "exec", "timeout", "stdbuf"}
WRAPPER_OPTIONS_WITH_VALUE = {"-u", "-g", "-n", "-s", "-k", "-C", "-D"}
SHELLS = {"bash", "sh", "zsh", "fish", "dash"}
OPAQUE = {"xargs", "parallel", "watch", "find"}
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env", "--exec-path"}
SHORT_CLUSTER = re.compile(r"^-[a-zA-Z]+$")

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


def default_branches(repo):
    """The branch names this repo treats as default: origin's HEAD, else the usual names and init.defaultBranch."""
    origin_head = git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if origin_head:
        return {origin_head.split("/", 1)[1]}
    return {"main", "master", git(repo, "config", "--get", "init.defaultBranch")} - {""}


def check_command(command, cwd):
    """Denies destructive git calls and asks before risky ones, each judged in the repo it runs in."""
    command = normalize(command)
    try:
        scripts = [command, *substitutions(command)]
        decisions = [d for script in scripts for directory, argv in invocations(script, cwd) for d in check_call(directory, argv)]
    except ValueError:
        if re.search(r"\bgit\b", command):
            decide("ask", "The guard could not parse this command, so it cannot check its git calls: approve only if it is safe.")
        return
    for wanted in ("deny", "ask"):
        reasons = [reason for decision, reason in decisions if decision == wanted]
        if reasons:
            decide(wanted, reasons[0])


def normalize(command):
    """Drops heredoc bodies and line continuations, and turns backticks into `$( )`, so the lexer sees only commands."""
    command = HEREDOC.sub(lambda m: m.group(3), command)
    command = command.replace("\\\n", " ")
    return re.sub(r"`([^`]*)`", r"$( \1 )", command)


def substitutions(command):
    """The script inside every `$( )`, quoted or not, since the lexer keeps a quoted one as a single word."""
    scripts = []
    for start in (m.end() for m in re.finditer(r"\$\(", command)):
        depth, end = 1, start
        while end < len(command) and depth:
            depth += {"(": 1, ")": -1}.get(command[end], 0)
            end += 1
        scripts.append(command[start:end - 1])
    return scripts


def invocations(command, cwd):
    """Yields (directory, argv) for each simple command, following cd, pushd, popd, subshells and shell -c scripts.

    The directory becomes None once a cd target can't be resolved (a variable, `cd -`, a missing path),
    so checks fail closed instead of judging the wrong repo.
    """
    lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    tokens = list(lexer) + [";"]
    current, subshells, pushed, argv, i = cwd, [], [], [], 0
    while i < len(tokens):
        token = tokens[i]
        i += 1
        if token in REDIRECTS:
            i += 1
            continue
        if not set(token) <= SHELL_PUNCTUATION:
            argv.append(token)
            continue
        current, calls = run_simple(strip_prefixes(argv), current, pushed)
        yield from calls
        argv = []
        for char in token:
            if char == "(":
                subshells.append(current)
            elif char == ")" and subshells:
                current = subshells.pop()


def strip_prefixes(argv):
    """Removes leading keywords, assignments and wrappers (`if`, `FOO=1`, `env`, `sudo -u x`), keeping a GIT_DIR override visible."""
    words, i = list(argv), 0
    while i < len(words):
        word = words[i]
        if word in KEYWORDS or ASSIGNMENT.match(word) and not word.startswith(("GIT_DIR=", "GIT_WORK_TREE=")):
            i += 1
        elif os.path.basename(word) in WRAPPERS:
            i += 1
            while i < len(words) and (words[i].startswith("-") or ASSIGNMENT.match(words[i])):
                i += 2 if words[i] in WRAPPER_OPTIONS_WITH_VALUE else 1
            if os.path.basename(word) == "timeout" and i < len(words):
                i += 1
        else:
            break
    return words[i:]


def run_simple(argv, current, pushed):
    """Applies one simple command to the walk: returns the new directory and the calls to check."""
    if not argv:
        return current, []
    name = os.path.basename(argv[0])
    if name in ("cd", "pushd"):
        if name == "pushd":
            pushed.append(current)
        return change_directory(current, [a for a in argv[1:] if a not in ("--", "-P", "-L")]), []
    if name == "popd":
        return (pushed.pop() if pushed else None), []
    if name in SHELLS:
        script = next((argv[j + 1] for j, a in enumerate(argv[:-1]) if re.match(r"^-[a-z]*c[a-z]*$", a)), None)
        if script is not None:
            return current, list(invocations(normalize(script), current))
    if name == "eval":
        return current, list(invocations(normalize(" ".join(argv[1:])), current))
    if name in OPAQUE and any(os.path.basename(a) == "git" for a in argv[1:]):
        return current, [(None, ["git", "<run by " + name + ">"])]
    if argv[0].startswith(("GIT_DIR=", "GIT_WORK_TREE=")):
        return current, [(None, strip_prefixes([a for a in argv if not ASSIGNMENT.match(a)]))]
    return current, [(current, argv)]


def change_directory(current, args):
    if current is None:
        return None
    target = args[0] if args else "~"
    if target == "-" or "$" in target:
        return None
    path = os.path.normpath(os.path.join(current, os.path.expanduser(target)))
    return path if os.path.isdir(path) else None


def parse_git(directory, argv):
    """Splits a git call into (repo, subcommand, args); repo is None when the guard can't tell where it runs."""
    i, repo = 1, directory
    while i < len(argv) and argv[i].startswith("-"):
        name, has_inline, inline = argv[i].partition("=")
        takes_next = name in GIT_OPTIONS_WITH_VALUE and not has_inline
        value = inline if has_inline else (argv[i + 1] if takes_next and i + 1 < len(argv) else "")
        if name == "-C":
            repo = os.path.join(repo, os.path.expanduser(value)) if repo else None
        elif name in ("--git-dir", "--work-tree"):
            repo = None
        i += 2 if takes_next else 1
    if i >= len(argv):
        return repo, None, []
    return repo, argv[i], argv[i + 1:]


def short_flags(args, letters_with_value):
    """The single-letter flags in args, skipping the value a flag like `-m` consumes."""
    flags, skip = set(), False
    for arg in args:
        if skip:
            skip = False
        elif SHORT_CLUSTER.match(arg):
            flags |= set(arg[1:])
            skip = arg[-1] in letters_with_value
    return flags


def check_call(directory, argv):
    """Returns the (decision, reason) pairs one simple command earns."""
    if argv and "$" in argv[0]:
        return [("ask", f"The command name `{argv[0]}` is a variable, so the guard cannot tell what runs: approve only if it is safe.")]
    if not argv or os.path.basename(argv[0]) != "git":
        return []
    repo, sub, args = parse_git(directory, argv)
    if sub is None:
        return []
    if sub.startswith("<run by"):
        return [("ask", f"git {sub[1:-1]}, which the guard cannot follow: approve only if it is safe.")]
    paths = {os.path.normpath(a) for a in args if not a.startswith("-")}
    whole_tree = bool(paths & {".", ".."}) or ":/" in args
    found = []
    if SKIP_HOOKS in args or (sub == "commit" and "n" in short_flags(args, "mFcCt")):
        found.append(("deny", f"Blocked by guard: {SKIP_HOOKS} skips the repo's hooks. Ask the user to run it themselves if it is really needed."))
    flags = short_flags(args, "")
    discards = (
        (sub == "reset" and "--hard" in args)
        or (sub == "checkout" and (whole_tree or "f" in flags or "--force" in args))
        or (sub == "restore" and whole_tree and touches_worktree(args, flags))
    )
    if discards:
        found.append(("deny", "Blocked by guard: this command discards uncommitted work. Ask the user to run it themselves if it is really needed."))
    if sub == "clean" and ("f" in flags or "--force" in args) and not ("n" in flags or "--dry-run" in args):
        found.append(("deny", "Blocked by guard: this command deletes untracked files. Ask the user to run it themselves if it is really needed."))
    resolved = repo is not None and git(repo, "rev-parse", "--git-dir") != ""
    if sub == "push" and is_force_push(args, flags):
        found.append(check_force_push(repo, args) if resolved else
                     ("ask", "Force-push from a directory the guard could not resolve: approve only if it does not target the default branch."))
    if sub == "commit":
        if not resolved:
            found.append(("ask", "Commit in a directory the guard could not resolve: approve, or rerun it from the repo."))
        elif git(repo, "config", "--get", COMMIT_POLICY) != "allow" and git(repo, "branch", "--show-current") in default_branches(repo):
            found.append(("ask", f"Commit on the default branch: approve, or have the agent branch first (or set `git config {COMMIT_POLICY} allow` in a repo without PRs)."))
    return [f for f in found if f]


def touches_worktree(args, flags):
    staged_only = ("--staged" in args or "S" in flags) and not ("--worktree" in args or "W" in flags)
    return not staged_only


def is_force_push(args, flags):
    forced = any(a.startswith(("--force", "--mirror")) and a != "--force-if-includes" for a in args)
    return forced or "f" in flags or any(a.startswith("+") for a in args)


def check_force_push(repo, args):
    defaults = default_branches(repo)
    if "--all" in args or "--mirror" in args:
        return ("deny", "Blocked by guard: force-push of every branch, the default included.")
    refspecs = [a for a in args if not a.startswith("-")][1:]
    current = git(repo, "branch", "--show-current")
    targets = [r.lstrip("+").split(":")[-1].removeprefix("refs/heads/") for r in refspecs] or [current]
    targets = [current if t == "HEAD" else t for t in targets]
    if set(targets) & defaults:
        return ("deny", f"Blocked by guard: force-push to the default branch `{sorted(set(targets) & defaults)[0]}`.")
    return None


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
