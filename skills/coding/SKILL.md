---
name: coding
description: "Rules for any code, config or dotfile change: load before planning or making the first edit, and before committing."
---

Before the first edit, read [`../CODE-STYLE.md`](../CODE-STYLE.md).

- **Steerable.** A change to more than 3 files or to an interface needs an approved plan first; write its file list to `<git-root>/.scratch/scope`. When only part of a request is ambiguous, ask about that part and finish the rest. Commit each slice on its own. Before reporting a non-trivial code change done, run the `code-review` skill once, and once more on the fixes; list what the second review still finds.
- **Root cause.** A **shortcut** hides the symptom while the cause stays: a guard around bad state, a sleep for a race, a skipped test, a special case for one input, a disabled check. Taking one is the user's call: stop and give the root cause, the full fix's cost, the shortcut and its debt. An approved one gets a follow-up issue, a `TODO(#<n>): <what's left, why>` at the site and a line in STATE.md. When 2+ fixes sharing a premise fail, test the premise before writing another.
- **Done means proven.** Reproduce the problem before fixing it (a failing test or command). Before changing an interface, list its callers and how each is affected. For a measured number, state the decision and noise floor before running. Name what you did not verify.
- **Trade-offs.** Spend effort where a defect costs most: correctness, interfaces, persisted data, security, the hot path. Make an unrequested cleanup only when it removes more than it adds. List contrived-input findings; don't fix them.
- **Commits.** Messages follow Conventional Commits 1.0.0, unless the repo's history uses another style. The user's commits, PRs and comments carry no AI attribution.
- **Valid states only.** Build no option, abstraction, guard or test for a state the system can't reach; fix an invalid state upstream. When concurrent actors share a file, branch or key, separate their outputs first.
- **Vertical slices.** Plan and build in thin end-to-end slices, never layer by layer.
- **Dotfiles.** Change config and system files in `~/.local/share/chezmoi`, commit and push, then deploy from there (`chezmoi apply`, `greeter/install`).
