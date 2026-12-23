# Graphics and the graphics-text survey

## Formats (verified: every set below was rendered with `tools/nitro_gfx.py` and looks right)

Standard Nitro 2D files, uncompressed: NCGR/NCBR (tiles / bitmap tiles), NCLR, NCER (cells), NANR, NSCR.
- UI sprite sets in `gra/` are 4bpp with 1D 128K mapping: a cell's tile number counts in units of 4 tiles.
  `BattleSprite` and `SubCommon_StargeEffect` are NCBR (each object is a small bitmap), the other six NCGR.
- Cells are numbered from 0 here, as `nitro_gfx.py cells` prints them; cell 0 is empty. The label names inside the NCER
  (`CF_TS_Select_ON`...) drift from the cell numbers after the first ones, so never look a cell up by label index.
- Unit, effect and weapon sets have bit 8 set in the NCBR "kind" word: each cell copies its own part of the file to
  VRAM, listed in a table at the end of the NCER's KBEC block (`transfers()`).
- Render a set: `python -X utf8 tools/nitro_gfx.py cells work/unpacked/fs/gra/common.NCGR work/unpacked/fs/gra/common.NCLR work/unpacked/fs/gra/common.NCER work/gfx/cells`

## Survey: every tile-drawn Japanese element

How it was done (2026-12-24): static, over all files. Looked at in full: the 8 UI sets (all cells), the ARM9-embedded
set, 504 effect cells, 88 portraits, 18 backgrounds, 15 map tilesets, both logos, the banner icon. Sampled: unit
bodies, heads, feet and weapons (three cells per sheet; some weapon sheets came out scrambled because the cell file was
guessed), map units (two cells each), the 19 Success logo frames (as raw tiles). None of those is a text element.
Seen in play so far: title menu, difficulty, L スキップ, name entry with its four button plates, はい/いいえ. The other
rows have not been matched to screens; phase 2's tours do that.

Sizes are the whole cell in pixels. "dim, lit" = two cells per label, both to redraw. English is a draft: the
glossary decides in phase 6. No plate may be shortened to an abbreviation (D4); where the full word is too wide, widen
the cell (the NCER can be edited) or use a narrower letter style.

| File | Cells | Size | Japanese | Draft English | Status |
|---|---|---|---|---|---|
| gra/bg/TitleLogo.NCGR | screen | 256x256 | タクティカルギルド (over a small TACTICAL GUILD) | Tactical Guild | todo |
| gra/common.NCER | 1,2 | 48x24 | A 決定 | A OK | todo |
| gra/common.NCER | 3,4 | 48x24 | X メニュー | X Menu | todo |
| gra/common.NCER | 5,6 | 48x24 | B 戻る | B Back | todo |
| gra/common.NCER | 7,8 | 48x24 | Y 切替 | Y Switch | todo |
| gra/common.NCER | 9,10 | 48x24 | X 切替 | X Switch | todo |
| gra/common.NCER | 11,12 | 48x24 | L スキップ | L Skip | todo |
| gra/common.NCER | 13,14 | 48x24 | A 入力 | A Enter | todo |
| gra/common.NCER | 15,16 | 48x24 | B 消去 | B Delete | todo |
| gra/common.NCER | 17,18 | 48x24 | Y 所属 | Y Team | todo |
| gra/common.NCER | 19,20 | 48x24 | Y カナ | Y abc (shown on the capitals page) | todo |
| gra/common.NCER | 21,22 | 48x24 | Y ひら | Y ABC (shown on the small letters page) | todo |
| gra/common.NCER | 23,24 | 64x24 | はい | Yes | todo |
| gra/common.NCER | 25,26 | 64x24 | いいえ | No | todo |
| gra/common.NCER | 167 | keyboard window | 小文字, クリア (Space and Default are already English) | Case (swaps the case of the last letter), Clear | todo |
| gra/common.NCER | 184,185,186 | 112x16 | 出撃決定 (184, 185 dim, 186 lit with crossed swords) | Deploy | todo |
| gra/SubCommon_Title.NCER | 1,2 | 160x32 | スタート | Start | todo |
| gra/SubCommon_Title.NCER | 3,4 | 160x32 | ロード | Load | todo |
| gra/SubCommon_Title.NCER | 5,6 | 160x32 | コンティニュー | Continue | todo |
| gra/SubCommon_Title.NCER | 7,8 | 160x32 | VSモード | VS Mode | todo |
| gra/SubCommon_Title.NCER | 9,10 | 160x32 | イージー | Easy | todo |
| gra/SubCommon_Title.NCER | 11,12 | 160x32 | ノーマル | Normal | todo |
| gra/SubCommon_Title.NCER | 13,14 | 160x32 | ハード | Hard | todo |
| gra/SubCommon_Title.NCER | 15,16,17 | 192x32, 160x32 | ワイヤレス対戦 | Wireless Battle | todo |
| gra/SubCommon_Title.NCER | 18,19 | 192x32 | ダウンロードプレイ | Download Play | todo |
| gra/SubCommon_Title.NCER | 20,21 | 160x32 | フラッグ対戦 | Flag Battle | todo |
| gra/SubCommon_Title.NCER | 22,23 | 160x32 | 通常対戦 | Normal Battle | todo |
| gra/SubCommon_Title.NCER | 24,25 | 160x32 | 協力クエスト | Co-op Quest | todo |
| gra/SubCommon_Battle.NCER | 21,22 | 40x24 | 移動 | Move | todo |
| gra/SubCommon_Battle.NCER | 23,24 | 40x24 | 攻撃 | Attack | todo |
| gra/SubCommon_Battle.NCER | 25,26 | 40x24 | 特殊 | Special | todo |
| gra/SubCommon_Battle.NCER | 27,28 | 40x24 | 道具 | Items | todo |
| gra/SubCommon_Battle.NCER | 29,30 | 40x24 | 待機 | Wait | todo |
| gra/SubCommon_Battle.NCER | 31,32 | 40x24 | 能力 | Status | todo |
| gra/SubCommon_Battle.NCER | 33,34 | 40x24 | 反撃 | Counter | todo |
| gra/SubCommon_Battle.NCER | 35,36 | 40x24 | 防御 | Defend | todo |
| gra/SubCommon_Battle.NCER | 37,38 | 40x24 | 回避 | Evade | todo |
| gra/SubCommon_Battle.NCER | 39,40 | 40x24 | 終了 | End | todo |
| gra/SubCommon_Battle.NCER | 41,42 | 40x24 | 一覧 | List | todo |
| gra/SubCommon_Battle.NCER | 43,44 | 40x24 | 設定 | Settings | todo |
| gra/SubCommon_Battle.NCER | 45,46 | 40x24 | 中断 | Suspend | todo |
| gra/SubCommon_Battle.NCER | 47,48 | 40x24 | 出撃 | Deploy | todo |
| gra/SubCommon_Battle.NCER | 49,50 | 40x24 | 装備 | Equip | todo |
| gra/SubCommon_Battle.NCER | 51,52 | 40x24 | セーブ | Save | todo |
| gra/SubCommon_Battle.NCER | 53,54 | 40x24 | ロード | Load | todo |
| gra/SubCommon_World.NCER | 1,2 | 48x24 | セーブ | Save | todo |
| gra/SubCommon_World.NCER | 3,4 | 48x24 | ロード | Load | todo |
| gra/SubCommon_World.NCER | 5,6 | 48x24 | 設定 | Settings | todo |
| gra/SubCommon_World.NCER | 7,8 | 48x24 | タイトル | Title | todo |
| gra/SubCommon_World.NCER | 9,10 | 48x24 | 拠点 | Base | todo |
| gra/SubCommon_World.NCER | 11,12 | 48x24 | ギルド | Guild | todo |
| gra/SubCommon_World.NCER | 13,14 | 48x24 | 武器屋 | Weapon Shop | todo |
| gra/SubCommon_World.NCER | 15,16 | 48x24 | スキル屋 | Skill Shop | todo |
| gra/SubCommon_Shop.NCER | 1,2 | 48x24 | 拠点 | Base | todo |
| gra/SubCommon_Shop.NCER | 3,4 | 48x24 | ギルド | Guild | todo |
| gra/SubCommon_Shop.NCER | 5,6 | 48x24 | 武器屋 | Weapon Shop | todo |
| gra/SubCommon_Shop.NCER | 7,8 | 48x24 | スキル屋 | Skill Shop | todo |
| gra/SubCommon_Shop.NCER | 9,10 | 56x24 | 武器購入 | Buy Weapons | todo |
| gra/SubCommon_Shop.NCER | 11,12 | 56x24 | 防具購入 | Buy Armor | todo |
| gra/SubCommon_Shop.NCER | 13,14 | 56x24 | 道具購入 | Buy Items | todo |
| gra/SubCommon_Shop.NCER | 15,16 | 56x24 | 売却 | Sell | todo |
| gra/SubCommon_Shop.NCER | 17,18 | 56x24 | 魔法購入 | Buy Magic | todo |
| gra/SubCommon_Shop.NCER | 19,20 | 56x24 | 技購入 | Buy Skills | todo |
| gra/SubCommon_Shop.NCER | 21,22 | 56x24 | 依頼 | Quests | todo |
| gra/SubCommon_Shop.NCER | 23,24 | 56x24 | 雇用 | Hire | todo |
| gra/SubCommon_Shop.NCER | 25,26 | 56x24 | 情報 | Info | todo |
| gra/SubCommon_Shop.NCER | 27,28 | 56x24 | 道具 | Items | todo |
| gra/SubCommon_Shop.NCER | 29,30 | 48x24 | 装備 | Equip | todo |
| gra/SubCommon_Shop.NCER | 31,32 | 48x24 | 転職 | Change Job | todo |
| gra/SubCommon_Shop.NCER | 33,34 | 48x24 | 解雇 | Dismiss | todo |
| gra/BattleSprite.NCER | 59 | 256x64 | クエストスタート | Quest Start | todo |
| gra/BattleSprite.NCER | 60 | 256x64 | クエストクリア | Quest Clear | todo |
| gra/BattleSprite.NCER | 61 | 256x64 | クエスト失敗 | Quest Failed | todo |
| gra/BattleSprite.NCER | 62,63,64 | 144x24 | 相手の行動中 with 3, 2, 1 dots | Opponent's turn with 3, 2, 1 dots | todo |
| ARM9 0x020BB018 | 1,2 | 48x24 | B 戻る | B Back | todo |

The ARM9 set (NCER 0x020BB018, NANR 0x020BADEC, NCGR 0x020BB410, NCLR 0x020BC940) has its own copy of the B 戻る
plate, so a redraw in `common` alone misses it. Its other cells are signal bars and windows with a walking sprite;
it is probably the wireless screen (guess, from the cells).

## Already English, leave as they are

- `common` 27-46 (HP, MP, AT, MAT, DF, MDF, STR, VIT, INT, MEN, DEX, SPD, MOV, RAN, LV, EXP, HIT, CLT, DAM, LUC) and
  the same letters inside the status windows, cells 152-208. Glossary stat names must match these.
- `SubCommon_Battle` 59-74 (EXP, LEVEL UP, MISS, POISON, PARALYZE, SLEEP, DARK, SEAL, CURSE, DEATH, ROB HEAD, ROB BODY,
  ROB FOOT, ROB WEAPON, SPY, STEAL). Glossary names of the status effects must match these.
- `SubCommon_Effect` 1-13 (CROSS, SHORT, MIDDLE, LONG, MAP, Attack, Defense, Counter, Recover, Accept, Special, HP, MP).
- `SubCommon_Title` 26 (PUSH START), `SubCommon_World` 27-29 (EVENT), `BattleSprite` 57-58 (WIN, LOSE).
- `gra/bg/LogoNinja` (Ninja Studio) and `gra/bg/logosuccess/*` (Success).

## No text at all

`gra/bgimg` (the world map has no place names), `gra/mapchip`, `gra/mapunit`, `gra/face`, `gra/unit/*`,
`SubCommon_StargeEffect`, the banner icon and its copy `data/TQIcon`.

## Drawn with the font, so script work and not redraws

The turn and quest frames (`BattleSprite` 55, 56) are empty plates, so their text is probably drawn over them (guess).
The staff roll is `scenario133` (verified by dump). No "game over" string or picture exists; losing shows クエスト失敗
and `dead_message` lines. The cartridge banner title (`タクティカルギルド\nSUCCESS`, six language slots, all Japanese)
is header text and also needs English.
