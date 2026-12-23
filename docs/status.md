# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (phases 0 and 1 are done). Last build: identity only, equals the dump.
- **Done:** phase 0 (repo, hooks, emulator, xdelta3). Phase 1: `docs/re/` covers encoding, scenario and table formats, ARM9 strings, font, free space and the graphics-text survey (75 rows, all `todo`); `tools/recon_check.py` re-tests it, also through `tools/check.py`.
- **What phase 1 showed:** plain Shift-JIS, no pointers in the scenario and table files, half-width ASCII already draws in-game (34 letters fill a line of the message box). ARM9 strings have absolute pointers, except the inline arrays (speaker names among them).
- **Game flow seen:** title -> A -> Easy/Normal menu -> prologue narration (top-screen box) -> talk scene with portraits -> name entry (kana keyboard, bottom screen) -> confirm dialog. Mashing A loops there, because the dialog starts on いいえ: press Left, then A.
- **Game facts:** Success, 2008-08-28, simulation RPG, 1-2 players with DS Download Play (no child ROM among the files). The story branches on choices, quests taken and battle results, splits into one route per heroine midway, and has several endings (https://www.nintendo.co.jp/ds/software/yyqj/index.html).
- **Next (phase 2):** a warp by scenario number and by stage number, and a string viewer in the game's own box. Leads: scenario block loader 0x0207EEE0, command factory 0x0207E070, message handler 0x0207F19C, string drawer 0x02062B90 (read in the disassembly, no breakpoint yet), table loader 0x0208D648. The story and quest flags and the save format have not been looked at. `scenario133` is the staff roll.
- **Unknown, for later phases:** which function copies each inline array (phase 4), whether 63-byte lines and width edits work (phase 5), heap left during battle (phase 5), an English keyboard for name entry (phase 5).
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Note: Download Play will most likely stop working on an unmodified DS with any patched ROM, because the game's Download Play signature no longer matches; the plan is to say so in the README.
