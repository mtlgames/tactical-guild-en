"""boxscan.py: where the game draws each text group, from a marker build (phase 5; for docs/boxes.tsv).

    python -X utf8 tools/boxscan.py run [--rom build/markers.nds] [--only REGEX] [--jobs 10]
    python -X utf8 tools/boxscan.py steps [--rom ..] [--only REGEX]     # the same for the longer paths in steps.tsv
    python -X utf8 tools/boxscan.py report [GROUP]      # group -> scene, x, y (one line per place); GROUP: every string
    python -X utf8 tools/boxscan.py unseen              # ARM9 strings no scan has shown
    python -X utf8 tools/boxscan.py edges [GROUP]       # measured room per place; first scan build.py --markers --wide 1.6
                                                        # and, with --blank, build.py --blank
    python -X utf8 tools/boxscan.py shots               # the shots of docs/boxes.tsv, from the scans of markers + blank

run boots every scene of tools/debug/scenes.tsv that matches with the text log on -> work/boxscan/<scene>.png and
_run/<scene>/log.txt. A marker starts with the short form of its id, so each drawn string leads back to its entry."""
import argparse
import collections
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import boxes_tsv  # noqa: E402
import engine  # noqa: E402
import gametext  # noqa: E402
import markers  # noqa: E402
import repack  # noqa: E402
from skill import SKILL  # noqa: E402

OUT = ROOT / "work" / "boxscan"
BLANK = ROOT / "work" / "blank"  # the same scans of a build without text
SCENES = ROOT / "tools" / "debug" / "scenes.tsv"
STEPS = ROOT / "tools" / "debug" / "steps.tsv"


def run(rom, only, jobs):
    OUT.mkdir(parents=True, exist_ok=True)
    src = OUT / "scenes.tsv"
    src.write_text("".join(x for x in SCENES.read_text(encoding="utf8").splitlines(True)
                           if re.search(only, x.split("\t")[0])), encoding="utf8", newline="\n")
    r = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/scene_states.py", "regen", str(src), "--rom", str(rom),
                        "--warp", str(ROOT / "tools/debug/warp.lua"), "--out", str(OUT), "--jobs", str(jobs), "--var",
                        "TEXTLOG=2"], cwd=ROOT, capture_output=True, text=True, encoding="utf8", errors="replace")
    print("\n".join(x[:200] for x in r.stdout.splitlines() if x.startswith("MISS") or " ok: " in x))
    return r.returncode


def steps(rom, only, jobs):
    """The paths of tools/debug/steps.tsv, a shot every 40 frames -> _run/<name>/"""
    def one(row):
        name, scene, keys, frames, *_options = row
        scene, _, screen = scene.partition("@")
        d = OUT / "_run" / name
        shutil.rmtree(d, ignore_errors=True)
        cmd = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(rom), "--out", str(d), "--script",
               str(ROOT / "tools/debug/warp.lua"), "--var", f"SCENE='{scene}'", "--var", "TEXTLOG=2", "--var", "STAY=1",
               "--var", f"STEPS='{keys}'", *(["--var", f"SCREEN={screen}"] if screen else []), "--frames", frames, "--shot-every", "40", "--timeout", "120"]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf8", errors="replace")
        log = (d / "log.txt").read_bytes() if (d / "log.txt").exists() else b""
        return name, r.returncode, b"WARP " in log and b"SCENARIO" in log or scene.startswith("title") and b"title" in log
    rows = [x.split("\t") for x in STEPS.read_text(encoding="utf8").splitlines() if x and x[0] != "#"]
    rows = [x for x in rows if re.search(only, x[0])]
    with ThreadPoolExecutor(jobs) as ex:
        bad = [n for n, rc, ok in ex.map(one, rows) if rc or not ok]
    print(f"{len(rows) - len(bad)}/{len(rows)} paths run" + (f"; check {bad}" if bad else ""))
    return 1 if bad else 0


def drawn_strings(rom):
    """-> (scene, frame, x, y, alignment, entry, text) of every marker in the logs"""
    code = repack.arm9_unpack(ndspy.rom.NintendoDSRom.fromFile(str(rom)))
    ids = {}
    for d in gametext.load().values():
        for e in d.get("entries", []):
            if not e.get("enc"):  # UTF-16: the DS menu draws those
                ids[markers.short(e["id"])] = e
    for log in sorted(OUT.glob("_run/*/log.txt")):
        drawn = [(int(m[1]), int(m[2]), int(m[3]), int(m[4], 16), m[5]) for m in re.finditer(
            rb"AT (\d+) [0-9A-F]{8} (-?\d+) (-?\d+) ([0-9A-F]+) (.*?)\r?\n", log.read_bytes())]
        have = {(x, y, s) for _n, x, y, _f, s in drawn}
        for n, x, y, flags, s in drawn:
            if (x - 1, y, s) in have or (x, y - 1, s) in have:  # the shadow, drawn 1 px off
                continue
            text = engine.expand(code, s).decode("cp932", "replace")
            head = re.match(r"[0-9A-Za-z.]+", text)
            e = ids.get(head[0]) if head else None
            if e:
                side = "centre" if flags & 0x10 else "right" if flags & 0x20 else "left"
                yield log.parent.name, n, x, y, side, e, text


def places(rom):
    """-> {group: {(scene, x, y, alignment): [(entry, text)]}}"""
    out = collections.defaultdict(lambda: collections.defaultdict(list))
    for scene, _n, x, y, side, e, text in drawn_strings(rom):
        out[e["box"]][scene, x, y, side].append((e, text))
    return out


def shot(folder, scene, frame):
    """The screenshot that shows what was drawn at that frame: a path's next one (its last only for a string drawn just
    before; a path that ended earlier has no such picture), or the one picture of a scene."""
    shots = sorted(folder.glob(f"_run/{scene}/f0*.png"))
    if not shots:
        return folder / f"{scene}.png"
    late = shots[-1] if int(shots[-1].stem[1:]) >= frame else folder / f"_run/{scene}/none.png"
    return next((p for p in shots if int(p.stem[1:]) >= frame + 12), late)


def visible(rom, group, most, lit=False):
    """-> (place, scene, ink, top of its screen, shot, blank shot) of what the shots really show: at most `most` per place
    (group, alignment, x, y). Ink = pixels that differ from the build without text around the start of the string.
    lit: leave out (and don't count) shots taken in the middle of a fade."""
    from PIL import Image, ImageChops
    seen = collections.Counter()
    for scene, n, x, y, side, e, _text in drawn_strings(rom):
        key = e["box"], side, x, y
        if (group and not re.fullmatch(group, e["box"])) or seen[key] >= most:
            continue
        a, b = shot(OUT, scene, n), shot(BLANK, scene, n)
        if not (a.exists() and b.exists()):
            continue
        a, b = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
        ink = []
        for top in (0, 192):  # the screen it is on is the one where the two differ
            part = (max(x - 12, 0), top + max(y, 0), min(x + 24, 256), top + min(y + 11, 192))
            if part[0] < part[2] and part[1] < part[3]:
                diff = ImageChops.difference(a.crop(part), b.crop(part)).convert("L").histogram()
                ink.append((sum(diff[20:]), top))
        if ink and max(ink)[0] >= 12:  # else covered or already gone
            top = max(ink)[1]
            if lit and a.crop((0, top, 256, top + 192)).convert("L").getextrema()[1] <= 225:
                continue
            seen[key] += 1
            yield key, scene, *max(ink), a, b


def edges(rom, group, near=40):
    """Room in pixels at every place a group is drawn. The same scenes of a build without text (work/blank) show the empty
    box: the room ends where a pixel of the text's rows stops looking like the background at its start. "<" marks a place
    with less room than docs/boxes.tsv gives the group: a real limit, or a cursor or window that lies over the box."""
    budget = {r["group"]: r["px"] for r in boxes_tsv.load()}
    seen = {}
    for key, scene, _ink, top, _a, b in visible(rom, group, 2):
        _box, side, x, y = key
        rows = [top + r for r in range(max(y, 0) + 1, min(y + 11, 191))]
        px, sample = b.load(), min(max(x + (3 if side == "left" else 0), 0), 255)  # a panel's border may touch x

        def run(step):
            at = sample
            while 0 <= at + step < 256 and all(
                    max(abs(p - q) for p, q in zip(px[at + step, r], px[sample, r])) <= near for r in rows):
                at += step
            return at
        lo, hi = run(-1), run(1)
        room = 2 * min(x - lo, hi - x) if side == "centre" else x - lo if side == "right" else hi - x
        seen.setdefault(key, []).append((room, lo, hi, "low" if top else "top", scene))
    for (box, side, x, y), found in sorted(seen.items()):
        less = "<" if max(found)[0] < budget.get(box, 0) else ""
        print(f"{less}{box}\t{side} {x},{y}\t" + "  ".join(f"{r}px [{lo}-{hi}] {s} {scene}" for r, lo, hi, s, scene in found))


def shots(rom, _group):
    """The proof shots docs/boxes.tsv names, from the scans of rom and of the build without text: per group the shot with
    the most ink at the start of the string. A group that no shot shows loses its old one, so that the gate fails too."""
    best = {}
    for key, scene, ink, _top, a, _b in visible(rom, None, 6, lit=True):
        if ink > best.get(key[0], (0,))[0]:
            best[key[0]] = ink, scene, a
    bad = []
    for r in boxes_tsv.load():
        p = ROOT / r["shot"]
        if p.stem != r["group"]:  # shares another group's box
            continue
        if r["group"] not in best:
            bad.append(r["group"])
            p.unlink(missing_ok=True)
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        best[r["group"]][2].save(p)
    print(f"{len(best)} groups seen; no shot: {bad or 'none'}")
    return 1 if bad else 0


def report(rom, group):
    """One line per column (x and alignment): scenes, rows, an example. With a group also one line per entry."""
    for g, v in sorted(places(rom).items()):
        if group and not re.fullmatch(group, g):
            continue
        cols, each = collections.defaultdict(list), collections.defaultdict(set)
        for (scene, x, y, side), texts in v.items():
            cols[x, side].append((scene, y))
            for e, _t in texts:
                each[e["id"], e["jp"]].add((x, y, side, scene))
        print(f"== {g}: {len(each)} strings seen")
        for (x, side), at in sorted(cols.items()):
            scenes, ys = sorted({s for s, _y in at}), sorted({y for _s, y in at})
            print(f"  {side} x {x}  y {','.join(map(str, ys[:9]))}  {len(scenes)}: {' '.join(scenes[:3])}")
        if group:
            for (ident, jp), at in sorted(each.items()):
                spots = sorted({(x, y, side[0]) for x, y, side, _s in at})
                print(f"{ident}\t{jp}\t{' '.join(f'{x},{y}{s}' for x, y, s in spots[:4])}\t{min(at, key=lambda a: a[3])[3]}")


def unseen(rom, group):
    """ARM9 strings and line-file messages the scan has not seen drawn."""
    seen = {e["id"] for v in places(rom).values() for at in v.values() for e, _t in at}
    for file, d in gametext.load().items():
        if file.startswith(("arm9/", "tables/confirm", "tables/help", "tables/next", "tables/dead")):
            left = [e for e in d.get("entries", []) if e["id"] not in seen and not e.get("enc")
                    and (not group or re.fullmatch(group, e["box"]))]
            print(f"== {file}: {len(left)} unseen: " + "  ".join(f"{e['id'][-5:]} {e['jp'][:12]}" for e in left))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["run", "steps", "report", "unseen", "edges", "shots"])
    ap.add_argument("--blank", action="store_true", help="run/steps: into work/blank (for edges)")
    ap.add_argument("group", nargs="?")
    ap.add_argument("--rom", default=str(ROOT / "build" / "markers.nds"))
    ap.add_argument("--only", default=".")
    ap.add_argument("--jobs", type=int, default=14)
    a = ap.parse_args()
    if a.blank:
        OUT = BLANK
    if a.what in ("run", "steps"):
        sys.exit((run if a.what == "run" else steps)(Path(a.rom).resolve(), a.only, a.jobs))
    sys.exit(dict(report=report, unseen=unseen, edges=edges, shots=shots)[a.what](a.rom, a.group))
