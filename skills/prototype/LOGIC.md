# Logic prototype

A **shareable demo**: one self-contained HTML file where anyone presses buttons and watches a state model (business logic, state transitions, data shape) change. It is written for a non-developer (designer, PM, domain expert), so it speaks their language, not the code's.

## 1. State the question

Before coding, write one paragraph naming the state model and the question, as a visible intro at the top of the demo, not only a comment, so it can be checked later.

## 2. Isolate the logic

Put the logic that answers the question in one `<script>` block as a small, **pure** module the real codebase could lift as is. Pick the shape the question needs, not the easiest to wire:

- **Pure reducer** `(state, action) => state`: discrete events over a single state value.
- **State machine** with explicit states and transitions: when which actions are legal right now is part of the question.
- **Pure functions** over a plain data type: transformations with no current state.
- **Class or module** with a clear method surface: logic that owns ongoing internal state.

The module touches no DOM, `document` or button handler; the page calls into it and nothing flows back.

## 3. Build the HTML file

One file at `/tmp/scratch/<repo-name>/prototype/<name>.html`: plain HTML/CSS/JS, everything inline, no framework, bundler or server, so it opens by double-click and survives being emailed. Every label is **domain language**, and plain words explain what's happening. Top to bottom:

1. **Title and one-line explanation**: the question from step 1.
2. **Current state**: a readable panel of labelled fields (not raw JSON), re-rendered after every click, calling out what just changed where that helps.
3. **Free-play buttons**: one per action, always available, each dispatching and re-rendering.
4. **Guided walkthroughs**: one **scenario** per tab: a plain-language description (the situation and what to watch for), then its ordered steps as real buttons, each performing its action and advancing. Starting a walkthrough resets to a known initial state. Cover the happy path, a tricky edge case, and an attempt at something that should be illegal.

Beautiful but restrained: clean typography, generous spacing, one accent colour, no animations or gimmicks.

## 4. Hand it over

Send or open the file. Reactions like "wait, that shouldn't be possible" are bugs in the idea: the point. Add actions or scenarios on request.

## 5. Capture

Per rule 6 in [SKILL.md](SKILL.md): the validated module lifts into the real module; the HTML file stays in scratch, re-runnable as is.

## Anti-patterns

- **Don't add tests.** A prototype that needs tests is no longer a prototype.
- **Don't wire it to the real database.** Use in-memory state unless the question is specifically about persistence.
- **Don't generalise.** No "what if we wanted to support X later." The prototype answers one question.
- **Don't blur the logic and the page together.** If the pure module references the DOM, `document`, or button handlers, it's no longer liftable. Keep the page as a thin shell over a pure module.
- **Don't reach for a framework, bundler, or server.** One file the recipient double-clicks; a React app or a dev server defeats "shareable".
- **Don't ship the HTML shell into production.** The page is optimised for being clicked through by hand. The logic module behind it is the bit worth keeping.
