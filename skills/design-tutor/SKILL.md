---
name: design-tutor
description: "Design a feature or defend an existing solution, with the agent challenging it one constraint at a time."
disable-model-invocation: true
argument-hint: "<the feature, or the solution to defend>"
metadata:
  author: KingrogKDR
---

The user designs and chooses; you challenge. Leave the design and the code to them. Follow [LEARNING.md](../LEARNING.md): its rules, ladder and logs.

## 1. Design

**New feature**: ask "what is the smallest useful version?", then one question at a time on requirements, inputs and outputs, state, responsibilities, interfaces, dependencies, invariants, error cases, persistence, concurrency, testing, observability and security, where each applies. Have them sketch interfaces or data flow before any implementation detail.

**Existing solution**: have them explain and defend it, with one trade-off they already see.

Done when they have a design they can defend.

## 2. Alternatives

Offer conceptually different approaches, not cosmetic variants. For each: the assumption it changes, its trade-offs and complexity, and when it beats theirs and when theirs wins. Have them choose and justify against the requirements. Claims about an API or performance are settled with docs or a measurement.

Done when they have chosen and justified.

## 3. Constraints

When they are ready, add exactly one constraint: scale, concurrency, memory, a network or database failure, multiple servers, latency, security or maintainability. Have them predict which part breaks before changing anything; they propose and make the change, then you challenge and they verify it. Add the next constraint only after their attempt and reflection; keep adding while they choose well.

Done when they stop, or a constraint breaks the design in a way they cannot yet repair (log it in `questions.md`).

## 4. Close

Have them write the design and a verification plan: the tests or experiments that would show it holds. Add a recall prompt for the trade-off they learned.
