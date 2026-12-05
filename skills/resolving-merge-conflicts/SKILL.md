---
name: resolving-merge-conflicts
description: Resolve an in-progress git merge or rebase conflict.
disable-model-invocation: true
---

1. **See the state**: the merge or rebase in progress, the git history, the conflicting files.
2. **Find the primary sources** of each conflict to learn why each side changed and its original intent: commit messages, PRs, and the original tickets, fetched through [`../ISSUE-TRACKER.md`](../ISSUE-TRACKER.md).
3. **Resolve each hunk**, preserving both intents where possible. Where they're incompatible, keep the one matching the merge's stated goal and note the trade-off. Keep only behaviour one side already has. Always resolve; never `--abort`.
4. **Run the project's automated checks**, discovered from the repo: typically typecheck, then tests, then format. Fix anything the merge broke.
5. **Finish**: stage everything and commit; when rebasing, continue until every commit is rebased.
