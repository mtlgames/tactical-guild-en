"""build.py: dump + repo sources -> build/tactical_guild_en.nds.

    python -X utf8 tools/build.py               # the English build: text without English stays Japanese
    python -X utf8 tools/build.py --identity    # no edits -> work/tmp/identity.nds; exit 1 unless it equals the dump
    python -X utf8 tools/build.py --markers     # every string is its id and a ruler (tools/markers.py) -> build/markers.nds
    python -X utf8 tools/build.py --text F.tsv --out X.nds     # lines "id<TAB>text" laid over the English

All take every format in tools/repack.py apart and write it again; all but --identity add the English engine
(tools/engine.py, asm/engine.asm)."""
import argparse
import hashlib
import sys
from pathlib import Path

import ndspy.rom

sys.path.append(str(Path(__file__).resolve().parent))
import check_rom  # noqa: E402
import engine  # noqa: E402
import gametext  # noqa: E402
import gfx  # noqa: E402
import ndsrom  # noqa: E402
import repack  # noqa: E402
from unpack import walk  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Tactical Guild (Japan).nds"
OUT = ROOT / "build" / "tactical_guild_en.nds"
MARKERS = ROOT / "build" / "markers.nds"
IDENTITY = ROOT / "work" / "tmp" / "identity.nds"


def keyboard():
    """The drawn keyboard of the name entry (engine work, so always English)"""
    return {e["id"]: e["en"] for e in gametext.load()["arm9/keyboard"]["strings"]}


def add_english(rom, texts):
    g = gametext.Game(rom)
    pool = gametext.insert_english(g, texts)
    gfx.apply(g.files, g.arm9)
    for name, fid in walk(rom.filenames):
        rom.files[fid] = g.files[name]
    code = engine.patch(g.arm9, pool)
    rom.arm9 = engine.pack(code)
    rom.iconBanner = g.banner
    size = sum(len(x) + 5 for x in pool.texts)
    print(f"{len(texts)} texts in; pool: {len(pool.texts)} strings, {size} bytes; ARM9 {len(code)} bytes unpacked")


def build(out=OUT, identity=False, texts=None):
    check_rom.check()
    orig = ROM.read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    log = repack.rebuild(rom)
    if not identity:
        add_english(rom, {**keyboard(), **(gametext.english() if texts is None else texts)})
    data = ndsrom.save(rom, orig)
    if identity:
        bad = repack.report(log)
        if bad or data != orig:
            raise SystemExit(f"NOT identical: {len(bad)} parts differ {bad[:8]}, image same: {data == orig}")
        print("identical to the dump")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true")
    ap.add_argument("--markers", action="store_true")
    ap.add_argument("--wide", type=float, default=0, help="markers this many times the width of the Japanese")
    ap.add_argument("--blank", action="store_true", help="every string a space (boxscan.py edges) -> build/blank.nds")
    ap.add_argument("--text")
    ap.add_argument("--out")
    a = ap.parse_args()
    over = None
    if a.markers:
        import markers
        over = markers.markers(a.wide)
    if a.blank:
        import gametext
        over = {e["id"]: gametext.BREAK.join(" " for _ in e["jp"].split(gametext.BREAK))
                for d in gametext.load().values() for e in d.get("entries", []) if not e.get("enc")}
        a.out = a.out or ROOT / "build" / "blank.nds"
    if a.text:
        lines = Path(a.text).read_text(encoding="utf-8").splitlines()
        over = {**(over or gametext.english()), **dict(x.split("\t", 1) for x in lines if x and x[0] != "#")}
    p = build(a.out or (IDENTITY if a.identity else MARKERS if a.markers else OUT), a.identity, over)
    print(p, p.stat().st_size, hashlib.sha1(p.read_bytes()).hexdigest())
