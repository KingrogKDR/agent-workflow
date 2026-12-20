---
name: adversarial-review
description: "Executable adversarial review where only findings proven by a failing run survive."
disable-model-invocation: true
---

Adversaries try to break a change or design. A finding survives only when an executed command proves it. Report findings; do not apply fixes.

## 1. Frame

Scope is what the user named; otherwise the branch diff from merge-base with the default branch through the working tree. Restate the change's intent in 2–4 plain sentences from the prompt, commits, and PR/spec. Ask the user if the intent is unclear.

## 2. Fan out

Spawn 2 parallel fresh-context subagents in isolated worktrees/copies containing the scope's uncommitted changes (use distinct models when available). Give each the scope, the restated intent, `/home/kingrog/.claude/skills/SUBAGENT-BRIEF.md`, and this brief:

> Break this change. Prove every finding with an execution against real code: a failing test, a repro script in scratch, or command output showing wrong behaviour. For a design or plan, run a probe or prototype against the current tree. Report each finding with a title, exact command, observed output, and the output the intent requires. Drop anything you did not run (style, naming, hypothetical risks). "No findings" is a valid result.

## 3. Verify

Rerun every reported finding's command yourself. Keep a finding only when the output reproduces the failure and the failure violates the stated intent. Drop everything else and merge duplicates sharing a root cause.

## 4. Output

- **Intent**: the restated intent.
- **Verified findings**: for each, the command, observed output, how it breaks the intent, and which adversary found it (or "No verified findings").
- **Dropped**: per adversary, the count dropped and why.
