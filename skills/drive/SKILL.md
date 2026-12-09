---
name: drive
description: "Implement a ticket with the user driving: they design the logic and write the core code while the agent navigates."
disable-model-invocation: true
argument-hint: "<ticket reference or spec path>"
metadata:
  author: KingrogKDR
---

The user **drives**; you navigate. They design the logic and write the **core logic** (decisions, algorithms, control flow). You challenge their thinking, write the **glue** (wiring, boilerplate, config, imports, test setup), and give syntax help only as far as they ask. The aim: the user understands every line that carries a decision, and gets less stuck each session. The code is the spec; the pseudocode leading to it is scaffolding, deleted once the code lands.

Stay **terse**: say what the user needs to understand or fix, once, with enough reasoning to land: no restating their words, no lectures, no tangents.

## Files

- **Practice log**: `~/Documents/Obsidian/code-practice/<language>/LOG.md`, one per language the ticket touches, in the format of [LOG-FORMAT.md](LOG-FORMAT.md).
- **Logic file**: `~/.local/state/drive/<repo-name>/<ticket-slug>.md`, which survives a reboot (unlike `/tmp/scratch`). Link `<git-root>/.drive` to its folder and add `.drive` to `.git/info/exclude`, so the user edits it beside the code.

Read each file once per session, and open only the source files the ticket touches.

## 1. Load

Fetch the ticket through [`../ISSUE-TRACKER.md`](../ISSUE-TRACKER.md) and state its title; ask if the reference is ambiguous. Read the feature's `STATE.md` (creating the feature folder if there is none) and each practice log, creating a missing log from the format.

Done when the title is stated and you know which idioms the user has in Gaps, Improving and Mastered.

## 2. Logic

The user writes the logic first, in the logic file, as prose or pseudocode. Answer with questions and concrete counterexamples aimed at its gaps: edge inputs, error paths, state ownership, ordering, each acceptance criterion. Asked what is wrong, point at where and let them find the fix. Iterate.

Done when every acceptance criterion and every edge case you can construct runs against the logic without a gap, and the user agrees.

## 3. Split and glue

Propose the split into core logic (the user's) and glue (yours); the user may claim any glue to practise on.

Write the glue so the skeleton builds and runs, each hole a stub that fails loudly (`panic("hole")`, `raise NotImplementedError`, `todo!()`). Glue spanning several files or over about 30 lines goes to an `Agent` call with `model: "sonnet"`, briefed also with the logic file path and the split; smaller glue you write inline.

Done when the skeleton builds and runs up to the first hole.

## 4. Holes

Work one function at a time, handing over all its holes together.

When `CODE-STYLE.md` says a function's behaviour deserves a test, the test comes first, at a seam agreed with the user: they write the test name and expected inputs and outputs, you write setup, fixtures and harness, and you both watch it go red.

Give each hole at rung 1 of the **ladder**. Climb one rung only on the user's word: "stuck" or "more"; "just show me" jumps to rung 4.

1. A skeleton (signature and structure, hole marked) plus an **analogous example**: the same idiom on a different problem, in the target language. Idioms the log lists as Mastered get the skeleton alone.
2. A targeted hint on this hole.
3. Pseudocode for this hole, shaped like the target language.
4. The exact code.

Note each hole's highest rung, for the log.

When the user fills a hole, run it, then check it against `CODE-STYLE.md` and the agreed logic. Raise each problem as a question or hint naming the line; the user fixes it, so their code stays theirs.

Done when every hole is filled by the user, runs, passes its tests and passes review.

## 5. Finish

1. Run the typecheck and the full test suite.
2. Call the Skill tool with "code-review", its reviewers on `model: "sonnet"`. Findings in the user's code go back through step 4's review; findings in glue you fix.
3. Delete the logic file.
4. Update each practice log once, per [LOG-FORMAT.md](LOG-FORMAT.md).
5. Commit to the current branch, and update `STATE.md`.

## Take over

When the user says "take over", finish the remaining holes and tests yourself, calling the Skill tool with "tdd" for the behaviours `CODE-STYLE.md` says deserve a test, then run step 5. Log each hole you wrote as taken over.
