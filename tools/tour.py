"""tour.py: the QA tour of phase 8. Every message, scene and menu path of the English build, as sheets for the reviewers.

    python -X utf8 tools/tour.py run [NAME-REGEX] [--rom en|jp|markers] [--jobs 8]   # boots; skips what is up to date
    python -X utf8 tools/tour.py sheets [NAME-REGEX]      # work/qa/tour/<name>/<n>.png from the runs
    python -X utf8 tools/tour.py cover                    # work/qa/cover/<name>/log.txt, build/strings.tsv, build/text.tsv
    python -X utf8 tools/tour.py init                     # the gate's manifest (qa_gate.py init with our options)

Jobs, by name:
  msgNNN    every message and choice of a story scenario in the message box (tools/debug/view.py), dialogue crops
  msghero   the 120 messages that get widest when the hero has the widest name (ten W)
  s_<kind>  the scenes of tools/debug/scenes.tsv that differ only in number, six to a sheet: s_stg, s_after, s_scn ..
  <scene>   every other scene of scenes.tsv, beside the original
  <path>    the paths of tools/debug/steps.tsv, a picture after every input, beside the original at the same input
  fightNN   every stage: its title, goals and foes on the map before the battle, three stages to a sheet (fightsN)
  labels    every redrawn label, cut from the screen it was found on (tools/labels_seen.py)
  text      every table and ARM9 string in the message box: only for `cover`, no sheets
What is drawn where is read from the marker build (each string shows its id), run through the same scenes and paths."""
import argparse
import collections
import hashlib
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import ndspy.rom
from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "debug")]
import engine  # noqa: E402
import gametext  # noqa: E402
import markers  # noqa: E402
import repack  # noqa: E402
import view  # noqa: E402
from skill import SCRIPTS, SKILL  # noqa: E402

sys.path.append(SCRIPTS)
import pool  # noqa: E402

QA = ROOT / "work" / "qa"
TOUR, COVER = QA / "tour", QA / "cover"
WARP = ROOT / "tools" / "debug" / "warp.lua"
ROMS = {"en": ROOT / "build" / "tactical_guild_en.nds", "jp": repack.ROM, "markers": ROOT / "build" / "markers.nds"}
KINDS = re.compile(r"(scn|stg|after|ch|place|win|lose|ending)(\d+)")  # scenes that differ only in number
BOX = (0, 106, 256, 192)  # message box with its name plate
TOP = (0, 0, 256, 192)
LISTS = {  # paths that go through every entry of a table: (the part that changes, columns, tiles per sheet)
    "all_sell": (TOP, 3, 12), "all_quests": (TOP, 3, 12), "all_jobs": (TOP, 3, 12), "all_goals": (TOP, 3, 12),
    "all_details": ((140, 28, 256, 192), 7, 35), "all_objects": ((134, 0, 256, 134), 7, 42),
    "all_terrain": ((134, 132, 256, 192), 7, 84), "all_names": ((144, 22, 250, 38), 8, 280)}
ENGINE = ["asm/engine.asm", "tools/engine.py", "tbl/font_en.txt", "tools/debug/warp.lua", "tools/debug/scene_defs.lua"]


def digest(*parts):
    h = hashlib.sha1()
    for p in parts:
        h.update(p.read_bytes() if isinstance(p, Path) else p if isinstance(p, bytes) else str(p).encode())
    return h.hexdigest()


def rows(name):
    text = (ROOT / "tools" / "debug" / name).read_text(encoding="utf-8")
    return [x.split("\t") for x in text.splitlines() if x and x[0] != "#"]


# --- jobs ---------------------------------------------------------------------------------------------------------------

def emu(rom, out, frames, *variables):
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    cmd = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(rom), "--out", str(out), "--script", str(WARP),
           "--frames", str(frames), "--timeout", "170", *(x for v in variables for x in ("--var", v))]
    return pool.run_cmd(cmd, out / "emu.log", 900)  # emu.py waits for a free emulator slot, shared with other sessions


def small(folder, box=None):
    """The emulator's pictures are 140 KB each; the disk is nearly full."""
    for p in folder.glob("*.png"):
        im = Image.open(p).convert("RGB")
        (im.crop(box) if box else im).quantize(255).save(p, optimize=True)


def scene_job(which, name, frames):
    out = QA / f"run_{which}" / name

    def run():
        rc = emu(ROMS[which], out, frames, f"SCENE='{name}'", "SCENE_FLAG=1", "SCENE_VAL=1", "TEXTLOG=2")
        log = (out / "log.txt").read_bytes() if (out / "log.txt").exists() else b""
        marks = re.findall(rb"^SCENE_(OK|FAIL)", log, re.M)
        small(out)
        return rc or (0 if marks and marks[-1] == b"OK" and (out / "final.png").exists() else 9)
    return out, digest(ROMS[which], WARP, ROOT / ENGINE[-1], frames), run, 0


def step_job(which, row):
    name, scene, keys, _frames, *options = row
    scene, _, screen = scene.partition("@")
    count = sum(int(n or 1) for n in re.findall(r"\S+?(?:\*(\d+))?(?=\s|$)", keys)) + 100 * keys.count("[")
    out = QA / f"run_{which}" / name

    def run():
        rc = emu(ROMS[which], out, 40000, f"SCENE='{scene}'", "TEXTLOG=2", "STAY=1", "STEPSHOT=1", f"STEPS='{keys}'",
                 *options, *([f"SCREEN={screen}"] if screen else []))
        done = (out / "log.txt").exists() and b"STEPS DONE" in (out / "log.txt").read_bytes()
        small(out)
        return rc or (0 if done else 9)
    return out, digest(ROMS[which], WARP, ROOT / ENGINE[-1], *row), run, count


def view_job(which, rom, name, k, items):
    out = QA / f"run_{which}" / name / str(k)

    def run():
        _k, rc, drawn = view.run(ROMS[which].resolve(), rom, out.parent, (k, items), "W" * 10 if name == "msghero" else None)
        made, log = out.parent / "_run" / str(k), []
        for n, (ident, cmd) in enumerate(items, 1):
            got = drawn.get(n, [])
            want = [re.escape(w).replace(b"%s", b".+") for w in rom.texts(cmd)]
            if not (made / f"page{n}.png").exists() or not all(any(re.fullmatch(w, g, re.S) for g in got) for w in want):
                print(f"MISS {ident} (exit {rc})", flush=True)
                return 9
            log.append(f"{n}\t{ident}\n")
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        for n in range(1, len(items) + 1):
            if name != "text":
                shutil.move(made / f"page{n}.png", out / f"p{n:03d}.png")
        small(out, BOX)
        (out / "pages.tsv").write_text("".join(log), encoding="utf-8", newline="\n")
        shutil.rmtree(made, ignore_errors=True)
        return 0
    return out, digest(view.blob(rom, [c for _i, c in items]), *(ROOT / x for x in ENGINE), ROOT / "tools/debug/view.lua"), run, len(items)


# every stage: past its opening talk, deploy, start; then the map with its title and goals, and the lists of all units
FIGHT = "L700 60 d a d a d a d d d d a s a 120" + " l" * 18 + " r r r r d d d d d d"


LONG = {"stg09": ("L700", "L2600"), "stg16": ("L700", "L2600"), "stg29": ("L700", "L2600"),  # long talks
        "stg92": (" l" * 18, " l" * 40), "stg93": (" l" * 18, " l" * 40)}  # many foes


def fights():
    return [[f"fight{n[3:]}", n, FIGHT.replace(*LONG.get(n, ("", ""))), "0"] for n, *_row in rows("scenes.tsv")
            if re.fullmatch(r"stg\d+", n)]


def jobs(which, only):
    """-> {job name: (folder, key, run, cost)}"""
    out = {}
    for name, _flag, frames in rows("scenes.tsv"):
        kind = KINDS.fullmatch(name)
        if re.search(only, name) or kind and re.search(only, f"s_{kind[1]}"):
            if which != "jp" or not kind:
                out[name] = scene_job(which, name, int(frames) + 900)
    for row in [*rows("steps.tsv"), *fights()]:
        if re.search(only, row[0]):
            out[row[0]] = step_job(which, row)
    if which == "en":
        rom, step = view.Rom(ROMS[which]), view.PAGES
        docs = {f: [e for e in d.get("entries", []) if e.get("en") and not e.get("enc")] for f, d in gametext.load().items()}
        sets = {f"msg{f[-3:]}": [f[9:]] for f, d in docs.items() if f.startswith("scenario/") and d}
        named = [e for d in docs.values() for e in d if "%s" in e["en"] and e["box"] in ("msg", "shout")]
        named.sort(key=lambda e: -max(engine.text_width(x.replace("%s", "W" * 10)) for x in e["en"].split(gametext.BREAK) if "%s" in x))
        sets["msghero"] = [e["id"] for e in named[:120]]
        sets["text"] = [e["id"] for f, d in docs.items() if not f.startswith("scenario/") for e in d]
        for name, ids in sets.items():
            if re.search(only, name):
                items = [p for i in ids for p in view.pages(rom, i)]
                for k in range(0, len(items), step):
                    out[f"{name}#{k // step}"] = view_job(which, rom, name, k // step, items[k:k + step])
                (QA / f"run_{which}" / name).mkdir(parents=True, exist_ok=True)
                (QA / f"run_{which}" / name / "blocks").write_text(str(-(-len(items) // step)))
                for old in (QA / f"run_{which}" / name).glob("[0-9]*"):
                    if int(old.name) * step >= len(items):
                        shutil.rmtree(old)
    return out


def check(which, only):
    todo = jobs(which, only)
    old = [n for n, j in todo.items() if not pool.current(j[0] / "done", j[1])]
    print(f"{which}: {len(todo)} runs, {len(old)} not up to date {' '.join(sorted(old)[:12])}")
    return 1 if old else 0


def run(which, only, workers):
    todo, t = jobs(which, only), time.time()
    got = pool.run_pool(list(todo), lambda n: todo[n][2](), workers=workers, key=lambda n: todo[n][1],
                        marker=lambda n: todo[n][0] / "done", cost=lambda n: todo[n][3])
    bad = {n: v for n, v in got.items() if v not in ("ok", "skipped")}
    print(f"{which}: {collections.Counter(v.split()[0] for v in got.values())} in {time.time() - t:.0f} s")
    for n, v in sorted(bad.items()):
        print("  ", n, v)
    return 1 if bad else 0


# --- sheets --------------------------------------------------------------------------------------------------------------

def sheet(path, tiles, cols):
    """tiles: [(label, image)] -> one PNG at twice the size, each tile under its label"""
    w, h = max(im.width for _l, im in tiles) * 2 + 8, max(im.height for _l, im in tiles) * 2 + 20
    out = Image.new("RGB", (w * cols, h * -(-len(tiles) // cols)), (70, 0, 70))
    draw = ImageDraw.Draw(out)
    for n, (label, im) in enumerate(tiles):
        x, y = n % cols * w, n // cols * h
        draw.text((x + 4, y + 2), label, fill=(255, 255, 255), font_size=13)
        out.paste(im.resize((im.width * 2, im.height * 2), Image.NEAREST), (x + 4, y + 18))
    path.parent.mkdir(parents=True, exist_ok=True)
    out.quantize(255).save(path)


def pages(name, tiles, cols, per):
    shutil.rmtree(TOUR / name, ignore_errors=True)
    for n in range(0, len(tiles), per):
        sheet(TOUR / name / f"{n // per + 1:02d}.png", tiles[n:n + per], cols)
    return -(-len(tiles) // per)


def rgb(p):
    return Image.open(p).convert("RGB")


def moved(a, b):
    """Pixels that differ between two pictures"""
    return sum(ImageChops.difference(a, b).convert("L").point(lambda v: v > 24 and 1).histogram()[1:2])


def pair(en, jp):
    out = Image.new("RGB", (en.width * 2 + 4, en.height), (70, 0, 70))
    out.paste(en, (0, 0))
    if jp:
        out.paste(jp, (en.width + 4, 0))
    return out


def scene_groups():
    """{s_<kind><n>: [scene names]}: the scenes that differ only in number, thirty to a group"""
    kinds = collections.defaultdict(list)
    for name, *_row in rows("scenes.tsv"):
        if kind := KINDS.fullmatch(name):
            kinds[f"s_{kind[1]}"].append(name)
    return {f"{k}{n // 30}": v[n:n + 30] for k, v in kinds.items() for n in range(0, len(v), 30)}


def fight_tiles(name):
    """The title and the right panel (unit or goals, terrain) of a stage, each different one once"""
    tiles, kept = [], []
    for p in sorted((QA / "run_en" / name).glob("s*.png"))[15:]:
        im, tile = rgb(p), Image.new("RGB", (128, 212), (70, 0, 70))
        tile.paste(im.crop((0, 0, 128, 20)), (0, 0))
        tile.paste(im.crop((128, 0, 256, 192)), (0, 20))
        names = tile.crop((0, 0, 128, 150))
        if not any(moved(names, k) < 6 for k in kept):
            kept.append(names)
            tiles.append((f"{name} {int(p.stem[1:])}", tile))
    return tiles


def sheets_of(name):
    """-> (kind, number of sheets made); 0 while a picture is missing"""
    en, jp = QA / "run_en" / name, QA / "run_jp" / name
    if group := scene_groups().get(name):
        shots = [(i, QA / "run_en" / i / "final.png") for i in group]
        return "scenes", pages(name, [(i, rgb(p)) for i, p in shots], 3, 6) if all(p.exists() for _i, p in shots) else 0
    if m := re.fullmatch(r"fights(\d+)", name):
        group = [f[0] for f in fights()][int(m[1]) * 3:][:3]
        if not all((QA / "run_en" / f / "done").exists() for f in group):
            return "fights", 0
        return "fights", pages(name, [t for f in group for t in fight_tiles(f)], 8, 40)
    if name.startswith("msg"):
        parts = sorted(en.glob("[0-9]*"), key=lambda p: int(p.name))
        if not (en / "blocks").exists() or sum((p / "done").exists() for p in parts) != int((en / "blocks").read_text()):
            return "messages", 0
        lines = [(p, *x.split("\t")) for p in parts for x in (p / "pages.tsv").read_text(encoding="utf-8").splitlines()]
        return "messages", pages(name, [(ident, rgb(p / f"p{int(n):03d}.png")) for p, n, ident in lines], 3, 30)
    if not (en / "done").exists():
        return "missing", 0
    tiles, kept = [], []
    if name in LISTS:  # every entry of a table: the panel that changes, without the original
        box, cols, per = LISTS[name]
        for p in sorted(en.glob("s*.png")):
            im = rgb(p).crop(box)
            if not any(moved(im, k) < 6 for k in kept[-2:]):
                kept.append(im)
                tiles.append((str(int(p.stem[1:])), im))
        return "lists", pages(name, tiles, cols, per)
    for p in sorted(en.glob("s*.png")) or [en / "final.png"]:
        im = rgb(p)
        if any(moved(im, k) < 120 for k in kept[-6:]) or kept and sum(im.convert("L").histogram()[:24]) > 0.93 * 256 * 384:
            continue  # nothing new on it, or faded out
        kept.append(im)
        twin, step = jp / p.name, f" step {int(p.stem[1:])}" if p.stem[0] == "s" else ""
        tiles.append((f"{name}{step}   EN | JP", pair(im, rgb(twin) if twin.exists() else None)))
    return "pairs", pages(name, tiles, 1, 2)


def sheets(only):
    names = [n for n, *_row in rows("scenes.tsv") if not KINDS.fullmatch(n)] + [n for n, *_row in rows("steps.tsv")]
    names += [*scene_groups(), *(f"fights{n}" for n in range(-(-len(fights()) // 3))), *(d.name for d in (QA / "run_en").glob("msg*/"))]
    count = collections.Counter()
    names = [n for n in names if re.search(only, n)]
    with ProcessPoolExecutor(8) as ex:
        for name, (kind, n) in zip(names, ex.map(sheets_of, names, chunksize=2)):
            count[kind] += n
            if not n:
                print("no sheets yet:", name)
    print(dict(count), "sheets ->", TOUR)
    return 0


# --- coverage ------------------------------------------------------------------------------------------------------------

def marked(log, code, ids):
    """The ids of the marker strings a run drew"""
    out = set()
    for m in set(re.findall(rb"^AT \d+ [0-9A-F]{8} -?\d+ -?\d+ [0-9A-F]+ (.*?)\r?$", log.read_bytes(), re.M)):
        for t in re.findall(r"[0-9A-Za-z.]+", engine.expand(code, m).decode("cp932", "replace")):
            if t in ids and not t.isdigit():
                out.add(ids[t])
    return out


def cover():
    entries = {e["id"]: (d, e) for f, d in gametext.load().items() for e in d.get("entries", []) if e.get("en")}
    number = {i: n for n, i in enumerate(sorted(entries), 1)}
    code = repack.arm9_unpack(ndspy.rom.NintendoDSRom.fromFile(str(ROMS["markers"])))
    ids = {markers.short(i): i for i, (_d, e) in entries.items() if not e.get("enc")}
    shown, kinds, corrected = collections.defaultdict(set), collections.Counter(), gametext.plates()
    group = {i: g for g, scenes in scene_groups().items() for i in scenes}
    for log in (QA / "run_markers").glob("*/log.txt"):
        shown[group.get(log.parent.name, log.parent.name)] |= marked(log, code, ids)
    places = set().union(*shown.values()) if shown else set()
    plates = {e["jp"]: i for i, (_d, e) in entries.items() if e["box"] == "speaker"}  # the name over a message
    for p in (QA / "run_en").glob("*/*/pages.tsv"):
        for line in p.read_text(encoding="utf-8").splitlines():
            ident = line.split("\t")[1]
            name = p.parents[1].name
            for i in (ident, *(f"{ident}:{n}" for n in range(6))):
                if i in number:
                    shown[name].add(i)
                    plate = plates.get(corrected.get(i, entries[i][1].get("speaker")))
                    if plate and name.startswith("msg"):
                        shown[name].add(plate)
                        places.add(plate)
    shutil.rmtree(COVER, ignore_errors=True)
    for name, got in shown.items():
        (COVER / name).mkdir(parents=True)
        (COVER / name / "log.txt").write_text("".join(f"TEXT {number[i]:X}\n" for i in sorted(got)), encoding="utf-8", newline="\n")
    (ROOT / "build/strings.tsv").write_text("".join(f"{i}\t{n:X}\n" for i, n in number.items()), encoding="utf-8", newline="\n")
    clean = [(i, e["box"], e["jp"], e["en"]) for i, (_d, e) in sorted(entries.items())]
    (ROOT / "build/text.tsv").write_text("id\tgroup\tjp\ten\n" + "".join("\t".join(r) + "\n" for r in clean), encoding="utf-8", newline="\n")
    left = collections.defaultdict(list)
    same = {(entries[i][1]["box"], entries[i][1]["en"]) for i in places}  # the game holds many labels several times
    for i, (_d, e) in entries.items():
        if (e["box"], e["en"]) not in same and not i.startswith("scn"):
            left[e["box"]].append(i)
        kinds[e["box"]] += 1
    print(f"{len(entries)} strings, {len(set().union(*shown.values()))} shown; not seen in their own place:")
    for box, miss in sorted(left.items()):
        print(f"  {box} {len(miss)}/{kinds[box]}: {' '.join(miss[:6])}")
    return 0


def init():
    ignore = ["docs/**", "tests/**", "*.md", "tools/*check*.py", "tools/tour.py", "tools/review.py", "tools/debug/**",
              "tools/batches.py", "tools/boxscan.py", "tools/release.py", "tools/clean.py", "tools/centred.py", "tools/labels_seen.py",".*", "tools/hooks/**", "LICENSE"]
    return subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/qa_gate.py", "init", "work/qa/manifest.tsv",
                           "work/qa/tour", "--glob", "*.png", "--build", "build/tactical_guild_en.nds", "--text-src", "script/**",
                           "--export", "build/text.tsv", "--cover", "work/qa/cover", "--strings", "build/strings.tsv",
                           "--ignore", *ignore], cwd=ROOT).returncode


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["run", "sheets", "cover", "init"])
    ap.add_argument("only", nargs="?", default="")
    ap.add_argument("--rom", choices=ROMS, default="en")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--check", action="store_true", help="run: boot nothing, exit 1 if a picture is not of this ROM and route")
    a = ap.parse_args()
    sys.exit(check(a.rom, a.only) if a.check else run(a.rom, a.only, a.jobs) if a.what == "run" else sheets(a.only) if a.what == "sheets" else
             cover() if a.what == "cover" else init())
