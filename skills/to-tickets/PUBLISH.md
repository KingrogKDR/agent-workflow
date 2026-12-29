# Publish the round

Step 5 of [`SKILL.md`](SKILL.md).

Publish with the matching template in [`TEMPLATES.md`](TEMPLATES.md):

- **Local files**: one file per ticket at `/home/kingrog/Documents/Obsidian/features/<Feature-Name>/tickets/<NN>-<slug>.md`, numbered in dependency order (blockers first) continuing earlier rounds, "Blocked by" listing numbers/titles.
- **Issue tracker**: one issue per ticket in the repo it changes, in dependency order so edges reference real identifiers; a blocker in another repo by full URL. Use native blocking where it exists, else "Blocked by". Make each a sub-issue of a source issue. Apply `ready-for-agent` unless told otherwise or the tracker has no triage labels.

Leave out file paths and code snippets; they go stale. Exception: a prototype snippet that encodes a decision more precisely than prose (state machine, reducer, schema, type shape), trimmed to the decision-rich parts and noted as from a prototype.

Then in `spec.md`, replace this round's one-liners in Order of work with checkbox links (writing the map first on the first run). Leave the spec's other sections, and any parent issue, untouched.

Done when every ticket is published with blockers set and Order of work links each one.
