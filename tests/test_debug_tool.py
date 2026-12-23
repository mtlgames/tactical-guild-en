"""Phase 2 debug tool, the parts that need no emulator. The whole check: tools/debug_check.py."""
import re
import struct
import sys
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "debug")]
import save  # noqa: E402

DEFS = (ROOT / "tools/debug/scene_defs.lua").read_text(encoding="utf8")
SCENES = [x.split("\t")[0] for x in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf8").splitlines()
          if x and x[0] != "#"]
STAGES = ROOT / "work/unpacked/fs/data/stage"


@pytest.fixture
def blank(tmp_path):
    d = bytearray(save.SIZE + 122)
    s = save.Slot(d, 1)
    s.put(save.USED, 1, 1)
    s.put(save.SLOT_SUM, 4, s.sum())
    p = tmp_path / "in.dsv"
    p.write_bytes(d)
    return p


def test_edit_fixes_sum_and_touches_one_slot(blank, tmp_path):
    changes = {"chapter": "9", "money": "123456", "item4": "31", "item5": "7", "name2": "Rosetta", "level2": "50",
               "quest9": "1"}
    save.edit(blank, tmp_path / "out.dsv", changes, slot=1)
    d = save.load(tmp_path / "out.dsv")
    s = save.Slot(d, 1)
    assert s.valid()
    assert [str(s.field(k)) for k in changes] == list(changes.values())
    assert s.field("item3") == 0
    a = 0x20 + 0x689
    assert zlib.crc32(d[a:a + 0x685]) == struct.unpack_from("<I", d, a + 0x685)[0]
    assert len(d) == save.SIZE + 122 and not any(d[:a]) and not any(d[a + 0x689:])


def test_edit_refuses_bad_input(blank, tmp_path):
    for slot, change in ((0, {"money": "1"}), (1, {"item0": "32"}), (1, {"nonsense": "1"}), (1, {"name0": "x" * 12})):
        with pytest.raises(SystemExit):
            save.edit(blank, tmp_path / "bad.dsv", change, slot=slot)
    assert not (tmp_path / "bad.dsv").exists()


def test_scene_list_covers_every_named_scene():
    named = re.findall(r"^  (\w+) = (?:title|town|fight|\{ scene)", DEFS, re.M)
    assert len(named) > 40 and not set(named) - set(SCENES)
    assert len(SCENES) == len(set(SCENES))
    assert {f"stg{n:02d}" for n in range(94)} | {f"after{n:02d}" for n in range(71) if n != 42} <= set(SCENES)


@pytest.mark.skipif(not STAGES.is_dir(), reason="ROM not unpacked")
def test_start_scenarios_match_stage_files():
    nums = [int(x) for x in re.findall(r"\d+", re.search(r"START = \{(.*?)\}", DEFS, re.S)[1])][1:]
    want = [struct.unpack_from("<H", (STAGES / f"stage{n:03d}.dat").read_bytes(), 0x11)[0] for n in range(94)]
    assert nums == want[:30]
    assert want[30:71] == [138 + 4 * n for n in range(41)]
    assert want[71:80] == list(range(301, 310)) and want[80:] == list(range(311, 325))
