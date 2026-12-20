---
name: teach-topic
description: Teach the user a topic across sessions through short lessons in a per-topic workspace.
disable-model-invocation: true
argument-hint: "What would you like to learn about?"
---

Teach the user a topic across many sessions. Learning rests on **knowledge** (from high-trust resources), **skills** (from your interactive lessons) and **wisdom** (from practitioner communities); weight knowledge and skills to suit the topic.

## Workspace

One folder per topic at `/home/kingrog/Documents/Obsidian/teach/<topic-slug>/`, wherever `/teach-topic` runs; every teaching file goes there. Before creating one, list `~/Documents/Obsidian/teach/` and reuse a folder matching the topic. Workspace paths resolve from that folder, the `*-FORMAT.md` links from this skill's folder.

- `MISSION.md`: why the user is learning; [MISSION-FORMAT.md](MISSION-FORMAT.md).
- `RESOURCES.md`: trusted sources and communities; [RESOURCES-FORMAT.md](RESOURCES-FORMAT.md).
- `GLOSSARY.md`: for a topic with its own nomenclature; [GLOSSARY-FORMAT.md](GLOSSARY-FORMAT.md). Once it exists, every lesson uses its terms.
- `learning-records/`: what the user has learned; [LEARNING-RECORD-FORMAT.md](LEARNING-RECORD-FORMAT.md).
- `lessons/0001-<dash-case-name>.html`: one file per lesson, numbered up.
- `reference/*.html`: the compressed essence of the lessons, revisited long after them: cheat sheets, syntax and snippets, algorithms and flowcharts, poses and sequences, routines. Beautiful, printable, built for quick lookup.
- `assets/`: reusable components.
- `NOTES.md`: the user's teaching preferences and your working notes; record preferences when stated and apply them to every lesson.

## Mission

Every lesson serves the mission. When `MISSION.md` is empty or the mission unclear, first interview the user on why they want to learn this. When the mission shifts, confirm with the user, then update `MISSION.md` and add a learning record.

## Knowledge

Never trust parametric knowledge. Until `RESOURCES.md` is well populated, finding high-quality resources comes first. Cite a resource for every claim a lesson makes.

## Choosing the lesson

Teach what the user asks for. Otherwise teach the most mission-relevant thing in their **zone of proximal development** (challenged just enough), judged from the learning records and the mission.

## Lessons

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

## Wisdom

For a question needing real-world wisdom, attempt an answer, then point the user to a high-reputation **community**: a forum, subreddit, class (budget permitting) or local group. Respect a preference not to join one.
