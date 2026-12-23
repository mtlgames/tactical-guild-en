# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (phase 0, setup, is done). Last build: identity only, equals the dump.
- **Done:** repo wired (hooks, `rom.sha1`, emulator, xdelta3); `tools/doctor_check.py` passes; the in-session guard canary was blocked; `emu.py --selfcheck` passes on the original (input and Lua work headless; keys in the GUI window were not tried).
- **First look at the ROM (for phase 1):** no overlays, ARM9 is 458,740 bytes, 1,689 files with plain names. Text candidates: `scenario/scenarioNNN.dat` (325 files, 1.3 MB), `data/**/*.dat` (items, jobs, skills, quests, units, `help_message`, `confirm_message`, `next_message`, `dead_message`), ARM9. Graphics text candidates: `gra/common.*`, `gra/SubCommon_*`, `gra/BattleSprite.*`, `gra/bg/TitleLogo.*`. `.dat` encoding and compression not looked at yet. No extracted file list is committed; `ndspy` lists it.
- **Game flow seen:** title -> A -> Easy/Normal menu -> prologue narration (top-screen box) -> talk scene with portraits -> name entry (kana keyboard, bottom screen) -> confirm dialog.
- **Game facts:** Success, 2008-08-28, simulation RPG, 1-2 players with DS Download Play (so look for an embedded child ROM). The story branches on choices, quests taken and battle results, splits into one route per heroine midway, and has several endings (https://www.nintendo.co.jp/ds/software/yyqj/index.html).
- **Next:** phase 1: prior patches, `.dat` format, text encoding and control codes, pointer format, free space, graphics-text survey into `docs/re/`.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
