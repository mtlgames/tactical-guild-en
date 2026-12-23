# Translator brief - Tactical Guild (Nintendo DS, 2008)

You translate part of the Japanese script of Tactical Guild into English for a fan patch: a strategy RPG with a comic, warm-hearted
adventure story. The hero is a polite boy whose name the player types (`%s`).
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next. Do
all translation yourself; do not dispatch subagents. Don't edit anything in `tools/`, `script/` or `glossary.md`.
Read files over ~4 KB in parts (Read with offset/limit, about 110 lines of a batch at a time); a whole read may come back cut.

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match these voices.
2. `docs/synopsis.md` (top part) and the `docs/story/*.md` file for your scenes: plot, voices, jokes, slips of the source.
   `glossary.md` wins over the spellings there. Don't give a reveal away early.
3. `build/terms_<batch>.txt` - binding glossary rows for this batch; the rulings and style rules at the top of `glossary.md`.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. Lines starting with `#` are notes: a new scene (`==== scn017`), jumps and battles.
Ids are `scene:block:command[:answer]`; blocks and jump targets are often alternatives (won / lost, answer 1 / 2), so
keep each branch readable by itself. An empty speaker is narration; `(hero)` is the player. Boxes: `msg`, `shout` (jagged
frame: shouted), `choice` (an answer the player picks), `dead` (last words), others are menus and descriptions. ` / ` marks a
line break of the original where it can matter. Some repeated lines are left out; the tool copies your English to them.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order, no `#` lines. Plain ASCII plus `—` and `é`: straight quotes, `...`; no `^` or `` ` ``.
Write whole sentences without line breaks: the tool breaks the lines. Only where a break must stay (a list, a heading), write `\n`.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run a line with `python -X utf8 tools/batches.py fit "text" --id scn017:3:6`. Size: a message holds 3 lines of about 40 letters, so
aim for at most 105 letters; a choice 45. A limit that ends in `closes` shuts by itself: keep it as short as it can be. If a term check
is wrong for a line (the word means something else there), reword so that the term fits, or report it.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Keep the speaker audible. Japanese register markers carry voice and must turn into English devices, not vanish. A line any
  speaker could have said is a mistake.
- Speech is spoken: contractions (except for those who don't use them), fragments, interruptions. No "It can't be helped" by reflex, no
  "as expected of", no "that person" where English says he, she or a name.
- Names and terms exactly as in the glossary, never abbreviated. If a line can't fit without losing meaning, keep the meaning as
  short as you can and report it as `LONG: id`.
- Honorifics are kept: `%s-san`, `Lia-chan`, `Vaara-sama`; characters who use none in Japanese use none in English. No other suffix on `%s`
  ("%s's" is fine). At most one `%s` per line of the box, and not more of them than the Japanese has. Never "he" or "she" for someone
  whose sex isn't clear yet: use the notes.
- Punctuation: 「」 -> "...", 『』 -> '...', ・・・ or …… -> `...`, ！？ -> `!?`, ―― -> `—`. A line of only dots stays `...`. No more than three
  exclamation marks. Shouts are short; capitals only for a stressed word.
- Same Japanese, same English: running gags, repeated menus and callbacks word for word (see Jokes in `docs/story/`).

## Consistency
For a recurring name or term not in the glossary, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
