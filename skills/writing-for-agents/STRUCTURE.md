# Structure

Where material sits, how steps end, and when to split. The rest of the writing reference is in [`SKILL.md`](SKILL.md).

## Two loads

- **Context load**: always-loaded material (an `AGENTS.md` line, a description) spends tokens and attention every turn.
- **Cognitive load**: the human as index of which documents exist. Spend it where human judgement matters; remove it elsewhere.

Material behind a pointer costs only the pointer line; material with no pointer rides entirely on cognitive load.

## Information hierarchy

Content is **steps** (ordered actions) and **reference** (rules, facts consulted on demand), mixed freely. Rank each piece by how immediately the agent needs it:

1. **In-file step**: what the agent does, in order.
2. **In-file reference**: consulted on demand; a flat peer-set is fine.
3. **Disclosed reference**: a separate file (sibling or external) behind a pointer, loaded only when it fires.

**Progressive disclosure** moves material down the ladder to keep the top legible. Test by branch: inline what every branch needs, disclose what only some reach. Undisclosed reference buries steps and makes following them a coin-flip.

**Co-location**: a concept's definition, rules and caveats sit under one heading, so the document reads like documentation written for the agent. Scattering fragments one meaning; duplication repeats it.

**Sprawl**, a document too long even when every line is live, thins attention. Cure: disclose, and split by branch or sequence.

## Completion criteria

Every step ends on a **completion criterion**:

- **Clarity**: a vague bound invites **premature completion**, pulled by the steps still ahead. Sharpen the bound first. Only if it stays fuzzy _and_ you see the rush, hide later steps by splitting the sequence, which works only across a real context boundary (hand-off, subagent), never an inline call.
- **Demand**: "every modified model accounted for" drives **legwork** where "produce a change list" doesn't. It binds reference too ("every rule applied").

The strongest criteria are checkable and exhaustive.

## Splitting

Split only when the cut earns its load:

- **By sequence**: when later steps tempt the agent to rush the current one. Merging sequences does the reverse.
- **By invocation**: see [`SKILL-MECHANICS.md`](SKILL-MECHANICS.md).
