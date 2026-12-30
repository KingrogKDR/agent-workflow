# From reproduction to fix

Phases 3 to 6 of [`SKILL.md`](SKILL.md). Start here only with a minimised, red reproduction.

## 3. Hypothesise

Before testing any, write **3–5 ranked hypotheses**, each **falsifiable**: "If <X> is the cause, then <changing Y> will make the bug disappear / <changing Z> will make it worse." Sharpen or discard any whose prediction you can't state.

Show the ranked list to the user before testing; they may re-rank it or rule some out. When the user is AFK, proceed on your ranking. If 2 hypotheses fail on a Tier 2 model, delegate root-cause analysis to a `model: "opus"` subagent or ask the user to switch up.

## 4. Instrument

Each probe tests one Phase 3 prediction; change one variable at a time. Prefer a debugger or REPL where the environment supports one, then targeted logs at the boundaries that distinguish hypotheses; never log everything and grep. Tag every debug log with a unique prefix, such as `[DEBUG-a4f2]`.

**Performance regressions**: establish a baseline measurement (timing harness, `performance.now()`, profiler, query plan), then bisect. Measure first, fix second. Vet every reported or decision-making number against [`BENCHMARKING.md`](BENCHMARKING.md).

## 5. Fix and regression test

Fix and test to [`../coding/CODE-STYLE.md`](../coding/CODE-STYLE.md) and [`../testing/SKILL.md`](../testing/SKILL.md); a fixed bug deserves a test. Write it **before the fix**, at a **correct seam**: one where the test exercises the real bug pattern as it occurs at the call site. A too-shallow seam (a single-caller test for a bug that needs several callers, a unit test that can't replicate the triggering chain) gives false confidence. No correct seam is itself the finding: the architecture prevents locking the bug down; note it for Phase 6.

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
