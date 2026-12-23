"""labels_seen.py: was every redrawn label (gfx/labels.tsv) on screen in the tour? Takes each label's picture out of the
built ROM and looks for those pixels in the tour's pictures (tools/tour.py run), which all start from a cold boot.

    python -X utf8 tools/labels_seen.py [--rom ROM] [--all]     # --all: also list the seen labels with their picture

A label passes when one of its cells is found. Writes work/qa/tour/labels/01.png: each label cut from the screen it was found on,
three times as large, for the visual review. Exit 1 while a label without a line in docs/labels_unshown.tsv
(name<TAB>cells<TAB>reason) is missing."""
import argparse
import functools
import hashlib
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402
import nitro_gfx as g  # noqa: E402
import repack  # noqa: E402

RUNS = ROOT / "work" / "qa" / "run_en"
WAIVED = ROOT / "docs" / "labels_unshown.tsv"
OUT = ROOT / "work" / "qa" / "tour" / "labels" / "01.png"
NEAR = 48  # the tour stores its pictures with 255 colours; letters and their ground are over 100 apart


@functools.cache
def templates(rom):
    """[(row number, cell, picture array, mask array)]"""
    import ndspy.rom
    from unpack import walk
    r = ndspy.rom.NintendoDSRom.fromFile(rom)
    files = {n: bytes(r.files[i]) for n, i in walk(r.filenames) if n.startswith("gra/")}
    arm9, out, sets = bytearray(repack.arm9_unpack(r)), [], {}
    for k, (name, cells, cls, text) in enumerate(gfx.rows()):
        if cls == "logo":
            lg = gfx.Logo(files)
            p = lg.picture()
            p.putpalette([c for v in lg.pal for c in v])
            im = np.array(p.convert("RGB").crop((60, 60, 196, 120)), dtype=np.int16)
            out.append((k, 0, im, np.ones(im.shape[:2], bool)))
            continue
        if name not in sets:
            tmp = ROOT / "work" / "tmp" / f"{name.replace('/', '_')}.{os.getpid()}.pal"
            a, m, *_ = repack.EMBEDDED["NCLR"]
            tmp.write_bytes(bytes(arm9[a:a + m]) if name == gfx.ARM9 else files[f"gra/{name}.NCLR"])
            sets[name] = gfx.load(files, arm9, name), g.palette(tmp)[0]
            tmp.unlink()
        s, pal = sets[name]
        for c in cells:
            im, mask = np.array(gfx.colour(s, c, pal), dtype=np.int16), np.array(s.draw(c)) > 0
            x0, y0, w, h = s.box(c)
            if cls == "banner":  # the words: the band reaches behind the buttons
                box = 64, 16, 196, 48
            elif cls == "keys":  # the key's own tile in the keyboard window: 189 Case, 191 Delete
                o = next(o for o in s.objs[c] if o[5] == {"Case": 189, "Delete": 191}[text])
                box = o[1] - x0, o[2] - y0, o[1] - x0 + 32, o[2] - y0 + 14
            else:
                box = 0, 0, w, h
            out.append((k, c, im[box[1]:box[3], box[0]:box[2]], mask[box[1]:box[3], box[0]:box[2]]))
    return out


def find(shot, im, mask):
    """-> (x, y) of the picture in the shot, or None"""
    h, w = mask.shape
    H, W = shot.shape[:2]
    ys, xs = np.nonzero(mask)
    if h > H or w > W or not len(ys):
        return None
    lum = im[ys, xs].sum(1)
    order = np.argsort(np.abs(lum - np.median(lum)))[::-1]  # the unusual pixels first
    pick = order[np.linspace(0, len(order) - 1, 24).astype(int)]
    at = None
    for y, x in zip(ys[pick], xs[pick]):
        if at is None:
            at = np.argwhere(np.abs(shot[y:H - h + y + 1, x:W - w + x + 1] - im[y, x]).max(2) <= NEAR)
        else:
            at = at[np.abs(shot[at[:, 0] + y, at[:, 1] + x] - im[y, x]).max(1) <= NEAR]
        if not len(at):
            return None
    for y, x in at[:20]:
        near = np.abs(shot[y:y + h, x:x + w] - im).max(2)[mask] <= NEAR
        if near.mean() > 0.995:  # "turn.." and "turn." differ in 1 pixel of 100
            return int(x), int(y)
    return None


def scan(job):
    rom, paths = job
    out = {}
    for p in paths:
        shot = np.array(Image.open(p).convert("RGB"), dtype=np.int16)
        for n, (_k, _c, im, mask) in enumerate(templates(rom)):
            if n not in out and (at := find(shot, im, mask)):
                out[n] = str(p), at
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default=str(ROOT / "build" / "tactical_guild_en.nds"))
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    shots = {}
    for d in sorted(RUNS.iterdir()):
        if not d.name.startswith(("msg", "all_", "fight", "text")):
            for p in d.glob("*.png"):
                shots.setdefault(hashlib.md5(p.read_bytes()).hexdigest(), p)
    shots = list(shots.values())
    found = {}
    with ProcessPoolExecutor(8) as ex:
        for part in ex.map(scan, [(a.rom, shots[i::32]) for i in range(32)]):
            for n, v in part.items():
                found.setdefault(n, v)
    waived = {}
    if WAIVED.exists():
        for line in WAIVED.read_text(encoding="utf-8").splitlines():
            if line and line[0] != "#":
                name, cells, reason = line.split("\t")
                waived[name, cells] = reason
    rows, tiles, bad, part = gfx.rows(), [], 0, []
    ts = templates(a.rom)
    for k, (name, cells, _cls, text) in enumerate(rows):
        hits = [(ts[n], found[n]) for n in range(len(ts)) if ts[n][0] == k and n in found]
        key = name, ",".join(map(str, cells)) or "-"
        missing = [ts[n][1] for n in range(len(ts)) if ts[n][0] == k and n not in found]
        for (_k, c, im, _m), (p, (x, y)) in hits:
            pad = 50 if text == "Tactical Guild" else 2  # only the middle of the logo is compared: show all of it
            crop = Image.open(p).convert("RGB").crop((x - pad, y - 2, x + im.shape[1] + pad, y + im.shape[0] + 2))
            tiles.append((f"{text} {c}", crop.resize((crop.width * 3, crop.height * 3), 0)))
            if a.all:
                print(f"ok    {name} {c} {text!r}: {Path(p).relative_to(RUNS)} at {x},{y}")
        if not hits:
            bad += key not in waived
            print(f"{'waived' if key in waived else 'MISS'}  {name} {key[1]} {text!r} {waived.get(key, '')}")
        elif missing:
            part.append(f"{name} {missing} {text!r}")
    if part:
        print("seen, but not in every form:", "; ".join(part))
    x = y = high = 0
    sheet = Image.new("RGB", (1500, 6000), (60, 0, 60))
    draw = ImageDraw.Draw(sheet)
    for label, im in tiles:
        if x + max(im.width, 90) > 1500:
            x, y, high = 0, y + high + 6, 0
        draw.text((x + 2, y), label, fill="white")
        sheet.paste(im, (x, y + 14))
        x, high = x + max(im.width, 90) + 8, max(high, im.height + 14)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.crop((0, 0, 1500, min(6000, y + high))).save(OUT)
    print(f"{len(rows)} labels, {len(shots)} pictures, {bad} never on screen -> {OUT}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
