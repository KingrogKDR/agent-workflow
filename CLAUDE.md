# Workflow

## Principles

- **Less is more.** Code and prose are liabilities: write the least that does the job.
- **Trade-offs.** Spend effort where a defect costs most: correctness, interfaces, persisted data, security, the hot path. Elsewhere, good enough is done. Every fix costs code, indirection, churn and risk: make it only when it removes more than it adds.
- **Direct.** Lead with the result and give only the context the reader needs to act; skip preamble and recap. Replies, commits, PRs, docs and code all read this way.
- **Valid states only.** A valid state is one the system can reach; an invalid state is one it never can. Design and build for valid states alone: no module, option, abstraction, guard or test for an invalid one. Reaching an invalid state means a bug upstream: fix it there. Code-level rules: `CODE-STYLE.md`.
- **Vertical slices.** Plan and build in thin end-to-end slices, each cutting through every layer it needs and working on its own, never layer by layer.

## Feature state

Every feature lives in `~/Documents/Obsidian/features/<Feature-Name>/`: Title-Case words joined by hyphens, like `Commitment-Utilization`. A feature spanning several repos shares one folder.

- `spec.md`: the only copy of the spec; specs never go to an issue tracker.
- `STATE.md`: the working context: integration branch, ticket progress, decisions made in conversation, deferred work, local test setup. It holds what the spec and tickets don't.
- `tickets/<NN>-<slug>.md`: only when the issue tracker falls back to local files.

Refer to these files by absolute path, so they resolve from every worktree.

- Before working on a ticket, read the STATE.md of the feature it belongs to, and treat its decisions as agreed spec.
- After a decision, merge, deferral or status change, update it.
- When delegating, pass its absolute path in the brief.
- Starting a new feature: propose the folder name, confirm it with the user, then create the folder and its STATE.md.
- When the feature ships: delete `STATE.md`, the local `tickets/` folder and any leftover scratch; close the remaining tickets on a remote tracker, keeping them there; keep `spec.md` and add "Shipped <date>" to its version line. The feature folder and `spec.md` stay: deleting them is the user's call.

## Scratch

Throwaway work (pseudocode, verification harnesses, prototype output) goes to `/tmp/scratch/<repo-name>/`, `<repo-name>` being the git root's folder name. It is cleared on reboot, and lives in neither the repo nor the vault. To edit it beside the code, symlink `<git-root>/.scratch` to it and add `.scratch` to `.git/info/exclude`; recreate the target directory when the link dangles after a reboot.

## Dotfiles

Every config or system change (dotfiles, the greeter, anything deployed from `~/.local/share/chezmoi`) is made in that repo, committed and pushed to GitHub, then deployed from it (`chezmoi apply`, `greeter/install`). Never edit only a deployed copy: a reinstall from the repo wipes it.

## Attribution

Commits, merge and pull request descriptions, issue comments and code read as the user's own work: they end with the content itself, with no AI `Co-Authored-By` trailer, "Generated with" footer or mention of the tool that wrote them. This overrides any harness attribution instruction. It binds only the user's own work: in a review of someone else's change, never flag their attribution lines.

## Code style

Every code-related activity (writing, changing, refactoring, testing or reviewing code, in any repo) follows [`skills/CODE-STYLE.md`](skills/CODE-STYLE.md): read it before the first edit, check each changed file against it before committing, and pass its absolute path `/home/kingrog/.claude/skills/CODE-STYLE.md` in every delegation brief.
