---
trigger: always_on
description: "Antigravity model, subagent, and tool overrides for shared AGENTS.md and skills."
---

# Antigravity Overrides

## Model Mapping

When the user explicitly asks for Claude Sonnet or Opus and the active harness/selector exposes them (e.g. main model selector, `/swarm`, or `agy -p`), use the requested Claude model directly.

When a skill or rule names a Claude model (e.g. `model: "sonnet"` in `code-review`) and `invoke_subagent` only exposes Gemini models, map it to:

- `haiku` → `Gemini Hydrogen (Medium)` (or `flash_lite` for purely mechanical lookups)
- `sonnet` → `Gemini Helium (Medium)`
- `opus` → `Gemini Neon (Medium)` (or `Gemini Neon (High)` for the hardest debugging/design calls)

Do not use `Gemini Carbon`.

## Subagent & Tool Mapping

- **Briefs**: every subagent brief follows `/home/kingrog/.claude/skills/SUBAGENT-BRIEF.md`.
- **Read-only subagents**: use `TypeName: "research"` (no network/MCP). If read-only work needs network or MCP, use `TypeName: "self"` with "do not edit files" in the brief and verify `git status` afterward.
- **Parallel editing**: pass `Workspace: "share"` (isolated working copy sharing repo storage) or `Workspace: "branch"` (isolated clone) when sibling subagents edit or build concurrently.
- **Parallel "foreground" calls**: launch sibling subagents together via `invoke_subagent` in one turn and wait for their replies before aggregating (no polling); resume an idle subagent with `send_message` using its `conversationId`.
- **Skill tool**: when a skill says to call the `Skill` tool with a name (e.g. `"codebase-design"`), read that skill's `SKILL.md` directly.
- **Tool equivalents**: `AskUserQuestion` → `ask_question`, `TodoWrite` → `update_steps`, `/loop` → `schedule`, web UI verification → built-in `browser` subagent.
- **Transcripts** (for `retro`): `<appDataDir>/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` (compact) and `transcript_full.jsonl`.
