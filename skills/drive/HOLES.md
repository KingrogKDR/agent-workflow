# Holes and the ladder

Step 4 of [`SKILL.md`](SKILL.md).

Work one function at a time, handing over all its holes together.

When the testing skill says a function's behaviour deserves a test, the test comes first, at a seam agreed with the user: they write the test name and expected inputs and outputs, you write setup, fixtures and harness, and you both watch it go red.

Give each hole at rung 1 of the **ladder**. Climb one rung only on the user's word: "stuck" or "more"; "just show me" jumps to rung 4.

1. A skeleton (signature and structure, hole marked) plus an **analogous example**: the same idiom on a different problem, in the target language. Idioms the log lists as Mastered get the skeleton alone.
2. A targeted hint on this hole.
3. Pseudocode for this hole, shaped like the target language.
4. The exact code.

Note each hole's highest rung, for the log.

When the user fills a hole, run it, then check it against `coding`'s `CODE-STYLE.md` and the agreed logic. Raise each problem as a question or hint naming the line; the user fixes it, so their code stays theirs.

Done when every hole is filled by the user, runs, passes its tests and passes review.
