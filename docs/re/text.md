# Text encoding, font, drawing, memory

## Encoding (verified: 10,708 messages and all tables decode; ASCII test ROM booted)

- Plain **Shift-JIS** everywhere, NUL-terminated or NUL-padded in fixed fields. No compression of data files; only the
  ARM9 is compressed (458,740 bytes in the ROM, 816,696 unpacked, loaded at 0x02000000). No overlays.
- No control codes inside the text. Lines are separate fields. The only markup is printf: messages go through sprintf
  (0x02006BC0) with the player name as the one argument, so `%s` = player name and a literal `%` must be `%%`.
- Half-width ASCII works as it is: a test ROM with ASCII in scenarios 4 and 5 showed it in the opening narration, with
  no engine change. 34 letters (the whole 34-byte field) take 204 px and just fit the box, touching the page icon.

## Where the text is

| Store | Amount | Notes |
|---|---|---|
| `scenario/scenarioNNN.dat` | 10,708 messages, 230,993 characters, 106 choice labels | [scenario.md](scenario.md) |
| `data/**/*.dat` | 3,439 Japanese fields, 21,978 characters | [data-tables.md](data-tables.md) |
| ARM9 | 581 strings, many repeated (2 of them UTF-16), and two key tables | [arm9-strings.md](arm9-strings.md) |
| Graphics | 75 rows, 145 cells and the logo | [graphics.md](graphics.md) |
| ROM banner | one title, six slots | graphics.md, last section |

## Font (verified: parsed and rendered with `tools/nftr_info.py work/unpacked/arm9.bin --off 0xBCB68`)

- One font, NFTR v1.01 inside the ARM9 at **0x020BCB68**, 0xA664 bytes. 1,871 glyphs, cell 11x11, 1bpp, 16 bytes a
  glyph, baseline 10. The character map uses Shift-JIS codes; 0x20-0xAB covers half-width ASCII (87 codes).
- Each glyph has its own width entry: 6 px half-width, 12 px full-width. The engine reads the widths through the Nitro
  font library, so proportional English needed only new glyphs and width entries ([engine.md](engine.md)).
- Pointers to it, if it has to move: 02001320, 0202DC24, 020450E8, 020599BC, 0206A5F4, 02070158, 02074788, 02086460,
  0208DFD4, 0208FFDC.
- 0x020A3000-0x020AE4xx is the library's Unicode/Shift-JIS table, not text.

## Drawing path (verified: every string of the tours was logged at 0x02062B90)

- Text canvases are objects with a vtable; three classes, tables at 020AF4F4, 020AF568 and 020AF5C4. Their draw methods
  (plain 0202209C, shadow 02021EE4 and 02022158, 020222FC, 020223C0, number 02022564 through `%d`) all end in the string
  drawer **0x02062B90**, args: canvas, x, y, colour, then on the stack flags, string, two direction bytes.
- The last two classes then queue a copy to VRAM with 0x0206348C (queue at 020D37C8, emptied by 0x0206342C).
- **Verified in phase 2:** a hook on 0x02062B90 logs the strings drawn (pointer at [sp+4]); `--var TEXTLOG=1` with
  `tools/debug/warp.lua`. The message box draws from its own copy, after sprintf: box object +2DC, three lines of 0x40.
- Flags: 0x10 centred, 0x20 right-aligned. Formatted strings are built on the stack, which is in DTCM (027E0000): a
  logger that accepts only main RAM addresses misses them.
- The library reads characters through the splitter 0x02062FD4, for measuring and drawing alike.

## Free space

| Where | Size | State |
|---|---|---|
| ROM after the used area (0x00F2F180) | 855,680 bytes of the 16 MB cartridge | verified from the header; files can grow freely, and a 32 MB image is possible if ever needed |
| Main RAM heap 020DC478-023E0000 | about 3 MB | verified from the heap header; the largest zero run in the opening was 656 KB at 022DFD18; not measured in battle |
| ARM9 | no padding worth using | the patch's block stands behind BSS, with the heap start 0x020DC440 (stored at 02000BAC and 02007E18) raised (verified) |

Module parameters: autoload list 020C7620-020C7638 (ITCM 01FF8000, 0x320 bytes; DTCM 027E0000, 0x60 bytes), BSS
020C72A0-020DC440.

The 0x88 bytes that follow the used area start with `61 63 01 00`: that is the Download Play signature. The files hold
no child ROM, so the game probably sends its own ARM9 (guess). A changed ARM9 breaks that signature, so Download Play to
an unmodified DS will most likely stop working with the patch: test what can be tested and say so in the README.

## Earlier work

Two web searches (2026-12-24) found no English patch and no tools for this game. romhacking.net was not searched
directly.
