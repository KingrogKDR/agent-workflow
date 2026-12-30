---
name: research
description: Research a question in primary sources via a background agent, writing cited Markdown findings; use for topic research, docs or API facts, or delegated reading.
---

Spin up a **background agent** with a fresh context to do the research, so you keep working while it reads. Use `model: "haiku"` for straightforward doc, API, or file lookups; use `model: "sonnet"` only when synthesizing complex multi-source specs. Its job:

1. Investigate against **primary sources** (official docs, source code, specs, first-party APIs), following every claim back to the source that owns it.
   - **Local first**: for a tool or library in use, the installed version's `--help`, types and source beat web docs, which may describe another version.
   - **Known site**: fetch the official page directly, without a search. Try its plain-text version (`.md` on the URL) first.
   - **Unknown site**: search for the exact error text, or the product name plus version. Add the year only when recency matters.
   - **Read before citing**: a search result only locates a page. Open it, and cite only what the page itself says. List what you could not open as unverified.
2. Write the findings to one Markdown file citing each claim's source: in `~/Documents/Obsidian/features/<Feature-Name>/` when the research belongs to a feature, else in `/tmp/scratch/<repo-name>/`. Say where.
