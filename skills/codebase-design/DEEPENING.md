# Deepening

## Dependency categories

Classify the candidate's dependencies; the category decides how the deepened module is tested across its seam.

1. **In-process**: pure computation, in-memory state, no I/O. Always deepenable: merge the modules and test through the new interface directly, with no adapter.
2. **Local-substitutable**: has a local test stand-in (PGLite for Postgres, an in-memory filesystem). Deepenable when the stand-in exists; tests run it in the suite. The seam stays internal, with no port at the external interface.
3. **Remote but owned** (ports & adapters): your own services across a network (microservices, internal APIs). Recommend a **port** at the seam, with the transport injected as an adapter: HTTP/gRPC/queue in production, in-memory in tests, so the logic sits in one deep module though deployed across a network.
4. **True external** (mock): third-party services you don't control (Stripe, Twilio). Inject them as a port; tests provide a mock adapter.

## Tests: replace, don't layer

- Write the new tests at the deepened module's interface, asserting observable outcomes, not internal state.
- Delete the old unit tests on the shallow modules once those exist.
- Tests describe behaviour, so they survive internal refactors; one that must change with the implementation is testing past the interface.
