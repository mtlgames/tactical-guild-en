"""engine.py: the English text engine (docs/re/engine.md): font, string pool, code patches (asm/engine.asm).

    python -X utf8 tools/engine.py widths [TEXT]     # advance width of every ASCII glyph, or the width of TEXT
    python -X utf8 tools/engine.py expand ROM ADDR   # a string in the ARM9 of a build, tokens resolved

How English gets into places sized for Japanese: a text that fits is stored as it is. A longer one goes to the pool and
its place holds a 3-byte token (01 a b); the game's character reader, which both measures and draws, follows it. In a
printf format only the text between the %-fields is moved, so the formatted result stays short too."""
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import repack  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ASM = ROOT / "asm" / "engine.asm"
ART = ROOT / "tbl" / "font_en.txt"
ARMIPS = ROOT / "tools" / "armips" / "armips.exe"

BASE = 0x02000000
ARENA = 0x020DC440      # end of the game's BSS: start of the main heap in the original
AUTOLOAD_LIST = 0xC7620  # file offset; the autoload blocks' data stands before it
PARAMS = 0xB9C          # module parameters: list start, list end, data start, BSS start, BSS end, compressed end
CODE_ROOM = 0x1000      # generous size of the assembled code, to place the block before assembling it
FIRST, BASE_DIGITS = 0x26, 89
FIELD = re.compile(rb"%%|%[-+ 0#]*\d*(?:\.\d+)?[a-zA-Z]")

SPACE = 0xA0  # the space of English text; 20 stays 6 px wide, for numbers padded by printf
THIN = 0xA1   # a blank of 1 px: with SPACE it reaches any column, so [t37] in a text starts its value at pixel 37
HYPHEN, U_UMLAUT = 0xA2, 0xA3  # the hyphen of English text; 2D is the minus of printf, as wide as a digit
TAB = re.compile(r"\[t(\d+)\]")
CODES = {" ": SPACE, "-": HYPHEN, "ü": U_UMLAUT, "＇": b"\x81\x66",  # ＇ is the ’ of the keyboard, 12 px wide
"—": 0x5E, "é": 0x60, "“": 0x22, "”": 0x22, "‘": 0x27, "’": 0x27, "…": b"..."}
# full-width ， ； ＿ （ ） ［ ］ ＜ ＞ ￥ ＊ ＠ and the kanji 遷 汎: no text of the game has them, so the new glyphs take their places;
# so do ゛ ゜, which only the kana keyboard had
DONORS = (0x8143, 0x8147, 0x814A, 0x814B, 0x8151,0x8169, 0x816A, 0x816D, 0x816E, 0x8183, 0x8184, 0x818F, 0x8196, 0x8197,
          0x914A, 0x94C4)
FULL = 12  # advance of every two-byte character


class EngineError(ValueError):
    pass


# --- font -------------------------------------------------------------------------------------------------------------

def art():
    """tbl/font_en.txt -> {code: (rows, advance or None)}"""
    out, rows = {}, None
    for line in ART.read_text(encoding="utf-8").splitlines():
        if line.startswith("= "):
            code, _ch, *rest = line[2:].split()
            rows = []
            out[int(code, 16)] = (rows, int(rest[1]) if rest else None)
        elif rows is not None and len(rows) < 11 and set(line) <= set("#.") and line:
            rows.append(line)
    for code, (rows, _a) in out.items():
        if len(rows) != 11 or len({len(r) for r in rows}) != 1:
            raise EngineError(f"font_en.txt {code:02X}: {len(rows)} rows, widths {sorted({len(r) for r in rows})}")
    return out


def glyph_rows(raw):
    bits = "".join(f"{x:08b}" for x in raw)
    return [bits[r * 11:r * 11 + 11].replace("0", ".").replace("1", "#") for r in range(11)]


def glyph_raw(rows, size):
    bits = "".join(r.ljust(11, ".") for r in rows).replace(".", "0").replace("#", "1").ljust(size * 8, "0")
    return bytes(int(bits[i:i + 8], 2) for i in range(0, size * 8, 8))


def ink(rows):
    cols = [i for r in rows for i, c in enumerate(r) if c == "#"]
    return (min(cols), max(cols) + 1) if cols else (0, 0)


def english_font(raw):
    """The game's font with proportional ASCII -> (font, {byte: advance}); same size, so it stays in its place."""
    f = repack.font_parse(raw)
    size, widths = f["cell"][2], f["widths"][0][2]
    ascii_map = next(v for a, _z, t, v in f["maps"] if t == 1 and a == 0x20)
    pairs = next(v for _a, _z, t, v in f["maps"] if t == 2)  # sorted by code: the game searches it
    donors = [e for e in pairs if e[0] in DONORS]
    if len(donors) != len(DONORS) or f["widths"][0][0] != 0:
        raise EngineError("not the font this was written for")
    new = art()
    for code in new:
        if code < 0x100 and ascii_map[code - 0x20] == 0xFFFF:
            pairs.remove(donors[0])
            pairs.append((0xFF00 + code, donors[0][1]))  # the entry stays, under a code no text has: same table size
            ascii_map[code - 0x20] = donors.pop(0)[1]
        elif code >= 0x100:
            pairs.remove(donors[0])
            g = donors.pop(0)[1]
            pairs.append((code, g))
            f["glyphs"][g], widths[g] = glyph_raw(new[code][0], size), (0, 11, new[code][1])
    pairs.sort()
    for code in [*range(0x21, 0x7F), SPACE, THIN, HYPHEN, U_UMLAUT]:
        g = ascii_map[code - 0x20]
        if g == 0xFFFF or chr(code) in "0123456789" and code < 0x80:
            continue
        rows, advance = new.get(code, (glyph_rows(f["glyphs"][g]), None))
        lo, hi = ink(rows)
        f["glyphs"][g] = glyph_raw([r[lo:hi] for r in rows], size)
        widths[g] = (1, hi - lo, advance or hi - lo + 1)
    advance = {c: widths[g][2] for c, g in enumerate(ascii_map, 0x20) if g != 0xFFFF}
    for _a, _z, t, v in f["maps"]:
        gl = ([] if v is ascii_map else v if t == 1 else [g for c, g in v if c < 0xFF00] if t == 2
              else range(v, v + _z - _a + 1))
        if any(widths[g][2] != FULL for g in gl if g != 0xFFFF):
            raise EngineError("a two-byte character is not 12 px wide")
    out = repack.font_build(f)
    if len(out) != len(raw):
        raise EngineError(f"font grew from {len(raw)} to {len(out)} bytes")
    return out, advance


_advance = None


def advances():
    """{byte: advance} of the English font, from the dump."""
    global _advance
    if _advance is None:
        import ndspy.rom
        code = repack.arm9_unpack(ndspy.rom.NintendoDSRom.fromFile(str(repack.ROM)))
        at, size, _p, _b = repack.EMBEDDED["font"]
        _advance = english_font(bytes(code[at:at + size]))[1]
    return _advance


def encode(text):
    """English text -> the build's bytes. A character without a glyph is an error, and so is a column already passed."""
    out = b""
    text, *columns = TAB.split(text)  # text, column, text, column, text ..
    for column, rest in zip(columns[::2], columns[1::2]):
        out += encode(text)
        gap = int(column) - width(out)
        if gap < 0 or b"%" in out:
            raise EngineError(f"[t{column}] in {text!r}: the text before it is {width(out)} px wide or holds a field")
        out += bytes([SPACE] * (gap // 3) + [THIN] * (gap % 3))
        text = rest
    for c in text:
        v = CODES.get(c)
        if v is None:
            v = c.encode("cp932")
            if c in "^`" or len(v) == 1 and v[0] not in advances() and c != "\n":  # their codes show — and é
                raise EngineError(f"no glyph for {c!r}")
        out += bytes([v]) if isinstance(v, int) else v
    return out


def width(raw):
    """Pixels of one line of encoded bytes (without tokens)."""
    adv, w, i = advances(), 0, 0
    while i < len(raw):
        if 0x81 <= raw[i] < 0xA0 or raw[i] >= 0xE0:
            w, i = w + FULL, i + 2
        else:
            w, i = w + adv[raw[i]], i + 1
    return w


def text_width(text):
    return width(encode(text))


# --- string pool --------------------------------------------------------------------------------------------------------

class Pool:
    def __init__(self, first=()):
        """first: texts that always take the first numbers, whether a token uses them or not. Saves hold a copy of the
        unit names, tokens included, so those numbers must not change from one release to the next."""
        self.texts = list(first)
        self.ids = {}  # text -> number
        for n, raw in enumerate(self.texts):
            self.ids.setdefault(raw, n)
        self.moved = []  # (address of the one pointer to it, bytes): strings the character reader never sees

    def token(self, raw):
        if not raw or b"\0" in raw or b"\1" in raw or b"\2" in raw:
            raise EngineError(f"can't go to the pool: {raw!r}")
        if raw not in self.ids:
            self.ids[raw] = len(self.texts)
            self.texts.append(raw)
        n = self.ids[raw]
        if n >= BASE_DIGITS ** 2:
            raise EngineError("the pool is full: more tokens than two digits can number")
        return bytes([1, FIRST + n // BASE_DIGITS, FIRST + n % BASE_DIGITS])

    def fit(self, raw, room, fmt=False):
        """raw as it is when it fits into room bytes, else with its longest parts moved to the pool."""
        if len(raw) <= room:
            return raw
        parts, p = [], 0  # [text, is it a %-field]
        for m in FIELD.finditer(raw) if fmt else ():
            if m.group() != b"%%":
                parts += [[raw[p:m.start()], False], [m.group(), True]]
                p = m.end()
        parts.append([raw[p:], False])
        for part in sorted((x for x in parts if not x[1] and len(x[0]) > 3), key=lambda x: -len(x[0])):
            part[0] = self.token(part[0].replace(b"%%", b"%") if fmt else part[0])
            out = b"".join(x[0] for x in parts)
            if len(out) <= room:
                return out
        raise EngineError(f"{raw!r} doesn't fit into {room} bytes, tokens included")

    def build(self):
        """-> (bytes, [(pointer address, offset in the bytes)])"""
        table, data, ptrs = b"", b"", []
        for raw in self.texts:
            table += struct.pack("<I", len(self.texts) * 4 + len(data))
            data += raw + b"\2"
        out = table + data
        for ptr, raw in self.moved:
            out = repack.align(out)
            ptrs.append((ptr, len(out)))
            out += raw
        return out, ptrs


def expand(code, raw):
    """Bytes of a build with their tokens resolved. code: the build's unpacked ARM9."""
    at = code.find(b"TGEN", AUTOLOAD_LIST)
    if at < 0 or b"\1" not in raw:
        return raw
    block = struct.unpack_from("<I", code, len(code) - 12)[0]  # address of the last autoload block
    pool = struct.unpack_from("<I", code, at + 4)[0] - block + at

    def text(m):
        n = (m[1][0] - FIRST) * BASE_DIGITS + m[1][1] - FIRST
        start = pool + struct.unpack_from("<I", code, pool + n * 4)[0]
        return bytes(code[start:code.index(2, start)])
    return re.sub(rb"\x01([\x26-\x7e]{2})", text, raw)


# --- ARM9 ---------------------------------------------------------------------------------------------------------------

def assemble(code, advance, pool, block):
    """Run asm/engine.asm over an unpacked ARM9 -> (the ARM9 with the hooks in it, our memory block)"""
    with tempfile.TemporaryDirectory(prefix="tgen_") as tmp:  # of its own: builds may run side by side
        work = Path(tmp)
        (work / "arm9.bin").write_bytes(code)
        (work / "adv.bin").write_bytes(bytes(advance.get(i, FULL if i >= 0x80 else 0) for i in range(256)))
        (work / "pool.bin").write_bytes(pool)
        shutil.copy(ASM, work / "engine.asm")
        r = subprocess.run([str(ARMIPS), "engine.asm", "-equ", "BLOCK", f"0x{block:X}"], cwd=work,
                           capture_output=True, text=True)
        if r.returncode or "warning" in r.stdout.lower():
            raise EngineError("armips: " + r.stdout + r.stderr)
        return bytearray((work / "arm9_out.bin").read_bytes()), (work / "block.bin").read_bytes()


def patch(code, pool):
    """Unpacked ARM9 with the texts in place -> the ARM9 with font, engine and pool (still to be packed)."""
    code = bytearray(code)
    at, size, _p, _b = repack.EMBEDDED["font"]
    code[at:at + size], advance = english_font(bytes(code[at:at + size]))
    data, ptrs = pool.build()
    # the start-up code copies the block from behind the other autoload data to its address, upwards: they can't overlap
    block = max(ARENA, BASE + AUTOLOAD_LIST + len(data) + CODE_ROOM + 31 & ~31)
    code, body = assemble(code, advance, data, block)
    if len(body) - len(data) > CODE_ROOM or len(body) % 32:
        raise EngineError(f"engine code is {len(body) - len(data):#x} bytes, block {len(body):#x}")
    for ptr, off in ptrs:
        struct.pack_into("<I", code, ptr - BASE, struct.unpack_from("<I", body, 4)[0] + off)
    entries = bytes(code[AUTOLOAD_LIST:]) + struct.pack("<III", block, len(body), 0)
    code[AUTOLOAD_LIST:] = body + entries
    start = BASE + AUTOLOAD_LIST + len(body)
    struct.pack_into("<II", code, PARAMS, start, start + len(entries))
    return code


def pack(code):
    """Compress and note the packed size where the start-up code looks for it."""
    n = len(repack.arm9_pack(code))
    for _ in range(4):  # the number stands in the part that isn't compressed, so one pass settles it
        struct.pack_into("<I", code, PARAMS + 0x14, BASE + n)
        out = repack.arm9_pack(code)
        if len(out) == n:
            return out
        n = len(out)
    raise EngineError("packed size doesn't settle")


def main():
    a = sys.argv[1:]
    if a[:1] == ["widths"]:
        if a[1:]:
            print(text_width(a[1]))
        else:
            print(" ".join(f"{chr(c) if c < 0x7F else hex(c)}{w}" for c, w in advances().items()))
        return 0
    if a[:1] == ["expand"] and len(a) == 3:
        import ndspy.rom
        code = repack.arm9_unpack(ndspy.rom.NintendoDSRom.fromFile(a[1]))
        at = int(a[2], 16) - BASE
        print(expand(code, bytes(code[at:code.index(0, at)])))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
