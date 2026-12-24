# agent-workflow

My agent skills, coding standard and global agent instructions for Claude Code and Antigravity.

```text
AGENTS.md              # global instructions: principles, feature folders (spec, STATE.md), scratch, attribution
hooks/                 # shared hook logic: guard.py (the safety net, see Guard), checks.py (format, lint, test)
adapters/
├── claude/
│   └── settings.json  # Claude Code settings: hooks, statusLine and permission rules
├── agy/
│   ├── rules.md       # Antigravity overrides: Claude→Gemini fallback, tool/subagent mappings
│   ├── skills.json    # Antigravity global skill discovery config (excludes .trash, synced)
│   ├── hooks.json     # Antigravity hook config (PreToolUse, PreInvocation, PostToolUse, Stop)
│   ├── guard_agy.py   # PreToolUse adapter delegating to hooks/guard.py
│   ├── checks_agy.py  # PreInvocation/PostToolUse/Stop adapter delegating to hooks/checks.py
│   ├── test_adapters.py
│   └── statusline.py  # Antigravity status bar script (ctx, cache, out, state, model, quota)
└── opencode/
    ├── plugin/
    │   ├── index.ts          # OpenCode plugin: guard (deny/ask/note), per-file checks, stop checks
    │   ├── translate.ts      # tool-name translation and routing for the guard
    │   └── translate.test.ts
    ├── checks_opencode.py # Stop adapter delegating to hooks/checks.py
    └── test_opencode.py
skills/                # one folder per skill; see Skills below
├── CODE-STYLE.md      # coding standard every code-writing skill follows
├── SUBAGENT-BRIEF.md  # kickoff contract every subagent brief includes
├── LEARNING.md        # rules, hint ladder and log formats the learning skills share
└── ISSUE-TRACKER.md   # where follow-up issues go
```

## Skills

Invoke a skill as `/<name>`. Skills marked *auto* also fire on their own when the request matches.

### Working

| Skill | Reach for it when |
|---|---|
| `grilling` *auto* | a plan or idea needs stress-testing, or you want to brainstorm before deciding |
| `grill-with-docs` | the same, and the settled terms and decisions should land in a glossary and ADRs |
| `deepen-prompt` | a task prompt should be deeper (raw inputs, methods, proof, experiments) before starting |
| `reframe-problem` | you want the expert vocabulary and neighboring-field terms for a problem |
| `explain-architecture` | you want a read-only architectural walkthrough of a subsystem or ownership question |
| `git-why` | you want design rationale from git commits, PRs, and ADRs rather than guessing from code |
| `to-spec` | a conversation has settled a feature and it needs writing into `spec.md` |
| `to-tickets` | a spec is ready to split into tracer-bullet tickets |
| `implement` | the agent should build a ticket or spec |
| `drive` | you want to write a ticket's core logic yourself, with the agent navigating |
| `tdd` *auto* | a feature or fix should be built test-first |
| `prototype` | a design question about logic or UI is cheaper to answer with throwaway code |
| `debug` *auto* | something is broken, failing or slow and the agent should find why |
| `codebase-design` *auto* | you are shaping a module's interface or seam |
| `audit-architecture` | you want a scan of a codebase for modules worth deepening |
| `domain-modeling` *auto* | terminology needs pinning down in a glossary, or a decision in an ADR |
| `research` *auto* | a question needs answering from primary sources, in the background |
| `blast-radius` | you want to find what a change breaks beyond grep and prove its safety fact with real code |
| `adversarial-review` | you want an adversarial review where only repro-proven findings survive |
| `code-review` *auto* | a branch, PR or work in progress needs review before it is called done |
| `understand-pr` | you are about to approve a PR and want to understand every hunk first |
| `pr` *auto* | a PR or MR needs its description |
| `merge-conflicts` | a merge or rebase stopped on conflicts |
| `app-verify` | you want to create or maintain a repo-local `verify-<app>` skill that drives the real app |
| `harden-repo` | you want to audit repeat agent mistakes in a repo and fix them structurally |
| `retro` | a session went badly and the environment should change so it doesn't again |
| `catch-up` | you want a plain-word catch-up of changes and waiting decisions |
| `clean-prose` | you want to scrub AI writing tells and filler from prose |
| `ts-style` *auto* | you want TypeScript type-system and boundary checks on `.ts`/`.tsx` files |
| `writing-for-agents` *auto* | you are writing or editing a skill or `AGENTS.md` |

### Learning

You do the thinking; the agent asks, hints and checks. Each skill follows [`skills/LEARNING.md`](skills/LEARNING.md), draws on your own code first, and logs what sticks to `~/Documents/Obsidian/work-learnings/` (`mistakes.md`, `questions.md`, `review.md`, and the subject notes). Say "ship this" to leave a learning skill and work normally.

| Skill | Reach for it when |
|---|---|
| `learn` | you want to learn but don't know which skill fits; it points you to one |
| `hint` | you are stuck on a problem or building something and want the smallest hint, not the answer |
| `debug-tutor` | your code fails and you want to find the cause yourself |
| `bug-autopsy` | you just fixed a non-trivial bug and want to know what would have caught it |
| `explain-back` | you think you understand a concept or API and want to prove it by teaching it back |
| `review-tutor` | you wrote code and want a review that makes you find the issues |
| `design-tutor` | you are designing a feature, or want your solution challenged one constraint at a time |
| `recall-quiz` | you start a session and want a short recall quiz on past material |
| `teach-topic` | you want to learn a topic over many sessions, from trusted sources |
| `study-codebase` | you want to learn a codebase, a distributed system or unfamiliar code by predicting it |

## Guard

`adapters/claude/settings.json` runs in acceptEdits mode and allows every shell command, so the agent works without prompts. `hooks/guard.py` is the safety net for what is personal, private or security-relevant:

- **Asks** before touching secrets (`.env*`, `~/.ssh`, `~/.gnupg`, cloud and forge credentials, password stores, browser profiles, printing the environment), sending data off the machine (`git push`, `curl`/`wget` uploads, `ssh`/`scp`/remote `rsync`, `gh`/`glab` writes, publishing to npm, cargo or docker registries; local dev servers are fine) and changing the system (package installs and removals, system services, permissions outside a repo or `/tmp`).
- **Denies** root commands (`sudo` and friends: the agent gives you the command to run) and data loss: destructive git commands, force-pushing the default branch, `rm -r` outside a repo or `/tmp`, and skipping the repo's hooks.
- **Notes** possible shortcuts (an unlinked TODO, a lint or type suppression, a skipped test, fewer assertions) and edits outside an approved plan's scope to the agent, without prompting you.

A guard crash asks rather than letting the command through. Edits under `/tmp`, which a reboot clears, skip the data-loss rules and the notes; `/tmp` is also a working directory, so edits there need no approval. `python3 hooks/test_guard.py` tests the guard.

## Checks

`hooks/checks.py` formats and lints each edited file, and at the end of a turn that changed the repo it typechecks, lints and tests each project it touched (Go, Rust, Python, Node). Once those pass, Haiku compares the request with what the agent did and sends it back on any gap. A turn is blocked at most once, then ends with the problems shown to you. A repo overrides the detected commands with an executable `.claude/checks.sh`, called as `checks.sh file <path>` or `checks.sh stop`; a non-zero exit fails the check.

The OpenCode plugin (`adapters/opencode/`) runs the same guard and checks: deny throws before the tool runs, ask goes through the `agent-workflow.guard` permission, guard notes are delivered before the next model step, per-file failures are appended to the edit result, and stop problems are sent back as a synthetic message. Tool names that translation cannot judge (code-mode execution, fetches, spawned agents) ask with the call summarized in the prompt; only `skill`, `question` and `todowrite` pass unchecked. Tests: `bun test adapters/opencode/plugin/translate.test.ts` and `python3 adapters/opencode/test_opencode.py`.

## Install

Clone the repo and point `~/.claude` and `~/.gemini/config` at it, so edits made by you or an agent are tracked here:

```sh
git clone git@github.com:KingrogKDR/agent-workflow.git ~/Documents/agent-workflow

# Claude Code
ln -sf ~/Documents/agent-workflow/skills ~/.claude/skills
ln -sf ~/Documents/agent-workflow/AGENTS.md ~/.claude/CLAUDE.md
ln -sf ~/Documents/agent-workflow/adapters/claude/settings.json ~/.claude/settings.json
ln -sf ~/Documents/agent-workflow/hooks ~/.claude/hooks

# OpenCode
mkdir -p ~/.config/opencode/plugins
ln -sf ~/Documents/agent-workflow/adapters/opencode/plugin ~/.config/opencode/plugins/agent-workflow

# Antigravity
mkdir -p ~/.gemini/config/rules
ln -sf ~/Documents/agent-workflow/AGENTS.md ~/.gemini/config/AGENTS.md
ln -sf ~/Documents/agent-workflow/adapters/agy/rules.md ~/.gemini/config/rules/agy-overrides.md
ln -sf ~/Documents/agent-workflow/adapters/agy/skills.json ~/.gemini/config/skills.json
ln -sf ~/Documents/agent-workflow/adapters/agy/hooks.json ~/.gemini/config/hooks.json
```

`skills/synced/` is managed by claude.ai skill sync and is not tracked.

## Credits

The learning skills and `LEARNING.md` are adapted from [Manware's AI Learning Toolkit](https://github.com/i-am-manware/Manware-s-AI-Learning-Toolkit). Many of these skills are adapted from [Matt Pocock's skills](https://github.com/mattpocock/skills); `prototype`, `merge-conflicts` and `audit-architecture` come from there too, adapted to these conventions. The `pr` skill's Summary section comes from [Dex Horthy](https://github.com/dexhorthy)'s `show-me` skill in [humanlayer](https://github.com/humanlayer/humanlayer); see [`skills/pr/CREDITS.md`](skills/pr/CREDITS.md). `CODE-STYLE.md`'s Simplicity and Architecture rules borrow from Cursor's [thermo-nuclear code quality review](https://github.com/cursor/plugins/tree/main/thermos), and `SMELLS.md`'s numeric triggers from [oxlint](https://oxc.rs/docs/guide/usage/linter/rules)'s complexity rules. `explain-architecture`, `git-why`, `blast-radius`, `adversarial-review`, `harden-repo`, `app-verify`, `clean-prose`, `deepen-prompt`, `reframe-problem`, `ts-style`, `catch-up`, `BENCHMARKING.md`, and several principles and skill upgrades are adapted from Lauren Tan's [pstack](https://github.com/backnotprop/pstack).
