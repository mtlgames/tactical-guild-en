# Save file and game data in RAM

Editor: `tools/debug/save.py` (`show`, `edit`, `base`, `cases`). **Verified:** the game writes the base save itself, five
edited saves load from the title, and the game then holds the edited numbers (`tools/debug_check.py --part saves`).

## Save (8 KB EEPROM, little-endian)

| Offset | Size | What |
|---|---|---|
| 0x20 + n x 0x689 | 0x685 + 4 | slot n (0, 1), then CRC32 (standard, function 0x0201B7AC) of those 0x685 bytes |
| 0xD32 | 0x12AC + 4 | suspend data (中断, loaded by コンティニュー), then CRC32. Functions 0x0204DFF4, 0x0204E3B4 |
| 0x1FE2 | 0xC + 4 | settings, then CRC32 |

Slot (writer 0x0204F630, loader 0x0204D9B4):

| Offset | Size | What |
|---|---|---|
| 0x00 | 1 | 1 = used |
| 0x01 | 0x80 | event flags |
| 0x81 | 1 | G+0x23084 |
| 0x82 | 2 | scenario number |
| 0x84 | 1 | stage number |
| 0x85 | 1 | bits 0-1 difficulty, bit 2 G+0x23CDD |
| 0x86 | 28 x 44 | units: 20 in the party, then 8 stored |
| 0x556 | 0x8D x 2 | item counts, three 5-bit numbers per word (31 at most) |
| 0x670 | 4 | money |
| 0x674, 0x67B | 7 + 7 | two bits per quest |
| 0x682 | 3 | G+0x23CB4..6 |

Unit (writer 0x0202A3C0): level, EXP, u16 id, **name (12 bytes)**, eight u16 and two u8 stats, then 10 bytes of job, skills
and equipment ids. The name is stored: a hero named in Japanese stays Japanese after patching, and so do hired units.
Other text in saves: none. Under the patch a long name is saved as its pool token, so the pool numbers of unit names are
fixed for good ([engine.md](engine.md)).

## Game data in RAM

G = pointer at 0x020D17E0. Scene manager = pointer at 0x020D17E4 (+0 scene object, +4 next scene, +0xC fading).

| G + | What |
|---|---|
| 0xC | 1 = a save was loaded |
| 0x470 | party: 20 units of 0x13DC bytes |
| 0x1700 | name of the first unit: the `%s` of messages |
| 0x191A0 | 8 stored units |
| 0x23080 | money, u32 |
| 0x23085 | save slot |
| 0x23086 | event flags, 0x80 bytes (set 0x0204ED98, get 0x0204EDA8) |
| 0x23106 | items: count, equipped; weapons from 0, armour 0x70, items 0x118, skills 0x143; 0x1A7 in all |
| 0x23454 | shop kind: 0 skills, 1 weapons |
| 0x23458, 0x2345C | scenario u32, stage u8 |
| 0x23460, 0x23540 | quest states, 0x38 words each |
| 0x23CDC | difficulty |

Event flags: 0 = chapter (1-14), 0x59 = route (1 or 2), 0x5A = place on the map (0-18), 0x63-0x74 and 0x79 = places
open, 0x77 = shop level (which goods are listed).

Unit (first word is a vtable): +0x96C id, +0x974 x, +0x975 y, +0x976 level, +0x977 EXP (level up at 100), +0x978 max HP,
+0x97A max MP, +0x984 DEX, +0x98C HP, +0x98E MP, +0x9A8 side (2 ours, 3 guest, 4 enemy).
