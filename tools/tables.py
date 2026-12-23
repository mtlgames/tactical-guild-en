"""Text fields of the data/*.dat tables (docs/re/data-tables.md), read off the ARM9 record parsers.

usage: python -X utf8 tables.py [--dir work/unpacked/fs] [--show NAME [N]]
Without --show: check every file (record size, stage parse to the last byte) and fail (exit 1) when a file holds
Japanese outside its known text fields.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FS = ROOT / "work" / "unpacked" / "fs"

# path: (record size, [(field, offset, bytes, lines)]); parser address in ARM9 beside it
FIXED = {
    "data/jobskill/jobskill.dat": (0x36, [("name", 0x1A, 14, 2)]),                              # 0205652C
    "data/job/jobdata.dat": (0x5D, [("name", 0, 12, 1), ("desc", 0x27, 18, 3)]),                # 02056630
    "data/weapon/weapondata.dat": (0x6D, [("name", 0, 16, 1), ("desc", 0x36, 18, 3)]),          # 02056754
    "data/protector/protecterdata.dat": (0x67, [("name", 0, 16, 1), ("desc", 0x31, 18, 3)]),    # 020568EC
    "data/skill/skilldata.dat": (0x70, [("name", 0, 16, 1), ("desc", 0x39, 18, 3)]),            # 02056A4C
    "data/item/itemdata.dat": (0x6D, [("name", 0, 16, 1), ("desc", 0x36, 18, 3)]),              # 02056BF0
    "data/chip/chipdata.dat": (0x0E, [("name", 0, 6, 1)]),                                      # 02056D7C
    "data/unit/unitdata.dat": (0x35, [("name", 0, 12, 1)]),                                     # 02056E74
    "data/quest/questdata.dat": (0xDF, [("title", 0x0D, 16, 1), ("client", 0x1D, 12, 1),        # 020571F8
                                        ("reward", 0x2D, 16, 2), ("desc", 0x4D, 18, 8)]),
    "data/object/objdata.dat": (0x47, [("name", 0, 16, 1), ("desc", 0x11, 18, 3)]),             # 02058040 (layout seen)
    "data/teamunit/team_unit.dat": (0x24, [("name", 0, 12, 1)]),                                # 020575C0
}
LINES = {"data/confirm_message.dat": 0x67, "data/help_message.dat": 0xA9, "data/next_message.dat": 74,
         "data/dead_message.dat": 0x70}  # CRLF-separated lines, looked up by line number
KANA = re.compile("[\u3041-\u30fa\u4e00-\u9fff]")


def sjis(raw):
    return raw.split(b"\0")[0].decode("cp932")


def pos_fields(d):
    """data/pos/posdataNNN.dat (02057330): name 18, u8, u16 x, u16 y, 4 bytes, text 24 + 5 x 28."""
    yield "name", 0, 18
    p = 0x1B
    for i in range(6):
        n = 24 if i == 0 else 28
        yield f"desc{i}", p, n
        p += n
    if p != len(d):
        raise ValueError(f"size {len(d)}, expected {p}")


def stage_fields(d):
    """data/stage/stageNNN.dat (02057640): yields (field, offset, bytes); ends exactly at len(d) or raises."""
    yield "name", 0, 16
    p = 0x32
    p += 1 + d[p]
    n = d[p]
    p += 1
    for i in range(n):  # units: id, length-prefixed name, level kind, 3 difficulties
        ln = d[p + 1]
        yield f"unit{i}", p + 2, ln
        p += 2 + ln + 1
        for _ in range(3):
            p += 4 + (2 if d[p + 2] < 3 else 28)
    n = d[p]
    p += 1
    for i in range(n):  # objects: id, length-prefixed name, 3 x 12 bytes
        ln = d[p + 1]
        yield f"object{i}", p + 2, ln
        p += 2 + ln + 36
    if p != len(d):
        raise ValueError(f"stage parse ends at {p:#x} of {len(d):#x}")


def fields(rel, d):
    """-> [(record, field, offset, bytes)] for one file; [] when the table holds no text."""
    if rel in FIXED:
        size, fs = FIXED[rel]
        if len(d) % size:
            raise ValueError(f"size {len(d)} is not a multiple of {size}")
        return [(r, f"{f}{i}" if k > 1 else f, r * size + o + i * n, n)
                for r in range(len(d) // size) for f, o, n, k in fs for i in range(k)]
    if rel in LINES:
        out, p = [], 0
        for i, ln in enumerate(d.split(b"\r\n")):
            out.append((i, "line", p, len(ln)))
            p += len(ln) + 2
        if len(out) < LINES[rel]:
            raise ValueError(f"{len(out)} lines, the game reads {LINES[rel]}")
        return out
    if rel.startswith("data/pos/"):
        return [(0, *f) for f in pos_fields(d)]
    if rel.startswith("data/stage/"):
        return [(0, *f) for f in stage_fields(d)]
    return []


def is_text(rel):
    return rel in FIXED or rel in LINES or rel.startswith(("data/pos/", "data/stage/"))


def split(rel, d):
    """-> [[kind, key, bytes]]: "raw" data between the fields, "fixed" fields (key = (record, field, size)), "pstr"
    fields with a length byte in front, "line" fields that end at a CRLF. join() writes the lengths and line ends."""
    if rel in LINES:
        return [["line", (r, f), d[o:o + n]] for r, f, o, n in fields(rel, d)]
    prefixed = rel.startswith("data/stage/")
    out, p = [], 0
    for r, f, o, n in sorted(fields(rel, d), key=lambda x: x[2]):
        pstr = prefixed and f != "name"
        start = o - 1 if pstr else o
        if start < p:
            raise ValueError(f"{rel}: field {f} of record {r} overlaps the one before")
        if start > p:
            out.append(["raw", None, d[p:start]])
        out.append(["pstr", (r, f), d[o:o + n]] if pstr else ["fixed", (r, f, n), d[o:o + n]])
        p = o + n
    if p < len(d):
        out.append(["raw", None, d[p:]])
    return out


def join(pieces):
    if pieces and pieces[0][0] == "line":
        return b"\r\n".join(b for _k, _key, b in pieces)
    out = bytearray()
    for kind, key, b in pieces:
        if kind == "pstr":
            out.append(len(b))
        elif kind == "fixed" and len(b) != key[2]:
            raise ValueError(f"field {key[1]} of record {key[0]}: {len(b)} bytes, its place holds {key[2]}")
        out += b
    return bytes(out)


def stray(d, fs):
    """Runs of 3+ kana/kanji outside the known fields."""
    m = bytearray(d)
    for _r, _f, o, n in fs:
        m[o:o + n] = b"\0" * n
    return [(x.start(), x.group().decode("cp932", "replace")) for x in
            re.finditer(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]|[\x88-\x9f][\x40-\x7e\x80-\xfc]){3,}", bytes(m))]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=str(FS))
    ap.add_argument("--show")
    ap.add_argument("n", nargs="?", type=int, default=5)
    a = ap.parse_args()
    base, bad, total, chars = Path(a.dir), 0, 0, 0
    groups = {}
    for p in sorted((base / "data").rglob("*.dat")):
        rel = p.relative_to(base).as_posix()
        d = p.read_bytes()
        try:
            fs = fields(rel, d)
            texts = [(r, f, o, n, sjis(d[o:o + n])) for r, f, o, n in fs]
        except (ValueError, IndexError) as e:
            bad += 1
            print(f"FAIL {rel}: {e}")
            continue
        if a.show and a.show in rel:
            for r, f, o, n, t in texts:
                if r < a.n and t:
                    print(f"{rel} {r:3d} {f:8s} {o:05X} {n:3d} {t}")
        jp = [t for *_x, t in texts if KANA.search(t)]
        g = groups.setdefault(rel if rel in FIXED or rel in LINES else p.parent.relative_to(base).as_posix(), [0, 0, 0])
        g[0] += 1
        g[1] += len(jp)
        g[2] += sum(map(len, jp))
        total += len(jp)
        chars += sum(map(len, jp))
        s = stray(d, fs)
        if s:
            bad += 1
            print(f"STRAY {rel}: {s[:6]}")
    if not a.show:
        for k, (n, s, c) in groups.items():
            print(f"{k:40s} files {n:3d}  JP fields {s:4d}  chars {c}")
        print(f"total {total} Japanese fields, {chars} characters, {bad} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
