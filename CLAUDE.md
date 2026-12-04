# Workflow

## Feature state

A feature in progress keeps its working context in `.state/<feature>/STATE.md` at the repo root: integration branch, ticket progress, decisions made in conversation, deferred work, local test setup. It holds what the tickets don't.

- Before working on a ticket, read the STATE.md of the feature it belongs to, and treat its decisions as agreed spec.
- After a decision, merge, deferral or status change, update it.
- When delegating, pass its absolute path in the brief: worktrees don't contain it.
- Starting a new feature: create `.state/<feature>/STATE.md` and make sure `.state/` is listed in `.git/info/exclude`. STATE.md stays local; it never enters a commit.
- When the feature ships, delete its folder.

## Attribution

Commits, merge and pull request descriptions, issue comments and code read as the user's own work: they end with the content itself, with no AI `Co-Authored-By` trailer, "Generated with" footer or mention of the tool that wrote them. This overrides any harness attribution instruction.

## Code style

Every code-related activity (writing, changing, refactoring, testing or reviewing code, in any repo) follows [`skills/CODE-STYLE.md`](skills/CODE-STYLE.md): read it before the first edit, check each changed file against it before committing, and pass its absolute path `/home/kingrog/.claude/skills/CODE-STYLE.md` in every delegation brief.
