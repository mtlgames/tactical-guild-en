"""Phase 3: a build with no edits equals the dump, and the writers survive content that changes size.
Skipped without the ROM."""
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import nftr_info  # noqa: E402
import ndsrom  # noqa: E402
import repack  # noqa: E402
import scenario  # noqa: E402
import tables  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.exists(), reason="no ROM in rom/")


@pytest.fixture(scope="module")
def rom():
    return ndspy.rom.NintendoDSRom.fromFile(build.ROM)


def test_identity(tmp_path):
    out = build.build(tmp_path / "id.nds", identity=True)
    assert out.read_bytes() == build.ROM.read_bytes()


def test_every_text_file_has_a_codec(rom):
    """A .dat file outside the codecs must hold no Japanese, or the build could never translate it."""
    for name, fid in repack.walk(rom.filenames):
        if name.endswith(".dat") and not repack.codec(name):
            assert not tables.stray(rom.files[fid], []), name


def test_grown_file_leaves_the_others_alone():
    orig = build.ROM.read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    before = list(rom.files)
    fid = rom.filenames.idOf("scenario/scenario004.dat")
    blocks = scenario.decode(rom.files[fid])
    msg = next(c for c in blocks[0][3] + blocks[1][3] if c[1] == scenario.MSG)
    blocks[0][3].extend([msg] * 50)
    rom.files[fid] = scenario.encode(blocks)
    data = ndsrom.save(rom, orig)
    again = ndspy.rom.NintendoDSRom(data)
    assert len(data) == len(orig)
    assert len(scenario.decode(again.files[fid])[0][3]) == len(blocks[0][3])
    assert again.arm9 == rom.arm9
    assert [i for i, (a, b) in enumerate(zip(before, again.files)) if a != b] == [fid]


def test_stage_names_can_change_length(rom):
    name = "data/stage/stage001.dat"
    d = rom.files[rom.filenames.idOf(name)]
    pieces = tables.split(name, d)
    units = [p for p in pieces if p[0] == "pstr"]
    assert units
    for p in units:
        p[2] = b"Longer Name Here"
    new = tables.join(pieces)
    got = [new[o:o + n] for _r, f, o, n in tables.fields(name, new) if f != "name"]
    assert got == [b"Longer Name Here"] * len(units)


def test_grown_font_parses(rom):
    code = repack.arm9_unpack(rom)
    at, size, parse, make = repack.EMBEDDED["font"]
    f = parse(bytes(code[at:at + size]))
    first, last, ws = f["widths"][-1]
    n = len(f["glyphs"])
    f["glyphs"].append(b"\xff" * f["cell"][2])
    f["widths"][-1] = (first, last + 1, ws + [(0, 5, 6)])
    a, z, t, v = f["maps"][-1]
    assert t == 2
    f["maps"][-1] = (a, z, t, v + [(0xF040, n)])
    new = make(f)
    g = nftr_info.parse(new, 0)
    assert g["map"][0xF040] == n
    assert g["cwdh"][-1][2][-1] == (0, 5, 6)
    assert make(parse(new)) == new


def test_cells_can_grow(rom):
    d = rom.files[rom.filenames.idOf("gra/common.NCER")]
    v = repack.gfx_parse(d)
    cells = v[3][0][1]["cells"]
    count = [len(c[2]) for c in cells]
    cells[1][2].append(cells[1][2][0])
    count[1] += 1
    again = repack.gfx_parse(repack.gfx_build(v))
    assert [len(c[2]) for c in again[3][0][1]["cells"]] == count
    assert again[3][0][1]["cells"] == cells
