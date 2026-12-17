---
name: to-tickets
description: "Break a spec into rolling rounds of tracer-bullet tickets, publish the next round, and update the spec's Order of work."
disable-model-invocation: true
---

Break a spec (or plan, or conversation) into **tickets**: tracer-bullet vertical slices, each declaring the tickets that **block** it. Each run details only the next undetailed **round**, so earlier rounds shape later ones.

Find the tracker and triage label with [`../ISSUE-TRACKER.md`](../ISSUE-TRACKER.md), once per repo: a ticket publishes to the tracker of the repo it changes.

## Rounds

The spec's **Order of work** holds the round map. Round 1 has no blockers; round N is blocked only by earlier rounds. A detailed round lists `- [ ] [Title](link)` (issue URL or local file); a later round lists `- Title`.

## 1. Gather context

Read the spec: the user's path, else `~/Documents/Obsidian/features/<Feature-Name>/spec.md` (ask which feature when several match), and the feature's `STATE.md`. Fetch a passed issue with its comments. Pick the round:

- No round map: **first run**. Draft the whole map as one-liners; detail round 1 only.
- Otherwise the first round of one-liners. If a ticket of the previous round is still open (check the tracker or ticket file; checkboxes lag), warn and continue when the user says so.
- All detailed: report nothing is left.

Done when the round is named and open previous tickets reported.

## 2. Explore the codebase

Unless already done. Word tickets in the domain glossary's vocabulary, respect ADRs in the area, and look for prefactoring: make the change easy, then make the easy change.

## 3. Draft the round

Each slice cuts a narrow, complete path through every layer (schema, API, UI, tests), is demoable or verifiable alone, and comes after any prefactoring.

**Size**: split any draft that fails one of these before showing it:

- One behaviour, statable in one sentence.
- 3–5 acceptance checks, each verifiable by running something.
- A diff reviewable in one sitting: about 200 changed lines or fewer, generated code excluded.
- Completable in one `/drive` session.

**Spikes**: each spike in the spec's "Spikes and open questions" is a ticket in the earliest round, delivering an answer written into `spec.md`, not code; every ticket needing the answer is blocked by it.

**Blocking edges**: give each ticket the tickets that must complete first. Its round is one more than its latest blocker's.

A mechanical change whose blast radius breaks too many call sites to land as one green slice (rename a column, retype a shared symbol): read [`WIDE-REFACTOR.md`](WIDE-REFACTOR.md).

Done when every ticket passes the size rules, every spike is placed, and every ticket has its blockers and round.

## 4. Quiz the user

Present the round as a numbered list (plus the map's one-liners on the first run), each ticket with **Title**, **Round**, **Repo**, **Blocked by** and **What it delivers** (its end-to-end behaviour). Ask whether the granularity is right, each blocker genuinely gates its ticket, and any ticket should merge or split. Iterate until the user approves the round (and the map, on the first run).

## 5. Publish the round

Publish with the matching template in [`TEMPLATES.md`](TEMPLATES.md):

- **Local files**: one file per ticket at `~/Documents/Obsidian/features/<Feature-Name>/tickets/<NN>-<slug>.md`, numbered in dependency order (blockers first) continuing earlier rounds, "Blocked by" listing numbers/titles.
- **Issue tracker**: one issue per ticket in the repo it changes, in dependency order so edges reference real identifiers; a blocker in another repo by full URL. Use native blocking where it exists, else "Blocked by". Make each a sub-issue of a source issue. Apply `ready-for-agent` unless told otherwise or the tracker has no triage labels.

Leave out file paths and code snippets; they go stale. Exception: a prototype snippet that encodes a decision more precisely than prose (state machine, reducer, schema, type shape), trimmed to the decision-rich parts and noted as from a prototype.

Then in `spec.md`, replace this round's one-liners in Order of work with checkbox links (writing the map first on the first run). Leave the spec's other sections, and any parent issue, untouched.

Done when every ticket is published with blockers set and Order of work links each one.
