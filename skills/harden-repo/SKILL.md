---
name: harden-repo
description: "Audit repeat agent mistakes in a repo and eliminate each at the highest structural level."
disable-model-invocation: true
---

Find mistakes agents keep repeating in this repo and make each impossible for the next agent. Assume every contributor sees only the files it opened, copies the nearest example, and takes the shortest path that compiles.

## 1. Find mistake classes

Read recent commits, reverts, review comments, agent instructions, and workaround comments. Group mistakes into classes; a class counts once it has happened at least twice.

## 2. Fix at the highest level that works

1. **Architecture**: give each state one owner and each task one supported way; hide internals so the wrong import fails; replace hand-synced lists with one source of truth; delete dead paths an agent would copy.
2. **Types, lint, or hook**: make the bad state unrepresentable in types. If bad code still compiles, add a lint, CI check, or hook rule (`hooks/guard.py` / `hooks/checks.py`) whose error message names the replacement file, type, or function. For widespread legacy patterns, ratchet on new occurrences only.
3. **Behavioral test**: add or tighten a test that fails when the behaviour breaks and stays green on internal refactors.
4. **Docs or rules (last)**: only for judgement calls no check can enforce.

## 3. Fix and prove

Fix the highest-frequency classes, one commit each. Prove every new check fails on a real past mistake (re-introducing the mistake or testing against the historical commit). Run the exact same check locally and in CI. Exceptions live on the offending line with a reason, expiry, and human approval.

## 4. Keep the rule table

Maintain a small rule-to-enforcer table in the repo's agent instruction file pairing each rule with what enforces it. Drop a rule once architecture or types make the mistake impossible.

## Reply

List each mistake class with its evidence, the level chosen, why any higher level did not work, and the command proving the check catches a past mistake.
