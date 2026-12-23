Tactical Guild - English translation patch v{VERSION}
===================================================

Unofficial English fan translation of Tactical Guild (Nintendo DS, Success, 2008; Japan only), a tactical RPG
set on Valesroa, a continent of ruins and relics found only a hundred years ago.
This zip holds only the patch and this file. No game data is included; you need your own dump of the Japanese game.
Do not ask for or share patched ROMs.

How to apply
------------
1. Get a clean dump of the Japanese game. It must match exactly:
     Name:  Tactical Guild (Japan), game code YYQJ
     {BASE}
2. Apply the .xdelta file with an xdelta3 patcher (Delta Patcher, xdelta UI, or the web patcher at
   https://www.marcrobledo.com/RomPatcher.js/). A wrong dump is refused.
3. The patched ROM:
     {PATCHED}

Start from a cold boot. Emulator savestates made on the Japanese ROM or on an older patch carry the old code and font in
memory and show garbled text. In-game saves work, but unit names are stored in the save: a save made on the Japanese
game keeps its Japanese names. Start a new game to see everything in English.
Tested in DeSmuME (0.9.13 development build). Not tested on a real DS.

What is translated
------------------
- Story, quests and the colosseum: all of it, every route and ending.
- Menus, items, skills, jobs, places, help and battle messages: all of it.
- Text drawn as pictures (title logo, buttons, banners, plates): redrawn in English.
- Name entry: a Latin keyboard, up to 10 letters.
- Staff credits: in English.
- Battle voices stay in Japanese.

Style: Western name order; honorifics are kept (-san, -sama). No official English names were found, so names are
romanised by us.

Known issues
------------
- DS Download Play will most likely not work on an unmodified DS: the download is signed, and a patched game no longer
  matches the signature. This is true of any patched ROM.
- The two-player modes were checked screen by screen, but not with a second console.
- Report bugs at https://github.com/mtlgames/tactical-guild-en/issues (a savestate helps most).

Credits
-------
Translation, tools and hacking: minhnhattonthat, with extensive AI assistance (Claude by Anthropic). Corrections are very
welcome.
Fonts of the redrawn pictures: Lilita One and New Rocker (SIL Open Font License).
Tactical Guild is (c) 2008 Success. This project is not affiliated with them.
