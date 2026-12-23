# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build is next (phases 0 to 4 are done). Last build: no edits yet, equals the dump, smoke passes.
- **Done:** phase 0 (repo, hooks, emulator, xdelta3). Phase 1: `docs/re/` covers encoding, scenario and table formats, ARM9 strings, font, free space and the graphics-text survey (75 rows, all `todo`); `tools/recon_check.py` re-tests it, also through `tools/check.py`. Phase 2: the debug tool, below. Phase 3: identity build. Phase 4: `script/`, below.
- **Debug tool (`docs/re/debug-tool.md`):** `tools/debug_check.py` reaches every scene in `tools/debug/scenes.tsv` from a cold boot (menus, shops, guild, name entry, battle commands, level up, all story scenarios, 94 battles, 71 after-battle scenes, 6 endings, staff roll), loads five edited saves and shows strings in the message box with `tools/debug/view.py`, which takes the ids in `script/`. It takes `--rom build/..`, so later phases run the same list on the English build; no check compares text.
- **What phase 1 showed:** plain Shift-JIS, no pointers in the scenario and table files, half-width ASCII already draws in-game (34 letters fill a line of the message box). ARM9 strings have absolute pointers, except the inline arrays (speaker names among them).
- **What phase 2 showed:** the message box keeps each line in 0x40 bytes after sprintf, so `%s` lines have room there. Unit names (the hero's and hired units') are stored in the save, 11 bytes: a Japanese save keeps Japanese names under the patch. Name entry appears twice (hero, scenario 4; hired unit, guild). There is no game over screen. After the staff roll the game offers a "clear data" save.
- **Game facts:** Success, 2008-08-28, simulation RPG, 1-2 players with DS Download Play (no child ROM among the files). The story branches on choices, quests taken and battle results, splits into one route per heroine midway, and has several endings (https://www.nintendo.co.jp/ds/software/yyqj/index.html).
- **What phase 3 gave:** `tools/repack.py` takes apart and rewrites every format the patch edits (scenario, tables, NCGR/NCBR/NCLR/NCER/NSCR, font, banner, compressed ARM9 and the graphics inside it), and `tools/build.py` runs all of it on every build. Not taken apart: NANR (cell animation), SDAT (sound). Longer stage names only parse in our tools, not tried in the game.
- **What phase 4 gave (`docs/re/script-format.md`):** `tools/gametext.py` holds all text in `script/`: 13,304 entries in 301 files (10,637 scenario messages and choices, 2,080 table texts, 587 from the ARM9 and the banner). Its check empties every extracted place, finds no Japanese left in the ROM, and rebuilds the dump's bytes from `script/` alone. New finds: the Download Play name and description (UTF-16), a save message outside the known ranges, and the key table of the name entry. `insert()` writes text back in place only: it refuses anything longer than the Japanese place.
- **Next (phase 5):**
  1. Font decision: half-width ASCII as it is (6 px, 34 letters a line) or proportional widths (each glyph has its own width entry). Prove it with a cold boot.
  2. Room: longer fields and lines (scenario lines to 63 bytes by changing the 0x22 constants, table fields to 31 bytes by record size, ARM9 strings moved behind their pointer in `ptrs`, inline arrays with bigger slots). `insert()` and the build need the same new sizes.
  3. Wire `gametext.insert()` into `tools/build.py` (English where `en` is filled, else the original), then the marker build.
  4. Latin keyboard for name entry (`script/arm9/keyboard.json`, notes in `docs/re/arm9-strings.md`).
  5. Measure every `box` group in-game, `docs/boxes.tsv`, `boxes.py` exits 0. Set the phase's `check` in `docs/status.json`.
- **Unknown:** heap left during battle, whether 63-byte lines and width edits work (all phase 5).
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Note: Download Play will most likely stop working on an unmodified DS with any patched ROM, because the game's Download Play signature no longer matches; the plan is to say so in the README.
