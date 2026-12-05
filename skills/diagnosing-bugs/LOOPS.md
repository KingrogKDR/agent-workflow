# Feedback loops

## Constructions, roughly in order

1. **Failing test** at whatever seam reaches the bug: unit, integration, e2e.
2. **Curl / HTTP script** against a running dev server.
3. **CLI invocation** with a fixture input, diffing stdout against a known-good snapshot.
4. **Headless browser script** (Playwright, Puppeteer) driving the UI and asserting on DOM, console or network.
5. **Captured-trace replay**: save a real request, payload or event log to disk; replay it through the code path in isolation.
6. **Throwaway harness**: a minimal subset of the system (one service, mocked deps) exercising the bug path with a single function call.
7. **Property / fuzz loop**: for "sometimes wrong output", run 1000 random inputs and look for the failure mode.
8. **Bisection harness**: when the bug appeared between two known states (commit, dataset, version), automate "boot at state X, check, repeat" so `git bisect run` drives it.
9. **Differential loop**: run the same input through old vs new version (or two configs) and diff the outputs.
10. **HITL script**: last resort, when a human must act; see below.

## Tighten

Once you have a loop, make it:

- **Faster**: cache setup, skip unrelated init, narrow the test scope.
- **Sharper**: assert on the specific symptom, not "didn't crash".
- **Deterministic**: pin time, seed the RNG, isolate the filesystem, freeze the network.

A 30-second flaky loop is barely better than none; a 2-second deterministic one is tight.

## Non-deterministic bugs

Aim for a **higher reproduction rate**, not a clean repro: loop the trigger 100×, parallelise, add stress, narrow timing windows, inject sleeps. Keep raising the rate until it's debuggable: 50% is, 1% is not.

## HITL script

Copy [`scripts/hitl-loop.template.sh`](scripts/hitl-loop.template.sh), replace the steps between the edit markers, and run it with `bash`; the user follows its prompts in their terminal. `step "<instruction>"` shows an instruction and waits for Enter; `capture VAR "<question>"` reads the answer into `VAR`. Print every captured value at the end as `KEY=VALUE` and parse that output. `capture` echoes its answer to the terminal you read, so capture observations only and leave signing in to a `step`.
