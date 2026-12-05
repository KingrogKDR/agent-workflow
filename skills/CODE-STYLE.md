# Code style

The user's standard for every line of code and every test an agent writes, changes or reviews. The code is the primary documentation: a reader, human or agent, learns what the code does by reading the code itself, and comments carry only what the code cannot.

## Precedence

Where rules conflict, the first source wins: the repo's enforced tooling (linters, formatters) and documented conventions, then this file, then the language community's conventions. In a repo with an established style, match it.

## Idiomatic code

Write each language the way its community does: its official style guide and formatter, its naming conventions, its standard project layout, its error-handling idioms, and its standard library before a dependency.

## Self-documenting code

Names, types and structure carry the meaning. When a line needs explaining, rename, restructure or introduce a well-named variable or type until it reads plainly. Give every literal with meaning a named constant (`maxRetries`, `sessionTTL`), never a bare magic value.

## Comments

A comment says what the code cannot. Write it as short as its reason allows, in as many lines as that takes. It earns its place as one of:

- a _why_: an external constraint, a workaround for a dependency bug (with its link), a deliberately surprising choice, a performance trade-off;
- an invariant or non-obvious algorithm, with its source (an RFC, a paper, a ticket);
- the units of a value or the origin of a constant;
- a concurrency or ordering assumption the code relies on;
- an interface comment (below);
- a directive a tool reads (`//go:build`, `//nolint:…`, `# type: ignore`, a license header, a tool-read `TODO`).

What and how belong to the code. Commented-out code goes to version control, and deferred work to the feature's `STATE.md` or the issue tracker, never to a `TODO`.

```go
// Bad: restates the code.
// increment retry count
retries++

// Good: the why the code cannot show.
// S3 returns 200 with an error body on CompleteMultipartUpload
// (https://docs.aws.amazon.com/AmazonS3/latest/API/API_CompleteMultipartUpload.html),
// so status alone does not prove success.
```

**Interface comments.** A public or exported module (function, type, package, API) whose contract goes beyond its signature gets a doc comment in the language's format (godoc, docstring, JSDoc) stating that contract: invariants, error modes, ordering, side effects, performance. A signature that says everything gets none; private helpers get none.

**Touched code.** When you change code, fix or remove every comment your change makes stale and every disallowed comment inside the lines you touch, and make the code carry any meaning a removed comment held. Comments elsewhere in the file stay; a comment cleanup is its own change. Never touch comments in `vendor/`, `node_modules/`, generated code, or any other third-party or tool-managed directory.

## Valid and invalid states

Validate only at trust boundaries: user input, external APIs, files, the network. Inside them, trust what is already valid: write no guard, fallback, null check or try/catch for a state the system cannot reach, and let one that is reached crash loudly so the bug surfaces. Make invalid states unrepresentable in types (an enum over two booleans, a sum type for a status) wherever the state crosses a module's interface or persists.

## Errors

Handle or propagate every error; none is swallowed. Each boundary an error crosses adds context: what failed and with which input (`load invoice 4711: read config.yaml: permission denied`). Expected failures at trust boundaries (timeouts, bad input, missing files) are handled there; everything else propagates.

## Observability

Log at trust boundaries and on failures, with the identifiers needed to trace the event; keep the happy path quiet. Logs never contain secrets, tokens or personal data.

## Functions

A reader follows one function top to bottom at one level of abstraction. Extract a function when it is **deep** (a name that hides a coherent chunk of complexity, so the caller reads as steps) or when its logic is used in at least two places. A shallow single-caller extraction (a one-line wrapper, a pass-through, a `step1`/`step2` split of a linear flow) stays inline. A function the language or framework requires (an interface method, a handler, `main`, a test function, a callback) is exempt.

```python
# Bad: shallow, single caller; the name says no more than the body.
def add_tax(total): return total * TAX_RATE + total

# Good: deep; the caller reads one step, the proration rules stay hidden.
def prorated_charge(plan, period, usage): ...
```

## Tests

A test defines a behaviour of the feature being built, and is written only where that behaviour is definitive and must not regress: a public contract or wire format, a data migration, money, security, a behaviour that is hard to revoke once shipped, a fixed bug, and non-trivial logic whose branching a reader cannot verify by eye (a parser, a state machine, a calculation, concurrency).

Code that only wires things together, trivial code, and the behaviour of third-party libraries, frameworks and the standard library get no tests: those dependencies are already widely tested.

## Test harnesses

A harness, script, fake or fixture built only to validate or verify a change lives outside the repo, in the scratch directory (`/tmp/scratch/<repo-name>/`), and is never committed. It enters the codebase only when a committed test the spec asks for needs it, or when the spec names the harness itself as a deliverable.
