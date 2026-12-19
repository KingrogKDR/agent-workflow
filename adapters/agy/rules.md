# Antigravity Overrides

## Model Mapping

When a skill or rule names a Claude model (e.g. `model: "sonnet"` in `code-review`), map it to these Antigravity `invoke_subagent` `Model` values instead of passing the Claude name:

- `haiku` → `Gemini Hydrogen (Medium)` (or `flash_lite` for purely mechanical lookups)
- `sonnet` → `Gemini Helium (Medium)`
- `opus` → `Gemini Neon (Medium)` (or `Gemini Neon (High)` for the hardest debugging/design calls)

Do not use `Gemini Carbon`.

## Skill Tool Mapping

- When a skill asks for parallel sub-agents "in the foreground", launch them together via `invoke_subagent` in one turn and wait for their replies before aggregating.
- When a skill says to call the `Skill` tool with a name (e.g. `"codebase-design"`), read that skill's `SKILL.md` directly.
