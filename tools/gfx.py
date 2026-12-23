"""gfx.py: draws the English labels over the game's own pictures (rows: gfx/labels.tsv; survey: docs/re/graphics.md).

    python -X utf8 tools/gfx.py preview [--out DIR]    original beside English, per set -> work/gfx/en/*.png
    python -X utf8 tools/gfx.py check                  every row of the survey has a label, all of them fit

build.py calls apply(files, arm9): pictures are made at build time from the dump, the fonts under fonts/ and
tbl/font_plate.txt, so no game art is in the repo. Every label is written into its own tiles only, and put() raises
if a cell drawn again afterwards differs from the picture meant (shared tile, text outside its window)."""
import argparse
import functools
import struct
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
import nitro_gfx as g  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LABELS = ROOT / "gfx" / "labels.tsv"
PLATE_FONT = ROOT / "tbl" / "font_plate.txt"
DISPLAY = ROOT / "fonts" / "LilitaOne-Regular.ttf"
LOGO = ROOT / "fonts" / "NewRocker-Regular.ttf"
ARM9 = "arm9"  # the set inside the ARM9: offsets in repack.EMBEDDED


class GfxError(ValueError):
    pass


# --- text as a mask ---------------------------------------------------------------------------------------------------

@functools.cache
def letters():
    out, rows = {}, None
    for line in PLATE_FONT.read_text(encoding="utf-8").splitlines():
        if line.startswith("= "):
            rows = out.setdefault(line[2:], [])
        elif rows is not None and line:
            rows.append(line)
    for ch, r in out.items():
        if len(r) != 10 or len({len(x) for x in r}) != 1:
            raise GfxError(f"font_plate.txt {ch}: {len(r)} rows, widths {sorted({len(x) for x in r})}")
    return out


def pixel_text(text, tight=False):
    """-> L mask, 10 rows high. tight: the narrow forms of letters that have one"""
    f = letters()
    if tight:
        f = {k: f.get(k + " narrow", v) for k, v in f.items()}
    if set(text) - set(f) - {" "}:
        raise GfxError(f"no plate letter for {sorted(set(text) - set(f))} in {text!r}")
    cols = []
    for ch in text:
        cols += [""] * 3 if ch == " " else [*map("".join, zip(*f[ch])), ""]
    im = Image.new("L", (len(cols) - 1, 10))
    for x, c in enumerate(cols):
        for y, v in enumerate(c):
            if v == "#":
                im.putpixel((x, y), 255)
    return im


def font_text(text, path, size, xscale=1.0, gap=0):
    """TrueType text without smoothing: drawn 8 times as large, then a pixel is ink if at least half of it is covered.
    -> (mask cut to its ink on the left and right, baseline row)"""
    k = 8
    font = ImageFont.truetype(str(path), size * k)
    up, down = font.getmetrics()
    x, w = 0, int(font.getlength(text) + (abs(gap) * k + k) * len(text)) + 4 * k
    im = Image.new("L", (w, up + down))
    d = ImageDraw.Draw(im)
    for i, ch in enumerate(text):
        d.text((x + k, 0), ch, 255, font)
        pair = text[i:i + 2]
        x += font.getlength(pair) - font.getlength(pair[1:]) + gap * k
    im = im.crop((im.getbbox()[0], 0, im.getbbox()[2], im.height))
    im = im.resize((max(1, round(im.width * xscale / k)), round(im.height / k)), Image.Resampling.BOX)
    return im.point(lambda v: 255 if v >= 128 else 0), round(up / k)


def grown(mask, pad, *steps):
    """The mask with an edge of `pad` empty pixels, dilated: each step "3" is a pixel all round, (dx, dy) a shifted copy."""
    im = Image.new("L", (mask.width + 2 * pad, mask.height + 2 * pad))
    im.paste(mask, (pad, pad))
    for s in steps:
        im = im.filter(ImageFilter.MaxFilter(3)) if s == "3" else ImageChops.lighter(im, moved(im, *s))
    return im


def moved(im, dx, dy):
    out = Image.new("L", im.size)
    out.paste(im, (dx, dy))
    return out


def ink(im, mask, at, value):
    """Set the mask's pixels of the index picture to `value` (a number, or a function of (x, y) in the mask)."""
    m = mask.load()
    for y in range(mask.height):
        for x in range(mask.width):
            if m[x, y]:
                p = at[0] + x, at[1] + y
                if not (0 <= p[0] < im.width and 0 <= p[1] < im.height):
                    raise GfxError(f"text leaves its cell at {p}")
                im.putpixel(p, value(x, y) if callable(value) else value)


# --- one set: tiles and cells -----------------------------------------------------------------------------------------

class Set:
    def __init__(self, char, cell, name):
        self.name, self.char, self.cell = name, bytearray(char), bytearray(cell)
        p, _s = g.blocks(char)[b"RAHC"]
        _h, w, fmt, mapping, kind, size, off = struct.unpack_from("<HHIIIII", char, p + 8)
        if fmt != 3 or mapping != 0x200010:
            raise GfxError(f"{name}: not 4bpp with 128K mapping")
        self.linear, self.at, self.size = bool(kind & 0xFF), p + 8 + off, size
        p, _s = g.blocks(cell)[b"KBEC"]
        n, attr, doff, _m = struct.unpack_from("<HHII", cell, p + 8)
        base, step = p + 8 + doff, 16 if attr & 1 else 8
        self.objs = []  # per cell [(offset of the object, x, y, w, h, tile, hflip, vflip)], top first
        for i in range(n):
            cnt, _a, o = struct.unpack_from("<HHI", cell, base + i * step)
            row = []
            for k in range(cnt):
                q = base + n * step + o + k * 6
                a0, a1, a2 = struct.unpack_from("<HHH", cell, q)
                x, y = a1 & 0x1FF, a0 & 0xFF
                ow, oh = g.SIZES[a0 >> 14, a1 >> 14]
                row.append((q, x - 512 if x > 255 else x, y - 256 if y > 127 else y, ow, oh, a2 & 0x3FF,
                            a1 >> 12 & 1, a1 >> 13 & 1))
            self.objs.append(row)
        self.users = {}
        for i, row in enumerate(self.objs):
            for o in row:
                self.users.setdefault(o[5], set()).add(i)

    def where(self, tile, w, x, y):
        """-> (byte, high nibble?) of a pixel of an object of width w"""
        i = tile * 256 + (y * w + x if self.linear else (y // 8 * (w // 8) + x // 8) * 64 + y % 8 * 8 + x % 8)
        if i >= self.size * 2:
            raise GfxError(f"{self.name}: tile {tile} ends after the file")
        return self.at + i // 2, i & 1

    def get(self, *a):
        b, hi = self.where(*a)
        return self.char[b] >> 4 if hi else self.char[b] & 15

    def set(self, tile, w, x, y, v):
        b, hi = self.where(tile, w, x, y)
        self.char[b] = self.char[b] & 0x0F | v << 4 if hi else self.char[b] & 0xF0 | v

    def box(self, cell):
        o = self.objs[cell]
        x, y = min(o[1] for o in o), min(o[2] for o in o)
        return x, y, max(a[1] + a[3] for a in o) - x, max(a[2] + a[4] for a in o) - y

    def draw(self, cell, skip=()):
        """The cell as a picture of colour numbers (palette rows ignored); objects with a tile in `skip` left out."""
        x0, y0, w, h = self.box(cell)
        im = Image.new("L", (w, h))
        px = im.load()
        for _q, x, y, ow, oh, t, hf, vf in reversed(self.objs[cell]):
            if t in skip:
                continue
            for j in range(oh):
                for i in range(ow):
                    v = self.get(t, ow, ow - 1 - i if hf else i, oh - 1 - j if vf else j)
                    if v:
                        px[x - x0 + i, y - y0 + j] = v
        return im

    def own(self, cells):
        """Tiles that no other cell uses"""
        return {o[5] for o in self.objs[cells[0]] if self.users[o[5]] <= set(cells)}

    def put(self, cells, im, under=None):
        """Write a picture into the tiles that only these cells have, then draw them again and compare. Where it equals
        `under`, what the other tiles of the cell show, the tiles become transparent: a cell that shares them may have
        something else there."""
        x0, y0, _w, _h = self.box(cells[0])
        for _q, x, y, ow, oh, t, hf, vf in self.objs[cells[0]]:
            if t in self.own(cells):
                if hf or vf:
                    raise GfxError(f"{self.name} {cells}: flipped tile")
                for j in range(oh):
                    for i in range(ow):
                        p = x - x0 + i, y - y0 + j
                        v = im.getpixel(p)
                        self.set(t, ow, i, j, 0 if under and v == under.getpixel(p) else v)
        diff = ImageChops.difference(self.draw(cells[0]), im).getbbox()
        if diff:
            raise GfxError(f"{self.name} {cells}: the text leaves its window (or a tile is shared): {diff}")

    def move(self, cell, k, x):
        """Put object k of a cell at x."""
        o = self.objs[cell][k]
        a1 = struct.unpack_from("<H", self.cell, o[0] + 2)[0]
        struct.pack_into("<H", self.cell, o[0] + 2, a1 & 0xFE00 | x & 0x1FF)
        self.objs[cell][k] = (o[0], x, *o[2:])


# --- label classes: each takes (set, [(cells, text)]) -----------------------------------------------------------------

INK, EDGE, PAPER = 1, 14, (4, 6, 7)  # colour numbers of the button plates: letters, outline, the plate itself


def bare(pictures, area):
    """The plate under a class of labels: per pixel the commonest colour that is no lettering; where every label has
    lettering, the commonest plate colour of that row."""
    x0, y0, x1, y1 = area
    im = pictures[0].copy()
    for y in range(y0, y1):
        row = [[v for p in pictures if (v := p.getpixel((x, y))) in PAPER] for x in range(x0, x1)]
        flat = [v for c in row for v in c]
        new = [max(set(c or flat), key=(c or flat).count) for c in row]
        for x, v in enumerate(new, x0):  # a colour that stands alone in its row is the rim of a stroke all labels share
            im.putpixel((x, y), v if new.count(v) > 2 else max(set(new), key=new.count))
    return im


def plates(s, rows, area):
    """Button plates; `area` = the inside of the plate's frame."""
    under = bare([s.draw(c[0]) for c, _t in rows], area)
    for cells, text in rows:
        im = s.draw(cells[0])
        im.paste(under.crop(area), area[:2])
        m = pixel_text(text)
        if m.width + 2 > area[2] - area[0]:
            m = pixel_text(text, tight=True)
        x = area[0] + (area[2] - area[0] - m.width) // 2
        if m.width + 1 > area[2] - area[0]:  # the outline may touch the dark line of the frame on one side
            raise GfxError(f"{s.name} {text!r}: {m.width + 1} px, the plate holds {area[2] - area[0]}")
        y = area[1] + 5  # one baseline for all: the plates stand side by side
        ink(im, grown(m, 2, "3", (0, 1)), (x - 2, y - 2), EDGE)
        ink(im, m, (x, y), INK)
        s.put(cells, im)


def title(s, rows, _area):
    """The big buttons of the title screen: letters with a thick edge down to the right, over a shared plate."""
    for cells, text in rows:
        own = s.own(cells)
        im = s.draw(cells[0], own)
        plate = im.copy()
        x0 = s.box(cells[0])[0]
        windows = [(o[1] - x0, o[1] - x0 + o[3]) for o in s.objs[cells[0]] if o[5] in own]
        lo, hi = min(a for a, _b in windows), max(b for _a, b in windows)
        lo, hi = max(lo, 3), min(hi, 157)
        for scale in (1.0, 0.96, 0.92, 0.88, 0.84, 0.8, 0.78):
            m, base = font_text(text, DISPLAY, 20, scale, 1)
            if m.width + 5 <= hi - lo:
                break
        else:
            raise GfxError(f"{text!r}: {m.width + 5} px, its window holds {hi - lo}")
        at = min(max(80 - (m.width + 1) // 2, lo + 2), hi - m.width - 3), 21 - base  # the middle of the plate
        ink(im, grown(m, 3, "3", (1, 1), (1, 1)), (at[0] - 3, at[1] - 3), EDGE)
        low = ImageChops.subtract(m, moved(m, -1, -1))  # pixels at a right or lower rim
        ink(im, m, at, lambda x, y: 0xB if y + at[1] > 16 else 3)
        ink(im, low, at, 8)
        s.put(cells, im, plate)


BANNER = [0xA] * 5 + [8] * 3 + [7] * 3 + [8] * 3 + [0xA] * 20  # letter colours from the top row down


def lettering(im, m, at, top):
    ink(im, moved(grown(m, 4, "3"), 1, 2), (at[0] - 4, at[1] - 4), 1)
    ink(im, grown(m, 4, "3", (0, 1)), (at[0] - 4, at[1] - 4), 0xD)
    ink(im, grown(m, 4, "3"), (at[0] - 4, at[1] - 4), 0xF)
    ink(im, m, at, lambda _x, y: BANNER[y - top])


def banners(s, rows, _area):
    """Quest Start / Clear / Failed. "Quest" is one picture in all three (tiles 218 and 226), the second word has its own
    tiles and starts at the middle of the screen; 250 is a blank that fills the rest of the line. Failed has only 64 px,
    which sets the width of the letters."""
    words = {59: [(234, 64), (242, 64)], 60: [(254, 64), (262, 32)], 61: [(266, 64)]}
    places = {59: [], 60: [(218, -128), (226, -64), (254, 0), (262, 64), (250, 96), (250, -128)],
              61: [(218, -128), (226, -64), (266, 0), (250, 64), (250, 96)]}

    def write(tiles, word, right):
        im = Image.new("L", (sum(w for _t, w in tiles), 32), 0xC)
        m, base = font_text(word, DISPLAY, 28, 0.72, 1)
        # the space between the words stands right of the middle: "Quest" is the longer word of Start and Clear
        x = im.width - right - m.width if right else min(8, im.width - 3 - m.width)
        lettering(im, m, (x, 24 - base), base - 21)
        at = 0
        for tile, w in tiles:
            for y in range(32):
                for x in range(w):
                    s.set(tile, w, x, y, im.getpixel((at + x, y)))
            at += w

    write([(218, 64), (226, 64)], "Quest", 3)
    for (cell,), text in rows:
        write(words[cell], text.split()[1], 0)
        todo = list(places[cell])
        for k, o in enumerate(s.objs[cell]):
            x = next((p for p in todo if p[0] == o[5]), None)
            if x:
                todo.remove(x)
                s.move(cell, k, x[1])
        if todo:
            raise GfxError(f"BattleSprite {cell}: no object for {todo}")


def turn(s, rows, _area):
    """Opponent's turn, with 3, 2 and 1 dots"""
    for (cells, text), n in zip(rows, (3, 2, 1)):
        im = s.draw(cells[0])
        for y in range(4, 20):
            for x in range(2, 90):
                im.putpixel((x, y), 2)
        word, dots = pixel_text(text.rstrip(".")), pixel_text("." * n)
        for m, x in ((word, 5), (dots, 5 + word.width + 2)):
            ink(im, grown(m, 2, "3", (0, 1)), (x - 2, 4), 0xB)
            ink(im, m, (x, 6), lambda _x, y: 1 if y < 5 else 3)
        s.put(cells, im)


def deploy(s, rows, _area):
    """The long bar of the party screen; three cells of one set of tiles, one with swords beside the text"""
    for cells, text in rows:
        tiles = {o[5] for o in s.objs[cells[0]]}
        im = s.draw(cells[0])
        for y in range(1, 15):
            for x in range(1, 105):
                im.putpixel((x, y), 0xD)
        m = pixel_text(text)
        at = (106 - m.width) // 2, 3
        ink(im, grown(m, 2, "3"), (at[0] - 2, at[1] - 2), 0xB)
        ink(im, m, at, 0xC)
        if not all(s.users[t] <= set(cells) for t in tiles):
            raise GfxError("deploy bar: shared tiles")
        s.put(cells, im)


def keys(s, rows, _area):
    """The word keys of the drawn keyboard (tiles 189, 191), in the look of its English neighbours Space and Default"""
    for (_cells, text), tile in zip(rows, (189, 191)):
        im = Image.new("L", (32, 16), 5)
        m = pixel_text(text)
        x = (33 - m.width) // 2
        ink(im, moved(grown(m, 1), 1, 1), (x - 1, 1), 3)
        ink(im, m, (x, 2), 4)
        for y in range(16):
            for x in range(32):
                s.set(tile, 32, x, y, im.getpixel((x, y)))


CLASSES = {"small": (plates, (18, 3, 46, 21)), "yesno": (plates, (2, 3, 54, 21)), "battle": (plates, (2, 3, 38, 21)),
           "shop48": (plates, (2, 3, 46, 21)), "shop56": (plates, (2, 3, 54, 21)), "title": (title, None),
           "banner": (banners, None), "turn": (turn, None), "deploy": (deploy, None), "keys": (keys, None)}


# --- title logo: a 256x256 background, 8bpp ---------------------------------------------------------------------------

LOGO_FILES = [f"gra/bg/TitleLogo.{x}" for x in ("NCGR", "NSCR", "NCLR")]
KATAKANA = 0, 40, 256, 122  # the big lettering lies in here; the small TACTICAL GUILD starts below


class Logo:
    def __init__(self, files):
        self.char, self.screen, pal = (bytearray(files[n]) for n in LOGO_FILES)
        p, _s = g.blocks(self.char)[b"RAHC"]
        size, off = struct.unpack_from("<II", self.char, p + 8 + 16)
        self.at, self.tiles = p + 8 + off, size // 64
        self.map = g.blocks(self.screen)[b"NRCS"][0] + 8 + 12
        p, _s = g.blocks(pal)[b"TTLP"]
        start = p + 8 + struct.unpack_from("<I", pal, p + 20)[0]
        self.pal = [tuple((v >> s & 31) * 255 // 31 for s in (0, 5, 10))
                    for v in struct.unpack_from("<256H", pal, start)]

    def picture(self):
        im = Image.new("L", (256, 256))
        for i in range(1024):
            v = struct.unpack_from("<H", self.screen, self.map + i * 2)[0]
            t = Image.frombytes("L", (8, 8), bytes(self.char[self.at + (v & 0x3FF) * 64:][:64]))
            t = t.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if v & 0x400 else t
            t = t.transpose(Image.Transpose.FLIP_TOP_BOTTOM) if v & 0x800 else t
            im.paste(t, (i % 32 * 8, i // 32 * 8))
        return im

    def write(self, im):
        bits = struct.unpack_from("<H", self.screen, self.map)[0] & 0xF000
        seen = {}
        for i in range(1024):
            x, y = i % 32 * 8, i // 32 * 8
            t = im.crop((x, y, x + 8, y + 8)).tobytes()
            n = seen.setdefault(t, len(seen))
            struct.pack_into("<H", self.screen, self.map + i * 2, bits | n)
        if len(seen) > self.tiles:
            raise GfxError(f"logo needs {len(seen)} tiles, the file has {self.tiles}")
        self.char[self.at:self.at + self.tiles * 64] = b"".join(seen).ljust(self.tiles * 64, b"\0")


ROOT_X, ROOT_Y = (46, 86), (84, 110)  # where the katakana hid the root of the big lower feather, on both sides


def wings(lg):
    """The logo without the katakana. The wings are symmetric, so what it covered comes from the other side. The root of
    the big lower feather was covered on both: there its visible part goes on towards the middle, rising. The white glow
    stays only within 4 px of a feather."""
    old = lg.picture()
    px, pal, empty = old.load(), lg.pal, old.getpixel((0, 0))

    def white(v):
        return v != empty and min(pal[v]) >= 225

    def feather(v):  # not the brown fringe where the black edge of the letters met a feather
        return v != empty and pal[v][0] >= 200 and pal[v][0] - pal[v][2] >= 24

    im, (x0, y0, x1, y1) = old.copy(), KATAKANA
    holes = set()
    for y in range(y0, y1):
        for x in range(x0, x1):
            if px[x, y] != empty and not feather(px[x, y]):
                m = px[255 - x, y]
                im.putpixel((x, y), m if feather(m) else px[x, y] if white(px[x, y]) else empty)
                if not feather(m) and not white(px[x, y]):
                    holes.add((x, y))
    known = im.copy()
    for x, y in holes:
        u = min(x, 255 - x) - ROOT_X[0]
        if 0 <= u <= ROOT_X[1] - ROOT_X[0] and ROOT_Y[0] <= y <= ROOT_Y[1]:
            v = known.getpixel((ROOT_X[0] - u // 3, min(y + u // 4, ROOT_Y[1])))
            if feather(v):
                im.putpixel((x, y), v)
    glow = Image.new("L", im.size)
    glow.putdata([255 if feather(v) else 0 for v in im.tobytes()])
    glow = glow.filter(ImageFilter.MaxFilter(9))
    paper = max(set(px[x, y] for x in range(256) for y in range(y0, y1) if px[x, y] != empty), key=lambda v: min(pal[v]))
    for y in range(y0, y1):
        for x in range(x0, x1):
            if (x, y) in holes and im.getpixel((x, y)) == empty and glow.getpixel((x, y)):
                im.putpixel((x, y), paper)
            elif white(im.getpixel((x, y))) and not glow.getpixel((x, y)):
                im.putpixel((x, y), empty)
    return im


def enclosed(mask):
    """The spots of a mask's background that the mask closes in on all sides"""
    out = mask.point(lambda v: 255 if v else 0)
    ImageDraw.floodfill(out, (0, 0), 255)
    return ImageChops.invert(out)


def logo(files, text):
    """The English goes in front of the wings. It takes the row-by-row blue of the original letters, with their grey rim
    and black edge."""
    lg = Logo(files)
    old, im = lg.picture(), wings(lg)
    px, pal, empty = old.load(), lg.pal, old.getpixel((0, 0))
    counts = old.histogram()
    used = [v for v in range(256) if counts[v]]
    near = lambda c: min(used, key=lambda v: sum((a - b) ** 2 for a, b in zip(pal[v], c)))  # noqa: E731
    black, rim = near((0, 0, 16)), near((206, 206, 214))
    y0, y1 = KATAKANA[1::2]
    blue = {}
    for y in range(y0, y1):
        row = [v for x in range(256) if (v := px[x, y]) != empty and pal[v][2] - pal[v][0] >= 50]
        blue[y] = max(set(row), key=row.count) if row else blue.get(y - 1)
    for y in range(y1, y0, -1):
        blue[y - 1] = blue[y - 1] if blue[y - 1] is not None else blue.get(y)
    parts = []
    for word, size, scale, base in zip(text.split(), (50, 34), (1.0, 1.1), (88, 115)):
        m, b = font_text(word, LOGO, size, scale, 1)
        parts.append((m, ((256 - m.width) // 2, base - b)))
    block = Image.new("L", im.size)
    for m, at in parts:
        block.paste(255, at, m)
    # black edge of 4 px, with the gaps between the letters closed
    edge = block.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.MinFilter(7))
    ink(im, ImageChops.lighter(edge, enclosed(edge)), (0, 0), black)
    row = []
    for y in range(y1):  # holes that the katakana covered, between two letters or just below them
        row = [x for x in range(256) if edge.getpixel((x, y))] or row
        for x in range(row[0], row[-1]) if row else ():
            if im.getpixel((x, y)) == empty and px[x, y] != empty:
                im.putpixel((x, y), black)
    ink(im, block.filter(ImageFilter.MaxFilter(3)), (0, 0), rim)
    for m, at in parts:  # each word gets the whole run of colours, rows 68 to 117 of the original
        _l, top, _r, bottom = m.getbbox()
        ink(im, m, at, lambda _x, y: blue[68 + (y - top) * 49 // (bottom - top)])
    lg.write(im)
    if ImageChops.difference(lg.picture(), im).getbbox():
        raise GfxError("logo: tiles and picture differ")
    files[LOGO_FILES[0]], files[LOGO_FILES[1]] = bytes(lg.char), bytes(lg.screen)


# --- all of it --------------------------------------------------------------------------------------------------------

def rows():
    """gfx/labels.tsv -> [(set, [cells], class, text)]"""
    out = []
    for n, line in enumerate(LABELS.read_text(encoding="utf-8").splitlines(), 1):
        if line and line[0] != "#":
            c = line.split("\t")
            if len(c) != 4:
                raise GfxError(f"labels.tsv:{n}: {len(c)} columns")
            out.append((c[0], [int(x) for x in c[1].split(",")] if c[1] != "-" else [], c[2], c[3]))
    return out


def load(files, arm9, name):
    if name == ARM9:
        import repack
        (a, n, *_), (b, m, *_) = repack.EMBEDDED["NCGR"], repack.EMBEDDED["NCER"]
        return Set(bytes(arm9[a:a + n]), bytes(arm9[b:b + m]), name)
    ext = "NCBR" if name == "BattleSprite" else "NCGR"
    return Set(files[f"gra/{name}.{ext}"], files[f"gra/{name}.NCER"], name)


def store(files, arm9, s):
    if s.name == ARM9:
        import repack
        a, n, *_ = repack.EMBEDDED["NCGR"]
        arm9[a:a + n] = s.char
        return
    ext = "NCBR" if s.name == "BattleSprite" else "NCGR"
    files[f"gra/{s.name}.{ext}"], files[f"gra/{s.name}.NCER"] = bytes(s.char), bytes(s.cell)


def apply(files, arm9):
    """Draw every label. files: {path in the ROM: bytes} and arm9 (bytearray, unpacked) are changed in place."""
    todo = {}
    for name, cells, cls, text in rows():
        if cls == "logo":
            logo(files, text)
        else:
            todo.setdefault(name, {}).setdefault(cls, []).append((cells, text))
    for name, classes in todo.items():
        s = load(files, arm9, name)
        for cls, labels in classes.items():
            fn, area = CLASSES[cls]
            fn(s, labels, area)
        store(files, arm9, s)
    return sum(len(v) for c in todo.values() for v in c.values())


def dump():
    import ndspy.rom
    import repack
    from unpack import walk
    rom = ndspy.rom.NintendoDSRom.fromFile(str(repack.ROM))
    return ({n: bytes(rom.files[i]) for n, i in walk(rom.filenames) if n.startswith("gra/")},
            bytearray(repack.arm9_unpack(rom)))


def preview(out):
    """One sheet per set: each label's cells, Japanese above English, twice as large."""
    out.mkdir(parents=True, exist_ok=True)
    files, arm9 = dump()
    old = {n: load(files, arm9, n) for n in dict.fromkeys(r[0] for r in rows()) if n != "bg/TitleLogo"}
    pals = {}
    for n in old:
        p = out / f"{n}.pal"
        import repack
        a, m, *_ = repack.EMBEDDED["NCLR"]
        p.write_bytes(bytes(arm9[a:a + m]) if n == ARM9 else files[f"gra/{n}.NCLR"])
        pals[n] = g.palette(p)[0]
        p.unlink()
    was = Logo(files).picture()
    print(apply(files, arm9), "labels")
    both, lg = Image.new("RGB", (512, 120)), Logo(files)
    for x, p in (0, was), (256, lg.picture()):
        p.putpalette([c for v in lg.pal for c in v])
        both.paste(p.convert("RGB").crop((0, 30, 256, 150)), (x, 0))
    both.resize((1536, 360), 0).save(out / "TitleLogo.png")
    for n, was in old.items():
        now, tiles = load(files, arm9, n), []
        for name, cells, _c, _t in rows():
            for c in cells if name == n else []:
                tiles.append([colour(s, c, pals[n]) for s in (was, now)])
        x = y = high = 0
        sheet = Image.new("RGB", (1040, 4000), (30, 30, 30))
        for a, b in tiles:
            w, h = max(a.width, b.width), a.height + b.height + 2
            if x + w > 520:
                x, y, high = 0, y + high + 6, 0
            sheet.paste(a.resize((a.width * 2, a.height * 2), 0), (x * 2, y * 2))
            sheet.paste(b.resize((b.width * 2, b.height * 2), 0), (x * 2, (y + a.height + 2) * 2))
            x, high = x + w + 6, max(high, h)
        sheet.crop((0, 0, 1040, (y + high) * 2)).save(out / f"{n}.png")


def colour(s, cell, pal):
    """The cell in its real colours"""
    x0, y0, w, h = s.box(cell)
    im = Image.new("RGB", (w, h), (70, 90, 140))
    for q, x, y, ow, oh, t, hf, vf in reversed(s.objs[cell]):
        row = struct.unpack_from("<H", s.cell, q + 4)[0] >> 12
        for j in range(oh):
            for i in range(ow):
                v = s.get(t, ow, ow - 1 - i if hf else i, oh - 1 - j if vf else j)
                if v:
                    im.putpixel((x - x0 + i, y - y0 + j), pal[(row * 16 + v) % len(pal)])
    return im


def check():
    """Every row of the survey in docs/re/graphics.md is drawn (gfx/labels.tsv, same English) and marked `done`, or marked
    `kept Japanese`; all labels fit. -> list of problems"""
    drawn = {}
    for name, cells, _cls, text in rows():
        for c in cells or [0]:
            drawn.setdefault((name, c), []).append(text)
    bad, n = [], 0
    for line in (ROOT / "docs" / "re" / "graphics.md").read_text(encoding="utf-8").splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) != 6 or not c[0].startswith(("gra/", "ARM9")):
            continue
        n += 1
        name = ARM9 if c[0].startswith("ARM9") else c[0][4:].rsplit(".", 1)[0]
        for cell in [0] if c[1] == "screen" else map(int, c[1].split(",")):
            if c[5] != "kept Japanese" and not any(t in c[4] for t in drawn.get((name, cell), [])):
                bad.append(f"{name} {cell}: survey says {c[4]!r}, gfx/labels.tsv {drawn.get((name, cell))}")
        if c[5] not in ("done", "kept Japanese"):
            bad.append(f"{name} {c[1]}: status {c[5]!r}")
    if not n:
        bad.append("no survey rows found")
    files, arm9 = dump()
    print(f"{n} survey rows, {apply(files, arm9)} labels drawn, {len(bad)} problems")
    return bad


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["preview", "check"])
    ap.add_argument("--out", type=Path, default=ROOT / "work" / "gfx" / "en")
    a = ap.parse_args()
    if a.cmd == "preview":
        preview(a.out)
    else:
        problems = check()
        print("\n".join(problems[:40]))
        sys.exit(1 if problems else 0)
