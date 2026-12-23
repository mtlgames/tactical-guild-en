"""scenario/scenarioNNN.dat codec: decode() to blocks of commands, encode() back (docs/re/scenario.md).

File: u16 block count, then per block: u8 a, u8 b, u8 c, u16 command count, commands. All big-endian.
Command: u8 opcode + fixed-size arguments (ARGS, read off each class's parse method in ARM9).

usage: python -X utf8 tools/scenario.py [--dir work/unpacked/fs/scenario] [--dump NNN] [--stats]
Without options: decode and re-encode every file and compare the bytes (exit 1 on a difference).
"""
import argparse
import collections
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "work" / "unpacked" / "fs" / "scenario"
LINE = 0x22  # bytes per text line in the file (0x40 in RAM)
MSG, CHOICE = 0x00, 0x01
ARGS = {
    0x00: 3 * LINE + 7, 0x01: 6 * (LINE + 2), 0x02: 4, 0x03: 0, 0x04: 6, 0x05: 3, 0x06: 3, 0x07: 2, 0x08: 2,
    0x09: 3, 0x0A: 2, 0x0B: 5, 0x0C: 7, 0x0D: 6, 0x0E: 3, 0x0F: 3, 0x10: 4, 0x11: 5, 0x12: 1, 0x13: 0, 0x14: 3,
    0x15: 2, 0x16: 3, 0x17: 3, 0x18: 1, 0x19: 3, 0x1A: 2, 0x1B: 1, 0x1C: 1, 0x1D: 0, 0x1E: 0, 0x1F: 2, 0x20: 0,
    0x21: 3, 0x22: 0, 0x23: 1, 0x24: 5, 0x25: 4, 0x26: 1, 0x27: 1, 0x28: 3, 0x29: 3, 0x2A: 5, 0x2B: 3, 0x2C: 5,
    0x2D: 2, 0x2E: 2, 0x2F: 1, 0x30: 4, 0x31: 4, 0x32: 5, 0x33: 5, 0x34: 0, 0x35: 2, 0x36: 1, 0x37: 2, 0x38: 0,
    0x39: 1,
}


CSTR = 0  # line size that stands for "NUL-terminated": the files of the English build


def args_size(op, line, d, p):
    """Bytes of a command's arguments, which start at d[p]"""
    if line == CSTR and op in (MSG, CHOICE):
        q = p
        for _ in range(3 if op == MSG else 6):
            q = d.index(0, q) + 1 + (2 if op == CHOICE else 0)
        return q - p + (7 if op == MSG else 0)
    return ARGS[op]


def line_size(arm9):
    """LINE or CSTR: how the scenario files of a ROM keep their lines, from its unpacked ARM9 (the message parser's
    "mov r6, #22h", which asm/engine.asm replaces by a call)."""
    return LINE if arm9[0x7F12C:0x7F130] == b"\x22\x60\xa0\xe3" else CSTR


def decode(d, line=LINE):
    """-> [(a, b, c, [(offset, opcode, args)])]; ValueError when the file is not consumed exactly."""
    n = struct.unpack_from(">H", d, 0)[0]
    p, blocks = 2, []
    for _ in range(n):
        a, b, c, cnt = struct.unpack_from(">BBBH", d, p)
        p += 5
        cmds = []
        for _ in range(cnt):
            op = d[p]
            if op not in ARGS:
                raise ValueError(f"unknown opcode {op:02X} at {p:#x}")
            size = args_size(op, line, d, p + 1)
            if p + 1 + size > len(d):
                raise ValueError(f"command {op:02X} at {p:#x} runs past the end")
            cmds.append((p, op, d[p + 1:p + 1 + size]))
            p += 1 + size
        blocks.append((a, b, c, cmds))
    if p != len(d):
        raise ValueError(f"{len(d) - p} bytes left at {p:#x}")
    return blocks


def encode(blocks):
    out = bytearray(struct.pack(">H", len(blocks)))
    for a, b, c, cmds in blocks:
        out += struct.pack(">BBBH", a, b, c, len(cmds))
        for _off, op, args in cmds:
            out.append(op)
            out += args
    return bytes(out)


def msg_lines(args, line=LINE):
    if line == CSTR:
        *lines, tail = args.split(b"\0", 3)
        return lines, tail
    return [args[i * line:(i + 1) * line] for i in range(3)], args[3 * line:]


def choices(args, line=LINE):
    """-> [(raw text, jump target)] x 6"""
    if line == CSTR:
        out, p = [], 0
        for _ in range(6):
            q = args.index(0, p)
            out.append((args[p:q], struct.unpack_from(">H", args, q + 1)[0]))
            p = q + 3
        return out
    n = line + 2
    return [(args[i * n:i * n + line], struct.unpack_from(">H", args, i * n + line)[0]) for i in range(6)]


def text(raw):
    return raw.split(b"\0")[0].decode("cp932", "backslashreplace")


def dump(blocks):
    for i, (a, b, c, cmds) in enumerate(blocks):
        print(f"== block {i} ({a:02X} {b:02X} {c:02X}) {len(cmds)} commands")
        for k, (off, op, args) in enumerate(cmds):
            if op == MSG:
                lines, tail = msg_lines(args)
                print(f"{k:4d} {off:05X} MSG {tail.hex(' ')} " + " / ".join(text(x) for x in lines))
            elif op == CHOICE:
                print(f"{k:4d} {off:05X} CHOICE " + " | ".join(f"{text(t)}->{j}" for t, j in choices(args)))
            else:
                print(f"{k:4d} {off:05X} {op:02X} {args.hex(' ')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=str(DIR))
    ap.add_argument("--dump", type=int)
    ap.add_argument("--stats", action="store_true")
    a = ap.parse_args()
    if a.dump is not None:
        dump(decode((Path(a.dir) / f"scenario{a.dump:03d}.dat").read_bytes()))
        return 0
    bad, ops, chars, msgs, chs = 0, collections.Counter(), 0, 0, 0
    files = sorted(Path(a.dir).glob("scenario*.dat"))
    for f in files:
        d = f.read_bytes()
        try:
            bl = decode(d)
            if encode(bl) != d:
                raise ValueError("re-encoding differs")
        except (ValueError, struct.error, IndexError) as e:
            bad += 1
            print(f"{f.name}: {e}")
            continue
        for *_h, cmds in bl:
            for _o, op, args in cmds:
                ops[op] += 1
                if op == MSG:
                    msgs += 1
                    chars += sum(len(text(x)) for x in msg_lines(args)[0])
                elif op == CHOICE:
                    chs += sum(1 for t, _j in choices(args) if text(t))
    print(f"{len(files) - bad}/{len(files)} files roundtrip; {msgs} messages, {chars} characters, {chs} choice labels")
    if a.stats:
        print(" ".join(f"{k:02X}:{v}" for k, v in sorted(ops.items())))
    return 1 if bad or not files else 0


if __name__ == "__main__":
    sys.exit(main())
