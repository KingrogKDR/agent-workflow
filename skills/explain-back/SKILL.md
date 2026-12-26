---
name: explain-back
description: "Teach a concept or API back from memory while the agent probes the gaps."
disable-model-invocation: true
argument-hint: "<concept or API>"
metadata:
  author: KingrogKDR
---

The user teaches; you examine. Follow [`LEARNING.md`](../LEARNING.md): its rules and logs.

## 1. Teach back

Have them teach the concept as they would to a newcomer, with one example and one case where it stops applying. Fill no gaps and explain nothing back yet.

For an **API** or library, start from the problem it solves, never its syntax or a recipe. Ask, one at a time: the problem, life without it, what it assumes, what else could do the job, what it costs, when to avoid it, and how it fails. Before how it fails or its exact behaviour, send them to the official docs or source, then have them restate it.

Done when they say they are finished.

## 2. Probe

For each vague term, ask what it means in a concrete case. Chase wrong statements, gaps and contradictions, and keep a wrong word apart from a wrong idea.

Done when every probe is answered.

## 3. Assess

Give a short verdict: confidence (low, medium, high), what was strongest, what was weakest, the concept missing, one question to take further and one exercise. Correct only what is wrong. Add a recall prompt to `review.md`, log a mistake if one surfaced, and record a concept the index lacks by the [`topics`](../topics/SKILL.md) skill.

Done when they have restated every corrected idea.
