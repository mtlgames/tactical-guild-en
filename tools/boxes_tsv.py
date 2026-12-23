"""boxes_tsv.py: the width gate (phase 5): every text group has a measured box with a shot, every English line fits it.

    python -X utf8 tools/boxes_tsv.py check          # writes work/text.tsv, runs the skill's boxes.py and the pixel lint
    python -X utf8 tools/boxes_tsv.py widest [N]     # the N widest English lines per group, in pixels

docs/boxes.tsv, one row per `box` value of script/: group, wrap (px: this lint owns the width), line_max in pixels,
shot, note, lines (most lines an entry may have). Widths are those of the English font, tools/engine.py."""
import re
import subprocess
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import engine  # noqa: E402
import gametext  # noqa: E402
from skill import SKILL  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BOXES = ROOT / "docs" / "boxes.tsv"
TEXT = ROOT / "work" / "text.tsv"
COLS = 6
NAME_PX = 60  # widest hero name: ten letters of 6 px
# what stands in for %s elsewhere: by a word of the Japanese line, else by group. Values of the detail panel have their
# own budgets (range, target, effect); 得意地形 takes a chip_name (tests/test_engine.py checks that the widest fits);
# the others are names of units, objects or items.
FIELD_PX = {"性別": 40, "得意地形": 54,"間合い": 58, "対象": 58, "効果": 60, "condition": 66, "reward_prefix": 96, "confirm": 96}
FIELD = re.compile(r"%%|%[-+ 0#]*\d*[a-zA-Z]?")
FORMATTED = ("msg", "shout", "dead")  # every line goes through sprintf, with the hero's name as its only value
PLAIN = ("jobskill_name",)  # drawn as it is, no printf: "10%UP"
OTHER_FONT = ("banner", "download")  # UTF-16, drawn by the DS menu: no box of ours (limits in bytes, tools/gametext.py)


def load():
    """-> [{group, wrap, px, shot, note, lines}]"""
    out = []
    if BOXES.exists():
        for n, line in enumerate(BOXES.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip() and not line.startswith("#"):
                c = line.split("\t")
                if len(c) != COLS:
                    raise SystemExit(f"{BOXES.name}:{n}: {len(c)} columns, want {COLS}")
                out.append(dict(group=c[0], wrap=c[1], px=int(c[2]), shot=c[3], note=c[4], lines=int(c[5])))
    return out


def rows():
    """Every entry the game draws: (id, group, jp, en)"""
    return [(e["id"], e["box"], e["jp"], e.get("en", "")) for d in gametext.load().values()
            for e in d.get("entries", []) if e["box"] not in OTHER_FONT]


def field_px(group, jp):
    return next((px for word, px in FIELD_PX.items() if word in jp or word == group), NAME_PX)


def line_width(line, field=NAME_PX):
    """Pixels of an English line: %s as `field` pixels, %d as four digits, %3d as three."""
    line = re.sub(r"%(\d+)d", lambda m: "0" * int(m[1]), line.replace("%%", "%"))
    n = line.count("%s")
    return engine.text_width(line.replace("%s", "").replace("%d", "0000")) + n * field


def problems(b, group, jp, en, most=None):
    """-> what is wrong with one English text in box b (a row of load()); most: lines the code fetches, if fewer"""
    bad, lines = [], en.split(gametext.BREAK)
    want, have = ([m for m in FIELD.findall(x) if m != "%%"] for x in (jp, en))
    if group not in PLAIN and (want or group in FORMATTED) and have != want[:len(have)]:  # no value: reads garbage
        bad.append(f"fields {have}, the game fills {want} in that order (a percent sign is %%)")
    if group in FORMATTED and any(x.count("%s") > 1 for x in lines) and not any(
            x.count("%s") > 1 for x in jp.split(gametext.BREAK)):  # each line is a sprintf of its own with one value
        bad.append("two %s in one line: the second has no value")
    if group == "typed_name" and not re.fullmatch(r"[A-Za-z0-9 .'&-]{1,10}", en):
        bad.append(f"{en!r} can't be typed: ten characters of the drawn keyboard at most")
    if len(lines) > min(b["lines"], most or 99):
        bad.append(f"{len(lines)} lines, {group} takes {min(b['lines'], most or 99)}")
    for line in lines:
        try:
            w = line_width(line, field_px(group, jp))
        except (engine.EngineError, UnicodeEncodeError) as e:
            bad.append(str(e))
            continue
        if w > b["px"]:
            bad.append(f"{w} px, {group} takes {b['px']}: {line}")
    return bad


def lint(texts=None):
    """-> problems of the English lines against docs/boxes.tsv"""
    boxes, bad = {b["group"]: b for b in load()}, []
    for ident, group, jp, en in rows():
        en = (texts or {}).get(ident, en)
        b = boxes.get(group)
        if en and b:
            bad += [f"{ident}: {p}" for p in problems(b, group, jp, en)]
    return bad


def check():
    TEXT.parent.mkdir(exist_ok=True)
    TEXT.write_text("".join("\t".join(x.replace(gametext.BREAK, "\\n") for x in r) + "\n" for r in rows()),
                    encoding="utf-8", newline="\n")
    rc = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "boxes.py"), str(TEXT), str(BOXES),
                         "--root", str(ROOT)]).returncode
    bad = lint()
    print("\n".join(bad[:40]))
    print(f"pixel lint: {len(bad)} problems")
    return 1 if rc or bad else 0


def widest(n):
    groups = {}
    for ident, group, _jp, en in rows():
        for line in en.split(gametext.BREAK) if en else ():
            groups.setdefault(group, []).append((line_width(line), ident, line))
    for g, v in sorted(groups.items()):
        for w, ident, line in sorted(v, reverse=True)[:n]:
            print(f"{g}\t{w}\t{ident}\t{line}")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["check"]:
        sys.exit(check())
    if a[:1] == ["widest"]:
        sys.exit(widest(int(a[1]) if a[1:] else 3))
    sys.exit(__doc__)
