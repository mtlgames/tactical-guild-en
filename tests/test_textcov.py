"""The human QA text converter (tools/debug/textcov.py), without a ROM."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "debug")]
import engine  # noqa: E402
import textcov  # noqa: E402

NAMES = textcov.Names({"scn001:0:1": "Wait here.[n]I'll go.", "scn002:0:1": "Wait here.[n]I'll go.", "scn003:0:1": "Potion",
                       "item:1:name": "Potion", "item:1:desc": "Heals a unit.[n]Use it once.", "arm9:1": "Reach[t37]%s",
                       "arm9:2": "%s"})


def raw(text):
    return engine.encode(text)


def test_message_of_the_running_scenario():
    box = raw("Wait here.") + b"\n" + raw("I'll go.")
    assert NAMES.ids("BOX", 2, box) == ["scn002:0:1"]
    assert NAMES.ids("BOX", 9, box) == ["scn001:0:1", "scn002:0:1"]


def test_tables_before_other_scenarios():
    assert NAMES.ids("DRAW", 9, raw("Potion")) == ["item:1:name"]


def test_one_line_and_field():
    assert NAMES.ids("DRAW", 1, raw("Use it once.")) == ["item:1:desc"]
    assert NAMES.ids("DRAW", 1, raw("Reach[t37]") + b"1-2") == ["arm9:1"]
    assert NAMES.ids("DRAW", 1, raw("Nobody wrote this")) == []


def test_events():
    assert textcov.events("DRAW 3 414243\nAT 5 x\nBOX -1 410A42 f12\n") == [("DRAW", 3, b"ABC"), ("BOX", -1, b"A\nB")]
