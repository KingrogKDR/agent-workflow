#!/usr/bin/env python3
"""Runs a repo's checks so failures reach the agent before it reports done (`coding` skill, Done means proven).

Modes, each reading its hook payload on stdin:
  snapshot  UserPromptSubmit: fingerprints the working tree, so `stop` can tell whether the turn changed it.
  file      PostToolUse on Edit/Write/MultiEdit: formats and lints the edited file.
  stop      Stop: typechecks, lints and tests every project the turn touched, checks the change was
            reviewed and its commits follow the repo's style, then has Haiku compare the user's request with what the agent did.
  brief     SubagentStart: hands every subagent the contract in skills/SUBAGENT-BRIEF.md.

`file` and `stop` leave prototype files (`is_prototype`) unchecked: they are thrown away.

The OpenCode and Antigravity adapters call `snapshot` and `evaluate_stop` with their own transcripts.

A repo picks its own commands with an executable `.claude/checks.sh` at its root, called as
`checks.sh file <path>` or `checks.sh stop`; otherwise commands come from the project's config files.
"""
import json
import os
import shutil
import re
import subprocess
import sys
import tempfile
import time
from typing import Literal, NamedTuple

STATE_DIR = "/tmp/claude-checks"
MAX_STOP_BLOCKS = 1  # One retry: each block reruns the main model over the whole context, so the user sees what's left.
OUTPUT_TAIL_LINES = 80
PROJECT_MARKERS = ["go.mod", "package.json", "pyproject.toml", "Cargo.toml"]
JS_EXTENSIONS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
PRETTIER_EXTENSIONS = JS_EXTENSIONS | {".json", ".css", ".scss", ".html", ".yaml", ".yml"}
REVIEW_MODEL = "claude-haiku-5-5"
MESSAGE_LIMIT = 6000  # characters of each message the reviewer reads
ACTIONS_LIMIT = 60_000  # characters of tool calls the reviewer reads, latest kept
TARGET_LIMIT = 1000  # characters per tool call; a shorter cut hid the test runs at the end of long commands
CODE_EXTENSIONS = JS_EXTENSIONS | {".go", ".py", ".rs", ".java", ".kt", ".sql", ".sh", ".c", ".cpp", ".h"}
MIN_REVIEWED_LINES = 30  # changed code lines below which a change is trivial and needs no review
MAX_REVIEWS = 2  # one review, and one of the fixes it led to
PATH_WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+")  # splits separators and camelCase
CONVENTIONAL_COMMIT = re.compile(r"^(feat|fix|docs|chore|refactor|test|ci|build|perf|style|revert)(\([^)]*\))?!?: \S|^Revert \"")
STYLE_SAMPLE = 100  # earlier commits read to learn the repo's message style
MIN_PROSE_WORDS = 50
MIN_SENTENCE_WORDS = 2
MIN_SENTENCES_FOR_MEAN = 4
MAX_MEAN_SENTENCE_WORDS = 16
MAX_LONG_SENTENCE_WORDS = 25
MAX_LONG_SENTENCE_SHARE = 0.20
MIN_LONG_SENTENCES = 2
MAX_EM_DASHES = 1
MAX_PARENS_PER_100_WORDS = 3.5
MIN_PARENS_FOR_CLUTTER = 4
MIN_PAREN_CHARS = 3
PAREN_ASIDE = re.compile(rf"\([^()]{{{MIN_PAREN_CHARS},}}\)")
BOLD_SPAN = re.compile(r"\*\*[^*\n]+\*\*")
MAX_BOLD_SPANS = 3
LIST_LINE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
MIN_LIST_LINES = 5
MAX_LIST_LINE_SHARE = 0.60
PERCENT_SCALE = 100
LEAKED_THINKING = re.compile(
    r"(?:^|\n)\s*Wait\s*[—–-]\s*should I\b"
    r"|\bLet me call (?:update_steps|run_command|read_file|edit_file)\b"
    r"|\bI forgot to call `?\w+`? in this turn\b",
    re.I,
)
SUBAGENT_BRIEF = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "skills", "SUBAGENT-BRIEF.md")
REVIEW_PROMPT = """You check whether an AI coding agent finished what the user asked in this turn.

Agent's previous message, which the user is answering:
{replied_to}

User's request:
{request}

Agent's tool calls, in order:
{actions}

Agent's final message:
{final}

Report a gap only when it is clear from the above:
- part of the request left undone, or reported as done without being done;
- "done" claimed with no check run that proves it (test, command, reproduction);
- a shortcut (unlinked TODO, skipped test, suppression, special case) the user did not approve.
Long commands are cut at "[...]", so output or steps you cannot see are not a gap by themselves.
Not gaps: a question back to the user, a plan awaiting approval, findings left for the user after one review and
one re-review, and a preference the user stated for the future (it asks for no action now). A separate check covers whether the
change was code-reviewed, so never report that. A missing test or review of prototype code, or a test the prototype
breaks while it is in the tree, is not a gap. Ignore style.

Reply with JSON only: {{"gaps": []}} when finished, else {{"gaps": ["<one gap per item>"]}}."""


class Turn(NamedTuple):
    """One user request and everything the agent did for it."""
    replied_to: str
    request: str
    actions: list[str]  # "<tool>: <target>", in order
    final: str


class Verdict(NamedTuple):
    decision: Literal["retry", "give_up"]
    problems: list[str]

    @property
    def reason(self):
        heading = {
            "retry": "The work is not done. Fix the cause, or tell the user why you can't:",
            "give_up": "Checks still fail after the agent's retry; it stopped with them open:",
        }[self.decision]
        return "\n\n".join([heading, *self.problems])


def run(args, cwd):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True)


def git_root(path):
    result = run(["git", "rev-parse", "--show-toplevel"], path)
    return result.stdout.strip() if result.returncode == 0 else None


def tree_fingerprint(root):
    """Changes with every commit and every edit, including edits to untracked files."""
    return run(["git", "rev-parse", "HEAD"], root).stdout.strip() + tree_snapshot(root)


def state_path(session_id):
    os.makedirs(STATE_DIR, exist_ok=True)
    return os.path.join(STATE_DIR, f"{session_id}.json")


def load_state(session_id):
    path = state_path(session_id)
    if not os.path.exists(path):
        return {}
    with open(path) as file:
        return json.load(file)


def save_state(session_id, state):
    with open(state_path(session_id), "w") as file:
        json.dump(state, file)


def project_root(path, stop_at):
    directory = path if os.path.isdir(path) else os.path.dirname(path)
    while True:
        if any(os.path.exists(os.path.join(directory, m)) for m in PROJECT_MARKERS):
            return directory
        if directory == stop_at or directory == "/":
            return None
        directory = os.path.dirname(directory)


def node_bin(root, name):
    path = os.path.join(root, "node_modules", ".bin", name)
    return path if os.path.exists(path) else None


def python_bin(root, name):
    path = os.path.join(root, ".venv", "bin", name)
    return path if os.path.exists(path) else shutil.which(name)


def node_runner(root):
    for lockfile, runner in (("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"), ("bun.lockb", "bun"), ("bun.lock", "bun")):
        if os.path.exists(os.path.join(root, lockfile)):
            return runner
    return "npm"


def file_commands(root, path):
    extension = os.path.splitext(path)[1]
    if extension == ".go":
        return [["gofmt", "-w", path], ["go", "vet", "./" + os.path.relpath(os.path.dirname(path), root)]]
    if extension == ".py" and python_bin(root, "ruff"):
        ruff = python_bin(root, "ruff")
        return [[ruff, "format", path], [ruff, "check", path]]
    if extension == ".rs":
        return [["cargo", "fmt"]]
    commands = []
    local_biome = node_bin(root, "biome")
    local_prettier = node_bin(root, "prettier")
    local_eslint = node_bin(root, "eslint")
    if extension in PRETTIER_EXTENSIONS:
        if local_biome:
            return [[local_biome, "check", "--write", path]]
        if local_prettier:
            commands.append([local_prettier, "--write", path])
    if extension in JS_EXTENSIONS and local_eslint:
        commands.append([local_eslint, path])
    if commands:
        return commands
    if extension in PRETTIER_EXTENSIONS and shutil.which("biome"):
        commands.append([shutil.which("biome"), "check", "--write", path])
    if extension in JS_EXTENSIONS and shutil.which("oxlint"):
        commands.append([shutil.which("oxlint"), path])
    return commands


def stop_commands(root):
    if os.path.exists(os.path.join(root, "go.mod")):
        commands = [["go", "build", "./..."], ["go", "vet", "./..."], ["go", "test", "./..."]]
        if shutil.which("golangci-lint"):
            commands.append(["golangci-lint", "run"])
        return commands
    if os.path.exists(os.path.join(root, "Cargo.toml")):
        return [["cargo", "clippy", "--all-targets", "--", "-D", "warnings"], ["cargo", "test"]]
    if os.path.exists(os.path.join(root, "pyproject.toml")):
        commands = [[python_bin(root, "ruff"), "check", "."]] if python_bin(root, "ruff") else []
        if python_bin(root, "mypy") and "[tool.mypy]" in open(os.path.join(root, "pyproject.toml")).read():
            commands.append([python_bin(root, "mypy"), "."])
        elif python_bin(root, "ty"):
            commands.append([python_bin(root, "ty"), "check"])
        if python_bin(root, "pytest"):
            commands.append([python_bin(root, "pytest"), "-q"])
        return commands
    if os.path.exists(os.path.join(root, "package.json")):
        scripts = json.load(open(os.path.join(root, "package.json"))).get("scripts", {})
        runner = node_runner(root)
        commands = []
        if os.path.exists(os.path.join(root, "tsconfig.json")) and node_bin(root, "tsc"):
            commands.append([node_bin(root, "tsc"), "--noEmit"])
        for script in ("lint", "test"):
            if script in scripts and "no test specified" not in scripts[script]:
                commands.append([runner, "run", script])
        if "lint" not in scripts and shutil.which("oxlint"):
            commands.append([shutil.which("oxlint"), "."])
        return commands
    return []


def failures(commands, cwd):
    """Runs commands in order and returns the report of each that failed."""
    reports = []
    for command in commands:
        result = run(command, cwd)
        if result.returncode != 0:
            output = (result.stdout + result.stderr).strip().splitlines()[-OUTPUT_TAIL_LINES:]
            reports.append(f"$ {' '.join(command)}  (in {cwd}, exit {result.returncode})\n" + "\n".join(output))
    return reports


def declared_checks(repo):
    script = os.path.join(repo, ".claude", "checks.sh")
    return script if os.access(script, os.X_OK) else None


def is_prototype(repo, path):
    """Throwaway code: "prototype" is a word of its repo-relative path, and HEAD lacks it."""
    return ("prototype" in (word.lower() for word in PATH_WORD.findall(path))
            and run(["git", "cat-file", "-e", f"HEAD:{path}"], repo).returncode != 0)


def edits_prototype(repo, action):
    target = action.partition(": ")[2]
    return is_edit(action) and os.path.isabs(target) and is_prototype(repo, os.path.relpath(target, repo))


def tree_changes(repo, since_tree, tree):
    """Repo-relative paths that differ between two snapshots; a rename lists both ends."""
    return run(["git", "diff", "--name-only", "--no-renames", "-z", since_tree, tree], repo).stdout.split("\0")[:-1]


def changed_paths(repo, since_head):
    dirty = run(["git", "status", "--porcelain", "-uall"], repo).stdout.splitlines()
    paths = {line[3:].split(" -> ")[-1] for line in dirty}
    if since_head:
        paths |= set(run(["git", "diff", "--name-only", since_head, "HEAD"], repo).stdout.splitlines())
    return [os.path.join(repo, p) for p in paths if not is_prototype(repo, p)]


def message_text(content):
    if isinstance(content, str):
        return content
    return "\n".join(block["text"] for block in content if block.get("type") == "text")


def describe_action(name, target):
    text = str(target)
    half = TARGET_LIMIT // 2
    return f"{name}: {text if len(text) <= TARGET_LIMIT else text[:half] + ' [...] ' + text[-half:]}"


def describe_tool_call(block):
    tool_input = block["input"]
    target = next((tool_input[k] for k in ("file_path", "command", "pattern", "skill", "description") if tool_input.get(k)), "")
    return describe_action(block["name"], target)


def claude_turn(transcript_path):
    with open(transcript_path) as transcript:
        entries = [json.loads(line) for line in transcript if line.strip()]
    turn_start = max(
        i for i, e in enumerate(entries)
        if e.get("type") == "user" and not e.get("isMeta")
        and (e.get("origin") or {}).get("kind") != "task-notification" and message_text(e["message"]["content"]).strip()
    )
    replied_to = next(
        (message_text(e["message"]["content"]) for e in reversed(entries[:turn_start])
         if e.get("type") == "assistant" and message_text(e["message"]["content"])),
        "(none)",
    )
    actions, final = [], ""
    for entry in entries[turn_start + 1:]:
        if entry.get("type") != "assistant":
            continue
        content = entry["message"]["content"]
        actions += [describe_tool_call(b) for b in content if b.get("type") == "tool_use"]
        final = message_text(content) or final
    request = message_text(entries[turn_start]["message"]["content"])
    return Turn(replied_to, request, actions, final)


def tree_snapshot(repo):
    """Stores the working tree, untracked files included, as a git tree and returns its id; the real index stays untouched."""
    with tempfile.TemporaryDirectory() as directory:
        index = os.path.join(directory, "index")
        current = os.path.join(repo, run(["git", "rev-parse", "--git-path", "index"], repo).stdout.strip())
        if os.path.exists(current):
            shutil.copy(current, index)
        with_index = ["env", f"GIT_INDEX_FILE={index}", "git"]
        run([*with_index, "add", "-A", "--ignore-errors"], repo)
        return run([*with_index, "write-tree"], repo).stdout.strip()


def changed_code_lines(repo, since_tree):
    """Added plus deleted lines in code files since that snapshot, committed or not."""
    total = 0
    tree = tree_snapshot(repo)
    # Excluded before rename detection, so a prototype moved into production counts as new code.
    skipped = [f":(exclude,literal){p}" for p in tree_changes(repo, since_tree, tree) if is_prototype(repo, p)]
    for line in run(["git", "diff", "--numstat", since_tree, tree, "--", ".", *skipped], repo).stdout.splitlines():
        added, deleted, path = line.split("\t", 2)
        if added != "-" and os.path.splitext(path)[1] in CODE_EXTENSIONS:  # "-" marks a binary file.
            total += int(added) + int(deleted)
    return total


def off_style_commits(repo, since, *selection):
    """(hash, author time, subject) of commits after `since` that break Conventional Commits, in a repo whose earlier ones mostly follow it."""
    earlier = run(["git", "log", f"-{STYLE_SAMPLE}", "--no-merges", "--format=%s", since], repo).stdout.splitlines()
    if 2 * sum(bool(CONVENTIONAL_COMMIT.match(s)) for s in earlier) <= len(earlier):
        return []
    log = run(["git", "log", "--no-merges", "--format=%h %at %s", f"^{since}", *selection], repo).stdout.splitlines()
    commits = [line.split(" ", 2) for line in log]
    return [(commit, int(written), subject) for commit, written, subject in commits if not CONVENTIONAL_COMMIT.match(subject)]


def misnamed_commits(repo, state):
    """Reports this turn's own commits that break the repo's style; pushed ones stay, as renaming them rewrites shared history."""
    found = [f"{commit} {subject}" for commit, written, subject in off_style_commits(repo, state["head"], "HEAD", "--not", "--remotes")
             if written >= state["started"]]
    return ["This repo uses Conventional Commits (`type(scope): summary`). Reword these unpushed commits:\n" + "\n".join(found)] if found else []


def is_edit(action):
    tool, _, target = action.partition(": ")
    return (tool.lower() in ("edit", "write", "multiedit", "edit_file", "write_file")
            and os.path.splitext(target)[1] in CODE_EXTENSIONS) or bool(re.search(r"\bgit\b[^|;&]*\bcommit\b", target))


def missing_review(turn, changed_lines):
    """The review rule in the `coding` skill: a non-trivial change is reviewed once, and its fixes once more."""
    if changed_lines < MIN_REVIEWED_LINES:
        return []
    reviews = [i for i, action in enumerate(turn.actions) if re.match(r"(skill: .*\bcode-review\b|read_file: .*/code-review/SKILL\.md)", action, re.I)]
    if not reviews and "code-review" not in turn.request:
        return [f"{changed_lines} changed code lines were never reviewed: run the `code-review` skill."]
    if reviews and len(reviews) < MAX_REVIEWS and any(is_edit(action) for action in turn.actions[reviews[-1]:]):
        return ["Code changed after its review: run the `code-review` skill once more, on the fixes."]
    return []


def review_completion(turn):
    prompt = REVIEW_PROMPT.format(
        replied_to=turn.replied_to[-MESSAGE_LIMIT:] or "(none)", request=turn.request[-MESSAGE_LIMIT:],
        actions="\n".join(turn.actions)[-ACTIONS_LIMIT:] or "(none)", final=turn.final[-MESSAGE_LIMIT:])
    # Hooks stay off in the reviewer, or its own Stop would run this check again.
    result = subprocess.run(
        ["claude", "-p", "--model", REVIEW_MODEL, "--tools", "", "--no-session-persistence",
         "--settings", '{"disableAllHooks": true}'],
        input=prompt, capture_output=True, text=True, cwd="/tmp",
    )
    reply = result.stdout
    if result.returncode != 0 or "{" not in reply:
        raise RuntimeError(f"completion review failed (exit {result.returncode}): {result.stderr.strip()[-500:]}")
    return json.loads(reply[reply.index("{"):reply.rindex("}") + 1])["gaps"]


def snapshot(payload):
    repo = git_root(payload["cwd"])
    if repo:
        head = run(["git", "rev-parse", "HEAD"], repo).stdout.strip()
        save_state(payload["session_id"], {"repo": repo, "fingerprint": tree_fingerprint(repo), "head": head,
                                          "tree": tree_snapshot(repo), "started": int(time.time()), "blocks": 0})


def check_file(payload):
    path = payload["tool_input"]["file_path"]
    repo = git_root(os.path.dirname(path)) if os.path.isdir(os.path.dirname(path)) else None
    if not repo or is_prototype(repo, os.path.relpath(os.path.realpath(path), repo)):
        return
    script = declared_checks(repo)
    if script:
        reports = failures([[script, "file", path]], repo)
    else:
        root = project_root(path, repo)
        reports = failures(file_commands(root, path), root) if root else []
    if reports:
        print(json.dumps({"decision": "block", "reason": "Checks on the edited file failed:\n\n" + "\n\n".join(reports)}))


def evaluate_stop(session_id, read_turn, waiting):
    """Judges a finished turn; None lets it end.

    `read_turn` returns the Turn, or None without a user request. `waiting` is true while background work will
    wake the agent again: the turn is paused, not finished, so it is judged when it ends for good.
    """
    state = load_state(session_id)
    repo = state.get("repo")
    if waiting or not repo or tree_fingerprint(repo) == state["fingerprint"]:
        return None
    turn_paths = tree_changes(repo, state["tree"], tree_snapshot(repo))
    if (turn_paths and all(is_prototype(repo, p) for p in turn_paths)
            and run(["git", "rev-parse", "HEAD"], repo).stdout.strip() == state["head"]):
        return None
    script = declared_checks(repo)
    if script:
        problems = failures([[script, "stop"]], repo)
    else:
        roots = {project_root(p, repo) for p in changed_paths(repo, state["head"])} - {None}
        problems = [r for root in sorted(roots) for r in failures(stop_commands(root), root)]
    if not problems and (turn := read_turn()):
        production = turn._replace(actions=[a for a in turn.actions if not edits_prototype(repo, a)])
        problems = missing_review(production, changed_code_lines(repo, state["tree"]))
        problems += misnamed_commits(repo, state)
        problems = problems or ["Not finished: " + gap for gap in review_completion(turn)]
    if problems and state["blocks"] < MAX_STOP_BLOCKS:
        state["blocks"] += 1
        save_state(session_id, state)
        return Verdict("retry", problems)
    state.update(fingerprint=tree_fingerprint(repo), blocks=0)
    save_state(session_id, state)
    return Verdict("give_up", problems) if problems else None


def check_stop(payload):
    verdict = evaluate_stop(payload["session_id"], lambda: claude_turn(payload["transcript_path"]),
                            waiting=bool(payload.get("background_tasks")))
    if verdict and verdict.decision == "retry":
        print(json.dumps({"decision": "block", "reason": verdict.reason}))
    elif verdict:
        print(json.dumps({"systemMessage": verdict.reason}))


def strip_non_prose(reply):
    """Returns (prose, list_lines, content_lines), stripping code, images, link targets, tables, headings, rules, quote prefixes and list markers."""
    text = re.sub(r"```.*?```", "", reply, flags=re.S)
    text = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    lines, list_n, content_n = [], 0, 0
    for line in text.splitlines():
        stripped = line.lstrip()
        if not stripped or stripped.startswith("|") or re.match(r"^#{1,6}\s", stripped) or re.match(r"^[-*_]{3,}\s*$", stripped):
            continue
        stripped = re.sub(r"^>\s?", "", stripped)
        content_n += 1
        if LIST_LINE.match(stripped):
            list_n += 1
            stripped = LIST_LINE.sub("", stripped, count=1)
        lines.append(stripped)
    return "\n".join(lines), list_n, content_n


def prose_issues(reply):
    """Plain-language slips found in a final reply; empty list when the reply passes."""
    prose, list_n, content_n = strip_non_prose(reply)
    no_code = re.sub(r"`[^`]+`", "code", prose)
    issues = []
    if LEAKED_THINKING.search(no_code):
        issues.append("leaked internal thinking")
    words_total = len(re.findall(r"\b\w+\b", no_code))
    if words_total < MIN_PROSE_WORDS:
        return issues
    parts = [p for line in no_code.splitlines() for p in re.split(r"(?<=[.!?])\s+", line) if p.strip()]
    sents = [w for p in parts if len(w := re.findall(r"[\w'`-]*\w[\w'`-]*", p)) > MIN_SENTENCE_WORDS]
    if sents:
        lens = [len(s) for s in sents]
        mean = sum(lens) / len(lens)
        long_n = sum(n > MAX_LONG_SENTENCE_WORDS for n in lens)
        if len(sents) >= MIN_SENTENCES_FOR_MEAN and mean > MAX_MEAN_SENTENCE_WORDS:
            issues.append(f"average sentence length was {mean:.0f} words (aim under {MAX_MEAN_SENTENCE_WORDS})")
        if long_n >= MIN_LONG_SENTENCES and long_n / len(sents) > MAX_LONG_SENTENCE_SHARE:
            issues.append(f"{long_n} of {len(sents)} sentences ran over {MAX_LONG_SENTENCE_WORDS} words")
    em_dashes = no_code.count("\u2014")
    if em_dashes > MAX_EM_DASHES:
        issues.append(f"used {em_dashes} em dashes")
    parens = len(PAREN_ASIDE.findall(no_code))
    if parens >= MIN_PARENS_FOR_CLUTTER and (parens * PERCENT_SCALE / words_total) > MAX_PARENS_PER_100_WORDS:
        issues.append(f"used {parens} parenthetical asides")
    bold_n = len(BOLD_SPAN.findall(no_code))
    if bold_n > MAX_BOLD_SPANS:
        issues.append(f"used {bold_n} bold spans")
    if list_n >= MIN_LIST_LINES and (list_n / content_n) > MAX_LIST_LINE_SHARE:
        issues.append(f"packed {list_n} bullet lines instead of short paragraphs")
    return issues


def prose_nudge(reply):
    """One-line next-turn reminder when a reply slips on plain language, or None."""
    issues = prose_issues(reply)
    if not issues:
        return None
    return (
        "Your previous reply broke plain language (" + "; ".join(issues) + "). "
        "Keep this reply in plain language: answer first, short paragraphs, short sentences under 20 words, "
        "one idea each, no bolded bullet walls, em dashes, or stacked parentheses."
    )


def prose_note_path(session_id):
    os.makedirs(STATE_DIR, exist_ok=True)
    return os.path.join(STATE_DIR, f"{session_id}.prose.txt")


def record_prose_note(session_id, reply):
    """Atomically stores a next-turn prose reminder for the session, or clears any stale one."""
    path = prose_note_path(session_id)
    note = prose_nudge(reply)
    if not note:
        try:
            os.unlink(path)
        except FileNotFoundError:
            pass
        return
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile("w", dir=STATE_DIR, delete=False, encoding="utf-8") as handle:
            tmp_path = handle.name
            handle.write(note)
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except FileNotFoundError:
                pass
        raise


def consume_prose_note(session_id):
    """Reads and deletes the queued prose reminder for the session, or returns None."""
    path = prose_note_path(session_id)
    try:
        with open(path, encoding="utf-8") as handle:
            note = handle.read().strip()
        os.unlink(path)
    except FileNotFoundError:
        return None
    return note or None


def brief_subagent(payload):
    with open(SUBAGENT_BRIEF) as brief:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": brief.read()}}))


MODES = {"snapshot": snapshot, "file": check_file, "stop": check_stop, "brief": brief_subagent}

if __name__ == "__main__":
    MODES[sys.argv[1]](json.load(sys.stdin))
