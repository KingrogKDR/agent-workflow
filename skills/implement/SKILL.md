---
name: implement
description: "Implement a piece of work based on a spec or set of tickets."
disable-model-invocation: true
---

Implement the work described by the user in the spec or tickets.

If the user passes a ticket reference, fetch it from the issue tracker (see [`../ISSUE-TRACKER.md`](../ISSUE-TRACKER.md)) and state its title before starting. If the reference is ambiguous, ask.

Read [`../CODE-STYLE.md`](../CODE-STYLE.md) before writing any code; every line you write and every test you add follows it.

Call the Skill tool with "tdd" for the behaviours `CODE-STYLE.md` says deserve a test, at pre-agreed seams.

Run typechecking regularly, single test files regularly, and the full test suite once at the end.

Once done, call the Skill tool with "code-review" to review the work.

Commit your work to the current branch.
