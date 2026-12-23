"""Phase 2 check: the debug tool reaches everything from a cold boot (docs/re/debug-tool.md).

usage: python -X utf8 tools/debug_check.py [--rom ROM] [--jobs 8] [--only REGEX] [--part scenes|saves|view]
1 scenes  every line of tools/debug/scenes.tsv is reached, with a state and a proof shot (work/states/)
2 saves   the game writes a save, tools/debug/save.py edits it, the game loads each edited one and holds its numbers
3 view    tools/debug/view.py shows strings of every kind in the game's message box and reads them back from it
Exit 0 only when all parts pass. --only takes the scenes whose name matches (for work on one scene; not the check).
"""
import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "debug")]
import save  # noqa: E402
from skill import SKILL  # noqa: E402

SCENES, WARP = ROOT / "tools/debug/scenes.tsv", ROOT / "tools/debug/warp.lua"
STATES, SAVES = ROOT / "work/states", ROOT / "work/saves"
LOAD_ROUTE = "330 -;6 start;100 -;6 a;80 -;6 a;80 -;6 a;300 -"  # title > Load (chosen when a save exists) > slot 1 > yes
# a message with the hero's name, a choice, the staff roll, one string of each table kind, ARM9 strings
VIEW = ["scn004:3", "scn133:0", "data/weapon/weapondata.dat:3", "data/quest/questdata.dat:0", "data/pos/posdata000.dat",
        "data/stage/stage001.dat", "data/help_message.dat:0", "data/confirm_message.dat:3", "arm9:020B1840",
        "scn065:22:69", "item:5:desc", "pos003:desc", "confirm:57", "stage000:name"]  # ids as in script/


def regen(rom, jobs, scenes, *more):
    cmd = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/scene_states.py", "regen", str(scenes), "--rom", str(rom),
           "--warp", str(WARP), "--out", str(STATES), "--jobs", str(jobs), *more]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf8", errors="replace")
    for line in r.stdout.splitlines() + r.stderr.splitlines():
        if line.startswith("MISS") or " ok: " in line or (r.returncode and "rror" in line):
            print(" ", line[:200])
    return r.returncode == 0


def scenes(rom, jobs, only):
    src = SCENES
    if only:
        src = ROOT / "work/tmp/scenes_only.tsv"
        src.parent.mkdir(parents=True, exist_ok=True)
        rows = [x for x in SCENES.read_text(encoding="utf8").splitlines(True) if re.search(only, x.split("\t")[0])]
        src.write_text("".join(rows), encoding="utf8", newline="\n")
    return regen(rom, jobs, src)


def saves(rom, jobs, _only):
    save.base(SAVES / "base.dsv", rom)
    for name, changes in save.CASES.items():
        save.edit(SAVES / "base.dsv", SAVES / f"{name}.dsv", changes)
    one = ROOT / "work/tmp/scenes_title.tsv"  # scene_states.py wants a scene list too
    one.parent.mkdir(parents=True, exist_ok=True)
    one.write_text("title_menu\t0x1=0x1\t900\n", encoding="utf8", newline="\n")
    ok = regen(rom, jobs, one, "--sav-cases", str(SAVES / "*.dsv"), "--sav-route", LOAD_ROUTE, "--sav-flag", "0x1=0x1")
    for name in ["base", *save.CASES]:
        s = save.Slot(save.load(SAVES / f"{name}.dsv"), 0)
        log = STATES / "_sav" / name / "log.txt"
        got = re.search(r"^LOADED (.*)$", log.read_text(encoding="utf8", errors="replace") if log.exists() else "", re.M)
        have = dict(x.split("=") for x in got[1].split()) if got else {}
        want = {k: s.field(k) for k in ("chapter", "route", "place", "scenario", "stage", "money")}
        want |= {"sword": s.item(0), "hero": s.field("level0")}
        bad = [f"{k}: save {v}, game {have.get(k)}" for k, v in want.items() if have.get(k) != str(v)]
        print(f"  {name}: " + ("; ".join(bad) or "game holds the save's numbers"))
        ok = ok and not bad
    return ok


def view(rom, _jobs, _only):
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/debug/view.py"), *VIEW, "--rom", str(rom),
                        "--out", "work/qa/view/check"], cwd=ROOT, capture_output=True, text=True, encoding="utf8")
    print("  " + (r.stdout + r.stderr).strip().replace("\n", "\n  ")[:1500])
    return r.returncode == 0 and "skipped" not in r.stdout


def main():
    parts = {"saves": saves, "view": view, "scenes": scenes}
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default=str(ROOT / "rom" / "Tactical Guild (Japan).nds"))
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--only")
    ap.add_argument("--part", choices=list(parts))
    a = ap.parse_args()
    failed = []
    for name, fn in parts.items():
        if a.part not in (None, name):
            continue
        t = time.time()
        print(f"{name}:", flush=True)
        ok = fn(Path(a.rom).resolve(), a.jobs, a.only)
        print(f"{name}: {'ok' if ok else 'FAILED'} ({time.time() - t:.0f} s)", flush=True)
        if not ok:
            failed.append(name)
    print("debug check " + ("FAILED: " + ", ".join(failed) if failed else "ok"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
