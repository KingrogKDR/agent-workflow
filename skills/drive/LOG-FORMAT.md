# Practice log format

One log per language at `~/Documents/Obsidian/code-practice/<language>/LOG.md`, the language as a lowercase slug (`go`, `python`, `typescript`).

```markdown
# <Language> practice log

## Gaps

- **<idiom>**: rung <3|4|taken over> on YYYY-MM-DD: `<minimal snippet>`

## Improving

- **<idiom>**: unaided on YYYY-MM-DD, YYYY-MM-DD

## Mastered

- **<idiom>**: since YYYY-MM-DD
```

An **idiom** is one reusable syntax pattern ("wrap an error with `%w`", "select on context cancellation", "list comprehension with a filter"), never one ticket's code. Each idiom has exactly one entry in the file: move it between sections, merging its dates.

## Session update

For each idiom a hole exercised, by the highest rung that hole reached:

- **Rung 3, rung 4 or taken over**: move it to Gaps with today's date and a minimal snippet of the correct code.
- **Rung 2**: keep it in, or move it to, Improving, adding no date.
- **Rung 1**: move it to Improving and add today as an unaided date. On its third distinct unaided date, move it to Mastered.
