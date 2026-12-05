# Code style

The user's standard for every line of code and every test an agent writes, changes or reviews. The code is the documentation and the single source of truth: a reader, human or agent, learns what the code does by reading the code itself.

## Idiomatic code

Write each language the way its community does: its official style guide and formatter, its naming conventions, its standard project layout, its error-handling idioms, and its standard library before a dependency. Where a language convention conflicts with a rule in this file (Go's doc comment on every exported identifier, Python's docstrings), this file wins.

## Self-documenting code

Names, types and structure carry all the meaning. When a line needs explaining, rename, restructure or introduce a well-named variable or type until it reads plainly.

## Comments

Code ships without comments: no line comments, block comments, docstrings or doc comments. A comment earns its place only when the code cannot say it, and every such comment is one line:

- a _why_ the code cannot show: an external constraint, a workaround for a bug in a dependency, a deliberately surprising choice;
- a directive a tool reads (`//go:build`, `//nolint:…`, `# type: ignore`, a license header);
- a doc comment a linter the repo enforces demands.

What and how belong to the code, never to a comment.

Every file you change leaves without disallowed comments: strip each comment in that file that doesn't fit the list above, including ones that predate your change, and make the code carry any meaning the comment held.

This applies only to code the repo owns. Never touch comments in `vendor/`, `node_modules/`, generated code, or any other third-party or tool-managed directory, even when your change regenerates or updates files there.

## Valid and invalid states

Validate only at trust boundaries: user input, external APIs, files, the network. Inside them, trust what is already valid: write no guard, fallback, null check or try/catch for a state the system cannot reach, and let one that is reached crash loudly so the bug surfaces. Make an invalid state unrepresentable in types (an enum over two booleans) only when the type is no bigger than the guard it replaces.

## Functions

Logic lives inline at its call site, so a reader follows one linear function top to bottom. Extract a function only when the same logic is used in at least two places. A function the language or framework requires (an interface method, a handler, `main`, a test function, a callback) is exempt.

## Tests

A test defines a behaviour of the feature being built, and is written only where that behaviour is definitive and must not regress: a public contract or wire format, a data migration, money, security, a behaviour that is hard to revoke once shipped, a fixed bug.

Code that only wires things together, trivial code, and the behaviour of third-party libraries, frameworks and the standard library get no tests: those dependencies are already widely tested.

## Test harnesses

A harness, script, fake or fixture built only to validate or verify a change lives outside the repo, in the scratch directory (`/tmp/scratch/<repo-name>/`), and is never committed. It enters the codebase only when a committed test the spec asks for needs it, or when the spec names the harness itself as a deliverable.
