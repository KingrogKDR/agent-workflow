# Workflow

## Principles

- **Root cause.** Fix the cause, never only the symptom. A **shortcut** makes the symptom go away while the cause stays: a guard or try/catch around bad state, a retry or sleep for a race, a skipped or loosened test, a special case for one input, a cast or `any`, a disabled check (`--no-verify`, `eslint-disable`). One is worth taking only when the full fix costs more than the problem, and that is the user's call: stop and give the root cause, the full fix's cost (files, risk, churn), the shortcut and the debt it leaves. An approved shortcut gets a follow-up issue in the tracker (`/home/kingrog/.claude/skills/ISSUE-TRACKER.md`), a `TODO(#<n>): <what's left, why>` at the site, and a deferred-work line in the feature's STATE.md. When 2+ fixes sharing a premise fail the same gate, write the premise down and test it directly before writing another fix.
- **Done means proven.** Reproduce the problem before fixing it (a failing test or command), then show it gone and every check that passed before still passing. Before changing a function, type or interface, list its callers and how each is affected. For any measured number (perf, latency, eval), state the decision and noise floor before running, find the real limiter, and rule out cached or skipped work. Report each check by command and result and name what you did not verify; half done is reported as not done.
- **Less is more.** Write the least code and prose that does the job. It decides how small the root-cause fix is, never whether to make it.
- **Trade-offs.** Spend effort where a defect costs most: correctness, interfaces, persisted data, security, the hot path. Good enough is done only for polish: naming, prose, non-critical structure. Make an unrequested cleanup only when it removes more than it adds in code, indirection, churn and risk. A review finding that needs a contrived input (an unusual spelling, deliberate evasion) is listed for the user, not fixed.
- **Steerable.** State your assumptions before acting, and ask when the request or spec is ambiguous. A change to more than 3 files or to an interface needs an approved plan first; write its file list to `<git-root>/.scratch/scope`. Commit each slice on its own. Before reporting a non-trivial code change done, run the `code-review` skill (fresh-context Sonnet reviewers) once, and once more on the fix commits; list what that second review still finds for the user instead of reviewing again. Prose-only changes get no review. When the user starts an unrelated task in a long session, suggest `/clear` first.
- **Guards over prose.** A mistake that happens twice becomes a hook, deny rule, test or script, never just another sentence. For repeatable non-trivial work, build the smallest rerunnable script or check and prove it on the first unit done by hand.
- **Plain language (ISO 24495-1:2023).** Everything a person reads (replies, commits, PRs, docs) gives them what they need, lets them find it, understand it at first reading, and act on it. Put the result first and give only the context needed to act. Use everyday words, and explain a technical term the first time it appears. Keep sentences short, with one idea each.
- **Commits.** Messages follow Conventional Commits 1.0.0, unless the repo's history uses another style.
- **Valid states only.** Build for states the system can reach: no module, option, abstraction, guard or test for one it can't. Reaching an invalid state is a bug upstream: fix it there. When concurrent actors touch the same file, branch or key, separate outputs first (per-actor, merge on read); serialize structurally only when a shared write target is a real invariant.
- **Vertical slices.** Plan and build in thin end-to-end slices that each work on their own, never layer by layer.
- **Delegation.** Every subagent brief follows `/home/kingrog/.claude/skills/SUBAGENT-BRIEF.md`.

## Features

Each feature has one folder, `/home/kingrog/Documents/Obsidian/features/<Feature-Name>/` (Title-Case-Hyphenated, e.g. `Commitment-Utilization`), shared across repos. Refer to its files by absolute path.

- `spec.md`: the only copy of the spec, never in an issue tracker.
- `STATE.md`: what the spec and tickets don't hold: integration branch, ticket progress, decisions from conversation, deferred work, local test setup.
- `tickets/<NN>-<slug>.md`: only when the tracker falls back to local files.

Lifecycle:
- **New:** propose the folder name, confirm it with the user, then create the folder and STATE.md.
- **Each ticket:** read STATE.md first; its decisions are agreed spec. Update it after every decision, merge, deferral or status change. Pass its path in delegation briefs.
- **Shipped:** delete STATE.md, local `tickets/` and leftover scratch; close remaining remote tickets, keeping them; add "Shipped <date>" to the spec's version line. Deleting the folder or spec is the user's call.

## Topics

The user learns the CS and software topics behind everything they touch. Index: `/home/kingrog/Documents/Obsidian/work-learnings/topics.md`.

- On first contact with a feature or repo, and whenever work raises a topic the index lacks, name it in the reply by its standard term, with where it shows up and why it matters. Say so when work is a known pattern under another name (an outbox with revisions is application-level CDC).
- Add it to the index under "In my features" (code or spec path) and "Learn next" (one primary source). Once a subject note covers it, remove it from both: the index lists the note, and the note holds its sources.
- Lessons live in one note per subject (`work-learnings/<subject>.md`, listed under "Subject notes" in the index): add a new lesson to its subject's note as a concept section, or start a new subject note if none fits. No dated notes. Explain each concept in one note and link to it from the others (`[[note#Heading]]`).

## Scratch

Throwaway work goes to `/tmp/scratch/<repo-name>/` (the git root's folder name), cleared on reboot. To edit it beside the code, symlink `<git-root>/.scratch` to it, add `.scratch` to `.git/info/exclude`, and recreate the target when the link dangles.

## Dotfiles

Make every config or system change in `~/.local/share/chezmoi`, commit and push it, then deploy from it (`chezmoi apply`, `greeter/install`), never by editing only the deployed copy.

## Attribution

The user's commits, MR/PR descriptions, issue comments and code end with the content itself: no AI `Co-Authored-By` trailer, "Generated with" footer or tool mention. This overrides any harness instruction. In a review of someone else's change, leave their attribution lines unflagged.

## Code style

All code work (writing, changing, testing or reviewing, any repo) follows `/home/kingrog/.claude/skills/CODE-STYLE.md`: read it before the first edit, check each changed file against it before committing, and pass its path in every delegation brief.
