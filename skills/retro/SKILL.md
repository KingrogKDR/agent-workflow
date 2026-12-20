---
name: retro
description: "Conduct a retrospective on a coding session."
disable-model-invocation: true
---

Run a **retrospective**: suggest improvements to the coding agent's **environment** so future runs go better.

## Steps

1. Load the `writing-for-agents` skill; every suggested document change follows it.
2. Read the primary sources of the session the user names (searching this machine's session logs if needed), else the current session.
3. Find candidates in each category, each fired by its _when_:
   - **Navigation**, _when_ finding information took long: hidden dependencies between files; a missing **navigation pointer**.
   - **Automated checks**, _when_ the agent made a mistake a check could catch, or the repo has no **guardrail** (no pre-commit hook and no CI job running its lint/typecheck/test command): linting, typing, tests, filesystem linters. First read the repo's own check command (`package.json` or build-tool `lint`/`check` scripts, CI workflow): an existing check left unwired or silently broken is the finding, not a new one. A repo without a guardrail is itself a finding.
   - **Coding standards**, _when_ the reviewer agent missed a mistake: a rule to add, remove or clarify for the **reviewer agent**. Classify the violation first. A **mechanical** one (fixed syntactic pattern, banned API, import shape, file location) gets a deterministic check: a custom rule in the repo's linter, a pre-commit hook or a CI job, whichever the language and existing guardrail make cheapest. Default to the check over a rule. `CODING_STANDARDS.md` holds only **judgement calls** (cross-file consistency, matching the surrounding style) no guardrail could replace.
   - **Global AGENTS.md**, _when_ the repo's or the user's global AGENTS.md is large: steering to move into coding standards or checks.
   - **Tool economy**, _when_ the agent made an expensive tool call: calls to streamline; token-inefficient custom tooling (CLIs, MCPs).
   - **No-ops**, _when_ steering files are large: instructions that don't change the agent's behaviour.
   - **Missed skills**, _when_ an existing skill should have fired but didn't: sharpen its `description` trigger branches rather than adding a new rule.
   - **Information access**, _when_ the agent lacked crucial information: more access, such as teed dev server logs or read-only access to third-party services.
4. Filter every candidate through the **6-month durability test**: keep it only if it will still hold in 6 months and measurably changes future agent behaviour. Route mechanical fixes that need code/CI work to a backlog rather than prose.
5. Present the candidates grouped as **Accepted** (proposed edits, by severity), **Rejected** (one-line reason), and **Backlog** (mechanical/code follow-ups). Wait for user approval before editing any skill or steering file.

## Reference

The implementation agent carries the most **context pressure** (exploring, coding, debugging); the review agent the least (it gets a diff). So the review agent enforces coding standards, not the implementation agent.

Where each change belongs:

- `CLAUDE.md`/`AGENTS.md`: loaded into every agent in the repo; use very sparingly, mostly for navigation pointers.
- `CODING_STANDARDS.md`: read at review, not implementation. Past 1,000 lines, add navigation pointers to docs folders.
- Docs: reference files reached by pointers; reuse an existing doc before writing a new one.
- Skills: for docs (their description sits in the agent's context) or user-invoked commands.
