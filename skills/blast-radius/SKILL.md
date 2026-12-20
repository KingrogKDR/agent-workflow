---
name: blast-radius
description: "Find what a change breaks beyond grep and prove the safety fact by running real code."
disable-model-invocation: true
---

Find what a change could break somewhere else before it ships, and prove the one or two facts its safety depends on by running real code. Listing callers via grep is not the job; the job is the breakage grep misses.

## Proof ladder

Push each safety-critical fact as far down this ladder as is cheap, and state where it stopped:

1. You said so (worthless on its own).
2. You pointed at a real `file:line` or pinned library source.
3. You walked the failure path step by step and showed it cannot reach.
4. You ran a script or test against the real code that fails loud if you are wrong.
5. You reproduced or verified it in the running app.

## Steps

1. **Read the change.** Inspect the diff, commits, and PR: every added, changed, or deleted symbol and any implicit behaviour change.
2. **Find the one safety fact.** Most risky-looking changes are safe because of a single fact. Name it and spend your effort proving or refuting it instead of listing maybes.
3. **Look where grep stops.** Read pinned library source and local patches. Trace timing (async, microtasks, teardown, locks). Follow wire formats, JSON payloads, DB schemas/migrations, cross-language consumers, feature flags, and callers multiple hops downstream.
4. **Assess honestly.** Give each confirmed risk a realistic likelihood and impact, citing real `file:line`. Separate cleared checks from open risks.
5. **Prove it.** Write a small throwaway script or test in scratch (`/tmp/scratch/<repo-name>/`) that exercises the real code, run it, and capture the output. For wide or high-stakes changes, spawn 2 parallel subagents to check independently and merge findings.

## Output

- **What it does**: what changed, including non-obvious effects.
- **The one fact it's safe because of**: the fact, proof-ladder step reached, and command/output (or **unproven**).
- **Risks**: how each breaks, `file:line`, likelihood/impact, and proof.
- **Cleared**: what you checked and why it is safe.
- **Before merge**: cheapest test or repro that locks down the real risk.
