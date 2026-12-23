# Visual-QA reviewer brief - Tactical Guild (NDS)

You review contact sheets from the English build's QA tour (`tools/tour.py`) and give each one a verdict. Read-only on
everything except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- `glossary.md`.

## What the sheets are
All tiles are at twice the size, each under its label.
- `msgNNN/..`: the text boxes of one story scenario, 30 to a sheet, label = message id. The name plate and the side it
  is on, the plain or jagged border and the book icon are the game's.
- `s_<kind>../..`: whole screens (upper screen above lower screen), one per battle, scene or chapter.
- all others: one menu, screen by screen. Left = English build, right = the original at the same step. A black right half means
  there is no picture of the original.

## Judge
An `issue` is any of:
- Japanese still visible, in text or in a drawn label;
- text overflowing a box, clipped by a frame, or running into another text, number or icon, or off screen;
- text off-centre where the original centres it: a button label, a heading, a yes/no option;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence with no follow-up;
- an empty box where the original has text;
- text left over from the previous entry or screen;
- a label that says something else than the original's, or than what the screen does;
- a misspelled word, or a name that differs from `glossary.md`.

A defect that repeats across tiles or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or
"nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- a box still typing, mid-fade or mid-scroll; a scene still fading in; the turning page of the book icon;
- the two halves of a pair being a step apart, or enemies, numbers and portraits differing between them (the English
  text types faster, and battles use random numbers);
- anything that looks the same in the original: English already in it (HP, AT, LEVEL UP, PUSH START, EVENT), hearts, notes and stars in text;
- the message boxes of `msgNNN` all standing over the same map: a viewer shows them there;
- a long dash as `—`, sentences cut off with `—` or `...`, `%s` never shows: the hero has a name in every message;
- the hero's name `WWWWWWWWWW`, a full purse and 31 of everything on stress sheets: made so on purpose. Text that runs into
  something because of them is still an issue;
- names in stage 90 are German words (Eins .. Zehn, Rechts, Links, Oben, Vorne): "Links" is right, no lynx;
- the plate at the top left names the shop ("Weapons"), not what is listed; long pauses written "......" are kept from the original;
- the bar under the name in the keyboard is wider than a letter: it is the original's, made for kana, and the letter stands over its middle;
- the plates Attack, Defense, Counter, Special and CROSS of the fight are the original's own English art, narrow "e" and "r" too;
- checked against the original, which does the same: the terrain picture over the fight's panel for two frames when it closes; seeds say "Target Close" (対象 近距離) beside "Reach Long";
  "Cleared Game" twice on a cleared save; the quill's tip touching the first letter of a chosen answer; the
  text of the quest panel and the unit panel starting right at their left frame; tails of p, g and y one pixel long;
  a job or unit without a description or name (the original's is empty too); an empty help box while a target is chosen;
- goal lines "Break <object>" on `all_objects` running past the frame: the test puts every object there, the game only
  the Dish, Iron Bars, Flag and Flower;
- on `fightsN`: each tile is the stage's title over the right panel (a unit, or the goals) of one stage;
- lists with rows of dashes for empty slots;
- the names the player typed or that a save holds: they are kept as they were saved;
- "Download Play" and room screens that wait for a second console.

## Verdicts
One line per id in the chunk: `id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
