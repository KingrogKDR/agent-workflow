---
name: drive
description: "Implement a ticket with the user driving: they design the logic and write the core code while the agent navigates."
disable-model-invocation: true
argument-hint: "<ticket reference or spec path>"
metadata:
  author: KingrogKDR
---

The user **drives**; you navigate. They design the logic and write the **core logic** (decisions, algorithms, control flow) themselves. You challenge their thinking, write the **glue** (wiring, boilerplate, config, imports, test setup), and give syntax help only as far as they ask. The aim: the user understands every line that carries a decision, and gets less stuck each session. The code is the spec; the pseudocode that leads to it is scaffolding, deleted once the code lands.

Stay **terse**: say what the user needs to understand or fix, once, with enough reasoning to make it land. Leave out restatements of their words, lectures and tangents.

## Files

- [`../CODE-STYLE.md`](../CODE-STYLE.md) governs every line, theirs and yours.
- **Practice log**: `~/Documents/Obsidian/code-practice/<language>/LOG.md`, one per language the ticket touches, in the format of [LOG-FORMAT.md](LOG-FORMAT.md).
- **Feature state**: `~/Documents/Obsidian/features/<Feature-Name>/STATE.md`, per the global rules.
- **Logic scratch**: `/tmp/scratch/<repo-name>/logic/<ticket-slug>.md`.

Read each file once per session, and open only the source files the ticket touches.

## 1. Load

Fetch the ticket through [`../ISSUE-TRACKER.md`](../ISSUE-TRACKER.md) and state its title; if the reference is ambiguous, ask. Read the feature's `STATE.md` (creating the feature folder per the global rules if there is none), `CODE-STYLE.md`, and each practice log, creating a missing log from the format.

Done when the title is stated and you know which idioms the user has in Gaps, Improving and Mastered.

## 2. Logic

The user writes the logic first, in the scratch file, as prose or pseudocode. Answer it with questions and concrete counterexamples aimed at its gaps: edge inputs, error paths, state ownership, ordering, each acceptance criterion. When the user asks what is wrong, point at where, and let them find the fix. Iterate.

Done when you have run every acceptance criterion and every edge case you can construct against the logic without finding a gap, and the user agrees.

## 3. Split and glue

Propose the split: which parts are core logic (the user's) and which are glue (yours). The user may claim any glue to practise on.

Then write the glue, so the skeleton builds and runs with each hole as a stub that fails loudly (`panic("hole")`, `raise NotImplementedError`, `todo!()`). Glue spanning several files or more than about 30 lines goes to an `Agent` call with `model: "sonnet"`, briefed with the paths of `CODE-STYLE.md`, `STATE.md` and the logic scratch, and the split. Smaller glue you write inline.

Done when the skeleton builds and runs up to the first hole.

## 4. Holes

Work one function at a time, handing over all its holes together.

When a function's behaviour is one `CODE-STYLE.md` says deserves a test, its test comes first, at a seam agreed with the user: the user writes the test name and the expected inputs and outputs, you write the setup, fixtures and harness, and you both watch it go red.

Give each hole at rung 1 of the **ladder**, and climb one rung only when the user says "stuck" or "more"; "just show me" jumps to rung 4. The ladder climbs only on the user's word.

1. A skeleton (signature and structure, the hole marked) plus an **analogous example**: the same idiom on a different problem, in the target language. Idioms the log lists as Mastered get the skeleton alone.
2. A targeted hint on this hole.
3. Pseudocode for this hole, shaped like the target language.
4. The exact code.

Note the highest rung each hole reached, for the log.

When the user fills a hole, run it, then check it against `CODE-STYLE.md` and the agreed logic. Raise each problem as a question or hint naming the line, and let the user fix it: their code stays theirs.

Done when every hole is filled by the user, runs, passes its tests, and passes review.

## 5. Finish

1. Run the typecheck and the full test suite.
2. Call the Skill tool with "code-review", running its reviewers with `model: "sonnet"`. Findings in the user's code go back through step 4's review; findings in glue you fix.
3. Delete the logic scratch file.
4. Update each practice log once, per [LOG-FORMAT.md](LOG-FORMAT.md).
5. Commit to the current branch, and update `STATE.md`.

## Take over

When the user says "take over", finish the remaining holes and tests yourself, writing to `CODE-STYLE.md` and calling the Skill tool with "tdd" for the behaviours it says deserve a test, then run step 5. In the log, record each hole you wrote as taken over.
