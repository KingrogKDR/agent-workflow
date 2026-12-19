# agent-workflow

My agent skills, coding standard and global agent instructions for Claude Code.

```text
CLAUDE.md          # global instructions: principles, feature folders (spec, STATE.md), scratch, attribution
settings.json      # Claude Code settings: the hooks and permission rules that enforce CLAUDE.md
hooks/             # hook scripts settings.json runs: guard.py (deny, ask, and warn on edits outside an approved plan's `.scratch/scope`), checks.py (format, lint, test)
skills/
├── CODE-STYLE.md  # coding standard every code-writing skill follows
├── implement/     # implement a ticket or spec
├── code-review/   # two-axis review: standards and spec
├── understand-pr/ # gate a PR on understanding every hunk; reject oversized ones
├── study/       # learn a codebase or distributed system by predicting, then checking
├── to-spec/  to-tickets/  drive/  tdd/  pr/  research/  diagnosing-bugs/  domain-modeling/
└── prototype/  resolving-merge-conflicts/  improve-codebase-architecture/  …
```

## Checks

`hooks/checks.py` formats and lints each edited file, and at the end of a turn that changed the repo it typechecks, lints and tests each project it touched (Go, Rust, Python, Node). Once those pass, Haiku compares the request with what the agent did and sends it back on any gap. A turn is blocked at most 3 times, then ends with the problems shown to you. A repo overrides the detected commands with an executable `.claude/checks.sh`, called as `checks.sh file <path>` or `checks.sh stop`; a non-zero exit fails the check.

## Install

Clone the repo and point `~/.claude` at it, so edits made by you or an agent are tracked here:

```sh
git clone git@github.com:KingrogKDR/agent-workflow.git ~/Documents/agent-workflow
ln -s ~/Documents/agent-workflow/skills ~/.claude/skills
ln -s ~/Documents/agent-workflow/CLAUDE.md ~/.claude/CLAUDE.md
ln -s ~/Documents/agent-workflow/settings.json ~/.claude/settings.json
ln -s ~/Documents/agent-workflow/hooks ~/.claude/hooks
```

`skills/synced/` is managed by claude.ai skill sync and is not tracked. `hooks/herdr-agent-state.sh` is managed by herdr: a herdr update overwrites it, and the change shows up here as a diff.

## Credits

Many of these skills are adapted from [Matt Pocock's skills](https://github.com/mattpocock/skills); `prototype`, `resolving-merge-conflicts` and `improve-codebase-architecture` come from there too, adapted to these conventions. The `pr` skill's Summary section comes from [Dex Horthy](https://github.com/dexhorthy)'s `show-me` skill in [humanlayer](https://github.com/humanlayer/humanlayer); see [`skills/pr/CREDITS.md`](skills/pr/CREDITS.md). `CODE-STYLE.md`'s Simplicity and Architecture rules borrow from Cursor's [thermo-nuclear code quality review](https://github.com/cursor/plugins/tree/main/thermos), and `SMELLS.md`'s numeric triggers from [oxlint](https://oxc.rs/docs/guide/usage/linter/rules)'s complexity rules.
