---
name: code-review
description: "Two-axis review (Standards, Spec) of changes since a fixed point; use for a branch, a PR, work in progress, or \"review since X\"."
---

Review the diff between `HEAD` and a fixed point on two axes, each in its own **parallel sub-agent** with a fresh context:

- **Standards**: does the code follow this repo's documented coding standards?
- **Spec**: does it faithfully implement the originating issue or spec?

Find the issue tracker with [`../ISSUE-TRACKER.md`](../ISSUE-TRACKER.md).

## 1. Pin the fixed point

The fixed point is whatever the user named (SHA, branch, tag, `main`, `HEAD~5`); ask when they named none. Capture the diff command `git diff <fixed-point>...HEAD` (three-dot: against the merge-base) and the commits from `git log <fixed-point>..HEAD --oneline`.

Done when `git rev-parse <fixed-point>` resolves and the diff is non-empty; otherwise stop here, before any sub-agent.

## 2. Find the spec

Take the first that exists:

1. A path the user passed.
2. `~/Documents/Obsidian/features/<Feature-Name>/spec.md`, the feature matching the branch name or the diff's work.
3. Issue references in the commit messages (`#123`, `Closes #45`, GitLab `!67`), fetched from the tracker.
4. A spec under `docs/` or `specs/` matching the branch name or feature.
5. Else ask the user. If there is none, skip the Spec sub-agent and say "no spec available" in the report.

## 3. Gather the standards

List every repo file documenting how code should be written; `CODING_STANDARDS.md` and `CONTRIBUTING.md` are on it when they exist. Add:

- [`../CODE-STYLE.md`](../CODE-STYLE.md), binding like a repo standard. Hard violations: a disallowed or stale comment in touched code, a missing interface comment on a public contract that goes beyond its signature, a shallow function extracted for a single caller, a swallowed error, a test of glue, trivial code or a third-party dependency, a silent fallback or cast hiding an invariant, a half-applied multi-step update, and every hard violation listed under Simplicity, Architecture and Dependencies. Where a repo standard conflicts with it, the repo wins on that point.
- The **smell baseline**, [`SMELLS.md`](SMELLS.md).

## 4. Spawn both sub-agents

Issue both calls together, in the foreground, each on `model: "sonnet"`. Give each the diff command and commit list, plus:

**Standards**: the standards file list, with `CODE-STYLE.md` and `SMELLS.md` pasted in full (it has no other access to them), and the brief: "Report, per file/hunk where relevant, (a) every place the diff violates a documented standard, citing the standard (file + rule); and (b) any baseline smell, named, with the hunk quoted. Distinguish hard violations from judgement calls: documented-standard breaches can be hard, baseline smells are always judgement calls, and a documented repo standard overrides the baseline. For each finding, name its fix and weigh it: a fix costing more than the smell is reported as 'leave it', not a defect. Also flag any change in the diff that is a cure worse than its disease: a refactor, abstraction or guard adding more complexity than the problem it addresses. Rank findings by what the defect would cost (correctness, interfaces, persisted data, security, the hot path), structural regressions (architecture, coupling, spaghetti growth) first among equals, and prefer a few high-conviction findings to many nits. Skip anything tooling enforces. Under 400 words."

**Spec**: the spec's path or fetched contents; the contents of `~/Documents/Obsidian/features/<Feature-Name>/STATE.md` if it exists (its decisions are agreed spec, so behaviour they cover is not scope creep); and the brief: "Report: (a) requirements the spec asked for that are missing or partial; (b) behaviour in the diff that wasn't asked for (scope creep); (c) requirements that look implemented but wrongly. Quote the spec line for each finding. Under 400 words."

## 5. Aggregate

Present the reports under `## Standards` and `## Spec`, verbatim or lightly cleaned. Keep the axes separate, so neither masks the other: never merge or rerank findings across them. End with one line: the findings count per axis and the worst issue within each axis, naming no single winner across axes.

## Optional: comment & suppression pass

When the diff adds workaround comments or lint/type suppressions (`eslint-disable`, `@ts-expect-error`, `//nolint`, `# type: ignore`), or when the user asks for a comment pass, run an extra read-only sub-agent over the diff:

- Only keep: legal/license headers, public contract doc comments, issue/RFC links for constraints code cannot express, and verified external/dependency gotchas.
- Flag every correctness/safety suppression or workaround comment in our own code as **`MUST KILL`** (naming the symbol to rename, type, or reshape instead of commenting).
- Quote any unverifiable external claim verbatim under **`REVIEW`** with the rule it claims.
