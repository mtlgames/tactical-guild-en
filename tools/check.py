"""check.py: the repo's one-command check (tests + text lint). The pre-commit hook runs it.

    python -X utf8 tools/check.py            # fast tests (ROM tests skip when rom/ is absent)
    python -X utf8 tools/check.py --slow     # also the slow tests (full rebuilds)

Runs pytest over tests/, one process per test file side by side, and tools/batches.py lint once the script exists."""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
NO_TESTS = 5  # pytest's exit code when -m deselects a whole file


def run(args):
    r = subprocess.run(PY + args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                       encoding="utf-8", errors="replace")
    return args, r.returncode, r.stdout


def main():
    jobs = []
    for f in sorted((ROOT / "tests").glob("test_*.py")):
        jobs.append(["-m", "pytest", "-q", str(f)] + ([] if "--slow" in sys.argv else ["-m", "not slow"]))
    batches = ROOT / "tools" / "batches.py"
    if batches.exists() and (ROOT / "script").exists():
        phases = json.loads((ROOT / "docs" / "status.json").read_text(encoding="utf-8"))["phases"]
        done = next(p["passes"] for p in phases if p["phase"] == 6)  # until all is translated: only what there is
        jobs.append([str(batches), "lint" if done else "check"])
    with ThreadPoolExecutor(max(1, min(4, (os.cpu_count() or 2) // 2))) as pool:
        done = list(pool.map(run, jobs))
    bad = 0
    for args, rc, out in done:
        name = next(Path(a).name for a in args if a.endswith(".py"))
        failed = rc not in ((0, NO_TESTS) if "pytest" in args else (0,))
        bad += failed
        print(f"{name}: {out.strip() if failed else (out.strip().splitlines() or ['ok'])[-1]}")
    print(f"check: {bad} of {len(jobs)} failed" if bad else "check ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
