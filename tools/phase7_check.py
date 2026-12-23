"""Phase 7 check (insert, fit, check): exit 0 only when all of this holds. The parts run side by side.

usage: python -X utf8 tools/phase7_check.py
tests    every test, the slow ones too, and the text lint: control codes, fields, names, blanks (`check.py --slow`);
         among them the identity build and "only the drawn cells change"
rom      a fresh build, reopened: every text is in it, nothing else changed (`romcheck.py`)
phase 6  the width gate, the drawn labels, and every line and chapter as it is now read by a reviewer (`phase6_check.py`)
polish   docs/polish.md has no open box"""
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JOBS = {"tests": ["tools/check.py", "--slow"], "rom": ["tools/romcheck.py"], "phase 6": ["tools/phase6_check.py"]}


def run(cmd):
    t = time.time()
    r = subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout.strip().splitlines() or ["no output"], time.time() - t


def main():
    with ThreadPoolExecutor(len(JOBS)) as pool:
        done = dict(zip(JOBS, pool.map(run, JOBS.values())))
    good = True
    for name, (rc, lines, secs) in done.items():
        good &= rc == 0
        print(f"{name:8s} {'FAILS' if rc else 'ok'}  {lines[-1][:140]}  ({secs:.0f} s)")
        if rc:
            print("\n".join("    " + x[:200] for x in lines[-25:]))
    rows = re.findall(r"^\s*- \[(.)\]", (ROOT / "docs" / "polish.md").read_text(encoding="utf-8"), re.M)
    left = sum(x not in "xX" for x in rows)
    good &= not left
    print(f"{'polish':8s} {'FAILS' if left else 'ok'}  {len(rows)} rows, {left} open")
    print("phase 7 check " + ("ok" if good else "FAILS"))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
