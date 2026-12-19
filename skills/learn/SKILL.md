---
name: learn
description: "Start a learning session: say what you want to learn and it points you to the right learning skill."
disable-model-invocation: true
argument-hint: "<what you want to learn or work through>"
metadata:
  author: KingrogKDR
---

Route the user to one learning skill. A router can only name a skill; the user invokes it, and that skill asks for their attempt.

## 1. Classify

Match their request to one row. When two rows fit, ask one short question to choose.

| They want to | Skill |
|---|---|
| solve a problem or build something, with hints | `/hint` |
| find why their code fails | `/debug-tutor` |
| learn from a bug they just fixed | `/autopsy` |
| pick up one new concept or API | `/hint` on a problem that needs it, then `/explain` |
| check they understand a concept or API | `/explain` |
| get their code reviewed and learn from it | `/review-tutor` |
| design a feature or stress-test a solution | `/design-tutor` |
| warm up on past material | `/retrieve` |
| learn a topic over many sessions, from sources | `/teach` |
| learn a codebase, system or unfamiliar code | `/study` |
| implement a real ticket while writing the core themselves | `/drive` |
| understand a PR before approving it | `/understand-pr` |

Done when they have chosen.

## 2. Hand off

Name the skill and the argument to pass, for example `/hint the retry loop in internal/sync/worker.go drops the last batch`.

Done when they have the command to run.
