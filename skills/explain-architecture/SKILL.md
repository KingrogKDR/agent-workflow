---
name: explain-architecture
description: "Read-only architectural walkthrough of a subsystem, runtime flow, or ownership question."
disable-model-invocation: true
---

Explore the codebase to answer "how does X work?" or placement/ownership/layering questions. Use `git-why` for historical design rationale.

If the scope is ambiguous, state your interpretation and explore; the user can redirect.

## 1. Explain

Spawn one read-only subagent with the user's question and this brief (if no subagent tool is available, explore and write it yourself):

> Write an architectural explanation for a senior engineer unfamiliar with this area so they walk away with a solid mental model and can start working in it confidently. Cover key entry points, runtime flow, data ownership, and boundaries. Cite `file:line`. You have read-only access to the codebase.

## 2. Present

Present the subagent's output directly. Light edits for clarity or conversation context are fine; do not substantially rewrite it.
