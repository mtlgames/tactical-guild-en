"""Phase 6 check (translate): exit 0 only when all of this holds.

usage: python -X utf8 tools/phase6_check.py
1 text      every Japanese entry has English, 0 problems (`batches.py lint`), every line fits (`boxes_tsv.py check`)
2 graphics  every row of the survey is redrawn or marked kept Japanese (`gfx.py check`)
3 reviews   every pairs file in work/review/ has a finished report of the review agent, and a reviewer has read or proposed
            the present English of every Japanese entry (`review.py unread`): text left out of the pairs files fails, and
            so does any later change. No Critical or Important row is open: the English of that id is the proposal or
            has changed (and was read again), or docs/waived.tsv names it with a reason
4 story    every chapter, written again from the present script, has a current story verdict ok or fixed (qa_gate.py)
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import batches  # noqa: E402
import review  # noqa: E402
from skill import SKILL  # noqa: E402

STORY = ROOT / "work" / "qa" / "story"
WAIVED = ROOT / "docs" / "waived.tsv"  # id <tab> reason


def run(*cmd):
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, cmd)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    lines = [x for x in (r.stdout + r.stderr).splitlines() if x.strip()]
    return r.returncode == 0, lines[-1][:160] if lines else "no output"


def reviews():
    plain = review.plain
    english = {i: e.get("en") or "" for _p, _d, es in batches.docs() for e in es for i in (batches.entry_key(e), e["id"])}
    waived = {x.split("\t")[0] for x in WAIVED.read_text(encoding="utf-8").splitlines()} if WAIVED.exists() else set()
    files = sorted(review.PAIRS.glob("r*.txt"))
    bad, rows = [f"{p.name}: no report" for p in files if not review.finished(p)], 0
    if left := review.unread():
        bad.append(f"{len(left)} texts no reviewer has read (review.py unread): {left[:4]}")
    for p in files:
        before = {head[3:].split(" | ")[0]: plain(en) for head, en in review.pairs(p).items()}
        for m in filter(None, map(review.ROW.match, review.finished(p).splitlines())):
            if m[2] in "CI":
                rows += 1
                now = plain(english.get(m[1], ""))
                if m[1] not in waived and now != plain(m[4].strip("`")) and now == before.get(m[1]):
                    bad.append(f"{p.name}: {m[1]} is as it was reviewed: {m[3][:80]}")
    done = f"{len(files)} reports, {rows} Critical or Important rows, all dealt with; no text unread"
    return bool(files) and not bad, "; ".join(bad[:5]) or done


def story():
    gate = Path(SKILL) / "scripts" / "qa_gate.py"
    ok, last = run("tools/batches.py", "chapters")
    if ok:
        ok, last = run(gate, "init", STORY / "manifest.tsv", STORY / "chapters", "--glob", "*.txt")
    if ok:
        ok, last = run(gate, "check", STORY / "manifest.tsv", STORY / "verdicts")
    return ok, last


def main():
    parts = [("text", lambda: run("tools/batches.py", "lint")), ("boxes", lambda: run("tools/boxes_tsv.py", "check")),
             ("graphics", lambda: run("tools/gfx.py", "check")), ("reviews", reviews), ("story", story)]
    good = True
    for name, part in parts:
        ok, last = part()
        good &= ok
        print(f"{name:9s} {'ok' if ok else 'FAILS'}  {last}", flush=True)
    print("phase 6 check " + ("ok" if good else "FAILS"))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
