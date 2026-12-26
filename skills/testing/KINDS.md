# Test kinds

Per-operation patterns and pitfalls referenced by [`SKILL.md`](SKILL.md).

## Pure logic, parsers, math, state machines

Run in-process with zero mocks. Put inputs and expected outputs in a table or loop (`subTest`, `t.Run`, `test.each`) covering zero, empty, negative, boundary, overflow and invalid inputs. For pairs like encode/decode or format/parse, assert a round-trip (`parse(format(x)) == x`). Take expected values from worked examples or literals, never from the code's own formula.

## DB queries, repositories, migrations

Test against a real database (temp SQLite file or disposable test DB). That catches SQL syntax errors, `UNIQUE` and foreign-key constraints, transaction rollbacks, null handling and migration order. Never mock the DB client, connection or cursor. Run migrations up twice or on realistic seed rows when changing schema.

## HTTP/RPC endpoints, CLIs, wire formats

Invoke the real router, handler, middleware or CLI parser and assert on status codes, exit codes, response schemas and error mappings. Fake only external services past your process boundary (payment gateways, third-party APIs). Avoid asserting how many times internal helpers were called.

## File I/O, retries, crash recovery

Use a temp directory (`tempfile.TemporaryDirectory`, `t.TempDir`) instead of mocking file wrappers. Test atomic replacement (no half-written target on failure), retry exhaustion, timeouts and idempotency: running the operation twice produces the same end state without duplicating side effects.

## Concurrency, locks, caches, rate limiters

Spawn real concurrent workers (`threading.Thread`, `ThreadPoolExecutor`, goroutines with `-race`) under contention and assert the shared invariant holds (for example, total grants never exceed the limit). Use a barrier or event to force overlap and a fake clock for expiry or refill. Never rely on `time.sleep` to hope a race shows up or passes.

## Authz, tenant isolation, redaction

Always write a paired test: the unauthorized or cross-tenant caller is denied (raising the expected error or status), AND the authorized owner succeeds on the same path. For log or response redaction, exercise the real path and assert the secret is absent while expected metadata is present.

## User-facing flows

Keep E2E or `verify-<app>` suites thin: prove the real app wires UI, API and DB together on core journeys. Push input validation and edge-case combinations down to faster unit or integration seams.

## Bug fixes

Reproduce the bug with a failing test before changing production code, at the lowest seam that matches how callers hit it. Watch it fail for the bug's reason, apply the fix, then watch it pass.
