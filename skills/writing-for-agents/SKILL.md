---
name: writing-for-agents
description: Writing documents for agents. Use when creating or editing skills, or modifying AGENTS.md or CLAUDE.md.
---

Reference for any document an agent consumes: a skill, an `AGENTS.md` / `CLAUDE.md`, a doc reached by a pointer. The goal is the same _process_ every run, not the same output. For a skill, also read [`SKILL-MECHANICS.md`](SKILL-MECHANICS.md). When creating a document or changing its structure (adding steps, splitting, moving material between files), also read [`STRUCTURE.md`](STRUCTURE.md).

## Limits

- A skill description: one sentence, at most 25 words.
- A `SKILL.md`: at most 400 words. A target, not a licence to drop detail: overflow moves to a disclosed reference file.

## Shortening

Before shortening a document, read [`SHORTENING.md`](SHORTENING.md).

## Context pointers

A **context pointer** names out-of-context material and the condition for reaching it: a skill description, an `AGENTS.md` line naming a doc. Its _wording_ decides when, and how reliably, the agent reaches the target. A must-have target behind a weak pointer is a variance bug: sharpen the wording first; inline the material only if that fails.

A pointer states what the material is and lists its **branches** (distinct cases the document handles). Always-loaded pointers cost every turn, so prune them hardest:

- Front-load the leading word.
- One trigger per branch; collapse synonyms.
- Cut identity the body already carries.

## Leading words

When choosing the terms a document repeats, or phrasing a prohibition, read [`LEADING-WORDS.md`](LEADING-WORDS.md).

## Pruning

- **Single source of truth**: each meaning lives in one place. Duplication costs tokens and maintenance and inflates prominence.
- **Environment as source**: restating `package.json`, config or `--help` is a **cache**. Cache only what lookup can't find: the unwritten convention, the reason behind a choice, the gotcha.
- **Relevance**: cut exposition and stale lines before they settle into **sediment**.
- **No-ops**: delete any sentence that doesn't change behaviour versus the model's default; settle disputes by running the document. Delete the whole sentence, not words. A leading word too weak to beat the default (_thorough_) needs a stronger word (_relentless_).
- **Enforce, then ablate**: before adding or keeping prose for a rule, encode it in code, types, lint or a setting (blocking hooks only for secrets, personal data and irreversible loss); `scripts/lint_prose.py` enforces the limits above. For a contested rule, add a case to `evals/cases.py`, run `evals/ablate.py`, and drop the text if behaviour does not move.
