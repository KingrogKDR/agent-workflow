---
name: clean-prose
description: "Scrub AI writing tells and filler from prose while preserving meaning and tone."
disable-model-invocation: true
---

Edit the target text to remove AI patterns while preserving meaning and intended tone.

1. Cut trailing `-ing` clauses that add no fact ("highlighting...", "ensuring...").
2. Remove vague attributions ("experts believe"): name the source or delete.
3. Replace AI vocabulary (`additionally`, `crucial`, `delve`, `enhance`, `foster`, `landscape`, `pivotal`, `showcase`, `testament`, `underscore`, `vibrant`) and bloated verbs (`utilize`/`leverage` → `use`; `serves as`/`stands as`/`boasts`/`features` → `is`/`has`).
4. Replace "not just X, but Y" with the direct point; do not force ideas into threes.
5. Use one name per thing and repeat it. Avoid "from X to Y" unless X and Y sit on a real scale.
6. Replace em dashes, en dashes, and parenthetical workarounds with periods or commas. Use a colon only before a list or example, never as a mid-sentence connector.
7. Avoid bolding every proper noun or writing bold labels that restate the line ("**Performance:** Performance improved...").
8. Use sentence-case headings, straight quotes, and no decorative emojis.
9. Cut chatbot openers/closers, filler ("in order to" → "to"; delete "it is important to note that"), and generic conclusions; keep at most one hedge ("may").
10. Replace abstract metaphor nouns (`substrate`, `wedge`, `vector`, `nexus`, `primitive`, `harness`, `surface`, `scaffolding`, `paradigm`, `ratchet`, `north star`, `flywheel`) with the concrete word.
11. Say what it does, not how it feels: name the mechanism or number. Cut any sentence that could appear unchanged in another project's docs.
12. Keep one idea per sentence, active voice, whole sentences with articles and verbs, and literal phrasing over metaphor or personified code.
