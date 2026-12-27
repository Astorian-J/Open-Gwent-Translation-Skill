# Agent Interface — Gwent Translation Lite

This document describes how any AI agent can use the **lite** Gwent translation
flow for short chat content. The interface is mechanical: locate the shared
scripts, run prepare (term lock pack), translate, gate with `finish --lite`.
No Claude Code-specific knowledge required.

## Your Task Now

**This skill being loaded means: TRANSLATE Gwent text now — not chat, not analyze.**

Do this right now: get the content to translate → pick a direction (EN↔CN) →
follow the 3 steps below. If the user posts Gwent text in either language
without explicit instruction, default to translating it.

**You decide the direction and pass it as `--direction` on every command**
(`encn` = EN→CN, `cnen` = CN→EN). The scripts never infer it: a Chinese
source full of English card names defeats any text heuristic, and a wrong
direction makes pack and gate push the translation toward the wrong language.
The user's stated target language wins; otherwise translate into the other
language. prepare and finish must receive the same direction.

> For **full-article** translation (meta reports, BC proposals, card analysis),
> use the main skill `gwent-translation-pro` instead — see the AGENTS.md in the
> main skill directory (the `gwent-translation-pro` directory that the
> commands below locate — see "Locate the shared scripts") for its
> `translate.py` three-step pipeline with pre-injection and completeness guard.

## When to use lite

- Group messages, Discord / QQ / Kook comments, single sentences, short
  paragraphs (roughly < 200 characters)
- Informal, colloquial content
- "translate this line" / "what does this chat mean" requests

**Do not use lite** for long articles or content requiring strict terminology
locking, format skeleton, or full validation — use the main skill. For
fast-paced live chat where even the two-command flow is too slow and the user
accepts no machine gate, `gwent-translation-flash` translates in a single pass
with an in-turn self-check on proper nouns.

## Term rule (the one that matters most)

Any proper noun in the source — character / card names / keywords / mechanics —
that could be a Gwent-specific term MUST use the official rendering from the
prepare lock table or a `lookup.py` result. **Never coin a translation from
memory**: your "remembered" rendering may be wrong; that is exactly what the
machine gate exists to catch.

How to judge "could be": use context — words appearing in deck / match /
mechanic / balance discussion count as Gwent terms even when they are everyday
words (weather, shield, consume in a match context). **When unsure, treat it
as a term and look it up** — one extra lookup is cheaper than a wrong
translation.

## Prerequisite

The **main skill** (`gwent-translation-pro`) must be installed — lite reuses
its `scripts/` and `references/` without copying them. Install both via
`install.sh` from the repository root.

## Locate the shared scripts

Lite ships no scripts of its own; everything is reused from the **main skill**,
installed at `~/.claude/skills/gwent-translation-pro` (or the same path under
`~/.agents`, `~/.kimi`, `~/.zcode`, `~/.codex`, `~/.config/opencode`). If the
`GWENT_SKILL_DIR` environment variable is set, it wins. Every command block
below contains a line (`SK=…`) that finds that directory by itself and stores
it in `$SK` — nothing to resolve or replace by hand. A "can't open file" error means
the main skill was not found in those standard locations: run `install.sh`
first if it is not installed; if it is installed elsewhere (`install.sh`
accepts a custom `INSTALL_DIR`), set `GWENT_SKILL_DIR` or replace the `SK=`
line with the actual path.

## Workflow (standard: 2 commands + 1 translation pass)

### 1. prepare --lite — save the content, get the lock table (one command)

`prepare` prints the pack (lock table included) to stdout; no separate pack
read needed. The commands show EN→CN (`--direction encn`); for CN→EN change
`--direction` to `cnen` on every command.

```bash
printf '%s\n' "content to translate" > /tmp/gwent-lite-src.md && \
SK="${GWENT_SKILL_DIR:-$(for d in .claude .agents .kimi .zcode .codex .config/opencode; do if [ -d "$HOME/$d/skills/gwent-translation-pro" ]; then echo "$HOME/$d/skills/gwent-translation-pro"; break; fi; done)}" && \
python3 "$SK/scripts/translate.py" prepare /tmp/gwent-lite-src.md --direction encn --lite
```

For multi-line or quote-heavy content, save with a heredoc instead of `printf`,
then run the same prepare. `--lite` builds the chat-length pack (article
grade sections dropped; term lock content identical). Focus on the **[COPY]**
sections in the output (locked term table, ambiguous names with context clues, look-alike
card names — different cards whose names share words, e.g. `Melitele` the unit 梅里泰莉 and
`Temple of Melitele` the artifact 梅里泰莉神庙: write the one the source names, never the other).
`lookup.py` remains available for one-off interactive queries:

```bash
SK="${GWENT_SKILL_DIR:-$(for d in .claude .agents .kimi .zcode .codex .config/opencode; do if [ -d "$HOME/$d/skills/gwent-translation-pro" ]; then echo "$HOME/$d/skills/gwent-translation-pro"; break; fi; done)}" && \
python3 "$SK/scripts/lookup.py" "Geralt" --plain && \
python3 "$SK/scripts/lookup.py" "siege" --fuzzy --plain  # rough spelling
```

`--json` on any script follows the shared envelope `{success, exit_code, data, errors}`.

### 2. Translate

Translate per direction (EN→CN or CN→EN), no tool calls in this step:

- **EN→CN**: Bilibili-player register — short sentences, active voice, Arabic
  numerals (5点 / 12人口 / R3), Chinese brackets 「（）」
- **Locked abbreviations are written out**: a card's or faction's abbreviation
  never stays in the Chinese (`GN卡组`, `两张GN`, `NR很强` all block). GN is
  黄金孽鬼像, or 孽鬼 xx inside a deck name (孽鬼卡组, 孽鬼赏金); a faction
  abbreviation alone is its full name (NR → 北方领域), inside a deck name the
  name's last character (围攻北, 跳松). A gloss in brackets after a Chinese
  name (黄金孽鬼像（GN）卡组) is no leftover
- **CN→EN**: native-player register — casual, not academic, English parens (),
  and no Chinese left in the output (romanize Chinese IDs)
- No dashes: do not use 「——」 (or — in English output) to introduce or pad text;
  rewrite with commas, periods, or brackets. Keep one only where the source uses
  one at the same spot, inside official text copied verbatim, or inside code,
  links and Markdown syntax
- No colons: do not use 「：」 (or : in English output) to introduce, list, or
  annotate in prose; rewrite with commas or split sentences. Keep one only where
  the source uses one at the same spot, where official names and text copied
  verbatim already contain one (杰洛特：伊格尼法印 / Geralt: Igni; one added after
  an official name is prose, and a paraphrased ability is not verbatim text), or
  where the format needs it (times, scores such as 12:30 and 3:1,
  links, code, Markdown table alignment). A kept colon is 「：」 in Chinese
  and : in English; official text quoted word for word keeps the colon it came
  with (「遗愿: …」)
- Use official renderings from the lock table (`blue coin` → 蓝币,
  not "蓝色的硬币"; `provision` → 人口, not "费用")
- Preserve rhetoric / hyperbole / irony — translate intent, not literal
  (`loud design` → 存在感太强, not "too loud")
- Keep slang flavor (`bleed` → 逼牌, `brick` → 卡手, `tutor` → 检索)

### 3. finish --lite — save the translation + machine term gate (one command)

```bash
printf '%s\n' "your translation" > /tmp/gwent-lite-out.md && \
SK="${GWENT_SKILL_DIR:-$(for d in .claude .agents .kimi .zcode .codex .config/opencode; do if [ -d "$HOME/$d/skills/gwent-translation-pro" ]; then echo "$HOME/$d/skills/gwent-translation-pro"; break; fi; done)}" && \
python3 "$SK/scripts/translate.py" finish /tmp/gwent-lite-out.md \
  --source /tmp/gwent-lite-src.md --direction encn --lite
```

- **PASS** → deliver the translation to the user. Done.
- **BLOCKED** → every violation carries the official rendering
  (`「term」 -> official`); apply it to the translation file and re-run the same
  command. An `untranslated:` violation means the output is not a translation —
  Chinese left in an English output (romanize Chinese IDs), an output that is
  still English, or a verbatim copy of the source: re-translate the whole text
  into the target language; it is not a term fix. Up to 3 fix rounds; still
  BLOCKED, hand the violation list + translation to the user and say which
  terms have no official rendering.

`--lite` skips the Phase C checklist, learn and the effect audit. Terminology,
residue, untranslated output and term authority gate, and so do the numeral,
parenthesis and abbreviation rules inside the terminology check.

## Fast path (only when the source clearly has NO proper nouns)

Pure emotion / greeting / banter with **no suspected card names, keywords,
faction abbreviations, or mechanic terms** ("gg wp", "this patch is trash lol")
→ skip prepare, translate directly, then save both files and gate in ONE
command:

```bash
printf '%s\n' "source text" > /tmp/gwent-lite-fast-src.md && \
printf '%s\n' "your translation" > /tmp/gwent-lite-fast-out.md && \
SK="${GWENT_SKILL_DIR:-$(for d in .claude .agents .kimi .zcode .codex .config/opencode; do if [ -d "$HOME/$d/skills/gwent-translation-pro" ]; then echo "$HOME/$d/skills/gwent-translation-pro"; break; fi; done)}" && \
python3 "$SK/scripts/translate.py" finish /tmp/gwent-lite-fast-out.md \
  --source /tmp/gwent-lite-fast-src.md --direction encn --lite
```

finish rebuilds the term lock from the source on the fly and still blocks a
wrongly translated name (violations carry the official rendering). **When in
doubt, use the standard 3 steps.** (The fast path uses fixed `-fast-` filenames
so it cannot collide with a stale lock snapshot on the standard paths.)

## Do NOT run (article-grade, not for chat)

These belong to the main skill's full-article pipeline:

- `auto_pipeline.py` / `phase_c_check.py` / `term_enforcer.py` /
  `completeness_guard.py` — internal steps of prepare / finish; never run by hand
- `learn.py` — full-article pipeline tool (finish without `--lite` runs it itself)
- finish **without** `--lite` — runs the article-grade style check, which
  misfires on chat-length content

## Quick Reference

High-frequency items the agent can use without lookup:

### Factions

| Abbr | English | Chinese |
|------|---------|---------|
| MO | Monsters | 怪兽 |
| NR | Northern Realms | 北方领域 |
| NG | Nilfgaard | 尼弗迦德 |
| SK | Skellige | 史凯利格 |
| ST | Scoia'tael | 松鼠党 |
| SY | Syndicate | 辛迪加 |
| NE | Neutral | 中立 |

### Frequent terms

| English | Chinese | Note |
|---------|---------|------|
| provision | 人口 | not "费用" |
| deploy | 部署 | most common keyword |
| bleed | 逼牌 | drain resources in R1 |
| brick | 卡手 | unusable draw |
| thin | 抽滤 / 压缩 | reduce deck size |
| blue coin | 蓝币 | = going first |
| red coin | 红币 | = going second |
| tutor | 检索 | find a specific card |
| highroll / lowroll | 上限发挥 / 下限发挥 | best / worst case |
| tempo | 节奏 | points per turn |

### Community slang (deck archetypes)

| English | Chinese |
|---------|---------|
| no unit archetype | 气宗 |
| Arachas Swarm | 不息虫群 |
| Fruits / Fruits midrange | 蛆妈 / 破烂怪 |
| Devotion Knights (NR) | 赤诚骑士北 |
| Armor abuse (SK) | 互口岛 |
| Enemy Boost (NG) | 帝国毒奶 |
| Melitele deck | 女神北 / 女神北方 |
| Temple deck | 神庙北 |

Melitele deck and Temple deck are two different decks: the first is built on the unit 梅里泰莉, the second on the artifact 梅里泰莉神庙.

For anything not listed, run `lookup.py`.

## Notes for agent implementers

- Lite is a **documentation-only** skill (this file + `SKILL.md`). It has no
  scripts of its own — everything is reused from the main skill (the
  `gwent-translation-pro` directory, found by the `$SK` line of each command).
- If the main skill is not installed where the commands look, run
  `install.sh` first (or set `GWENT_SKILL_DIR`).
- All scripts' `--json` output follows the same envelope as the main skill
  (`{success, exit_code, data, errors}`), so lite composes cleanly into
  deterministic JSON tool pipelines. `finish --lite --json` reports the same
  `violations` shape as the main gate (each entry carries `expected_official`).
- `--direction` is a required argument on every `translate.py` subcommand
  (`prepare` / `finish` / `run`) and on every standalone checker; omitting it
  is an argument error (exit 2), never a guess. `finish` refuses a prepare
  snapshot that was not prepared for the same direction (`blocked`, with the
  reason) — re-run `prepare`.
- For programmatic / cross-agent tool access (Cursor, Claude Desktop, remote
  agents without a local filesystem), an MCP server is planned but not yet
  built; until then, agents with a local filesystem use this file's
  `$GWENT_SKILL_DIR`-based commands.
