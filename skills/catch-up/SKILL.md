---
name: catch-up
description: "Plain-word catch-up of changes since the user's last message, visuals first, with decidable action items."
disable-model-invocation: true
---

Catch the user up on everything that changed since their last message (notifications and subagent messages do not count) and list every decision waiting on them so they can decide from this reply alone.

Keep this turn **read-only**: do not edit code, start jobs, or post anything. Use plain words and short sentences, no jargon, no hashes/paths/counts unless needed to act.

## 1. Gather

Collect work since the user's last message, subagent outputs, and current state of any touched PR, CI run, or agent. Check numbers against their source.

An **action item** is only a call the user owns (product choice, approval, irreversible action, missing access), including older unresolved ones. Never invent calls to fill the reply, and never list work you can still do yourself.

## 2. Write the reply

1. **Opening line**: one sentence naming what waits on the user (or saying nothing does; if nothing happened and nothing waits, stop).
2. **Visuals first**: embed inline screenshots or small Mermaid diagrams (≤6 boxes, ≤8 words/box, plain words) when a picture beats prose (system flow, PR stack, before/after, options). Never draw status lists or invent numbers/screens.
3. **What happened** (<100 words): one spoken-style bullet per thing asked for — what came of it and its state (done, running, failed, unchecked). Never mark an item done if it still waits on the user. Follow with at most 3 short "what changes for you" lines and 1 line for remaining work you can do yourself.
4. **Action items** (~30 words each; never truncate items to fit a word cap):
   - **Single item**: the call, your pick, user impact, evidence, and risk (even if low).
   - **Shared call**: state the call and your pick once, then list items riskiest first (link/name, user impact, evidence, risk; note pick only where it differs).
   - **Choice between options**: list each option's gain and cost (plus current state) so the user can pick without opening links.
