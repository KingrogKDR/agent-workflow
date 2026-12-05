# Skill mechanics

What changes when the document is a skill. Everything else is in [`SKILL.md`](SKILL.md).

## Invocation

- **Model-invoked**: keeps a model-facing `description` carrying the trigger branches (pointer rules in `SKILL.md` apply), so the agent and other skills can fire it; the user still can by name. Costs permanent context load. An all-reference model-invoked skill can serve as one home for reference several skills share. Omit `disable-model-invocation`.
- **User-invoked**: set `disable-model-invocation: true`; the `description` becomes a one-line human summary with no trigger list. Zero context load, but only the human can fire it, never another skill.

Choose model-invocation only when the agent or another skill must reach the skill on its own.

Reference shared by two user-invoked skills lives in neither: put it in a plain file outside the skill system that both point at.

## Splitting by invocation

Split off a model-invoked skill only for a distinct leading word that should trigger it on its own (one you actually use in prompts), or when another skill must reach it. Its new description must earn its context load.

## Router skills

When user-invoked skills pile up past memory, add one user-invoked **router skill** naming each and when to reach for it. It can only hint; it cannot fire them.
