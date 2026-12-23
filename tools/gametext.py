"""gametext.py: all text of the game, out of the ROM into script/ and back (docs/re/script-format.md).

    python -X utf8 tools/gametext.py dump     # write script/ from the dump; keeps English that is already there
    python -X utf8 tools/gametext.py check    # phase 4: roundtrip and coverage against the dump, exit 1 on any problem
    python -X utf8 tools/gametext.py stats    # entries and characters per file

Every source has one walk_*() that visits each text place as (id, raw lines, facts) and writes back what the visitor
returns, so reading and writing can't disagree about where the text is."""
import copy
import functools
import json
import re
import struct
import sys
from pathlib import Path

import ndspy.rom

sys.path.append(str(Path(__file__).resolve().parent))
import engine  # noqa: E402
import repack  # noqa: E402
import scenario  # noqa: E402
import tables  # noqa: E402
from unpack import walk  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
ARM9_BOXES = ROOT / "tbl" / "arm9_boxes.tsv"
TYPED_UNITS = 100  # unit 1 and the units from here on (names for hired adventurers) fill the name entry, letter by letter
# messages of the line files that are drawn in another box than the rest of their file
LINE_BOXES = {**{("help", n): "help_wide" for n in range(55, 146)}, ("confirm", 57): "card_error", ("confirm", 68): "card_error"}
BASE = 0x02000000
LINE_RAM = 0x40  # bytes the game keeps per message line and choice label, NUL included
BREAK = "[n]"  # between two lines of an entry
ESCAPE = re.compile(r"\[([0-9A-F]{2})\]")

ALIAS = {"data/jobskill/jobskill.dat": "jobskill", "data/job/jobdata.dat": "job", "data/weapon/weapondata.dat": "weapon",
         "data/protector/protecterdata.dat": "protector", "data/skill/skilldata.dat": "skill",
         "data/item/itemdata.dat": "item", "data/chip/chipdata.dat": "chip", "data/unit/unitdata.dat": "unit",
         "data/quest/questdata.dat": "quest", "data/object/objdata.dat": "object",
         "data/teamunit/team_unit.dat": "teamunit", "data/confirm_message.dat": "confirm",
         "data/help_message.dat": "help", "data/next_message.dat": "next", "data/dead_message.dat": "dead"}
# line files shown in the message box, which types its own copy byte by byte: no tokens. Battle (02045790) always hands
# it three lines
TYPED_LINES = ("data/dead_message.dat",)

# --- ARM9 ------------------------------------------------------------------------------------------------------------

# strings reached through a 32-bit pointer; both ends are real string borders
POINTED = [(0x020B1840, 0x020B2204, "battle"), (0x020B7DEC, 0x020B84C0, "shop"), (0x020B9010, 0x020B9188, "save"),
           (0x020B91DC, 0x020B91F4, "save"), (0x020B9814, 0x020B9E54, "title"), (0x020C7250, 0x020C7270, "save")]
KEYBOARD_STRINGS = (0x020B9D20, 0x020B9D64, 0x020B9DB0, 0x020B9DF4)  # the drawn keyboard; goes with KEYS

# inline arrays: (address, slot bytes, slots, function that copies them to the stack, group)
ARRAYS = [
    (0x0209E7BC, 16, 3, 0x02046298, "range"), (0x0209E7EC, 16, 3, 0x02046298, "target"),
    (0x0209E81C, 16, 3, 0x02046298, "range"), (0x0209E84C, 16, 3, 0x02046298, "target"),
    (0x0209E8C0, 16, 24, 0x02046298, "effect"), (0x0209EA40, 16, 24, 0x02046298, "effect"),
    (0x0209EBC0, 32, 5, 0x0204E3B4, "saveslot"), (0x0209EC60, 32, 5, 0x0204FA70, "saveslot"),
    (0x0209F864, 16, 3, 0x0206D25C, "target"), (0x0209F894, 16, 3, 0x0206D25C, "range"),
    (0x0209F8C4, 16, 5, 0x0206D25C, "category"), (0x0209F914, 16, 5, 0x0206D25C, "category"),
    (0x0209F964, 16, 6, 0x0206D25C, "category"), (0x0209F9C4, 16, 6, 0x0206D25C, "category"),
    (0x0209FA24, 16, 6, 0x0206D25C, "category"), (0x0209FA84, 16, 6, 0x0206D25C, "category"),
    (0x0209FAE4, 16, 24, 0x0206D25C, "effect"), (0x0209FD60, 16, 3, 0x0207A1C4, "range"),
    (0x0209FD90, 16, 3, 0x0207AD38, "target"), (0x0209FDF0, 16, 3, 0x0207A1C4, "target"),
    (0x0209FE50, 16, 3, 0x0207AD38, "range"), (0x0209FE80, 16, 6, 0x0207BCD8, "category"),
    (0x0209FEE0, 16, 24, 0x0207AD38, "effect"), (0x020A0060, 16, 24, 0x0207A1C4, "effect"),
    (0x020A01E0, 32, 88, 0x0207D9DC, "speaker"), (0x020A0F50, 32, 2, 0x0208A0CC, "versus_value"),
    (0x020A0FD4, 32, 3, 0x0208A0CC, "versus_value"), (0x020A1034, 32, 5, 0x0208A0CC, "versus"),
    (0x020A10D4, 32, 5, 0x0208A0CC, "versus"), (0x020A1174, 32, 5, 0x0208A0CC, "versus_value")]
SPEAKERS = 0x020A01E0

# name-entry keys: a blank, then two pages (hiragana, katakana) of 22 rows of 10; the game reads 2 of each 4 bytes
KEYS = [0x020A1244, 0x020A1928]
KEY_CELLS = 441

# (address, bytes, note, address of the pointer, bytes the DS menu takes), MBGameRegistry at 020A227C
UTF16 = [(0x020BAAAC, 0x14, "game name in the Download Play list", 0x020A2284, 48 * 2),
         (0x020BAAC0, 0x34, "game description in the Download Play list", 0x020A2288, 96 * 2)]

# Bytes of the ARM9 data area that hold no text for the player. The leftover scan skips them.
NOT_TEXT = [(0x020A200C,0x020AE500, "library tables: SHA, Unicode/Shift-JIS maps"),
            (0x020AE500, 0x020AF260, "library tables: Shift-JIS/Unicode map, end"),
            (0x020BB018, 0x020C71CC, "graphics and font (repack.EMBEDDED)")]


WIDE = rb"(?:\x81[\x40-\xac]|\x82[\x4f-\xf1]|\x83[\x40-\x96]|[\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc])"
TEXT = re.compile(rb"(?:[\x20-\x7e\n]|" + WIDE + rb")+")


class TextError(ValueError):
    pass


def decode(raw, enc="cp932"):
    """Bytes -> text; what doesn't decode, or wouldn't encode to the same bytes, becomes [XX]."""
    out, i = [], 0
    while i < len(raw):
        for n in ((2, 1) if enc == "cp932" else (2,)):
            part = raw[i:i + n]
            try:
                c = part.decode(enc)
            except UnicodeDecodeError:
                continue
            if len(c) == 1 and c != "[" and (c >= " ") and c.encode(enc) == part:
                out.append(c)
                i += n
                break
        else:
            out.append(f"[{raw[i]:02X}]")
            i += 1
    return "".join(out)


def encode(text, enc="cp932"):
    out, p = b"", 0
    for m in ESCAPE.finditer(text):
        out += text[p:m.start()].encode(enc) + bytes([int(m[1], 16)])
        p = m.end()
    return out + text[p:].encode(enc)


def used(lines):
    """The lines of a fixed set of fields without the empty ones at the end."""
    while lines and not lines[-1]:
        lines = lines[:-1]
    return lines


def join_lines(lines, enc="cp932"):
    return BREAK.join(decode(x, enc) for x in lines)


def split_lines(text, enc="cp932"):
    return [encode(x, enc) for x in text.split(BREAK)]


def cut(raw):
    """A NUL-padded field -> its text; bytes after the first NUL would be lost, so they are an error."""
    t = raw.split(b"\0", 1)[0]
    if raw[len(t):].strip(b"\0"):
        raise TextError(f"bytes after the NUL: {raw.hex(' ')}")
    return t


def pad(ident, lines, count, size, pool=None, fmt=False):
    """Lines -> NUL-padded fields. With a pool, a line that is too long for its field becomes a token (engine.py)."""
    lines = lines + [b""] * (count - len(lines))
    if len(lines) > count:
        raise TextError(f"{ident}: {len(lines)} lines, there is room for {count}")
    if pool:
        lines = [pool.fit(x, size, fmt) for x in lines]
    for x in lines:
        if len(x) > size:
            raise TextError(f"{ident}: line of {len(x)} bytes, there is room for {size}")
    return [x.ljust(size, b"\0") for x in lines]


class Game:
    """The text-carrying parts of a ROM. Places that can only be found by their content (pointed strings, message
    groups in the line files) are looked up once, from the original, and stay valid when the text is changed."""

    def __init__(self, rom):
        self.files = {n: bytes(rom.files[i]) for n, i in walk(rom.filenames)}
        self.arm9 = repack.arm9_unpack(rom)
        self.arm7 = bytes(rom.arm7)
        self.banner = bytes(rom.iconBanner)
        self.groups = {n: line_groups(self.files[n], 3 if n in TYPED_LINES else None) for n in tables.LINES}
        self.pointed = pointed(self.arm9)
        self.line = self.line_out = scenario.line_size(self.arm9)  # bytes per scenario line: as read, as written
        self.plates = {}  # {message id: speaker}: script/plates.tsv while English goes in
        self.timers = {}  # {message id: frames} for messages that close by themselves, where not as in the original
        self.pool = None  # engine.Pool while English goes in: takes what is too long for its place

    @classmethod
    def load(cls, path=repack.ROM):
        return cls(ndspy.rom.NintendoDSRom.fromFile(path))


def line_groups(d, rows=None):
    """-> [(first line, lines)]: the code fetches each non-blank line of a message by its number, or always `rows`."""
    out = []
    for i, x in enumerate(d.split(b"\r\n")):
        if x and out and sum(out[-1]) == i:
            out[-1] = (out[-1][0], out[-1][1] + 1)
        elif x:
            out.append((i, 1))
    return [(i, rows or n) for i, n in out]


def pointed(code):
    """-> [(address, bytes, [addresses of the pointer words], group)] for the POINTED ranges."""
    words = {}
    for i, w in enumerate(struct.unpack_from(f"<{len(code) // 4}I", code)):
        if 0x020B0000 <= w < 0x020C8000:
            words.setdefault(w, []).append(BASE + i * 4)
    out = []
    for lo, hi, group in POINTED:
        for a in sorted(w for w in words if lo <= w < hi):
            raw = bytes(code[a - BASE:code.index(0, a - BASE)])
            if any(b >= 0x80 for b in raw) and TEXT.fullmatch(raw):
                out.append((a, raw, words[a], group))
    return out


# --- walkers: visit(id, raw lines, facts) -> new raw lines or None ----------------------------------------------------

def speaker_names(code):
    n = next(n for a, _s, n, _f, _g in ARRAYS if a == SPEAKERS)
    at = SPEAKERS - BASE
    names = [decode(cut(code[at + i * 32:at + i * 32 + 32])) for i in range(n)]
    return ["", "(hero)"] + names[2:]


def walk_scenario(g, visit):
    names = speaker_names(g.arm9)

    def fields(ident, lines, count):
        if g.line_out == scenario.CSTR:
            return [x.rstrip(b"\0") + b"\0" for x in pad(ident, lines, count, LINE_RAM - 1)]
        return pad(ident, lines, count, g.line_out)

    for name in sorted(n for n in g.files if n.startswith("scenario/")):
        blocks, stem = scenario.decode(g.files[name], g.line), "scn" + name[-7:-4]
        for b, (_a, _b, _c, cmds) in enumerate(blocks):
            for c, (off, op, args) in enumerate(cmds):
                ident = f"{stem}:{b}:{c}"
                if op == scenario.MSG:
                    lines, tail = scenario.msg_lines(args, g.line)
                    lines = [cut(x) for x in lines]
                    facts = dict(file=f"scenario/{stem}", box="shout" if tail[1] else "msg", speaker=names[tail[6]])
                    timer = struct.unpack_from(">h", tail, 3)[0]
                    if timer > 0:
                        facts["closes"] = timer  # by itself, without a button: the English has to be read in time
                    new = visit(ident, used(lines), facts)
                    if ident in g.plates:
                        tail = tail[:6] + bytes([names.index(g.plates[ident])]) + tail[7:]
                    if ident in g.timers:
                        tail = tail[:3] + struct.pack(">h", g.timers[ident]) + tail[5:]
                    # no tokens here: the message box types its own copy byte by byte
                    cmds[c] = (off, op, b"".join(fields(ident, lines if new is None else new, 3)) + tail)
                elif op == scenario.CHOICE:
                    out = b""
                    for i, (raw, jump) in enumerate(scenario.choices(args, g.line)):
                        new = visit(f"{ident}:{i}", [cut(raw)], dict(file=f"scenario/{stem}", box="choice"))
                        out += fields(f"{ident}:{i}", [cut(raw)] if new is None else new, 1)[0]
                        out += struct.pack(">H", jump)
                    cmds[c] = (off, op, out)
        g.files[name] = scenario.encode(blocks)
    g.line = g.line_out


def table_file(name):
    """-> (script file, id prefix) of a data table"""
    if name in ALIAS:
        return ALIAS[name], ALIAS[name]
    kind = "pos" if name.startswith("data/pos/") else "stage"
    return kind, kind + re.search(r"(\d+)\.dat$", name)[1]


def walk_tables(g, visit):
    for name in sorted(n for n in g.files if tables.is_text(n) and n not in tables.LINES):
        file, prefix = table_file(name)
        pieces = tables.split(name, g.files[name])
        entries = {}  # numbered fields (desc0, desc1 ..) are the lines of one entry
        for k, (kind, key, _raw) in enumerate(pieces):
            if kind != "raw":
                field = key[1] if kind == "pstr" else key[1].rstrip("0123456789")
                entries.setdefault((key[0], field), []).append(k)
        for (rec, field), ks in entries.items():
            ident = f"{prefix}:{rec}:{field}" if name in tables.FIXED else f"{prefix}:{field}"
            box = file + "_" + field.rstrip("0123456789")
            if box == "unit_name" and (rec == 1 or rec >= TYPED_UNITS):
                box = "typed_name"
            new = visit(ident, used([cut(pieces[k][2]) for k in ks]), dict(file=f"tables/{file}", box=box))
            if new is None:
                continue
            if pieces[ks[0]][0] == "pstr":
                pieces[ks[0]][2] = pad(ident, new, 1, 31, g.pool)[0].rstrip(b"\0")
                continue
            if len(new) > len(ks):
                raise TextError(f"{ident}: {len(new)} lines, there is room for {len(ks)}")
            for k, x in zip(ks, new + [b""] * (len(ks) - len(new))):
                pieces[k][2] = pad(ident, [x], 1, pieces[k][1][2], g.pool)[0]
        g.files[name] = tables.join(pieces)


def walk_lines(g, visit):
    for name in sorted(tables.LINES):
        lines = g.files[name].split(b"\r\n")
        for first, n in g.groups[name]:
            ident = f"{ALIAS[name]}:{first}"
            box = LINE_BOXES.get((ALIAS[name], first), ALIAS[name])
            new = visit(ident, used(lines[first:first + n]), dict(file=f"tables/{ALIAS[name]}", box=box, rows=n))
            if new is not None:
                if len(new) > n:
                    raise TextError(f"{ident}: {len(new)} lines, the game fetches {n}")
                if name in TYPED_LINES:
                    if max(map(len, new)) >= LINE_RAM:
                        raise TextError(f"{ident}: line of {max(map(len, new))} bytes, there is room for {LINE_RAM - 1}")
                elif g.pool:  # the game formats some of them into a buffer sized for the Japanese
                    fmt = any(b"%" in x for x in lines[first:first + n])
                    new = [g.pool.fit(x, max(map(len, lines[first:first + n])), fmt) for x in new]
                lines[first:first + n] = new + [b""] * (n - len(new))
        g.files[name] = b"\r\n".join(lines)


def put(code, ident, addr, room, raw):
    if len(raw) > room:
        raise TextError(f"{ident}: {len(raw)} bytes, there is room for {room}")
    code[addr - BASE:addr - BASE + room] = raw.ljust(room, b"\0")


@functools.cache
def arm9_boxes():
    rows = [x.split("\t") for x in ARM9_BOXES.read_text(encoding="utf-8").splitlines() if x and x[0] != "#"]
    return [(int(lo, 16), int(hi, 16), box) for lo, hi, box in rows]


def arm9_box(addr):
    """The box a pointed string is drawn in (tbl/arm9_boxes.tsv)"""
    box = next((b for lo, hi, b in arm9_boxes() if lo <= addr <= hi), None)
    if not box:
        raise TextError(f"arm9:{addr:08X}: not in {ARM9_BOXES.name}")
    return box


def walk_arm9(g, visit):
    code = g.arm9
    for a, raw, ptrs, group in g.pointed:
        room = len(raw) + 1 + (-(len(raw) + 1) % 4)
        now = cut(code[a - BASE:a - BASE + room])
        file = "arm9/keyboard" if a in KEYBOARD_STRINGS else "arm9/" + group
        box = "keyboard" if a in KEYBOARD_STRINGS else arm9_box(a)
        new = visit(f"arm9:{a:08X}", now.split(b"\n"), dict(file=file, box=box,
                                                             ptrs=[f"{p:08X}" for p in ptrs]))
        if new is not None:
            raw = b"\n".join(new)
            if g.pool:
                raw = g.pool.fit(raw, room - 1, b"%" in now)
            put(code, f"arm9:{a:08X}", a, room, raw + b"\0")
    for start, size, count, _fn, group in ARRAYS:
        for a in range(start, start + size * count, size):
            new = visit(f"arm9:{a:08X}", [cut(code[a - BASE:a - BASE + size])],
                        dict(file="arm9/speakers" if group == "speaker" else "arm9/labels", box=group, slot=size))
            if new is not None:
                raw = b"\n".join(new)
                put(code, f"arm9:{a:08X}", a, size, (g.pool.fit(raw, size - 1) if g.pool else raw) + b"\0")
    for a, room, note, ptr, most in UTF16:
        raw = bytes(code[a - BASE:a - BASE + room]).decode("utf-16-le")
        text = raw.split("\0")[0]
        if raw[len(text):].strip("\0"):
            raise TextError(f"arm9:{a:08X}: text after the NUL")
        new = visit(f"arm9:{a:08X}", [x.encode("utf-16-le") for x in text.split("\n")],
                    dict(file="arm9/download", box="download", enc="utf-16-le", notes=note))
        if new is not None:
            raw = "\n".encode("utf-16-le").join(new) + b"\0\0"
            if g.pool and len(raw) > room:
                if len(raw) > most:
                    raise TextError(f"arm9:{a:08X}: {len(raw)} bytes, the DS takes {most}")
                g.pool.moved.append((ptr, raw))
            else:
                put(code, f"arm9:{a:08X}", a, room, raw)


def walk_banner(g, visit):
    v = repack.banner_parse(g.banner)
    for i, lang in enumerate(("Japanese", "English", "French", "German", "Italian", "Spanish")):
        new = visit(f"banner:{i}", [x.encode("utf-16-le") for x in v["titles"][i].split("\n")],
                    dict(file="arm9/banner", box="banner", enc="utf-16-le", notes=f"DS menu title, {lang}"))
        if new is not None:
            v["titles"][i] = "\n".encode("utf-16-le").join(new).decode("utf-16-le")
    g.banner = repack.banner_build(v)


WALKERS = [walk_scenario, walk_tables, walk_lines, walk_arm9, walk_banner]


def read_keys(code):
    """-> [{"addr", "blank", "rows": ["あ|い|..", ..]}]"""
    out = []
    for a in KEYS:
        cells = [decode(cut(code[a - BASE + i * 4:a - BASE + i * 4 + 4])) for i in range(KEY_CELLS)]
        out.append(dict(addr=f"{a:08X}", blank=cells[0],
                        rows=["|".join(cells[i:i + 10]) for i in range(1, KEY_CELLS, 10)]))
    return out


def write_keys(code, keys):
    for t in keys:
        a, cells = int(t["addr"], 16), [t["blank"]] + [c for r in t["rows"] for c in r.split("|")]
        if len(cells) != KEY_CELLS:
            raise TextError(f"keyboard {t['addr']}: {len(cells)} keys, the game has {KEY_CELLS}")
        for i, c in enumerate(cells):
            put(code, f"key {i}", a + i * 4, 4, encode(c))


# --- script/ ----------------------------------------------------------------------------------------------------------

def extract(g):
    """-> {script file: document}; entries under "entries", the keyboard (engine work, not a translator's) apart."""
    docs = {}

    def visit(ident, lines, facts):
        facts = dict(facts)
        enc = facts.get("enc", "cp932")
        jp = join_lines(lines, enc)
        if split_lines(jp, enc) != (list(lines) or [b""]):
            raise TextError(f"{ident}: encode(decode()) differs")
        file = facts.pop("file")
        if jp:
            key = "strings" if file == "arm9/keyboard" else "entries"
            docs.setdefault(file, {key: []})[key].append(dict(id=ident, jp=jp, en="", **facts))

    for w in WALKERS:
        w(g, visit)
    docs["arm9/keyboard"]["keys"] = read_keys(g.arm9)
    return docs


def insert(g, texts, keys=None):
    """Write {id: text} into the game; ids that aren't there are an error."""
    left = set(texts)

    def visit(ident, _lines, facts):
        if ident not in texts:
            return None
        left.discard(ident)
        try:
            return split_lines(texts[ident], facts.get("enc", "cp932"))
        except UnicodeEncodeError as e:
            raise TextError(f"{ident}: {e}") from e

    for w in WALKERS:
        w(g, visit)
    if left:
        raise TextError(f"unknown ids: {sorted(left)[:5]} ({len(left)})")
    if keys:
        write_keys(g.arm9, keys)


def insert_english(g, texts):
    """Write English {id: text} into the game for the English engine: longer scenario lines, new glyph codes, and a
    pool for what is too long. -> the pool, which engine.patch() puts into the ARM9."""
    names = [engine.encode(texts.get(f"unit:{n}:name") or "?") for n in range(TYPED_UNITS)]
    g.line_out, g.pool, left = scenario.CSTR, engine.Pool(names), set(texts)
    g.plates = plates()

    def visit(ident, _lines, facts):
        if ident not in texts:
            return None
        left.discard(ident)
        if "closes" in facts:
            g.timers[ident] = reading_time(texts[ident], facts["closes"])
        try:
            return [x.encode(facts["enc"]) if "enc" in facts else engine.encode(x) for x in texts[ident].split(BREAK)]
        except (UnicodeEncodeError, engine.EngineError) as e:
            raise TextError(f"{ident}: {e}") from e

    for w in WALKERS:
        try:
            w(g, visit)
        except engine.EngineError as e:
            raise TextError(str(e)) from e
    if left:
        raise TextError(f"unknown ids: {sorted(left)[:5]} ({len(left)})")
    return g.pool


def reading_time(text, closes):
    """Frames an English message stays up once it is typed out, for one that closes by itself: 20 letters a second,
    counted from its first letter (the box types two a frame), and never less than the original's `closes`."""
    letters = len(" ".join(text.replace(BREAK, " ").split()))
    return max(closes, letters * 60 // 20 - letters // 2)


def plates():
    """{message id: speaker} for messages under the wrong name in the original (script/plates.tsv: id, speaker, reason)"""
    rows = [x.split("\t") for x in (SCRIPT / "plates.tsv").read_text(encoding="utf-8").splitlines() if x and x[0] != "#"]
    return {r[0]: r[1] for r in rows}


def english():
    """{id: English} of every translated entry on disk"""
    return {e["id"]: e["en"] for d in load().values() for e in entries(d) if e.get("en")}


def entries(doc):
    return doc.get("entries") or doc.get("strings") or []


def load():
    """-> {script file: document} from disk"""
    return {p.relative_to(SCRIPT).with_suffix("").as_posix(): json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(SCRIPT.rglob("*.json"))}


def dump():
    docs, old = extract(Game.load()), load()
    kept = 0
    for file, doc in docs.items():
        had = {e["id"]: e for e in entries(old.get(file, {}))}
        for e in entries(doc):
            o = had.pop(e["id"], None)
            if o and o.get("en"):
                if o["jp"] != e["jp"]:
                    raise SystemExit(f"{e['id']}: the Japanese changed under an English line; settle it by hand")
                kept += 1
            for k, v in (o or {}).items():  # everything a person or a translator added stays
                if k == "en" or k not in e:
                    e[k] = v
        lost = [i for i, o in had.items() if o.get("en")]
        if lost:
            raise SystemExit(f"{file}: English for ids the game doesn't have: {lost[:5]}")
        for k, v in old.get(file, {}).items():
            doc.setdefault(k, v)
    for file in set(old) - set(docs):
        print(f"not from the extractor, left alone: script/{file}.json")
    for file, doc in docs.items():
        p = SCRIPT / f"{file}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(docs)} files, {sum(len(entries(d)) for d in docs.values())} entries, {kept} with English kept")


# --- coverage ---------------------------------------------------------------------------------------------------------

RUN2 = re.compile(WIDE + rb"{2,}")
CSTR = re.compile(rb"(?<=\0)" + TEXT.pattern + rb"(?=\0)")
KANA = re.compile("[\u3041-\u3093\u30a1-\u30f6]")
WORD = re.compile("[\u3041-\u3093\u30a1-\u30f6\u30fc\u4e00-\u9fff]")
UTF = re.compile(rb"(?:[\x41-\xfa]\x30|[\x01-\x5e]\xff|[\x00-\xff][\x4e-\x9f]){3,}")


def sjis_words(raw):
    try:
        return raw.decode("cp932")
    except UnicodeDecodeError:
        return ""


def leftovers(g):
    """Japanese still in a game whose extracted places were all emptied: [(where, offset, text)]."""
    out = []
    for name, d in g.files.items():
        ours = name.startswith("scenario/") or tables.is_text(name)
        for m in RUN2.finditer(d):
            s = sjis_words(m.group())
            # pixels and sound make short runs by chance: outside the text files only real kana runs count
            if (WORD.search(s) if ours else len(KANA.findall(s)) >= 4 and len(set(s)) > 3):
                out.append((name, m.start(), s))
    lo = 0x9D000
    data = bytearray(g.arm9)
    for a, b, _why in NOT_TEXT:
        data[a - BASE:b - BASE] = bytes(b - a)
    for m in CSTR.finditer(bytes(data), lo):
        s = sjis_words(m.group())
        if len(m.group()) > 2 and (WORD.search(s) or sum(c > "\x7f" for c in s) > 1):  # ―――― and ？？？ are text too
            out.append(("arm9", BASE + m.start(), s))
    for name, d in (("arm9", bytes(data)), ("arm7", g.arm7)):  # anywhere, code included, with or without a NUL
        for m in RUN2.finditer(d):
            s = sjis_words(m.group())
            if len(KANA.findall(s)) >= 3:
                out.append((name, m.start() + (BASE if name == "arm9" else 0), s))
    for name, d in [("arm9", bytes(g.arm9)), ("arm7", g.arm7), ("banner", g.banner), *g.files.items()]:
        for m in UTF.finditer(d):
            s = m.group().decode("utf-16-le", "replace")
            if len(KANA.findall(s)) >= 4 and len(set(s)) > 3:
                out.append((name, m.start(), s))
    return out


def inner_pointers(g):
    """Words that point into the middle of a pointed string: moving that string would break them."""
    spans = {a + i: a for a, raw, _p, _g in g.pointed for i in range(1, len(raw))}
    return [(BASE + i * 4, w) for i, w in enumerate(struct.unpack_from(f"<{len(g.arm9) // 4}I", g.arm9)) if w in spans]


def same(a, b):
    """Names of the parts that differ between two games."""
    bad = [n for n in a.files if a.files[n] != b.files[n]]
    return bad + [n for n in ("arm9", "banner") if getattr(a, n) != getattr(b, n)]


def check():
    orig, bad = Game.load(), []
    docs, disk = extract(copy.deepcopy(orig)), load()
    want = {e["id"]: e for d in docs.values() for e in entries(d)}
    total = sum(len(entries(d)) for d in docs.values())
    if len(want) != total:
        bad.append(f"{total - len(want)} ids are used twice")
    got = {e["id"]: e for d in disk.values() for e in entries(d)}
    for i in sorted(set(want) ^ set(got))[:10]:
        bad.append(f"{i}: only in the {'ROM' if i in want else 'script'}")
    bad += [f"{i}: script/ has other Japanese than the ROM" for i in want if i in got and want[i]["jp"] != got[i]["jp"]][:10]

    g = copy.deepcopy(orig)
    empty = [dict(addr=t["addr"], blank="", rows=["|" * 9] * 44) for t in read_keys(g.arm9)]
    insert(g, dict.fromkeys(want, ""), empty)
    wiped = sum(sum(x != y for x, y in zip(a, b)) for a, b in ((orig.arm9, g.arm9), (orig.banner, g.banner)))
    left = leftovers(g)
    bad += [f"not extracted: {n} at {o:#x}: {s[:30]}" for n, o, s in left[:20]]
    seen = leftovers(orig)
    if len(seen) < 1000:
        bad.append(f"the leftover scan sees only {len(seen)} strings in the untouched game: the scan is broken")

    try:
        insert(g, {i: e["jp"] for i, e in got.items()}, disk["arm9/keyboard"]["keys"])
        bad += [f"rebuilt from script/ alone, {n} differs from the dump" for n in same(orig, g)]
    except (TextError, KeyError) as e:
        bad.append(f"insert: {e!r}")
    bad += [f"{a:08X} points into the middle of a string ({w:08X})" for a, w in inner_pointers(orig)]
    print("\n".join(bad) or f"extract ok: {total} entries in {len(docs)} files; emptied ROM has no Japanese left "
          f"(scan finds {len(seen)} runs before, 0 after; {wiped} bytes blanked in ARM9 and banner); "
          "script/ alone gives the original bytes back")
    return 1 if bad else 0


def stats():
    for file, doc in load().items():
        es = entries(doc)
        if not file.startswith("scenario/"):
            print(f"{file:20s} {len(es):5d} entries {sum(len(e['jp']) for e in es):6d} chars")
    es = [e for f, d in load().items() if f.startswith("scenario/") for e in entries(d)]
    print(f"{'scenario/*':20s} {len(es):5d} entries {sum(len(e['jp'].replace(BREAK, '')) for e in es):6d} chars")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1:]
    if cmd not in (["dump"], ["check"], ["stats"]):
        sys.exit(__doc__)
    sys.exit({"dump": dump, "check": check, "stats": stats}[cmd[0]]())
