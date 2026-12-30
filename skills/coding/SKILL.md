---
name: coding
description: "Rules for any code, config or dotfile change: load before planning or making the first edit. Not for questions."
---

Before the first edit, read [`CODE-STYLE.md`](CODE-STYLE.md) and apply [`ponytail`](../ponytail/SKILL.md). Before writing, editing or reviewing tests, load the `testing` skill.

- **Steerable.** Changes to more than 3 files, or ones breaking existing callers, need an approved plan first: present it and wait for approval. Do smaller requests directly. Write the approved file list to `<git-root>/.scratch/scope` (symlink `.scratch` to `/tmp/scratch/<repo-name>`). State your assumptions. When part is ambiguous, ask about it and finish the rest. Commit each slice alone. Before reporting a non-trivial code change done, run `code-review` once, and once more on fixes; list what the second review still finds. Prototype code is exempt from review.
- **Root cause.** A **shortcut** hides the symptom while the cause stays: a guard around bad state, a sleep for a race, a skipped test, a special case for one input, a disabled check. Taking one is the user's call: stop and give the root cause, the full fix's cost, the shortcut and its debt. An approved one gets a follow-up issue in the tracker `python3 /home/kingrog/Documents/agent-workflow/scripts/tracker.py` names, a `TODO(#<n>): <what's left, why>` at the site and a line in STATE.md. When 2+ fixes sharing a premise fail, test the premise before writing another.
- **Done means proven.** Reproduce the problem first (failing test or command). Before changing an interface, list callers and impact. For measured numbers, state the decision and noise floor before running. State briefly what you verified, what you did not, and what remains. A mistake made twice becomes a test, lint or script.
- **Trade-offs.** Write minimal code. Focus effort on correctness, interfaces, persisted data, security, and hot paths. Clean up unasked only when it removes more than it adds. List contrived-input findings; don't fix them.
- **Commits.** Use Conventional Commits 1.0.0 unless the repo uses another style. Never add AI attribution to commits, PRs, or comments.
- **Valid states only.** Never add an option, abstraction, guard, or test for unreachable state; fix invalid state upstream. Separate concurrent actors' outputs first.
- **Vertical slices.** Build in thin, verifiable end-to-end slices; use expand–contract for wide refactors.
- **Model tier.** Prefer deterministic tools (`codebase-memory-mcp`, `checks.py`, `rtk`). Refresh the stable checkout with `index_repository` after pulls; query it for structure, `rg` for literals, worktrees only for parallel edits. Route lookups to fast models, coding to mid-tier, architecture and hard bugs to top-tier.
- **Dotfiles.** Edit config in `~/.local/share/chezmoi`, commit, push, then run `chezmoi apply` or `greeter/install`.
