---
name: reframe-problem
description: "Map a problem to ranked expert terms and neighboring fields, verify citations, and rewrite it."
disable-model-invocation: true
---

Teach the user the expert vocabulary for what they are building. Start from their own files, code, and description, not a summary.

If their description could name more than one problem, list the 2–3 candidate problems first (each with its name and the sign that distinguishes it), then pick the most likely one and state why.

1. Give **8–12 terms**, ranked by how much each would change what gets built. For each: the term, one plain-sentence meaning, which part of the description it names, one real project/paper/system using it that way with a link, and what it lets the user ask an agent for.
2. Name **2–3 neighboring fields** that solved the same shape of problem under different names: what carries over, where the analogy breaks, and which terms come back.
3. Name what the user did not mention but should care about.
4. Rewrite their description using the new terms.

Verify every link uses the term that way; drop any citation you cannot confirm.
