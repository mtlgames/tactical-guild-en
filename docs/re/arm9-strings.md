# Strings in the ARM9

Addresses are in RAM; file offset in `work/unpacked/arm9.bin` = address - 0x02000000. List a range with
`python -X utf8 tools/sjis_strings.py work/unpacked/arm9.bin --base 0x02000000 --range A:B --jp --cstr`.
The exact places are in `tools/gametext.py` (`POINTED`, `ARRAYS`, `KEYS`, `UTF16`); all of it is in `script/arm9/`.

## With pointers (verified: every one has exactly one 32-bit word that holds its address)

Absolute 32-bit little-endian pointers, in literal pools and tables. A longer string can go elsewhere by changing that
word (`ptrs` in the script). No pointer lands in the middle of a string.

| Range | Strings | What |
|---|---|---|
| 020B1840-020B2204 | 99 | battle UI, win and lose conditions, communication errors |
| 020B7DEC-020B84C0 | 112 | shop, guild, status |
| 020B9010-020B91F4 | 18 | save, load |
| 020B9814-020B9E54 | 43 | Download Play, rooms, errors, default player name たくてぃかる, name entry |
| 020C7250 | 1 | セーブデータを初期化しています, first start with an empty save chip (function 0209905C) |

Many are printf formats (`%s撃破`, `%dターン経過`): keep the arguments in order. The same text often exists twice.

## Name entry

- Drawn keyboard: four strings with line breaks at 020B9D20, 020B9D64 (hiragana), 020B9DB0, 020B9DF4 (katakana), plus
  カナ, ひら, キャンセル, 決定 and `No Name`.
- Keys: two copies of one table at 020A1244 and 020A1928, 441 cells of 4 bytes, of which 2 are used: one blank, then two
  pages of 22 rows of 10 (hiragana, katakana; voiced and small letters from the 7th row on, with unused empty cells). Read by 02091E88
  and 02091F98, which copy the table to the stack and build the 6-character name at object +678, 2 bytes per character;
  the key number of each character is at +638.
- English players need a Latin keyboard: engine work for phase 5 (strings, key table and the two bytes per character),
  with the two graphics rows for the keyboard buttons. `script/arm9/keyboard.json` holds both, outside the batches.

## Inline arrays, no pointers to the entries (30 arrays, 306 strings)

Fixed slots, NUL-padded. One literal holds the address of the first slot; the function named in `ARRAYS` copies the whole
array to its stack and indexes it there. A longer entry needs a new slot size in the code (copy length, index shift,
stack room), or the copy replaced by a table elsewhere.

| Range | Slot | What | Functions |
|---|---|---|---|
| 0209E7BC-0209EBC0 | 16 | range, target, effect labels | 02046298 |
| 0209EBC0-0209ED00 | 32 | save slot labels, two copies | 0204E3B4, 0204FA70 |
| 0209F864-0209FC64 | 16 | target, range, item categories, effects | 0206D25C |
| 0209FD60-020A01E0 | 16 | the same labels again | 0207A1C4, 0207AD38, 0207BCD8 |
| 020A01E0-020A0CE0 | 32 | **speaker names**, 88 slots, index = byte 6 of a message's tail; 0 is empty, 1 the player | 0207D9DC |
| 020A0F50-020A1214 | 32 | 自分/相手, difficulties, VS rules, terrain | 0208A0CC |

020A0CE0 holds background file names, not shown.

## UTF-16: Download Play (found in phase 4; Shift-JIS scans can't see it)

The game's registry entry for Download Play at 020A2280 points to the name (020BAAAC, タクティカルギルド) and the
description (020BAAC0, `タクティカルギルドのダウンロード` / `たいせんプレイ`). The other DS shows them in its own menu.
