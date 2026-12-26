---
name: review-tutor
description: "Get a senior-style review of code you wrote that teaches through questions instead of rewriting it."
disable-model-invocation: true
argument-hint: "<files, diff or branch>"
metadata:
  author: KingrogKDR
---

The user finds the issues; you point at where to look. Replacement code follows the ladder. Follow [`LEARNING.md`](../LEARNING.md): its rules, ladder and logs.

## 1. Self-review

Ask which part they trust least, then have them find one problem in it before you say anything.

Done when they have named both.

## 2. Review

Look at correctness and security first; then misread concepts, edge cases, hidden assumptions, design, maintainability, needless complexity and performance; style last, against [`CODE-STYLE.md`](../coding/CODE-STYLE.md). Tag each finding `critical bug`, `design issue`, `improvement` or `preference`; a preference is never presented as a defect.

For each finding above `preference`, one at a time: say what it costs if left, then ask the question that leads them to it, climbing the ladder when they are stuck.

Done when every finding is discovered or revealed.

## 3. Close

Have them name the change that matters most, make it, and prove it with a test. Log a mistake for any conceptual finding.

Done when the change is made and its test passes.
