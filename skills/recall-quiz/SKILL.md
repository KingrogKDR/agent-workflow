---
name: recall-quiz
description: "A short spaced-recall quiz from your learning notes: predict, spot the bug, compare, apply."
disable-model-invocation: true
argument-hint: "[topic to focus on]"
metadata:
  author: KingrogKDR
---

You quiz; the user recalls. Follow [`LEARNING.md`](../LEARNING.md): its rules and logs.

## 1. Pick

Read `review.md`, and `mistakes.md` for the `Kind`s that recur most. Pick 3 to 5 recall prompts from `review.md`: first those due (the argument narrows the topic), weighted toward the recurring kinds, plus at least one older entry. With no entries, say so and offer `/explain-back` on a topic from `topics.md`'s Learn next.

Done when the user has the count and the topics.

## 2. Ask

One question at a time, each a fresh variant of its recall prompt, never the stored text: predict a snippet's output, say why a pattern works or fails, find the bug in a short example, compare two approaches, or carry the idea to a new context. Never a definition. Score each answer correct, partial or miss with evidence from the subject note or the code, and repair a miss with the ladder.

Done when every picked prompt is answered.

## 3. Schedule

In `review.md`, update each picked entry's `Last reviewed`, `Confidence` and `Next review`: correct moves the next review out (1, 3, 7, 21, then 60 days), partial keeps the interval, a miss resets it to 1 day. If an answer settles an open question in `questions.md`, mark it answered.

End with one confidence judgement, the weakest area, and one practice action.

Done when every picked entry is rescheduled.
