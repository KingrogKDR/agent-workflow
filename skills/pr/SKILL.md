---
name: pr
description: "PR body template: use when writing a pull or merge request description."
metadata:
  credits:
    skill: show-me
    author: Dex Horthy
    organisation: Humanlayer
    url: "https://github.com/humanlayer/skills/blob/main/plugins/show-me/skills/show-me/SKILL.md"
---

Write the body with this template, in brief prose with no preamble and the domain language of `GLOSSARY.md`. It ends with its content (the `coding` skill's **Commits**).

```markdown
## Summary

<diagram, diff-sketch, or tree>

## Evidence

- **Before:** <screenshot/output/failing test run>
  **After:** <screenshot/output/passing test run>

## Merge Danger

**Door:** <one-way or two-way>

<optional: description>

**Blast Radius:** <one-word description>

<optional: potential ramifications of merge>
```

## Summary

Pick the smallest view that makes the key point clear, usually one visual, sometimes several, rarely all. Examples of each: [VISUALS.md](VISUALS.md).

- **Pseudocode**: logic or an algorithm.
- **Call tree**: runtime control flow.
- **Component tree**: UI structure, with the state and module boundaries that matter.
- **Shallow file tree**: file responsibility or a broad refactor.
- **Mermaid**: component interaction, control flow or data flow.
- **`diff`** of any of the above: what changes, when the surrounding shape already exists; match the diff's shape to the topic.
- **Whole code block**: when most of it is new, omitted context would hide ownership or order, or the reader needs a copyable target shape.

Place each visual next to the short text it supports, keeping only the calls, files, props, states and boundaries the point needs.

## Evidence

Concrete before and after. Best: screenshots, when the change is visual and the environment supports them. Next: execution output (test results, console output), showing in pseudocode the exact test that now fails and passes.

## Merge Danger

- **Door**: a **one-way door** (destructive or hard to reverse) can't be walked back; a **two-way door** can, and a cheap rollback lowers risk.
- **Blast Radius**: the potential impact or scope of the change, considering every possibility: layout shift, breakage for consumers, mobile responsiveness, and so on.
