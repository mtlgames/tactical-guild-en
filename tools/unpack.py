"""Unpack a ROM into a folder: fs/<NitroFS path>, arm9.bin (decompressed if needed), arm7.bin.

usage: python -X utf8 tools/unpack.py [ROM] [--out work/unpacked]
"""
import argparse
import sys
from pathlib import Path

import ndspy.codeCompression
import ndspy.rom

ROOT = Path(__file__).resolve().parent.parent


def walk(folder, prefix=""):
    for i, name in enumerate(folder.files):
        yield prefix + name, folder.firstID + i
    for name, sub in folder.folders:
        yield from walk(sub, prefix + name + "/")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("rom", nargs="?", default=str(ROOT / "rom" / "Tactical Guild (Japan).nds"))
    ap.add_argument("--out", default=str(ROOT / "work" / "unpacked"))
    a = ap.parse_args()
    out = Path(a.out)
    rom = ndspy.rom.NintendoDSRom.fromFile(a.rom)
    n = 0
    for name, fid in walk(rom.filenames):
        p = out / "fs" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(rom.files[fid])
        n += 1
    code = ndspy.codeCompression.decompress(rom.arm9)
    (out / "arm9.bin").write_bytes(code)
    (out / "arm7.bin").write_bytes(rom.arm7)
    print(f"{n} files; arm9 {len(rom.arm9)} bytes in ROM, {len(code)} unpacked, "
          f"RAM 0x{rom.arm9RamAddress:08X}, entry 0x{rom.arm9EntryAddress:08X}; "
          f"overlays {len(rom.arm9OverlayTable) // 32}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
