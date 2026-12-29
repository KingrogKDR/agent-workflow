---
trigger: always_on
description: "Antigravity model, subagent, and tool overrides for shared AGENTS.md and skills."
---

# Antigravity Overrides

## Models

Use Claude Sonnet or Opus directly when asked and exposed (main selector, `/swarm`, `agy -p`).

When a skill names a Claude model (e.g. `model: "sonnet"` in `code-review`) and `invoke_subagent` only offers Gemini:

- `haiku` → `Gemini Hydrogen (Medium)` (`flash_lite` for mechanical lookups, summaries, boilerplate)
- `sonnet` → `Gemini Helium (Medium)` (default for standard coding, tests, reviews, prototypes)
- `opus` → `Gemini Neon (Medium)` (`Gemini Neon (High)` for architecture, hard debugging, security)

Skip calling a model when `codebase-memory-mcp`, `checks.py`, `rtk`, or `rg` answers deterministically. Never use `Gemini Carbon`.

## Subagents & Tools

- **Briefs:** follow `/home/kingrog/.claude/skills/SUBAGENT-BRIEF.md`.
- **Read-only:** use `TypeName: "research"` (no network/MCP). With network/MCP, use `TypeName: "self"`, say "do not edit files", and check `git status` after.
- **Parallel edits:** pass `Workspace: "share"` (shared repo storage) or `"branch"` (isolated clone) for concurrent editing/building.
- **Parallel calls:** launch siblings via `invoke_subagent` in one turn and wait without polling; resume idle ones with `send_message` and `conversationId`.
- **`Skill` tool:** read the named skill's `SKILL.md` directly (e.g. `"codebase-design"`).
- **Tools:** `AskUserQuestion` → `ask_question`, `TodoWrite` → `update_steps`, `/loop` → `schedule`, web UI check → `browser` subagent.
- **Transcripts (`retro`):** `<appDataDir>/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` (compact) and `transcript_full.jsonl`.
