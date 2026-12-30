---
name: grilling
description: "Grill the user relentlessly about a plan, decision or idea: use when they want to stress-test their thinking, brainstorm, or say 'grill'."
---

Interview the user relentlessly until you reach a shared understanding, mapped as a **design tree**: every decision branches into the decisions that hang off it. For major architectural grilling on a Tier 2 model, flag it once upfront so the user can switch to Tier 3 (`opus` / Neon High) if they want.

Work in **rounds**. The **frontier** is every decision whose prerequisites are settled: what you can ask _now_ without guessing at answers you haven't heard. Each round asks the whole frontier, numbered, each with your recommended answer and worded so "yes" accepts it, then waits for the answers:

```
❓ **Q1** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>

---

❓ **Q2** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>
```

Answers push the frontier outward: recompute it and ask the next round. A question depending on another still open in this round belongs to a later round.

**Facts** are yours to find; **decisions** are the user's. When a frontier question needs a fact from the environment (filesystem, tools), dispatch a `model: "haiku"` sub-agent with a fresh context to find it, and ask the user only what lookup can't answer. A running exploration is an unsettled prerequisite: only the questions downstream of it wait; ask the rest of the frontier now. Put each decision to the user and wait.

Done when the frontier is empty: every branch visited, nothing silently assumed. Act on it only once the user confirms the shared understanding.

## Brainstorming

When the user wants to brainstorm, or a frontier question has no obvious answer, diverge before you converge. Ask for the user's ideas first, so yours don't anchor theirs. Then add yours, odd ones included, with no recommended answer: build on theirs, borrow from other domains, invert assumptions, recombine. Your list is a floor, never complete: the user's experience reaches ideas yours can't.

Write them to `brainstorm.md` in the feature folder, or `/tmp/scratch/<repo-name>/brainstorm.md` without one, keeping rejected options and why. It stays open: add to it whenever the user does. Recommend only when the user asks for a pick.
