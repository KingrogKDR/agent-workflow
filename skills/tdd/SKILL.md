---
name: tdd
description: "Test-driven development: use when the user wants to build features or fix bugs test-first, mentions red-green-refactor, or wants integration tests."
---

TDD is the **red → green** loop. Every section below applies on every cycle: consult it before and during the loop.

Before the first cycle, call the Skill tool with "testing" to decide what gets a test and which test kind fits, and read [`../coding/CODE-STYLE.md`](../coding/CODE-STYLE.md) for code style. Read `GLOSSARY.md`, if any, for domain vocabulary, and respect ADRs in the area.

## Good tests

A test verifies behaviour through a public interface and reads like a specification ("user can checkout with valid cart"): its name says _what_, never _how_, it makes one logical assertion, and it survives any refactor that keeps behaviour. Examples: [tests.md](tests.md). Mock only at system boundaries: [mocking.md](mocking.md).

## Seams

A **seam** is the public boundary where a test observes behaviour; tests live at seams, never against internals.

Before writing any test, list the seams with what each catches and misses, and confirm them with the user. Propose a seam only for a behaviour the testing skill says deserves a test, and name the test kind for each seam. Write tests only at confirmed seams.

When the interface's shape is itself in question (module depth, where the seam belongs, what it exposes), call the Skill tool with "codebase-design" and consult its vocabulary as reference, not a session to run.

## Anti-patterns

- **Implementation-coupled**: mocks internal collaborators, tests private methods, asserts on call counts or order, or verifies through a side channel (querying the database instead of the interface). The tell: it breaks on a refactor that keeps behaviour.
- **Tautological**: the expected value is recomputed the way the code computes it (`expect(add(a, b)).toBe(a + b)`, a snapshot derived the same way, a constant asserted equal to itself), so it passes by construction. Take expected values from an independent source: a known-good literal, a worked example, the spec.

## The loop

Slice per the `coding` skill's **Vertical slices**, down to the cycle: one seam, one test, one minimal implementation, then repeat. Each test is a **tracer bullet** shaped by what the last cycle taught; tests written in bulk ahead of the code verify imagined shape, not behaviour.

- **Red before green**: write the failing test first, then only enough code to pass it, with no anticipated tests or speculative features.
- **Refactoring** belongs to the review stage (the `code-review` skill), outside the red → green cycle.
