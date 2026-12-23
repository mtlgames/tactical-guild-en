# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build is next (phases 0, 1 and 2 are done). Last build: identity only, equals the dump.
- **Done:** phase 0 (repo, hooks, emulator, xdelta3). Phase 1: `docs/re/` covers encoding, scenario and table formats, ARM9 strings, font, free space and the graphics-text survey (75 rows, all `todo`); `tools/recon_check.py` re-tests it, also through `tools/check.py`. Phase 2: the debug tool, below.
- **Debug tool (`docs/re/debug-tool.md`):** `tools/debug_check.py` reaches every scene in `tools/debug/scenes.tsv` from a cold boot (menus, shops, guild, name entry, battle commands, level up, all story scenarios, 94 battles, 71 after-battle scenes, 6 endings, staff roll), loads five edited saves and shows strings in the message box with `tools/debug/view.py`. It takes `--rom build/..`, so later phases run the same list on the English build; no check compares text.
- **What phase 1 showed:** plain Shift-JIS, no pointers in the scenario and table files, half-width ASCII already draws in-game (34 letters fill a line of the message box). ARM9 strings have absolute pointers, except the inline arrays (speaker names among them).
- **What phase 2 showed:** the message box keeps each line in 0x40 bytes after sprintf, so `%s` lines have room there. Unit names (the hero's and hired units') are stored in the save, 11 bytes: a Japanese save keeps Japanese names under the patch. Name entry appears twice (hero, scenario 4; hired unit, guild). There is no game over screen. After the staff roll the game offers a "clear data" save.
- **Game facts:** Success, 2008-08-28, simulation RPG, 1-2 players with DS Download Play (no child ROM among the files). The story branches on choices, quests taken and battle results, splits into one route per heroine midway, and has several endings (https://www.nintendo.co.jp/ds/software/yyqj/index.html).
- **Next (phase 3):** make the identity build a test: `tools/build.py` unpacks and repacks with no edits, the result must equal the dump byte for byte (`tools/ndsrom.py` is the byte-exact ndspy save). Set the phase's `check` in `docs/status.json`.
- **Unknown, for later phases:** which function copies each inline array (phase 4), whether 63-byte lines and width edits work (phase 5), heap left during battle (phase 5), an English keyboard for name entry (phase 5).
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Note: Download Play will most likely stop working on an unmodified DS with any patched ROM, because the game's Download Play signature no longer matches; the plan is to say so in the README.
