"""textcov.py: names the strings that tools/debug/textlog.lua logged, for human QA (humanqa.py --text-convert).

    humanqa.py play .. --hook tools/debug/textlog.lua --text-convert tools/debug/textcov.py:convert
    python -X utf8 tools/debug/textcov.py LOG..     # print the ids of a log's lines, to try it

convert(in_dir, out_dir): every log.txt under in_dir becomes a log.txt under out_dir with TEXT <key> lines, the keys of
build/strings.tsv (tools/tour.py cover writes it). A text the script holds several times gives at most MOST ids, those
of the running scenario first. Tokens are resolved with the present build: convert before you rebuild."""
import collections
import re
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools")]
import engine  # noqa: E402
import gametext  # noqa: E402
import repack  # noqa: E402

BUILD = ROOT / "build" / "tactical_guild_en.nds"
KEYS = ROOT / "build" / "strings.tsv"
LINE = re.compile(r"^(BOX|DRAW) (-?\d+) ((?:[0-9A-F]{2})+)", re.M)
MOST = 4


def plain(raw):
    """Bytes as compared: spaces of any width are one space, none at the ends of a line"""
    raw = re.sub(rb"[\x20\xa0\xa1]+", b" ", raw)
    return b"\n".join(x.strip() for x in raw.split(b"\n"))


class Names:
    def __init__(self, entries, code=b""):
        """entries: {id: English}, code: the unpacked ARM9 of the build"""
        self.code, self.whole, self.line, self.forms = code, collections.defaultdict(list), collections.defaultdict(list), []
        for ident, en in entries.items():
            try:
                raw = plain(b"\n".join(engine.encode(x) for x in en.split(gametext.BREAK)))
            except (engine.EngineError, UnicodeEncodeError):
                raw = plain(engine.TAB.sub(" ", en.replace(gametext.BREAK, "\n")).encode("cp932", "replace"))
            fields = engine.FIELD.split(raw)
            if len(fields) > 1 and sum(len(x.strip()) for x in fields) > 2:
                form = b".*?".join(re.escape(x) for x in fields)
                self.forms.append((len(b"".join(fields)), re.compile(form, re.S), ident))
                continue
            self.whole[raw].append(ident)
            for x in raw.split(b"\n"):
                if len(x) > 2:
                    self.line[x].append(ident)
        self.forms.sort(key=lambda f: -f[0])  # the form with the most text of its own wins

    def ids(self, kind, scenario, raw):
        raw = plain(engine.expand(self.code, raw))
        got = self.whole.get(raw) or [i for _n, form, i in self.forms if form.fullmatch(raw)][:1]
        if not got and kind == "DRAW":
            got = self.line.get(raw, [])
        here = f"scn{scenario:03d}:"
        mine = [i for i in got if i.startswith(here)]
        if not mine and kind == "DRAW":  # tables and menus before a line of some other scenario
            mine = [i for i in got if not i.startswith("scn")]
        return (mine or got)[:MOST]


def load():
    entries = {e["id"]: e["en"] for d in gametext.load().values() for e in d.get("entries", [])
               if e.get("en") and not e.get("enc")}
    return Names(entries, repack.arm9_unpack(ndspy.rom.NintendoDSRom.fromFile(str(BUILD))))


def events(text):
    return [(m[1], int(m[2]), bytes.fromhex(m[3])) for m in LINE.finditer(text)]


def convert(in_dir, out_dir):
    names = load()
    keys = dict(x.split("\t") for x in KEYS.read_text(encoding="utf-8").splitlines())
    for log in Path(in_dir).rglob("log.txt"):
        got = dict.fromkeys(keys[i] for e in events(log.read_text(encoding="utf-8", errors="replace"))
                            for i in names.ids(*e) if i in keys)
        out = Path(out_dir) / log.relative_to(in_dir)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("".join(f"TEXT {k}\n" for k in got), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    table = load()
    for path in sys.argv[1:]:
        for ev in events(Path(path).read_text(encoding="utf-8", errors="replace")):
            shown = plain(engine.expand(table.code, ev[2])).decode("cp932", "replace").replace("\n", " / ")
            print(ev[0], ev[1], shown, "->", " ".join(table.ids(*ev)) or "?", sep="\t")
