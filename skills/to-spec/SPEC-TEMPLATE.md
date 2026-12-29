# Spec template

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
