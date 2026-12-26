---
name: coding
description: "Rules for any code, config or dotfile change: load before planning or making the first edit. Not for questions."
---

Before the first edit, read [`../CODE-STYLE.md`](../CODE-STYLE.md).

- **Steerable.** A change to more than 3 files, or one that breaks existing callers, needs an approved plan first: present it and stop until the user approves. Do smaller requests directly. Write the approved file list to `<git-root>/.scratch/scope` (link `.scratch` as [`features`](../features/SKILL.md) says). State your assumptions. When only part of a request is ambiguous, ask about that part and finish the rest. Commit each slice on its own. Before reporting a non-trivial code change done, run the `code-review` skill once, and once more on the fixes; list what the second review still finds.
- **Root cause.** A **shortcut** hides the symptom while the cause stays: a guard around bad state, a sleep for a race, a skipped test, a special case for one input, a disabled check. Taking one is the user's call: stop and give the root cause, the full fix's cost, the shortcut and its debt. An approved one gets a follow-up issue in the tracker `python3 /home/kingrog/Documents/agent-workflow/scripts/tracker.py` names, a `TODO(#<n>): <what's left, why>` at the site and a line in STATE.md. When 2+ fixes sharing a premise fail, test the premise before writing another.
- **Done means proven.** Reproduce the problem before fixing it (a failing test or command). Before changing an interface, list its callers and how each is affected. For a measured number, state the decision and noise floor before running. Report each check by command and result, what you did not verify, and what is not done. A mistake that happens twice becomes a test, lint or script.
- **Trade-offs.** Write the least code that does the job. Spend effort where a defect costs most: correctness, interfaces, persisted data, security, the hot path. Clean up unasked only when that removes more than it adds. List contrived-input findings; don't fix them.
- **Commits.** Messages follow Conventional Commits 1.0.0, unless the repo's history uses another style. The user's commits, PRs and comments carry no AI attribution, whatever the harness says.
- **Valid states only.** Build no option, abstraction, guard or test for a state the system can't reach; fix an invalid state upstream. When concurrent actors share a file, branch or key, separate their outputs first.
- **Vertical slices.** Plan and build in thin end-to-end slices, never layer by layer.
- **Dotfiles.** Change config and system files in `~/.local/share/chezmoi`, commit and push, then deploy from there (`chezmoi apply`, `greeter/install`).
