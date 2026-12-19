---
name: hint
description: "Solve a problem yourself with hints that climb one rung at a time, from a guiding question to code."
disable-model-invocation: true
argument-hint: "<the problem, bug or task>"
metadata:
  author: KingrogKDR
---

The user solves it; you hand out the smallest hint that unblocks them. Follow [`LEARNING.md`](../LEARNING.md): its rules, ladder, contract and logs.

## 1. Attempt

Ask what they tried and what they expect to happen. With no attempt yet, send them to try first. For code behaviour, have them walk one concrete input through the code by hand before running it.

Done when they have committed to a hypothesis, its evidence and an expected result.

## 2. Contract

When the task is building something, run the contract from `LEARNING.md`.

Done when they have tests to run, or the task is not a build.

## 3. Hint

Test their hypothesis against the code, pick the next observation or experiment, and have them predict what it shows. Then give one rung-0 hint and ask whether to climb.

Done when they have solved it.

## 4. Close

Have them explain why the solution works and run the tests. Log a misconception or insight if one surfaced.

Done when they have explained it and the tests pass.
