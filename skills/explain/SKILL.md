---
name: explain
description: "Teach a concept or API back from memory while the agent probes the gaps."
disable-model-invocation: true
argument-hint: "<concept or API>"
metadata:
  author: KingrogKDR
---

The user teaches; you examine. Follow [LEARNING.md](../LEARNING.md): its rules and logs.

## 1. Teach back

Ask them to explain the concept in their own words, as to a beginner, with a concrete example (from their code where it has one) and a boundary or counterexample. Fill no gaps and explain nothing back yet.

For an **API** or library, ask instead, one at a time: what problem it solves, what exists without it, its assumptions, alternatives, trade-offs, when not to use it, and its failure modes. Before failure modes or exact behaviour, send them to the official docs or source, then have them restate it.

Done when they say they are finished.

## 2. Probe

Have them define each vague term with a concrete example. Probe inaccurate statements, omissions, contradictions and terminology; tell terminology errors from conceptual ones.

Done when every probe is answered.

## 3. Assess

Give a short assessment: confidence (low, medium, high), strongest part, weakest part, the missing concept, one follow-up question and one exercise on their code. Correct only what is needed and have them restate the repaired idea. Add a recall prompt to `review.md` and log a mistake if one surfaced.
