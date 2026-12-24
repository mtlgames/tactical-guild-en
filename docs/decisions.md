# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 are the owner's standing answers, given up front for this unattended run.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-24 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). |
| D2 | 2026-12-24 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-24 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-24 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms, engine work before shortening. |
| D5 | 2026-12-24 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-24 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint. |
| D7 | 2026-12-24 | Existing saves or savestates | - | None provided; build the debug tool as usual. |
| D8 | 2026-12-24 | Review agent | claude, codex, opencode, antigravity | `claude:claude-opus-5-6:high`, run with the skill's `scripts/review_agent.py`. |
| D9 | 2026-12-24 | Release | - | Stop at a built and verified release zip: no `gh release create`, no change of repo visibility. |

The rows below were decided by the agent under D6, not asked. The owner can overrule them.

| # | Date | Question | Options | Decision and reason |
|---|---|---|---|---|
| D10 | 2026-12-24 | Font | half-width letters at 6 px each, proportional widths, new font | Proportional widths on the game's own font: the library reads a width per glyph, more letters fit a line, and the look stays the game's. |
| D11 | 2026-12-24 | Long texts outside the scenario | shorten, bigger records, string pool | String pool behind a 3-byte token: one hook serves every screen, no text has to be shortened for bytes, only for pixels. |
| D12 | 2026-12-24 | Player's name | 6 letters as in the original, more | 10 letters: that fits the 12 bytes in the save and the name plate. |
| D13 | 2026-12-24 | Typing speed of messages | one letter per frame as in the original, two | Two: an English line has about twice as many letters, so a message takes as long as before. |
| D14 | 2026-12-24 | `^` and `` ` `` | keep, give up | Given up for `—` and `é`, which the script needs more. |
| D15 | 2026-12-24 | Names (agent decision) | an official source, own romanisation | No official English names were found, so they are romanised in `glossary.md`. ヴァーラ is Vaara, because he is a bearded man; all three spellings of ブレイス/ブレイズ/神の知恵 are Breis. |
| D16 | 2026-12-24 | Line breaks (agent decision) | by the translators, by a tool | `tools/wrap.py` breaks lines by pixel width; translators write whole sentences, `\n` only where a break must stay. |
| D17 | 2026-12-24 | Boasts with 様 (agent decision) | Martini-sama, the great Martini | "the great Martini" when he says it himself, "-sama" from others. |
| D18 | 2026-12-24 | Words on the drawn buttons (agent decision) | abbreviate, choose shorter words | Full words that fit: the shop buttons say Weapons and Skills (the places stay Weapon Shop and Skill Shop in text), 転職 is New Job, 防御 is Guard. |
| D19 | 2026-12-24 | Fonts of the drawn labels (agent decision) | system fonts, OFL fonts | Lilita One and New Rocker (both OFL, in `fonts/`), and own pixel letters for the plates. The Japanese lettering of the logo is replaced; its wings are restored by mirroring, and the feather roots it hid on both sides are drawn on from their visible part. |
| D20 | 2026-12-24 | Dropped g's (agent decision, after the phase 6 review) | per scene, per speaker | One rule per speaker in every scene: Roy keeps his g's, Dahl and Zebarat drop them (Zebarat not while he plays the salesman). `batches.py lint` checks it. |
| D21 | 2026-12-24 | `%s撤退` under Loss Condition (agent decision) | Falls, Flees, Is Out, wider panel | "Lose %s": Falls reads like the wiped-out lines, Flees sounds like a choice, Is Out is vague, and Retreats is too wide beside a ten-letter hero name. |
| D22 | 2026-12-24 | Messages that close by themselves (agent decision) | the original's times | English needs longer: 20 letters a second, never less than the original (`reading_time`). At the original's times the longer ones were gone before they could be read. |
| D23 | 2026-12-24 | Values in detail panels (agent decision) | one space after the label | Values stand in a column (`Power[t37]%d`), as the Japanese labels of equal width did. |
| D24 | 2026-12-24 | "Gigant Spear" is "Giant Spear" (agent decision, phase 8 review) | keep Gigant | "Gigant" reads as a typo in English. |
| D25 | 2026-12-24 | Goal panel (agent decision, phase 9 playtest) | Defeat Condition, Loss Condition | "Loss Condition", since "Defeat Condition" under "Defeat Rosetta" read like a goal. An enemy getting through is "A Foe / Reaches the Goal"; every goal is in title case. |
| D26 | 2026-12-24 | Quests 29 and 34, titled 欠番 "unused" (agent decision, phase 9 playtest) | keep "Unused", name them | "Free the Bandit!", as quest 28: the guild offers both and they start its story. The five unused items keep "Unused". |
| D27 | 2026-12-24 | Sounds and shouts (agent decision, phase 9 playtest) | as in the Japanese, as English reads them | Panting is "*pant, pant*" ("hah, hah" reads as laughter). A shouted question ends in "!?" even where the Japanese has only ！！. |
| D28 | 2026-12-24 | The key that takes away one letter in name entry (agent decision, phase 9 playtest) | Clear, Delete | "Delete". |
| D30 | 2026-12-24 | Publishing (the user, after human QA; replaces D9) | keep private, publish | Publish v1.0: repo public, GitHub release, then clean up the local files. |
| D29 | 2026-12-24 | English pictures of the original (agent decision, phase 9 playtest) | redraw, keep | Kept as they are, "Defensc" in the fights included: the patch changes only what was Japanese. |
