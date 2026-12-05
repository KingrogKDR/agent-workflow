---
name: to-tickets
description: "Break a spec into rolling rounds of tracer-bullet tickets: each run details the next round, publishes it to the tracker, and updates the spec's Order of work."
disable-model-invocation: true
---

# To Tickets

Break a spec (or plan, or conversation) into **tickets**: tracer-bullet vertical slices, each declaring the tickets that **block** it. The tickets are planned in **rounds**, and each run details only the next undetailed round, so later rounds are shaped by what the earlier ones taught.

Find the issue tracker and its triage label with [`../ISSUE-TRACKER.md`](../ISSUE-TRACKER.md). A ticket publishes to the tracker of the repo it changes, so a multi-repo feature resolves the tracker once per repo.

## Rounds

The spec's **Order of work** section holds the round map:

- Round 1 is the tickets with no blockers; round 2 is the tickets blocked only by round 1; round N is the tickets blocked only by earlier rounds.
- A **detailed** round lists each ticket as a checkbox linking to it (issue URL, or the local file): `- [ ] [Title](link)`.
- A later round lists one-line titles only: `- Title`.

## Process

### 1. Gather context

Read the spec: the path the user passed, else `~/Documents/Obsidian/features/<Feature-Name>/spec.md` (ask which feature when several match). Read the feature's `STATE.md` and treat its decisions as agreed spec. When the user passes an issue number or URL, fetch it with its comments.

Then find this run's round in Order of work:

- No round map yet: this is the **first run**. Draft the whole round map as one-liners, and detail round 1 only.
- Otherwise the round to detail is the first round that lists one-line titles only. Warn the user if any ticket of the previous round is still open (check the tracker or the ticket file, since the spec's checkboxes can lag), and continue when they say so.
- Every round detailed: report that nothing is left to plan.

Done when you have named the round to detail and reported the open tickets of the previous round, if any.

### 2. Explore the codebase (optional)

If you have not already explored the codebase, do so to understand the current state of the code. Ticket titles and descriptions should use the project's domain glossary vocabulary, and respect ADRs in the area you're touching.

Look for opportunities to prefactor the code to make the implementation easier. "Make the change easy, then make the easy change."

### 3. Draft the round

Break the work into **tracer bullet** tickets.

<vertical-slice-rules>

- Each slice cuts a narrow but COMPLETE path through every layer (schema, API, UI, tests): vertical, NOT a horizontal slice of one layer
- A completed slice is demoable or verifiable on its own
- Any prefactoring should be done first

</vertical-slice-rules>

**Ticket size**: each ticket meets all four, and a draft that fails any is split before you show it to the user.

- One behaviour, statable in a single sentence.
- 3–5 acceptance checks, each verifiable by running something.
- A diff reviewable in one sitting: about 200 changed lines or fewer, generated code excluded.
- Completable in one `/drive` session.

**Spikes first**: each spike in the spec's "Spikes and open questions" becomes a ticket in the earliest round. Its deliverable is an answer written back into `spec.md`, not code, and every ticket that depends on the answer is blocked by it.

Give each ticket its **blocking edges**: the other tickets that must complete before it can start. A ticket with no blockers can start immediately. A ticket's round is one more than the latest round among its blockers.

**Wide refactors are the exception to vertical slicing.** A **wide refactor** is one mechanical change (rename a column, retype a shared symbol) whose **blast radius** fans across the whole codebase, so a single edit breaks thousands of call sites at once and no vertical slice can land green. Don't force it into a tracer bullet; sequence it as **expand–contract**. First expand: add the new form beside the old so nothing breaks. Then migrate the call sites over in batches sized by blast radius (per package, per directory), each batch its own ticket blocked by the expand, keeping CI green batch to batch because the old form still exists. Finally contract: delete the old form once no caller remains, in a ticket blocked by every migrate batch. When even the batches can't stay green alone, keep the sequence but let them share an integration branch that all block a final integrate-and-verify ticket; green is promised only there.

Done when every ticket of the round passes the size rules, every spike is placed, and every ticket has its blockers and its round.

### 4. Quiz the user

Present the proposed round as a numbered list (on the first run, the round map's one-liners after it). For each ticket, show:

- **Title**: short descriptive name
- **Round** and **Repo**
- **Blocked by**: which other tickets (if any) must complete first
- **What it delivers**: the end-to-end behaviour this ticket makes work

Ask the user:

- Does the granularity feel right? (too coarse / too fine)
- Are the blocking edges correct: does each ticket only depend on tickets that genuinely gate it?
- Should any tickets be merged or split further?

Iterate until the user approves the round (and, on the first run, the round map).

### 5. Publish the round

Publish the approved tickets. **How** depends on the tracker `ISSUE-TRACKER.md` picked; the tickets are the same either way, only the shape of the blocking edges changes:

- **Local files** → write one file per ticket under `~/Documents/Obsidian/features/<Feature-Name>/tickets/<NN>-<slug>.md`, numbered from `01` in dependency order (blockers first), continuing the numbering of earlier rounds. Each file's "Blocked by" lists the numbers/titles it depends on. Use the per-ticket file template below: one ticket per file, never a single combined file.
- **A real issue tracker (GitHub, Linear, …)** → publish one issue per ticket, in the repo it changes, in dependency order (blockers first) so each ticket's blocking edges can reference real identifiers; a blocker in another repo is referenced by its full URL. Use the platform's native blocking relationship where it has one; otherwise set each ticket's "Blocked by" to the blocking issues. If the source was an existing issue, make each ticket its sub-issue. Apply the `ready-for-agent` triage label unless instructed otherwise; the tickets are agent-grabbable by construction.

Then update Order of work in `spec.md`: replace this round's one-liners with checkbox links to the published tickets (on the first run, write the round map first). Leave the spec's other sections untouched, and any parent issue open and unmodified.

Work the **frontier**: any ticket whose blockers are all done. For a purely linear chain that means top to bottom.

Done when every ticket of the round is published with its blockers set, and Order of work links each one.

<local-ticket-template>

# <NN>: <Ticket title>

**Round:** <N>

**Spec:** `~/Documents/Obsidian/features/<Feature-Name>/spec.md`, section <n>

**What to build:** the end-to-end behaviour this ticket makes work, from the user's perspective, not a layer-by-layer implementation list. For a spike: the question, and the answer it writes back into the spec.

**Blocked by:** the numbers/titles of the tickets that gate this one, or "None (can start immediately)".

**Status:** ready-for-agent

- [ ] Acceptance check 1 (3–5 in all, each verifiable by running something)
- [ ] Acceptance check 2

</local-ticket-template>

<issue-template>

## Round

N

## Spec

`~/Documents/Obsidian/features/<Feature-Name>/spec.md`, section n

## Parent

A reference to the parent issue on the tracker (if the source was an existing issue, otherwise omit this section).

## What to build

The end-to-end behaviour this ticket makes work, from the user's perspective, not layer-by-layer implementation. For a spike: the question, and the answer it writes back into the spec.

## Acceptance criteria

- [ ] Check 1 (3–5 in all, each verifiable by running something)
- [ ] Check 2

## Blocked by

- A reference to each blocking ticket, or "None (can start immediately)". Omit this section when blockers were set as native edges.

</issue-template>

In either form, avoid specific file paths or code snippets: they go stale fast. Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it and note briefly that it came from a prototype. Trim to the decision-rich parts, not a working demo, just the important bits.
