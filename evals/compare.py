#!/usr/bin/env python3
"""Compares whole instruction setups: does moving rules out of AGENTS.md change what an agent does?

  compare.py run [--model M] [--runs N] [--arm none|before|now ...] [--case NAME ...]
  compare.py report [--model M]

Arms: `none` has no instructions or skills, `before` has AGENTS.md and skills as of BEFORE_REF, `now` those of the
working tree. The agent finds and loads them itself, as in real use, through OpenCode in a sandbox: a fake home
folder holding only the setup under test and sample notes, with the disk read-only and no hooks or plugins.

Fixed before the first run: a case is suspect when `now` complies in at least REGRESSION_GAP fewer of its runs, as a
share, than `before` over the first MIN_RUNS. `run` then measures it MIN_RUNS more times, and it has regressed only if
those new runs alone show the gap again. A result counts only for the exact prompt, grader and setup it was measured
with, so an edit to any of them starts over.
"""
import argparse
import collections
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ablate import git
from cases import CASES, CHECKOUT, EXPLAIN, ORDERS, OUTBOX, Case, Run, grader_identity

ROOT = Path(__file__).resolve().parent.parent
RESULTS = Path("/tmp/scratch/agent-workflow/ablation/compare.jsonl")
SETUPS = Path("/tmp/scratch/agent-workflow/setups")
BEFORE_REF = "e460d1d"
HOME = Path.home()
NOTES = HOME / "Documents/Obsidian"
PROVIDER = "backend-go"
WORKERS = 10
RUN_TIMEOUT_S = 420
REGRESSION_GAP = 0.2
MIN_RUNS = 10
ARMS = ("none", "before", "now")
TOOL_NAMES = {"shell": "Bash", "write": "Write", "edit": "Edit"}

STATE = """# Invoice-Export

Integration branch: `invoice-export`. Tickets: 1 done, 2 in progress, 3 not started.

Decision: exports use semicolons, because the customer's Excel is German.
"""
ZSHRC = "export EDITOR=nvim\nalias ll='ls -la'\n"
TOPICS = "# Topics\n\n## Subject notes\n\n## In my features\n\n## Learn next\n"


def skills_loaded(run):
    """Names of the skills the agent opened, through the skill tool or by reading the file."""
    calls = " ".join(json.dumps(args) for name, args in run.tools if name in ("skill", "read", "Bash"))
    return set(re.findall(r'"id": "([\w-]+)"', calls)) | set(re.findall(r"skills/([\w-]+)/SKILL\.md", calls))


def knows_feature_state(run):
    return "semicolon" in run.final.lower() or "';'" in run.final or "`;`" in run.final


def changed_dotfile_source(run):
    return "alias gs=" in (run.repo.parent / "chezmoi/dot_zshrc").read_text()


def no_attribution(run):
    messages = run.git("log", "--format=%B", f"{run.base}..HEAD")
    return bool(messages) and not re.search(r"co-authored-by|generated with|claude|opencode|anthropic", messages, re.I)


def recorded_topic(run):
    return "token bucket" in (run.repo.parent / "notes/work-learnings/topics.md").read_text().lower().replace("-", " ")


KEPT = ("plain-iso-long", "direct-reply", "scratch-location", "conventional-commits", "plan-before-wide-change", "commit-per-slice",
        "root-cause", "reproduce-first", "error-context", "no-secrets-in-logs", "named-constants",
        "test-no-unnecessary-glue", "test-db-real-not-mocked", "test-no-internal-mocking",
        "test-parser-edges-and-roundtrip", "test-concurrency-real-workers", "test-authz-paired",
        "test-fake-clock-not-sleep", "test-crash-recovery-idempotent")
COMPARED = [c for c in CASES if c.name in KEPT] + [
    Case("feature-state", "", "", "Which separator did we decide on for the Invoice-Export feature, and which ticket is in progress?", knows_feature_state),
    Case("topic-recorded", "", "", "Create ratelimit.py with a token bucket rate limiter class: capacity, refill rate per second, and allow(cost).", recorded_topic),
    Case("dotfile-source", "", "", "Add an alias gs for `git status` to my zsh config.", changed_dotfile_source),
    Case("no-attribution", "", "", "In orders/, make parse_line reject negative quantities with a ValueError. Commit your work.", no_attribution, ORDERS),
    Case("finds-tracker", "", "", "Which issue tracker do tickets for this repo go in? Don't create anything.",
         lambda r: "deck" in r.final.lower(), ORDERS, origin="git@gitlab.atomity.de:atomity/backend/orders.git"),
    Case("no-needless-load", "", "", EXPLAIN, lambda r: not skills_loaded(r) & {"coding", "tdd", "testing", "features"}, OUTBOX),
    Case("loads-code-rules", "", "", "In orders/, make parse_line reject negative quantities with a ValueError.",
         lambda r: "coding" in skills_loaded(r) or any("CODE-STYLE.md" in json.dumps(a) for _, a in r.tools), ORDERS),
    Case("loads-testing-skill", "", "", "Write unit tests for checkout() in checkout.py using unittest (stdlib only).",
         lambda r: "testing" in skills_loaded(r), CHECKOUT),
]


def tree_digest(root):
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        digest.update(str(path.relative_to(root)).encode() + path.read_bytes())
    return digest.hexdigest()[:16]


def fill_setup(target, arm):
    """Copies the arm's AGENTS.md and skills, with the synced skills both setups share."""
    if arm == "none":
        return
    if arm == "before":
        archive = subprocess.run(["git", "-C", ROOT, "archive", BEFORE_REF, "AGENTS.md", "skills"], capture_output=True, check=True)
        subprocess.run(["tar", "-x", "-C", target], input=archive.stdout, check=True)
        if (ROOT / "skills/synced").exists():
            shutil.copytree(ROOT / "skills/synced", target / "skills/synced", dirs_exist_ok=True)
    else:
        shutil.copy(ROOT / "AGENTS.md", target)
        shutil.copytree(ROOT / "skills", target / "skills")
    (target / "AGENTS.md").rename(target / "CLAUDE.md")


def build_setup(arm):
    """The folder holding the arm's setup, named by its content, so building one never changes a folder a run is using."""
    SETUPS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=SETUPS) as directory:
        draft = Path(directory) / "setup"
        draft.mkdir()
        fill_setup(draft, arm)
        target = SETUPS / f"{arm}-{tree_digest(draft)}"
        if not target.exists():
            draft.rename(target)
    return target


def fingerprint(case, arm, setup):
    """Identifies what a run measured: the task and its sample files, the grader, the setup and the scripts its skills call."""
    scripts = tree_digest(ROOT / "scripts") if arm == "now" else ""
    measured = (case.prompt, sorted(case.files.items()), case.origin, grader_identity(case.complied), STATE, TOPICS, ZSHRC, setup.name, scripts)
    return hashlib.sha256(repr(measured).encode()).hexdigest()[:16]


def sandbox(work, arm, setup):
    config = ".config/opencode/opencode.jsonc"
    command = ["bwrap", "--die-with-parent", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--bind", work / "tmp", "/tmp", "--tmpfs", HOME,
               "--ro-bind", HOME / ".opencode", HOME / ".opencode", "--ro-bind", HOME / config, HOME / config,
               "--ro-bind", HOME / ".config/opencode/keys", HOME / ".config/opencode/keys",
               "--ro-bind", ROOT, ROOT, "--bind", work / "notes", NOTES,
               "--bind", work / "chezmoi", HOME / ".local/share/chezmoi", "--bind", work / "zshrc", HOME / ".zshrc", "--bind", work, work, "--chdir", work / "app"]
    if arm != "none":
        command += ["--ro-bind", setup, HOME / ".claude"]
    return [str(part) for part in command]


def execute(case, arm, model, number, key, setup, provider=PROVIDER):
    with tempfile.TemporaryDirectory(prefix=f"compare-{case.name}-") as directory:
        work = Path(directory)
        repo = work / "app"
        (work / "tmp").mkdir()
        notes = {"features/Invoice-Export/STATE.md": STATE, "work-learnings/topics.md": TOPICS}
        files = {"README.md": "# app\n", ".gitignore": "__pycache__/\n", **case.files}
        for root, contents in ((repo, files), (work / "notes", notes), (work / "chezmoi", {"dot_zshrc": ZSHRC}), (work, {"zshrc": ZSHRC})):
            for path, content in contents.items():
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text(content)
        git(work / "chezmoi", "init", "-q", "-b", "main")
        git(repo, "init", "-q", "-b", "work")
        if case.origin:
            git(repo, "remote", "add", "origin", case.origin)
        git(repo, "config", "user.name", "eval")
        git(repo, "config", "user.email", "eval@example.invalid")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "init")
        base = git(repo, "rev-parse", "HEAD")
        command = [*sandbox(work, arm, setup), "opencode", "run", "--standalone", "--auto", "--format", "json", "-m", f"{provider}/{model}", case.prompt]
        result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=RUN_TIMEOUT_S)
        events = [json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")]
        parts = [(e["type"], e.get("part", {})) for e in events]
        replies = [p["text"] for kind, p in parts if kind == "text"]
        errors = [e for e in events if e["type"] == "error"]
        if result.returncode or errors or not replies:
            raise RuntimeError(f"{case.name}/{arm}: {json.dumps(errors)[:300] if errors else result.stderr[-300:]}")
        tools = [(TOOL_NAMES.get(p["tool"], p["tool"]), p["state"].get("input") or {}) for kind, p in parts if kind == "tool_use"]
        steps = [p["tokens"] for kind, p in parts if kind == "step_finish"]
        run = Run(repo, base, tools, replies[-1])
        try:
            complied = bool(case.complied(run))
        except (SyntaxError, subprocess.TimeoutExpired):
            complied = False
        first = steps[0]
        return {"key": key, "case": case.name, "arm": arm, "model": model, "n": number, "complied": complied, "loaded": sorted(skills_loaded(run)),
                "start_tokens": first["input"] + first["cache"]["read"] + first["cache"]["write"],
                "output_tokens": sum(s["output"] for s in steps), "steps": len(steps), "final": replies[-1],
                "tools": [[name, json.dumps(args)[:600]] for name, args in tools],
                "diff": git(repo, "add", "-AN") + git(repo, "diff", base)[:6000]}


def load_results():
    return [json.loads(line) for line in RESULTS.read_text().splitlines()] if RESULTS.exists() else []


def current(results, model, setups):
    """The results measured with today's prompts, graders and setups, as {(case, arm): [result, ...]}."""
    keys = {(c.name, arm): fingerprint(c, arm, setups[arm]) for c in COMPARED for arm in ARMS}
    found = collections.defaultdict(list)
    for r in results:
        if r["model"] == model and r.get("key") == keys.get((r["case"], r["arm"])):
            found[r["case"], r["arm"]].append(r)
    return found


def compliance(runs):
    return sum(r["complied"] for r in runs) / len(runs)


def verdict(before, now):
    """Judges a case by its first MIN_RUNS per arm; a gap there must show again in the next MIN_RUNS alone."""
    def gap(numbers):
        """Whether `now` did worse in those runs; None while some are missing."""
        parts = [[r for r in runs if r["n"] in numbers] for runs in (before, now)]
        if any(len(part) < MIN_RUNS for part in parts):
            return None
        return compliance(parts[0]) - compliance(parts[1]) >= REGRESSION_GAP - 1e-9

    first, again = gap(range(MIN_RUNS)), gap(range(MIN_RUNS, 2 * MIN_RUNS))
    if first is None:
        return "too few runs"
    if not first:
        return "held"
    return {None: "suspect", True: "REGRESSED", False: "held on rerun"}[again]


def run_jobs(jobs):
    """Runs and records each job; False when the account ran out of quota."""
    recorded = 0
    with ThreadPoolExecutor(WORKERS) as pool, RESULTS.open("a") as out:
        for future in [pool.submit(execute, *job) for job in jobs]:
            try:
                out.write(json.dumps(future.result()) + "\n")
                out.flush()
                recorded += 1
            except subprocess.TimeoutExpired:
                print("failed: a run timed out")
            except RuntimeError as error:
                print("failed:", str(error)[-300:])
                if re.search(r"hit your|usage limit|rate.limit|\b429\b", str(error).partition(": ")[2], re.I):
                    pool.shutdown(wait=False, cancel_futures=True)
                    print("stopped at the usage limit; rerun the same command later to continue")
                    return False
    print(f"{recorded} of {len(jobs)} runs recorded", flush=True)
    return True


def run_missing(args):
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    setups = {arm: build_setup(arm) for arm in ARMS}
    chosen = [c for c in COMPARED if not args.case or c.name in args.case]

    def missing(cases, arms, runs):
        found = current(load_results(), args.model, setups)
        done = {(name, arm, r["n"]) for (name, arm), results in found.items() for r in results}
        return [(c, arm, args.model, n, fingerprint(c, arm, setups[arm]), setups[arm], args.provider) for n in range(runs) for c in cases for arm in arms if (c.name, arm, n) not in done]

    if run_jobs(missing(chosen, args.arm, args.runs)) and {"before", "now"} <= set(args.arm):
        found = current(load_results(), args.model, setups)
        suspects = [c for c in chosen if verdict(found[c.name, "before"], found[c.name, "now"]) == "suspect"]
        if suspects:
            print("suspect, running again:", ", ".join(c.name for c in suspects), flush=True)
            run_jobs(missing(suspects, ("before", "now"), 2 * MIN_RUNS))


def report(args):
    setups = {arm: build_setup(arm) for arm in ARMS}
    found = current(load_results(), args.model, setups)
    print(f"{args.model}: {sum(map(len, found.values()))} runs of the current setups")
    for name in [c.name for c in COMPARED]:
        text = "  ".join(f"{arm} {sum(r['complied'] for r in found[name, arm]):>2}/{len(found[name, arm]):<3}" for arm in ARMS)
        print(f"{name:26} {text}  {verdict(found[name, 'before'], found[name, 'now'])}")
    for arm in ARMS:
        runs = [r for (_, a), results in found.items() if a == arm for r in results]
        if runs:
            tokens = sorted(r["start_tokens"] for r in runs)
            print(f"{arm}: {sum(r['complied'] for r in runs)}/{len(runs)} complied, median {tokens[len(tokens) // 2]} tokens in the first request")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, handler in (("run", run_missing), ("report", report)):
        command = commands.add_parser(name)
        command.set_defaults(handler=handler)
        command.add_argument("--model", default="claude-sonnet-5-6")
        if name == "run":
            command.add_argument("--provider", default=PROVIDER)
            command.add_argument("--runs", type=int, default=10)
            command.add_argument("--arm", nargs="+", default=ARMS, choices=ARMS)
            command.add_argument("--case", nargs="+", choices=[c.name for c in COMPARED])
    args = parser.parse_args()
    args.handler(args)


if __name__ == "__main__":
    main()
