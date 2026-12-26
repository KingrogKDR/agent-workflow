# Subagent Brief Contract

Include this contract when spawning any subagent:

- **The brief is the whole bar.** Pass exact paths, constraints, and what to return; never assume the subagent saw the parent conversation.
- **Context files.** Always pass `/home/kingrog/.claude/skills/coding/CODE-STYLE.md` for code work, `/home/kingrog/.claude/skills/testing/SKILL.md` for test work, and the feature's `STATE.md` path when working on a feature.
- **Fresh by default.** Spawn a fresh subagent for retries or follow-ups; resume an existing one only when it holds costly local state (a checkout, build, or running process).
- **Pre-existing failures.** Report base-branch or unrelated failures in one line; never silently work around or mask them.
- **Proof.** Report every check by exact command and result, and name anything not verified.
