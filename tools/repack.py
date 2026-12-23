"""repack.py: take every file format the patch edits apart and write it again, byte-exact when nothing changed.

    python -X utf8 tools/repack.py [ROM]     # per format: files, bytes, how many come back identical (exit 1 on a miss)

Each format has parse(bytes) -> plain Python values and build(values) -> bytes. build() recomputes every size, count,
offset and pointer instead of copying it, so the identity test proves the writers that later phases feed with English.
Formats: scenario and data tables (scenario.py, tables.py), Nitro containers with NCGR/NCBR pixels, NCLR colours, NCER
cells and NSCR maps, the NFTR font, the ROM banner, and the compressed ARM9. NANR and SDAT files are not edited."""
import argparse
import collections
import struct
import sys
from pathlib import Path

import ndspy.codeCompression
import ndspy.rom
from ndspy import _common

sys.path.append(str(Path(__file__).resolve().parent))
import scenario  # noqa: E402
import tables  # noqa: E402
from unpack import walk  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Tactical Guild (Japan).nds"


def align(b, n=4, fill=b"\0"):
    return b + fill * (-len(b) % n)


# --- Nitro container -------------------------------------------------------------------------------------------------

def nitro_parse(d):
    """-> (magic, bom, version, [(block magic, body)]); a block's body starts after its 8-byte header."""
    magic, bom, ver, size, hs, n = struct.unpack_from("<4sHHIHH", d, 0)
    p, out = hs, []
    for _ in range(n):
        m, s = struct.unpack_from("<4sI", d, p)
        out.append((m, d[p + 8:p + s]))
        p += s
    if hs != 16 or p != size or p != len(d):
        raise ValueError(f"{magic}: blocks end at {p:#x}, header says {size:#x}, file has {len(d):#x}")
    return magic, bom, ver, out


def nitro_build(v):
    magic, bom, ver, blocks = v
    body = b"".join(struct.pack("<4sI", m, len(b) + 8) + b for m, b in blocks)
    return struct.pack("<4sHHIHH", magic, bom, ver, len(body) + 16, 16, len(blocks)) + body


# RAHC: tiles or bitmap pixels ----------------------------------------------------------------------------------------

def char_parse(b):
    h, w, fmt, mapping, kind, size, off = struct.unpack_from("<HHIIIII", b, 0)
    if off != 24 or off + size > len(b):
        raise ValueError("RAHC layout")
    raw = b[off:off + size]
    px = bytes(x for v in raw for x in (v & 15, v >> 4)) if fmt == 3 else raw
    return dict(h=h, w=w, fmt=fmt, mapping=mapping, kind=kind, px=px, tail=b[off + size:])


def char_build(c):
    px = c["px"]
    raw = bytes(a | b << 4 for a, b in zip(px[::2], px[1::2])) if c["fmt"] == 3 else px
    return struct.pack("<HHIIIII", c["h"], c["w"], c["fmt"], c["mapping"], c["kind"], len(raw), 24) + raw + c["tail"]


# TTLP: colours -------------------------------------------------------------------------------------------------------

def pal_parse(b):
    fmt, ext, size, off = struct.unpack_from("<IIII", b, 0)
    if off != 16 or (len(b) - off) % 2:
        raise ValueError("TTLP layout")
    # the size word is not always the byte count (some tools store what is left of the 16 palettes): keep it
    return dict(fmt=fmt, ext=ext, size=size, col=list(struct.unpack_from(f"<{(len(b) - off) // 2}H", b, off)))


def pal_build(p):
    return struct.pack("<IIII", p["fmt"], p["ext"], p["size"], 16) + struct.pack(f"<{len(p['col'])}H", *p["col"])


# KBEC: cells ---------------------------------------------------------------------------------------------------------

def cell_parse(b):
    """cells: [(attribute, bounds or b"", [(a0, a1, a2)])]; xfer: None or (max bytes, [(offset, size)])."""
    n, attr, off, mapping, vram, z1, z2 = struct.unpack_from("<HHIIIII", b, 0)
    if off != 24 or z1 or z2:
        raise ValueError("KBEC header")
    step = 16 if attr & 1 else 8
    oam, out = off + n * step, []
    for i in range(n):
        cnt, a, o = struct.unpack_from("<HHI", b, off + i * step)
        out.append((a, b[off + i * step + 8:off + (i + 1) * step],
                    [struct.unpack_from("<HHH", b, oam + o + k * 6) for k in range(cnt)]))
    xfer = None
    if vram:
        most, tab = struct.unpack_from("<II", b, vram)
        xfer = (most, [struct.unpack_from("<II", b, vram + tab + i * 8) for i in range(n)])
    return dict(attr=attr, mapping=mapping, cells=out, xfer=xfer)


def cell_build(c):
    heads, oam = b"", b""
    for a, bounds, objs in c["cells"]:
        heads += struct.pack("<HHI", len(objs), a, len(oam)) + bounds
        oam += b"".join(struct.pack("<HHH", *o) for o in objs)
    body, vram = align(heads + oam), 0
    if c["xfer"]:
        vram = 24 + len(body)
        body += struct.pack("<II", c["xfer"][0], 8) + b"".join(struct.pack("<II", *e) for e in c["xfer"][1])
    return struct.pack("<HHIIIII", len(c["cells"]), c["attr"], 24, c["mapping"], vram, 0, 0) + body


# NRCS: screen map ----------------------------------------------------------------------------------------------------

def screen_parse(b):
    w, h, kind, size = struct.unpack_from("<HHII", b, 0)
    if 12 + size != len(b):
        raise ValueError("NRCS size")
    return dict(w=w, h=h, kind=kind, map=list(struct.unpack_from(f"<{size // 2}H", b, 12)))


def screen_build(s):
    return struct.pack("<HHII", s["w"], s["h"], s["kind"], len(s["map"]) * 2) + struct.pack(
        f"<{len(s['map'])}H", *s["map"])


BLOCKS = {b"RAHC": (char_parse, char_build), b"TTLP": (pal_parse, pal_build), b"KBEC": (cell_parse, cell_build),
          b"NRCS": (screen_parse, screen_build)}


def gfx_parse(d):
    """nitro_parse with the bodies of the BLOCKS kinds taken apart too."""
    magic, bom, ver, blocks = nitro_parse(d)
    return magic, bom, ver, [(m, BLOCKS[m][0](b) if m in BLOCKS else b) for m, b in blocks]


def gfx_build(v):
    magic, bom, ver, blocks = v
    return nitro_build((magic, bom, ver, [(m, BLOCKS[m][1](b) if m in BLOCKS else b) for m, b in blocks]))


# --- NFTR font -------------------------------------------------------------------------------------------------------

def font_parse(d):
    """info: FNIF fields without its pointers; glyphs: raw cells; widths: [(first, last, [(left, width, advance)])];
    maps: [(first, last, type, value)] with value = first glyph | [glyph per code] | [(code, glyph)]; order: block magics."""
    magic, bom, ver, blocks = nitro_parse(d)
    f = dict(magic=magic, bom=bom, ver=ver, widths=[], maps=[], order=[m for m, _b in blocks])
    for m, b in blocks:
        if m == b"FNIF":
            f["info"], f["info_tail"] = b[:8], b[20:]
        elif m == b"PLGC":
            f["cell"] = struct.unpack_from("<BBHbBBB", b, 0)
            size = f["cell"][2]
            f["glyphs"] = [b[8 + i * size:8 + (i + 1) * size] for i in range((len(b) - 8) // size)]
        elif m == b"HDWC":
            a, z, _next = struct.unpack_from("<HHI", b, 0)
            f["widths"].append((a, z, [struct.unpack_from("<bBb", b, 8 + 3 * i) for i in range(z - a + 1)]))
        elif m == b"PAMC":
            a, z, t, _r, _next = struct.unpack_from("<HHHHI", b, 0)
            if t == 0:
                v = struct.unpack_from("<H", b, 12)[0]
            elif t == 1:
                v = list(struct.unpack_from(f"<{z - a + 1}H", b, 12))
            else:
                n = struct.unpack_from("<H", b, 12)[0]
                v = [struct.unpack_from("<HH", b, 14 + 4 * i) for i in range(n)]
            f["maps"].append((a, z, t, v))
        else:
            raise ValueError(f"font block {m}")
    return f


def font_build(f):
    """The pointers (FNIF to the first PLGC, HDWC and PAMC, and each chain) count from the font's start and aim past
    the block header, as the runtime wants them."""
    widths, maps, bodies = iter(f["widths"]), iter(f["maps"]), []
    for m in f["order"]:
        if m == b"FNIF":
            b = f["info"] + bytes(12) + f["info_tail"]
        elif m == b"PLGC":
            b = struct.pack("<BBHbBBB", *f["cell"]) + b"".join(f["glyphs"])
        elif m == b"HDWC":
            a, z, ws = next(widths)
            b = struct.pack("<HHI", a, z, 0) + b"".join(struct.pack("<bBb", *w) for w in ws)
        else:
            a, z, t, v = next(maps)
            b = struct.pack("<HHHHI", a, z, t, 0, 0)
            if t == 0:
                b += struct.pack("<H", v)
            elif t == 1:
                b += struct.pack(f"<{len(v)}H", *v)
            else:
                b += struct.pack("<H", len(v)) + b"".join(struct.pack("<HH", *e) for e in v)
        bodies.append(bytearray(align(b)))
    at, p = [], 16
    for b in bodies:
        at.append(p + 8)
        p += 8 + len(b)
    for k, (m, b) in enumerate(zip(f["order"], bodies)):
        if m == b"FNIF":
            struct.pack_into("<III", b, 8, *(at[f["order"].index(x)] for x in (b"PLGC", b"HDWC", b"PAMC")))
        elif m in (b"HDWC", b"PAMC"):
            later = [at[j] for j in range(k + 1, len(bodies)) if f["order"][j] == m]
            struct.pack_into("<I", b, 4 if m == b"HDWC" else 8, later[0] if later else 0)
    return nitro_build((f["magic"], f["bom"], f["ver"], [(m, bytes(b)) for m, b in zip(f["order"], bodies)]))


# --- ROM banner ------------------------------------------------------------------------------------------------------

def banner_parse(b):
    ver, crc = struct.unpack_from("<HH", b, 0)
    if ver != 1 or crc != _common.crc16(b[0x20:0x840]):
        raise ValueError(f"banner version {ver}, CRC {crc:04X}")
    titles = [b[0x240 + i * 0x100:0x340 + i * 0x100].decode("utf-16-le").rstrip("\0") for i in range(6)]
    return dict(icon=b[0x20:0x240], titles=titles, tail=b[0x840:])


def banner_build(v):
    body = v["icon"]
    for t in v["titles"]:
        raw = t.encode("utf-16-le")
        if len(raw) > 0xFE:
            raise ValueError(f"banner title too long: {t!r}")
        body += raw.ljust(0x100, b"\0")
    return struct.pack("<HH", 1, _common.crc16(body)) + bytes(28) + body + v["tail"]


# --- whole ROM -------------------------------------------------------------------------------------------------------

# inside the unpacked ARM9: name: (offset, size, parse, build); docs/re/text.md and graphics.md
EMBEDDED = {
    "font": (0xBCB68, 0xA664, font_parse, font_build),
    "NCER": (0xBB018, 0x3F5, gfx_parse, gfx_build),
    "NCGR": (0xBB410, 0x1530, gfx_parse, gfx_build),
    "NCLR": (0xBC940, 0x228, gfx_parse, gfx_build),
}


def codec(name):
    """-> (format, parse, build) for a NitroFS path, or None for a file the patch leaves alone."""
    ext = name.rsplit(".", 1)[-1]
    if name.startswith("scenario/"):
        return "scenario", scenario.decode, scenario.encode
    if name.startswith("data/") and ext == "dat" and tables.is_text(name):
        return "table", lambda d: tables.split(name, d), tables.join
    if ext in ("NCGR", "NCBR", "NCLR", "NCER", "NSCR"):
        return ext, gfx_parse, gfx_build
    return None


def arm9_unpack(rom):
    return bytearray(ndspy.codeCompression.decompress(rom.arm9))


def arm9_pack(code):
    return ndspy.codeCompression.compress(bytes(code), True)


def rebuild(rom):
    """Take the ROM's parts apart and put freshly built ones back. -> [(format, name, old, new)]"""
    log = []
    for name, fid in walk(rom.filenames):
        c = codec(name)
        if c:
            old = rom.files[fid]
            rom.files[fid] = c[2](c[1](old))
            log.append((c[0], name, old, rom.files[fid]))
    code = arm9_unpack(rom)
    for name, (at, size, parse, build) in EMBEDDED.items():
        old = bytes(code[at:at + size])
        new = build(parse(old))
        log.append(("in arm9", name, old, new))
        if len(new) != size:
            raise ValueError(f"{name} is {len(new):#x} bytes, its place in the ARM9 holds {size:#x}")
        code[at:at + size] = new
    old, rom.arm9 = rom.arm9, arm9_pack(code)
    log.append(("arm9", "arm9", old, rom.arm9))
    old, rom.iconBanner = rom.iconBanner, banner_build(banner_parse(rom.iconBanner))
    log.append(("banner", "banner", old, rom.iconBanner))
    return log


def report(log):
    """Print one line per format -> the names that differ."""
    sums = collections.OrderedDict()
    for fmt, _name, old, new in log:
        s = sums.setdefault(fmt, [0, 0, 0])
        s[0] += 1
        s[1] += len(old)
        s[2] += old == new
    for fmt, (n, size, same) in sums.items():
        print(f"{fmt:9s} {n:4d} files {size:9d} bytes  {same} identical")
    return [(fmt, name) for fmt, name, old, new in log if old != new]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom", nargs="?", default=str(ROM))
    rom = ndspy.rom.NintendoDSRom.fromFile(ap.parse_args().rom)
    diff = report(rebuild(rom))
    for fmt, name in diff[:20]:
        print("DIFFERS", fmt, name)
    print(f"{len(diff)} differ")
    return 1 if diff else 0


if __name__ == "__main__":
    sys.exit(main())
