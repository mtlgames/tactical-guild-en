"""Phase 5: the English engine (tools/engine.py, asm/engine.asm), a whole build with long texts, the width gate."""
import re
import sys
from pathlib import Path

import ndspy.codeCompression
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import boxes_tsv  # noqa: E402
import engine  # noqa: E402
import gametext as gt  # noqa: E402
import markers  # noqa: E402

needs_rom = pytest.mark.skipif(not gt.repack.ROM.exists(), reason="no ROM in rom/")
needs_armips = pytest.mark.skipif(not engine.ARMIPS.exists(), reason="no tools/armips (fetch_emu.py armips)")
ASCII = "".join(map(chr, range(0x21, 0x7F)))


@needs_rom
def test_every_ascii_character_has_a_glyph():
    missing = [c for c in ASCII + " —é“”‘’…" if c not in "^`" and not engine.text_width(c)]
    assert not missing
    assert engine.text_width("a  b") == engine.text_width("a") + engine.text_width("b") + 2 * engine.text_width(" ")
    assert len({engine.text_width(d) for d in "0123456789"}) == 1  # numbers line up in columns
    minus = engine.advances()[ord("-")]  # what printf writes: " 5" and "-5" end in the same column
    assert minus == engine.advances()[ord(" ")] == engine.text_width("5") and engine.text_width("-") == 4
    assert engine.encode("＇") == "’".encode("cp932")  # the keyboard's key keeps its column
    for c in "ö^`":  # the last two gave their codes to — and é
        with pytest.raises((engine.EngineError, UnicodeEncodeError)):
            engine.encode(c)


@needs_rom
def test_a_column_starts_at_its_pixel():
    for text in ("Power", "Cost", "Effect"):
        for column in (37, 38, 39):
            head = engine.encode(f"{text}[t{column}]")
            assert head.startswith(engine.encode(text)) and engine.width(head) == column
    assert engine.encode("Power[t37]%d").endswith(b"%d")
    for bad in ("Power[t5]1", "%d[t37]1"):  # already past it; a field of unknown width before it
        with pytest.raises(engine.EngineError):
            engine.encode(bad)


def test_fields_must_be_the_ones_the_game_fills():
    ident = next(i for i, g, jp, _e in boxes_tsv.rows() if g == "msg" and jp.count("%s") == 1)
    ok = [x for x in ("Hi, %s!", "Hi!", "100%% sure") if any(ident in b for b in boxes_tsv.lint({ident: x}))]
    bad = [x for x in ("%s and %s", "%d", "100% sure") if not any(ident in b for b in boxes_tsv.lint({ident: x}))]
    assert not ok and not bad


def test_pool_moves_only_what_is_too_long():
    pool = engine.Pool()
    assert pool.fit(b"short", 5) == b"short" and not pool.ids
    assert len(pool.fit(b"a long text", 3)) == 3
    out = pool.fit(b"Defeat %s before turn %2d", 12, fmt=True)
    assert len(out) <= 12 and re.findall(rb"%\w+", out) == [b"%s", b"%2d"]
    assert b"%" not in b"".join(engine.Pool().fit(b"100%% sure about it", 3, fmt=True).split(b"\1"))
    with pytest.raises(engine.EngineError):
        pool.fit(b"long text", 2)
    n = len(pool.ids)
    assert pool.fit(b"a long text", 3) == pool.fit(b"a long text", 4) and len(pool.ids) == n  # one copy of each


@needs_rom
@needs_armips
def test_long_texts_come_back_out_of_a_build():
    """Text of every storage form, longer than its field, reads back from the patched files and ARM9."""
    texts = {"scn004:1:6": "A continent of cliffs, a natural fortress that never fell",
             "item:5:name": "Extraordinarily long item name", "confirm:21": "Would you really like to buy this one?",
             "arm9:0209E7EC": "Every enemy within range of it", "arm9:020B1848": "Waiting for the other player..."}
    g = gt.Game.load()
    pool = gt.insert_english(g, texts)
    assert len(pool.ids) >= 3
    code = engine.patch(g.arm9, pool)
    raw = {t: engine.encode(t) for t in texts.values()}
    assert raw[texts["scn004:1:6"]] + b"\0" in g.files["scenario/scenario004.dat"]
    for name, text in (("data/item/itemdata.dat", texts["item:5:name"]),
                       ("data/confirm_message.dat", texts["confirm:21"])):
        assert raw[text] in engine.expand(code, g.files[name]), name
    for a in (0x0209E7EC, 0x020B1848):
        field = bytes(code[a - engine.BASE:a - engine.BASE + 32]).split(b"\0")[0]
        assert engine.expand(code, field) == raw[texts[f"arm9:{a:08X}"]]
    assert ndspy.codeCompression.decompress(engine.pack(code)) == code


@needs_rom
def test_width_gate_catches_what_does_not_fit():
    boxes = {b["group"]: b for b in boxes_tsv.load()}
    groups = {}
    for ident, group, _jp, _en in boxes_tsv.rows():
        groups.setdefault(group, ident)
    assert set(groups) == set(boxes)  # every text group has a box, no box without texts
    wide = {i: "W" * 60 for g, i in groups.items() if g not in ("banner", "download")}
    assert len(boxes_tsv.lint(wide)) >= len(wide)
    assert not [x for x in boxes_tsv.lint({i: "Hi" for i in wide}) if x.split(":")[0] in wide]


@needs_rom
def test_the_gate_counts_the_widest_terrain_name():
    names = [en for _i, g, _j, en in boxes_tsv.rows() if g == "chip_name"]
    assert max(engine.text_width(x) for x in names) <= boxes_tsv.FIELD_PX["得意地形"]


@needs_rom
def test_what_the_message_box_types_has_no_tokens():
    g = gt.Game.load()
    dead = "So this is how my story ends.[n]I never thought it would be[n]you who beat me."
    pool = gt.insert_english(g, {"dead:64": dead, "scn004:1:6": "A continent of cliffs, a natural fortress"})
    assert not [x for x in pool.texts if b"story" in x or b"cliffs" in x]
    lines = g.files["data/dead_message.dat"].split(b"\r\n")
    assert lines[64:68] == [engine.encode(x) for x in dead.split("[n]")] + [b""] and len(lines) >= 112
    with pytest.raises(gt.TextError):
        gt.insert_english(gt.Game.load(), {"dead:64": "x" * 64})


@needs_rom
def test_names_keep_their_numbers_and_typed_ones_stay_out_of_the_pool():
    a = gt.insert_english(gt.Game.load(), {"unit:93:name": "A rather long unit name"})
    b = gt.insert_english(gt.Game.load(), {"unit:93:name": "A rather long unit name", "unit:61:name": "Another long unit name",
                                           "item:5:name": "Extraordinarily long item name"})
    assert a.token(b"A rather long unit name".replace(b" ", b"\xa0")) == b.token(b"A rather long unit name".replace(b" ", b"\xa0"))
    typed = [i for i, g, _j, _e in boxes_tsv.rows() if g == "typed_name"]
    assert "unit:1:name" in typed and len(typed) > 100
    for name in ("Maximiliana", "Zoë", "A|B"):  # eleven letters, no such key
        assert boxes_tsv.lint({"unit:1:name": name})
    assert not [x for x in boxes_tsv.lint({"unit:1:name": "Maximilian"}) if x.startswith("unit:1:")]


@needs_rom
def test_markers_are_unique_and_keep_the_fields():
    texts = markers.markers()
    jp = {i: j for i, _g, j, _e in boxes_tsv.rows()}
    heads = [re.match(r"[0-9A-Za-z.]+", texts[i])[0] for i in jp]
    assert len(heads) == len(set(heads))
    assert not boxes_tsv.lint(texts)  # and every one fits its box
    for i, t in texts.items():
        if i.startswith("arm9:020B") and i in jp:
            assert re.findall(r"%\d*[sd]", t) == re.findall(r"%\d*[sd]", jp[i]), i
