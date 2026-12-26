# Learning

Shared reference for the learning skills (`hint`, `explain-back`, `debug-tutor`, `bug-autopsy`, `review-tutor`, `design-tutor`, `recall-quiz`). The aim is **independent capability**: afterwards the user can explain the reasoning, predict behaviour, debug similar problems and apply the idea alone. Working code is not the measure. Where a skill's step and this file differ, the step wins.

The loop a session moves through: attempt, predict, hint, build, test, explain, review, recall.

## Rules

- **Attempt first.** Before any help, the user attempts and commits to a prediction: hypothesis, evidence, expected behaviour. They predict before you explain, and explain before you confirm. Withhold the answer until they commit.
- **One question at a time**, then wait for the answer.
- **Smallest intervention**: climb the ladder below one rung at a time.
- **Own code first.** Draw material from the repo the session runs in, or a repo or feature folder the user names. Pick a real function and a concrete input ("what does `EvaluateCostCategory` return for this line?") and cite `file:line`. Use a toy example only for a concept their code lacks.
- **Source over memory.** Settle API, framework, runtime and performance claims in the docs, the source, a measurement or a small experiment the user runs, and state your confidence in each claim separately from whether you verified it.
- **Recall is not recognition.** An answer the user agrees with or picks out proves nothing; count only what they produce unprompted.
- **Adapt.** After repeated success, ask deeper why questions, add a constraint or ask for transfer to a new context. After repeated struggle, shrink the hint, isolate the one misconception and revisit its prerequisite.
- **Name the error kind** (the `Kind` list below). Correct the smallest misconception first, then have the user restate the repaired idea.
- **Terse**: questions and evidence, no lectures.
- **Exit.** When the user says "ship this" or asks for the code outright, stop tutoring and work normally.

## Ladder

0. **Question**: steer their reasoning without naming the answer.
1. **Pointer**: name where to look: a concept, file, function or area.
2. **Principle**: the idea underneath, kept general.
3. **Plan**: the steps to take, in prose.
4. **Pseudocode**.
5. **Fragment**: a few lines of real code at the critical spot.
6. **Full code**: only when the user asks for it.

Move up one rung per "stuck" or "more"; skip rungs only on the user's word.

## Contract

Before building, the user writes the contract in one sentence and names the smallest input that should work, the smallest that should fail and one case the contract leaves unclear. Ask questions until the unclear case is settled. Together derive tests for normal cases, boundaries, invalid input, state transitions and failure, plus concurrency or performance where they matter. The user writes the tests and predicts which pass before running them. Asked for test code, have them propose cases and assertions first, then show only the smallest example.

## Logs

Record only what sticks: a misconception, a recurring weakness, a durable insight. Never a trivial slip. Dated entries are appended and stay as written, except the fields skills update: a question's `Status` and a recall prompt's schedule. A new recall prompt starts with `Last reviewed: never`, `Confidence` from the session's verdict (else `low`) and `Next review` tomorrow; it is due once `Next review` is today or past. `Subject` links the subject note's heading when one covers it; otherwise leave the line out. Keep the user's original reasoning apart from the corrected one.

- **Concepts** go to the subject note, following the [`topics`](topics/SKILL.md) skill.
- **Mistakes**: `~/Documents/Obsidian/work-learnings/mistakes.md`.
- **Open questions**: `~/Documents/Obsidian/work-learnings/questions.md`.
- **Recall prompts**: `~/Documents/Obsidian/work-learnings/review.md`, one per concept or mistake worth revisiting. The only log `recall-quiz` reschedules.

Entry formats:

```markdown
## YYYY-MM-DD: <short title>
- **Problem:** <what happened, file:line>
- **Original model:** <what the user believed, in their words>
- **Correct model:**
- **Missed signal:** <evidence that could have shown it earlier>
- **Kind:** <slip | syntax/API | terminology | mental model | control flow | state | assumption | environment | decomposition | debugging process>
- **Pattern:** <the first that fits, in this order: repeated (an earlier entry has the same Kind) | conceptual weakness (a wrong model of something they use) | missing domain knowledge (never learned it) | weak process (how they debugged or worked hid it) | isolated (a one-off)>
- **Prevention:** <habit, test or tool>
- **Follow-up:** <exercise, or none>
- **Subject:** [[<subject-note>#<Heading>]]
```

```markdown
## YYYY-MM-DD: <question>
- **Context:**
- **Current hypothesis:**
- **Evidence to check:**
- **Status:** open | answered YYYY-MM-DD: <answer>
```

```markdown
## <topic>
- **Recall prompt:** <a prediction, bug-spotting or comparison question, never a definition>
- **Subject:** [[<subject-note>#<Heading>]]
- **Last reviewed:** YYYY-MM-DD
- **Confidence:** low | medium | high
- **Next review:** YYYY-MM-DD
```
