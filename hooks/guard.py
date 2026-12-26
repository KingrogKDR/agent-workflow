#!/usr/bin/env python3
"""PreToolUse guard: stops only what is personal, security-relevant or impossible to undo.

Reads the hook payload on stdin and prints a permission decision, or nothing to let the call through.
- Asks before opening or printing secrets, and before publishing a package to a public registry.
- Denies root commands, which the user runs themselves, and data loss: discarding uncommitted work,
  force-pushing the default branch, `rm -r` outside a repo.
- Notes possible shortcuts (`coding` skill, Root cause) to the agent without prompting the user.

Everything else passes, including commands the guard cannot follow: it catches an agent's mistakes, not
deliberate evasion. A new rule needs a real incident behind it. Data-loss rules skip /tmp, which a reboot clears.
"""
import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys

SHELL_PUNCTUATION = set(";&|()<>")
REDIRECTS = {"<", ">", ">>", "<<", "<<<", ">&", "<&", "&>", "&>>", ">|", "<>"}
HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)(\w+)\1([^\n]*)\n.*?^[ \t]*\2[ \t]*$", re.S | re.M)
ASSIGNMENT = re.compile(r"^[A-Za-z_]\w*=")
KEYWORDS = {"if", "then", "else", "elif", "do", "while", "until", "{", "!", "and", "or", "not", "begin"}
ELEVATORS = {"sudo", "doas", "pkexec", "su", "run0"}
WRAPPERS = {"env", "command", "builtin", "time", "nice", "nohup", "exec", "timeout", "stdbuf"} | ELEVATORS
WRAPPER_OPTIONS_WITH_VALUE = {"-u", "-g", "-n", "-s", "-k", "-C", "-D"}
SHELLS = {"bash", "sh", "zsh", "fish", "dash"}
FIND_ACTIONS = {"-exec", "-execdir", "-ok", "-okdir"}
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env", "--exec-path"}
SHORT_CLUSTER = re.compile(r"^-[a-zA-Z]+$")
COMMIT_SHORT_WITH_VALUE = "mFcCt"
COMMIT_LONG_WITH_VALUE = {"--message", "--file", "--reuse-message", "--reedit-message", "--template", "--author", "--date", "--trailer", "--fixup", "--squash", "--cleanup"}
GIT_LOCATION_VARIABLES = ("GIT_DIR=", "GIT_WORK_TREE=")
INERT = {"$": "\x01", "`": "\x02"}
DISPOSABLE = ("/tmp/", os.path.expanduser("~/.cache/"))
VARIABLE = re.compile(r"\$(?:\{(\w+)\}|(\w+))")
LITERAL_ASSIGNMENT = re.compile(r"(?:^|[\s;&|(])(\w+)=(?:\"([^\"$`]*)\"|'([^']*)'|([^\s;&|()$`\"']+))(?=[\s;&|)]|$)")
TEMPORARY_ASSIGNMENT = re.compile(r"(?:^|[\s;&|(])(\w+)=\"?\$\(\s*mktemp\b")

SECRET_FILE = re.compile(
    r"(^|/)(\.env(\.(?![\w.-]*\b(example|sample|template|dist)\b)[\w.-]+)?|\.netrc|\.git-credentials|\.pgpass"
    r"|\.pypirc|\.vault-token|\.secrets|credentials\.(json|ya?ml|toml|ini|csv|txt|xml|conf)"
    r"|secrets?\.(ya?ml|json|toml|env)|service[-_]account[\w.-]*\.json|[\w.-]*\.token|id_(rsa|dsa|ecdsa|ed25519)(_sk)?|[^/]+\.(pem|p12|pfx|key|kdbx))$|^/proc/[^/]+/environ$")
SECRET_DIRS = [os.path.expanduser(d) for d in (
    "~/.ssh", "~/.gnupg", "~/.aws", "~/.azure", "~/.kube", "~/.docker", "~/.password-store", "~/.local/share/keyrings",
    "~/.config/gh", "~/.config/glab-cli", "~/.config/gcloud", "~/.config/rclone", "~/.config/Bitwarden", "~/.mozilla",
    "~/.npmrc", "~/.config/google-chrome", "~/.config/chromium", "~/.config/BraveSoftware")]
STRING_COMMANDS = {"echo", "printf"}  # Their words are text, not files they open.
METADATA_COMMANDS = {"ls", "stat", "wc", "test", "[", "[[", "ln", "chmod", "touch", "mkdir"}  # They show no file's contents.
FILTERS = {"grep", "rg", "sed", "cut", "awk", "wc"}
REBUILDABLE = {"node_modules", "__pycache__", ".venv", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".next", "dist", "target"}
SECRET_NAME = re.compile(r"token|secret|passw|credential|api.?key|private", re.I)
VARIABLE_NAME = re.compile(r"[A-Za-z]{3}")
# Filters that keep only the names of an environment listing: cut -d= -f1, awk -F= '{print $1}', sed 's/=.*//'.
NAMES_ONLY = re.compile(r"^(-d=-f1|-f1-d=|-F=\{print ?[$\x01]1\}|s/=\.\*//)$")
PATTERN_FIRST = {"grep", "egrep", "fgrep", "rg", "ag"}
RECURSIVE_SEARCH = {"rg", "ag"}  # Recursive without a flag.
# Per command, the options whose value is a pattern, glob, number or output rather than a file to open.
SEARCH_VALUES = {"-A", "-B", "-C", "-m", "-g", "-t", "-T", "-M", "-j", "--glob", "--iglob", "--include", "--exclude",
                 "--exclude-dir", "--type", "--type-not", "--max-count", "--context", "--after-context",
                 "--before-context", "--max-columns", "--threads"}
NON_FILE_OPTIONS = {
    **dict.fromkeys(PATTERN_FIRST, SEARCH_VALUES),
    "find": {"-name", "-iname", "-path", "-ipath", "-regex", "-iregex", "-wholename", "-iwholename", "-lname", "-ilname"},
}
PUBLISHING = {("npm", "publish"), ("pnpm", "publish"), ("yarn", "publish"), ("bun", "publish"), ("cargo", "publish"),
              ("twine", "upload"), ("gem", "push"), ("uv", "publish")}
TOKEN_PRINTERS = {("gh", "auth", "token"), ("glab", "config", "get", "token"), ("git", "credential", "fill")}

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


def decide(decision, reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": reason,
    }}))
    sys.exit(0)


def note(context):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": context}}))
    sys.exit(0)


def ask(reason):
    return ("ask", reason)


def deny(reason):
    return ("deny", f"Blocked by guard: {reason}. Ask the user to run it themselves if it is really needed.")


def git(cwd, *args):
    result = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def is_disposable(path):
    """True for a path a reboot clears or a tool rebuilds, so losing it costs nothing."""
    return path is not None and (os.path.realpath(path) + "/").startswith(DISPOSABLE)


def in_secret_directory(path):
    path = os.path.realpath(os.path.expanduser(path))
    return any(path == d or path.startswith(d + "/") for d in SECRET_DIRS)


def is_secret(path):
    return bool(SECRET_FILE.search(os.path.realpath(os.path.expanduser(path)))) or in_secret_directory(path)


def resolve(directory, word):
    """The absolute path a command word names, or None when it depends on a variable or an unknown directory."""
    home = os.path.expanduser("~")
    word = os.path.expanduser(word.replace("${HOME}", home).replace("$HOME", home))
    if "$" in word or (directory is None and not os.path.isabs(word)):
        return None
    return os.path.normpath(os.path.join(directory or "/", word))


def repo_top(path):
    """Works for a path that doesn't exist yet."""
    existing = os.path.realpath(path)
    while not os.path.isdir(existing):
        existing = os.path.dirname(existing)
    return git(existing, "rev-parse", "--show-toplevel")


def default_branches(repo):
    """The branch names this repo treats as default: origin's HEAD, else the usual names and init.defaultBranch."""
    origin_head = git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if origin_head:
        return {origin_head.split("/", 1)[1]}
    return {"main", "master", git(repo, "config", "--get", "init.defaultBranch")} - {""}


def expand_assigned(command):
    """Replaces variables the command itself sets to a literal, or to a `mktemp` path, so later uses can be judged."""
    values = {name: "/tmp/mktemp" for name in TEMPORARY_ASSIGNMENT.findall(command)}
    for name, *spellings in LITERAL_ASSIGNMENT.findall(command):
        values[name] = "".join(spellings)
    return VARIABLE.sub(lambda m: values.get(m.group(1) or m.group(2), m.group(0)), command)


def check_command(command, cwd):
    try:
        calls = list(invocations(expand_assigned(prepare(command)), cwd))
    except ValueError:  # Unbalanced quoting, which the shell itself rejects or a heredoc shape the lexer misreads.
        return
    decisions = [d for call in calls for d in check_call(*call)]
    for wanted in ("deny", "ask"):
        reasons = [reason for decision, reason in decisions if decision == wanted]
        if reasons:
            decide(wanted, reasons[0])


def prepare(command):
    """Readies a command for the lexer, which knows quoting but not what the shell expands inside it.

    Drops heredoc bodies, line continuations and comments; hides `$` and backticks where the shell expands
    nothing (single quotes, after a backslash); and rewrites backticks as `$( )`.
    """
    command = HEREDOC.sub(lambda m: m.group(3), command).replace("\\\n", " ")
    out, quote, i = [], None, 0
    while i < len(command):
        char = command[i]
        if quote == "'":
            out.append(INERT.get(char, char))
            quote = None if char == "'" else quote
        elif char == "\\" and i + 1 < len(command):
            following = command[i + 1]
            out.append(char + INERT.get(following, following))
            i += 2
            continue
        elif quote == '"':
            out.append(char)
            quote = None if char == '"' else quote
        elif char in "'\"":
            quote = char
            out.append(char)
        elif char == "#" and (not out or out[-1][-1:] in " \t\n;&|("):
            while i < len(command) and command[i] != "\n":
                i += 1
            continue
        else:
            out.append(char)
        i += 1
    return re.sub(r"`([^`]*)`", r"$( \1 )", "".join(out))


def reveal(script):
    """Undoes prepare's hiding for a quoted script a shell runs (`bash -c '...'`, `eval`), where expansion happens."""
    for char, hidden in INERT.items():
        script = script.replace(hidden, char)
    return script


def substitutions(word):
    """The script inside each `$( )` of a word: a double-quoted substitution reaches the lexer as one word."""
    scripts = []
    for start in (m.end() for m in re.finditer(r"\$\(", word)):
        depth, end = 1, start
        while end < len(word) and depth:
            depth += {"(": 1, ")": -1}.get(word[end], 0)
            end += 1
        scripts.append(word[start:end - 1])
    return scripts


def invocations(command, cwd, captured=False):
    """Yields (directory, argv, redirect targets) for each simple command, following cd, pushd, popd, subshells,
    substitutions and shell -c scripts.

    The directory becomes None once a cd target can't be resolved (a variable, `cd -`, a missing path),
    so checks fail closed instead of judging the wrong place. `captured` marks a substitution's script, whose
    output goes to the outer command instead of the agent.
    """
    lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    tokens = list(lexer) + [";"]
    current, subshells, captures, pushed, argv, redirects, i = cwd, [], [captured], [], [], [], 0
    while i < len(tokens):
        token = tokens[i]
        i += 1
        if token in REDIRECTS:
            redirects.extend(tokens[i:i + 1])
            i += 1
            continue
        if not set(token) <= SHELL_PUNCTUATION:
            for script in substitutions(token):
                yield from invocations(script, current, captured=True)
            argv.append(token)
            continue
        substitution = bool(argv) and argv[-1].endswith("$") and token.startswith("(")
        piped_to = tokens[i:next(j for j in range(i, len(tokens)) if set(tokens[j]) <= SHELL_PUNCTUATION)] if token == "|" else []
        current, calls = run_simple(argv, redirects, current, pushed)
        yield from (c for c in calls if not (prints_secrets(c[1]) and (captures[-1] or hides_secrets(c[1], piped_to))))
        argv, redirects = [], []
        for char in token:
            if char == "(":
                subshells.append(current)
                captures.append(captures[-1] or substitution)
            elif char == ")" and subshells:
                current = subshells.pop()
                captures.pop()


def prints_secrets(argv):
    words = (os.path.basename(argv[0]), *operands(argv[1:]))
    return words[0] == "printenv" or any(words[:len(printer)] == printer for printer in TOKEN_PRINTERS)


def hides_secrets(printer, piped_to):
    """Whether the next command in the pipe keeps the printed secrets from the agent."""
    if not piped_to or piped_to[0] not in FILTERS:
        return False
    letters, longs = options(piped_to[1:])
    if piped_to[0] == "wc" or piped_to[0] in ("grep", "rg") and (letters & {"c", "q"} or longs & {"--count", "--quiet"}):
        return True
    if os.path.basename(printer[0]) != "printenv":
        return False
    if piped_to[0] not in ("grep", "rg"):
        return bool(NAMES_ONLY.match("".join(piped_to[1:])))
    patterns = operands(piped_to[1:])
    return "v" not in letters and bool(patterns) and all(VARIABLE_NAME.search(p) and not SECRET_NAME.search(p) for p in patterns)


def strip_prefixes(argv):
    """Drops leading keywords, assignments and wrappers (`if`, `FOO=1`, `env`, `sudo -u x`), but keeps a GIT_DIR override."""
    words, i = list(argv), 0
    while i < len(words):
        word = words[i]
        if word in KEYWORDS or ASSIGNMENT.match(word) and not word.startswith(GIT_LOCATION_VARIABLES):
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


def run_simple(raw, redirects, current, pushed):
    argv = strip_prefixes(raw)
    prefix = {os.path.basename(w) for w in raw[:len(raw) - len(argv)]}
    calls = [(current, [sorted(prefix & ELEVATORS)[0], *argv], [])] if prefix & ELEVATORS else []
    if not argv:
        return current, calls + ([(current, ["printenv"], redirects)] if "env" in prefix else [])
    name = os.path.basename(argv[0])
    if name in ("cd", "pushd"):
        if name == "pushd":
            pushed.append(current)
        return change_directory(current, [a for a in argv[1:] if a not in ("--", "-P", "-L")]), calls
    if name == "popd":
        return (pushed.pop() if pushed else None), calls
    if name in SHELLS:
        script = next((argv[j + 1] for j, a in enumerate(argv[:-1]) if re.match(r"^-[a-z]*c[a-z]*$", a)), None)
        if script is not None:
            return current, calls + list(invocations(prepare(reveal(script)), current))
    if name == "eval":
        return current, calls + list(invocations(prepare(reveal(" ".join(argv[1:]))), current))
    if argv[0].startswith(GIT_LOCATION_VARIABLES):
        command = strip_prefixes([a for a in argv if not ASSIGNMENT.match(a)])
        return current, calls + ([(None, command, redirects)] if command else [])
    return current, calls + [(current, argv, redirects)]


def change_directory(current, args):
    if current is None:
        return None
    target = args[0] if args else "~"
    if target == "-" or "$" in target:
        return None
    path = os.path.normpath(os.path.join(current, os.path.expanduser(target)))
    return path if os.path.isdir(path) else None


def options(args, short_with_value="", long_with_value=()):
    """The (short letters, long names) among args, skipping each value an option like `-m` or `--message` consumes."""
    letters, longs, skip = set(), set(), False
    for arg in args:
        if skip:
            skip = False
        elif arg.startswith("--"):
            name = arg.split("=", 1)[0]
            longs.add(name)
            skip = name in long_with_value and "=" not in arg
        elif SHORT_CLUSTER.match(arg):
            for position, letter in enumerate(arg[1:], start=2):
                letters.add(letter)
                if letter in short_with_value:
                    skip = position == len(arg)  # `-mnote` carries its value; `-m` takes the next word.
                    break
    return letters, longs


def operands(args):
    words, after_dashes = [], False
    for arg in args:
        if after_dashes or not arg.startswith("-"):
            words.append(arg)
        elif arg == "--":
            after_dashes = True
    return words


def check_call(directory, argv, redirects):
    if not argv:
        return []
    name, args = os.path.basename(argv[0]), argv[1:]
    found = []
    files = file_words(name, args)
    guarded = in_secret_directory if name == "rm" else is_secret  # rm shows nothing; only losing the user's own keys matters.
    secrets = [w for w in files + redirects if (path := resolve(directory, w)) and guarded(path)]
    if secrets:
        found.append(ask(f"This command touches a secret (`{secrets[0]}`): approve only if exposing it is intended."))
    letters, longs = options(args)
    if name in PATTERN_FIRST and (name in RECURSIVE_SEARCH or {"r", "R"} & letters or "--recursive" in longs):
        roots = [p for w in files if not w.startswith("-") and (p := resolve(directory, w))] or [directory]
        if any(holds_secrets(root) for root in roots):
            found.append(ask(f"`{name}` searches a folder that holds secrets: approve only if exposing them is intended."))
    words = (name, *operands(args))
    if name != "printenv" and prints_secrets(argv):
        found.append(ask(f"`{' '.join(words[:3])}` prints a login token: approve only if exposing it is intended."))
    if words[:2] in PUBLISHING:
        found.append(ask(f"`{name} {words[1]}` publishes a package publicly, which cannot be undone: approve if it is intended."))
    check = COMMAND_CHECKS.get(name)
    return found + (check(directory, name, args) if check else [])


def file_words(name, args):
    """The words a command may open as files: not text, patterns, globs or counts."""
    if name in STRING_COMMANDS | METADATA_COMMANDS:
        return []
    if name == "find":
        return find_file_words(args)
    values, words, skip = NON_FILE_OPTIONS.get(name, set()), [], False
    for arg in args:
        option = arg.split("=", 1)[0]
        if skip or option in values:
            skip = not skip and "=" not in arg and option in values
            continue
        words.append(arg.split("=", 1)[-1].lstrip("@"))  # curl uploads `@file` and `name=@file`.
    if name in PATTERN_FIRST and not {"-e", "-f", "--regexp", "--file"} & set(args):
        pattern = next((i for i, w in enumerate(words) if not w.startswith("-")), None)
        words = [w for i, w in enumerate(words) if i != pattern]
    return words


def find_file_words(args):
    """find's start points and the files its -exec commands open, judged as those commands would."""
    words, i = [], 0
    while i < len(args):
        if args[i] in FIND_ACTIONS:
            end = next((j for j in range(i + 1, len(args)) if args[j] in (";", "+")), len(args))
            command = [a for a in args[i + 1:end] if a != "{}"]
            words += file_words(os.path.basename(command[0]), command[1:]) if command else []
            i = end + 1
        elif args[i] in NON_FILE_OPTIONS["find"]:
            i += 2
        else:
            words.append(args[i])
            i += 1
    return words


def holds_secrets(path):
    full = os.path.realpath(os.path.expanduser(path)) if path else ""
    return bool(full) and any(d.startswith(full.rstrip("/") + "/") for d in SECRET_DIRS)


def check_git(directory, name, args):
    repo, sub, args = parse_git(directory, [name, *args])
    if sub is None:
        return []
    letters, longs = options(args, COMMIT_SHORT_WITH_VALUE, COMMIT_LONG_WITH_VALUE) if sub == "commit" else options(args)
    found = []
    resolved = repo is not None and git(repo, "rev-parse", "--git-dir") != ""
    forced = "f" in letters or "--mirror" in longs or any(a.startswith("+") for a in args) or any(
        long.startswith("--force") and long != "--force-if-includes" for long in longs)
    deletes = "--delete" in longs or "d" in letters or any(a.startswith(":") for a in args)
    judged = args
    if not forced and "--delete" not in longs and "d" not in letters:  # Only the `:branch` refs are deleted.
        judged = [a for a in args if not a.startswith("-")][:1] + [a for a in args if a.startswith(":")]
    if sub == "push" and (forced or deletes) and resolved and (branch := forced_default_branch(repo, judged, longs)):
        found.append(deny(f"force-push to or deletion of the default branch `{branch}` destroys shared history"))
    if sub == "push" and forced and not resolved:
        found.append(ask("This force-pushes from a repo the guard cannot identify: approve if it is not the default branch."))
    if sub == "push" and deletes and not resolved and {"main", "master"} & {a.split(":")[-1] for a in judged}:
        found.append(ask("This deletes a remote `main` or `master` from a repo the guard cannot identify: approve if it is not the default branch."))
    if is_disposable(repo):
        return found
    return found + ([loss] if (loss := discarded_work(repo if resolved else None, sub, args, letters, longs)) else [])


def has_tracked_changes(repo):
    """Whether tracked files have changes to lose; assumed when the repo is unknown."""
    return repo is None or any(not line.startswith("??") for line in git(repo, "status", "--porcelain").splitlines())


def cleans_work(repo, args):
    """Whether this `git clean` would delete more than rebuildable folders; assumed when the guard can't tell."""
    if repo is None or any(char in arg for arg in args for char in ("$", *INERT.values())):
        return True
    doomed = re.findall(r"^Would remove (.+)$", git(repo, "clean", "--dry-run", *args), re.M)
    return any(not REBUILDABLE & set(path.strip('"').split("/")) for path in doomed)


def discarded_work(repo, sub, args, letters, longs):
    paths = {os.path.normpath(a) for a in args if not a.startswith("-")}
    whole_tree = bool(paths & {".", ".."}) or ":/" in args
    staged_only = ("--staged" in longs or "S" in letters) and not ("--worktree" in longs or "W" in letters)
    if ((sub == "reset" and "--hard" in longs)
            or (sub == "checkout" and (whole_tree or "f" in letters or "--force" in longs))
            or (sub == "restore" and whole_tree and not staged_only)) and has_tracked_changes(repo):
        return deny("this command discards uncommitted work")
    if sub == "clean" and ("f" in letters or "--force" in longs) and not ("n" in letters or "--dry-run" in longs) and cleans_work(repo, args):
        return deny("this command deletes untracked files")
    return None


def parse_git(directory, argv):
    """Splits a git call into (repo, subcommand, args); repo is None when the guard can't tell where it runs."""
    i, repo = 1, directory
    while i < len(argv) and argv[i].startswith("-"):
        name, has_inline, inline = argv[i].partition("=")
        takes_next = name in GIT_OPTIONS_WITH_VALUE and not has_inline
        value = inline if has_inline else (argv[i + 1] if takes_next and i + 1 < len(argv) else "")
        if name == "-C":
            repo = os.path.join(repo, os.path.expanduser(value)) if repo and "$" not in value else None
        elif name in ("--git-dir", "--work-tree"):
            repo = None
        i += 2 if takes_next else 1
    if i >= len(argv):
        return repo, None, []
    return repo, argv[i], argv[i + 1:]


def forced_default_branch(repo, args, longs):
    """The default branch a force-push writes, judged by its refspecs (globs included), else by the current branch."""
    defaults = default_branches(repo)
    if "--all" in longs or "--mirror" in longs:
        return sorted(defaults)[0]
    current = git(repo, "branch", "--show-current")
    refspecs = [a for a in args if not a.startswith("-")][1:]
    targets = [r.lstrip("+").split(":")[-1].removeprefix("refs/heads/") for r in refspecs] or [current]
    targets = [current if t == "HEAD" else t for t in targets]
    hits = sorted(d for d in defaults for t in targets if fnmatch.fnmatchcase(d, t))
    return hits[0] if hits else None


def check_rm(directory, name, args):
    letters, longs = options(args)
    if not ({"r", "R"} & letters or "--recursive" in longs):
        return []
    for target in operands(args):
        path = resolve(directory, target)
        if path is None:
            if re.match(r"^\$\{?\w+\}?/", target):
                return [ask(f"`rm -r {target}` deletes from the filesystem root if that variable is empty: approve only if it is set.")]
            continue
        top = repo_top(path)
        inside_repo = top and os.path.realpath(path).startswith(top + "/")
        if not (is_disposable(path) or inside_repo):
            return [deny(f"`rm -r {target}` deletes data outside a repo or /tmp")]
    return []


def check_elevated(directory, name, args):
    return [("deny", f"Blocked by guard: the user runs root commands (`{name}`) themselves. "
                     "Give them the exact command to run, and continue once they confirm it ran.")]


def check_environment_listing(directory, name, args):
    lists = (
        (name in ("export", "set") and (not args or args == ["-p"]))
        or (name in ("declare", "typeset") and {"x", "p"} & options(args)[0] and not operands(args))
        or (name == "compgen" and "-e" in args)
    )
    return check_printenv(directory, name, args) if lists else []


def check_printenv(directory, name, args):
    return [ask("This prints environment variables, which may hold tokens: approve only if exposing them is intended.")]


COMMAND_CHECKS = {
    "git": check_git, "rm": check_rm, "printenv": check_printenv,
    **dict.fromkeys(ELEVATORS, check_elevated),
    **dict.fromkeys(("export", "declare", "typeset", "set", "compgen"), check_environment_listing),
}


def added_text(tool_name, tool_input):
    if tool_name == "Write":
        path = tool_input["file_path"]
        before = ""
        if os.path.exists(path):
            with open(path) as existing:
                before = existing.read()
        return before, tool_input["content"]
    if tool_name == "MultiEdit":
        edits = tool_input["edits"]
        return "\n".join(e["old_string"] for e in edits), "\n".join(e["new_string"] for e in edits)
    return tool_input["old_string"], tool_input["new_string"]


def count(pattern, text):
    return len(re.findall(pattern, text))


def shortcuts(tool_name, tool_input):
    path = tool_input["file_path"]
    extension = os.path.splitext(path)[1]
    if extension in PROSE_EXTENSIONS:
        return []
    before, after = added_text(tool_name, tool_input)
    findings = []
    if count(UNLINKED_TODO, after) > count(UNLINKED_TODO, before):
        findings.append("a TODO without an issue link")
    markers = SHORTCUT_MARKERS.get(extension)
    if markers and count(markers, after) > count(markers, before):
        findings.append("a type or lint suppression")
    if TEST_FILE.search(path):
        if count(TEST_SHORTCUTS, after) > count(TEST_SHORTCUTS, before):
            findings.append("a skipped, focused or sleeping test")
        if count(ASSERTION, after) < count(ASSERTION, before):
            findings.append("fewer assertions")
    return findings


def outside_scope(path):
    """True when the repo has an approved plan scope (`.scratch/scope`, one glob per line) that misses this file."""
    top = repo_top(os.path.abspath(path))
    scope_file = os.path.join(top, ".scratch", "scope") if top else ""
    if not os.path.exists(scope_file):
        return False
    relative = os.path.relpath(os.path.abspath(path), top)
    with open(scope_file) as scope:
        globs = [line.strip() for line in scope if line.strip()]
    return not any(fnmatch.fnmatch(relative, g) for g in globs)


def check_file_tool(tool_name, tool_input):
    path = tool_input.get("file_path") or tool_input.get("path") or "."
    full = os.path.realpath(os.path.expanduser(path))
    searches_secrets = tool_name == "Grep" and holds_secrets(full)
    glob = tool_input.get("glob", "")
    secret_glob = tool_name == "Grep" and glob and any(SECRET_FILE.search(glob.replace("*", fill)) for fill in ("", "x"))
    if is_secret(full) or searches_secrets or secret_glob:
        decide("ask", f"{tool_name} on a secret ({path}): approve only if reading or changing it is intended.")
    if tool_name in ("Read", "Grep") or is_disposable(path):
        return
    notes = []
    if found := shortcuts(tool_name, tool_input):
        notes.append(f"This edit adds {', '.join(found)}: a possible shortcut (`coding` skill, Root cause). Unless the user "
                     "already approved it, stop and give them the root cause, the full fix's cost, the shortcut and its debt.")
    if outside_scope(path):
        notes.append(f"{path} is outside the approved plan's scope (.scratch/scope). If the plan was wrong, stop and "
                     "re-plan with the user; if the file belongs, add it to the scope and say so.")
    if notes:
        note(" ".join(notes))


def main():
    payload = json.load(sys.stdin)
    try:
        if payload["tool_name"] == "Bash":
            check_command(payload["tool_input"]["command"], payload["cwd"])
        else:
            check_file_tool(payload["tool_name"], payload["tool_input"])
    except Exception as error:  # Every command is allowed, so a crashed guard must ask, never wave through.
        decide("ask", f"The guard crashed ({type(error).__name__}: {error}), so it could not check this: approve only if it is safe.")


if __name__ == "__main__":
    main()
