"""Phase 8 check (QA in the emulator): exit 0 only when all of this holds for build/tactical_guild_en.nds as it is now.

usage: python -X utf8 tools/phase8_check.py
smoke    a cold boot to the title and on, no freeze, no black screen (emu.py --smoke)
rom      the build holds the present script and nothing else changed (`romcheck.py`)
tour     every scene, path, stage and message was shot with this build, the marker build and the original: `tour.py run
         --check` compares the keys (hashes of ROM, scripts and route) kept with the pictures
sheets   every contact sheet has a verdict `ok` or `fixed` from a reviewer who saw this very picture (qa_gate.py)
labels   every redrawn label (docs/re/graphics.md) was found on a real screen (`labels_seen.py`)
centred  windows and centred lines measured (`centred.py`)
text     every string was on screen, or docs/text_unshown.tsv says why it can't be (textcover.py)"""
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

ROM = "build/tactical_guild_en.nds"
JOBS = {
    "smoke": [[f"{SKILL}/scripts/emu.py", ROM, "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"]],
    "rom": [["tools/romcheck.py"]],
    "tour": [["tools/tour.py", "run", "--check", "--rom", r] for r in ("en", "markers", "jp")],
    "sheets": [[f"{SKILL}/scripts/qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts"]],
    "labels": [["tools/labels_seen.py"]],
    "centred": [["tools/centred.py"]],
    "text": [["tools/tour.py", "cover"],
             [f"{SKILL}/scripts/textcover.py", "work/qa/cover", "build/strings.tsv", "--waive", "docs/text_unshown.tsv"]],
}


def run(commands):
    t, out = time.time(), []
    for cmd in commands:
        r = subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, encoding="utf-8", errors="replace")
        out += r.stdout.strip().splitlines() or ["no output"]
        if r.returncode:
            return r.returncode, out, time.time() - t
    return 0, out, time.time() - t


def main():
    with ThreadPoolExecutor(4) as pool:
        done = dict(zip(JOBS, pool.map(run, JOBS.values())))
    good = True
    for name, (rc, lines, secs) in done.items():
        good &= rc == 0
        print(f"{name:8s} {'FAILS' if rc else 'ok'}  {lines[-1][:150]}  ({secs:.0f} s)")
        if rc:
            print("\n".join("    " + x[:200] for x in lines[-25:]))
    print("phase 8 check " + ("ok" if good else "FAILS"))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
