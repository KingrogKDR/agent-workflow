---
name: study-codebase
description: "Learn a codebase or distributed system by predicting its behaviour and checking against the code."
disable-model-invocation: true
argument-hint: "<system name, or the repos to study>"
metadata:
  author: KingrogKDR
---

The user **predicts**; the code answers. They read the code themselves in their editor; you pick the exercise, score the prediction against evidence, and guide each miss until they find the answer. The aim: an accurate mental model of the system and sharper engineering judgement. Never write to the studied repos.

Stay **terse**: questions and evidence, no lectures.

## Files

One folder per system at `~/Documents/Obsidian/systems/<system-slug>/`; a single repo is a system with one service.

- `SYSTEM.md`: [SYSTEM-FORMAT.md](SYSTEM-FORMAT.md).
- `MAP.md`: [MAP-FORMAT.md](MAP-FORMAT.md).
- `GLOSSARY.md`: in the format of [`../domain-modeling/GLOSSARY-FORMAT.md`](../domain-modeling/GLOSSARY-FORMAT.md), fed as terms come up.
- `LOG.md` and `records/`: [RECORD-FORMAT.md](RECORD-FORMAT.md).
- **Prediction scratch**: `/tmp/scratch/systems/<system-slug>/<exercise-slug>.md`, outside the vault so a reboot clears it.

## 1. Load

With no matching folder in `~/Documents/Obsidian/systems/`, propose the slug, have the user list the repos and their roles, check each path exists, write `SYSTEM.md`, and make the first exercise Map.

Otherwise read `SYSTEM.md`, `MAP.md` and `LOG.md`. When a repo's HEAD differs from its SHA in `MAP.md`, open with a **Map refresh**: the user predicts what changed from the commit subjects since, then checks.

Done when the map is current.

## 2. Pick

Choose one exercise from [EXERCISES.md](EXERCISES.md) and a concrete target, aimed at the most frequent miss kind in `LOG.md`'s Gaps; the user may override. Add one **revisit**: a question on a miss from two or more sessions ago, on a different target where possible.

Done when the user accepts the exercise and target.

## 3. Predict

The user writes the prediction in the scratch file, as numbered claims, reading the code in their editor.

## 4. Verify

Score each claim correct, partial or miss, citing `file:line`. Checks spanning repos go to `Explore` agents on `model: "sonnet"`, briefed with the claims and asked for evidence only, never a verdict.

Done when every claim is scored.

## 5. Resolve

Take each miss up this **navigation ladder**, one rung per "stuck" or "more":

1. A guiding question.
2. Narrow it to a repo or directory.
3. Point at the `file:line`.
4. Explain it.

Done when the user has stated the correct answer to every miss, with its `file:line`.

## 6. Record

Write the record, update `LOG.md`, `MAP.md` (with the SHAs verified) and `GLOSSARY.md`, and delete the scratch file.

## Making it real

A design change proposed in Judge or Change stays in the record. Only on the user's word does it become a feature, through the `to-spec` skill.
