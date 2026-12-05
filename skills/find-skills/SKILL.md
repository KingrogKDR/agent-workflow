---
name: find-skills
description: Discover and install agent skills for a task.
disable-model-invocation: true
---

Find and install skills from the open agent skills ecosystem with the Skills CLI (`npx skills`):

- `npx skills find [query] [--owner <owner>]`: search interactively or by keyword, optionally scoped to a GitHub owner.
- `npx skills add <package>`: install from GitHub or another source.
- `npx skills update`: update every installed skill.

## 1. Understand the need

Identify the domain (React, testing, deployment), the specific task (writing tests, reviewing PRs), and whether it is common enough that a skill likely exists.

## 2. Check the leaderboard

Check the [skills.sh leaderboard](https://skills.sh/), ranked by total installs, for a well-known skill in the domain before searching. Popular sources include `vercel-labs/agent-skills`, `anthropics/skills` and `ComposioHQ/awesome-claude-skills`.

## 3. Search

When the leaderboard doesn't cover the need, run `npx skills find <query>` with specific keywords ("react testing", not "testing"). On no match, retry with alternative terms ("deploy" → "deployment", "ci-cd").

## 4. Verify quality

Recommend a skill only after checking, beyond the search result:

- **Install count**: prefer 1K+; be wary under 100.
- **Source reputation**: official sources (`vercel-labs`, `anthropics`, `microsoft`) over unknown authors.
- **GitHub stars**: treat a source repo under 100 stars with scepticism.

## 5. Present

For each skill: its name and what it does, install count and source, the install command (`npx skills add <owner/repo@skill>`), and its page (`https://skills.sh/<owner>/<repo>/<skill>`).

When nothing fits, say so, offer to do the task directly, and suggest creating a skill with `npx skills init <name>`.

## 6. Install

When the user wants it, run `npx skills add <owner/repo@skill> -g -y` (`-g` installs user-level, `-y` skips prompts).
