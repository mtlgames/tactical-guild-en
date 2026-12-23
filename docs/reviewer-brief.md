# Translation reviewer brief - Tactical Guild (Nintendo DS)

You review one group of batches of a JP->English fan translation. Read-only: no edits, no git, no subagents.
The check tool already enforced ids, control codes, encoding, width, glossary spellings and stub lines: judge
translation quality. Return the report as your final message; the controller saves it.

## Inputs (paths in your dispatch)
- Pairs file: every translated entry as `>> id | JP` / `EN` with +-2 context lines. Read ALL of it, in passes of about 110 lines
  (Read with offset/limit; bigger reads may come back cut), until you reach its last line, `## END - N entries`; state N.
- `glossary.md` (rulings at the top), `docs/style-reference.md` (voices), and the `docs/story/*.md` file named in your dispatch
  (plot, who is who, jokes to keep, slips of the source). Where a story file spells a name differently, the glossary wins.

`[n]` is a line break set by the tool: don't judge where lines break. `[t37]` puts what follows into a value column at pixel 37, so "Power[t37]%d" shows as a label with its value in a column. `%s` is the hero's name, `%%` a percent sign. The empty
speaker is narration. In Japanese the hero is a polite boy. Blocks (`scn017:3:..`, `scn017:4:..`) can be alternatives.

Names, labels and menu words (no speaker) stand as `>> id | box and its limit | JP`; ` / ` is a line break. A letter is about 5.3 px
wide, a space 3, `%s` holds a name. The boxes are described in `docs/boxes.tsv`. Judge them as a player reads them on that screen:
does the label still say what the Japanese says (a word dropped to fit is a finding), is it the glossary's term, do rows of one
list differ from each other as the Japanese ones do, is the same thing called the same in every menu, name and description?

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say
  what it means.
- Consistency: glossary names exactly (Grep `glossary.md` for a name before calling it unlisted); honorifics as in the Japanese;
  the same Japanese line gets the same English in repeated menus, gags and callbacks.
- Late reveals given away early: Shiki is a woman (from scn042 on), Natsu a Guardian, and the list in `docs/synopsis.md`.
- Jokes and wordplay that lost their punch; abbreviated names or terms; stock phrases that read awkwardly in English.
- Voice, against each speaker's style-reference row: quirks and register (Dahl's っス, Natsu's ボク, Shiki's 汝, Finch's です,
  Franken's 我輩) and emotional intensity must come through, not be normalised into neutral prose.
- Naturalness: stiff or literal lines, "It can't be helped", "as expected", "that person", unidiomatic calques.

A width limit applies: a message holds about 115 letters. Every suggested EN must be complete and fit that, use only names from the
glossary, plain ASCII quotes and `...`, `—` or `é`, and no line breaks. Report real problems only, not taste.

## Report
### Fixes
One line per Critical or Important issue: `id<TAB>C or I<TAB>problem in a few words<TAB>suggested EN (the whole entry)`.
Critical = meaning reversed, wrong speaker, reveal given away. Important = clear mistranslation, wrong name, joke dead, voice flattened.
### Minor
The same form with `M`, at most 15 lines, the most useful first.
### Assessment
`Approved` or `Needs fixes`, the number of entries read, one sentence why.
