---
name: debug
description: Diagnosis loop for hard bugs and performance regressions; use when the user says "diagnose"/"debug this" or reports something broken/throwing/failing/slow.
---

Work the phases in order; skip one only with an explicit justification. While exploring, read `GLOSSARY.md` if it exists and the ADRs in the area.

**Redact** every secret in the commands, outputs and artifacts you show: write `<REDACTED>` in its place. Build loops on env vars so credentials stay in the environment; captured artifacts carry auth headers, so quote only the lines that carry the signal. When the redacted output can't diagnose the bug, say so and ask the user.

## 1. Build a feedback loop

Spend most of your effort here: a **tight** pass/fail signal that goes red on _this_ bug makes the later phases easy. Construct and tighten the loop with [`LOOPS.md`](LOOPS.md).

When you genuinely cannot build one, stop and say so, list what you tried, and ask for (a) access to an environment that reproduces it, (b) a redacted captured artifact (HAR file, log dump, core dump, screen recording with timestamps), or (c) permission to add temporary production instrumentation.

Done when you can name **one command** (script path, test invocation, curl) you have already run at least once, shown with its redacted output, that is:

- [ ] **Red-capable**: drives the actual bug code path and asserts the user's exact symptom, so it goes red on this bug and green once fixed; "runs without erroring" is not enough.
- [ ] **Deterministic**: same verdict every run (flaky bugs: a pinned, high reproduction rate).
- [ ] **Fast**: seconds, not minutes.
- [ ] **Agent-runnable**: runs unattended; a human only via [`scripts/hitl-loop.template.sh`](scripts/hitl-loop.template.sh).

Build no theory from reading code before this command exists.

## 2. Reproduce and minimise

Run the loop and watch it go red. Confirm:

- [ ] It shows the failure mode the **user** described, not a nearby one.
- [ ] It reproduces across runs (non-deterministic bugs: at a rate high enough to debug against).
- [ ] You captured the exact symptom (error message, wrong output, slow timing) to verify the fix against.

Then shrink it to the **smallest scenario that still goes red**: cut inputs, callers, config, data and steps one at a time, re-running the loop after each cut.

Done when every remaining element is load-bearing: removing any one turns the loop green.

## 3 to 6. Hypothesise, instrument, fix, clean up

Once the minimised scenario goes red, read [`FIX.md`](FIX.md) and work its phases in order.
