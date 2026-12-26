# Test kinds

Per-operation patterns and pitfalls referenced by [`SKILL.md`](SKILL.md).

## Pure logic, parsers, math, state machines

Run in-process with zero mocks. Put inputs and expected outputs in a table or loop (`subTest`, `t.Run`, `test.each`) covering zero, empty, negative, boundary, overflow and invalid inputs. For pairs like encode/decode or format/parse, assert a round-trip (`parse(format(x)) == x`). Take expected values from worked examples or literals, never from the code's own formula.

## DB queries, repositories, migrations

Test against the same database engine production runs (temp SQLite only when the app uses SQLite; otherwise a lightweight setup of the prod engine — see below). That catches SQL syntax errors, `UNIQUE` and foreign-key constraints, transaction rollbacks, null handling and migration order. Never mock the DB client, connection or cursor. Run migrations up twice or on realistic seed rows when changing schema.

## Lightweight substitutes for heavy resources

Pick the substitute by what the test is proving:

- **Domain logic above the boundary**: inject a small in-memory fake of your own interface (`AlertStore`, `ObjectStore`, `Queue`) for fast business-rule, error-path and concurrency tests. Pair it with one shared contract test suite run against both the fake and the real adapter so the fake cannot drift.
- **Engine, query, broker or wire behaviour**: run the real engine or protocol in a lighter mode (shared container with per-test DB/schema or rolled-back transaction, embedded Postgres/`pglite`, `clickhouse-local`, `httptest.NewServer`, in-process gRPC `bufconn`, `t.TempDir`, `miniredis`/`fakeredis` for basic KV/TTL) and keep a real integration test for engine-specific features (Redis Lua/streams/cluster, broker ack/redelivery/DLQ, S3 IAM/policies).
- **Engine swaps**: skip any substitute that mimics a different engine (SQLite for Postgres, DuckDB for ClickHouse, a plain map for Redis Lua/locks, an in-memory channel for broker delivery). If a stand-in forces production code to change or hides engine failure modes, do not use it.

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
