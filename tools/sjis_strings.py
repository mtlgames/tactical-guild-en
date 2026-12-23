"""List Shift-JIS / ASCII strings in a binary: offset (or RAM address), byte length, text.

usage: python -X utf8 tools/sjis_strings.py FILE [--base 0x02000000] [--min 2] [--jp] [--range A:B]
--jp keeps only strings with at least one double-byte character.
"""
import argparse
import re
import sys

PAT = re.compile(rb"(?:[\x20-\x7e\n\r\t]|[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc])+")

OKSYM = set("、。「」『』・…ー～〜―－！？♪★☆○●◎□■△▲▽▼→←↑↓※　々〇×÷±＋＝【】（）：；／％＆＃＊＠∞♂♀℃￥≪≫")


def strings(data, minlen=2, jp=False):
    for m in PAT.finditer(data):
        raw = m.group()
        try:
            text = raw.decode("cp932")
        except UnicodeDecodeError:
            continue
        if len(text) < minlen:
            continue
        if jp and not any(ord(c) > 0x7F for c in text):
            continue
        yield m.start(), len(raw), text


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--base", type=lambda s: int(s, 0), default=0)
    ap.add_argument("--min", type=int, default=2)
    ap.add_argument("--jp", action="store_true")
    ap.add_argument("--range")
    ap.add_argument("--cstr", action="store_true", help="only NUL-delimited strings of common characters")
    a = ap.parse_args()
    data = open(a.file, "rb").read()
    lo, hi = 0, len(data)
    if a.range:
        lo, hi = (int(x, 0) for x in a.range.split(":"))
    for off, n, text in strings(data[lo:hi], a.min, a.jp):
        o = off + lo
        if a.cstr and not ((o == 0 or data[o - 1] == 0) and (o + n >= len(data) or data[o + n] == 0)
                           and all(c < "\x7f" or c in OKSYM or "\u3040" <= c <= "\u30ff"
                                   or "\u4e00" <= c <= "\u9fff" or "\uff00" <= c <= "\uff5e" for c in text)):
            continue
        print(f"{o + a.base:08X} {n:4d} {text!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
