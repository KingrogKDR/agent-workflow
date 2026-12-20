---
name: verification-skill
description: "Create or maintain a repo-local verify-<app> skill that drives the real app and captures proof."
disable-model-invocation: true
---

Create or maintain a repo-local `<skills>/verify-<app>/` skill (`.claude/skills/` or `.agents/skills/`, matching the repo) that drives the real app like a user and captures proof. Complements `.claude/checks.sh` (static checks and unit tests).

Ask whether to **Create** or **Maintain** if unclear; if `verify-*/` already exists, default to **Maintain**.

## Create mode

1. **Interview the repo** (ask the user only what code cannot answer): primary user **surface** (web, CLI/TUI, API, desktop), **run** command (ports, env, seed, auth), **drive** harness (existing Playwright/PTY/curl first), **observe** artifacts, and **isolate** rules (can two instances run side by side?). Fix or report a broken base before generating.
2. **Generate `<skills>/verify-<app>/SKILL.md`** with YAML frontmatter (`name`, `description`) and concrete sections (no placeholders):
   - **Launch**: exact start command reaching a usable state from an empty data dir (migrations + seed), readiness check, and teardown. For short-lived CLIs, build once and run each drive in an isolated PTY/tmux.
   - **Doctor**: one read-only health check (process up, right build, port owned by us, auth valid).
   - **Drive**: real commands and stable handles (ARIA labels, data attrs, prompts, routes).
   - **Evidence**: what to capture (action + resulting state + side effects) and where it survives teardown.
   - **Cleanup**: kill only processes you started; clean scratch state without deleting evidence.
   - **Helpers**: every shipped script is executable and its invocation is shown.
3. **Seed the feature map** in `<skills>/verify-<app>/features/` (top 3–5 user-facing features) following [`FEATURE-MAP.md`](FEATURE-MAP.md).
4. **Prove it end-to-end once**: run launch → doctor → drive one mapped feature → capture evidence → cleanup, and verify the evidence still exists after cleanup. Always run cleanup on failed attempts. List any stand-in setup steps that remain unverified on the real target.

## Maintain mode

Edit only inside `verify-<app>/`; never edit product code. Report one outcome: **clean**, **changed** (one PR of proven fixes), or **blocked** (exact blocker).

1. **Index hygiene**: reconcile `features/README.md` against sibling files.
2. **Source wave**: spawn one read-only subagent per feature file in parallel to check entry points, flag doc drift with `file:line`, and return one live recipe. Sweep recent churn for unmapped features.
3. **Live pass** (required even if source looks clean): coordinator owns all driving and holds three invariants: (a) run `doctor` before first drive and after any failure; (b) evidence survives every cleanup; (c) clean residue from failed drives. Mark unreachable paths `verified-unreachable` with the concrete unmet prerequisite.
4. **Triage**: doc drift → fix map; harness gap → fix helper and re-drive live; product bug → report to user, keep out of this change.
