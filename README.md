# Tactical Guild English translation

Unofficial English fan translation of **Tactical Guild** (タクティカルギルド, Nintendo DS, Success, 2008): the source
text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue, story, quests | Translated; every chapter play-tested by AI agents, not yet played from start to end by a person |
| Menus, items, skills, system messages | Translated |
| Title logo, buttons, banners (text drawn as pictures) | Redrawn in English |
| Name entry | Latin keyboard, 10 letters |
| Staff credits | Translated |
| Battle voices | Left in Japanese |

Latest release: [v1.0](../../releases/latest). Known issues: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/tactical-guild-en
cd tactical-guild-en
pip install ndspy pytest pillow
# armips v0.11.0 (https://github.com/Kingcom/armips/releases) goes into tools/armips/
# copy your dump to: rom/Tactical Guild (Japan).nds
#   (16777216 bytes, CRC32 0067A69B, MD5 7bf15c4249964f74d36e17b6ffd7e07f,
#   SHA-1 e0fcf6b1d4f2a8ab86e8ed6042a9838946e019cf; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/tactical_guild_en.nds
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Success's and is included only so
the translation can be checked against it. Tactical Guild is (c) Success; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
