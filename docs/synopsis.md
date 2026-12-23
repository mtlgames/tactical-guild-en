# Synopsis - Tactical Guild

Made from the Japanese script itself (no guide or wiki of the game was found). Details per scene, voices, jokes and slips of
the source: `docs/story/`, one file per part. Where a spelling there differs from `glossary.md`, the glossary wins.

**World.** Valesroa, a cliffbound continent found 100 years ago. People come for the Arts, relic tools anyone can use.
Seven of them, the Letiarts, hold the power of Shin, the Mad God, who was cut into seven and sealed: Hartis (the Wrath of
God), Platz (the Healing of God), Breis (the Knowledge of God), Setek (the Hunger of God) and three more.

**Story.** The hero (default Gwyn), a polite country boy with a big blunt sword, lands in Belberard, is dragged into Roy's party and
earns the respect of Lia, a young Scholar. After ruins, looters and knights (scn004-045) he goes with one of three girls:
- **Lia** (046-075): Lia looks for her foster mother Nora, who healed her with Platz and vanished. Nora collects the Letiarts,
  pretends to despise Lia, becomes the host of Shin to cure her for good, and dies of it.
- **Natsu** (076-104): Natsu has lost her memory; she is a Guardian, a copy of the first one, once used to kill. Floy takes
  control of her. Endings: she loses her memory again (103) or stays with the hero (104).
- **Rosetta** (105-132): the Knights burn villages and plan a coup. Rosetta, a freed slave made heir of House Ishtar and engaged to
  Prince Lunai, breaks with Commander Vaara. Endings 131 and 132.

**Late reveals. Don't give them away early:** Shiki is a woman (scn042) and a Guardian (Lia and Natsu routes); Lia is behind
the theft of Setek (089); Nora is the employer of Roy and Finch (050, 053); Dahl is alive (070, 100); Vaara is the villain of
Rosetta's route; Natsu is a Guardian (095); the Mystery Man is Prince Lunai (251, 269, 136); Sonia the worried mother is Sonia the
Faceless (263); Popomuta is the cub of a monster (242); Deadran is Nene's father (259).

**After a battle** a scene mostly has one block for a loss and one for a win; blocks are alternatives, not a sequence. The
notes in the batches (`# scn004 12: choice: answer 1 -> 13`) say where lines branch.

## 01 Belberard
scripts: scenario/scn00[4-9].json scenario/scn01[0-6].json
Notes: docs/story/A_common1.md

## 02 Carnea Ruins
scripts: scenario/scn01[7-9].json scenario/scn02[0-5].json
Two exclusive paths: 017, 018, 021, 022, 025 (Natsu joins first) or 019, 020, 021, 023, 024, 025 (the Knights first).

## 03 Russell Ruins
scripts: scenario/scn02[6-9].json scenario/scn03[0-9].json
The same two paths up to 038; they meet at 039.

## 04 The hideout
scripts: scenario/scn04[0-5].json

## 05 Lia: Rekgareid Ruins
scripts: scenario/scn04[6-9].json scenario/scn05[0-8].json
Notes: docs/story/B_common2_lia.md. 049-050 or 051-054, then 055.

## 06 Lia: Weiss
scripts: scenario/scn059.json scenario/scn06[0-2].json

## 07 Lia: Nora
scripts: scenario/scn06[3-9].json scenario/scn07[0-5].json

## 08 Natsu: Badrene
scripts: scenario/scn07[6-9].json scenario/scn08[0-9].json scenario/scn09[01].json
Notes: docs/story/C_natsu.md

## 09 Natsu: the Guardian
scripts: scenario/scn09[2-9].json scenario/scn10[0-4].json

## 10 Rosetta: Chelsea Village
scripts: scenario/scn10[5-9].json scenario/scn11[0-8].json
Notes: docs/story/D_rosetta.md

## 11 Rosetta: the coup
scripts: scenario/scn119.json scenario/scn12[0-9].json scenario/scn13[0-3].json

## 12 The night before
scripts: scenario/scn136.json
Notes: docs/story/E_quests1.md

## 13 Quests: Lia, Natsu
scripts: scenario/scn13[7-9].json scenario/scn14[0-9].json scenario/scn15[0-2].json

## 14 Quests: Adler, Rosetta
scripts: scenario/scn15[3-9].json scenario/scn16[0-9].json scenario/scn17[0-2].json

## 15 Quests: Roy, Finch, Dahl, Ashna
scripts: scenario/scn17[3-9].json scenario/scn18[0-8].json

## 16 Quests: Martini, Franken
scripts: scenario/scn189.json scenario/scn19[0-9].json scenario/scn20[0-9].json scenario/scn21[0-9].json scenario/scn220.json
Notes: docs/story/E_quests1.md, from 213 docs/story/F_quests2.md

## 17 Quests: Ricardo, Django, Popomuta
scripts: scenario/scn22[1-9].json scenario/scn23[0-9].json scenario/scn24[0-4].json

## 18 Quests: Kushna, Deadran
scripts: scenario/scn24[5-9].json scenario/scn25[0-9].json scenario/scn260.json

## 19 Quests: the Mystery Man
scripts: scenario/scn26[1-9].json scenario/scn27[0-2].json

## 20 Colosseum
scripts: scenario/scn27[4-9].json scenario/scn28[0-9].json scenario/scn29[0-9].json
