# English text engine

Phase 5. Code: `asm/engine.asm` (armips), `tools/engine.py` (font, pool, patching), glyphs: `tbl/font_en.txt`. All of it
goes into every build but `--identity`. **Verified** in the game unless a line says otherwise: marker build toured with
`tools/boxscan.py`, glyph lines in `tests/torture.tsv`, a name typed in a cold boot.

## Font: proportional, the game's own drawing

- The game's NFTR font stays, and the library reads a width per glyph, so proportional text needed no new drawing code:
  only width entries (ink + 1, digits all alike) and glyphs for codes that had none.
- Space in English text is byte A0, 3 px. Byte 20 keeps 6 px, because printf pads numbers with it.
- `^` and `` ` `` can't be used: their codes 5E and 60 show `—` and `é`. The encoder refuses them. Curly quotes become
  straight ones, `…` becomes three dots.
- New glyphs take the places of 14 two-byte characters that no text of the game has (`DONORS` in `tools/engine.py`).

## Room: scenario lines and the pool

- Scenario lines and choice labels were 0x22 bytes each. Now they end with a NUL and hold up to 63 bytes, the room of
  the line in RAM (`read_message`, `read_label`). The files are not padded, so the ROM stays at 16 MB.
- Everything else keeps its Japanese place. A text too long for it goes to the **pool**, and its place holds a token:
  `01 a b`, number = (a-26h)*89 + (b-26h). A pool string ends with 02, and reading goes on behind the token.
- One hook does this: the Shift-JIS character reader 0x02062FD4, which both the measuring and the drawing use. Centred
  and right-aligned text therefore comes out right too.
- **The message box can't follow tokens**: it types its own copy byte by byte. So whatever it shows goes in raw, 63 bytes
  a line: messages, choices, and the `dead` lines (last words in battle, opened by 0x0207DD10 with always three lines).
  Its other openers all come from scenario commands. A name plate is drawn whole, so tokens are fine there.
- In a printf format only the text between the %-fields moves, so the result still fits the buffer on the stack.
- **Saves hold copies of the unit names, tokens included.** So the names of units 0-99 always have pool numbers 0-99
  (`Pool(first)`). Never reorder or drop those numbers after a release, or old saves show wrong names.
- Unit 1 and units 100 and up are offered in the name entry, which edits letter by letter: box `typed_name`, ten letters
  at most, never in the pool. The gate checks it.

## Where the code lives

The block (code, widths, pool) stands behind the BSS at 0x020DC440, as one more autoload entry of the ARM9. The start of
the main heap (literal 0x02007E18) and the module parameters (0x02000B9C) move up with it. With markers in every text
the pool is 33 KB.

## Message box

- Function 0x0207D6C4. The original counted 6 px a byte; `typed_x` adds up the widths instead. `type_more` types two
  letters per frame, because English has about twice as many letters as the Japanese.
- Text x 26, three lines. The book icon covers x 232-248 in the third line, so 204 px is the limit for all three.
- Messages with `closes` in `script/` shut by themselves that many frames after the last letter. The build raises the
  number so the English can be read at 20 letters a second (`reading_time` in `tools/gametext.py`), never below the
  original's.

## Columns

- Glyph 0xA1 is a blank 1 px wide (`thin` in `tbl/font_en.txt`). `[t37]` in `script/` goes on at pixel 37 of the line:
  `encode()` in `tools/engine.py` fills up with 3 px spaces and thin ones. Only fixed text may stand before it, no `%s`.
- Hyphen and minus are two glyphs: `-` in `script/` becomes 0xA2 (4 px), and 0x2D, which printf writes, is 6 px like a
  digit, so " 5" and "-5" end in the same column. 0xA3 is ü. `＇` in the keyboard rows is the 12 px wide ’.
- A quest reward in money writes "10000G" itself and takes only the second line of `confirm:54`: keep it on two lines
  with the `%s` on the first (`batches.py lint` checks it).
- Headings the code puts at a fixed x are moved in `asm/engine.asm`: Count (0x0206D9D8), Own (0x0206D9F0), Referral Fee
  (0x020728F8), Hiring Fee (0x020734F0).

## Name entry

Functions: input 0x020914FC, draw 0x02091078, delete 0x02092138, default 0x02092224, cursors 0x02092274. Object: name
+678 (16 bytes), offered name +664, cursor +650, cell +654, capitals +658.

- Two pages, capitals and small letters, with digits and `. - ' &`. Y or the key at the top right swaps them. After the
  first letter the small page comes up by itself. 小文字 swaps the case of the last letter.
- Ten letters. An empty name is refused, and the confirm window starts on いいえ: both as in the original.
- Still Japanese: キャンセル, 決定, 小文字, クリア (text and graphics rows of phase 6).

## Boxes

`docs/boxes.tsv` has the width of every `box` group in `script/`; `python -X utf8 tools/boxes_tsv.py check` is the gate
(`widest` lists the longest lines). `tbl/arm9_boxes.tsv` gives each pointed ARM9 string its group.

How they were measured, to repeat after an engine change:

1. `tools/build.py --markers`: every text is `id|123456..`, cut to its box. `--wide F` makes them F times wider, `--blank`
   empties the labels so that the panels can be seen without text on them.
2. `tools/boxscan.py run` and `steps` tour every scene in `tools/debug/scenes.tsv` and the longer paths in
   `tools/debug/steps.tsv`. The warp logs each string with its x, y and flags (`TEXTLOG=2`).
3. `boxscan.py edges` takes the text's place from the log and the panel's edge from the blank picture. A `<` in its
   output can also mean that two screens share a row: look at the picture before believing it.
4. `boxscan.py shots` saves one proof shot per group and fails for a group no screen shows. `unseen` lists the strings no
   screen drew. Tour both builds again after changing texts or scenes: the logs hold pool numbers of the build they come
   from. And look at the shots: the gate only knows that a file is there.

Two groups have no width: `banner` and `download` are drawn by the DS menu in its own font (limits in bytes, in
`tools/gametext.py`). `owned_head` (25 px) is too narrow for a readable marker, so its proof is the shop shot
`price_head`. A `%s` or `%d` counts with the widest value it can get (`FIELD_PX` in `tools/boxes_tsv.py`).
