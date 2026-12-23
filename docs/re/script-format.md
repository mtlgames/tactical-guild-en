# The text in script/

`tools/gametext.py` writes `script/` from the dump (`dump`) and puts text back (`insert()`). `check` is the phase 4 test:

1. every string comes back to the same bytes after `encode(decode())`;
2. all extracted places are emptied, and a scan of every file, the ARM9, the ARM7 and the banner then finds no Japanese
   (Shift-JIS and UTF-16);
3. the emptied game, filled again from `script/` alone, equals the dump;
4. no pointer lands in the middle of an extracted ARM9 string.

`dump` can be run again at any time: English and fields added by hand stay, and it stops if the Japanese under an
English line changed.

## Entries

```
{"id": "scn004:1:6", "jp": "天然の..[n]絶壁に..", "en": "", "box": "msg", "speaker": ""}
```

| Field | Meaning |
|---|---|
| `id` | below; `tools/debug/view.py ID` shows it in the game |
| `jp`, `en` | `[n]` = next line; `[t37]` (English only) = go on at pixel 37 of the line, for value columns; `[XX]` = a raw byte (`[5B]` for a real `[`; the original needs none). `%s`, `%d` are printf |
| `box` | where it is drawn: the group for the width gate, with its pixels and lines in `docs/boxes.tsv` |
| `speaker` | name plate; `(hero)` = the player's name, empty = narration |
| `closes` | the message closes by itself after that many frames |
| `rows` | line files: how many lines the code fetches. More lines need a code change |
| `ptrs` | ARM9: addresses of the pointer words, to move the string |
| `slot` | ARM9 inline array: bytes per slot, the NUL included |
| `enc` | only for the UTF-16 texts |

| Id | File in `script/` | Place |
|---|---|---|
| `scnNNN:BLOCK:COMMAND` | `scenario/scnNNN.json` | message |
| `scnNNN:BLOCK:COMMAND:N` | same | choice label N |
| `item:REC:FIELD` (also weapon, skill, job, quest ..) | `tables/item.json` | fixed records; numbered fields are the lines of one entry |
| `posNNN:FIELD`, `stageNNN:FIELD` | `tables/pos.json`, `stage.json` | one file per place or stage |
| `confirm:LINE` (help, next, dead) | `tables/confirm.json` | message that starts at that line of the file |
| `arm9:ADDRESS` | `arm9/battle`, `shop`, `save`, `title` | pointed strings |
| | `arm9/labels`, `speakers` | inline arrays |
| | `arm9/download` | Download Play name and description (UTF-16) |
| | `arm9/keyboard` | name entry; under `keys` and `strings`, not `entries`: engine work, no translator's batch |
| `banner:N` | `arm9/banner` | DS menu title, one per console language |

Empty places are left out: 177 messages have no text (pauses), and unused choice labels and names. ASCII-only ARM9
strings (`%d`, `???`, `LVUP`, `DATA%d`, the copyright line) are not extracted; nothing Japanese is in them.

## What the check can't see

- A single two-byte character outside the known places (one kanji looks like any two bytes). `ARRAYS` lists every slot, and
  the pointed strings are found by pointer, so the known ones are covered; the marker build of phase 5 shows any other.
- Text drawn as graphics: [graphics.md](graphics.md).
- Text the code builds from numbers: a scan for Shift-JIS characters in instructions and literals found none (the hits at
  02003BA4-0200461C write the VRAM bank registers).
