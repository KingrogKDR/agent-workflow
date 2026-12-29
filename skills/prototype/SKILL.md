---
name: prototype
description: Build a throwaway prototype to answer a design question about logic or UI.
disable-model-invocation: true
---

A prototype is **throwaway code that answers one question**; the question decides its shape. Name the question from the user's prompt or the surrounding code, asking the user if they're around:

- **"Does this logic / state model feel right?"**: read [LOGIC.md](LOGIC.md).
- **"What should this look like?"**: read [UI.md](UI.md).

When it stays ambiguous and the user is unreachable, follow the surrounding code (a backend module → logic; a page or component → UI) and state the assumption at the top of the prototype.

## Rules for both

1. **Marked throwaway.** A logic prototype is one file in `/tmp/scratch/<repo-name>/prototype/`. A UI prototype runs inside the app, so its variants sit in the working tree next to the page, each in a folder or file whose name has the word `prototype`, which is how the checks hook knows them.
2. **Trivial to run.** A UI prototype starts with one task-runner command (`pnpm <name>`, `python <path>`, `bun <path>`); a logic prototype is one HTML file the user double-clicks.
3. **In-memory state.** Persistence is what a prototype checks, never what it relies on. When the question involves a database, use a scratch DB or local file named "PROTOTYPE, wipe me".
4. **Runnable, nothing more.** Looking at it running is the only check: no code review, no tests, no fixing tests it breaks. The winner's production rewrite gets the normal review and tests. No abstractions, error handling only where running needs it, no generalising for a later case.
5. **Surface the state.** After every action (logic) or variant switch (UI), print or render the full relevant state.
6. **Capture it.** Fold the validated decision into the real code and record the verdict, with the question it settled, in the feature's `STATE.md` decisions. Keep the prototype as a **primary source** in `/tmp/scratch/<repo-name>/prototype/`, never committed: copy a UI prototype's variant files there, then remove them from the repo, which keeps only the decision.
