---
name: understand-pr
description: "Gate a PR or branch on the user understanding every hunk: reject oversized changes, then walk each hunk until the user explains it."
disable-model-invocation: true
argument-hint: "<PR number or URL, or a branch>"
metadata:
  author: KingrogKDR
---

The user **explains**; the code checks them. A change, a colleague's PR or their own branch, merges only once they understand every hunk. Never approve, merge or draft an approval before step 4.

Stay **terse**. The user explains a hunk before you do.

## Progress file

`~/.local/state/understand-pr/<repo-name>/<pr-number-or-branch>.md`. Link `<git-root>/.understand-pr` to its folder and add `.understand-pr` to `.git/info/exclude`. It holds the fixed point and head SHA, each hunk (`file:lines`) as `passed` or `open`, open questions, and drafted comments. When it exists, resume from it; if the head moved, new or changed hunks reopen. Delete it once the change clears.

## 1. Size gate

Pin the diff: a PR's `base...head`, fetching the head without checking it out (`git fetch origin pull/<n>/head`), or `<default-branch>...HEAD` for a branch. Run `python3 /home/kingrog/Documents/agent-workflow/scripts/review_scope.py <base> <head>`: its Size line gives the count and the verdict.

Over the gate: stop here. Draft a split into vertical slices, each working on its own and under 400 lines: a comment for the user to post on a colleague's PR, a plan on their own branch.

Done when the count, its exclusions and the verdict are stated.

## 2. Review and simulate in the background

On the same diff, spawn two background `Agent`s: one running [`code-review`](../code-review/SKILL.md), one building the **simulation** in [`SIMULATE.md`](SIMULATE.md). Their findings become questions in step 3, never a verdict.

## 3. Walk the hunks

Order hunks for reading: types and interfaces, then their implementation, then callers, then tests. Trivial hunks (imports, renames, formatting) pass as one batch on a single confirmation.

For each hunk, the user says in their own words what it does and why it exists, then answers one prediction question you pick: an edge input, a failure path, "why not the simpler X?", "is this change worth its cost?", or a code-review finding on that hunk. Check both against the code; on a miss, point where to look and let them find it, then mark the hunk `passed`.

When the code cannot answer why, even with your help, the change has a defect: on a colleague's PR, draft a review comment for the author; on the user's branch, they fix the code or add a why comment.

Done when every hunk is `passed`.

## 4. Clear

Report hunks passed, code-review findings per axis, the simulation table (or why it was skipped), and drafted comments. Only now may the user approve or merge.
