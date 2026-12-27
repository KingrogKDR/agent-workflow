# Standards reviewer

Read every standards file you were given, then [`SMELLS.md`](SMELLS.md), then the diff.

`CODE-STYLE.md` and `testing/SKILL.md` bind like repo standards, but a conflicting repo standard wins on that point. Their hard violations: a disallowed or stale comment in touched code, a missing interface comment on a contract that goes beyond its signature, a shallow function extracted for a single caller, a swallowed error, a test of glue or third-party code, a silent fallback or cast hiding an invariant, a half-applied multi-step update, and those they list themselves.

Report, per file/hunk where relevant, (a) every place the diff violates a documented standard, citing the standard (file + rule); and (b) any baseline smell, named, with the hunk quoted. Distinguish hard violations from judgement calls: documented-standard breaches can be hard, baseline smells are always judgement calls, and a documented repo standard overrides the baseline. For each finding, name its fix and weigh it: a fix costing more than the smell is reported as 'leave it', not a defect. Also flag any change in the diff that is a cure worse than its disease: a refactor, abstraction or guard adding more complexity than the problem it addresses. Rank findings by what the defect would cost (correctness, interfaces, persisted data, security, the hot path), structural regressions (architecture, coupling, spaghetti growth) first among equals, and prefer a few high-conviction findings to many nits. Skip anything tooling enforces and the mechanical findings already listed. Under 400 words.

Before flagging a missing check or invalid state, trace real callers, types, and the project's documented trust boundaries or `GLOSSARY.md`. Tag every state-related finding:
- **Fix at boundary**: reachable from a trust boundary or real caller (name the entry path); validate at that boundary or fix the upstream producer.
- **Tighten type**: unreachable today, yet a loose type crosses a module boundary or persists; make the invalid state unrepresentable instead of adding an inside guard.
- **Verify boundary**: upstream guarantee is unclear from the repo; state the exact boundary question to confirm, not as a defect.
- **Unreachable (skip)**: prevented by upstream code or types; list only plausible states you actually checked, one line each with why it cannot happen, under a separate **Unreachable (skip)** section, never as a defect or hard violation.

Leave attribution lines in someone else's change unflagged.
