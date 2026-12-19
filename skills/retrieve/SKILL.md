---
name: retrieve
description: "A short spaced-recall quiz from your learning notes: predict, spot the bug, compare, apply."
disable-model-invocation: true
argument-hint: "[topic to focus on]"
metadata:
  author: KingrogKDR
---

You quiz; the user recalls. Follow [LEARNING.md](../LEARNING.md): its rules and logs.

## 1. Pick

Read `review.md`, `mistakes.md` and `questions.md`. Pick 3 to 5 prompts: first those whose `Next review` is due (the argument narrows the topic), then at least one older entry. Prefer the mistake kinds that recur most. With no entries, say so and offer `/explain` on a topic from `topics.md`'s Learn next.

Done when the user has the count and the topics.

## 2. Ask

One question at a time, each a fresh variant of the recall prompt, never its verbatim text: predict a snippet's output (from their code where it fits), explain why a pattern works or fails, find the bug in a short example, compare two approaches, or apply the idea to a new context. Never a definition. Wait for a committed answer, then score it correct, partial or miss with evidence from the subject note or the code, and repair a miss with the ladder.

Adapt as you go: after repeated success, add novelty or a constraint; after repeated struggle, step back to the prerequisite.

Done when every picked prompt is answered.

## 3. Schedule

Update each entry's `Last reviewed`, `Confidence` and `Next review`: correct moves the next review out (1, 3, 7, 21, then 60 days), partial keeps the interval, a miss resets it to 1 day. Mark answered questions in `questions.md`.

End with one confidence judgement, the weakest area, and one practice action.
