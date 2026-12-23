"""romcheck.py: the English ROM against the dump and the script. Exit 1 on any problem.

    python -X utf8 tools/romcheck.py             # builds into a temp folder first, so a stale build/ can't pass
    python -X utf8 tools/romcheck.py --rom X.nds # an existing build of the present sources

It reopens the finished ROM and trusts nothing the build remembers:
1 container  header, ARM7 and every file the patch has no business with are the dump's; the ARM9 is as long as it says
2 texts      every text read back, pool tokens followed, is the English in script/; name plates as in plates.tsv
3 the rest   with the Japanese put back in, the text files and the ARM9 equal the dump, but for the drawn labels
             (gfx/labels.tsv), the font, the hooks of asm/engine.asm and the words that place our memory block
4 font       every two-byte character but the donors looks as before
5 hooks      no branch, pointer or literal load of the game goes into the middle of overwritten code
6 leftovers  no Japanese anywhere outside the engine's own unused tables"""
import argparse
import copy
import struct
import sys
import tempfile
from pathlib import Path

import ndspy.rom

sys.path.append(str(Path(__file__).resolve().parent))
import build  # noqa: E402
import engine  # noqa: E402
import gametext as gt  # noqa: E402
import gfx  # noqa: E402
import repack  # noqa: E402
import scenario  # noqa: E402
import tables  # noqa: E402
from unpack import walk  # noqa: E402

BASE = engine.BASE
CODE_END = 0x9D000  # file offset where the ARM9's code ends and its data begins (as in gametext.leftovers)
# header fields that follow the sizes of the parts: ROM offsets and sizes, used size, the CRC filler of ndsrom.py
HEADER_MOVES = [(0x20, 0x24), (0x2C, 0x34), (0x40, 0x58), (0x68, 0x6C), (0x80, 0x84), (0xBE, 0xC0)]


def spans(changed):
    """Sorted offsets -> [(start, end)]"""
    out = []
    for i in changed:
        if out and out[-1][1] == i:
            out[-1][1] = i + 1
        else:
            out.append([i, i + 1])
    return [tuple(x) for x in out]


def hooks():
    """File offsets the asm writes in the ARM9, from two runs over blank images: each written byte differs in one."""
    got = [engine.assemble(bytes([fill]) * engine.AUTOLOAD_LIST, {}, b"\0" * 4, engine.ARENA)[0] for fill in (0, 0xFF)]
    return spans(i for i, (a, b) in enumerate(zip(*got)) if a != 0 or b != 0xFF)


def container(old, new, oldrom, newrom):
    bad = [f"header byte {i:#x} changed" for i in range(0x200)
           if old[i] != new[i] and not any(a <= i < b for a, b in HEADER_MOVES)]
    if len(old) != len(new):
        bad.append(f"image size {len(old):#x} -> {len(new):#x}")
    for part in ("arm7", "arm9OverlayTable", "arm7OverlayTable", "arm9PostData"):
        if getattr(oldrom, part) != getattr(newrom, part):
            bad.append(f"{part} changed")
    names = {fid: name for name, fid in walk(oldrom.filenames)}
    if names != {fid: name for name, fid in walk(newrom.filenames)} or len(oldrom.files) != len(newrom.files):
        bad.append("the file list changed")
    drawn = {r[0] for r in gfx.rows()} - {gfx.ARM9}
    count = 0
    for fid, (a, b) in enumerate(zip(oldrom.files, newrom.files)):
        name = names.get(fid, f"file {fid}")
        ours = name.startswith("scenario/") or tables.is_text(name) or name[4:].rsplit(".", 1)[0] in drawn
        count += a != b
        if a != b and not ours:
            bad.append(f"{name} changed, and no source file says so")
    said = struct.unpack_from("<I", repack.arm9_unpack(newrom), engine.PARAMS + 0x14)[0] - BASE
    if said != len(newrom.arm9):
        bad.append(f"the start-up code expects {said:#x} packed bytes, the ARM9 has {len(newrom.arm9):#x}")
    return bad, f"{count} of {len(oldrom.files)} files changed, all of them ours"


def reopened(orig, rom):
    """The built ROM as a gametext.Game that knows the original's text places."""
    g = copy.deepcopy(orig)
    g.files = {n: bytes(rom.files[i]) for n, i in walk(rom.filenames)}
    g.arm9, g.banner = repack.arm9_unpack(rom), bytes(rom.iconBanner)
    g.line = g.line_out = scenario.CSTR
    return g


def read(g, speakers, timers):
    """-> {id: (raw lines, speaker)}; timers gets {id: frames} of the messages that close by themselves.
    speakers: the original's ARM9, whose names script/ uses."""
    out, code = {}, g.arm9

    def visit(ident, lines, facts):
        if "closes" in facts:
            timers[ident] = facts["closes"]
        out[ident] = [engine.expand(code, x) if "enc" not in facts else x for x in lines], facts.get("speaker")
    g = copy.deepcopy(g)
    g.arm9 = bytearray(speakers)
    gt.walk_scenario(g, visit)
    g.arm9 = bytearray(code)
    for w in gt.WALKERS[1:]:
        w(g, visit)
    block = struct.unpack_from("<I", code, len(code) - 12)[0]  # address of our autoload block
    for addr, _room, _note, ptr, most in gt.UTF16:
        to = struct.unpack_from("<I", code, ptr - BASE)[0]
        if to != addr:  # moved behind the pool
            at = to - block + engine.AUTOLOAD_LIST
            text = bytes(code[at:at + most + 2]).decode("utf-16-le", "replace").split("\0")[0]
            out[f"arm9:{addr:08X}"] = [x.encode("utf-16-le") for x in text.split("\n")], None
    return out


def texts(orig, g):
    english, plates, before = {**gt.english(), **build.keyboard()}, gt.plates(), {}
    gt_orig = copy.deepcopy(orig)
    for w in gt.WALKERS:
        w(gt_orig, lambda i, lines, facts: before.update({i: (list(lines), facts)}))
    timers = {}
    got, bad = read(g, orig.arm9, timers), []
    if set(got) != set(before):
        bad.append(f"{len(set(got) ^ set(before))} text places appeared or vanished")
    for i, (lines, facts) in before.items():
        if i in english:
            want = [x.encode(facts["enc"]) if "enc" in facts else engine.encode(x) for x in english[i].split(gt.BREAK)]
        else:
            want = lines
        now, speaker = got.get(i, (None, None))
        if now is None or gt.used(now) != gt.used(want):
            bad.append(f"{i}: reads {now}, script/ has {want}")
        if speaker != plates.get(i, facts.get("speaker")):
            bad.append(f"{i}: name plate {speaker!r}")
        closes = facts.get("closes")
        if timers.get(i) != (gt.reading_time(english[i], closes) if closes and i in english else closes):
            bad.append(f"{i}: closes after {timers.get(i)} frames")
    if left := set(english) - set(before):
        bad.append(f"English for places the game doesn't have: {sorted(left)[:4]}")
    return bad, f"{len(before)} places read back, {len(english)} in English, {len(plates)} name plates corrected"


def rest(orig, g, hook):
    """Put the Japanese back into the built game and look at what still differs."""
    japanese, speakers, timers = {}, {}, {}

    def note(ident, lines, facts):
        japanese[ident] = list(lines)
        if "closes" in facts:
            timers[ident] = facts["closes"]
        speakers[ident] = facts.get("speaker")
    for w in gt.WALKERS:
        w(copy.deepcopy(orig), note)
    g, code = copy.deepcopy(g), g.arm9
    g.line_out = orig.line
    g.plates, g.timers = {i: speakers[i] for i in gt.plates()}, timers
    g.arm9 = bytearray(orig.arm9)  # speaker numbers come from the original's names
    gt.walk_scenario(g, lambda i, _l, _f: japanese[i])
    g.arm9 = bytearray(code)
    for w in gt.WALKERS[1:]:
        w(g, lambda i, _l, _f: japanese[i])
    bad = [f"{n}: something besides its texts changed" for n in g.files
           if (n.startswith("scenario/") or tables.is_text(n)) and g.files[n] != orig.files[n]]
    if g.banner != orig.banner:
        bad.append("the banner changed besides its titles")

    a, b, end = orig.arm9, g.arm9, engine.AUTOLOAD_LIST
    allowed = [*hook, (engine.PARAMS, engine.PARAMS + 8), (engine.PARAMS + 0x14, engine.PARAMS + 0x18)]
    allowed += [(at, at + size) for at, size, *_ in (repack.EMBEDDED["font"], repack.EMBEDDED["NCGR"])]
    allowed += [(ptr - BASE, ptr - BASE + 4) for *_x, ptr, _most in gt.UTF16]
    ok = bytearray(end)
    for lo, hi in allowed:
        ok[lo:hi] = b"\1" * (hi - lo)
    diff = [i for i in range(end) if a[i] != b[i]]
    bad += [f"ARM9 {BASE + lo:08X}-{BASE + hi:08X} changed, and nothing should write there"
            for lo, hi in spans(i for i in diff if not ok[i])]
    # behind the code: our block, then the game's own autoload list with one more entry
    own = bytes(a[end:])
    if bytes(b[len(b) - 12 - len(own):-12]) != own or bytes(b[end:end + 4]) != b"TGEN":
        bad.append("the autoload list isn't the game's list plus our entry")
    _addr, size, bss = struct.unpack("<III", b[-12:])
    if size != len(b) - 12 - len(own) - end or bss:
        bad.append(f"our autoload entry says {size:#x} bytes")
    return bad, f"Japanese put back: all text files equal the dump; {len(diff)} ARM9 bytes differ, all in declared places"


def font(orig, g):
    at, size, parse, _b = repack.EMBEDDED["font"]

    def glyphs(code):
        f, out = parse(bytes(code[at:at + size])), {}
        widths = {first + i: w for first, _last, ws in f["widths"] for i, w in enumerate(ws)}
        for a, z, t, v in f["maps"]:
            pairs = v if t == 2 else enumerate(v, a) if t == 1 else zip(range(a, z + 1), range(v, v + z - a + 1))
            out.update({c: (f["glyphs"][n], widths[n]) for c, n in pairs if n != 0xFFFF})
        return out
    old, new = glyphs(orig.arm9), glyphs(g.arm9)
    drawn = {c for c in engine.art() if c >= 0x100}
    keep = [c for c in old if c >= 0x100 and c not in engine.DONORS and c not in drawn]
    return [f"character {c:04X} looks different" for c in keep if old[c] != new.get(c)], f"{len(keep)} characters unchanged"


def branch(w, at):
    """Target of an ARM B, BL or BLX word, or None"""
    return at + 8 + ((w & 0xFFFFFF ^ 0x800000) - 0x800000) * 4 if w >> 25 & 7 == 5 else None


def leads(code):
    """Every word of the ARM9 that leads somewhere: [(address, kind, target)]"""
    out = []
    for i in range(0, len(code) & ~3, 4):
        w, at = struct.unpack_from("<I", code, i)[0], BASE + i
        if BASE <= w < BASE + len(code):
            out.append((at, "pointer", w & ~1))
        if i < CODE_END:
            if to := branch(w, at):
                out.append((at, "branch", to))
            elif w & 0x0F3F0000 == 0x051F0000 and w >> 28 != 15:  # LDR rd, [pc, #n]
                out.append((at, "literal", at + 8 + (w & 0xFFF) * (1 if w >> 23 & 1 else -1)))
    return out


def into(old, new, hook):
    """Places in the game's own code or data that lead into the middle of a hook: [(address, kind, target)]. A hook that
    ends in a jump forward leaves the code behind it dead, up to the first place something else leads to: what stands
    there never runs."""
    every, dead = leads(old), set()
    for lo, hi in hook:
        w = struct.unpack_from("<I", new, hi - 4)[0]
        to = branch(w, BASE + hi - 4) if w >> 24 == 0xEA else None
        if to and BASE + hi < to < BASE + hi + 0x400:
            entry = [t for a, _k, t in every if BASE + hi <= t < to and not BASE + lo <= a < to]
            dead.update(range(BASE + hi, min(entry, default=to)))
    own = {BASE + i for lo, hi in hook for i in range(lo, hi)} | dead
    inside = {BASE + i for lo, hi in hook for i in range(lo + 1, hi)}
    return [x for x in every if x[2] in inside and x[0] not in own]


def leftovers(g):
    """Kana and kanji in the finished game. Full-width letters on the keyboard and the rule of dashes that marks an empty
    slot in a list are none. Not looked at, because nothing reads them any more: the key tables of the keyboard
    (docs/re/engine.md) and a Download Play text whose only pointer leads to the English."""
    g = copy.deepcopy(g)
    dead = [(a, gt.KEY_CELLS * 4) for a in gt.KEYS]
    words = struct.unpack_from(f"<{engine.AUTOLOAD_LIST // 4}I", g.arm9)
    dead += [(a, room) for a, room, *_ in gt.UTF16 if not any(a <= w < a + room for w in words)]
    for a, room in dead:
        g.arm9[a - BASE:a - BASE + room] = bytes(room)
    return [x for x in gt.leftovers(g) if gt.WORD.search(x[2])]


def check(path):
    old, new = build.ROM.read_bytes(), Path(path).read_bytes()
    oldrom, newrom = ndspy.rom.NintendoDSRom(old), ndspy.rom.NintendoDSRom(new)
    orig = gt.Game(oldrom)
    g, hook = reopened(orig, newrom), hooks()
    lead, left = into(orig.arm9, g.arm9, hook), leftovers(g)
    parts = {"container": container(old, new, oldrom, newrom), "texts": texts(orig, g), "the rest": rest(orig, g, hook),
             "font": font(orig, g),
             "hooks": ([f"{k} at {a:08X} leads into a hook at {t:08X}" for a, k, t in lead],
                       f"{len(hook)} overwritten spans, {sum(b - a for a, b in hook)} bytes, nothing leads into one"),
             "leftovers": ([f"{n} at {o:#x}: {s[:30]}" for n, o, s in left], "no Japanese found")}
    good = True
    for name, (bad, done) in parts.items():
        good &= not bad
        print(f"{name:10s} {'FAILS' if bad else 'ok'}  {len(bad) if bad else done}{' problems' if bad else ''}")
        for x in bad[:12]:
            print("   ", x[:220])
    print("rom check " + ("ok" if good else "FAILS"))
    return good


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom")
    a = ap.parse_args()
    if a.rom:
        return 0 if check(a.rom) else 1
    with tempfile.TemporaryDirectory(prefix="tgrom_") as tmp:
        return 0 if check(build.build(Path(tmp) / "en.nds")) else 1


if __name__ == "__main__":
    sys.exit(main())
