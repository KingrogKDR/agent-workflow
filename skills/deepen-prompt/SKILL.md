---
name: deepen-prompt
description: "Make a task deeper before starting by naming raw inputs, methods, external proof, and experiments."
disable-model-invocation: true
---

Produce a deeper version of the user's task, not a bigger one. Before rewriting the prompt, answer four questions:

1. What would a top practitioner in this field do here that the prompt does not ask for?
2. What is the rawest primary material they would start from instead of already-digested summaries?
3. Which specific methods and tools would they use?
4. What, other than you or the user, proves the result is right?

Then rewrite the prompt to ask for exactly that.

In the rewritten prompt, instruct the agent to prototype any choice an experiment can settle and recommend an option from what it observed, leaving only product or preference choices for the user.
