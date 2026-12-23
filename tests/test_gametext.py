"""Phase 4: script/ holds all text of the dump and gives its bytes back. Skipped without the ROM."""
import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gametext as gt  # noqa: E402

needs_rom = pytest.mark.skipif(not gt.repack.ROM.exists(), reason="no ROM in rom/")


@pytest.fixture(scope="module")
def dump():
    return gt.Game.load()


@pytest.fixture
def game(dump):
    return copy.deepcopy(dump)


def test_codec_roundtrips_any_bytes():
    for raw in (b"A[n]\x82\xa0", b"\x82", b"\x81\x20", b"\xff\x00\x87\x90\x81\xe0", b"\xb1\x8a\xbf", bytes(range(256))):
        assert gt.encode(gt.decode(raw)) == raw
    assert gt.decode("ある[n]".encode("cp932")) == "ある[5B]n]"
    assert gt.join_lines([b"", b"a", b""]) == "[n]a[n]"


@needs_rom
def test_check(capsys):
    assert gt.check() == 0, capsys.readouterr().out


@needs_rom
def test_wrong_name_plates_are_corrected_and_no_others(dump, game):
    gt.insert_english(game, {})
    seen = []
    for g in (copy.deepcopy(dump), game):
        plates, g.plates = {}, {}
        gt.walk_scenario(g, lambda i, _l, facts, out=plates: out.update({i: facts.get("speaker")}))
        seen.append(plates)
    before, after = seen
    assert {i: v for i, v in after.items() if v != before[i]} == gt.plates()


@needs_rom
def test_the_scan_sees_strings_the_extractor_would_miss(game):
    """Empty everything but one string of each kind: the scan must report every one of them, in its own place."""
    keep = {"scn004:1:6": "scenario/scenario004.dat", "item:5:name": "data/item/itemdata.dat",
            "stage000:name": "data/stage/stage000.dat", "pos003:name": "data/pos/", "help:0": "data/help_message.dat",
            "arm9:020B1848": "arm9", "arm9:020A0220": "arm9", "arm9:020BAAAC": "arm9", "arm9:020C7250": "arm9",
            "banner:3": "banner"}
    jp = {e["id"]: e["jp"] for d in gt.extract(game).values() for e in gt.entries(d)}
    keys = [dict(addr=t["addr"], blank="", rows=["|" * 9] * 44) for t in gt.read_keys(game.arm9)]
    gt.insert(game, dict.fromkeys(set(jp) - set(keep), ""), keys)
    left = gt.leftovers(game)
    for ident, where in keep.items():
        text = jp[ident].split("[n]")[0]
        assert any(n.startswith(where) and s in text and len(s) > 1 for n, _o, s in left), ident
    assert all(n.startswith(tuple(keep.values())) for n, _o, _s in left)  # and nothing anywhere else


@needs_rom
def test_english_goes_in_and_comes_back(dump, game):
    new = {"scn004:1:6": "A continent of cliffs,[n]a natural fortress.", "stage001:unit0": "Longer Name Than Before",
           "item:5:desc": "Heals", "confirm:21": "Buy this?", "arm9:020A0220": "Lia", "banner:1": "Tactical Guild",
           "arm9:020BAAAC": "Tac Guild"}
    ids = {e["id"] for d in gt.extract(copy.deepcopy(dump)).values() for e in gt.entries(d)}
    new = {k: v for k, v in new.items() if k in ids}
    assert len(new) >= 6
    gt.insert(game, new)
    game.pointed = dump.pointed
    got = {e["id"]: e["jp"] for d in gt.extract(game).values() for e in gt.entries(d)}
    assert {k: got[k] for k in new} == new
    assert set(got) == ids
    game.groups = {n: gt.line_groups(d) for n, d in game.files.items() if n in gt.tables.LINES}
    assert len(game.files["data/confirm_message.dat"].split(b"\r\n")) == len(
        dump.files["data/confirm_message.dat"].split(b"\r\n"))


@needs_rom
@pytest.mark.parametrize("texts", [{"scn004:1:6": "x" * 35}, {"scn004:1:6": "a[n]b[n]c[n]d"}, {"item:5:name": "x" * 17},
                                   {"help:0": "two[n]lines"}, {"arm9:0209E7EC": "x" * 16}, {"arm9:020B1848": "x" * 16},
                                   {"scn999:0:0": "nowhere"}, {"help:0": "café"}])
def test_bad_text_is_refused(game, texts):
    with pytest.raises(gt.TextError):
        gt.insert(game, texts)


def test_messages_that_close_by_themselves_can_be_read():
    assert gt.reading_time("Die!", 50) == 50  # never less than the original
    text = "Hit it, and it starts glowin' blue.[n]Then blue turns to purple, and purple[n]to red."
    n = len(text.replace("[n]", " "))
    assert gt.reading_time(text, 60) + n // 2 == 3 * n  # typed out at two letters a frame, then up to 20 letters a second
    assert gt.reading_time("     Planner[n]          Toshiya Oshima", 60) == gt.reading_time("Planner Toshiya Oshima", 60)


@needs_rom
def test_dump_keeps_english(tmp_path, monkeypatch):
    monkeypatch.setattr(gt, "SCRIPT", tmp_path)
    gt.dump()
    p = tmp_path / "tables" / "help.json"
    first = p.read_bytes()
    doc = json.loads(first)
    doc["entries"][0].update(en="Save your game.", note="hand made")
    p.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    gt.dump()
    e = json.loads(p.read_text(encoding="utf-8"))["entries"][0]
    assert (e["en"], e["note"], e["jp"]) == ("Save your game.", "hand made", "セーブを行います。")
    doc["entries"][0]["jp"] = "別の文"
    p.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(SystemExit):
        gt.dump()
