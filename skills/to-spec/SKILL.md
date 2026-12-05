---
name: to-spec
description: "Synthesize the current conversation into the feature's spec.md, without interviewing the user."
disable-model-invocation: true
---

Synthesize the conversation and your codebase understanding into the feature's `spec.md` (see CLAUDE.md's **Feature state**), without interviewing the user.

## 1. Explore

Unless already done, explore every repo the feature touches. Name each in the spec, use every named repo's glossary vocabulary throughout, and respect ADRs in the area.

## 2. Seams

Sketch the seams the feature will be tested at: prefer existing seams, use the highest one possible, propose any new one at the highest point you can, and aim for as few as possible, ideally one. In one message, check the seams with the user and propose the `<Feature-Name>`.

Done when the user has confirmed both.

## 3. Write

Write `~/Documents/Obsidian/features/<Feature-Name>/spec.md` from the template, creating the feature folder with it.

Done when every acceptance check names what to run and the result that passes, and Order of work holds its placeholder.

## Revising

Edit `spec.md` in place and bump its version line: new version, date, what changed, what it supersedes. Done when the version line describes the edit.

## Template

```markdown
# Spec: <Feature name>

Version 1.0, <date>. <What it supersedes, or "First version.">

Repos: <repo> (`GLOSSARY.md`), <repo> (`GLOSSARY.md`). Terms in **bold** are defined in those glossaries.

## 1. Goal

<The problem and what the feature delivers, from the user's perspective.>

### Out of scope

<Each item left out, with its reason or where it goes later.>

## 2. <Domain section>

<As many sections as the feature needs, named for its domain: metrics, behaviour, what the user sees, provider or API data, storage, calculation rules, access the user must grant. Tables suit lookups across providers or cases. Each decision is stated once, in the section that owns it.>

## N. Acceptance checks

<Each names what is run, on what data, and the result that passes ("within 1 point of the provider's own report").>

## N+1. Spikes and open questions

<Spikes: numbered questions an investigation answers, each stating what to check and where; `/to-tickets` turns each into a ticket whose answer is written back here.>

<Open questions: decisions only the user can make, each with your recommendation.>

## N+2. Order of work

Not yet broken into tickets. `/to-tickets` fills this section with the round map.
```

Leave out file paths and code snippets; they go stale. Exception: a prototype snippet that encodes a decision more precisely than prose (state machine, reducer, schema, type shape), trimmed to the decision-rich parts, inlined in its decision and noted as from a prototype.
