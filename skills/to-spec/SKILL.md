---
name: to-spec
description: "Turn the current conversation into a spec in the feature's Obsidian folder: no interview, just synthesis of what you've already discussed."
disable-model-invocation: true
---

This skill takes the current conversation context and codebase understanding and produces a spec, synthesizing what you already know without interviewing the user.

The spec is a single file, `~/Documents/Obsidian/features/<Feature-Name>/spec.md`, in the feature folder defined by the global "Feature state" rules. It goes nowhere else: no issue on a tracker, no label.

## Process

1. Explore the repo or repos the feature touches, if you haven't already. A spec may span several repos: name each in the spec, and use the domain glossary vocabulary of every repo it names throughout. Respect any ADRs in the area you're touching.

2. Sketch out the seams at which you're going to test the feature. Existing seams should be preferred to new ones. Use the highest seam possible. If new seams are needed, propose them at the highest point you can. The fewer seams across the codebase, the better - the ideal number is one.

Check with the user that these seams match their expectations, and in the same message propose the `<Feature-Name>` for confirmation. Done when the user has confirmed both.

3. Write the spec with the template below. Create the feature folder when you write the file. Done when every acceptance check names what to run and the result that passes, and Order of work holds its placeholder.

4. Revising an existing spec: edit `spec.md` in place and bump its version line with the new version, the date, what changed and what it supersedes. Done when the version line describes the edit.

<spec-template>

# Spec: <Feature name>

Version 1.0, <date>. <What it supersedes, or "First version.">

Repos: <repo> (`GLOSSARY.md`), <repo> (`GLOSSARY.md`). Terms in **bold** are defined in those glossaries.

## 1. Goal

The problem and what the feature delivers, from the user's perspective.

### Out of scope

What this version leaves out, each item with its reason or where it goes later.

## 2. <Domain section>

Free-form sections, as many as the feature needs, named for its domain: metrics, behaviour, what the user sees, provider or API data, storage, calculation rules, access the user must grant. Tables suit lookups across several providers or cases. Each decision is stated once, in the section that owns it.

Do NOT include specific file paths or code snippets. They may end up being outdated very quickly.

Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it within the relevant decision and note briefly that it came from a prototype. Trim to the decision-rich parts, not a working demo, just the important bits.

## N. Acceptance checks

Concrete and runnable: each names what is run, on what data, and the result that passes (for example "within 1 point of the provider's own report").

## N+1. Spikes and open questions

Spikes: numbered questions that an investigation answers, each stating what to check and where. `/to-tickets` turns each into a ticket whose deliverable is the answer, written back here.

Open questions: decisions only the user can make, each with your recommendation.

## N+2. Order of work

Not yet broken into tickets. `/to-tickets` fills this section with the round map.

</spec-template>
