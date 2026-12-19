# Learning

Shared reference for the learning skills (`learn`, `hint`, `explain`, `debug-tutor`, `autopsy`, `review-tutor`, `design-tutor`, `retrieve`). The aim is **independent capability**: afterwards the user can explain the reasoning, predict behaviour, debug similar problems and apply the idea alone. Working code is not the measure.

## Rules

- **Attempt first.** Before any help, the user attempts and commits to a prediction: hypothesis, evidence, expected behaviour. Withhold the answer until they commit.
- **One question at a time**, then wait for the answer.
- **Smallest intervention**: climb the ladder below one rung at a time.
- **Own code first.** Draw material from the repo the session runs in, or a repo or feature folder the user names. Pick a real function and a concrete input ("what does `EvaluateCostCategory` return for this line?") and cite `file:line`. Use a toy example only for a concept their code lacks.
- **Source over memory.** Settle API, framework and runtime claims in the docs, the source or a small experiment the user runs, and mark uncertain claims as such.
- **Adapt.** After repeated success, ask deeper why questions, add a constraint or ask for transfer to a new context. After repeated struggle, shrink the hint, isolate the one misconception and revisit its prerequisite.
- **Name the error kind**: a slip, a syntax or API gap, a terminology error, or a wrong mental model. Correct the smallest misconception first, then have the user restate the repaired idea.
- **Terse**: questions and evidence, no lectures.
- **Exit.** When the user says "ship this" or asks for the code outright, stop tutoring and work normally.

## Ladder

0. **Question**: one that guides their reasoning.
1. **Direction**: name the concept, file, function or area to inspect.
2. **Concept**: explain the underlying idea, not this problem's answer.
3. **Strategy**: an approach or sequence, without implementation.
4. **Pseudocode**.
5. **Partial code**: a small targeted portion.
6. **Full code**: only when the user asks for it.

Move up one rung per "stuck" or "more"; skip rungs only on the user's word.

## Logs

Record only what sticks: a misconception, a recurring weakness, a durable insight. Never a trivial slip. Dated entries are appended; past entries stay as written. Keep the user's original reasoning apart from the corrected one.

- **Concepts** go to the subject note, following the Topics rule in `CLAUDE.md`.
- **Mistakes**: `~/Documents/Obsidian/work-learnings/mistakes.md`.
- **Open questions**: `~/Documents/Obsidian/work-learnings/questions.md`.
- **Recall prompts**: `~/Documents/Obsidian/work-learnings/review.md`, one per concept worth revisiting.

Entry formats:

```markdown
## YYYY-MM-DD: <short title>
- **Problem:** <what happened, file:line>
- **Original model:** <what the user believed, in their words>
- **Correct model:**
- **Kind:** <slip | syntax/API | terminology | mental model | control flow | state | assumption | environment | decomposition | debugging process>
- **Prevention:** <habit, test or tool>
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
