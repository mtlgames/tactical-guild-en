"""String viewer: show any string by its id in the game's own message box, on a ROM or a build.

usage: python -X utf8 tools/debug/view.py ID.. [--rom ROM] [--out work/qa/view] [--list] [--jobs 6]
ids:  every id in script/     scn004:1:5, item:5:name, pos003:desc, confirm:21, arm9:020B1848 .. (docs/re/script-format.md)
      scnNNN                  every message and choice of a scenario (scnNNN:BLOCK, scnNNN:BLOCK:COMMAND for fewer)
      <table path>            every text field of a data table, e.g. data/weapon/weapondata.dat
      <table path>:REC:FIELD  one field (REC:* or *:FIELD work too)
      arm9:AAAAAAAA           the string at that RAM address
A scenario message keeps its own box style, speaker and face side; the other strings are put into a plain message
box, wrapped at the box's 34 bytes per line and 3 lines. Shots: OUT/f<page>.png (sheet.py makes a contact sheet of
them); OUT/index.tsv maps page to id. Exit 1 when a page was not drawn (checked in the game's memory: the text the box holds is the text asked for).
"""
import argparse
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ndspy.codeCompression
import ndspy.rom

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gametext  # noqa: E402
import scenario  # noqa: E402
import tables  # noqa: E402
from skill import SKILL  # noqa: E402
from unpack import walk  # noqa: E402

LINE, LINES = scenario.LINE, 3
MSG, CHOICE, END = 0x00, 0x01, 0x34
JOIN_HERO = bytes([0x0F, 1, 0, 1])  # unit 1 joins at level 1
PLAIN_TAIL =bytes([0, 0, 0, 0, 0, 2, 0])  # normal box, stays open, no name plate
PAGES = 60  # messages per boot


class Rom:
    def __init__(self, path):
        rom = ndspy.rom.NintendoDSRom.fromFile(str(path))
        self.ids = dict(walk(rom.filenames))
        self.files = rom.files
        self.arm9 = ndspy.codeCompression.decompress(rom.arm9)

    def file(self, name):
        if name not in self.ids:
            sys.exit(f"view.py: no file {name}")
        return bytes(self.files[self.ids[name]])


def split(raw):
    """Shift-JIS bytes -> chunks of at most LINE bytes that cut no character."""
    out, line = [], b""
    for part in raw.replace(b"\r", b"").split(b"\n"):
        i = 0
        while i < len(part):
            n = 2 if part[i] in range(0x81, 0xA0) or part[i] in range(0xE0, 0xFD) else 1
            if len(line) + n > LINE:
                out.append(line)
                line = b""
            line += part[i:i + n]
            i += n
        out.append(line)
        line = b""
    return [x for x in out if x]


def plain(raw):
    """One string -> MSG argument blocks. % is doubled: messages go through sprintf."""
    lines = split(raw.split(b"\0")[0].replace(b"%", b"%%"))
    for i in range(0, len(lines), LINES):
        page = (lines[i:i + LINES] + [b""] * LINES)[:LINES]
        yield b"".join(x.ljust(LINE, b"\0") for x in page) + PLAIN_TAIL


def match(want, got):
    return want in (None, "", "*") or want == got


def table_id(rom, ident):
    """A script/ id (item:5:name, pos003:desc, confirm:21) or a path id -> (path, record, field)"""
    head, _, rest = ident.partition(":")
    if m := re.fullmatch(r"(pos|stage)(\d+)", head):
        return next(n for n in rom.ids if re.fullmatch(rf"data/{m[1]}/\D+{m[2]}\.dat", n)), "0", rest
    rec, _, field = rest.partition(":")
    return {v: k for k, v in gametext.ALIAS.items()}.get(head, head), rec, field


def pages(rom, ident):
    """-> [(id, command bytes)]"""
    out = []
    if m := re.fullmatch(r"scn(\d+)(?::(\d+))?(?::(\d+))?(?::\d)?", ident):
        n, block, cmd = m.groups()
        for b, (_a, _b, _c, cmds) in enumerate(scenario.decode(rom.file(f"scenario/scenario{int(n):03d}.dat"))):
            for c, (_off, op, args) in enumerate(cmds):
                if not (match(block, str(b)) and match(cmd, str(c))):
                    continue
                if op == MSG and args[:LINE * LINES].strip(b"\0"):
                    t = LINE * LINES  # tail bytes 2-4 close the box by itself, which would skip pages here
                    out.append((f"scn{int(n):03d}:{b}:{c}",
                                bytes([MSG]) + bytes(args[:t + 2]) + bytes(3) + bytes(args[t + 5:])))
                elif op == CHOICE:
                    out.append((f"scn{int(n):03d}:{b}:{c}", bytes([CHOICE]) + bytes(args)))
    elif m := re.fullmatch(r"arm9:(?:0x)?([0-9A-Fa-f]{7,8})", ident):
        a = int(m[1], 16) - 0x02000000
        if not 0 <= a < len(rom.arm9):
            sys.exit(f"view.py: {ident} is outside the ARM9")
        out += [(ident, bytes([MSG]) + p) for p in plain(bytes(rom.arm9[a:a + 0x200]))]
    else:
        path, rec, field = table_id(rom, ident)
        d = rom.file(path)
        entries = {}
        for r, f, o, n in tables.fields(path, d):
            raw, stem = d[o:o + n].split(b"\0")[0], f.rstrip("0123456789")
            if path in tables.LINES:
                if rec and field != "line" and int(rec) + len(entries.get(rec, [])) == r and raw:
                    entries.setdefault(rec, []).append(raw)  # one message: from line rec to the next blank one
                elif match(rec, str(r)) and match(field, f):
                    entries[r] = [raw]
            elif match(rec, str(r)) and (match(field, f) or field == stem):
                entries.setdefault(f"{r}:{f if field == f or stem in ('unit', 'object') else stem}", []).append(raw)
        for k, lines in entries.items():
            out += [(f"{ident.partition(':')[0]}:{k}", bytes([MSG]) + p) for p in plain(b"\n".join(lines))]
    if not out:
        print(f"view.py: {ident}: no text there, skipped")
    return out


def blob(cmds):
    """One event block that starts by itself: the hero joins (%s = his name), then the messages. A choice's six
    answers all go on to the next command."""
    body = b""
    cmds = [JOIN_HERO, *cmds]
    for i, c in enumerate(cmds):
        if c[0] == CHOICE:
            c = bytes([CHOICE]) + b"".join(c[1 + k * 36:1 + k * 36 + LINE] + (i + 1).to_bytes(2, "big") for k in range(6))
        body += c
    return bytes(3) + (len(cmds) + 1).to_bytes(2, "big") + body + bytes([END])


def texts(cmd):
    """The strings the game should draw for one command."""
    n, size = (LINES, LINE) if cmd[0] == MSG else (6, 36)
    raw = [cmd[1 + i * size:1 + i * size + LINE].split(b"\0")[0] for i in range(n)]
    return [x.replace(b"%%", b"%") for x in raw if x]


def run(rom, out, part):
    k, items = part
    d = out / "_run" / str(k)
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    (d / "event.bin").write_bytes(blob([c for _i, c in items]))
    cmd = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(rom), "--out", str(d),
           "--script", str(ROOT / "tools/debug/warp.lua"), "--script", str(ROOT / "tools/debug/view.lua"),
           "--var", f"BLOB='{(d / 'event.bin').as_posix()}'", "--var", f"PAGES={len(items)}",
           "--frames", str(1200 + 420 * len(items))]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf8", errors="replace", cwd=ROOT)
    log = (d / "log.txt").read_bytes() if (d / "log.txt").exists() else b""
    drawn = {}
    for m in re.finditer(rb"^PAGE (\d+) (.*?)\r?$", log, re.M):
        drawn.setdefault(int(m[1]), []).append(m[2])
    return k, r.returncode, drawn


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--rom", default=str(ROOT / "rom" / "Tactical Guild (Japan).nds"))
    ap.add_argument("--out", default="work/qa/view")
    ap.add_argument("--list", action="store_true", help="print the ids and texts, don't boot")
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    rom = Rom(a.rom)
    items = [p for i in a.ids for p in pages(rom, i)]
    if not items:
        return 1
    if a.list:
        for i, c in items:
            print(i, " / ".join(t.decode("cp932", "backslashreplace") for t in texts(c)), sep="\t")
        return 0
    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    parts = [(k, items[k * PAGES:(k + 1) * PAGES]) for k in range((len(items) + PAGES - 1) // PAGES)]
    bad, index = [], []
    with ThreadPoolExecutor(a.jobs) as ex:
        for k, rc, drawn in ex.map(lambda p: run(Path(a.rom).resolve(), out, p), parts):
            for n, (ident, cmd) in enumerate(parts[k][1]):
                page, shot = k * PAGES + n + 1, out / "_run" / str(k) / f"page{n + 1}.png"
                want, got = texts(cmd), drawn.get(n + 1, [])
                hero = [re.escape(w).replace(b"%s", b".+") for w in want]
                ok = shot.exists() and all(any(re.fullmatch(h, g, re.S) for g in got) for h in hero)
                if shot.exists():
                    shutil.move(str(shot), out / f"f{page:06d}.png")  # sheet.py's frame name
                index.append((page, ident, "ok" if ok else "MISS", " / ".join(t.decode("cp932", "replace") for t in want)))
                if not ok:
                    bad.append(f"{ident}: want {len(want)} lines, box held {len(got)} (exit {rc}, run {k})")
    with open(out / "index.tsv", "w", encoding="utf8", newline="\n") as f:
        f.writelines("\t".join(map(str, r)) + "\n" for r in index)
    print(f"{len(items) - len(bad)}/{len(items)} pages shown -> {out}")
    for b in bad[:20]:
        print("MISS", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
