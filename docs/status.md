# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check is next (phases 0 to 6 are done). The build is fully in English and passes the smoke test.
- **Done:** phase 0 (repo, hooks, emulator, xdelta3). Phase 1: `docs/re/` and the graphics-text survey, re-tested by `tools/recon_check.py`. Phase 2: the debug tool, below. Phase 3: identity build (`tools/repack.py`). Phase 4: all text in `script/` (13,304 entries). Phase 5: engine and boxes (`docs/re/engine.md`). Phase 6: translation, below.
- **Debug tool (`docs/re/debug-tool.md`):** `tools/debug_check.py` reaches every scene in `tools/debug/scenes.tsv` from a cold boot, loads five edited saves and shows strings in the message box. With `--rom build/..` it runs on the English build. No check compares text.
- **What phase 6 gave** (`tools/phase6_check.py` proves it; it needs the local reports and verdicts in `work/`):
  - Every entry of `script/` has English. The rest are numbers, dashes and editor labels.
  - All 75 rows of the graphics survey are redrawn by `tools/gfx.py` from `gfx/labels.tsv` at build time.
  - Two independent reviews: 13 batch reviews, and a story pass over all 20 chapters with two rechecks of the lines changed after it. No Critical or Important note is open; seven Minor ones are in `docs/polish.md`. Applying them changes seven chapter files, so run `batches.py chapters`, `review.py recheck` and the verdicts again after it (or `phase6_check.py` fails).
  - `script/slips.txt`: lines where the Japanese names the wrong thing. `script/plates.tsv`: seven messages that stand under the wrong name in the original; the English build corrects the name plate.
  - `batches.py fix` gives a new line to later lines with the same Japanese too and prints their ids: check them, one such copy broke a joke.
- **Next (phase 7):** set the phase's `check` to one command that runs `tools/check.py`, the width gate, `gfx.py check` and a comparison of the changed files against the allowed ones (`tools/repack.py` knows every file; `romdiff.py` is for cartridge ROMs without a file system); tick or fix what is in `docs/polish.md`.
- **For phase 8, not seen in the game yet:** the plates "Opponent's turn", "Hard" and "Deploy", the quest banner "Quest Start". Seen and fine: logo, title and versus buttons, map, shops, base, guild, battle commands, Quest Clear, Quest Failed. The slot rule `――――――――` in lists is still the Japanese dash. Messages with `closes` shut by themselves: check that the English can be read in time.
- **Game facts:** Success, 2008-08-28, simulation RPG, 1-2 players with DS Download Play. The story branches on choices, quests taken and battle results, splits into one route per heroine midway, and has several endings (https://www.nintendo.co.jp/ds/software/yyqj/index.html). There is no game over screen. Unit names are stored in the save, so a Japanese save keeps Japanese names under the patch.
- **Unknown:** heap left late in the largest battles (all 94 start with the finished script); versus screens with a real second player.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Notes: (1) Download Play will most likely stop working on an unmodified DS with any patched ROM, because the game's Download Play signature no longer matches; the plan is to say so in the README. (2) D10 to D19 in `docs/decisions.md` (font, ten-letter names, typing speed, romanised names, words on buttons) were decided without asking.
