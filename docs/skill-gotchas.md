# Gotchas for the skill

One line each: the reference file it belongs in, then the fact.

- `references/platform-nds.md`: NCGR/NCBR "kind" word bit 8 (0x100) = VRAM-transfer set: tile numbers count from a per-cell source offset, listed at KBEC+0x14 in the NCER (max bytes, table offset, then offset and size per cell). Without it unit and effect cells render as scrambled strips, which can pass for "no text here".
- `references/platform-nds.md`: `ndspy.codeCompression.compress(code, True)` gave this game's compressed ARM9 back byte-exact (458,740 bytes, 5 s), so the ARM9 can be part of the identity test; try it before writing a packer.
- `references/pipeline.md` §Identity: an `ndsrom.save()` with no edits copies file bytes through and proves only the image writer. Run every file through its parse/build pair (sizes, counts and pointers recomputed) in the build itself, and add tests with grown content: identity can't show that a writer handles a new size.
- `references/platform-nds.md`: NCER label names can drift from the cell numbers (sets with unnamed cells); identify cells by picture, not label index.
- `references/platform-nds.md`: a small sprite set can sit inside the ARM9 (RGCN, RLCN, RECN magic with a FF FE byte-order mark) with its own copy of a UI plate; scan the unpacked ARM9 for the magics during the survey.
- `references/graphics.md` §Survey: a file-by-file render of a game with a normal file system was faster and more complete than `tiles.py sweep`: every cell of all UI sets and effects took under 3 seconds.
- `references/emulator-qa.md` §DeSmuME: under the JIT an exec hook misses the first time a block of code runs and fires every later time. Make the game run the hooked code once before you need it (the warp enters the map twice), or poll RAM instead; `--debugger` always fires but `scene_states.py` can't pass it.
- `references/emulator-qa.md` §Debug tool: `scene_states.py` wants a RAM address as the flag, but the warp script does the checking, so a made-up address (0x1) can stand for "all my conditions hold": vtable, scenario, state word, open window. That beats one real address, and no text means the list works on every build.
- `references/emulator-qa.md` §Debug tool: in a game with event scripts, overwrite one script block in RAM while it loads with a small event of the game's own commands (join, set flag, start battle). It gave every scene, forced wins and losses, and the string viewer, with no code patch.
- `references/emulator-qa.md` §Lua: the global `KEYS` belongs to the driver; `--var KEYS=..` breaks it ("bad argument #1 to 'pairs'").
- `references/emulator-qa.md`: a state saved during a wireless screen can hang DeSmuME when loaded headless; give runs a `--timeout`.
- `references/pipeline.md` §Recon: an ASCII test ROM (every message of the first two scenes replaced) settles "does half-width Latin work and how many letters fit" in one short boot, before any engine work.
- `references/pipeline.md` §Extract, coverage test: the strongest cheap form is "empty every extracted place, scan the whole ROM for Japanese, refill from `script/` alone, compare with the dump". It found a string outside all recorded ranges and lost trailing line breaks that a per-string roundtrip can't see; prove the scan too, by leaving one string of each kind in and expecting a hit.
- `references/platform-nds.md`: the Download Play name and description sit in the ARM9 as UTF-16 (the MBGameRegistry entry), invisible to Shift-JIS scans; scan the ARM9 for UTF-16 kana as well.
- `references/pipeline.md` §Extract: a scan for lead bytes (0x81-0x9F) as instruction immediates also hits the DS VRAM bank code (`mov r1,#0x81; strb` to 0x4000240-0x4000249); check the store address before chasing it.
- `references/emulator-qa.md` §Debug tool: messages with an auto-close timer make a paged string viewer skip pages; clear the timer bytes in the viewer's copy.
- `references/platform-nds.md`: with the Nitro 2D library one hook on the Shift-JIS character reader serves measuring and drawing in every menu; a token there that jumps to a string pool frees all fixed-size text places at once, printf formats too if only the text between the fields moves.
- `references/platform-nds.md`: such tokens get copied into saves with any name the game stores (unit names). Give those strings fixed pool numbers before the first release.
- `references/platform-nds.md`: extra ARM9 code fits as one more autoload block behind BSS; raise the arena start literal and the module parameters with it.
- `references/platform-nds.md`: the DTCM (027E0000) holds the stack, so a text log that only accepts 02xxxxxx pointers misses every sprintf result.
- `references/platform-nds.md`: armips 0.11 rejects the register names `sb` and `fp` that disassemblers print; write r9 and r11.
- `references/pipeline.md` §Identity: longer lines padded to a fixed size pushed this ROM past 16 MB; NUL-terminated lines in the files with a small parser patch kept the size.
- `references/pipeline.md` §Width gate: to measure panels, tour a second build whose labels are all blank and take the text's x, y from the first build's log; edges found on pictures with text on them are guesses.
- `references/pipeline.md` §Width gate: look at every proof shot. A gate that only wants a file accepted an old faded shot and one without the text; the second hid a real bug (a string-pool token typed out letter by letter in the message box).
- `references/pipeline.md` §Marker: for every way into a typewriter-style box, check that it copies text the engine can handle; menus drawn whole and typed boxes need separate proof.
- `references/pipeline.md` §Marker: compare odd behaviour in the marker build with the original, same keys, before calling it a bug (here: the confirm window starts on "no").
- `SKILL.md` ground rules: an Edit whose old and new strings both end in a tab also loses that tab in the middle of a line, and glues two columns together. End TSV edits inside a column.
- `references/emulator-qa.md`: don't edit Python modules while a background tour is starting processes that import them.
- `references/pipeline.md` §Checks: a repo check that starts one pytest process per test file in parallel needs no plugin and halved this pre-commit run.
- `assets/batches.py`: `has_term` used `re.finditer` with one pattern per glossary term. Over 512 terms the `re` cache overflows and each call compiles again: a lint of 13,300 entries took about ten minutes, 11 s with `str.find`. `merge` of many batches also rewrote the whole script once per batch.
- `references/graphics.md`: lit and dim buttons on the DS are often one set of tiles under two palettes, and a banner word can be shared by several cells: count the users of each tile first, then draw a cell again after writing it and compare.
- `references/translation.md` §Review: `review_agent.py` reads files by itself with the claude agent, so the prompt only has to name the brief and the pairs file; 13 reviews of about 130 KB each ran 6 at a time.
- `references/translation.md` §Review: applying the Minor notes before the story pass saved re-opening its verdicts.
