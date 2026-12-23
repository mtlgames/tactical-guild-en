"""centred.py: is what the game centres really centred on the screen? Measured with the skill's inkbox.py on the tour's
pictures (tools/tour.py run), because a few pixels don't show on a sheet.

    python -X utf8 tools/centred.py [--rom en|jp]     # jp: the original's margins, to compare

Answers to a question in the message box are left-aligned (x 26), so only windows, headings and plates are here."""
import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

ASK = (28, 248, 200, 14)  # a question over yes and no
# scene or path, picture, how far the margins may differ, the insides of the boxes (x, y, w, h; the lower screen starts at y 192)
BOXES = [
    ("weapon_buy_confirm", "final", 2, [ASK]), ("guild_accept", "final", 2, [ASK]), ("map_to_title", "final", 2, [ASK]),
    ("battle_wait", "final", 2, [ASK]), ("battle_end_turn", "final", 2, [ASK]), ("battle_suspend", "final", 2, [ASK]),
    ("map_settings", "final", 2, [(82, y, 92, 14) for y in (254, 271, 287)]),  # past the hand
    ("card_error", "final", 2, [(0, y, 256, 14) for y in (196, 213, 230, 247, 264, 281)]),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default="en")
    a = ap.parse_args()
    bad = boxes = 0
    for name, shot, tol, rects in BOXES:
        p = ROOT / "work" / "qa" / f"run_{a.rom}" / name / f"{shot}.png"
        if not p.exists():
            print(f"{name}: no picture, run tools/tour.py run {name}")
            bad += 1
            continue
        r = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/inkbox.py", str(p),
                            *(",".join(map(str, x)) for x in rects), "--tol", str(tol), "--diff", "90"],
                           capture_output=True, text=True, encoding="utf-8")
        boxes += len(rects)
        if r.returncode or a.rom != "en":
            bad += r.returncode != 0
            print(f"{name}: " + re.sub(r"\s*\n\s*", " | ", (r.stdout + r.stderr).strip())[:900])
    print(f"centred: {boxes} boxes, {bad} pictures off")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
