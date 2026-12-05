---
name: domain-modeling
description: "Build and sharpen a project's domain model: use when discussing codebase terminology, writing or editing a GLOSSARY.md, or recording or editing an ADR."
---

Build and sharpen the domain model as you design: challenge terms, invent edge-case scenarios, and write terms and decisions down the moment they crystallise. This is for changing the model; reading `GLOSSARY.md` for vocabulary needs no skill.

## Where the files live

- `GLOSSARY-MAP.md` at the root: several contexts. Read it to find each context's `GLOSSARY.md` and `docs/adr/` (context-specific decisions); the root `docs/adr/` holds system-wide ones. Infer which context the topic belongs to; ask when unclear.
- Otherwise one context: root `GLOSSARY.md` and `docs/adr/`.

Single context:

```
/
├── GLOSSARY.md
├── docs/
│   └── adr/
│       ├── 0001-event-sourced-orders.md
│       └── 0002-postgres-for-write-model.md
└── src/
```

Several contexts:

```
/
├── GLOSSARY-MAP.md
├── docs/
│   └── adr/                          ← system-wide decisions
├── src/
│   ├── ordering/
│   │   ├── GLOSSARY.md
│   │   └── docs/adr/                 ← context-specific decisions
│   └── billing/
│       ├── GLOSSARY.md
│       └── docs/adr/
```

Create files lazily: the root `GLOSSARY.md` with the first resolved term, `docs/adr/` with the first ADR.

## During the session

- **Challenge against the glossary**: when the user's term conflicts with `GLOSSARY.md`, call it out at once and ask which meaning holds: "Your glossary defines 'cancellation' as X, but you seem to mean Y. Which is it?"
- **Sharpen fuzzy language**: for a vague or overloaded term ("account": Customer or User?), propose a precise canonical one.
- **Probe with scenarios**: stress-test domain relationships with invented edge cases that force the user to be precise about where one concept ends and another begins.
- **Cross-reference the code**: when the user states how something works, check the code agrees and surface any contradiction: "Your code cancels entire Orders, but you just said partial cancellation is possible. Which is right?"
- **Update `GLOSSARY.md` inline**: record each term the moment it resolves, in [GLOSSARY-FORMAT.md](GLOSSARY-FORMAT.md). The glossary holds domain terms only: no implementation details, spec, scratch notes or implementation decisions.
- **Offer ADRs sparingly**: only for a decision that is hard to reverse, surprising without context ("why did they do it this way?") and the result of a real trade-off between genuine alternatives. All three, or no ADR: an easy-to-reverse decision just gets reversed, an unsurprising one makes nobody wonder why, and with no real alternative there is nothing to record beyond "we did the obvious thing". Write it per [ADR-FORMAT.md](ADR-FORMAT.md).
