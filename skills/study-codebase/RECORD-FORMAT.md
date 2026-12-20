# Record and log format

## Records

One per session at `records/NNNN-<exercise>-<slug>.md`, numbered one above the highest existing record.

```markdown
# <Exercise>: <target>

YYYY-MM-DD

## Misses

- **<miss kind>**, rung <1-4>: predicted <claim>; actually <truth> (`file:line`).

## Learned

<1-3 sentences: the insight that changes how the user reasons about this system or systems like it.>
```

Partial claims count as misses at rung 1. A session with no misses records the exercise and the Learned line only.

## LOG.md

The summary Pick reads, so it never rereads records.

```markdown
# <System name> study log

## Gaps

- **<miss kind>**: rung <3|4> on YYYY-MM-DD ([[NNNN-<exercise>-<slug>]])

## Improving

- **<miss kind>**: clean on YYYY-MM-DD, YYYY-MM-DD

## Mastered

- **<miss kind>**: since YYYY-MM-DD
```

Each kind has exactly one entry; move it between sections, merging its dates. Per kind the session exercised, by its highest rung:

- **Rung 3 or 4**: move it to Gaps with today's date and the record link.
- **Rung 1 or 2**: keep it in, or move it to, Improving, adding no date.
- **No miss** where the exercise tested it: move it to Improving and add today as a clean date. On its third distinct clean date, move it to Mastered.
