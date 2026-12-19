#!/usr/bin/env python3
"""Runs a repo's checks so failures reach the agent before it reports done (CLAUDE.md, Done means proven).

Modes, each reading its hook payload on stdin:
  snapshot  UserPromptSubmit: fingerprints the working tree, so `stop` can tell whether the turn changed it.
  file      PostToolUse on Edit/Write/MultiEdit: formats and lints the edited file.
  stop      Stop: typechecks, lints and tests every project the turn touched.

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
MAX_STOP_BLOCKS = 3  # Lets a turn end on checks the agent can't fix, so the user sees them instead of a loop.
OUTPUT_TAIL_LINES = 80
PROJECT_MARKERS = ["go.mod", "package.json", "pyproject.toml", "Cargo.toml"]
JS_EXTENSIONS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
PRETTIER_EXTENSIONS = JS_EXTENSIONS | {".json", ".css", ".scss", ".html", ".yaml", ".yml"}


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
        reports = failures([[script, "stop"]], repo)
    else:
        roots = {project_root(p, repo) for p in changed_paths(repo, state["head"])} - {None}
        reports = [r for root in sorted(roots) for r in failures(stop_commands(root), root)]
    if not reports:
        state.update(fingerprint=tree_fingerprint(repo), blocks=0)
        save_state(payload["session_id"], state)
        return
    if state["blocks"] >= MAX_STOP_BLOCKS:
        state.update(fingerprint=tree_fingerprint(repo), blocks=0)
        save_state(payload["session_id"], state)
        print(json.dumps({"systemMessage": f"Checks still fail after {MAX_STOP_BLOCKS} attempts; the agent stopped without fixing them."}))
        return
    state["blocks"] += 1
    save_state(payload["session_id"], state)
    print(json.dumps({"decision": "block", "reason": "Checks fail, so the work is not done (CLAUDE.md, Done means proven). Fix the cause, or tell the user why you can't:\n\n" + "\n\n".join(reports)}))


MODES = {"snapshot": snapshot, "file": check_file, "stop": check_stop}
MODES[sys.argv[1]](json.load(sys.stdin))
