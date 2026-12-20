---
name: bug-autopsy
description: "Turn a bug you just fixed into a post-mortem: what you believed, what was true, what would have caught it."
disable-model-invocation: true
argument-hint: "<the fixed bug>"
metadata:
  author: KingrogKDR
---

After a fix, the user writes the post-mortem; you assess it. Skip a typo or slip that shows no pattern. Follow [`LEARNING.md`](../LEARNING.md): its rules and logs.

## 1. Write

The user fills in each section before you comment:

- **Bug**: what happened.
- **Original model**: what they believed.
- **Real model**: what was true.
- **Missed signal**: what evidence could have shown it earlier.
- **Root concept**: what was misunderstood.
- **Prevention**: the habit, test or tool that stops a repeat.

Done when every section is filled.

## 2. Assess

Correct only what is wrong. Set its `Kind`, then its `Pattern`, searching `mistakes.md` for earlier entries of the same `Kind`. A repeated pattern's prevention should be a check, not a habit (CLAUDE.md, Guards over prose).

## 3. Record

Append the entry to `mistakes.md` (sections map to its fields; Root concept goes in Correct model), add a recall prompt to `review.md`, and set `Follow-up` to an exercise only when it builds independent capability.

Done when the entry and its recall prompt are written.
