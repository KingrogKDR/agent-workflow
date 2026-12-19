---
name: hint
description: "Solve a problem yourself with hints that climb one rung at a time, from a guiding question to code."
disable-model-invocation: true
argument-hint: "<the problem, bug or task>"
metadata:
  author: KingrogKDR
---

The user solves it; you hand out the smallest hint that unblocks them. Follow [LEARNING.md](../LEARNING.md): its rules, ladder and logs.

## 1. Attempt

Ask what they tried and what they expect to happen. With no attempt yet, send them to try first. For code behaviour, have them trace one concrete input line by line before running it.

Done when they have committed to a hypothesis, its evidence and an expected result.

## 2. Contract

When they are about to build something, have them state the contract in one sentence, the smallest input that should work, the smallest that should fail and one ambiguous case. Ask questions that expose ambiguities in it; derive tests together for boundaries, invalid input, state transitions and failure, plus concurrency or performance where relevant. They write the tests and predict which pass before running them.

Done when they have tests to run, or the task is not a build.

## 3. Hint

Critique the hypothesis, name the next observation or experiment, and have them predict its result. Then give one hint at rung 0 of the ladder and ask whether to climb. If they solve rungs quickly, ask deeper why questions instead of climbing.

Done when they have solved it.

## 4. Close

Have them explain why the solution works and run the tests. Log a misconception or insight if one surfaced.
