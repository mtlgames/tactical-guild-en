"""tools/gfx.py: the labels go into their own tiles and nothing else changes."""
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import gfx  # noqa: E402
import repack  # noqa: E402


@pytest.fixture(scope="module")
def drawn():
    files, arm9 = gfx.dump()
    before = dict(files), bytes(arm9)
    gfx.apply(files, arm9)
    return before, (files, arm9)


def test_only_the_named_files_change(drawn):
    (old, old9), (new, new9) = drawn
    sets = {r[0] for r in gfx.rows()} - {gfx.ARM9}
    changed = {n.rsplit(".", 1)[0].removeprefix("gra/") for n in old if old[n] != new[n]}
    assert changed == sets
    assert all(len(old[n]) == len(new[n]) for n in old)
    a, size, *_ = repack.EMBEDDED["NCGR"]
    assert old9[:a] == new9[:a] and old9[a + size:] == new9[a + size:] and old9 != new9


def test_other_cells_look_the_same(drawn):
    (old, old9), (new, new9) = drawn
    for name in sorted({r[0] for r in gfx.rows()} - {"bg/TitleLogo"}):
        mine = {c for n, cells, _k, _t in gfx.rows() for c in cells if n == name}
        a, b = gfx.load(old, old9, name), gfx.load(new, new9, name)
        same = [a.draw(c).tobytes() == b.draw(c).tobytes() for c in range(len(a.objs)) if a.objs[c] and c not in mine]
        assert all(same), name
        assert not any(a.draw(c).tobytes() == b.draw(c).tobytes() for c in mine), name


def test_text_that_is_too_wide_is_refused(drawn):
    (old, old9), _new = drawn
    s = gfx.load(old, old9, "SubCommon_Battle")
    with pytest.raises(gfx.GfxError):
        gfx.plates(s, [([21, 22], "Counterattack")], (2, 3, 38, 21))
