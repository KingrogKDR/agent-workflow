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
   - **Information access**, _when_ the agent lacked crucial information: more access, such as teed dev server logs or read-only access to third-party services.
4. Present the candidates to the user by severity.

## Reference

The implementation agent carries the most **context pressure** (exploring, coding, debugging); the review agent the least (it gets a diff). So the review agent enforces coding standards, not the implementation agent.

Where each change belongs:

- `CLAUDE.md`/`AGENTS.md`: loaded into every agent in the repo; use very sparingly, mostly for navigation pointers.
- `CODING_STANDARDS.md`: read at review, not implementation. Past 1,000 lines, add navigation pointers to docs folders.
- Docs: reference files reached by pointers; reuse an existing doc before writing a new one.
- Skills: for docs (their description sits in the agent's context) or user-invoked commands.
