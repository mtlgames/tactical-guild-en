"""review.py: independent read-only reviews by the review agent (docs/decisions.md D8), several at a time.

    python -X utf8 tools/review.py batch work/review/r01.txt .. [--notes docs/story/A_common1.md]   -> r01.report.md
    python -X utf8 tools/review.py story CHAPTER.txt ..       chapter files of `batches.py chapters`
                                                              -> work/qa/story/reports/CHAPTER.md
    python -X utf8 tools/review.py recheck CHAPTER.txt .. --notes OLD_DIR    only the lines that differ from the chapter
                                                              files in OLD_DIR (what the last pass read), same report file
    python -X utf8 tools/review.py unread [--size 330]   pairs files work/review/rNN.txt for the entries whose present
                                                              English no reviewer has read; then run `batch` on them
    python -X utf8 tools/review.py fixes REPORT.md .. --out F.tsv   the Fixes rows (C and I) of reports as id<TAB>English

A report on the same text is kept (its input's hash stands beside it; --again runs it anyway). Exit 1 if a report is missing or has no Assessment."""
import argparse
import hashlib
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import batches  # noqa: E402
from skill import SKILL  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PAIRS = ROOT / "work" / "review"
CHAPTERS = ROOT / "work" / "qa" / "story" / "chapters"
AGENT = "claude:claude-opus-5-6:high"
STORY = ROOT / "work" / "qa" / "story" / "reports"
PROMPT = {
    "batch": "Read docs/reviewer-brief.md and follow it for the pairs file {f}. Story notes: {n}. "
             "Your final message is the report in the form the brief asks for, nothing before it.",
    "story": "Read docs/story-reviewer-brief.md and follow it for the chapter file {f}. "
             "Your final message is the report in the form the brief asks for, nothing before it.",
    "recheck": "Read docs/story-reviewer-brief.md. The chapter file {f} had its full story pass; since then the lines in {n} changed "
               "(`>> id | speaker | JP`, then `was` and `now`). Judge every changed line in its place: read at least 15 lines of the "
               "chapter before and after it, and the other places it calls back to. Is it right against the Japanese, in the "
               "speaker's voice, natural, and does the scene still fit together around it? Report only on changed lines and what they "
               "broke. Your final message is the report in the form the brief asks for (ids exactly as in the file, with `scn`), "
               "nothing before it; in the Assessment give the number of changed lines you judged."}
ROW = re.compile(r"^`?([a-z0-9_]+(?::[A-Za-z0-9_]+)+)`?\t\W*([CIM])\W*\t([^\t]*)\t(.+?)\s*$")


def rel(p):
    return Path(p).resolve().relative_to(ROOT).as_posix()


def pairs(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return {x: lines[i + 1].strip() for i, x in enumerate(lines[:-1]) if x.startswith(">> ")}


def plain(text):
    """English without its line breaks, however a pairs file, a report or the script writes them"""
    return " ".join(re.sub(r"\[n\]|\\n| /(?= |$)", " ", text).split())


def finished(pairs_file):
    """the report on a pairs file, or "" when there is none"""
    report = Path(pairs_file).with_suffix(".report.md")
    text = report.read_text(encoding="utf-8") if report.exists() else ""
    return text if "### Assessment" in text else ""


def unread():
    """Entries whose present English no reviewer has read or proposed, one for each Japanese and English text. A line of a
    chapter file counts as read: qa_gate.py holds the verdict to the file's present text."""
    got = {}
    for p in PAIRS.glob("r*.txt"):
        if text := finished(p):
            for head, en in pairs(p).items():
                got.setdefault(head[3:].split(" | ")[0], set()).add(plain(en))
            for m in filter(None, map(ROW.match, text.splitlines())):
                got.setdefault(m[1], set()).add(plain(m[4].strip("`")))
    for p in CHAPTERS.glob("*.txt"):
        for head, en in pairs(p).items():
            got.setdefault(head[3:].split(" | ")[0], set()).add(plain(en))
    rows = [(k, e["jp"], plain(e.get("en") or "")) for k, e in batches.index().items() if batches.JAPANESE.search(e["jp"])]
    read = {(jp, en) for k, jp, en in rows if en in got.get(k, ())}
    left = {}
    for k, jp, en in rows:
        if (jp, en) not in read:
            left.setdefault((jp, en), k)
    return list(left.values())


def write_unread(size):
    left = unread()
    n = max((int(p.stem[1:]) for p in PAIRS.glob("r[0-9]*.txt")), default=0)
    for i in range(0, len(left), size):
        n += 1
        batches.pairs(left[i:i + size], PAIRS / f"r{n:02d}.txt")
    print(f"{len(left)} texts no reviewer has read")


def changes(path, old_dir):
    """-> the file naming the lines of a chapter whose English or speaker differs from the copy in old_dir"""
    old = {k.split(" | ")[0]: (k, v) for k, v in pairs(Path(old_dir) / path.name).items()}
    out = STORY.parent / "changes" / path.name
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for head, en in pairs(path).items():
        was = old.get(head.split(" | ")[0], ("", "(new)"))
        if was != (head, en):
            speaker = "" if was[0] == head else f"   (name plate was: {was[0]})\n"
            rows.append(f"{head}\n{speaker}   was: {was[1]}\n   now: {en}\n")
    out.write_text("".join(rows) + f"## END - {len(rows)} changed lines\n", encoding="utf-8", newline="\n")
    return out


def run(kind, path, notes, again):
    path = Path(path)
    out = path.with_suffix(".report.md") if kind == "batch" else STORY / f"{path.stem}.md"
    if kind == "recheck":
        notes = rel(changes(path, notes))
    stamp, key = out.with_suffix(".sha1"), hashlib.sha1(path.read_bytes()).hexdigest()
    if again or not out.exists() or not stamp.exists() or stamp.read_text() != key:
        out.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text(key)
        subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "review_agent.py"), AGENT, "--out", str(out)],
                       input=PROMPT[kind].format(f=rel(path), n=notes), text=True, encoding="utf-8", cwd=ROOT,
                       capture_output=True, timeout=3000)
    text = out.read_text(encoding="utf-8") if out.exists() else ""
    ok = "### Assessment" in text
    kinds = [m[2] for m in map(ROW.match, text.splitlines()) if m]
    print(f"{out.name}: {'done' if ok else 'NO REPORT'}  C {kinds.count('C')} I {kinds.count('I')} M {kinds.count('M')}", flush=True)
    return ok


def fixes(reports, out):
    rows, odd = {}, 0
    for r in reports:
        part = ""
        for line in Path(r).read_text(encoding="utf-8").splitlines():
            part = line if line.startswith("###") else part
            m = ROW.match(line)
            if m and m[2] in "CI":
                rows[m[1]] = m[4].strip("`")
            elif "Fixes" in part and line and not line.startswith("#") and not m:
                odd += 1
                print(f"{Path(r).name}: not a row: {line[:150]}")
    Path(out).write_text("".join(f"{k}\t{v}\n" for k, v in rows.items()), encoding="utf-8", newline="\n")
    print(f"{len(rows)} fixes -> {out}; {odd} other lines")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["batch", "story", "recheck", "fixes", "unread"])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--size", type=int, default=330)
    ap.add_argument("--notes", default="see docs/synopsis.md for the file of your scenes")
    ap.add_argument("--jobs", type=int, default=5)
    ap.add_argument("--again", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "unread":
        write_unread(a.size)
    elif not a.files:
        ap.error("which files?")
    elif a.cmd == "fixes":
        fixes(a.files, a.out)
    else:
        with ThreadPoolExecutor(a.jobs) as pool:
            sys.exit(0 if all(list(pool.map(lambda f: run(a.cmd, f, a.notes, a.again), a.files))) else 1)
