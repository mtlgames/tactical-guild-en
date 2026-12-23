"""markers.py: marker texts for the marker build (tools/build.py --markers): every string replaced by a short form of its
id and a ruler, as wide and with as many lines as its box takes (docs/boxes.tsv; the Japanese width where no row says).

    python -X utf8 tools/markers.py [ID..]     # print markers (all: work/markers.tsv)

A marker reads  <id>|<ruler>  : the ruler's digits are 6 px wide and count up, the last one ends at the line's budget.
Short ids: w12n = weapon:12:name, i5d = item:5:desc, B1848 = arm9:020B1848, 004.1.6 = scn004:1:6."""
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import boxes_tsv  # noqa: E402
import engine  # noqa: E402
import gametext  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SHORT = dict(weapon="w", protector="p", skill="s", item="i", job="j", jobskill="k", quest="q", object="o", chip="c",
             unit="u", teamunit="t", confirm="C", help="H", next="N", dead="D")
RULER = "1234567890"
FIELD = re.compile(r"%%|%[-+ 0#]*\d*[a-zA-Z]")


def short(ident):
    if m := re.fullmatch(r"scn(\d+):(\d+):(\d+)(?::(\d))?", ident):
        return ".".join(x for x in m.groups() if x)
    if ident.startswith("arm9:"):
        return ident[-5:]
    if m := re.fullmatch(r"(pos|stage)(\d+):([a-z]+)(\d*)", ident):
        return f"{'P' if m[1] == 'pos' else 'S'}{int(m[2])}{m[3][0]}{m[4]}"
    kind, rec, *field = ident.split(":")
    return SHORT[kind] + rec + (field[0][0] if field else "")


def jp_width(line):
    """Pixels of a Japanese line in the game's own font: 6 per byte; a variable as 6 characters."""
    return 6 * len(gametext.encode(line.replace("%s", "123456789012")))


def ruler(head, width):
    """head|1234.. , at most width px; at least the head, cut if it has to be"""
    out = head
    while engine.text_width(out) > width:
        out = out[:-1]
    if engine.text_width(out + "|") <= width:
        out += "|"
        n = 0
        while engine.text_width(out + RULER[n % 10]) <= width:
            out += RULER[n % 10]
            n += 1
    return out


def marker(e, budgets):
    lines = e["jp"].split(gametext.BREAK)
    if e.get("enc"):
        return gametext.BREAK.join(["TG-EN " + x[-8:] for x in [e["id"]]] + ["marker"] * (len(lines) - 1))
    fields = [m for m in FIELD.findall(e["jp"]) if m != "%%"] if e["id"][:3] in ("arm", "con", "hel", "nex", "dea") else []
    px, count = budgets.get(e["box"]) or (max(map(jp_width, lines)), len(lines))
    if e["box"] not in ("msg", "shout"):
        count = len(lines)
    head = short(e["id"])
    if fields and e["box"] not in ("msg", "shout"):  # keep the fields, in order
        return head + " " + "/".join(fields)
    if e["box"] == "typed_name":  # the name entry has no | key
        return head
    out = [ruler(head if i == 0 else chr(0x61 + i), px) for i in range(count)]
    return gametext.BREAK.join(out)


def markers(wide=0):
    """wide: no budgets, but every ruler that many times as wide as the group's longest Japanese line, to find a limit"""
    budgets = {r["group"]: (r["px"], r["lines"]) for r in boxes_tsv.load()}
    if wide:
        most = {}
        for d in gametext.load().values():
            for e in d.get("entries", []):
                lines = e["jp"].split(gametext.BREAK)
                px, n = most.get(e["box"], (0, 0))
                most[e["box"]] = (max(px, *map(jp_width, lines)), max(n, len(lines)))
        budgets = {g: (min(int(px * wide), 250), n) for g, (px, n) in most.items()}
    return {e["id"]: marker(e, budgets) for d in gametext.load().values() for e in d.get("entries", [])}


if __name__ == "__main__":
    all_ = markers()
    if sys.argv[1:]:
        for i in sys.argv[1:]:
            print(i, all_[i])
    else:
        p = ROOT / "work" / "markers.tsv"
        p.write_text("".join(f"{i}\t{t}\n" for i, t in all_.items()), encoding="utf-8", newline="\n")
        print(p, len(all_))
