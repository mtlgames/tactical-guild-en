# Scenario files

`scenario/scenarioNNN.dat`, 325 files. Codec: `tools/scenario.py` (no options = roundtrip of every file; `--dump NNN`;
`--stats`). **Verified:** 325 of 325 files decode and encode back to the same bytes.

## Layout (numbers are big-endian)

```
u16 blocks
per block: u8 a, u8 b, u8 c, u16 commands, then the commands
command:   u8 opcode (00-39), then a fixed number of argument bytes (ARGS in tools/scenario.py)
```

Block loader 0x0207EEE0. Command factory 0x0207E070 makes one object per opcode; the third vtable entry parses it.
There are **no pointers or byte offsets**: jumps name a command by its index in the block. Text may change length
without moving anything, as long as commands are not added or removed.

## Commands with text (verified: decoded, and changed text shown in-game)

`00` MSG, 109 bytes: 3 lines of 0x22 bytes, then 7 bytes.

| Byte | Meaning | State |
|---|---|---|
| 0 | stored at +C4, nearly always 0 | unknown |
| 1 | box style: 0 normal, 1 shout | guess, from the two frames in `common` |
| 2 | stored at +CC, 0 or 1; 173 of the 177 empty messages have it, with a timer: a pause | guess; same frame as 0 in the viewer |
| 3-4 | s16, 0 or 10-480; 60 on every credits line. 85 messages with text have it | closes by itself that many frames after the last letter; English gets longer times (`reading_time` in `tools/gametext.py`) |
| 5 | name plate: 0 right, 1 left, 2 none | left verified (scenario 4, 占い師); right and none from the handler |
| 6 | speaker, index into the name table at 020A01E0; 1 is the player, empty in the table | verified (24 = 占い師) |

- Handler 0x0207F19C, message box 0x0207D9DC. Each line goes through sprintf with the player name as `%s`.
- A 34-byte line has no NUL (1,116 lines are that long). In RAM each line has 0x40 bytes. English builds end each line and
  choice label with a NUL instead, up to 63 bytes, and patch the parsers to match (verified; `CSTR` in `tools/scenario.py`).
- 4,910 messages use two lines, 2,818 one, 2,736 three, 177 none. 600 `%s`.

`01` CHOICE: 6 entries of 0x22 bytes label + u16 command index to jump to. Parser 0x0207F7DC. 106 labels.

## Other commands

| Op | Arguments | What |
|---|---|---|
| `02` | 4 | portrait |
| `06` | flag, value, mode | event flag: 0 set, 1 add, 2 subtract. **Used by the warp** (mode 0) |
| `0A` | u16 | jump |
| `0B` | flag, value, compare, u16 | jump if: 0 equal, 1 at most, 2 at least, 3 not equal (read in the code) |
| `0E` | difficulty, u16 | jump by difficulty (read) |
| `0F` | unit id, leave, level | unit joins (leave = 0) or leaves. **Used by the warp** |
| `18` | u8 | background, index into the names at 020A0CE0 |
| `19` | u16, place | go to a scenario: 0 on the map, 1 in the talk scene, 2 in battle (0 and 1 **used by the warp**) |
| `1A` | u16 | run a block (read) |
| `1B` | stage | start a battle. **Used by the warp** |
| `1C` | place | set flag 0x5A and go to the map (read) |
| `1D`, `1E` | - | title screen; ending (staff roll, seen in all six endings) |
| `22` | - | the opening event of a battle is over (read) |
| `23` | u8 | end the battle: 0 cleared, 1 failed. **Used by the warp** (`winNN`, `loseNN`) |
| `34` | - | **ends the event**: nothing after it runs |

The rest are not labelled; the codec keeps their bytes. A block whose first byte is 0 starts by itself.

## Which scenario plays where

- `data/stage/stageNNN.dat` names the scenario before the battle (u16 at 0x11) and after it (u16 at 0x13), little-endian.
- Talk scene: 9, 15, 27, 40, 47, 57, 63, 68, 77, 86, 92, 97, 106, 114, 120, 125, 136. The others run on the map.
- 4 opening narration and name entry; 133 staff roll; endings 74, 75, 103, 104, 131, 132.
- `python -X utf8 tools/debug/view.py scnNNN` shows a scenario's messages in the game.
