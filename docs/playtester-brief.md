# Playtester brief - Tactical Guild

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents, no rebuilds. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

Tool output over about 4 KB is trimmed to a stub here: read files in parts (offset, limit).

## Inputs (in your dispatch)
- ROM (build under test), a session dir of your own, a start state, and a goal.
- Turn budget (default 80 calls). Stop at the goal or the budget, whichever comes first.
- `glossary.md` for names, `docs/synopsis.md` for the story and which scenes belong to a chapter.
- `docs/bugs.md`: known bugs and rulings. Don't report an open or ruled one again; do report a ticked one that is back.

## The loop
```
S="$(python tools/skill.py)"
python -X utf8 "$S/scripts/play.py" SESSION --rom ROM --state STATE --script tools/debug/cheat.lua --wait 30   # once
python -X utf8 "$S/scripts/play.py" SESSION a                             # press A, wait 60 frames
python -X utf8 "$S/scripts/play.py" SESSION a a a --gap 200 --every 60    # story: several pages, sheets
python -X utf8 "$S/scripts/play.py" SESSION --back 2                      # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path (and sheets with `--every`). Read that PNG, then decide the next press. Never read a PNG in
the same batch of tool calls as the command that makes it.
- Tap with `T<X>,<Y>`, the pixel straight off the 512x768 shot (the bottom screen is the lower half).
- One to four presses per call. Batch presses only on a screen you understand; on a new screen, press once and look.
- Text still typing: a press completes the page instead of advancing. Check the next shot before pressing again.
- Story scenes: batch A presses with a `--gap` long enough for a page to type out, plus `--every` at most a quarter of
  it, and read every sheet. Size the batch to end inside the scene: extra presses pick the next menu's default.
- `--back`, then a replay, reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try B, Start, then `--back` and another path. Say so in the
  report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut
  mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from the glossary, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question, a line that doesn't answer
  the one before it, the wrong speaker on the name plate.
- Battle: a goal, skill, item or terrain text that doesn't match what happens.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes (tactical RPG)
- Flow: story scene -> sortie (choose who fights) -> battle -> result -> story scene -> map with places to visit.
- **The cheat is on** (`cheat.lua`): our units are back at full HP every frame and every enemy has 1 HP. So HP bars that
  jump back, and enemies that die at once, are not bugs. Damage numbers are real.
- **A start state is a warp.** The party is level 50 with starter gear, and the story flags of earlier chapters are not set:
  the map may offer little, and a scene may follow that does not fit your route. Not a bug. If the story stops early,
  say where and go on with the next start state in your dispatch.
- Turn banners, quest banners and rewards wait for A: a run that stops pressing stays on them.
- Finish a battle quickly: move a strong unit next to the nearest enemy, attack, end the turn; ranged skills help. Win one or
  two battles by hand; read every message on the way. Don't spend the budget on walking.
- Once per new menu, open each entry and back out.
- Known and right: battle voices are Japanese speech; `――――――――` marks an empty slot; honorifics (-san, -sama) stay; the
  letters in names are romanised as in `glossary.md`.

## Report
### Route
The scenes, battles and menus you reached, by chapter of `docs/synopsis.md`; steps used; last step number.
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading). Write "none" if there are none; don't pad.
### Notes
Controls and screens learned (which button confirms, how to end a turn), for the next playtester.
