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

Check the [skills.sh leaderboard](https://skills.sh/), ranked by total installs, for a well-known skill in the domain before searching. Popular sources include `ComposioHQ/awesome-claude-skills` and, for web development:

- `vercel-labs/agent-skills`: React, Next.js, web design (100K+ installs each)
- `anthropics/skills`: frontend design, document processing (100K+ installs)

## 3. Search

When the leaderboard doesn't cover the need, run `npx skills find <query>` with specific keywords ("react testing", not "testing"). On no match, retry with alternative terms ("deploy" → "deployment", "ci-cd"). For example:

- "How do I make my React app faster?" → `npx skills find react performance`
- "Can you help me with PR reviews?" → `npx skills find pr review`
- "I need to create a changelog" → `npx skills find changelog`

Common categories and queries:

| Category        | Example Queries                          |
| --------------- | ---------------------------------------- |
| Web Development | react, nextjs, typescript, css, tailwind |
| Testing         | testing, jest, playwright, e2e           |
| DevOps          | deploy, docker, kubernetes, ci-cd        |
| Documentation   | docs, readme, changelog, api-docs        |
| Code Quality    | review, lint, refactor, best-practices   |
| Design          | ui, ux, design-system, accessibility     |
| Productivity    | workflow, automation, git                |

## 4. Verify quality

Recommend a skill only after checking, beyond the search result:

- **Install count**: prefer 1K+; be wary under 100.
- **Source reputation**: official sources (`vercel-labs`, `anthropics`, `microsoft`) over unknown authors.
- **GitHub stars**: treat a source repo under 100 stars with scepticism.

## 5. Present

For each skill: its name and what it does, install count and source, the install command (`npx skills add <owner/repo@skill>`), and its page (`https://skills.sh/<owner>/<repo>/<skill>`). For example:

```
I found a skill that might help! The "react-best-practices" skill provides
React and Next.js performance optimization guidelines from Vercel Engineering.
(185K installs)

To install it:
npx skills add vercel-labs/agent-skills@react-best-practices

Learn more: https://skills.sh/vercel-labs/agent-skills/react-best-practices
```

When nothing fits, say so, offer to do the task directly, and suggest creating a skill with `npx skills init <name>`. For example:

```
I searched for skills related to "xyz" but didn't find any matches.
I can still help you with this task directly! Would you like me to proceed?

If this is something you do often, you could create your own skill:
npx skills init my-xyz-skill
```

## 6. Install

When the user wants it, run `npx skills add <owner/repo@skill> -g -y` (`-g` installs user-level, `-y` skips prompts).
