"""build.py: dump + repo sources -> build/tactical_guild_en.nds.

    python -X utf8 tools/build.py               # the English build
    python -X utf8 tools/build.py --identity    # no edits -> work/tmp/identity.nds; exit 1 unless it equals the dump

Both take every format in tools/repack.py apart and write it again."""
import argparse
import hashlib
import sys
from pathlib import Path

import ndspy.rom

sys.path.append(str(Path(__file__).resolve().parent))
import check_rom  # noqa: E402
import ndsrom  # noqa: E402
import repack  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Tactical Guild (Japan).nds"
OUT = ROOT / "build" / "tactical_guild_en.nds"
IDENTITY = ROOT / "work" / "tmp" / "identity.nds"


def build(out=OUT, identity=False):
    check_rom.check()
    orig = ROM.read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    log = repack.rebuild(rom)
    if not identity:
        pass  # edits are added here from phase 5 on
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
    ap.add_argument("--out")
    a = ap.parse_args()
    p = build(a.out or (IDENTITY if a.identity else OUT), a.identity)
    print(p, p.stat().st_size, hashlib.sha1(p.read_bytes()).hexdigest())
