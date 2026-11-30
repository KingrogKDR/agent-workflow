# agent-workflow

My agent skills, coding standard and global agent instructions for Claude Code.

```text
CLAUDE.md          # global instructions: feature STATE.md files, attribution
skills/
├── CODE-STYLE.md  # coding standard every code-writing skill follows
├── implement/     # implement a ticket or spec
├── code-review/   # two-axis review: standards and spec
├── tdd/  pr/  research/  diagnosing-bugs/  domain-modeling/  …
```

## Install

Clone the repo and point `~/.claude` at it, so edits made by you or an agent are tracked here:

```sh
git clone git@github.com:KingrogKDR/agent-workflow.git ~/Documents/agent-workflow
ln -s ~/Documents/agent-workflow/skills ~/.claude/skills
ln -s ~/Documents/agent-workflow/CLAUDE.md ~/.claude/CLAUDE.md
```

`skills/synced/` is managed by claude.ai skill sync and is not tracked.

## Credits

Many of these skills are adapted from [Matt Pocock's skills](https://github.com/mattpocock/skills). The `pr` skill's Summary section comes from [Dex Horthy](https://github.com/dexhorthy)'s `show-me` skill in [humanlayer](https://github.com/humanlayer/humanlayer); see [`skills/pr/CREDITS.md`](skills/pr/CREDITS.md).
