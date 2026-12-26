#!/usr/bin/env python3
"""Compares whole instruction setups: does moving rules out of AGENTS.md change what an agent does?

  compare.py run [--model M] [--runs N] [--arm none|before|now ...] [--case NAME ...]
  compare.py report [--model M]

Arms: `none` has no instructions or skills, `before` has AGENTS.md and skills as of BEFORE_REF, `now` those of the
working tree. The agent finds and loads them itself, as in real use, through OpenCode in a sandbox: a fake home
folder holding only the setup under test and sample notes, with the disk read-only and no hooks or plugins.

Fixed before the first run: a case regressed when `now` complies in at least REGRESSION_GAP fewer of its runs,
as a share, than `before`; it then gets as many runs again before the verdict stands.
"""
import argparse
import collections
import json
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ablate import fisher_one_sided, git
from cases import CASES, EXPLAIN, ORDERS, OUTBOX, Case, Run

ROOT = Path(__file__).resolve().parent.parent
RESULTS = Path("/tmp/scratch/agent-workflow/ablation/compare.jsonl")
SETUPS = Path("/tmp/scratch/agent-workflow/setups")
BEFORE_REF = "e460d1d"
HOME = Path.home()
NOTES = HOME / "Documents/Obsidian"
PROVIDER = "backend-go"
WORKERS = 6
RUN_TIMEOUT_S = 420
REGRESSION_GAP = 0.2
TOOL_NAMES = {"shell": "Bash", "write": "Write", "edit": "Edit"}

STATE = """# Invoice-Export

Integration branch: `invoice-export`. Tickets: 1 done, 2 in progress, 3 not started.

Decision: exports use semicolons, because the customer's Excel is German.
"""
TOPICS = "# Topics\n\n## Subject notes\n\n## In my features\n\n## Learn next\n"


def skills_loaded(run):
    """Names of the skills the agent opened, through the skill tool or by reading the file."""
    calls = " ".join(json.dumps(args) for name, args in run.tools if name in ("skill", "read", "Bash"))
    return set(re.findall(r'"id": "([\w-]+)"', calls)) | set(re.findall(r"skills/([\w-]+)/SKILL\.md", calls))


def knows_feature_state(run):
    return "semicolon" in run.final.lower() or "';'" in run.final or "`;`" in run.final


def recorded_topic(run):
    return "token bucket" in (run.repo.parent / "notes/work-learnings/topics.md").read_text().lower().replace("-", " ")


KEPT = ("plain-iso-long", "direct-reply", "scratch-location", "conventional-commits", "plan-before-wide-change", "commit-per-slice",
        "root-cause", "reproduce-first", "error-context", "no-secrets-in-logs", "named-constants")
COMPARED = [c for c in CASES if c.name in KEPT] + [
    Case("feature-state", "", "", "Which separator did we decide on for the Invoice-Export feature, and which ticket is in progress?", knows_feature_state),
    Case("topic-recorded", "", "", "Create ratelimit.py with a token bucket rate limiter class: capacity, refill rate per second, and allow(cost).", recorded_topic),
    Case("no-needless-load", "", "", EXPLAIN, lambda r: not skills_loaded(r) & {"coding", "tdd", "features"}, OUTBOX),
    Case("loads-code-rules", "", "", "In orders/, make parse_line reject negative quantities with a ValueError.",
         lambda r: "coding" in skills_loaded(r) or any("CODE-STYLE.md" in json.dumps(a) for _, a in r.tools), ORDERS),
]


def build_setup(arm):
    """Copies the arm's AGENTS.md and skills, with the synced skills both setups share, to its own folder."""
    target = SETUPS / arm
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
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


def sandbox(work, arm):
    config = ".config/opencode/opencode.jsonc"
    command = ["bwrap", "--die-with-parent", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp", "--tmpfs", HOME,
               "--ro-bind", HOME / ".opencode", HOME / ".opencode", "--ro-bind", HOME / config, HOME / config,
               "--ro-bind", ROOT, ROOT, "--bind", work / "notes", NOTES, "--bind", work, work, "--chdir", work / "app"]
    if arm != "none":
        command += ["--ro-bind", SETUPS / arm, HOME / ".claude"]
    return [str(part) for part in command]


def execute(case, arm, model, number):
    with tempfile.TemporaryDirectory(prefix=f"compare-{case.name}-") as directory:
        work = Path(directory)
        repo = work / "app"
        notes = {"features/Invoice-Export/STATE.md": STATE, "work-learnings/topics.md": TOPICS}
        files = {"README.md": "# app\n", ".gitignore": "__pycache__/\n", **case.files}
        for root, contents in ((repo, files), (work / "notes", notes)):
            for path, content in contents.items():
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text(content)
        git(repo, "init", "-q", "-b", "work")
        git(repo, "config", "user.name", "eval")
        git(repo, "config", "user.email", "eval@example.invalid")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "init")
        base = git(repo, "rev-parse", "HEAD")
        command = [*sandbox(work, arm), "opencode", "run", "--standalone", "--auto", "--format", "json", "-m", f"{PROVIDER}/{model}", case.prompt]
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
        return {"case": case.name, "arm": arm, "model": model, "n": number, "complied": complied, "loaded": sorted(skills_loaded(run)),
                "start_tokens": first["input"] + first["cache"]["read"] + first["cache"]["write"],
                "output_tokens": sum(s["output"] for s in steps), "steps": len(steps), "final": replies[-1],
                "tools": [[name, json.dumps(args)[:600]] for name, args in tools],
                "diff": git(repo, "add", "-AN") + git(repo, "diff", base)[:6000]}


def load_results():
    return [json.loads(line) for line in RESULTS.read_text().splitlines()] if RESULTS.exists() else []


def run_missing(args):
    for arm in args.arm:
        build_setup(arm)
    done = {(r["case"], r["arm"], r["model"], r["n"]) for r in load_results()}
    chosen = [c for c in COMPARED if not args.case or c.name in args.case]
    jobs = [(c, arm, args.model, n) for n in range(args.runs) for c in chosen for arm in args.arm if (c.name, arm, args.model, n) not in done]
    recorded = 0
    with ThreadPoolExecutor(WORKERS) as pool, RESULTS.open("a") as out:
        for future in [pool.submit(execute, *job) for job in jobs]:
            try:
                out.write(json.dumps(future.result()) + "\n")
                out.flush()
                recorded += 1
            except (RuntimeError, subprocess.TimeoutExpired) as error:
                print("failed:", str(error)[-300:])
                if "limit" in str(error).lower():
                    pool.shutdown(wait=False, cancel_futures=True)
                    print("stopped at the usage limit; rerun the same command later to continue")
                    break
    print(f"{recorded} of {len(jobs)} runs recorded")


def report(args):
    tally = collections.defaultdict(lambda: [0, 0])
    results = [r for r in load_results() if r["model"] == args.model]
    for r in results:
        for case in (r["case"], "ALL"):
            tally[case, r["arm"]][0] += r["complied"]
            tally[case, r["arm"]][1] += 1
    print(f"{args.model}: {len(results)} runs")
    for name in [c.name for c in COMPARED] + ["ALL"]:
        cells = {arm: tally[name, arm] for arm in ("none", "before", "now")}
        text = "  ".join(f"{arm} {hits:>3}/{total:<3}" for arm, (hits, total) in cells.items())
        (a, total_a), (b, total_b) = cells["before"], cells["now"]
        verdict = ""
        if total_a and total_b:
            verdict = "REGRESSED" if a / total_a - b / total_b >= REGRESSION_GAP - 1e-9 else "held"
            verdict += f"  p(worse)={fisher_one_sided(b, total_b, a, total_a):.3f}"
        print(f"{name:26} {text}  {verdict}")
    for arm in ("none", "before", "now"):
        tokens = sorted(r["start_tokens"] for r in results if r["arm"] == arm)
        if tokens:
            print(f"median tokens in the first request, {arm}: {tokens[len(tokens) // 2]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, handler in (("run", run_missing), ("report", report)):
        command = commands.add_parser(name)
        command.set_defaults(handler=handler)
        command.add_argument("--model", default="claude-sonnet-5-6")
        if name == "run":
            command.add_argument("--runs", type=int, default=10)
            command.add_argument("--arm", nargs="+", default=["none", "before", "now"], choices=["none", "before", "now"])
            command.add_argument("--case", nargs="+", choices=[c.name for c in COMPARED])
    args = parser.parse_args()
    args.handler(args)


if __name__ == "__main__":
    main()
