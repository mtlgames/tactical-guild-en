# Strings in the ARM9

Addresses are in RAM; file offset in `work/unpacked/arm9.bin` = address - 0x02000000. List a range with
`python -X utf8 tools/sjis_strings.py work/unpacked/arm9.bin --base 0x02000000 --range A:B --jp --cstr`.

## With pointers (verified: a scan found a 32-bit word with the address of every one)

Absolute 32-bit little-endian pointers, in literal pools and tables. A longer string can go elsewhere by changing every
word that holds its address; several strings are shared by more than one word.

| Range | Japanese strings | What |
|---|---|---|
| 020B1840-020B21F0 | 98 | battle UI, win and lose conditions, communication errors |
| 020B7DEC-020B84B8 | 101 | shop, guild, status |
| 020B9024-020B91E8 | 16 | save, load |
| 020B9814-020B9E4C | 40 | Download Play, rooms, errors, default player name たくてぃかる, name entry |

Many are printf formats (`%s撃破`, `%dターン経過`): keep the arguments in order. The same text often exists twice.

Name entry: keyboards at 020B9D64, 020B9DB0, 020B9DF4 plus カナ, ひら, キャンセル, 決定 and `No Name`. English players need
a Latin keyboard: engine work for phase 5, with the two graphics rows for the keyboard buttons.

## Inline arrays, no pointers (334 strings, 30 of them with a word that happens to hold their address)

Fixed slots, copied to the stack in loops. A longer entry needs a new slot size in the code, or the loop replaced.

| Range | Slot | What |
|---|---|---|
| 0209E7BC-0209EBC0, 0209F874-020A01D0 | 16 | range, target, effect and category labels, in repeated copies |
| 0209EBC0-0209ECE0 | 32 | save screen labels |
| 020A01E0 | 32 | **speaker names**, 88 entries, index = byte 6 of a message's tail |
| 020A0CE0 | - | background file names, not shown |
| 020A0F50-020A11F4 | - | 自分/相手, difficulties, VS rules, terrain |

Slot bounds were read from the data and spot-checked in the code; which function copies each array is still to be listed
(phase 4, with the extractor).
