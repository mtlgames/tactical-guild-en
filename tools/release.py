"""Build, gate and package one release. Never publishes. Phase 9 check.

    python -X utf8 tools/release.py --version 1.0 [--force]

Stops at the first group with a failure:
1 build      the English ROM, from the dump rom.sha1 pins
2 side by side
  phase 7    every test, text lint, width gate, ROM against dump and script, reviews read, polish list (`phase7_check.py`)
  smoke      a cold boot to the title and on
  jp_left    no Shift-JIS kana text left from the original
  playtest   every chapter of docs/synopsis.md has a row in docs/playtest.tsv; no open box in docs/bugs.md
  readme     README.md and docs/release-readme.txt have no placeholder left
3 side by side (after 2: the two groups write the same work files)
  phase 8    tour, visual verdicts, labels, centred boxes, text coverage for this very build (`phase8_check.py`)
  story      the story pass has read every chapter as it is now (qa_gate.py; `batches.py chapters` rewrites them first)
4 package    xdelta patch, applied to a clean dump and compared, patchaudit (no original data in it), zip (patch + README)
The debug tool is Lua beside the emulator, so there is nothing to switch off in the ROM (`romcheck.py` proves it).
From the skill's assets/release.py."""
import argparse
import filecmp
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
SCRIPTS = f"{SKILL}/scripts"
GAME = "Tactical_Guild_EN"
ORIGINAL = ROOT / "rom" / "Tactical Guild (Japan).nds"
BUILT = ROOT / "build" / "tactical_guild_en.nds"
README = ROOT / "docs" / "release-readme.txt"
STORY = "work/qa/story"
MAX_CARRY_MB = 16  # what the patch may carry of its own (patchaudit.py)


def sums(path):
    data = path.read_bytes()
    return f"{len(data):,} bytes, CRC32 {zlib.crc32(data):08X}, SHA-1 {hashlib.sha1(data).hexdigest()}"


def commands(*cmds):
    """Run the commands one after the other -> error text, or None"""
    for cmd in cmds:
        r = subprocess.run([str(c) for c in cmd], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           encoding="utf-8", errors="replace")
        if r.returncode:
            return f"exit {r.returncode}\n" + "\n".join("    " + x[:200] for x in r.stdout.strip().splitlines()[-25:])
    return None


def playtest():
    chapters = re.findall(r"(?m)^## (\d\d) ", (ROOT / "docs/synopsis.md").read_text(encoding="utf-8"))
    rows = [x.split("\t") for x in (ROOT / "docs/playtest.tsv").read_text(encoding="utf-8").splitlines()[1:]]
    missing = [c for c in chapters if not any(r[0] == c and len(r) == 4 and all(r) for r in rows)]
    if missing or not chapters:
        return f"docs/playtest.tsv has no complete row for chapter {' '.join(missing)}"
    left = re.findall(r"(?m)^\s*[-*]\s*\[ \].*$", (ROOT / "docs/bugs.md").read_text(encoding="utf-8"))
    return f"{len(left)} open in docs/bugs.md, first: {left[0].strip()[:160]}" if left else None


def readme():
    sys.path.append(f"{SCRIPTS}/hooks")
    from guard_bash import PLACEHOLDER
    for path in (ROOT / "README.md", README):
        left = sorted(set(PLACEHOLDER.findall(path.read_text(encoding="utf-8"))))
        if left:
            return f"{path.name} still has placeholders: {left[:8]}"
    return None


def group(jobs):
    """Run {name: function -> error or None} side by side; exit if one fails."""
    def timed(job):
        t = time.time()
        return job(), time.time() - t
    with ThreadPoolExecutor(len(jobs)) as pool:
        done = dict(zip(jobs, pool.map(timed, jobs.values())))
    for name, (err, secs) in done.items():
        print(f"{name:9s} {'FAILS  ' + err if err else 'ok'}  ({secs:.0f} s)", flush=True)
    bad = [name for name, (err, _) in done.items() if err]
    if bad:
        sys.exit(f"release stopped at: {', '.join(bad)}")


def xdelta():
    exe = next((p for p in sorted((ROOT / "tools/xdelta3").glob("xdelta3*")) if p.is_file()), None)
    return exe or sys.exit("no tools/xdelta3/xdelta3*: run the skill's fetch_emu.py xdelta3")


def make_patch(patch):
    # -B, -W: one window over the whole ROM. With the default 8 MB windows xdelta missed 390 KB of sound data that only
    #   moved and stored it in the patch (patchaudit.py refuses that), however deep it searched.
    # -S none: web patchers can't read xdelta's second compression. -A=: else the header holds the full local paths.
    err = commands([xdelta(), "-f", "-e", "-9", "-S", "none", "-A=", "-B", 64 << 20, "-W", 16 << 20,
                    "-s", ORIGINAL, BUILT, patch])
    if err:
        return err
    data = patch.read_bytes()
    if data[:4] != b"\xd6\xc3\xc4\x00" or data[4] & 1:
        return "the patch is no plain VCDIFF file: web patchers can't read it"
    if any(x.encode() in data for x in (ROOT.name, Path.home().name, BUILT.name)):
        return "the patch holds a local path"
    return None


def reapply(patch):
    with tempfile.TemporaryDirectory(prefix="tgrel_") as tmp:
        clean, out = Path(tmp, "clean.nds"), Path(tmp, "out.nds")
        shutil.copy(ORIGINAL, clean)
        err = commands([xdelta(), "-f", "-d", "-B", clean.stat().st_size, "-s", clean, patch, out])
        if not err and not filecmp.cmp(out, BUILT, shallow=False):
            err = "the patch applied to a clean dump does not give the build"
        return err


def audit(patch):
    return commands(PY + [f"{SCRIPTS}/patchaudit.py", ORIGINAL, patch, "--built", BUILT, "--max-carry", MAX_CARRY_MB,
                          "--xdelta", xdelta()])


def make_zip(patch, out, version):
    text = README.read_text(encoding="utf-8")
    text = text.replace("{VERSION}", version).replace("{BASE}", sums(ORIGINAL)).replace("{PATCHED}", sums(BUILT))
    if left := sorted(set(re.findall(r"\{[A-Z][A-Z0-9_]*\}", text))):
        return f"{README.name} has {' '.join(left)}; only {{VERSION}} {{BASE}} {{PATCHED}} are filled"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(patch, patch.name)
        z.writestr("README.txt", text.replace("\n", "\r\n"))
    with zipfile.ZipFile(out) as z:
        if z.testzip() or z.read(patch.name) != patch.read_bytes() or len(z.namelist()) != 2:
            return "the zip does not hold what was put in"
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", required=True, help="X.Y, used in the file names")
    ap.add_argument("--force", action="store_true", help="overwrite this version's files")
    a = ap.parse_args()
    if not re.fullmatch(r"\d+\.\d+", a.version):
        sys.exit("--version X.Y")
    out = ROOT / "release"
    patch, zipped = (out / f"{GAME}_v{a.version}.{x}" for x in ("xdelta", "zip"))
    if not a.force and (patch.exists() or zipped.exists()):
        sys.exit(f"v{a.version} is already in release/: pick a new --version, or --force to overwrite")

    group({"build": lambda: commands(PY + ["tools/build.py"])})
    built = sums(BUILT)
    group({
        "phase 7": lambda: commands(PY + ["tools/phase7_check.py"]),
        "smoke": lambda: commands(PY + [f"{SCRIPTS}/emu.py", BUILT, "--out", "work/qa/release-smoke", "--route",
                                        "tools/routes/boot.txt", "--smoke"]),
        "jp_left": lambda: commands(PY + [f"{SCRIPTS}/jp_left.py", BUILT, "--orig", ORIGINAL, "--sjis", "--min", "4"]),
        "playtest": playtest,
        "readme": readme,
    })
    group({
        "phase 8": lambda: commands(PY + ["tools/phase8_check.py"]),
        "story": lambda: commands(
            PY + ["tools/batches.py", "chapters"],
            PY + [f"{SCRIPTS}/qa_gate.py", "init", f"{STORY}/manifest.tsv", f"{STORY}/chapters", "--glob", "*.txt"],
            PY + [f"{SCRIPTS}/qa_gate.py", "check", f"{STORY}/manifest.tsv", f"{STORY}/verdicts"]),
    })
    out.mkdir(exist_ok=True)
    group({"patch": lambda: make_patch(patch)})
    group({"re-apply": lambda: reapply(patch), "audit": lambda: audit(patch)})
    group({"zip": lambda: make_zip(patch, zipped, a.version)})
    if sums(BUILT) != built:
        sys.exit("build/ changed while the gates ran: run again")
    print(f"built    {built}\nrelease  {zipped.relative_to(ROOT).as_posix()} ({zipped.stat().st_size:,} bytes): "
          f"{patch.name} + README.txt")


if __name__ == "__main__":
    main()
