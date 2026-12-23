"""Save editor: read, change and re-sum the game's 8 KB EEPROM save (layout: docs/re/savegame.md).

usage: python -X utf8 tools/debug/save.py show FILE
       python -X utf8 tools/debug/save.py edit IN OUT [--slot 0] FIELD=VALUE..
       python -X utf8 tools/debug/save.py base OUT      the game writes one itself: map scene, full party, both slots
       python -X utf8 tools/debug/save.py cases DIR     the edited saves tools/debug_check.py loads in the game
fields: chapter, route, place, scenario, stage, difficulty, money, flag<N>, item<N> (0-31 of item N, all = every one),
        level<U>, exp<U> (unit slot 0-27), name<U> (12 bytes of Shift-JIS), quest<N> (0/1)
FILE may be a raw .sav or DeSmuME's .dsv (its 122-byte footer is kept).
"""
import argparse
import re
import shutil
import subprocess
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(ROOT / "tools"))

SIZE = 0x2000
SLOT, SLOT_STEP, SLOT_SUM = 0x20, 0x689, 0x685  # slot n at 0x20 + n * 0x689; CRC32 of its first 0x685 bytes follows
USED, FLAGS, SCENARIO, STAGE, DIFFICULTY = 0x00, 0x01, 0x82, 0x84, 0x85
UNITS, UNIT_SIZE, UNIT_COUNT = 0x86, 44, 28  # 20 party units, then 8 stored ones
ITEMS, ITEM_COUNT = 0x556, 0x1A7  # 3 counts of 5 bits per u16
MONEY, QUESTS = 0x670, 0x674
NAMED_FLAGS = {"chapter": 0, "route": 0x59, "place": 0x5A}


class Slot:
    def __init__(self, data, n):
        self.data, self.off = data, SLOT + n * SLOT_STEP

    def u(self, p, size):
        return int.from_bytes(self.data[self.off + p:self.off + p + size], "little")

    def put(self, p, size, v):
        if not 0 <= v < 1 << (8 * size):
            sys.exit(f"save.py: {v} does not fit in {size} byte(s)")
        self.data[self.off + p:self.off + p + size] = v.to_bytes(size, "little")

    def sum(self):
        return zlib.crc32(self.data[self.off:self.off + SLOT_SUM])

    def valid(self):
        return self.sum() == self.u(SLOT_SUM, 4)

    def item(self, i, v=None):
        p, shift = ITEMS + i // 3 * 2, i % 3 * 5
        w = self.u(p, 2)
        if v is not None:
            if not 0 <= v <= 31:
                sys.exit("save.py: item counts are 0-31")
            self.put(p, 2, w & ~(31 << shift) | v << shift)
        return w >> shift & 31

    def field(self, name, v=None):
        """Read a field, or write it when v (a string) is given."""
        num = int(v, 0) if v is not None and not name.startswith("name") else None
        m = re.fullmatch(r"([a-z]+?)(\d+|all)?", name)
        key, i = (m[1], m[2]) if m else (name, None)
        if key == "item":
            for k in range(ITEM_COUNT) if i == "all" else [self.index(i, ITEM_COUNT)]:
                r = self.item(k, num)
            return r
        if key == "quest":
            i = self.index(i, 0x38)
            if num is not None:
                self.put(QUESTS + i // 8, 1, self.u(QUESTS + i // 8, 1) & ~(1 << i % 8) | (num & 1) << i % 8)
            return self.u(QUESTS + i // 8, 1) >> i % 8 & 1
        if key == "name":
            p = self.off + UNITS + UNIT_SIZE * self.index(i, UNIT_COUNT) + 4
            if v is not None:
                raw = v.encode("cp932")
                if len(raw) > 11:
                    sys.exit("save.py: names are 11 bytes at most")
                self.data[p:p + 12] = raw.ljust(12, b"\0")
            return bytes(self.data[p:p + 12]).split(b"\0")[0].decode("cp932", "replace")
        if key in NAMED_FLAGS and i is None:
            p, size = FLAGS + NAMED_FLAGS[key], 1
        elif key == "flag":
            p, size = FLAGS + self.index(i, 0x80), 1
        elif key in ("level", "exp"):
            p, size = UNITS + UNIT_SIZE * self.index(i, UNIT_COUNT) + (key == "exp"), 1
        elif key == "difficulty" and i is None:
            if num is not None:
                self.put(DIFFICULTY, 1, self.u(DIFFICULTY, 1) & ~3 | num & 3)
            return self.u(DIFFICULTY, 1) & 3
        elif key in ("scenario", "stage", "money") and i is None:
            p, size = {"scenario": (SCENARIO, 2), "stage": (STAGE, 1), "money": (MONEY, 4)}[key]
        else:
            sys.exit(f"save.py: no field {name}")
        if num is not None:
            self.put(p, size, num)
        return self.u(p, size)

    @staticmethod
    def index(i, n):
        if i is None or not i.isdigit() or int(i) >= n:
            sys.exit(f"save.py: number {i} is not 0-{n - 1}")
        return int(i)


def load(path):
    d = bytearray(Path(path).read_bytes())
    if len(d) < SIZE:
        sys.exit(f"save.py: {path} is {len(d)} bytes, want at least {SIZE}")
    return d


def edit(src, dst, changes, slot=0):
    d = load(src)
    s = Slot(d, slot)
    if not s.valid() or s.u(USED, 1) != 1:
        sys.exit(f"save.py: slot {slot} of {src} holds no valid save")
    for name, v in changes.items():
        s.field(name, v)
    s.put(SLOT_SUM, 4, s.sum())
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    Path(dst).write_bytes(d)


def base(dst, rom=ROOT / "rom" / "Tactical Guild (Japan).nds"):
    """Cold boot, warp to the map with a party, save in slot 1: the file is the game's own work."""
    from skill import SKILL
    out = ROOT / "work" / "qa" / "mksave"
    shutil.rmtree(out, ignore_errors=True)
    r = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(rom), "--out", str(out),
                        "--script", str(ROOT / "tools/debug/warp.lua"), "--var", "SCENE='map_save'",
                        "--var", "STEPS='a 60 a 180'", "--frames", "1100"], capture_output=True, text=True, cwd=ROOT)
    made = next(iter(out.glob("*.dsv")), None)
    if r.returncode or not made or not Slot(load(made), 0).valid() or Slot(load(made), 0).u(USED, 1) != 1:
        sys.exit(f"save.py: the game wrote no save ({out})")
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(made, dst)


CASES = {
    "map_ch1": {"chapter": "1", "money": "777", "place": "0"},
    "map_ch9_rich": {"chapter": "9", "route": "2", "money": "9999999", "itemall": "31"},
    "map_ch14_level99": {"chapter": "14", "route": "1", "level0": "99", "exp0": "98", "place": "0"},
    "long_name": {"name0": "ＷＷＷＷＷ", "chapter": "5"},
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["show", "edit", "base", "cases"])
    ap.add_argument("args", nargs="+")
    ap.add_argument("--slot", type=int, choices=[0, 1], default=0)
    a = ap.parse_args()
    if a.cmd == "show":
        for n in (0, 1):
            s = Slot(load(a.args[0]), n)
            state = "ok" if s.valid() else "BAD SUM"
            if s.u(USED, 1) != 1:
                print(f"slot {n}: empty ({state})")
                continue
            f = " ".join(f"{k}={s.field(k)}" for k in ("chapter", "route", "place", "scenario", "stage", "difficulty", "money"))
            print(f"slot {n}: {state} {f}")
            print("  units:", " ".join(f"{s.field(f'name{u}')}:{s.field(f'level{u}')}" for u in range(UNIT_COUNT)
                                       if s.field(f"level{u}")))
    elif a.cmd == "edit":
        edit(a.args[0], a.args[1], dict(x.split("=", 1) for x in a.args[2:]), a.slot)
    elif a.cmd == "base":
        base(a.args[0])
    else:
        d = Path(a.args[0])
        base(d / "base.dsv")
        for name, changes in CASES.items():
            edit(d / "base.dsv", d / f"{name}.dsv", changes)
        print(f"{len(CASES) + 1} saves -> {d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
