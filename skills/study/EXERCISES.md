# Exercises

Each exercise has one concrete target, named in the domain's language ("a checkout request", "a duplicate `PaymentCaptured` event").

- **Map**: the user sketches the system from memory: services, owned data, sync and async edges. Diff the sketch against code and config (deploy manifests, compose files, client and consumer setup). First exercise for a new system; Map refresh afterwards.
- **Read**: one function or module the user has not read. They predict its output for a representative input step by step ("what is `x` after iteration 3?"), then, one question at a time, its purpose, inputs and outputs, control flow, state, dependencies, abstractions, invariants, edge cases and why it was built this way. Ends with the user summarising the model and naming one uncertainty to verify.
- **Trace**: predict one request's or event's path end to end: each hop, the data read and written, and where it can fail.
- **Break**: predict what one fault does: a dependency slow, down, returning errors; a duplicate, lost or out-of-order message; a partial write. The user checks retries, timeouts, idempotency, transactions and config. Verification is static by default; when the system runs locally the user may opt to reproduce the fault through the `run` skill (killed container, injected delay).
- **Judge**: name the trade-off behind a real decision (a service boundary, a queue, a store, a sync call) and why it was made. Evidence comes from `git log`, `git blame`, ADRs and, for repos with a GitHub remote, PRs and issues read through `gh`; delegate that mining to one agent returning excerpts with links. Then the user proposes what they would change, and you grill it with the `grilling` skill.
- **Change**: predict the blast radius of a hypothetical change: files, services, contracts, migrations and deploy order touched, and what breaks if it ships half-done.

## Miss kinds

Tag every miss with one kind. Add a new kind only when none fits.

- **sync/async assumption**: a call is the other kind than predicted.
- **missed failure mode**: an error, timeout or retry path not foreseen.
- **wrong data ownership**: the wrong service writes or owns the data.
- **missed consistency issue**: a race, a stale read, a dual write, a non-idempotent handler.
- **wrong boundary**: logic lives in a different service or module than predicted.
- **missed coupling**: a hidden dependency through shared data, schema, config or deploy order.
- **scale blindness**: a cost in volume, fan-out, hot keys or unbounded work not foreseen.
