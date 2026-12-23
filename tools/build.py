"""build.py: dump + repo sources -> build/tactical_guild_en.nds.

    python -X utf8 tools/build.py               # the English build
    python -X utf8 tools/build.py --identity    # unpack and repack with no edits (must equal the dump)"""
import argparse
import hashlib
import sys
from pathlib import Path

import ndspy.rom

sys.path.append(str(Path(__file__).resolve().parent))
import check_rom  # noqa: E402
import ndsrom  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Tactical Guild (Japan).nds"
OUT = ROOT / "build" / "tactical_guild_en.nds"


def build(out=OUT, identity=False):
    check_rom.check()
    orig = ROM.read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    if not identity:
        pass  # edits are added here from phase 5 on
    data = ndsrom.save(rom, orig)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    p = build(a.out, a.identity)
    print(p, p.stat().st_size, hashlib.sha1(p.read_bytes()).hexdigest())
