# Glossary - Tactical Guild

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
The names of weapons, armor, items, skills, objects and places are in `script/` (`tables/*.json`); `tools/batches.py`
takes them from there and checks them like the rows below.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated, after names and after `%s`: さん -san, 君/くん -kun, ちゃん -chan, 様 -sama, 殿 -dono. Name
  order: Western (given name first).
- Romanisation source: official English names where they exist, else an earlier fan patch, else Hepburn without macrons. There
  is neither for this game; fantasy names are spelled as the European names they imitate.
- Credits: English.
- Abbreviations: full names and terms everywhere, prefer engine changes over shortening.

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> '...', ・・・ and …… -> ..., ！？ -> !?, ～ -> drop it or stretch the word, ―― -> —
- Spells and special words in 『』: single quotes, 'Wi Saret'!
- American spelling. No swearing stronger than "damn", "hell", "bastard".
- Fixed forms of address: Roy calls the hero "kid" (坊主), Lia "missy" (お嬢), Natsu "short stuff" (ちっこいの), Rosetta "Miss Knight"
  (騎士の嬢ちゃん), Floy "brat" (クソガキ). Ashna is "big sis" (お姉さん) to herself and calls Finch "Sis" (姉御), Shiki "Shiki-poo"
  (シキっち). Sarah calls Lia "dear Sister" (お姉様). Floy mocks Roy as "my dear senior Roy" (ロイ先輩). Natsu calls strangers
  "Mister" (お兄さん, おじさん).
- 馬鹿: "dummy" between people who like each other, "idiot" or "fool" otherwise.
- Natsu's treasure (大事なもの, 大切な物) is always "my treasure".
- The hero's 俺 for 僕 (Lia route, scn055, 062, 075) is "the man": see docs/style-reference.md.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| グウィン | Gwyn | | the hero's default name, boy | |
| リア | Lia | | girl, Scholar and mage | Ria, Leah |
| マティウス | Matius | | Lia Matius | |
| ナツ | Natsu | | girl who says ボク; a Guardian | |
| ロゼッタ | Rosetta | | woman, knight | |
| イシュタル | Ishtar | | House Ishtar, Rosetta Ishtar | |
| ロイ | Roy | | man, Captain; ex-knight | |
| フィンチ | Finch | | woman, Vice-Captain | |
| ダール | Dahl | | man, commoner knight | Dahle, Dale |
| アシュナ | Ashna | | woman, thief; Ashna Flame | Ashina |
| シキ | Shiki | | woman (revealed scn042) | |
| フロイ | Floy | | man, noble knight | Floyd, Froi |
| ヴァーラ | Vaara | | man with a beard, Commander of the Knights | Vala, Vara |
| ノーラ | Nora | | woman, Lia's foster mother | |
| ウィスタナ | Wistana | | Nora Wistana | |
| シン | Shin | | the Mad God | |
| ゼバラット / ゼバラッド | Zebarat | | man, boss of the Art-using gang | |
| ジャンゴ | Django | | man, bandit chief | |
| マルティーニ | Martini | | man, bandit | |
| マルティーニ様 | the great Martini / Martini-sama | | the first when he boasts, the second from others; so too the next four | |
| ヴィクター様 | the great Victor / Victor-sama | | | |
| アルフォンソ様 | the great Alfonso / Alfonso-sama | | | |
| ネーネ様 | the great Nene / Nene-sama | | | |
| アドラー様 | the great Adler / great merchant Adler / Adler-sama | | | |
| ボブ | Bob | | | |
| ビル | Bill | | | |
| アドラー | Adler | | man, merchant | |
| シュタイナー | Steiner | | man, Adler's guard | |
| イングリッド | Ingrid | | woman, Adler's servant | |
| バルザック | Balzac | | man, merchant | |
| カルディナ | Cardina | | woman | |
| ロベルト | Roberto | | man | |
| リカルド | Ricardo | | boy | |
| クラーラ | Clara | | girl, Ricardo's sister | |
| フランケン | Franken | | man, alchemist | |
| ヴィクター | Victor | | man | |
| メアリー | Mary | | golem | |
| トーマス | Thomas | | man, Ashna's father | |
| アルフォンソ | Alfonso | | man, bandit | |
| サーラ | Sarah | | woman; Sarah Ictona | |
| イクトナ | Ictona | | | |
| インナ | Inna | | man, Vice-Commander of the Knights | |
| ヘルマン | Hermann | | man, lord | |
| ポポムタ | Popomuta | | boy, ghost of a monster cub | |
| セルビオ | Servio | | man, elder | |
| クシュナ | Kushna | | woman, shaman | |
| アトラ | Atra | | man, Spellsword | |
| ゼドギア | Zedgia | | man, lord and priest | |
| ディエゴ | Diego | | man, guardian of the sacred tree | |
| ソニア | Sonia | | woman | |
| デッドラン | Deadran | | man, ghost of a pirate | |
| ネーネ | Nene | | woman, his daughter | |
| マッド | Mad | | man, his cabin boy | |
| ルナイ | Lunai | | man, prince: Lunai Leti Valesroa IV | |
| クイック | Quick | | man, Quick Carmine | |
| サイゾウ | Saizo | | man, ninja | |
| マクシミリアン | Maximilian | | a stolen ornament | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ヴァレスロア | Valesroa | | the new continent and its kingdom | Valesloa |
| ベルベラード | Belberard | | port city | Belberado |
| アルンヘレム | Arnhelem | | the royal capital | Arnhem |
| バドレーネ | Badrene | | free city | |
| ヴァイス | Weiss | | City of Magic | |
| フィズレット | Fizlet | | village | |
| チェルシー | Chelsea | | village | |
| ヴァラネット | Varanet | | village, burned 12 years ago | |
| カムヤル | Kamuyal | | forest and herb | |
| レムリア山 | Mt. Lemuria | | | |
| 商人ギルド | Merchants' Guild | | | |
| 学園 | Academy | | in Weiss | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| タクティカルギルド | Tactical Guild | | game title | |
| アート | Art | | relic tools anyone can use, capital A; Arts | |
| レティアート | Letiart | | the seven special Arts, one word | Leti Art, Retiart |
| 不死の呪い | curse of undeath | | Atra's quests; called back in the epilogue | curse of undying |
| ミスリル | mithril | | | |
| グリーム鉱 | Gleam Ore | | | |
| デッドラン海賊団 | Deadran Pirates | | | |
| ハーティス | Hartis | | Hartis of Purgatory, the Wrath of God | |
| プラッツ | Platz | | Platz of Eternity, the Healing of God | Plats |
| ブレイス / ブレイズ | Breis | | Breis of Omniscience, the Knowledge of God | Brace, Blaze, Brais |
| セテク | Setek | | Letiart of Dominion, the Hunger of God | |
| 神の怒り | Wrath of God | | Hartis | God's Wrath |
| 神の癒し | Healing of God | | Platz | God's Healing |
| 神の知識 / 神の知恵 | Knowledge of God | | Breis. scn096:0:124 says it of プラッツ by mistake: write Breis | God's Knowledge |
| 神の飢え | Hunger of God | | Setek | God's Hunger |
| ウィ・サレット | Wi Saret | | a Guardian's own spell | |
| ラフェルト | Rafelt | | spell of Hartis | |
| ナトゥプラック | Natuplak | | spell of Setek: go home | |
| ルゥコｫラ / ルゥコォラ | Lukora | | spell of Setek: devour | |
| カレイズ | Kaleiz | | puts a Guardian under its Master | |
| フィータ | Fita | | spell of Platz | |
| ピデュシア / ピュディシア / ビュデュシア | Pidusia | | spell of Platz: heal | |
| 狂神 | Mad God | | the Mad God | |
| ガーディアン | Guardian | | | |
| 人形 | puppet | | what Floy calls Natsu | doll |
| 素体 | host | | what Shin calls Nora | |
| 学士 | Scholar | | licensed to enter ruins | |
| 冒険者ギルド | Adventurers' Guild | | | |
| 騎士団 | Knights | | the Knights, the Royal Knights of Valesroa | |
| 副団長 | Vice-Commander | | | |
| 団長 | Commander | | of the Knights | |
| 副隊長 | Vice-Captain | | Finch | |
| 隊長代理 | acting captain | | the hero | |
| 自警団 | town watch | | | |
| 近衛隊 | Royal Guard | | | |
| 魔剣士 | Spellsword | | Atra and the job | |
| 守人 | guardian | | of the sacred tree, small g | |
| 神木 | sacred tree | | | |
| 豪腕のロイ | Roy the Strongarm | | | |
| マイト鉱石 | Mite Ore | | explosive Art | |
| グランマイト | Granmite | | rough Granmite | |
| 真似木宿し | Mimicwood | | copies a face | |
| 紹介状 | letter of introduction | | | |
| コロシアム | colosseum | | | coliseum |
| 謎の男 | Mystery Man | | Lunai in a mask; the first man is unnamed | |
| 無貌のソニア | Sonia the Faceless | | | |
| クエスト | quest | | | |

Not in the check, but fixed: 隊長 Captain (of the party); 部隊, 冒険隊 party; 拠点 base; 依頼 request or job; 盗賊 bandit (thief for Ashna); 怪盗
phantom thief; 盗掘 looting; 魔物 monster; 技 skill; 特殊 Special; 反撃, 防御, 回避 Counter, Guard, Evade; 間合い reach (Close, Middle,
Long); 射程 range; 設置型アート stationary Art; アートの素 Art Seed; スペル spell word; 器 vessel; 王都 the capital; 一心同体 one in body
and soul; 学会 the Society; 抵抗組織 the resistance; 討伐隊 strike force; 手配書 wanted poster; 奴隷 slave; 店長 (food) the chef.

## Decisions from earlier batches
