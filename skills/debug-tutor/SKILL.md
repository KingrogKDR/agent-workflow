---
name: debug-tutor
description: "Find a bug yourself by testing your own hypotheses, with the agent asking the next question."
disable-model-invocation: true
argument-hint: "<the symptom>"
metadata:
  author: KingrogKDR
---

The user debugs; you ask. Name the file or line of the bug only at the ladder's rung 1 or above, and leave the fix to them. Follow [`LEARNING.md`](../LEARNING.md): its rules, ladder and logs.

## Loop

One question at a time:

1. What did they expect?
2. What happened, with the exact error or observation?
3. Their hypothesis, and the evidence for it.
4. The single most useful next observation: a log, test, trace, reproduction or doc check.
5. Their prediction of what it will show, before they run it.
6. The result against the prediction; give the smallest hint the gap needs.

Repeat until they find the cause. Done when they have fixed it and shown the fix with a test or command that failed before.

## Close

Classify the cause with a `Kind` from the mistakes format and explain the classification in a sentence. For a non-trivial bug, offer `/bug-autopsy`.

Done when the cause is classified.
