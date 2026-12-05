---
name: improve-codebase-architecture
description: Scan a codebase for deepening opportunities, present them as a visual HTML report, then grill through whichever one you pick.
disable-model-invocation: true
---

Surface architectural friction and propose **deepening opportunities**: refactors that turn shallow modules into deep ones, for testability and AI-navigability.

Call the Skill tool with "codebase-design" first and use its vocabulary exactly in every suggestion. Name domain concepts in the language of `GLOSSARY.md` ("the Order intake module", not "the FooBarHandler" or "the Order service"); it names good seams. ADRs in `docs/adr/` record decisions to respect, not re-litigate.

## 1. Explore

**Scope before you scan (YAGNI)**: deepening pays off through future changes, so weight recently changed code.

- The user named a direction (module, subsystem, pain point): take it.
- Otherwise walk back a good stretch of `git log --oneline` and let the hot spots, the files and areas that keep coming up, pull attention first. Scattered changes with no hot spot: widen the net.

Read `GLOSSARY.md` and the ADRs in the area, then spawn a sub-agent with a fresh context to walk the code organically, noting friction:

- Understanding one concept means bouncing between many small modules.
- **Shallow** modules: interface nearly as complex as the implementation.
- Pure functions extracted for testability while the bugs hide in how they're called (no **locality**).
- Tightly coupled modules leaking across their seams.
- Code untested, or hard to test through its current interface.

Apply the **deletion test** to every suspect: deletion that concentrates complexity is the signal.

## 2. Report the candidates

Build the report from [HTML-REPORT.md](HTML-REPORT.md) at `/tmp/scratch/<repo-name>/architecture-review-<timestamp>.html`, a fresh file each run. Open it (`xdg-open <path>`) and give the user its absolute path.

Surface a candidate that contradicts an ADR only when the friction warrants reopening the ADR, and mark it in its card ("contradicts ADR-0007, but worth reopening because…").

Stop at candidates; interfaces come in step 3. Ask: "Which of these would you like to explore?"

## 3. Grilling loop

Once the user picks, call the Skill tool for "grilling" and "domain-modeling", and walk the decision tree: constraints, dependencies, the deepened module's shape, what sits behind the seam, which tests survive. Hold every decision to `CLAUDE.md`'s **Valid states only**. As decisions crystallise:

- A deepened module named after a concept missing from `GLOSSARY.md`, or a term sharpened: update `GLOSSARY.md` there and then.
- The user rejects the candidate for a reason a future explorer would need to avoid re-suggesting it: offer "Want me to record this as an ADR so future architecture reviews don't re-suggest it?" Skip ephemeral ("not worth it right now") and self-evident reasons.
- Alternative interfaces wanted: follow [`../codebase-design/DESIGN-IT-TWICE.md`](../codebase-design/DESIGN-IT-TWICE.md).
