# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [engine.md](engine.md) | **what the patch changes**: proportional font, string pool, message box, name entry, how the boxes were measured | verified with the marker build |
| [text.md](text.md) | the original: encoding, where the text is, font, drawing path, free space, Download Play | verified, except how Download Play sends the game |
| [scenario.md](scenario.md) | `scenario/*.dat`: layout, message and choice commands, jumps | verified by roundtrip and a test ROM; some tail bytes unknown |
| [data-tables.md](data-tables.md) | `data/**/*.dat`: record sizes, stages, places, line files | layouts verified; growing a field is a guess |
| [arm9-strings.md](arm9-strings.md) | strings in the ARM9: pointers, inline arrays, name entry | pointers verified; arrays complete, each with the function that copies it |
| [script-format.md](script-format.md) | `script/`: ids, fields, what `tools/gametext.py check` proves and can't see | verified: `script/` alone gives the dump's bytes back |
| [graphics.md](graphics.md) | Nitro formats and the **graphics-text survey** | static survey complete; not yet matched to screens in play |
| [savegame.md](savegame.md) | save file layout, game data and units in RAM, event flags | verified: edited saves load in the game |
| [debug-tool.md](debug-tool.md) | warp, scene list, viewer, save editor; scene ids and state words | verified by `tools/debug_check.py` |

Tools: `unpack.py` (files and ARM9 to `work/unpacked/`), `sjis_strings.py`, `nftr_info.py`, `fn.py` (ARM9 functions),
`scenario.py`, `tables.py`, `nitro_gfx.py`, and `recon_check.py`, which re-tests what these notes claim. `repack.py`
holds the writers for all these formats; the build runs them, and with no edits they give the dump back byte for byte.
