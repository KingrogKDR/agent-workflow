---
name: testing
description: "Decide what to test, pick the right test kind per operation, and skip unnecessary tests: load before writing, editing or reviewing tests."
---

Decide whether a behaviour deserves a test before writing one, then pick the matching test kind. Read [`KINDS.md`](KINDS.md) for patterns, substitutes, invariants and pitfalls.

## What gets a test

Test only behaviours that are definitive and must not regress: public contracts or wire formats, data migrations, money, security, behaviours hard to revoke once shipped, fixed bugs, and logic a reader cannot verify by eye (parsers, state machines, calculations, concurrency).

## Never test

Skip permanent tests for:
- **Trivial glue**: getters, pass-through wrappers, static config, CLI flag-to-function wiring.
- **Compiler or upstream guarantees**: type checks or unreachable internal states already validated at a boundary.
- **Third-party libraries**: proving `json.loads`, ORM built-ins, `argparse` or framework primitives work.
- **Implementation mirrors**: mocking your own internal helpers, asserting internal call counts or order, or recomputing expected values with the code's own formula.
- **Duplicate combinatorics**: re-testing edge cases at slow E2E when a faster seam already covers them.
- **Throwaway harnesses**: keep one-off verification scripts and fixtures in `/tmp/scratch/<repo-name>/`, never committed.

## Match test kind to operation

| Operation / thing | Test kind | Key rule |
|---|---|---|
| Pure logic, parsers, math, state machines | Table-driven or round-trip unit test | Zero mocks; test boundaries, invalid inputs and round-trips |
| DB queries, repositories, migrations | Integration test on prod engine | Same engine as prod; never swap engines or mock the client |
| HTTP/RPC endpoints, CLIs, wire formats | Boundary / contract test | Real router and serializer; fake only external services |
| File I/O, retries, crash recovery | Temp filesystem + fault-injection test | Test atomic updates, failure recovery and rerun-twice idempotency |
| Concurrency, locks, caches, rate limiters | Real multi-thread / goroutine test | Run concurrent workers under contention; fake clock, no `sleep` |
| Authz, tenant isolation, redaction | Paired negative + positive test | Assert unauthorized denial AND authorized access |
| User-facing flows | Thin E2E smoke test (or `verify-<app>`) | Prove real wiring once; keep edge cases in lower layers |
| Bug fix | Targeted regression test | Reproduce red at the lowest real seam before fixing |

## Contract

Verify observable behaviour through the public interface so internal refactors keep tests green. Assert error types or codes rather than message prose. Pair every "never happens" test with a "does happen" test proving the trigger path is live.
