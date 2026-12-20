---
name: writing-for-agents
description: Writing documents for agents. Use when creating or editing skills, or modifying AGENTS.md or CLAUDE.md.
---

Reference for any document an agent consumes: a skill, an `AGENTS.md` / `CLAUDE.md`, a doc reached by a pointer. The goal is the same _process_ every run, not the same output. For a skill, also read [`SKILL-MECHANICS.md`](SKILL-MECHANICS.md). When creating a document or changing its structure (adding steps, splitting, moving material between files), also read [`STRUCTURE.md`](STRUCTURE.md).

## Limits

- A skill description: one sentence, at most 25 words.
- A `SKILL.md`: at most 400 words. A target, not a licence to drop detail: overflow moves to a disclosed reference file.

## Shortening

Shortening keeps every rule, step, constraint, path, format and gotcha, and every example, diagram, sample output and anti-pattern list: these are detail, moved to a reference file when the `SKILL.md` overflows, never cut. It cuts only repetition (including restating `CLAUDE.md`), preamble, rationale the agent doesn't need to act, and filler. List the document's rules before and after; every one must survive.

## Context pointers

A **context pointer** names out-of-context material and the condition for reaching it: a skill description, an `AGENTS.md` line naming a doc. Its _wording_ decides when, and how reliably, the agent reaches the target. A must-have target behind a weak pointer is a variance bug: sharpen the wording first; inline the material only if that fails.

A pointer states what the material is and lists its **branches** (distinct cases the document handles). Always-loaded pointers cost every turn, so prune them hardest:

- Front-load the leading word.
- One trigger per branch; collapse synonyms.
- Cut identity the body already carries.

## Leading words

A **leading word** is a pretrained concept (_lesson_, _fog of war_, _tracer bullets_) repeated as a token, never a sentence. It anchors execution in the body and invocation in a pointer, strongest when the same word lives in your prompts, docs and code. Prefer an existing word; a coined one costs definition tokens. Collapse spelled-out triads into one: "fast, deterministic, low-overhead" → _tight_; "a loop you believe in" → _red_.

**Prompt the positive.** A prohibition makes the banned behaviour more available. State the target ("write one-line comments"); keep a prohibition only as a hard guardrail you can't phrase positively, paired with its positive.

## Pruning

- **Single source of truth**: each meaning lives in one place. Duplication costs tokens and maintenance and inflates prominence.
- **Environment as source**: restating `package.json`, config or `--help` is a **cache**. Cache only what lookup can't find: the unwritten convention, the reason behind a choice, the gotcha.
- **Relevance**: cut exposition and stale lines before they settle into **sediment**.
- **No-ops**: delete any sentence that doesn't change behaviour versus the model's default; settle disputes by running the document. Delete the whole sentence, not words. A leading word too weak to beat the default (_thorough_) needs a stronger word (_relentless_).
- **Enforce, then ablate**: before adding or keeping prose for a rule, encode it in code, types, lint, or a hook. When pruning contested prose, run a blinded ablation (with vs without the line on a real task) and drop it if behaviour does not move.
