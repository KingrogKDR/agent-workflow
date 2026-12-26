# Ticket rules

Step 3 of [`SKILL.md`](SKILL.md).

**Size**: split any draft that fails one of these before showing it:

- One behaviour, statable in one sentence.
- 3–5 acceptance checks, each verifiable by running something.
- A diff reviewable in one sitting: about 200 changed lines or fewer, generated code excluded.
- Completable in one `/drive` session.

**Spikes**: each spike in the spec's "Spikes and open questions" is a ticket in the earliest round, delivering an answer written into `spec.md`, not code; every ticket needing the answer is blocked by it.

**Blocking edges**: give each ticket the tickets that must complete first. Its round is one more than its latest blocker's.
