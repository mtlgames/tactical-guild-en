# Story reviewer brief - Tactical Guild (Nintendo DS)

You read one chapter of a JP->English fan translation straight through, in story order, the way a player meets it, judging what
per-batch review (single lines, +-2 context) can't see. Read-only: no edits, no git, no subagents. Return the report as
your final message.

## Inputs (paths in your dispatch)
- Chapter file: every line of the chapter in story order, `>> id | speaker | JP` / `EN`; `#` lines are notes (jumps, battles,
  choices). Read ALL of it before judging, in passes of about 110 lines (Read with offset/limit; bigger reads may come back cut), until
  its last line, `## END - N entries`.
- `docs/synopsis.md` (plot, late reveals) and the `docs/story/*.md` file it names for the chapter, `docs/style-reference.md` (voice per
  character), `glossary.md` (rulings at the top; it wins over spellings in the story files).

Blocks are often alternatives (won / lost, answer 1 / 2): a line need not follow from the block before it, but must follow from every block
that jumps to it. `[n]` is a line break set by the tool; `%s` is the hero's name.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early; no wrong he/she.
- Voice: each character sounds like the same person all chapter and matches their style-reference row. Name the line where a voice
  drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

A message holds about 115 letters: a suggested EN must be the whole entry, fit that, and have no line breaks.

## Report
### Fixes
One line per issue: `id<TAB>C or I<TAB>problem in a few words<TAB>suggested EN (the whole entry)`. Critical = continuity break, reveal
given away, wrong speaker. Important = voice drift, emotional beat lost, setup or callback dropped, joke dead.
### Minor
The same form with `M`, at most 12 lines.
### Assessment
`ok` (no Critical/Important) or `issue`, the number of entries read, one sentence why.
