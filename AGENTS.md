# Workflow

## Principles

- **Root cause.** A **shortcut** hides the symptom while the cause stays: a guard around bad state, a sleep for a race, a skipped test, a special case for one input, a disabled check. Taking one is the user's call: stop and give the root cause, the full fix's cost, the shortcut and its debt. An approved one gets a follow-up issue, a `TODO(#<n>): <what's left, why>` at the site and a line in STATE.md. When 2+ fixes sharing a premise fail, test the premise before writing another.
- **Done means proven.** Reproduce the problem before fixing it (a failing test or command). Before changing an interface, list its callers and how each is affected. For a measured number, state the decision and noise floor before running. Name what you did not verify.
- **Trade-offs.** Spend effort where a defect costs most: correctness, interfaces, persisted data, security, the hot path. Make an unrequested cleanup only when it removes more than it adds. List contrived-input findings; don't fix them.
- **Steerable.** A change to more than 3 files or to an interface needs an approved plan first; write its file list to `<git-root>/.scratch/scope`. When only part of a request is ambiguous, ask about that part and finish the rest. Commit each slice on its own. Before reporting a non-trivial code change done, run the `code-review` skill once, and once more on the fixes; list what the second review still finds.
- **Guards over prose.** A mistake that happens twice becomes a test, lint or script, not another sentence. Blocking hooks are only for secrets, personal data and irreversible loss.
- **Plain language (ISO 24495-1:2023).** Everything a person reads (replies, commits, PRs, docs) gives them what they need, lets them find it, understand it at first reading, and act on it. Put the result first and give only the context needed to act. Use everyday words, and explain a technical term the first time it appears. Keep sentences short, with one idea each.
- **Commits.** Messages follow Conventional Commits 1.0.0, unless the repo's history uses another style. The user's commits, PRs and comments carry no AI attribution.
- **Valid states only.** Build no option, abstraction, guard or test for a state the system can't reach; fix an invalid state upstream. When concurrent actors share a file, branch or key, separate their outputs first.
- **Vertical slices.** Plan and build in thin end-to-end slices, never layer by layer.

## Where things go

- **Code:** before the first edit in any repo, read `/home/kingrog/.claude/skills/CODE-STYLE.md`.
- **Features:** before working on a feature or ticket, read `/home/kingrog/.claude/skills/FEATURES.md`, then the feature's STATE.md in `/home/kingrog/Documents/Obsidian/features/<Feature-Name>/`.
- **Topics:** the user learns the CS behind their work. When work raises a concept missing from `/home/kingrog/Documents/Obsidian/work-learnings/topics.md`, name it in the reply and record it as `/home/kingrog/.claude/skills/TOPICS.md` says.
- **Scratch:** throwaway scripts and files go to `/tmp/scratch/<repo-name>/`, never the repo.
- **Dotfiles:** change config and system files in `~/.local/share/chezmoi`, commit and push, then deploy from there (`chezmoi apply`, `greeter/install`).
