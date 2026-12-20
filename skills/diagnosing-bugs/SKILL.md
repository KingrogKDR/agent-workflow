---
name: diagnosing-bugs
description: Diagnosis loop for hard bugs and performance regressions; use when the user says "diagnose"/"debug this" or reports something broken/throwing/failing/slow.
---

Work the phases in order; skip one only with an explicit justification. While exploring, read `GLOSSARY.md` if it exists and the ADRs in the area.

**Redact** every secret in the commands, outputs and artifacts you show: write `<REDACTED>` in its place. Build loops on env vars so credentials stay in the environment; captured artifacts carry auth headers, so quote only the lines that carry the signal. When the redacted output can't diagnose the bug, say so and ask the user.

## 1. Build a feedback loop

This is the skill: with a **tight** pass/fail signal that goes red on _this_ bug, bisection, hypotheses and instrumentation just consume it. Spend disproportionate effort here; be aggressive, be creative, refuse to give up. Construct and tighten the loop with [`LOOPS.md`](LOOPS.md).

When you genuinely cannot build one, stop and say so, list what you tried, and ask for (a) access to an environment that reproduces it, (b) a redacted captured artifact (HAR file, log dump, core dump, screen recording with timestamps), or (c) permission to add temporary production instrumentation.

Done when you can name **one command** (script path, test invocation, curl) you have already run at least once, shown with its redacted output, that is:

- [ ] **Red-capable**: drives the actual bug code path and asserts the user's exact symptom, so it goes red on this bug and green once fixed; "runs without erroring" is not enough.
- [ ] **Deterministic**: same verdict every run (flaky bugs: a pinned, high reproduction rate).
- [ ] **Fast**: seconds, not minutes.
- [ ] **Agent-runnable**: runs unattended; a human only via [`scripts/hitl-loop.template.sh`](scripts/hitl-loop.template.sh).

Reading code to build a theory before this command exists is the exact failure this skill prevents: stop. No red-capable command, no Phase 2.

## 2. Reproduce and minimise

Run the loop and watch it go red. Confirm:

- [ ] It shows the failure mode the **user** described, not a nearby one.
- [ ] It reproduces across runs (non-deterministic bugs: at a rate high enough to debug against).
- [ ] You captured the exact symptom (error message, wrong output, slow timing) to verify the fix against.

Then shrink it to the **smallest scenario that still goes red**: cut inputs, callers, config, data and steps one at a time, re-running the loop after each cut.

Done when every remaining element is load-bearing: removing any one turns the loop green.

## 3. Hypothesise

Before testing any, write **3–5 ranked hypotheses**, each **falsifiable**: "If <X> is the cause, then <changing Y> will make the bug disappear / <changing Z> will make it worse." Sharpen or discard any whose prediction you can't state.

Show the ranked list to the user before testing; they may re-rank it or rule some out. When the user is AFK, proceed on your ranking.

## 4. Instrument

Each probe tests one Phase 3 prediction; change one variable at a time. Prefer a debugger or REPL where the environment supports one, then targeted logs at the boundaries that distinguish hypotheses; never log everything and grep. Tag every debug log with a unique prefix, such as `[DEBUG-a4f2]`.

**Performance regressions**: establish a baseline measurement (timing harness, `performance.now()`, profiler, query plan), then bisect. Measure first, fix second. Vet every reported or decision-making number against [`BENCHMARKING.md`](BENCHMARKING.md).

## 5. Fix and regression test

Fix and test to [`../CODE-STYLE.md`](../CODE-STYLE.md); a fixed bug deserves a test. Write it **before the fix**, at a **correct seam**: one where the test exercises the real bug pattern as it occurs at the call site. A too-shallow seam (a single-caller test for a bug that needs several callers, a unit test that can't replicate the triggering chain) gives false confidence. No correct seam is itself the finding: the architecture prevents locking the bug down; note it for Phase 6.

At a correct seam:

1. Turn the minimised repro into a failing test.
2. Watch it fail. If you forced the red by mutating code or a fixture, `diff` against a pristine copy to prove the mutation landed.
3. Apply the fix.
4. Watch it pass.
5. Re-run the Phase 1 loop against the original, un-minimised scenario.

## 6. Clean up

Done when:

- [ ] The original repro no longer reproduces (Phase 1 loop re-run).
- [ ] The regression test passes, or the missing seam is documented.
- [ ] Every `[DEBUG-...]` log is removed (`grep` the prefix).
- [ ] Throwaway harnesses and prototypes are deleted or kept in scratch.
- [ ] The commit or PR message states the hypothesis that proved correct.
