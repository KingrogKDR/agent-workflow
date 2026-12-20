# Feature Map Contract

Structure `<skills>/verify-<app>/features/` with a `README.md` index plus one file per user-facing feature. Keep implementation details out; name only user paths, stable handles, required state, commands, and observable proof.

## `features/README.md`

Include four sections:

1. **Baseline preconditions**: URL/binary, disposable data dir (`<APP>_DATA_DIR=/tmp/<app>-verify-$RUN_ID`), seeded records, `doctor` command, and rule against driving instances not started by this run.
2. **Driving conventions**: start from baseline, prefer stable handles (ARIA roles/names, flags, routes) over brittle selectors/coordinates, literal commands, restore seeded state after mutations, never delete proof artifacts during cleanup.
3. **Proof and skip reporting**: capture both action and resulting state; UI proof includes accessibility snapshot + screenshot; CLI proof includes command, stdout, stderr, exit code; mutations include a read-only second view. Never report a skipped entry point as verified via another path.
4. **Features**: bullet list linking each `./<feature>.md` with a one-line scope.

## Per-feature file (`features/<feature>.md`)

Start with an H1 title and one paragraph describing user-visible behaviour, then exactly four H2 sections in this order:

1. `## Sub-features` — short IDs with one line per behaviour.
2. `## How to get to it (user POV)` — every user entry point.
3. `## Driving it with <harness>` — starts with `Preconditions:` and pairs each user action with an exact command and observable result.
4. `## Gotchas` — traps or missing seed preconditions (never weaken a journey to pass; fail and record the gap here).
