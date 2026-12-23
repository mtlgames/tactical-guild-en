"""wrap.py: English as the boxes of the game take it. Translators write sentences; the line breaks are made here.

shape(entry, en) -> en for script/: in the boxes of WRAP the text is broken at the box's pixel width (docs/boxes.tsv) and
"\\n" (backslash, n) in the input is a break that must stay; "[n]" is an old break and may move. In other boxes "\\n" just
becomes "[n]". Narration that the Japanese sets lower or in the middle of the box is set the same way."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import boxes_tsv  # noqa: E402

BREAK = "[n]"
HARD = "\\n"
WRAP = {"msg", "shout", "dead", "confirm", "help", "help_wide", "next", "weapon_desc", "protector_desc", "job_desc",
        "item_desc", "skill_desc", "object_desc", "pos_desc", "quest_desc", "card_error", "error_text"}
STUB = 0.3  # a last line shorter than this part of the box gets words from the line above
BOXES = {b["group"]: b for b in boxes_tsv.load()}


def most_lines(entry):
    """Lines the box shows and the code fetches."""
    return min(BOXES[entry["box"]]["lines"], entry.get("rows") or 99)


def width(line, entry):
    try:
        return boxes_tsv.line_width(line, boxes_tsv.field_px(entry["box"], entry["jp"]))
    except ValueError:  # a character without a glyph: the check names it
        return 0


def greedy(words, limit, entry):
    lines, cur = [], ""
    for w in words:
        new = f"{cur} {w}" if cur else w
        if cur and (width(new, entry) > limit or new.count("%s") > 1 and entry["box"] in boxes_tsv.FORMATTED):
            lines.append(cur)
            new = w
        cur = new
    return lines + [cur] if cur else lines


def paragraph(text, entry):
    """Greedy, then the narrowest width with as many lines when the last one is a stub."""
    limit, words = BOXES[entry["box"]]["px"], text.split()
    lines = greedy(words, limit, entry)
    if len(lines) > 1 and width(lines[-1], entry) < STUB * limit:
        for narrow in range(limit - 4, limit // 2, -4):
            new = greedy(words, narrow, entry)
            if len(new) > len(lines) or any(width(x, entry) > narrow for x in new):
                break
            lines = new
            if width(lines[-1], entry) >= STUB * limit:
                break
    return lines


def shape(entry, en):
    box, jp = entry.get("box"), entry["jp"]
    if box not in WRAP:
        return en.replace(HARD, BREAK)
    lines = []
    for part in en.replace(BREAK, " ").split(HARD):
        lines += paragraph(part, entry) or [""]
    while lines and not lines[0]:
        lines.pop(0)
    if box in ("msg", "shout") and not entry.get("speaker"):
        if jp.replace(BREAK, "").startswith("　　") or entry["id"].startswith("scn133:"):  # title or credits: centred
            px = BOXES[box]["px"]
            lines = [" " * max(0, round((px - width(x, entry)) / 2 / width(" ", entry))) + x for x in lines]
        if jp.startswith(BREAK) and len(lines) < 3:
            lines.insert(0, "")
    return BREAK.join(lines)
