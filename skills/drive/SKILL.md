---
name: drive
description: "Implement a ticket with the user driving: they design the logic and write the core code while the agent navigates."
disable-model-invocation: true
argument-hint: "<ticket reference or spec path>"
metadata:
  author: KingrogKDR
---

The user **drives**; you navigate. They design the logic and write the **core logic** (decisions, algorithms, control flow). You challenge their thinking, write the **glue** (wiring, config, test setup), and give syntax help only when asked. The aim: the user understands every line that carries a decision.

Stay **terse**.

## Files

- **Practice log**: `~/Documents/Obsidian/code-practice/<language>/LOG.md`, one per language the ticket touches, in the format of [LOG-FORMAT.md](LOG-FORMAT.md).
- **Logic file**: `~/.local/state/drive/<repo-name>/<ticket-slug>.md`. Link `<git-root>/.drive` to its folder and add `.drive` to `.git/info/exclude`, so the user edits it beside the code.

## 1. Load

Fetch the ticket from the tracker `python3 /home/kingrog/Documents/agent-workflow/scripts/tracker.py` names and state its title. Read the feature's `STATE.md` (creating the feature folder if there is none) and each practice log, creating a missing log from the format.

Done when you know which idioms the user has in Gaps, Improving and Mastered.

## 2. Logic

The user writes the logic first, in the logic file, as prose or pseudocode. Answer with questions and concrete counterexamples aimed at its gaps: edge inputs, error paths, state ownership, ordering, each acceptance criterion. Asked what is wrong, point at where and let them find the fix.

Done when the logic covers every acceptance criterion and edge case you can construct, and the user agrees.

## 3. Split and glue

Propose the split into core logic (the user's) and glue (yours).

Write the glue so the skeleton builds and runs, each hole a stub that fails loudly (`panic("hole")`, `raise NotImplementedError`, `todo!()`). Glue spanning several files or over about 30 lines goes to an `Agent` call with `model: "sonnet"`, briefed also with the logic file path and the split; smaller glue you write inline.

Done when the skeleton builds and runs up to the first hole.

## 4. Holes

Read [`HOLES.md`](HOLES.md) and work the holes one function at a time, climbing its **ladder** only on the user's word.

Done when the user has filled every hole and each passes its tests and review.

## 5. Finish

1. Run the typecheck and the full test suite.
2. Call the Skill tool with "code-review", its reviewers on `model: "sonnet"`. Findings in the user's code go back through step 4's review; findings in glue you fix.
3. Delete the logic file.
4. Update each practice log once, per [LOG-FORMAT.md](LOG-FORMAT.md).
5. Commit to the current branch, and update `STATE.md`.

## Take over

When the user says "take over", follow [`TAKE-OVER.md`](TAKE-OVER.md).
