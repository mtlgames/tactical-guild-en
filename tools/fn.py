"""ARM9 function browser (ARM mode, unpacked arm9.bin): bounds, callers, literals with strings.

usage: python -X utf8 tools/fn.py dis ADDR [--max N]     whole function holding ADDR, literals resolved
       python -X utf8 tools/fn.py callers ADDR           BL sites (with their function) and pointer words
       python -X utf8 tools/fn.py refs LO [HI]           literal words in LO..HI and the functions that load them
       python -X utf8 tools/fn.py rng LO [HI]            compact listing of LO..HI (default: to the function's end)
Function starts are guessed from BL targets, code pointers in data and code after a return.
"""
import argparse
import bisect
import struct
import sys
from pathlib import Path

import capstone

ROOT = Path(__file__).resolve().parent.parent
BASE = 0x02000000
D = (ROOT / "work" / "unpacked" / "arm9.bin").read_bytes()
CODE_END = 0x0209E000
W = struct.unpack(f"<{len(D) // 4}I", D[:len(D) // 4 * 4])


def bl_target(pc, w):
    if (w & 0x0F000000) == 0x0B000000 and (w >> 28) != 0xF:
        off = w & 0xFFFFFF
        if off & 0x800000:
            off -= 0x1000000
        return pc + 8 + off * 4
    return None


def index():
    starts, calls = set(), {}
    for i in range((CODE_END - BASE) // 4):
        t = bl_target(BASE + i * 4, W[i])
        if t and BASE <= t < CODE_END:
            calls.setdefault(t, []).append(BASE + i * 4)
            starts.add(t)
    for i, w in enumerate(W):  # code pointers to a push
        if BASE <= w < CODE_END and w % 4 == 0 and (W[(w - BASE) // 4] & 0xFFFF4000) == 0xE92D4000:
            starts.add(w)
    return sorted(starts), calls


STARTS, CALLS = index()


def func_of(a):
    i = bisect.bisect_right(STARTS, a) - 1
    return STARTS[i] if i >= 0 else BASE


def cstr(a):
    if not BASE <= a < BASE + len(D):
        return None
    raw = D[a - BASE:a - BASE + 80].split(b"\0")[0]
    if len(raw) < 2:
        return None
    try:
        s = raw.decode("cp932")
    except UnicodeDecodeError:
        return None
    return s if all(c >= " " or c in "\n\t" for c in s) else None


def dis(addr, mx):
    s = func_of(addr)
    i = bisect.bisect_right(STARTS, s)
    e = STARTS[i] if i < len(STARTS) else CODE_END
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    print(f"; function {s:08X}-{e:08X}, {len(CALLS.get(s, []))} callers")
    lits, n, a = set(), 0, s
    while a < e and n < mx:
        w = W[(a - BASE) // 4]
        if a in lits:
            a += 4
            continue
        ins = next(md.disasm(struct.pack("<I", w), a), None)
        if ins is None:
            print(f"{a:08X} .word {w:08X}")
            a += 4
            continue
        note = ""
        if (w & 0x0F7F0000) == 0x051F0000:
            off = w & 0xFFF
            la = a + 8 + (off if w & 0x800000 else -off)
            lits.add(la)
            v = W[(la - BASE) // 4]
            t = cstr(v)
            note = f" ; ={v:08X}" + (f" {t!r}" if t else "")
        print(f"{a:08X} {ins.mnemonic} {ins.op_str}{note}")
        n += 1
        a += 4


SHORT = (("#0x", "#"), (", ", ","), ("lsl #", "<<"), ("lsr #", ">>"), ("[pc,", "[pc "))


def compact(lo, hi):
    """Several instructions a line, a new line at every branch target; literal loads show the value."""
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    code = {i.address: i for i in (next(md.disasm(struct.pack("<I", W[(a - BASE) // 4]), a), None)
                                   for a in range(lo, hi, 4)) if i}
    targets = {int(i.op_str.split("#")[-1], 16) for i in code.values()
               if i.mnemonic[0] == "b" and i.mnemonic[:3] != "bic" and "#0x" in i.op_str}
    lits, line = set(), ""
    for a in range(lo, hi, 4):
        w = W[(a - BASE) // 4]
        if a in lits:
            continue
        i = code.get(a)
        t = f".word {w:X}" if i is None else f"{i.mnemonic} {i.op_str}"
        for old, new in SHORT:
            t = t.replace(old, new)
        t = t.replace("#20", "2") if i is not None and i.mnemonic[0] == "b" else t
        if (w & 0x0F7F0000) == 0x051F0000:
            la = a + 8 + ((w & 0xFFF) if w & 0x800000 else -(w & 0xFFF))
            lits.add(la)
            v = W[(la - BASE) // 4]
            s = cstr(v)
            t = f"{i.mnemonic} {i.op_str.split(',')[0]}=${v:X}" + (f"{s!r}" if s else "")
        if a in targets or len(line) > 110 or not line:
            if line:
                print(line)
            line = f"{a & 0xFFFFFF:X}{':' if a in targets else ' '} {t}"
        else:
            line += "; " + t
    print(line)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["dis", "callers", "refs", "rng"])
    ap.add_argument("addr", type=lambda s: int(s, 16))
    ap.add_argument("hi", nargs="?", type=lambda s: int(s, 16))
    ap.add_argument("--max", type=int, default=2000)
    a = ap.parse_args()
    if a.cmd == "dis":
        dis(a.addr, a.max)
    elif a.cmd == "rng":
        i = bisect.bisect_right(STARTS, a.addr)
        compact(a.addr, a.hi or (STARTS[i] if i < len(STARTS) else CODE_END))
    elif a.cmd == "callers":
        for c in CALLS.get(a.addr, []):
            print(f"bl  {c:08X} in {func_of(c):08X}")
        for i, w in enumerate(W):
            if w == a.addr:
                print(f"ptr {BASE + i * 4:08X}" + (f" in {func_of(BASE + i * 4):08X}" if i * 4 + BASE < CODE_END else ""))
    else:
        hi = a.hi or a.addr
        for i, w in enumerate(W):
            if a.addr <= w <= hi:
                p = BASE + i * 4
                print(f"{p:08X} -> {w:08X}" + (f" in {func_of(p):08X}" if p < CODE_END else " data") + f" {cstr(w)!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
