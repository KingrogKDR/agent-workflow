# Ticket templates

One ticket per file or issue, never a combined one. "What to build" is the end-to-end behaviour from the user's perspective, not a layer-by-layer list; for a spike, the question and the answer it writes into the spec; for a refactor step, the change and green invariant.

## Local file

```markdown
# <NN>: <Ticket title>

**Round:** <N>

**Spec:** `/home/kingrog/Documents/Obsidian/features/<Feature-Name>/spec.md`, section <n>

**What to build:** <behaviour>

**Blocked by:** <numbers/titles>, or "None (can start immediately)"

**Status:** ready-for-agent

- [ ] Acceptance check 1 (3–5 in all, each verifiable by running something)
- [ ] Acceptance check 2
```

## Issue

```markdown
## Round

N

## Spec

`/home/kingrog/Documents/Obsidian/features/<Feature-Name>/spec.md`, section n

## Parent

<parent issue reference; omit the section when there is no source issue>

## What to build

<behaviour>

## Acceptance criteria

- [ ] Check 1 (3–5 in all, each verifiable by running something)
- [ ] Check 2

## Blocked by

- <each blocking ticket>, or "None (can start immediately)". Omit the section when blockers are native edges.
```
