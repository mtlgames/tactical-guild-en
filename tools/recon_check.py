"""Phase 1 check: the recon notes exist and the claims in them that a program can test still hold.

usage: python -X utf8 tools/recon_check.py

Unpacks the ROM if needed, roundtrips every scenario file, checks every data table, then checks docs/re: each topic of
the done-when is there, and every row of the graphics-text survey names a real file with that many cells."""
import re
import subprocess
import sys
from pathlib import Path

from nitro_gfx import cells

ROOT = Path(__file__).resolve().parents[1]
RE = ROOT / "docs" / "re"
FS = ROOT / "work" / "unpacked" / "fs"
TOPICS = {"text.md": ("## Encoding", "## Where the text is", "## Font", "## Free space"),
          "scenario.md": ("## Layout", "## Commands with text"),
          "data-tables.md": ("## Fixed records", "## Line files"),
          "arm9-strings.md": ("## With pointers", "## Inline arrays"),
          "graphics.md": ("## Survey", "## Already English", "## No text at all")}
UI_SETS = {"gra/common.NCER", "gra/SubCommon_Title.NCER", "gra/SubCommon_Battle.NCER", "gra/SubCommon_World.NCER",
           "gra/SubCommon_Shop.NCER", "gra/BattleSprite.NCER"}


def survey():
    """-> [(file, [cell numbers], japanese, english, status)]"""
    out = []
    for line in (RE / "graphics.md").read_text(encoding="utf-8").splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(c) == 6 and c[0] not in ("File", "---"):
            out.append((c[0], [int(n) for n in re.findall(r"\d+", c[1])], c[3], c[4], c[5]))
    return out


def main():
    bad = []
    if not (ROOT / "work/unpacked/arm9.bin").exists():
        if subprocess.call([sys.executable, "-X", "utf8", "tools/unpack.py"], cwd=ROOT):
            return 1
    for tool in ("scenario.py", "tables.py"):
        if subprocess.call([sys.executable, "-X", "utf8", f"tools/{tool}"], cwd=ROOT):
            bad.append(f"{tool} failed")
    index = (RE / "README.md").read_text(encoding="utf-8")
    for name, heads in TOPICS.items():
        f = RE / name
        body = f.read_text(encoding="utf-8") if f.exists() else ""
        bad += [f"{name}: no section '{h}'" for h in heads if h not in body]
        if name not in index:
            bad.append(f"README.md does not list {name}")
    rows, seen = survey(), set()
    for file, nums, jp, en, status in rows:
        if file.startswith("ARM9"):
            continue
        p = FS / file
        if not p.exists():
            bad.append(f"survey: no file {file}")
        elif p.suffix == ".NCER":
            drawn = {i for i, objs in enumerate(cells(p)[0]) if objs}
            bad += [f"survey: {file} has no drawn cell {n}" for n in nums if n not in drawn]
            dup = [n for n in nums if (file, n) in seen]
            bad += [f"survey: {file} cell {n} listed twice" for n in dup]
            seen |= {(file, n) for n in nums}
            if not nums:
                bad.append(f"survey: {file} row without cells")
        if not (jp and en and status):
            bad.append(f"survey: empty column in {file} {nums}")
    bad += [f"survey: no row for {s}" for s in sorted(UI_SETS - {r[0] for r in rows})]
    print("\n".join(bad) or f"recon ok: {len(rows)} survey rows, {len(seen)} cells")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
