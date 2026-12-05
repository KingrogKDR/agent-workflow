# ADR format

Number sequentially, `0001-slug.md`, `0002-slug.md`: scan `docs/adr/` for the highest number and add one.

```md
# {Short title of the decision}

{1-3 sentences: the context, what we decided, and why.}
```

One paragraph is enough: the value is recording _that_ a decision was made and _why_. Add a section only when it earns its place:

- **Status** frontmatter (`proposed | accepted | deprecated | superseded by ADR-NNNN`), when decisions get revisited.
- **Considered Options**, when the rejected alternatives are worth remembering.
- **Consequences**, when non-obvious downstream effects need calling out.

## What qualifies

Decisions meeting all three criteria in [SKILL.md](SKILL.md) usually fall into:

- **Architectural shape**: "We're using a monorepo." "The write model is event-sourced, the read model is projected into Postgres."
- **Integration patterns between contexts**: "Ordering and Billing communicate via domain events, not synchronous HTTP."
- **Technology choices with lock-in**: database, message bus, auth provider, deployment target; only what would take a quarter to swap, not every library.
- **Boundary and scope decisions**: "Customer data is owned by the Customer context; others reference it by ID only." The explicit no's count as much as the yes's.
- **Deliberate deviations from the obvious path**: "Manual SQL instead of an ORM because X": anything a reasonable reader would assume the opposite of, so the next engineer doesn't "fix" it.
- **Constraints invisible in the code**: compliance ruling out AWS; a 200ms response bound from a partner API contract.
- **Non-obvious rejected alternatives**: REST chosen over GraphQL for subtle reasons, so nobody re-suggests GraphQL in six months.
