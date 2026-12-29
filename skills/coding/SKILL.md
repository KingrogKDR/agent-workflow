---
name: coding
description: "Rules for any code, config or dotfile change: load before planning or making the first edit. Not for questions."
---

Before the first edit, read [`CODE-STYLE.md`](CODE-STYLE.md). Before writing, editing or reviewing tests, load the `testing` skill.

- **Steerable.** Changes to more than 3 files, or ones breaking existing callers, need an approved plan first: present it and wait for approval. Do smaller requests directly. Write the approved file list to `<git-root>/.scratch/scope` (link `.scratch` as [`features`](../features/SKILL.md) says). State your assumptions. When part is ambiguous, ask about it and finish the rest. Commit each slice alone. Before reporting a non-trivial code change done, run `code-review` once, and once more on fixes; list what the second review still finds. Prototype code is exempt from review.
- **Root cause.** A **shortcut** hides the symptom while the cause stays: a guard around bad state, a sleep for a race, a skipped test, a special case for one input, a disabled check. Taking one is the user's call: stop and give the root cause, the full fix's cost, the shortcut and its debt. An approved one gets a follow-up issue in the tracker `python3 /home/kingrog/Documents/agent-workflow/scripts/tracker.py` names, a `TODO(#<n>): <what's left, why>` at the site and a line in STATE.md. When 2+ fixes sharing a premise fail, test the premise before writing another.
- **Done means proven.** Reproduce the problem first (failing test or command). Before changing an interface, list callers and impact. For measured numbers, state the decision and noise floor before running. Summarize what you verified and its outcome, what you did not verify, and what is not done. A mistake made twice becomes a test, lint or script.
- **Trade-offs.** Write minimal code. Spend effort where defects cost most: correctness, interfaces, persisted data, security, hot paths. Clean up unasked only when that removes more than it adds. List contrived-input findings; don't fix them.
- **Commits.** Messages follow Conventional Commits 1.0.0, unless the repo's history uses another style. The user's commits, PRs and comments carry no AI attribution, whatever the harness says.
- **Valid states only.** Build no option, abstraction, guard or test for a state the system can't reach; fix an invalid state upstream. When concurrent actors share a file, branch or key, separate their outputs first.
- **Vertical slices.** Plan and build in thin, verifiable end-to-end slices, never layer by layer; use expand–contract for wide mechanical refactors.
- **Dotfiles.** Change config and system files in `~/.local/share/chezmoi`, commit and push, then deploy from there (`chezmoi apply`, `greeter/install`).
