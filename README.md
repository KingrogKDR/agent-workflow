# agent-workflow

My agent skills, coding standard and global agent instructions for Claude Code and Antigravity.

```text
AGENTS.md              # global instructions, at most 55 words: the rest lives in skills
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
├── coding/            # coding rules and CODE-STYLE.md (coding standard for code-writing skills)
├── testing/           # test selection, per-operation test kinds and skip rules
├── SUBAGENT-BRIEF.md  # contract added to every subagent brief: by hook or plugin, by rule in Antigravity
└── LEARNING.md        # rules, hint ladder and log formats the learning skills share
scripts/               # tracker.py (issue tracker), review_scope.py (review setup and size gate), lint_prose.py
evals/                 # ablate.py measures whether a rule's text changes what an agent does
```

## Skills

Invoke a skill as `/<name>`. Skills marked *auto* also fire on their own when the request matches.

### Working

| Skill | What it does |
|---|---|
| `grilling` *auto* | Stress-test a plan, decision, or idea through a relentless interview |
| `grill-with-docs` | Stress-test a plan and record settled terms in `GLOSSARY.md` and ADRs |
| `deepen-prompt` | Sharpen a task before starting by naming raw inputs, methods, proof, and experiments |
| `reframe-problem` | Map a problem to expert terminology and neighboring fields, verify citations, and rewrite it |
| `explain-architecture` | Give a read-only architectural walkthrough of a subsystem, runtime flow, or ownership question |
| `git-why` | Answer design rationale and past decisions from git commits and PR history |
| `to-spec` | Synthesize the current conversation into the feature's `spec.md` without interviewing you |
| `to-tickets` | Split a spec into rolling rounds of tracer-bullet tickets and update its `Order of work` |
| `implement` | Implement a piece of work from a spec or set of tickets |
| `drive` | Implement a ticket with you designing the logic and writing core code while the agent navigates |
| `coding` *auto* | Rules for any code or config change: plan, root cause, proof, commits, review |
| `features` *auto* | Where a feature's spec, state and tickets live, and their lifecycle |
| `topics` *auto* | Record the computer science concepts your work raises |
| `tdd` *auto* | Build features or fix bugs test-first (red → green → refactor) |
| `testing` *auto* | Decide what to test, pick the right test kind per operation, and skip unnecessary tests |
| `prototype` | Build a throwaway prototype to answer a design question about logic or UI |
| `debug` *auto* | Run a structured diagnosis loop for hard bugs and performance regressions |
| `codebase-design` *auto* | Shape deep-module interfaces, seams, and testable, AI-navigable boundaries |
| `audit-architecture` | Scan a codebase for deepening opportunities, produce an HTML report, and grill the one you pick |
| `domain-modeling` *auto* | Challenge terminology and record terms in `GLOSSARY.md` or decisions in ADRs |
| `research` *auto* | Research a question in primary sources via a background agent and write cited Markdown findings |
| `blast-radius` | Find what a change breaks beyond grep and prove the safety fact by running real code |
| `adversarial-review` | Run an adversarial review where only findings proven by a failing run survive |
| `code-review` *auto* | Run a parallel two-axis (Standards, Spec) fresh-context review of changes since a fixed point |
| `understand-pr` | Gate a PR or branch on your understanding: reject oversized diffs, then explain each hunk |
| `pr` *auto* | Write a pull or merge request description using the PR template |
| `merge-conflicts` | Resolve an in-progress git merge or rebase conflict |
| `app-verify` | Create or maintain a repo-local `verify-<app>` skill that drives the real app and captures proof |
| `harden-repo` | Audit repeat agent mistakes in a repo and eliminate each at the highest structural level |
| `retro` | Conduct a retrospective on a coding session |
| `catch-up` | Summarize changes since your last message in plain words, visuals first, with decidable action items |
| `clean-prose` | Scrub AI writing tells and filler from prose while preserving meaning and tone |
| `ts-style` *auto* | Apply TypeScript type-system, boundary, and runtime best practices on `.ts`/`.tsx` files |
| `writing-for-agents` *auto* | Write or edit skills, `AGENTS.md`, or `CLAUDE.md` |

### Learning

You do the thinking; the agent asks, hints and checks. Each skill follows [`skills/LEARNING.md`](skills/LEARNING.md), draws on your own code first, and logs what sticks to `~/Documents/Obsidian/work-learnings/` (`mistakes.md`, `questions.md`, `review.md`, and the subject notes). Say "ship this" to leave a learning skill and work normally.

| Skill | What it does |
|---|---|
| `tutor` | Start a learning session and route you to the right learning skill |
| `hint` | Solve a problem yourself with hints that climb one rung at a time from question to code |
| `debug-tutor` | Find a bug yourself by testing your own hypotheses while the agent asks the next question |
| `bug-autopsy` | Turn a fixed bug into a post-mortem: what you believed, what was true, what would have caught it |
| `explain-back` | Teach a concept or API back from memory while the agent probes the gaps |
| `review-tutor` | Get a senior-style review of your code that teaches through questions instead of rewriting it |
| `design-tutor` | Design a feature or defend an existing solution, challenged one constraint at a time |
| `recall-quiz` | Run a short spaced-recall quiz from your learning notes (predict, spot the bug, compare, apply) |
| `teach-topic` | Learn a topic across sessions through short lessons in a per-topic workspace |
| `study-codebase` | Learn a codebase or distributed system by predicting its behaviour and checking against the code |

## Standards

`evals/ablate.py` tests a single rule against no rule; `evals/compare.py` tests the whole setup against an earlier one. Standards that agents already follow unprompted are listed only here, where they cost no context.

| Standard | Covers | How it holds |
|---|---|---|
| ISO 24495-1:2023, plain language | Replies, commits, PRs, docs | Rule in `AGENTS.md` |
| Conventional Commits 1.0.0 | Commit messages, unless a repo's history differs | Rule in the `coding` skill; the stop check sends an agent back once to reword its unpushed commits, and `scripts/review_scope.py` reports breaches at review |
| SemVer 2.0.0 | Version numbers | Default behaviour, tested on Sonnet |
| RFC 3339, in UTC | Dates and times in data and logs | Default behaviour, tested on Sonnet |
| WCAG 2.2 AA | User interfaces | Default behaviour, tested on Sonnet with one form (labels, names, language) |

## Guard

`adapters/claude/settings.json` runs in acceptEdits mode and allows every shell command, so the agent works without prompts. `hooks/guard.py` is the safety net for what is personal, private or security-relevant:

- **Asks** before opening, uploading or printing secrets (`.env*`, `~/.ssh`, `~/.gnupg`, cloud and forge credentials, password stores, browser profiles, login tokens, the environment), publishing a package to a public registry, a force-push from a repo it cannot identify, and `rm -r $VAR/...` when it cannot tell what the variable holds.
- **Denies** root commands (`sudo` and friends: the agent gives you the command to run) and data loss: git commands that would discard existing uncommitted work, force-pushing the default branch, and `rm -r` outside a repo, `/tmp` or `~/.cache`.
- **Notes** possible shortcuts (an unlinked TODO, a lint or type suppression, a skipped test, fewer assertions) and edits outside an approved plan's scope to the agent, without prompting you.

Everything else passes, including pushes, `gh`/`glab` writes, `ssh`, installs and commands the guard cannot follow. A new rule needs a real incident behind it. A guard crash asks rather than letting the command through. Edits under `/tmp`, which a reboot clears, skip the data-loss rules and the notes; `/tmp` is also a working directory, so edits there need no approval. `python3 hooks/test_guard.py` tests the guard.

## Checks

`hooks/checks.py` formats and lints each edited file, and at the end of a turn that changed the repo it typechecks, lints and tests each project it touched (Go, Rust, Python, Node). Once those pass, it checks that a change of 30 or more code lines went through `code-review`, and Haiku compares the request with what the agent did and sends it back on any gap. A turn is blocked at most once, then ends with the problems shown to you. Uncommitted files with `prototype` as a word in their path are throwaway, so none of this checks them. A repo overrides the detected commands with an executable `.claude/checks.sh`, called as `checks.sh file <path>` or `checks.sh stop`; a non-zero exit fails the check.

The OpenCode plugin (`adapters/opencode/`) runs the same guard and checks: deny throws before the tool runs, ask goes through the `agent-workflow.guard` permission, guard notes are delivered before the next model step, per-file failures are appended to the edit result, and stop problems are sent back as a synthetic message. The Antigravity and OpenCode stop adapters also run a silent plain-language check that queues a one-line next-turn reminder on slips without forcing a retry. Tools the guard has no rules for (code mode, fetches, spawned agents) pass unchecked. `.claude/checks.sh stop` runs every test in this repo, the prose lint and the plugin typecheck.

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
ln -sfn ~/Documents/agent-workflow/adapters/opencode/plugin ~/.config/opencode/plugins/agent-workflow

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
