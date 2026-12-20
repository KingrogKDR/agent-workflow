# Design It Twice

Explore alternative interfaces for a chosen deepening candidate with parallel sub-agents (Ousterhout: the first idea is rarely the best).

## 1. Frame the problem space

Write the user a short explanation of the candidate's problem space:

- the constraints any new interface must satisfy;
- its dependencies and their categories ([DEEPENING.md](DEEPENING.md));
- a rough code sketch that makes the constraints concrete, not a proposal.

Also write a **rubric** of 3–6 gradeable criteria (e.g. caller knowledge required, failure-mode clarity, seam testability) and keep it **hidden** from the sub-agents so they design naturally while you grade objectively.

Show the problem framing, then go straight to step 2: the user reads while the sub-agents work.

## 2. Spawn sub-agents

Spawn 3 or more sub-agents in parallel, each with a fresh context and a **radically different** interface to produce. Give each its own technical brief, separate from the user-facing framing: file paths, coupling details, dependency category, what sits behind the seam, plus the [SKILL.md](SKILL.md) and `GLOSSARY.md` vocabulary so names match both languages. Give each a different constraint:

1. "Minimise the interface: 1–3 entry points, maximum leverage per entry point."
2. "Maximise flexibility: support many use cases and extension."
3. "Optimise for the most common caller: make the default case trivial."
4. When cross-seam dependencies exist: "Design around ports & adapters."

Each returns:

1. Interface: types, methods, params, invariants, ordering, error modes.
2. A usage example from a caller.
3. What the implementation hides behind the seam.
4. Dependency strategy and adapters.
5. Trade-offs: where leverage is high, where it's thin.

## 3. Grade, graft, and recommend

Grade every design against the hidden rubric. For high-stakes interfaces where an independent model family is available, optionally run a blind judge sub-agent scoring candidates by label (`A`, `B`, `C`) in parallel while you read them.

Read the spread:
- **Convergence** across radically constrained candidates signals consensus.
- **Wild divergence** signals an under-specified framing — tighten the constraints before picking.

Present the designs one at a time, then compare them in prose by **depth**, **locality**, **seam placement**, and the rubric. Close with an opinionated recommendation: pick one base design and **graft** 1–2 concrete strengths from losing designs by hand (never merge mechanically).
