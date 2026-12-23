# Playtest reports

Agent playtest of release candidate 1 (SHA-1 5957f13e), 2026-12-24: 36 sessions, `work/playtest/p*`, with the battle cheat on
(`tools/debug/cheat.lua`). Which chapter was played where: `docs/playtest.tsv`. No blocker, no Japanese on screen, no text over
its box. A tick means fixed or ruled; the reason stands after the line. `tools/release.py` stops while a box is open.

## Fixed

- [x] p01 0035 - street before the first battle - Yes and No did the opposite of what they said: the Japanese question is negative. Now "Does that mean you don't even know how to fight?" All 48 choices were read again for the same slip: no other.
- [x] p09 0034 - goal panel - "Defeat Condition" under "Defeat Rosetta" read like a third goal. Now "Loss Condition", also in the five co-op quests.
- [x] p18 0008 - goal panel - "Anyone reaches the goal" in the losing list means the enemy. Now "A Foe".
- [x] p02 0076, p05b 0002, p07 0008 - goal panel - "reaches the goal" was the only goal in lower case. Now "Reaches the Goal".
- [x] p04 0001, p09 0005, p13 0028 - guild - two quests called "Unused" can be taken and start a real story. The Japanese title is a placeholder (欠番); client, reward and text are those of "Free the Bandit!", which they are called now.
- [x] p01 0017 - name entry - "Clear" takes away one letter. Now "Delete".
- [x] p06 0051 - Floy and Lia out of breath - "Hah, hah, hah" read as laughter. Now "*pant, pant*".
- [x] p16 0018 - Cardina's plea - "he" read as her employer. Now "Martini".
- [x] p20 0023 - colosseum announcer - his cheer read as a doubt; all three cups changed.
- [x] p10 0035 - Floy - "LORD Floy" for the 様 he insists on. Now "Floy-SAMA".
- [x] p11 0024 - Rosetta says "Shiki" without -san everywhere else.
- [x] p11 0001, 0002 - Floy's rambling without a comma; Vaara's sentence cut in two by the page.
- [x] p01 0091, 0094 - Roy's sentences cut in two by the page.
- [x] p05d 0031, p02b 0033 - two ellipses side by side in ten lines.
- [x] p05d 0032 - silent pages: the dots stand in lines again, as in the original (18 pages).
- [x] p03 0001 "Russell Ruins is", p04 0003 stray "too", p04 0065 "no more than that", p05d 0033 "If you're a boy", p15b 0004 "a little fun", p19 0028 "sorry to you too" - wording.
- [x] p09b 0019, 0021, p09c 0001, 0015, 0016, 0019 - shouted questions ended in "!" only, as in the Japanese, and read as statements. The whole script was searched: 14 lines now end in "!?".
- [x] p09c 0002 - Vaara - "I shall make you rust on my blade" was the Japanese idiom word for word. Both places reworded.
- [x] p08b 0008 - Ashna - "big sis's line" is plural in the Japanese. Now "Shouldn't big sis and friends be the ones saying that?"
- [x] p07b 0022 - Shin - "No, to challenge a god..." read as a refusal; he agrees. Now "So you would challenge a god for the woman you love... I see."
- [x] second visual pass, msg061/01 - Lia repeats a question she was asked; now "You want to know why she was with Shiki?"
- [x] second visual pass, msg150/01 - the hero's name stood alone on a line.
- [x] second visual pass, msghero/01, /03 - the first page of each long-name sheet showed the default name, so two lines had never been seen with ten letters. `tools/debug/view.py` fixed; both lines fit.

## Ruled: stays as it is

- [x] p02 0008, p06 0011, p17 0037 - "the tails of q and p are cut" in list headings. They are not: every letter of the game's font has a tail of one pixel (cell 11 high, baseline in row 10).
- [x] p04 0036, p15 0019, p17 0044 - "Defensc" in fights. The label is the original's own English picture, byte for byte.
- [x] p02b 0018 - "8 Turns Pass" is over when turn 8 begins. The game counts this way in Japanese too.
- [x] p01 0033, 0090, 0096 - a sentence goes on over two pages, as in the original; each part reads well.
- [x] p01 0016 - X says "Switch", the key "Case". Two labels in the original too (切替, 小文字).
- [x] p07b 0036 - the status screen of the guest Shiki shows HIT / CLT / DAM where STR, VIT and the others belong. The Japanese game does the same with the same presses (the tester ran both).
- [x] p06, p08b, p08c - the base names Fizlet Village as the next goal. A start state is a warp and sets no story flags, so the first line of the list shows.
- [x] p07 0005 - Vaara's page ended early: the page has no timer, the tester's own press closed it.
