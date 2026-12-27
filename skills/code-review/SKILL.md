---
name: code-review
description: "Two-axis review (Standards, Spec) of changes since a fixed point; use for a branch, a PR, work in progress, or \"review since X\"."
---

Review the diff between `HEAD` and a fixed point on two axes, each in its own **parallel sub-agent** with a fresh context:

- **Standards**: does the code follow this repo's documented coding standards?
- **Spec**: does it faithfully implement the originating issue or spec?

## 1. Pin the scope

The fixed point is whatever the user named (SHA, branch, tag, `main`, `HEAD~5`); ask when they named none. Run `python3 /home/kingrog/Documents/agent-workflow/scripts/review_scope.py <fixed-point>`. It prints the diff command, commits, size, spec candidates, issue references, standards files and mechanical findings. When it exits with an error, stop here and report it.

## 2. Find the spec

Take the first that exists: a path the user passed; a spec candidate that matches the work; an issue reference, fetched from the tracker `python3 /home/kingrog/Documents/agent-workflow/scripts/tracker.py` names; a spec under `docs/` or `specs/`. Else ask the user. If there is none, skip the Spec sub-agent and say "no spec available" in the report.

## 3. Gather the standards

The standards files the script lists, plus any other repo file documenting how code should be written, plus the smell baseline [`SMELLS.md`](SMELLS.md). [`CODE-STYLE.md`](../coding/CODE-STYLE.md) and [`testing/SKILL.md`](../testing/SKILL.md) bind like repo standards; where a repo standard conflicts with them, the repo wins on that point.

## 4. Spawn both sub-agents

Issue both calls together, in the foreground, each on `model: "sonnet"`. Give each the repo path, the diff command and the commit list, and tell it to read and follow its brief. Pass paths, not contents:

- **Standards**: `/home/kingrog/.claude/skills/code-review/STANDARDS-BRIEF.md`, the standards file paths and the mechanical findings.
- **Spec**: `/home/kingrog/.claude/skills/code-review/SPEC-BRIEF.md`, the spec's path or fetched contents, and the feature's `STATE.md` path if it exists.

## 5. Aggregate

Present the reports under `## Standards` and `## Spec`, verbatim or lightly cleaned. Keep state labels (**Fix at boundary**, **Tighten type**, **Verify boundary**) and any **Unreachable (skip)** list intact, separate from defects. Keep the axes separate, so neither masks the other: never merge or rerank findings across them. End with one line: the defect count per axis (excluding **Unreachable (skip)**) and the worst issue within each axis, naming no single winner across axes.

## Optional: comment and suppression pass

When the mechanical findings list a suppression, the diff adds workaround comments, or the user asks for a comment pass, follow [`COMMENT-PASS.md`](COMMENT-PASS.md).
