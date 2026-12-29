---
name: implement
description: "Implement a piece of work based on a spec or set of tickets."
disable-model-invocation: true
---

Implement the spec or tickets the user names. Fetch a passed ticket from the tracker (`python3 /home/kingrog/Documents/agent-workflow/scripts/tracker.py` names it) and state its title before starting; ask when the reference is ambiguous.

Follow [`../features/SKILL.md`](../features/SKILL.md) (read `STATE.md` first and update it as work progresses), respect `GLOSSARY.md` and ADRs in the area, and write every line to [`../coding/CODE-STYLE.md`](../coding/CODE-STYLE.md). Call the Skill tool with "testing" when writing tests, and with "tdd" for test-first work at pre-agreed seams.

Run typechecking and single test files regularly, and the full suite once at the end.

Follow the `coding` skill's **Steerable**: commit each slice alone, run `code-review` before finishing, and run it once more on fixes.
