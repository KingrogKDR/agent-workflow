---
name: features
description: "Feature folders (spec, STATE.md, tickets): use before working on a feature or ticket, or when asked about one or about the issue tracker."
---

Each feature has one folder, `/home/kingrog/Documents/Obsidian/features/<Feature-Name>/` (Title-Case-Hyphenated, e.g. `Commitment-Utilization`), shared across repos. Refer to its files by absolute path.

- `spec.md`: the only copy of the spec, never in an issue tracker.
- `STATE.md`: what the spec and tickets don't hold: integration branch, ticket progress, decisions from conversation, deferred work, local test setup.
- Tickets live in the issue tracker `python3 /home/kingrog/Documents/agent-workflow/scripts/tracker.py` names, run in the repo.
- `tickets/<NN>-<slug>.md`: only when the tracker falls back to local files.

## Lifecycle

- **New:** propose the folder name, confirm it with the user, then create the folder and STATE.md.
- **Each ticket:** read STATE.md first; its decisions are agreed spec. Update it after every decision, merge, deferral or status change. Pass its path in subagent briefs.
- **Shipped:** delete STATE.md, local `tickets/` and leftover scratch; close remaining remote tickets, keeping them; add "Shipped <date>" to the spec's version line. Deleting the folder or spec is the user's call.

## Scratch beside the code

To edit scratch files beside the code, symlink `<git-root>/.scratch` to `/tmp/scratch/<repo-name>/`, add `.scratch` to `.git/info/exclude`, and recreate the target when the link dangles (a reboot clears it).
