"""Describe an NFTR font inside a file, and optionally draw its glyph sheet.

usage: python -X utf8 tools/nftr_info.py FILE [--off 0xBCB68] [--png out.png] [--cols 32] [--zoom 2]
"""
import argparse
import struct
import sys


def parse(d, off):
    """Offsets inside the blocks are relative to the font file's start until the runtime relocates them."""
    magic, bom, ver, size, hsz, nblk = struct.unpack_from("<4sHHIHH", d, off)
    f = {"magic": magic, "bom": bom, "ver": ver, "size": size, "blocks": [], "cwdh": [], "cmap": []}
    p = off + hsz
    for _ in range(nblk):
        bm, bs = struct.unpack_from("<4sI", d, p)
        f["blocks"].append((bm, p, bs))
        if bm == b"FNIF":
            f["finf"] = struct.unpack_from("<BBHBBBBIII", d, p + 8)
        elif bm == b"PLGC":
            cw, ch, cs, bl, maxw, bpp, rot = struct.unpack_from("<BBHbBBB", d, p + 8)
            f.update(cw=cw, ch=ch, cs=cs, base=bl, maxw=maxw, bpp=bpp, rot=rot, glyphs=p + 16, n=(bs - 16) // cs)
        elif bm == b"HDWC":
            a, b, nxt = struct.unpack_from("<HHI", d, p + 8)
            f["cwdh"].append((a, b, [struct.unpack_from("<bBb", d, p + 16 + 3 * i) for i in range(b - a + 1)]))
        elif bm == b"PAMC":
            a, b, t, _r, nxt = struct.unpack_from("<HHHHI", d, p + 8)
            q = p + 20
            m = {}
            if t == 0:
                g = struct.unpack_from("<H", d, q)[0]
                m = {c: g + c - a for c in range(a, b + 1)}
            elif t == 1:
                for c in range(a, b + 1):
                    g = struct.unpack_from("<H", d, q + 2 * (c - a))[0]
                    if g != 0xFFFF:
                        m[c] = g
            else:
                n = struct.unpack_from("<H", d, q)[0]
                for i in range(n):
                    c, g = struct.unpack_from("<HH", d, q + 2 + 4 * i)
                    m[c] = g
            f["cmap"].append((a, b, t, p, m))
        p += bs
    f["map"] = {c: g for *_x, m in f["cmap"] for c, g in m.items()}
    return f


def glyph(d, f, g):
    raw = d[f["glyphs"] + g * f["cs"]:][:f["cs"]]
    bits = int.from_bytes(raw, "big")
    total = f["cs"] * 8
    b = f["bpp"]
    return [[(bits >> (total - b * (y * f["cw"] + x + 1))) & ((1 << b) - 1) for x in range(f["cw"])]
            for y in range(f["ch"])]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--off", type=lambda s: int(s, 0), default=0)
    ap.add_argument("--png")
    ap.add_argument("--cols", type=int, default=32)
    ap.add_argument("--zoom", type=int, default=2)
    a = ap.parse_args()
    d = open(a.file, "rb").read()
    f = parse(d, a.off)
    print(f["magic"], hex(f["ver"]), "size", hex(f["size"]), "finf", f.get("finf"))
    for bm, p, bs in f["blocks"]:
        print(" ", bm, hex(p), hex(bs))
    print(f"cell {f['cw']}x{f['ch']} {f['cs']} bytes, {f['bpp']}bpp, base {f['base']}, maxw {f['maxw']}, "
          f"rot {f['rot']}, {f['n']} cells, {len(f['map'])} codes")
    for x, y, w in f["cwdh"]:
        print("  widths", x, y, "distinct", sorted(set(w))[:12])
    for x, y, t, p, m in f["cmap"]:
        print(f"  cmap {x:04X}-{y:04X} type {t} at {p:#x}: {len(m)} codes")
    if a.png:
        from PIL import Image
        rows = (f["n"] + a.cols - 1) // a.cols
        im = Image.new("L", (a.cols * (f["cw"] + 1), rows * (f["ch"] + 1)), 128)
        mx = (1 << f["bpp"]) - 1
        for g in range(f["n"]):
            ox, oy = g % a.cols * (f["cw"] + 1), g // a.cols * (f["ch"] + 1)
            for y, row in enumerate(glyph(d, f, g)):
                for x, v in enumerate(row):
                    im.putpixel((ox + x, oy + y), 255 - v * 255 // mx)
        im.resize((im.width * a.zoom, im.height * a.zoom)).save(a.png)
    return 0


if __name__ == "__main__":
    sys.exit(main())
