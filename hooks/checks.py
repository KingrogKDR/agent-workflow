#!/usr/bin/env python3
"""Runs a repo's checks so failures reach the agent before it reports done (CLAUDE.md, Done means proven).

Modes, each reading its hook payload on stdin:
  snapshot  UserPromptSubmit: fingerprints the working tree, so `stop` can tell whether the turn changed it.
  file      PostToolUse on Edit/Write/MultiEdit: formats and lints the edited file.
  stop      Stop: typechecks, lints and tests every project the turn touched, then has Haiku compare
            the user's request with what the agent did and blocks on any gap.

A repo picks its own commands with an executable `.claude/checks.sh` at its root, called as
`checks.sh file <path>` or `checks.sh stop`; otherwise commands come from the project's config files.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

STATE_DIR = "/tmp/claude-checks"
MAX_STOP_BLOCKS = 1  # One retry: each block reruns the main model over the whole context, so the user sees what's left.
OUTPUT_TAIL_LINES = 80
PROJECT_MARKERS = ["go.mod", "package.json", "pyproject.toml", "Cargo.toml"]
JS_EXTENSIONS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
PRETTIER_EXTENSIONS = JS_EXTENSIONS | {".json", ".css", ".scss", ".html", ".yaml", ".yml"}
REVIEW_MODEL = "claude-haiku-5-5"
REVIEW_LIMITS = {"request": 6000, "actions": 80, "final": 4000}  # characters, lines, characters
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
Not gaps: a question back to the user, a plan awaiting approval, findings left for the user after one review and
one re-review, and a preference the user stated for the future (it asks for no action now). Ignore style.

Reply with JSON only: {{"gaps": []}} when finished, else {{"gaps": ["<one gap per item>"]}}."""


def run(args, cwd):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True)


def git_root(path):
    result = run(["git", "rev-parse", "--show-toplevel"], path)
    return result.stdout.strip() if result.returncode == 0 else None


def tree_fingerprint(root):
    digest = hashlib.sha256()
    for args in (["git", "rev-parse", "HEAD"], ["git", "status", "--porcelain", "-uall"], ["git", "diff", "HEAD"]):
        digest.update(run(args, root).stdout.encode())
    return digest.hexdigest()


def state_path(session_id):
    os.makedirs(STATE_DIR, exist_ok=True)
    return os.path.join(STATE_DIR, f"{session_id}.json")


def load_state(session_id):
    path = state_path(session_id)
    return json.load(open(path)) if os.path.exists(path) else {}


def save_state(session_id, state):
    json.dump(state, open(state_path(session_id), "w"))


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
    if extension in PRETTIER_EXTENSIONS:
        if node_bin(root, "biome"):
            return [[node_bin(root, "biome"), "check", "--write", path]]
        if node_bin(root, "prettier"):
            commands.append([node_bin(root, "prettier"), "--write", path])
    if extension in JS_EXTENSIONS and node_bin(root, "eslint"):
        commands.append([node_bin(root, "eslint"), path])
    return commands


def stop_commands(root):
    if os.path.exists(os.path.join(root, "go.mod")):
        commands = [["go", "build", "./..."], ["go", "vet", "./..."], ["go", "test", "./..."]]
        if any(os.path.exists(os.path.join(root, c)) for c in (".golangci.yml", ".golangci.yaml")) and shutil.which("golangci-lint"):
            commands.append(["golangci-lint", "run"])
        return commands
    if os.path.exists(os.path.join(root, "Cargo.toml")):
        return [["cargo", "clippy", "--all-targets"], ["cargo", "test"]]
    if os.path.exists(os.path.join(root, "pyproject.toml")):
        commands = [[python_bin(root, "ruff"), "check", "."]] if python_bin(root, "ruff") else []
        if python_bin(root, "mypy") and "[tool.mypy]" in open(os.path.join(root, "pyproject.toml")).read():
            commands.append([python_bin(root, "mypy"), "."])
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


def changed_paths(repo, since_head):
    dirty = run(["git", "status", "--porcelain", "-uall"], repo).stdout.splitlines()
    paths = {line[3:].split(" -> ")[-1] for line in dirty}
    if since_head:
        paths |= set(run(["git", "diff", "--name-only", since_head, "HEAD"], repo).stdout.splitlines())
    return [os.path.join(repo, p) for p in paths]


def message_text(content):
    if isinstance(content, str):
        return content
    return "\n".join(block["text"] for block in content if block.get("type") == "text")


def describe_tool_call(block):
    tool_input = block["input"]
    target = tool_input.get("file_path") or tool_input.get("command") or tool_input.get("pattern") or ""
    return f"{block['name']}: {str(target)[:200]}"


def turn_summary(transcript_path):
    """Returns the agent message the user answered, the user's request, the agent's tool calls since, and its final message."""
    entries = [json.loads(line) for line in open(transcript_path) if line.strip()]
    turn_start = max(
        i for i, e in enumerate(entries)
        if e.get("type") == "user" and not e.get("isMeta") and message_text(e["message"]["content"]).strip()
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
    return (
        replied_to[-REVIEW_LIMITS["request"]:],
        request[-REVIEW_LIMITS["request"]:],
        "\n".join(actions[-REVIEW_LIMITS["actions"]:]) or "(none)",
        final[-REVIEW_LIMITS["final"]:],
    )


def review_completion(replied_to, request, actions, final):
    prompt = REVIEW_PROMPT.format(replied_to=replied_to, request=request, actions=actions, final=final)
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


def completion_gaps(transcript_path):
    return review_completion(*turn_summary(transcript_path))


def snapshot(payload):
    repo = git_root(payload["cwd"])
    if repo:
        head = run(["git", "rev-parse", "HEAD"], repo).stdout.strip()
        save_state(payload["session_id"], {"repo": repo, "fingerprint": tree_fingerprint(repo), "head": head, "blocks": 0})


def check_file(payload):
    path = payload["tool_input"]["file_path"]
    repo = git_root(os.path.dirname(path)) if os.path.isdir(os.path.dirname(path)) else None
    if not repo:
        return
    script = declared_checks(repo)
    if script:
        reports = failures([[script, "file", path]], repo)
    else:
        root = project_root(path, repo)
        reports = failures(file_commands(root, path), root) if root else []
    if reports:
        print(json.dumps({"decision": "block", "reason": "Checks on the edited file failed:\n\n" + "\n\n".join(reports)}))


def check_stop(payload):
    state = load_state(payload["session_id"])
    repo = state.get("repo")
    if not repo or tree_fingerprint(repo) == state["fingerprint"]:
        return
    script = declared_checks(repo)
    if script:
        problems = failures([[script, "stop"]], repo)
    else:
        roots = {project_root(p, repo) for p in changed_paths(repo, state["head"])} - {None}
        problems = [r for root in sorted(roots) for r in failures(stop_commands(root), root)]
    if not problems:
        problems = ["Not finished: " + gap for gap in completion_gaps(payload["transcript_path"])]
    if problems and state["blocks"] < MAX_STOP_BLOCKS:
        state["blocks"] += 1
        save_state(payload["session_id"], state)
        print(json.dumps({"decision": "block", "reason": "The work is not done (CLAUDE.md, Done means proven). Fix the cause, or tell the user why you can't:\n\n" + "\n\n".join(problems)}))
        return
    state.update(fingerprint=tree_fingerprint(repo), blocks=0)
    save_state(payload["session_id"], state)
    if problems:
        print(json.dumps({"systemMessage": "Stop checks still fail after the agent's retry; it stopped with them open."}))


MODES = {"snapshot": snapshot, "file": check_file, "stop": check_stop}

if __name__ == "__main__":
    MODES[sys.argv[1]](json.load(sys.stdin))
