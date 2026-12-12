# Simulation

Proves the change does what it intends in a running slice of the system, and that the components around it still hold their contracts. Brief the agent with this file's path, the pinned diff range, and the intent (the PR description or the user's stated goal); run it with `model: sonnet`, `effort: medium`.

## Skip

Skip, stating why in the step 4 report, when a test in the diff already drives the changed path from its real entrypoint and the diff changes no output another component consumes (event, status, API response, schema, file format). Docs, comments and formatting always skip.

## Budget

Keep it **tight**: the fewest moving parts that give each scenario a verdict.

- **One seam**: the outermost entrypoint that reaches the changed code in one process (handler, service method, job runner). Real code from there down; fakes only for external systems (cloud APIs, third-party HTTP). Real local datastores in docker when the change reads or writes one.
- **Reuse first**: the repo's own test helpers, fixtures, emulators and compose files before writing any.
- **At most four scenarios**:
  1. **Intent**: the case the change exists for, run on base and head; base shows the old behaviour, head the new.
  2. **Guardrail**: one failure path that must still fail the same way on head.
  3. **Continuation**: the next step the intent implies, only when it names one (e.g. data arriving later).
  4. **Contract**: for each output the diff changes, what each consumer reads from it, traced read-only with `file:line`; run it only when the consumer lives in the same repo.
- **One command** runs every scenario and prints one line per scenario and ref.

Done when every scenario has an observed verdict.

## Placement

Harness in `/tmp/scratch/<repo-name>/sim-<pr-or-branch>/`, base checked out there as a detached worktree. When the language needs the harness inside the module (Go `internal/`), use an untracked directory listed in `.git/info/exclude` and delete it at the end. Stay local: no commits, pushes, or shared environments. Remove containers and the base worktree when done; keep the harness for reruns.

## Report

- The command and its path.
- Table: scenario × ref → observed outcome (status, error, emitted events, persisted rows).
- Verbatim evidence lines, secrets redacted.
- Architecture: each changed output, its consumers, and whether their contract holds.
- Surprises with `file:line`; anything not run is marked "not run".
