# Code style

The user's standard for code and tests an agent writes, changes or reviews. A repo's enforced tooling and documented conventions win over this file; this file wins over the language community's conventions. In a repo with an established style, match it.

## Self-documenting code

Give every literal with meaning a named constant (`maxRetries`, `sessionTTL`), never a bare magic value.

## Comments

Rename or restructure before explaining. A comment says what the code cannot: a _why_, an invariant with its source, a unit or a constant's origin, an ordering assumption, or a directive a tool reads. Deferred work goes to the feature's `STATE.md` or the issue tracker, never a comment, except the approved `TODO(#<n>)` (`coding` skill, Root cause).

**Interface comments.** A public function, type or package whose contract goes beyond its signature gets a doc comment stating that contract: invariants, error modes, ordering, side effects, performance. A signature that says everything gets none; private helpers get none.

**Touched code.** Fix or remove every comment your change makes stale and every disallowed comment inside the lines you touch. Comments elsewhere stay. Never touch comments in vendored, generated or tool-managed code.

## Valid and invalid states

Validate only at trust boundaries: user input, external APIs, files, the network. Inside them, let an unreachable state crash loudly. Make invalid states unrepresentable in types wherever the state crosses a module's interface or persists. A silent fallback (`?? default`, `|| []`), a cast or an optional field that papers over an unclear invariant is a hidden guard: state the invariant in the type instead.

## Errors

Handle or propagate every error; none is swallowed. Each boundary an error crosses adds context: what failed and with which input (`load invoice 4711: read config.yaml: permission denied`).

A multi-step update leaves a valid state when any step fails. Make rerunnable operations idempotent: derive each step from current state, make partial leftovers recognizable as stale, and test running twice and crashing mid-way.

## Observability

Log at trust boundaries and on failures, with the identifiers needed to trace the event; keep the happy path quiet. Logs never contain secrets, tokens or personal data.

## Functions

A reader follows one function top to bottom at one level of abstraction. Extract a function when it is **deep** (a name that hides a coherent chunk of complexity) or its logic is used in at least two places. A shallow single-caller extraction (a one-line wrapper, a pass-through, a `step1`/`step2` split) stays inline, unless the language or framework requires the function.

## Simplicity

Hard violations: an interface, abstract type or generic with one implementation or use; a parameter, option or flag no caller sets differently; a layer that only passes calls on; a design pattern where a plain function or value does the job.

Before adding code, look for **code judo**: a restructuring that keeps behaviour and makes branches, helpers, modes or layers disappear. When replacing an internal interface, migrate all callers and delete the old interface and its tests in the same wave.

## Architecture

Hard violations:

- an import cycle, at any depth;
- domain code importing infrastructure, UI or framework code;
- a module's internals imported from outside it, past its public entry;
- a feature check (a feature flag, `if tenant == …`) inside shared code; it lives in the feature;
- a change that grows a file past 1,000 lines without stating why it stays whole.

Judgement calls:

- **Spaghetti growth**: a special case bolted onto existing branching. → fold the cases into one policy, map or state machine.
- **Barrel files** re-exporting a whole tree. → import from the defining module; the repo's convention wins.

## Dependencies

Add a third-party package only when the standard library or about 50 lines of your own code cannot do the job, and only one that is maintained, widely used and license-compatible. Pin it through the lockfile. Wrap it at the trust boundary, so its types never cross your module's interface. The PR description says why it was added.

## Tests

Test a behaviour only where it is definitive and must not regress: a public contract or wire format, a data migration, money, security, a behaviour that is hard to revoke once shipped, a fixed bug, and logic a reader cannot verify by eye (a parser, a state machine, a calculation, concurrency). Wiring, trivial code and third-party behaviour get no tests.

Breaking the behaviour fails the test; refactoring internals keeps it green. Assert error types or codes rather than message prose, and pair every "never happens" test with a "does happen" test that proves the trigger path is live.

A harness, script, fake or fixture built only to verify a change stays in `/tmp/scratch/<repo-name>/`. It is committed only when a test the spec asks for needs it, or the spec names it as a deliverable.
