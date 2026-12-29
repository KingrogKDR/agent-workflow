---
name: prototype
description: "Build a fast, throwaway prototype of anything to test feel and taste with minimal tokens."
disable-model-invocation: true
argument-hint: "<what you want to try>"
---

Build the smallest runnable throwaway that lets the user feel the idea fast. Zero ceremony, minimal tokens.

## Pick the shape

Choose the lightest shape that lets the user try it directly:

- **Script, CLI, API, or algorithm**: one runnable file in `/tmp/scratch/<repo-name>/prototype/` using stdlib or already-installed deps.
- **Logic or state model to click through**: read [LOGIC.md](LOGIC.md) for a single self-contained HTML file.
- **UI or layout feel**: build one fast variant by default; read [UI.md](UI.md) only when comparing multiple layout variants inside the real app.

## Rules

1. **Throwaway path.** Put standalone prototypes in `/tmp/scratch/<repo-name>/prototype/`. Put in-repo UI prototypes in a file or folder with `prototype` in the name so `hooks/checks.py` skips lint, test, and review checks.
2. **Token frugal.** Do not scan the whole repo, write specs, add tests, run code review, or install new packages. Read only the files strictly needed to run.
3. **One command to run.** End with the exact run command or file path to open.
4. **Fake everything outside the question.** Use in-memory state, hardcoded fixtures, or stubs. Never wire real persistence, auth, or error handling beyond what running needs.
5. **Surface state.** Print or render the live state and key outputs clearly so the user can judge feel immediately.
6. **Iterate fast, rewrite later.** Tweak directly on feedback. Never promote prototype code as-is: when the user likes an idea, rewrite it cleanly under normal `coding` rules and leave the throwaway in `/tmp/scratch/<repo-name>/prototype/`.
