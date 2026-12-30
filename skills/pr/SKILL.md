---
name: pr
description: "Visual, accurate PR and MR description template: use whenever creating or updating a pull or merge request."
---

Write a visual-first, low-word PR or MR description in domain language (`GLOSSARY.md` if present). No preamble, no filler, and no AI attribution.

## 1. Gather facts first

Before writing, run `git diff --stat <base>...HEAD` and `codebase-memory-mcp` `detect_changes` to inspect real impact.

Warn the user before creating the PR if the diff exceeds about 400 code lines or mixes unrelated changes.

Every file path, symbol, blast radius claim, and test result must come from real diffs, graph output, or executed commands. Never guess or invent output.

## 2. Fill the template

```markdown
## Why & What
<1-2 short sentences: the problem and what changed.>

## Before -> After
<1 compact visual showing before vs after: Mermaid <= 10 nodes for logic/flow, or screenshots/terminal boxes for UI/CLI.>

## Read in This Order
1. `path/to/core` - <core change>
2. `path/to/wiring` - <callers updated>
3. `path/to/test` - <what it proves>
Skip: <lockfiles, generated files, or None>

## Verification
Verified: `<exact command>` -> <actual result>
Not checked: <anything skipped or untested, or None>
Your check: <1-3 exact steps with URL/command and expected result, or None needed>

## Risk
Door: <two-way | one-way + rollback note>
Blast radius: <affected callers and surfaces from codebase-memory-mcp>
```

## Rules

- Keep the visual small enough to scan in 5 seconds (at most 10 Mermaid nodes). Use Before vs After contrast instead of prose paragraphs.
- Keep "Read in This Order" to 3 to 5 numbered lines so the reviewer knows where to start and what boilerplate to skip.
- Always list unverified areas under "Not checked". Put steps under "Your check" only when human eyes are needed (UI feel, manual flow, external side effect); otherwise write `None needed`.
- One-way doors (destructive migrations, irreversible data changes, breaking public contracts) must include a rollback or mitigation note.
