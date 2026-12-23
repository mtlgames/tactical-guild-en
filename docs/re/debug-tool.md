# Debug tool

Everything runs on the original ROM and on any build, from a cold boot, without a save.

| Want | Command |
|---|---|
| Phase check (scenes, saves, viewer) | `python -X utf8 tools/debug_check.py` (`--part`, `--only REGEX`) |
| One scene, by hand | the Warp line in AGENTS.md; every scene name: `tools/debug/scenes.tsv` |
| A string by id, in the message box | `python -X utf8 tools/debug/view.py scn004:1:6 item:5:desc arm9:020B1848 [--rom build/..]`: any id in `script/`, or a table path |
| An edited save | `python -X utf8 tools/debug/save.py edit work/saves/base.dsv out.dsv chapter=9 money=1` (`docs/re/savegame.md`) |
| Win a battle by hand quickly | `play.py` with `--script tools/debug/cheat.lua` (own units stay at full HP, enemies at 1); start states, controls and report form: `docs/playtester-brief.md` |

Scene names: `scnNNN` story scenario, `stgNN` battle NN, `winNN`/`loseNN` its result banner, `afterNN` the scene after
winning it, `chNN` the map in chapter NN, `placeN` the map with the cursor's place N open, `endingNN`, and the menus by name. Options (`--var`): `LV`, `GOD=1`, `TEXTLOG=1`,
`STEPS='a > 120 L300'` (more input after arrival), `STAY=1` (keep running), `TEXTLOG=2` (also x, y and flags of each
string), `SCREEN=n` (below), `RAM=frame` (main memory to `ram.bin`), in the header of `tools/debug/warp.lua`.
For QA: `STEPSHOT=1` (a picture after every input), `STRESS=1` (ten-letter name, full purse and bags), `CELLS='21>33'`
(another sprite cell: labels whose screen needs a second console). In `STEPS`, `[0-29 a @names:#]` is a loop and
`@names:5` puts entry 5 of a table into the box on screen (`D.swap` in `scene_defs.lua`).
`tools/boxscan.py` runs the whole list, and the longer paths in `tools/debug/steps.tsv`, for the text log;
`tools/tour.py` runs the same list for pictures (phase 8). Turn and quest banners wait for A: a run that stops pressing
stays on them, which looks like a hang.
States with proof shots land in `work/states/`.

## How the warp works

1. The script presses A to "new game", and hooks the scene change that follows (0x020506D0, return address 0x0208796C).
2. It sends the game to the map scene with the nearly empty scenario 134, then again with 136, the largest file.
3. While 136 loads (block loader 0x0207EEE0) its first block is overwritten in RAM with a small event made of the game's
   own commands: eight units join, flags are set, then "start battle", "go to scenario" or the viewer's messages.
4. Scenes no event opens (map without a story event, shops, base, guild) get the same change of scene the game's menu
   does. Results (`win`, `lose`, `after`) replace the battle's opening event with command 23.

Step 2 enters the map twice because DeSmuME's JIT skips an exec hook the first time a piece of code runs.

## What "reached" means

`SCENE_OK` needs all of these in the game's memory, held for 90 frames: the scene object's vtable, the scenario and stage
number, no fade, neither screen mostly faded out, and the scene's own state words or open window (`check` in `scene_defs.lua`). No text is compared, so
translated builds pass the same list. The proof shot still has to be looked at when a scene is new.

## Scenes and their state words (offset in the scene object)

| Id | Scene | Vtable | State |
|---|---|---|---|
| 1 | battle | 020AF980 | +2B8: 0 turn, B title card, C result, D deployment, E sortie, F unit list, 10 ability. +2C0: 1 move, 2 attack |
| 2 | map, story | 020B7B4C | +2B4: 0 map, 5 save/load, 6 name entry, 7 town menu. +D58 message box, +D54 window |
| 3 | shop | 020B7D70 | +2B4: 0/1 menu, 2-4 buy weapon/armour/item, 5 skills, 6 magic, 7 sell |
| 4 | talk, guild | 020B7EEC | +2B4: 0 menu, 1 quests, 2 hire, 3 naming |
| 5 | base | 020B8058 | +2B4: 0 menu, 1 units, 2 unit menu, 3 items, 4-5 equip, 7-8 job change |
| 6 | title | 020B95CC | +2B4: 2 menu, 3 load, 4 difficulty, 5 versus menu, 6 rooms, 8/9 communicating, 12 versus modes, 13 rules, 14 co-op quest, 15 team, 17 again? |
| 7 | logos | 020B91FC | +2B8: 1 = the save chip failed (scene `card_error`, which writes that word itself: `poke`) |
| 8 | staff roll | 020B9C48 | loads scenario 133 |

`SCREEN=n` on the title replaces the state at the next change of screen (0x0208A0CC sets the screen up), so the versus
screens open without a second console; what the other player sent is missing on them. The base shows the current goal
(目的) when flag 0x76 is set; the `chNN` scenes set it.

Message box object (battle: pointer at +37FC): +C open, +2DC three lines of 0x40 bytes (after sprintf), +3A4 line being typed (3 = done). Choice
window: six labels at +19, 0x40 bytes each. Battle command menu: battle +37F8 (+4 its window, +1C cursor).

## Not covered

- No `after42`: its scenario 187 goes straight on to 188 (`scn188`). No `after71`-`after93`: those stages (versus maps) go on to scenarios 310-324, which hold no text. No game over
  screen exists; a lost quest shows クエスト失敗 and the story goes on.
- コンティニュー with suspend data: it resumes the battle and shows no screen of its own.
- A real wireless match and Download Play: they need a second console. `SCREEN` shows the versus menus only.
- The viewer puts table and ARM9 strings into the message box, not into the menu they belong to. For the real boxes see
  [engine.md](engine.md) and the shots `docs/boxes.tsv` names.
