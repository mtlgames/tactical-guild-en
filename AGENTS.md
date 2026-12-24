# Tactical Guild (NDS) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`        -> build/tactical_guild_en.nds (checks the dump against `rom.sha1` first; `--identity` = no edits, fails unless it equals the dump: phase 3 check)
- Test ROMs: `tools/build.py --markers` (every text shows its id -> build/markers.nds), `--blank`, `--text F.tsv --out X.nds` (try texts by id)
- Widths:   `python -X utf8 tools/boxes_tsv.py check` (phase 5 check: every English line fits its box in `docs/boxes.tsv`; `widest`). Boxes: `python -X utf8 tools/boxscan.py run|steps|shots`, how: `docs/re/engine.md`
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this); all of phase 7: `tools/phase7_check.py`; the built ROM against dump and script: `tools/romcheck.py`
- Setup:    `python -X utf8 tools/doctor_check.py`  (phase 0 check)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/tactical_guild_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/tactical_guild_en.nds --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='<name>'" --frames 900 --sheet` (scene names: `tools/debug/scenes.tsv`; options: `docs/re/debug-tool.md`; menus and battles need `--frames 3600`; never ask the user to play to a scene)
- States:   `python -X utf8 tools/debug_check.py [--rom ROM] [--only REGEX]` -> `work/states/<scene>.dst` + proof shot; without `--only`, every scene, the edited saves and the viewer (phase 2 check)
- Viewer:   `python -X utf8 tools/debug/view.py ID.. [--rom ROM]` shows any string in the game's message box (ids as in `script/`: `scn004:1:6`, `item:5:name`, `arm9:020B1848`; `--list` prints)
- Text:     `python -X utf8 tools/gametext.py dump|check|stats`: ROM -> `script/` (keeps the English), roundtrip and coverage (phase 4 check); format: `docs/re/script-format.md`
- English:  `python -X utf8 tools/batches.py lint|check|fix F.tsv --since none|fit "text" --id ID|chapters` (change lines with `fix`: id<TAB>English, whole sentences; `tools/wrap.py` breaks the lines; known source slips: `script/slips.txt`)
- Graphics: `python -X utf8 tools/gfx.py preview|check` draws `gfx/labels.tsv` over the game's pictures at build time (old beside new in `work/gfx/en/`)
- Reviews:  `python -X utf8 tools/review.py batch|story|recheck FILE..|fixes REPORT..|unread` (review agent, briefs in `docs/`; `unread` = pairs files for all English no reviewer has read, needed after any text change); all of phase 6: `tools/phase6_check.py`
- QA tour:  `python -X utf8 tools/tour.py run [REGEX] [--rom en|markers|jp] --jobs 10`, then `sheets`, `cover`, `init` (pictures of every scene, path, stage and message -> `work/qa/tour/`; full run about 15 min in the background); `tools/labels_seen.py` (each redrawn label on a real screen), `tools/centred.py`; all of phase 8: `tools/phase8_check.py`
- Human QA: `python -X utf8 "$(python tools/skill.py)/scripts/humanqa.py" serve --orca --rom build/tactical_guild_en.nds --play-arg=--strings=build/strings.tsv --play-arg=--hook=tools/debug/textlog.lua --play-arg=--text-convert=tools/debug/textcov.py:convert` in the background, `humanqa.py watch` beside it (the user plays, Page Down reports; `references/human-qa.md` in the skill)
- Saves:    `python -X utf8 tools/debug/save.py show|edit|base|cases ..` (chapter, money, items, names; CRC fixed)
- Release:  `python -X utf8 tools/release.py --version X.Y` (from phase 9; xdelta patch + verify; never publish without the user)
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)

## Paths
- Original ROM: `rom/Tactical Guild (Japan).nds` (game code YYQJ; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own DeSmuME QA fork qa-5 in `tools/desmume/` (gitignored; URL in its `SOURCE.txt`; `python "$(python tools/skill.py)/scripts/fetch_emu.py" desmume --version qa-5`); xdelta3 v3.1.0 in `tools/xdelta3/`; armips v0.11.0 in `tools/armips/` (same script, `armips`; the build needs it). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Engine: `asm/engine.asm`, `tools/engine.py`. Glyphs and box tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.
- Tool output over ~4 KB is trimmed to a stub here (context-mode): read files in parts, print summaries.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
