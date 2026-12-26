---
name: implement
description: "Implement a piece of work based on a spec or set of tickets."
disable-model-invocation: true
---

Implement the spec or tickets the user names. Fetch a passed ticket from the tracker (`python3 /home/kingrog/Documents/agent-workflow/scripts/tracker.py` names it) and state its title before starting; ask when the reference is ambiguous.

Every line follows [`../coding/CODE-STYLE.md`](../coding/CODE-STYLE.md). Call the Skill tool with "testing" when writing tests, and with "tdd" for test-first work at pre-agreed seams.

Run typechecking and single test files regularly, and the full suite once at the end.

When done, call the Skill tool with "code-review", then commit to the current branch.
