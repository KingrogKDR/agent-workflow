# Lessons

A **lesson** is one self-contained HTML file teaching one tightly scoped thing. Each lesson:

- Is short, quickly completed, within working memory, and gives one tangible win to build on.
- Centres on one skill: teach only the knowledge it needs, first, then practise it in a **feedback loop**, as immediate and automatic as possible: quizzes and in-browser tasks, or guided real-world steps (yoga poses).
- Keeps knowledge easy (difficulty eats working memory) and makes skill practice effortful, building **storage strength** (long-term retention) over **fluency** (in-the-moment recall that feels like mastery): retrieval practice, spacing, and interleaving of related topics.
- Is beautiful: clean typography and layout, Tufte-like.
- Links by anchor to other lessons and reference docs.
- Recommends one primary source: the best you found.
- Reminds the user to ask you follow-up questions.

Quiz answers share one word count (and character count where possible); vary the correct answer's position and give no clue through formatting or order.

Build from `assets/`: read it before authoring and reuse its components (stylesheets, quiz widgets, simulators, diagram helpers). Write anything a second lesson could reuse as a new component there and link it. The first is a shared stylesheet every lesson links.

With each lesson, create or update the reference docs it feeds. Open the lesson for the user with a CLI command when possible.
