# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| the game's NFTR font (ARM9 0x020BCB68) | the original ROM; not in the repo | the game's own | not redistributed: the patch holds only differences | all text | width of each ASCII glyph set to its ink; 14 unused two-byte characters replaced |
| `fonts/LilitaOne-Regular.ttf` | https://github.com/google/fonts/tree/main/ofl/lilitaone, 2026-12-24 | SIL OFL 1.1 (`fonts/lilitaone-OFL.txt`) | yes | title buttons, quest banners (`tools/gfx.py`) | - |
| `fonts/NewRocker-Regular.ttf` | https://github.com/google/fonts/tree/main/ofl/newrocker, 2026-12-24 | SIL OFL 1.1 (`fonts/newrocker-OFL.txt`) | yes | the title logo (`tools/gfx.py`) | - |
| `tbl/font_plate.txt` | drawn for this project | same as the repo | yes | the small drawn buttons (`tools/gfx.py`) | - |
| `tbl/font_en.txt` | drawn for this project | same as the repo | yes | letters the game's font lacks or that needed another shape | - |
