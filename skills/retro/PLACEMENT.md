# Where each change belongs

The implementation agent carries the most **context pressure** (exploring, coding, debugging); the review agent the least (it gets a diff). So the review agent enforces coding standards, not the implementation agent.

Where each change belongs:

- `CLAUDE.md`/`AGENTS.md`: loaded into every agent in the repo; use very sparingly, mostly for navigation pointers.
- `CODING_STANDARDS.md`: read at review, not implementation. Past 1,000 lines, add navigation pointers to docs folders.
- Docs: reference files reached by pointers; reuse an existing doc before writing a new one.
- Skills: for docs (their description sits in the agent's context) or user-invoked commands.
