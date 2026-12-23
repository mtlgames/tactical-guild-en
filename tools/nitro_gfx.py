"""Render Nitro 2D graphics: NCGR/NCBR sheets, NCER cells put together with their OAM, NSCR screens.

usage: python -X utf8 tools/nitro_gfx.py info FILE..
       python -X utf8 tools/nitro_gfx.py sheet CHAR PAL OUT.png [--pal N] [--cols 32] [--zoom 1]
       python -X utf8 tools/nitro_gfx.py cells CHAR PAL CELL OUTDIR [--per 40] [--zoom 2]   numbered contact sheets
       python -X utf8 tools/nitro_gfx.py screen CHAR PAL SCREEN OUT.png
CHAR = .NCGR/.NCBR, PAL = .NCLR, CELL = .NCER, SCREEN = .NSCR.
"""
import argparse
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
         (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
         (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}
MAPSHIFT = {0x000010: 0, 0x100010: 1, 0x200010: 2, 0x300010: 3}


def blocks(d):
    size, hs, n = struct.unpack_from("<IHH", d, 8)
    p, out = hs, {}
    for _ in range(n):
        m, s = struct.unpack_from("<4sI", d, p)
        out[m] = (p, s)
        p += s
    return out


class Char:
    def __init__(self, path):
        d = Path(path).read_bytes()
        p, _s = blocks(d)[b"RAHC"]
        self.h, self.w, fmt, self.mapping, self.kind, size, off = struct.unpack_from("<HHIIIII", d, p + 8)
        self.bpp = 4 if fmt == 3 else 8
        self.linear = bool(self.kind & 0xFF)
        self.off = p + 8 + off
        raw = d[self.off:self.off + size]
        self.px = bytes(v for b in raw for v in (b & 15, b >> 4)) if self.bpp == 4 else raw
        self.tiles = len(self.px) // 64
        if self.w in (0, 0xFFFF):
            self.w, self.h = 32, (self.tiles + 31) // 32

    def tile(self, n, x, y):
        i = n * 64 + y * 8 + x
        return self.px[i] if i < len(self.px) else 0


def palette(path):
    d = Path(path).read_bytes()
    p, s = blocks(d)[b"TTLP"]
    fmt, _ext, size, off = struct.unpack_from("<IIII", d, p + 8)
    raw = d[p + 8 + off:p + s]
    n = len(raw) // 2
    out = []
    for v in struct.unpack_from(f"<{n}H", raw):
        out.append(tuple((c << 3) | (c >> 2) for c in (v & 31, v >> 5 & 31, v >> 10 & 31)))
    return out, 4 if fmt == 3 else 8


def cells(path):
    """-> [(cell index, [(x, y, w, h, tile, hflip, vflip, pal)])], labels, mapping"""
    d = Path(path).read_bytes()
    b = blocks(d)
    p, _s = b[b"KBEC"]
    n, attr, doff, mapping = struct.unpack_from("<HHII", d, p + 8)
    base = p + 8 + doff
    step = 16 if attr & 1 else 8
    oam = base + n * step
    out = []
    for i in range(n):
        cnt, _a, o = struct.unpack_from("<HHI", d, base + i * step)
        objs = []
        for k in range(cnt):
            a0, a1, a2 = struct.unpack_from("<HHH", d, oam + o + k * 6)
            y = a0 & 0xFF
            x = a1 & 0x1FF
            w, h = SIZES.get((a0 >> 14, a1 >> 14), (8, 8))
            rot = a0 >> 8 & 1
            objs.append((x - 512 if x > 255 else x, y - 256 if y > 127 else y, w, h, a2 & 0x3FF,
                         0 if rot else a1 >> 12 & 1, 0 if rot else a1 >> 13 & 1, a2 >> 12, a0 >> 13 & 1))
        out.append(objs)
    labels = []
    if b"LBAL" in b:
        lp, ls = b[b"LBAL"]
        body = d[lp + 8:lp + ls]
        off = []
        while len(off) * 4 + 4 <= len(body):
            v = struct.unpack_from("<I", body, len(off) * 4)[0]
            if v >= len(body) or v & 0xFFFF0000:
                break
            off.append(v)
        names = body[len(off) * 4:]
        labels = [names[v:].split(b"\0")[0].decode("cp932", "replace") for v in off]
    return out, labels, mapping


def transfers(path):
    """Byte offset of each cell's tiles in the char file. Animated units copy one cell's tiles to VRAM at a time
    (NCBR kind bit 8), so their tile numbers count from there; {} for ordinary sets."""
    d = Path(path).read_bytes()
    p = blocks(d)[b"KBEC"][0] + 8
    n, off = struct.unpack_from("<H", d, p)[0], struct.unpack_from("<I", d, p + 12)[0]
    if not off:
        return {}
    tab = p + off + struct.unpack_from("<I", d, p + off + 4)[0]
    return {i: struct.unpack_from("<I", d, tab + i * 8)[0] for i in range(n)}


def draw_obj(im, ch, pal, obj, ox, oy, mapping, src=0):
    """src = transfers()[cell], in bytes."""
    x0, y0, w, h, t, hf, vf, pn, big = obj
    skip = src * 2 if ch.bpp == 4 else src
    shift = mapping if mapping < 4 else MAPSHIFT.get(ch.mapping, 0)
    bpp = ch.bpp
    if ch.linear:
        # bitmap char data: the object is a rectangle of the 256-px-wide picture
        stride = ch.w * 8
        if ch.mapping == 0:
            base = (t // (1 if bpp == 4 else 2) % 32) * 8 + (t // 32) * 8 * stride if bpp == 4 else \
                (t // 2 % 32) * 8 + (t // 32) * 8 * stride
        else:
            base, stride = (t << shift) * (64 if bpp == 4 else 32), w
        def get(x, y):
            i = skip + base + y * stride + x
            return ch.px[i] if i < len(ch.px) else 0
    else:
        def get(x, y):
            if ch.mapping == 0:
                n = (t if bpp == 4 else t // 2) + (y // 8) * 32 + x // 8
            else:
                n = ((t << shift) if bpp == 4 else (t << shift) // 2) + (y // 8) * (w // 8) + x // 8
            return ch.tile(n + skip // 64, x & 7, y & 7)
    for y in range(h):
        for x in range(w):
            v = get(w - 1 - x if hf else x, h - 1 - y if vf else y)
            if v:
                c = v + (pn * 16 if bpp == 4 else 0)
                px, py = ox + x0 + x, oy + y0 + y
                if 0 <= px < im.width and 0 <= py < im.height:
                    im.putpixel((px, py), pal[c % len(pal)])


def cmd_cells(a):
    ch, (pal, _), (cs, labels, mapping) = Char(a.char), palette(a.pal_file), cells(a.cell)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    src = transfers(a.cell)
    ims = []
    for i, objs in enumerate(cs):
        if not objs:
            continue
        x0, y0 = min(o[0] for o in objs), min(o[1] for o in objs)
        x1, y1 = max(o[0] + o[2] for o in objs), max(o[1] + o[3] for o in objs)
        im = Image.new("RGB", (x1 - x0, y1 - y0), (70, 90, 140))
        for o in reversed(objs):
            draw_obj(im, ch, pal, o, -x0, -y0, mapping, src.get(i, 0))
        ims.append((i, im))
    print(f"{len(cs)} cells, {len(ims)} drawn, mapping {mapping}, {ch.bpp}bpp, linear {ch.linear}, "
          f"charmap {ch.mapping:#x}, {ch.w}x{ch.h}; labels {labels[:6]}")
    width, z = 1000 // a.zoom, a.zoom
    pages, row, x, y, rh = [], [], 0, 0, 0
    page = []
    for i, im in ims:
        w = max(im.width, 22) + 4
        if x + w > width:
            x, y, rh = 0, y + rh, 0
        if y + im.height + 14 > 1000 // z and page:
            pages.append(page)
            page, x, y, rh = [], 0, 0, 0
        page.append((i, im, x, y))
        x += w
        rh = max(rh, im.height + 14)
    if page:
        pages.append(page)
    for k, pg in enumerate(pages):
        H = max(y + im.height + 14 for _i, im, _x, y in pg)
        sheet = Image.new("RGB", (width * z, H * z), (30, 30, 30))
        dr = ImageDraw.Draw(sheet)
        for i, im, x, y in pg:
            sheet.paste(im.resize((im.width * z, im.height * z), 0), (x * z, (y + 11) * z))
            dr.text((x * z, y * z + 8), str(i), fill=(255, 255, 0))
        f = out / f"{Path(a.cell).stem}_{k:02d}.png"
        sheet.save(f)
        print(f)


def sheet_image(ch, pal, pn, cols):
    if ch.linear:
        W = ch.w * 8
        H = (len(ch.px) + W - 1) // W
        im = Image.new("RGB", (W, H))
        im.putdata([pal[(v + pn * 16) % len(pal)] for v in ch.px] + [(0, 0, 0)] * (W * H - len(ch.px)))
        return im
    im = Image.new("RGB", (cols * 8, (ch.tiles + cols - 1) // cols * 8))
    for t in range(ch.tiles):
        for y in range(8):
            for x in range(8):
                im.putpixel((t % cols * 8 + x, t // cols * 8 + y), pal[(ch.tile(t, x, y) + pn * 16) % len(pal)])
    return im


def cmd_sheet(a):
    ch, (pal, _) = Char(a.char), palette(a.pal_file)
    im = sheet_image(ch, pal, a.pal, a.cols)
    im.resize((im.width * a.zoom, im.height * a.zoom), 0).save(a.out)
    print(a.out, im.size, f"{ch.bpp}bpp linear {ch.linear} map {ch.mapping:#x} {ch.w}x{ch.h} tiles {ch.tiles}")


def cmd_screen(a):
    ch, (pal, _) = Char(a.char), palette(a.pal_file)
    d = Path(a.screen).read_bytes()
    p, _s = blocks(d)[b"NRCS"]
    w, h, mode, size = struct.unpack_from("<HHII", d, p + 8)
    im = Image.new("RGB", (w, h))
    affine = mode >> 16 == 1 and size == w * h // 64
    for i in range(w * h // 64):
        e = d[p + 20 + i] if affine else struct.unpack_from("<H", d, p + 20 + i * 2)[0]
        t, hf, vf, pn = (e, 0, 0, 0) if affine else (e & 0x3FF, e >> 10 & 1, e >> 11 & 1, e >> 12)
        for y in range(8):
            for x in range(8):
                v = ch.tile(t, 7 - x if hf else x, 7 - y if vf else y)
                c = v + (pn * 16 if ch.bpp == 4 else 0)
                im.putpixel((i % (w // 8) * 8 + x, i // (w // 8) * 8 + y), pal[c % len(pal)])
    im.save(a.out)
    print(a.out, im.size)


def cmd_info(a):
    for f in a.files:
        d = Path(f).read_bytes()
        b = blocks(d)
        s = f"{f} {d[:4]} " + " ".join(f"{k.decode()}:{v[1]:X}" for k, v in b.items())
        if b"RAHC" in b:
            c = Char(f)
            s += f" {c.bpp}bpp {'linear' if c.linear else 'tiled'} map {c.mapping:#x} {c.w}x{c.h} tiles {c.tiles}"
        if b"KBEC" in b:
            c, lab, m = cells(f)
            s += f" cells {len(c)} map {m} labels {lab[:4]}"
        print(s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("info")
    p.add_argument("files", nargs="+")
    p.set_defaults(fn=cmd_info)
    for name, extra, fn in (("sheet", [], cmd_sheet), ("cells", ["cell"], cmd_cells), ("screen", ["screen"], cmd_screen)):
        p = sp.add_parser(name)
        p.add_argument("char")
        p.add_argument("pal_file")
        for e in extra:
            p.add_argument(e)
        p.add_argument("out")
        p.add_argument("--pal", type=int, default=0)
        p.add_argument("--cols", type=int, default=32)
        p.add_argument("--zoom", type=int, default=1 if name == "sheet" else 2)
        p.set_defaults(fn=fn)
    a = ap.parse_args()
    a.fn(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
