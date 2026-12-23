# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate is next (phases 0 to 5 are done). Last build: English engine in, only the six keyboard strings translated, smoke passes.
- **Done:** phase 0 (repo, hooks, emulator, xdelta3). Phase 1: `docs/re/` and the graphics-text survey (75 rows, all `todo`), re-tested by `tools/recon_check.py`. Phase 2: the debug tool, below. Phase 3: identity build (`tools/repack.py`). Phase 4: all text in `script/`: 13,304 entries in 301 files (10,637 scenario messages and choices, 2,080 table texts, 587 from the ARM9 and the banner). Phase 5: engine and boxes, below.
- **Debug tool (`docs/re/debug-tool.md`):** `tools/debug_check.py` reaches every scene in `tools/debug/scenes.tsv` from a cold boot, loads five edited saves and shows strings in the message box. With `--rom build/..` it runs on the English build. No check compares text.
- **What phase 5 gave (`docs/re/engine.md`):**
  - Proportional letters, about 40 to a line of the message box (204 px, three lines).
  - No text has to be shortened for bytes: long ones go to a string pool. Only pixels count, and lines in the message box stop at 63 bytes.
  - Name entry with a Latin keyboard, ten letters.
  - The marker build shows an id in every box of all scenes and longer paths. `docs/boxes.tsv` has the room of each group; `tools/boxes_tsv.py check` fails for a line that is too wide, has too many lines or has wrong %-fields.
- **Next (phase 6):**
  1. Copy the skill's `assets/batches.py` to `tools/`, make batches from `script/`, write the briefs (`docs/translator-brief.md` and the others), and fill `glossary.md` first: characters, places, jobs, items, skills. Then set the phase's `check` in `docs/status.json`.
  2. Give translators the pixels per `box` and let them run `boxes_tsv.py check`. Narrowest groups: `owned_head` 25, `count_head` 34, `price_head` 36, `gender` 40, `versus_value` 48, `forecast_command` 56, `chip_name` 58, `unit_name` 76, `job_name` 81.
  3. `typed_name` (hero, names for hired units): ten letters of the drawn keyboard. A percent sign in `msg`, `shout` and `dead` is written `%%`. `^` and `` ` `` don't exist in the font.
  4. Messages with `closes` shut by themselves after that many frames, and letters appear two per frame: keep those short.
  5. Many `stage_unit` and `stage_object` names starting with EV_ are editor labels, not shown.
  6. Redraw the graphics rows in `docs/re/graphics.md` beside the batches.
- **Game facts:** Success, 2008-08-28, simulation RPG, 1-2 players with DS Download Play. The story branches on choices, quests taken and battle results, splits into one route per heroine midway, and has several endings (https://www.nintendo.co.jp/ds/software/yyqj/index.html). There is no game over screen. Unit names are stored in the save, so a Japanese save keeps Japanese names under the patch.
- **Unknown:** heap left in the largest battles with the finished script (with markers in every text all 94 battles start); versus screens with a real second player; whether auto-closing messages stay long enough in English.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Notes: (1) Download Play will most likely stop working on an unmodified DS with any patched ROM, because the game's Download Play signature no longer matches; the plan is to say so in the README. (2) D10 to D14 in `docs/decisions.md` (font, ten-letter names, typing speed) were decided without asking.
