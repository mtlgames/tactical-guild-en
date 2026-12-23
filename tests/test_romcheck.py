"""tools/romcheck.py: a good build passes, and every kind of damage it is there for is reported by the right part."""
import struct
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import engine  # noqa: E402
import gametext as gt  # noqa: E402
import repack  # noqa: E402
import romcheck  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.exists() or not engine.ARMIPS.exists(), reason="needs rom/ and tools/armips")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = build.build(tmp_path_factory.mktemp("rom") / "en.nds")
    return gt.Game.load(), ndspy.rom.NintendoDSRom.fromFile(out), romcheck.hooks(), out


def test_a_good_build_passes(built, capsys):
    assert romcheck.check(built[3])
    assert "rom check ok" in capsys.readouterr().out


def test_a_changed_byte_of_a_table_is_found(built):
    """A number beside the texts: every text still reads right, only putting the Japanese back shows it."""
    orig, rom, hook, _ = built
    g = romcheck.reopened(orig, rom)
    name = "data/item/itemdata.dat"
    pieces = romcheck.tables.split(name, g.files[name])
    raw = next(p for p in pieces if p[0] == "raw" and p[2])
    raw[2] = bytes([raw[2][0] ^ 1]) + raw[2][1:]
    g.files[name] = romcheck.tables.join(pieces)
    assert not romcheck.texts(orig, g)[0]
    assert romcheck.rest(orig, g, hook)[0] == [f"{name}: something besides its texts changed"]


def test_a_wrong_text_and_a_stray_write_are_found(built):
    orig, rom, hook, _ = built
    g = romcheck.reopened(orig, rom)
    at = 0x020B1848 - romcheck.BASE
    assert g.arm9[at] == 1  # a pool token
    g.arm9[at + 2] ^= 1  # another number: another text
    g.arm9[0x40000] ^= 1  # code
    assert any("arm9:020B1848" in x for x in romcheck.texts(orig, g)[0])
    assert [x[:13] for x in romcheck.rest(orig, g, hook)[0]] == ["ARM9 02040000"]


def test_a_foreign_file_is_found(built):
    orig, _rom, _hook, out = built
    rom = ndspy.rom.NintendoDSRom.fromFile(out)
    name, fid = next((n, i) for n, i in repack.walk(rom.filenames) if n.endswith(".sdat"))
    rom.files[fid] = rom.files[fid][:-1] + b"\x55"
    old = build.ROM.read_bytes()
    bad, _ = romcheck.container(old, out.read_bytes(), ndspy.rom.NintendoDSRom(old), rom)
    assert bad == [f"{name} changed, and no source file says so"]


def test_a_branch_into_a_hook_is_found(built):
    orig, rom, hook, _ = built
    new = romcheck.reopened(orig, rom).arm9
    lo, _hi = next((a, b) for a, b in hook if b - a >= 8)
    code = bytearray(orig.arm9)
    assert not romcheck.into(code, new, hook)
    at = 0x40000
    struct.pack_into("<I", code, at, 0xEA000000 | (lo + 4 - at - 8 >> 2) & 0xFFFFFF)
    assert romcheck.into(code, new, hook) == [(romcheck.BASE + at, "branch", romcheck.BASE + lo + 4)]


def test_japanese_left_in_a_build_is_found(built):
    orig, rom, _hook, _ = built
    g = romcheck.reopened(orig, rom)
    assert not romcheck.leftovers(g)
    name = "scenario/scenario004.dat"
    g.files[name] = orig.files[name]
    assert {x[0] for x in romcheck.leftovers(g)} == {name}
