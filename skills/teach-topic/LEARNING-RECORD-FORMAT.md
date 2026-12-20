# Learning record format

The teaching equivalent of ADRs: non-obvious lessons, key insights and stated prior knowledge that steer future sessions and set the zone of proximal development.

At `learning-records/NNNN-<dash-case-name>.md`, numbered one above the highest existing record. Create the directory with the first record.

```md
# {Short title of what was learned or established}

{1-3 sentences: what was learned (or what prior knowledge was established), and why it changes what to teach next.}
```

A single paragraph is a complete record. Add these only when they earn it:

- **Status** frontmatter (`active | superseded by LR-NNNN`).
- **Evidence**: how the user demonstrated it (a question answered, an exercise completed, experience cited), when the claim may be revisited.
- **Implications**: what it unlocks or rules out, when non-obvious.

## When to write one

1. **Demonstrated understanding** of something non-trivial: evidence the user can use it correctly. This sets a new floor.
2. **Disclosed prior knowledge** ("I already know X"), with the depth claimed, so it isn't re-taught.
3. **A corrected misconception**: high value, as it predicts stumbling blocks in related topics.
4. **A mission shift** prompted by learning: cross-link [[MISSION.md]] and update it.

Write a record only on evidence of learning: material merely covered, a term already in [[GLOSSARY.md]], and session activity logs stay out.

## Supersession

When a later record contradicts an earlier one, mark the old one `Status: superseded by LR-NNNN` and keep it: how understanding evolved is signal.
