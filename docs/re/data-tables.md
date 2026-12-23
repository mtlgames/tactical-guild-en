# Data tables

`tools/tables.py` knows every layout: no options = check all files, `--show NAME [N]` = print fields. **Verified:** the
layouts come from the parsers in the ARM9, record counts fit the file sizes, and no Japanese is left outside the
declared fields. Changed table text has not been shown in-game yet.

Numbers are big-endian, except the u16s in stage files (little-endian).

## Fixed records

No pointers; a record is found by index times size. Names and descriptions are copied into 0x20-byte fields in RAM, so a
field in the file could grow to 31 bytes + NUL by changing the record size and copy lengths in the parser.

| File under `data/` | Record | Parser |
|---|---|---|
| jobskill | 0x36 | 0205652C |
| job | 0x5D | 02056630 |
| weapon | 0x6D | 02056754 |
| protector | 0x67 | 020568EC |
| skill | 0x70 | 02056A4C |
| item | 0x6D | 02056BF0 |
| chip | 0x0E | 02056D7C |
| unit | 0x35 | 02056E74 |
| quest | 0xDF: title, client, 2 reward lines, 8 description lines | 020571F8 |
| object | 0x47 | loader 0208D648 |
| teamunit | 0x24 | 020575C0 |

Field offsets inside a record are in `tools/tables.py`. Loader 0x0208D648, path list 020B96F8, table pointers from
020D17E8 (+04 stage, +18 object, +20 team, +30 quest, +34 unit, +38 chip, +3C item, +40 skill, +44 protector,
+48 weapon, +4C job, +50 jobskill).

## Places: `data/pos/*` (19 files, 191 bytes, parser 02057330)

Name 18 bytes, u8, u16 x, u16 y, 4 bytes, then text at 0x1B: one 24-byte line and five 28-byte lines.

## Stages: `data/stage/*` (94 files, parser 02057640)

Name 16 bytes; at 0x21 and 0x29 the two goals (victory, defeat), 4 bytes each: kind (line of `condition`) and argument;
at 0x32 a count byte and that many bytes; then units and objects, each list led by a count byte.
- Unit: id, length byte + name (up to 31), u8, then for three difficulties 4 bytes + (2 bytes if the third byte is
  below 3, else 28).
- Object: id, length byte + name, 36 bytes.

These names already have a length byte, so they can change length.

## Line files

`confirm_message` (103 lines, 02098CF8), `help_message` (169, 02098C54), `dead_message` (112, 02098E4C) and
`next_message` (74): CRLF text looked up by **line number**. Keep the number of lines; their length is free. A message is
a run of non-blank lines. The code fetches each line by its own number (getters 02098D74 confirm, 02098CD0 help, 02098EC8
dead) and mostly asks only for the non-blank ones, so an extra English line would need a new call; `rows` in the script
is that count. For dead it is always three (02045790), in blocks of four lines. The help loops at 0208AAA8, 0208B024 and 0208BDF0 (versus menus) walk line numbers instead.
