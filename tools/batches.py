"""Translation batches (docs/translator-brief.md): split untranslated text, check translator output, merge it back.

    python -X utf8 tools/batches.py split [--size 4500] work/tl/bNNN.tsv and build/terms_bNNN.txt for untranslated JP
    python -X utf8 tools/batches.py check [bNNN ...] [--overflow-out FILE]   a batch's output; with no batch, all
                                                          shipped English; FILE: only the lines over their box, for
                                                          a fit agent to shorten and `fix` to apply
    python -X utf8 tools/batches.py merge bNNN ... [--overwrite]   check, then write the English into script/
    python -X utf8 tools/batches.py fix FILE [--dry] [--since PAIRS]   review fixes, id<TAB>English rows from any
                                                          batches: check, then overwrite (--dry: check only); --since:
                                                          skip and list rows whose English changed after that pairs file
                                                          (default: the work/review/ one FILE is named after, as
                                                          fix_b012.tsv for b012.txt; `--since none` turns it off)
    python -X utf8 tools/batches.py lint                  whole script: check, and every JP line has English or a
                                                          script/keep_jp.txt line "id reason" (the one-command check)
    python -X utf8 tools/batches.py pairs bNNN|ID ... --out FILE [--lang2 FIELD]   reviewer pairs file, +-2 context lines;
                                                          --lang2 also lists each entry's FIELD (the existing translation)
    python -X utf8 tools/batches.py chapters [--synopsis docs/synopsis.md] [--out work/qa/story/chapters]
                                                          one story-pass file per chapter, in story order
    python -X utf8 tools/batches.py fit "text" [--box GROUP | --id ID]   width per line against that box's limit;
                                                          --id: that entry's limit and every check, as check runs them
    python -X utf8 tools/batches.py terms                 names and term families in 2+ batches missing from glossary.md

Copied from the skill's assets/batches.py; the ADAPTER section and shape(), twins(), with_notes() are this game's.
Batch TSV: id, speaker, box, limit (pixels x lines), JP; "# .." lines are notes. Output: work/tl/bNNN.out.tsv,
id<TAB>English as plain sentences, every id once, same order. The line breaks are made here (tools/wrap.py), and entries
that repeat an earlier one get its English (twins).
"""
import csv
import functools
import hashlib
import json
import re
import sys
from collections import Counter
from itertools import zip_longest
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import boxes_tsv  # noqa: E402
import gametext  # noqa: E402
import scenario  # noqa: E402
import wrap  # noqa: E402

ROOT =Path(__file__).resolve().parents[1]
TL = ROOT / "work/tl"
SCRIPT = ROOT / "script"
GLOSSARY = ROOT / "glossary.md"
MAX_ENTRIES = 220
SIZE = 4500  # Japanese characters per batch
STUB = 6  # a multi-line entry's last line shorter than this is an orphaned word
JAPANESE = re.compile(r"[぀-ヿ一-鿿]")
BLANK = " 　"

# ---- ADAPTER: this game's text format ----
TOKEN = re.compile(r"\[[^\]\n]*\]")  # control codes and placeholders; must survive translation
FREE = {"[n]", *(f"[t{n}]" for n in range(100))}  # [t37]: go on at pixel 37 of the line (engine.py). layout codes the English may place freely; one ending in ":" frees every argument ("{pause:")
VARIABLE = r"%\d*[sd]"  # a name or number the game draws: "1st" comes out as "1th"
PRINTF = re.compile(r"%[-+ 0#]*\d*(?:\.\d+)?[cdiouxXeEfgGs]")  # sprintf'd text: EN keeps JP's conversions in order
HONORIFICS = {"さん": "-san", "様": "-sama", "ちゃん": "-chan", "くん": "-kun", "君": "-kun", "殿": "-dono"}
NEWLINE = "[n]"  # how the script writes a line break inside en, e.g. "[nl]"
PADS = set()  # codes that draw a blank cell (e.g. "[F4]"): placed freely, and count as blanks in the leading-blank check
LISTS = {"jobskill_name", "quest_reward"}  # boxes whose line breaks separate records: the English keeps the line count
# script/*.csv and *.tsv: this game's header name for each field; a file without the id and jp columns
# (a name map, a lookup table) is not script and is skipped.
COLUMNS = {"id": "id", "jp": "jp", "en": "en", "max": "max", "speaker": "speaker", "box": "box", "dup": "dup"}
ENTRIES = "entries"  # script/*.json: a list of entries, or an object holding it under this key ("strings"); an object
# without the key (a width table) is skipped

_KEY = {}  # id(entry) -> (entry, its key): id, or file:id when the id repeats across script files; holding the
# entry keeps its id from being reused by another dict


def docs():
    """(path, doc, entries) per script file (JSON list / {"entries": [...]}, or CSV/TSV with COLUMNS);
    entries hold id, jp, en, and optionally speaker, box, max, dup."""
    loaded = []
    for path in sorted(p for ext in ("json", "csv", "tsv") for p in SCRIPT.rglob(f"*.{ext}")):
        if path.suffix == ".json":
            doc = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(doc, dict) and ENTRIES not in doc:  # a config beside the script (yggdra's windows.json)
                continue
            entries = doc[ENTRIES] if isinstance(doc, dict) else doc
        else:
            with open(path, encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f, **dialect(path))
                doc = {"fields": reader.fieldnames or [], "rows": list(reader)}
            if COLUMNS["id"] not in doc["fields"] or COLUMNS["jp"] not in doc["fields"]:
                continue
            entries = []
            for row in doc["rows"]:
                e = {k: row[c] for k, c in COLUMNS.items() if c in row and row[c] is not None}
                e.setdefault("en", "")
                if "max" in e:
                    e["max"] = int(e["max"]) if e["max"].strip().isdigit() else 0
                e["_row"] = row  # merge writes the English back here
                entries.append(e)
        loaded.append((path, doc, entries))
    files = Counter(i for _, i in {(p.stem, e["id"]) for p, _, es in loaded for e in es})  # files each id is in
    for path, doc, entries in loaded:
        for e in entries:
            _KEY[id(e)] = (e, f"{path.stem}:{e['id']}" if files[e["id"]] > 1 else e["id"])
    yield from loaded


def dialect(path):
    """TSV is plain tabs: csv's default quoting ate a quote opening a field (guardian: `"I'm starving!" she laughed`
    lost both quotes) and doubled the rest on write. CSV keeps standard quoting."""
    return dict(delimiter="\t", quoting=csv.QUOTE_NONE, quotechar=None) if path.suffix == ".tsv" else dict(delimiter=",")


def write_doc(path, doc):
    if path.suffix == ".json":
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        return
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, doc["fields"], lineterminator="\n", **dialect(path))
        w.writeheader()
        w.writerows(doc["rows"])


def needs_english(entry):
    """Only JP holding Japanese is "untranslated": codes and blanks ("[color][var][end]", 40 rows in tybo) or text
    already in English ("THE END") would be re-queued forever and fail lint. Add this game's non-text kinds here."""
    return bool(JAPANESE.search(TOKEN.sub("", entry.get("jp") or ""))) and not entry.get("en")


def group_of(entry):
    """Entries with the same value stay in one batch: fragments of one sentence, split around a drawn number."""
    return entry.get("dup") or entry["id"]


def entry_key(entry):
    """id; id@addr when the extractor records one; file:id when the id repeats across script files."""
    if "addr" in entry:
        return f"{entry['id']}@{entry['addr']}"
    known = _KEY.get(id(entry))
    return known[1] if known and known[0] is entry else entry["id"]


def limit_label(entry):
    b = wrap.BOXES.get(entry.get("box"))
    return f"{b['px']}px x{wrap.most_lines(entry)}" + (" closes" if entry.get("closes") else "") if b else "bytes"


def lines(en):
    """The English as the box shows it, one string per line."""
    return TOKEN.sub("", en.replace(NEWLINE, "\n")).split("\n")


def width(line, entry):
    """Pixels of the English font."""
    return wrap.width(line, entry) if entry.get("box") in wrap.BOXES else len(line.encode())


def width_problems(entry, en):
    """The lint of the width gate for this one line: pixels, lines, %-fields, glyphs (tools/boxes_tsv.py)."""
    b = wrap.BOXES.get(entry.get("box"))
    return boxes_tsv.problems(b, entry["box"], entry["jp"], en, entry.get("rows")) if b else []


def shape(entry, en):
    """A translator's sentences -> the lines of the box, what goes into script/ (tools/wrap.py)"""
    return wrap.shape(entry, en)


def twins(entries):
    """{key: key of the first entry with the same Japanese, speaker and box}: only the first is translated, `merge` and
    `fix` give its English to the others. Scenario lines only when long enough not to hang on the lines around them."""
    first, out = {}, {}
    for k, e in entries.items():
        if e["box"] in ("msg", "shout", "choice") and len(TOKEN.sub("", e["jp"])) < 12:
            continue
        same = (e["jp"], e.get("speaker"), e["box"], e.get("rows"), bool(e.get("closes")))
        if first.setdefault(same, k) != k:
            out[k] = first[same]
    return out


PARTS = {f"scn{n}" for n in ("063", "076", "105", "133", "136", "137")}  # a new route or part: always a new batch


def one_line(entry):
    """The Japanese for a batch or pairs file: dialogue as sentences; in narration and other boxes " / " for a line
    break, because there it can separate the lines of a list."""
    speech = entry["box"] in ("msg", "shout", "dead") and (entry.get("speaker") or entry["box"] == "dead")
    return re.sub("　+", " ", entry["jp"].replace(NEWLINE, "" if speech else " / ")).strip(" /")


def one_line_en(en, entry):
    """The English for a reviewer: without the line breaks of dialogue, which the tool makes"""
    return " ".join(en.replace(NEWLINE, " " if entry["box"] in ("msg", "shout", "dead") else " / ").split())


def scene_of(entry):
    """A batch ends at a scene's end where it can: `split` starts a new one early rather than cut a short scene."""
    return entry["id"].split(":")[0] if entry["id"].startswith("scn") else None


def notes(scene):
    """{(block, command): what the scene does there} for the translators and the story pass: jumps, battles, endings."""
    path = scenario.DIR / f"scenario{scene[3:]}.dat"
    if not path.exists():
        return {}
    out = {}
    for b, block in enumerate(scenario.decode(path.read_bytes())):
        for c, (_, op, a) in enumerate(block[-1]):
            if op == 0x01:
                goto = [f"answer {n + 1} -> {to}" for n, (label, to) in enumerate(scenario.choices(a)) if scenario.text(label)]
                out[b, c] = "choice: " + ", ".join(goto)
            elif op == 0x0A:
                out[b, c] = f"go to {int.from_bytes(a[:2], 'big')}"
            elif op == 0x0B:
                sign = ("=", "<=", ">=", "!=")[a[2]]
                out[b, c] = f"if flag {a[0]} {sign} {a[1]}, go to {int.from_bytes(a[3:5], 'big')}"
            elif op == 0x1B:
                out[b, c] = f"battle, stage {a[0]}"
            elif op == 0x1E:
                out[b, c] = "ending"
    return out


def place(key):
    """(scene, (block, command)) of a scenario id"""
    p = key.split(":")
    return p[0], (int(p[1]), int(p[2]))


def with_notes(entries):
    """[(entry or None, note)]: the entries in order with the scenes' notes between them"""
    out, scene, left = [], None, []
    for e in entries:
        if e["id"].startswith("scn"):
            new, at = place(e["id"])
            if new != scene:
                out += [(None, f"{scene} {p[1]}: {t}") for p, t in left]
                scene, left = new, sorted(notes(new).items())
                out.append((None, f"==== {new}"))
            while left and left[0][0] < at:
                p, t = left.pop(0)
                out.append((None, f"{scene} {p[1]}: {t}"))
        out.append((e, ""))
    return out + [(None, f"{scene} {p[1]}: {t}") for p, t in left]


def in_story(key):
    """Entries that must be in a chapter of the synopsis: the scenes. Tables and menus have no story."""
    return key.startswith("scn")


def story(synopsis):
    """[(chapter, [entries in story order])]: each `## heading` of the synopsis with a `scripts: GLOB ..` line (globs
    under script/, in story order). Replace when chapters split inside one script file or follow a route table."""
    out = []
    for line in synopsis.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            out.append((line[3:].strip(), []))
        elif out and line.lower().startswith("scripts:"):
            for g in line.split(":", 1)[1].split():
                for path in sorted(SCRIPT.glob(g)):
                    doc = json.loads(path.read_text(encoding="utf-8"))
                    out[-1][1].extend(doc[ENTRIES] if isinstance(doc, dict) else doc)
    return out


EXTRA = "—éü＇♪★"  # beside ASCII; the font has more, but nothing in the script needs it


def encodable(char):
    return " " <= char <= "~" and char not in "^`" or char in EXTRA
# ---- end of ADAPTER ----


def kind(char):
    if "぀" <= char <= "ゟ":
        return "hiragana"
    if "゠" <= char <= "ヿ":
        return "katakana"
    if "一" <= char <= "鿿" or char == "々":
        return "kanji"
    return "other"


def has_term(jp, term):
    """term occurs as a whole kana or kanji run: ミン isn't in タイミング, くも isn't in ぼくも."""
    jp = jp.replace(" / ", "")
    a = jp.find(term)  # no re: with over 512 terms its cache overflows and every call compiles again
    while a >= 0:
        b = a + len(term)
        if (a == 0 or kind(jp[a - 1]) != kind(term[0])) and (b == len(jp) or kind(jp[b]) != kind(term[-1])):
            return True
        a = jp.find(term, b)
    return False


def glossary(new=None):
    """[(JP forms, EN forms, avoid forms)] from glossary.md's | JP | EN | max | notes | Avoid | tables, and the names in
    the tables (new: {id: English} about to be written, so that a renamed item is checked against its new name). The
    "## Phrasing (from play)" table (| Avoid | Prefer | why | from |, humanqa.py rule) gives ([], [prefer], avoid):
    no JP form, so its Avoid applies to every line."""
    rows = []
    if not GLOSSARY.exists():
        return rows
    phrasing = False
    for line in GLOSSARY.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            phrasing = line.strip() == "## Phrasing (from play)"
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if phrasing:
            if line.startswith("|") and cells[0] not in ("Avoid", "") and not set(cells[0]) <= set("-: "):
                rows.append(([], [cells[1]] if len(cells) > 1 and cells[1] else [],
                             [x.strip() for x in cells[0].split("/") if x.strip()]))
            continue
        if line.startswith("|") and len(cells) >= 2 and cells[0] not in ("JP", "") and not set(cells[0]) <= set("-: "):
            # commas too: "Bran, Plann" read as one form never matched, so the Avoid check passed silently
            avoid = [x.strip() for x in re.split(r"[/,]", cells[4]) if x.strip()] if len(cells) > 4 else []
            rows.append(([x.strip() for x in cells[0].split("/")], [x.strip() for x in cells[1].split("/")], avoid))
    return rows + table_terms({j for jps, _, _ in rows for j in jps}, new or {})


NAMED = {"weapon_name", "protector_name", "item_name", "skill_name", "object_name", "pos_name"}
COMMON = {"ジャスティス", "クラウン", "スクリーム"}  # words that need not mean the item


def table_terms(known, new):
    """The translated names of items, skills and places as glossary rows, so that dialogue uses the same ones. Short names
    (ヒール, メイス) are common words and stay out."""
    names = {}
    for path in ("weapon", "protector", "item", "skill", "object", "pos"):
        doc = SCRIPT / f"tables/{path}.json"
        for e in json.loads(doc.read_text(encoding="utf-8"))[ENTRIES] if doc.exists() else ():
            if e["box"] in NAMED and e.get("en") and len(e["jp"]) >= 4 and e["jp"] not in known | COMMON:
                names.setdefault(e["jp"], new.get(e["id"], e["en"]))
    return [([j], [en], []) for j, en in names.items()]


DROPS_G = {"ダール", "ゼバラット"}  # docs/style-reference.md: "goin'", "nothin'"; ロイ never does
SALESMAN = {"scn042:3:142"}  # Zebarat before he shows his real face
NO_SUFFIX = re.compile(r"(thing|ring|king|bring|sing|sting|swing|wing|string|spring|ceiling)$", re.I)


def voice(entry, en):
    """Whose g's are dropped: a marker that has to be the same in every scene of a speaker"""
    who, words = entry.get("speaker"), en.replace(NEWLINE, " ")
    if who == "ロイ" and (cut := re.findall(r"\b[A-Za-z]{2,}in'(?!\w)", words)):
        return [f"voice: Roy keeps his g's: {cut}"]
    if who in DROPS_G and entry["id"] not in SALESMAN:
        full = [w for w in re.findall(r"\b[A-Za-z]+ing\b", words) if not NO_SUFFIX.match(w)]
        return [f"voice: {who} drops his g's: {full}"] if full else []
    return []


def problems(entry, en, terms):
    """Every rule, on one line of English."""
    jp = entry["jp"]
    if not en.strip():
        return ["empty English"] if TOKEN.sub("", jp).strip(BLANK) else []  # blank padding stays blank
    out = voice(entry, en)
    plain = TOKEN.sub("", en)
    if JAPANESE.search(plain):
        out.append("Japanese left in the English")
    if bad := sorted({c for c in plain if not encodable(c) and c != "\n" and not JAPANESE.match(c)}):
        out.append(f"unencodable characters {bad}")
    padded = [TOKEN.sub(lambda m: " " if m[0] in PADS else m[0], t) for t in (jp, en)]
    # PADS count only as leading: a centring pad code; trailing pads of a fixed-width field are the build's job
    for side, cut, (j, e) in (("leading", str.lstrip, padded), ("trailing", str.rstrip, (jp, en))):
        if entry.get("box") in wrap.WRAP:  # tools/wrap.py sets the lines
            continue
        if cut(j, BLANK) != j and cut(e, BLANK) == e:  # a pad the layout needs was lost; an added one centres
            out.append(f"{side} blank differs from the JP")
    if re.search(r"\\u[0-9a-fA-F]{4}", en) or "\t" in en:
        out.append("escape sequence or tab in the English")
    # beet: descs padded with spaces to a measured wrap of 36 split words in a box that wraps at 38
    if any(re.search(r" {3,}", x.strip()) for x in lines(en)) and not re.search(f"[{BLANK}]{{2,}}", jp):
        out.append("run of spaces inside the English (padding to force a wrap? use the line-break code)")
    want = Counter(t.lower() for t in TOKEN.findall(jp) if not free(t))  # [color 0f] == [color 0F]
    have = Counter(t.lower() for t in TOKEN.findall(en) if not free(t))
    if want != have:
        out.append(f"control codes differ: JP {dict(want)} EN {dict(have)}")
    # only where the JP has conversions: elsewhere an English "100%" is plain text (guardian, printed by shot)
    # messages may drop the hero's name (width_problems refuses one the game has no value for)
    if entry.get("box") not in boxes_tsv.FORMATTED + boxes_tsv.PLAIN and (
            fmt := [c[-1] for c in PRINTF.findall(jp)]) and fmt != [c[-1] for c in PRINTF.findall(en)]:
        out.append(f"printf conversions differ: JP {fmt} EN {[c[-1] for c in PRINTF.findall(en)]}")
    # line files: the game fetches and fills each line by itself, so a field on another line stays a raw %s on screen
    if entry.get("id", "").startswith(("confirm:", "help:", "next:", "dead:")):
        per_line = [[[c[-1] for c in PRINTF.findall(x)] for x in t.split(NEWLINE)] for t in (jp, en)]
        if [x for x in zip_longest(*per_line, fillvalue=[]) if x[0] != x[1]]:
            out.append(f"printf conversions on other lines than in the JP: {per_line[0]} {per_line[1]}")
        # a reward in money writes line 1 itself and takes only line 2 from the file (confirm:54)
        if entry["id"] == "confirm:54" and len(per_line[1]) != 2:
            out.append("must be two lines, the value alone on the first")
    if re.search(VARIABLE + r"(st|nd|rd|th)\b", en):
        out.append('ordinal suffix after a variable (write "No. [var]")')
    jp_plain = TOKEN.sub("", jp)
    en_terms = " ".join(TOKEN.sub(lambda m: " " if free(m[0]) else m[0], en).replace(NEWLINE, " ").split()).lower()
    for jps, ens, avoid in terms:
        hit = any(has_term(jp_plain, j) for j in jps)
        if hit and not any(" ".join(e.split()).lower() in en_terms for e in ens) and (
                entry["id"], jps[0]) not in slips():
            out.append(f"glossary: {jps[0]} -> {ens[0]}")
        # only where the JP names the term: "Gang" the English word is no misspelt Gangr (gloria-union-en)
        if not jps:  # a Phrasing rule from play: any case, phrases that start or end in punctuation too
            out += [f"phrasing Avoid: {a}" + (f" (prefer {ens[0]})" if ens else "") for a in avoid
                    if re.search(rf"(?<!\w){re.escape(a)}(?!\w)", en, re.I)]
            continue
        out += [f"glossary Avoid: {a}" for a in avoid if (hit or not any(jps)) and re.search(rf"\b{re.escape(a)}\b", en)]
    # only right after a glossary name: お疲れさん, みなさん, 許さん are no honorifics (52 false hits on guardian);
    # a glossary row for name + honorific (a title: 海賊王様 | Pirate King) rules that pair itself
    names = [j for jps, _, _ in terms for j in jps] + (["%s"] if "%s" in en else [])  # %s: the hero's name
    for jp_form, en_form in HONORIFICS.items():
        if any(n + jp_form in jp_plain and n + jp_form not in names for n in names) and en_form.lower() not in en.lower():
            out.append(f"honorific {jp_form} needs {en_form}")
    if entry.get("box") in LISTS and len(lines(en)) != len(lines(jp)):  # a reflow joined records: blank rows in game
        out.append(f"list has {len(lines(en))} lines, JP {len(lines(jp))}")
        return out + width_problems(entry, en)
    return out + width_problems(entry, en) + stub(en, jp)


@functools.cache
def slips():
    """{(id, JP form)}: lines where the Japanese names the wrong thing (script/slips.txt: id, form, reason; tabs), so the
    glossary check leaves that form alone there."""
    rows = [x.split("\t") for x in (SCRIPT / "slips.txt").read_text(encoding="utf-8").splitlines() if x and x[0] != "#"]
    if any(len(r) != 3 for r in rows):
        raise SystemExit("slips.txt: id, form and reason, with tabs")
    return {(r[0], r[1]) for r in rows}


def free(token):
    return token == NEWLINE or token in FREE or token in PADS or any(f.endswith(":") and token.startswith(f) for f in FREE)


def stub(en, jp=""):
    """An orphaned last word of a wrapped paragraph ("vũ / trụ."). Not one: a line holding a variable (it draws a
    name or number), punctuation only ("...."), a line after a finished sentence, one not starting lowercase (a cry
    "Huh?", a name, a line under a speaker label), or a fixed layout whose JP last line is as short ("Attack / up")."""
    shown = [line.strip() for line in lines(re.sub(VARIABLE, "\0", en)) if line.strip()]
    if len(shown) < 2 or len(shown[-1]) >= STUB:
        return []
    jp_shown = [line.strip(BLANK) for line in lines(jp) if line.strip(BLANK)]
    if len(jp_shown) > 1 and len(jp_shown[-1]) <= STUB:
        return []
    last, prev = shown[-1], shown[-2]
    if "\0" in last or not re.search(r"\w", last) or prev[-1] in ".!?…‼:" or not last[0].islower():
        return []
    return [f"stub last line {last!r}"]


def index():
    result = {}
    for _, _, entries in docs():
        for e in entries:
            key = entry_key(e)
            if key in result:
                raise ValueError(f"duplicate batch key {key!r}: repeated within one file: supply a unique addr or adapt entry_key")
            result[key] = e
    return result


def read_tsv(path):
    """Rows of a batch or fix file; lines starting with # are notes."""
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")]


def existing():
    return sorted(TL.glob("b[0-9][0-9][0-9].tsv"))


def split(size):
    """Numbers on from the last batch and leaves out ids already batched, so a repeat run can't duplicate work."""
    twin = twins(index())  # index() also rejects ambiguous ids before any batch is written
    TL.mkdir(parents=True, exist_ok=True)
    (ROOT / "build").mkdir(exist_ok=True)
    taken = {r[0] for p in existing() for r in read_tsv(p)}
    n = max((int(p.stem[1:]) for p in existing()), default=0)
    groups = {}
    for _, _, entries in docs():
        for e in entries:
            if needs_english(e) and entry_key(e) not in taken and entry_key(e) not in twin:
                groups.setdefault(group_of(e), []).append(e)
    rest = Counter()  # characters of each scene that still have no batch
    for group in groups.values():
        rest[scene_of(group[0])] += sum(len(TOKEN.sub("", e["jp"])) for e in group)
    batches, cur, chars, last = [], [], 0, None
    for group in groups.values():
        c, scene = sum(len(TOKEN.sub("", e["jp"])) for e in group), scene_of(group[0])
        new = scene != last and (scene in PARTS or bool(scene) != bool(last) or chars > size / 2 and chars + rest[scene] > size)
        if cur and (new or chars + c > size or len(cur) + len(group) > MAX_ENTRIES):
            batches.append(cur)
            cur, chars = [], 0
        last = scene
        cur += group
        chars += c
    if cur:
        batches.append(cur)
    terms = glossary()
    for batch in batches:
        n += 1
        name = f"b{n:03d}"
        path = TL / f"{name}.tsv"
        if path.exists():
            sys.exit(f"{path} already exists")
        rows = [f"{entry_key(e)}\t{e.get('speaker', '')}\t{e.get('box', '')}\t{limit_label(e)}\t{one_line(e)}" if e
                else f"# {note}" for e, note in with_notes(batch)]
        path.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
        jps = " ".join(TOKEN.sub("", e["jp"]) for e in batch)
        used = [(j, ens[0]) for jpl, ens, _ in terms for j in jpl if has_term(jps, j)]
        # the user's phrasing rulings (glossary Phrasing table): every batch, checked by check
        never = [f"never write\t{a}" + (f"  (write: {ens[0]})" if ens else "") for jpl, ens, av in terms if not jpl
                 for a in av]
        (ROOT / f"build/terms_{name}.txt").write_text("".join(f"{j}\t{e}\n" for j, e in used)
                                                      + "".join(f"{x}\n" for x in never)
                                                      or "(no glossary terms in this batch)\n", encoding="utf-8", newline="\n")
    print(f"{len(batches)} new batches in {TL}, {len(taken)} ids already batched")


def shaped(rows, entries):
    return [(k, shape(entries[k], v) if k in entries else v) for k, v in rows]


def read_out(batch, entries):
    """[(id, English)] from bNNN.out.tsv, as it goes into script/ (shape()); [] when there is none yet."""
    tsv = TL / f"{batch}.out.tsv"
    return shaped([(r[0], "\t".join(r[1:])) for r in read_tsv(tsv)], entries) if tsv.exists() else []


def with_twins(rows, entries):
    """The (shaped) rows and the same English for the entries that repeat one of them: the box is the same too, and shaping
    a second time would lose the breaks that must stay"""
    rows = dict(rows)
    return rows | {k: rows[first] for k, first in twins(entries).items() if first in rows and k not in rows}


def check_batch(batch, entries, terms):
    want = [r[0] for r in read_tsv(TL / f"{batch}.tsv")]
    rows = read_out(batch, entries)
    bad = []
    if [r[0] for r in rows] != want:
        got = [r[0] for r in rows]
        dup = sorted(i for i, c in Counter(got).items() if c > 1)
        bad.append(f"ids differ: missing {sorted(set(want) - set(got))[:8]} extra {sorted(set(got) - set(want))[:8]} "
                   f"duplicate {dup[:8]} (order must match too)")
    for eid, en in rows:
        if eid in entries:
            bad += [f"{eid}: {p}: {en!r}" for p in problems(entries[eid], en, terms)]
    return bad, dict(rows)


def merge(new, overwrite):
    """Refuses to replace different English unless told to, before anything is written."""
    if not overwrite:
        for _, _, entries in docs():
            for e in entries:
                if entry_key(e) in new and e.get("en") and e["en"] != new[entry_key(e)]:
                    sys.exit(f"{e['id']} would lose {e['en']!r}: pass --overwrite if that is meant")
    changed = 0
    for path, doc, entries in docs():
        touched = False
        for e in entries:
            if entry_key(e) in new and e.get("en") != new[entry_key(e)]:
                if "_row" in e:
                    e["_row"][COLUMNS["en"]] = new[entry_key(e)]
                else:
                    e["en"] = new[entry_key(e)]
                    if "status" in e:  # a format without the field doesn't get one per merged entry
                        e["status"] = "done"
                touched = True
                changed += 1
        if touched:
            write_doc(path, doc)
    print(f"merged: {changed} entries changed")


def check_all(entries, terms, strict):
    """All shipped English; strict (lint) also fails JP with no English unless script/keep_jp.txt lists it."""
    bad = [f"{i}: {p}: {e['en']!r}" for i, e in entries.items() if e.get("en") for p in problems(e, e["en"], terms)]
    if strict:
        path = SCRIPT / "keep_jp.txt"
        rows = [line.split(None, 1) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
        keep = {r[0] for r in rows if r and not r[0].startswith("#")}
        bad += [f"keep_jp.txt: {r[0]}: no reason" for r in rows if len(r) == 1 and not r[0].startswith("#")]
        bad += [f"{i}: no English (if meant, add `{i} <reason>` to script/keep_jp.txt)" for i, e in entries.items()
                if needs_english(e) and i not in keep and e["id"] not in keep]
    print(f"{len(entries)} entries, {len(bad)} problems")
    print("\n".join(bad[:200]))
    return 1 if bad else 0


def overflow(path, rows, entries):
    """id, limit, problem, JP, English for each line over its box: the fit agent's whole input, nothing that fits."""
    out = [f"{i}\t{limit_label(entries[i])}\t{'; '.join(w)}\t{entries[i]['jp']}\t{en}" for i, en in rows
           if i in entries and en and (w := width_problems(entries[i], en))]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(r + "\n" for r in out), encoding="utf-8", newline="\n")
    print(f"{len(out)} lines over their box to {path}")


def digest(en):
    return hashlib.sha1(en.encode("utf-8")).hexdigest()[:10]


def stale(rows, since):
    """Rows whose English changed after the pairs file `since` was written (script first, else the batch output it
    showed), and the fresh rest; a row the pairs file didn't cover counts as fresh."""
    seen = dict(r[:2] for r in read_tsv(ROOT / f"{since}.hashes"))
    entries = index()
    now = {k: v for p in existing() for k, v in read_out(p.stem, entries)}
    now.update((k, e["en"]) for k, e in entries.items() if e.get("en"))
    old = [r for r in rows if r[0] in seen and now.get(r[0], "") != r[1] and digest(now.get(r[0], "")) != seen[r[0]]]
    return old, [r for r in rows if r not in old]


def reviewed(name):
    """The pairs file a fix file's name points to (fix_b012.tsv -> work/review/b012.txt), or None: story, polish and
    term fixes come from no pairs file and are never held back."""
    stems = [p.name[:-len(".txt.hashes")] for p in (ROOT / "work/review").glob("*.txt.hashes")]
    hits = [s for s in stems if re.search(rf"(?<![A-Za-z0-9]){re.escape(s)}(?![A-Za-z0-9-])", Path(name).stem)]
    return f"work/review/{max(hits, key=len)}.txt" if hits else None


def pairs(names, out, lang2=None):
    """Reviewer pairs file: `>> id | speaker or box and its limit | JP` / EN for each entry of the batches or ids in names,
    neighbours within 2 lines as context."""
    want, new, all_ = set(), {}, index()
    for b in names:
        if b in all_:
            want.add(b)
            continue
        want |= {r[0] for r in read_tsv(TL / f"{b}.tsv")}
        new.update(read_out(b, all_))
    text, entries_by_key = [], {}
    for path, _, entries in docs():
        keys = [entry_key(e) for e in entries]
        entries_by_key.update((k, e.get("en", "")) for k, e in zip(keys, entries))
        show = sorted({j for n, k in enumerate(keys) if k in want for j in range(max(0, n - 2), min(len(keys), n + 3))})
        if show:
            text.append(f"## {path.relative_to(SCRIPT).as_posix()}")
        for j, n in enumerate(show):
            if j and n != show[j - 1] + 1:
                text.append("   ...")
            e, k = entries[n], keys[n]
            text.append(f"{'>>' if k in want else '  '} {k} | "
                        f"{e.get('speaker') or e['box'] + ' ' + limit_label(e)} | {one_line(e)}")
            text.append(f"   {one_line_en(new.get(k, e.get('en', '')), e)}")
            if lang2:
                text.append(f"   [{lang2}] {e.get(lang2, '')}")
    text.append(f"## END - {len(want)} entries")  # reviewers stop after one Read pass; this tells them they did
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    # the English each reviewed line had, so `fix --since` won't put a fix over a line edited after the review
    shown = {k: new.get(k, entries_by_key.get(k, "")) for k in want}
    (out.parent / f"{out.name}.hashes").write_text("".join(f"{k}\t{digest(v)}\n" for k, v in sorted(shown.items())),
                                                   encoding="utf-8", newline="\n")
    print(f"{len(want)} entries to {out}")
    return 0


def chapters(synopsis, out):
    """One file per chapter for the story pass, `>> id | speaker | JP` / EN in story order (story() maps them)."""
    out.mkdir(parents=True, exist_ok=True)
    placed, written, plates = set(), set(), gametext.plates()
    for n, (name, entries) in enumerate(story(synopsis), 1):
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "chapter"
        path = out / f"{n:02d}_{slug}.txt"
        rows = [f">> {entry_key(e)} | {plates.get(e['id'], e.get('speaker')) or e['box']} | {one_line(e)}\n   {one_line_en(e.get('en', ''), e)}\n" if e
                else f"# {note}\n" for e, note in with_notes([e for e in entries if e.get("jp")])]
        path.write_text("".join(rows) + f"## END - {sum(r.startswith('>>') for r in rows)} entries\n", encoding="utf-8",
                        newline="\n")
        placed |= {entry_key(e) for e in entries}
        written.add(path.name)
    lost = [k for k, e in index().items() if e.get("jp") and in_story(k) and k not in placed]
    stray = sorted(p.name for p in out.glob("*.txt") if p.name not in written)
    print(f"{len(written)} chapters in {out}")
    if stray:
        print(f"warning: old chapter files not written this run: {stray[:8]}")
    if lost:
        print(f"{len(lost)} entries in no chapter (add `scripts:` globs to {synopsis}): {lost[:8]}")
    return 1 if lost or not written else 0


def fit(text, box=None, key=None):
    """Dry run for translators: width per line against the limit of an entry in that box; with key, that entry's
    own limit and every check problems() runs (codes, glossary, stub against its JP), as check would see it."""
    entry = index().get(key) if key else next((e for e in index().values() if e.get("box") == box), None) if box else {}
    if entry is None:
        sys.exit(f"no entry {key!r}" if key else f"no entry has box {box!r}")
    text = shape(entry or {"box": "msg", "jp": "", "id": "", "speaker": "x"}, text)
    for line in lines(text):
        print(f"{width(line, entry):5}  {line}")
    bad = problems(entry, text, glossary()) if key else width_problems(entry, text) + stub(text)
    print(f"limit {limit_label(entry) if entry else 'none'}: " + ("; ".join(bad) or "OK"))
    return 1 if bad else 0


def terms():
    """Katakana runs, 『』/「」 names and 弱/中/強, 小/中/大 families in 2+ batches that glossary.md lacks."""
    known = {j for jps, _, _ in glossary() for j in jps}
    seen, tiers = {}, {}
    for p in existing():
        jp = "\n".join(r[-1] for r in read_tsv(p))
        found = {t.strip("・") for t in re.findall(r"[ァ-ヺ][ァ-ヺー・]{2,}", jp)}
        found |= {a or b for a, b in re.findall(r"『([^』\n]{1,12})』|「([^」。、！？…\n]{1,12})」", jp)}
        for t in found - known:
            seen.setdefault(t, set()).add(p.stem)
        for stem, tier in re.findall(r"([ァ-ヺー]{2,}|[一-鿿]{2,})([弱中強小大])", jp):
            tiers.setdefault(stem, {}).setdefault(tier, set()).add(p.stem)
    for stem, by in tiers.items():
        for family in ("弱中強", "小中大"):
            got = [t for t in family if t in by]
            if len(got) > 1 and not any(stem in j for j in known):
                seen[f"{stem}{'/'.join(got)}"] = set().union(*(by[t] for t in got))
    rows = sorted(((len(b), t, sorted(b)) for t, b in seen.items() if len(b) > 1), key=lambda r: (-r[0], r[1]))
    for n, t, b in rows:
        print(f"{t}\t{n} batches\t{' '.join(b[:6])}")
    print(f"{len(rows)} terms in 2+ batches missing from {GLOSSARY.name}")
    return 0


def opt(args, flag, default=None):
    """The value after flag; both leave args."""
    if flag not in args:
        return default
    i = args.index(flag)
    value = args[i + 1]
    del args[i:i + 2]
    return value


def main(argv):
    if "-h" in argv or "--help" in argv:  # also `batches.py split --help`: never run a subcommand by accident
        print(__doc__)
        return 0
    if not argv:
        sys.exit(__doc__)
    cmd, args = argv[0], list(argv[1:])
    if cmd == "split":
        return split(int(args[args.index("--size") + 1]) if "--size" in args else SIZE)
    if cmd == "terms":
        return terms()
    if cmd == "fit":
        box, key = opt(args, "--box"), opt(args, "--id")
        return fit(" ".join(args), box, key)
    if cmd == "chapters":
        return chapters(ROOT / opt(args, "--synopsis", "docs/synopsis.md"), ROOT / opt(args, "--out", "work/qa/story/chapters"))
    if cmd == "pairs":
        out, lang2 = opt(args, "--out"), opt(args, "--lang2")
        if not out or not args:
            sys.exit(__doc__)
        return pairs(args, ROOT / out, lang2)
    if cmd == "fix":  # a reviewer's corrections across batches: merge takes only whole batches
        dry, since = "--dry" in args, opt(args, "--since")
        names = [a for a in args if a != "--dry"]
        if len(names) != 1:
            sys.exit(__doc__)
        rows = [(r[0], "\t".join(r[1:])) for r in read_tsv(ROOT / names[0])]
        since = since or reviewed(names[0])
        if since and since != "none":
            old, rows = stale(rows, since)
            if old:
                print(f"{len(old)} rows skipped, English changed since {since} was reviewed (review them again; "
                      "--since none writes them anyway):")
                print("\n".join(f"  {i}" for i, _ in old))
        entries, terms_ = index(), glossary(dict(rows))
        rows = shaped(rows, entries)
        bad = [f"{i}: {p}: {en!r}" for i, en in rows
               for p in (problems(entries[i], en, terms_) if i in entries else ["unknown id"])]
        print(f"{names[0]}: " + ("OK" if not bad else f"{len(bad)} problems"))
        for line in bad:
            print("  " + line)
        every = with_twins(dict(rows), entries) if not bad else {}
        if carried := sorted(every.keys() - dict(rows).keys()):
            print(f"  also given to {len(carried)} lines with the same Japanese; name one in the file if it does another job there: "
                  + " ".join(carried))
        if not bad and not dry:
            merge(every, True)
        return 1 if bad else 0
    overwrite = "--overwrite" in args
    over = opt(args, "--overflow-out")
    names = [a for a in args if a != "--overwrite"]
    entries, terms_ = index(), glossary()
    if over:
        overflow(ROOT / over, [r for b in names for r in read_out(b, entries)] if names else
                 [(i, e.get("en", "")) for i, e in entries.items()], entries)
    if cmd == "lint" or cmd == "check" and not names:
        return check_all(entries, terms_, cmd == "lint")
    if cmd not in ("check", "merge") or not names:
        sys.exit(__doc__)
    failed, passed = 0, {}
    for batch in names:
        bad, rows = check_batch(batch, entries, terms_)
        failed += bool(bad)
        print(f"{batch}: " + ("OK" if not bad else f"{len(bad)} problems"))
        for line in bad:
            print("  " + line)
        if not bad:
            passed |= rows
    if cmd == "merge" and passed:  # one write for all batches: each merge reads and writes the whole script
        merge(with_twins(passed, entries), overwrite)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
