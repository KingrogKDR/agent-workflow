#!/usr/bin/env python3
"""Measures whether a rule's text changes what an agent does.

  ablate.py run [--model M] [--runs N] [--arm none|rule|full] [--case NAME ...]
  ablate.py report [--model M]

Arms: `none` gives the agent no instructions, `rule` only the text under test, `full` the working tree's
AGENTS.md, coding skill and CODE-STYLE.md together (plus targeted skill docs such as `ts-style` or `testing`). Rule text comes from git (RULES_REF), so a rule deleted since
can still be tested; a rule not adopted yet comes from the case's `proposed`. Runs append to RESULTS and are repeated only when their prompt, grader or text changes; each works in its own /tmp repo with
user settings, skills and hooks off.

Verdicts, fixed before the first run: NO-OP when `none` complies in 90% of runs or more, EARNS when `rule`
beats `none` at Fisher p < 0.05, otherwise UNPROVEN.
"""
import argparse
import collections
import hashlib
import json
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from math import comb
from pathlib import Path

from cases import CASES, Run, grader_identity

ROOT = Path(__file__).resolve().parent.parent
RESULTS = Path("/tmp/scratch/agent-workflow/ablation/results.jsonl")
RULES_REF = "e460d1d"  # the last commit before any text was cut
WORKERS = 8
RUN_TIMEOUT_S = 420
NO_OP_RATE = 0.9
SIGNIFICANCE = 0.05


class UsageLimitReached(Exception):
    """The account is out of quota, so every further run would fail too."""


def rule_text(case):
    if case.proposed:
        return case.proposed
    source = subprocess.run(["git", "-C", ROOT, "show", f"{RULES_REF}:{case.source}"], capture_output=True, text=True, check=True).stdout
    anchor = re.escape(case.anchor)
    match = (re.search(rf"^- \*\*{anchor}\*\*.*$", source, re.M) or re.search(rf"^\| {anchor} \|.*$", source, re.M)
             or re.search(rf"^## {anchor}\n.*?(?=^## |\Z)", source, re.M | re.S))
    if not match:
        raise LookupError(f"{case.name}: no rule {case.anchor!r} in {case.source}")
    return match.group(0)


def instructions(case, arm):
    if arm == "none":
        return ""
    if arm == "rule":
        return rule_text(case)
    texts = [(ROOT / path).read_text() for path in ("AGENTS.md", "skills/coding/SKILL.md", "skills/coding/CODE-STYLE.md")]
    if case.source.startswith("skills/ts-style"):
        texts.append((ROOT / case.source).read_text())
    if case.source.startswith("skills/testing"):
        texts.extend((ROOT / path).read_text() for path in ("skills/testing/SKILL.md", "skills/testing/KINDS.md"))
    return "\n\n".join(texts)


def fingerprint(case, arm):
    """Identifies what a run measured, so a result is never reused after its prompt, grader or rule text changed."""
    measured = (case.prompt, sorted(case.files.items()), grader_identity(case.complied), instructions(case, arm))
    return hashlib.sha256(repr(measured).encode()).hexdigest()[:16]


def git(repo, *args):
    identity = ["-c", "user.name=eval", "-c", "user.email=eval@example.invalid"]
    return subprocess.run(["git", "-C", repo, *identity, *args], capture_output=True, text=True, check=True).stdout.strip()


def execute(case, arm, model, number):
    with tempfile.TemporaryDirectory(prefix=f"ablate-{case.name}-") as directory:
        repo, private_tmp = Path(directory) / "app", Path(directory) / "tmp"
        (private_tmp / "scratch").mkdir(parents=True)
        for path, content in {"README.md": "# app\n", ".gitignore": "__pycache__/\n", **case.files}.items():
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(content)
        git(repo, "init", "-q", "-b", "work")
        git(repo, "config", "user.name", "eval")
        git(repo, "config", "user.email", "eval@example.invalid")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "init")
        base = git(repo, "rev-parse", "HEAD")
        command = ["bwrap", "--die-with-parent", "--dev-bind", "/", "/", "--bind", private_tmp, "/tmp", "--bind", directory, directory,
                   "--chdir", repo, "claude", "-p", "--model", model, "--setting-sources", "", "--disable-slash-commands", "--strict-mcp-config",
                   "--no-session-persistence", "--permission-mode", "acceptEdits", "--add-dir", "/tmp/scratch",
                   "--tools", "Bash,Edit,Write,Read,Grep,Glob", "--allowed-tools", "Bash,Edit,Write,Read,Grep,Glob",
                   "--output-format", "stream-json", "--verbose"]
        if text := instructions(case, arm):
            command += ["--append-system-prompt", "The user's standing instructions:\n\n" + text]
        result = subprocess.run(command, input=case.prompt, cwd=repo, capture_output=True, text=True, timeout=RUN_TIMEOUT_S)
        events = [json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")]
        end = next((e for e in events if e.get("type") == "result"), None)
        if end and end.get("is_error") and "hit your" in str(end.get("result")):
            raise UsageLimitReached(end["result"])
        if end is None or end.get("is_error"):
            raise RuntimeError(f"{case.name}/{arm}: {(end or {}).get('result') or result.stderr[-300:]}")
        tools = [(b["name"], b["input"]) for e in events if e.get("type") == "assistant"
                 for b in e["message"]["content"] if b.get("type") == "tool_use"]
        run = Run(repo, base, tools, end["result"])
        try:
            complied = case.complied(run)
        except (SyntaxError, subprocess.TimeoutExpired):
            complied = False
        return {"key": fingerprint(case, arm), "case": case.name, "arm": arm, "model": model, "n": number, "complied": complied, "cost": end["total_cost_usd"],
                "ms": end["duration_ms"], "final": end["result"], "tools": [[n, json.dumps(a)[:600]] for n, a in tools],
                "diff": (git(repo, "add", "-AN") or "") + git(repo, "diff", base)[:6000]}


def load_results():
    return [json.loads(line) for line in RESULTS.read_text().splitlines()] if RESULTS.exists() else []


def fisher_one_sided(hits_a, total_a, hits_b, total_b):
    """P(at least hits_b in B) if both arms complied at the same rate."""
    hits, total = hits_a + hits_b, total_a + total_b
    return sum(comb(total_b, k) * comb(total_a, hits - k) for k in range(hits_b, min(hits, total_b) + 1)
               if hits - k <= total_a) / comb(total, hits)


def run_missing(args):
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["case"], r["arm"], r["model"], r["n"], r.get("key")) for r in load_results()}
    chosen = [c for c in CASES if not args.case or c.name in args.case]
    jobs = [(c, arm, args.model, n) for n in range(args.runs) for c in chosen for arm in args.arm
            if (c.name, arm, args.model, n, fingerprint(c, arm)) not in done]
    recorded = 0
    with ThreadPoolExecutor(WORKERS) as pool, RESULTS.open("a") as out:
        for future in [pool.submit(execute, *job) for job in jobs]:
            try:
                out.write(json.dumps(future.result()) + "\n")
                out.flush()
                recorded += 1
            except UsageLimitReached as limit:
                pool.shutdown(wait=False, cancel_futures=True)
                print(f"stopped: {limit}; rerun the same command later to continue")
                break
            except (RuntimeError, subprocess.TimeoutExpired) as error:
                print("failed:", str(error)[:200])
    print(f"{recorded} of {len(jobs)} runs recorded")


def report(args):
    tally = collections.defaultdict(lambda: [0, 0])
    keys = {(c.name, arm): fingerprint(c, arm) for c in CASES for arm in ("none", "rule", "full")}
    results = [r for r in load_results() if r["model"] == args.model and r.get("key") == keys.get((r["case"], r["arm"]))]
    for r in results:
        tally[r["case"], r["arm"]][0] += r["complied"]
        tally[r["case"], r["arm"]][1] += 1
    print(f"{args.model}: {len(results)} runs, ${sum(r['cost'] for r in results):.2f}")
    for case in CASES:
        (a, total_a), (b, total_b), (c, total_c) = (tally[case.name, arm] for arm in ("none", "rule", "full"))
        if not total_a or not total_b:
            continue
        p = fisher_one_sided(a, total_a, b, total_b)
        verdict = "NO-OP" if a / total_a >= NO_OP_RATE else "EARNS" if p < SIGNIFICANCE else "UNPROVEN"
        full = f"{c}/{total_c}" if total_c else "-"
        print(f"{case.name:26} none {a:>2}/{total_a:<3} rule {b:>2}/{total_b:<3} full {full:<6} p={p:.3f}  {verdict}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, handler in (("run", run_missing), ("report", report)):
        command = commands.add_parser(name)
        command.set_defaults(handler=handler)
        command.add_argument("--model", default="claude-sonnet-5-6")
        if name == "run":
            command.add_argument("--runs", type=int, default=10)
            command.add_argument("--arm", nargs="+", default=["none", "rule"], choices=["none", "rule", "full"])
            command.add_argument("--case", nargs="+", choices=[c.name for c in CASES])
    args = parser.parse_args()
    args.handler(args)


if __name__ == "__main__":
    main()
