---
name: gwent-translation-pro
description: |
  Gwent (昆特牌) bidirectional article translation (EN↔CN) with community slang and Bilibili player tone.
  Triggered by: Gwent translation, 昆特牌翻译, 平衡委员会, meta report translation, 昆特牌英文翻译.
  Enforces: short sentences, community slang, active voice, strict terminology.
agent_created: true
---

# Gwent Translation Style (昆特牌翻译风格)

> For non-Claude agents and programmatic usage, see [AGENTS.md](AGENTS.md).

## 你现在的任务 / Your Task Now

**本 skill 一被调用 = 你现在要做昆特牌（Gwent）翻译。**
不是聊天、不是分析、不是总结——是翻译。
**This skill being loaded means: TRANSLATE Gwent text now — not chat, not analyze, not summarize.**

立刻做三件事 / Do this right now:

1. **拿到要翻译的内容** — 用户已贴在对话里；若没有，主动问「把要翻译的昆特牌文章发给我」
2. **判断方向** — 英文→中文 (`encn`) 还是 中文→英文 (`cnen`)，并作为 `--direction` 传给 `prepare` 和 `finish`
3. **走流程** — `prepare` → 翻译 → `finish`（见下方 Translation Workflow）

> 只要用户贴了昆特牌相关的中文或英文，哪怕没明说「翻译」，默认就是要翻译，直接开干。
> If the user posts Gwent text in either language without explicit instruction, default to translating it.
>
> 方向由你判断、显式传入，脚本不猜。中文里夹英文卡名时按文本猜必错，方向错了 pack 和门禁会一起把译文推向错误的语言。
> 用户说了目标语言以用户为准，没说就译成另一种语言。

## Overview

Bidirectional translation for Gwent articles between English and Chinese.

**EN → CN**: English articles into Chinese using a Bilibili player community tone:
short punchy sentences, community slang, active voice, and precise terminology.
Output should sound like a native Chinese Gwent player wrote it.

**CN → EN**: Chinese articles into natural English that preserves community terminology
and reads like a native Gwent player wrote it. Casual but not stiff.

## When to Use

- Translating English Gwent text into Chinese (meta reports, BC proposals, card analysis)
- Translating Chinese Gwent text into English (community posts, strategy guides)
- User asks for "翻译这篇昆特牌文章" or similar
- User provides source text + their own translation for comparison/correction
- User asks for "把这段中文翻译成英文" or similar

## Translation Workflow

> **IMPORTANT**: Every translation MUST go through `translate.py` — a two-command
> deterministic pipeline. Skipping either command produces UNVERIFIED output that
> MUST NOT be finalized. Do NOT run `auto_pipeline`, `phase_c_check`,
> `term_enforcer`, or `completeness_guard` manually — they are now internal steps
> of `translate.py`. The pipeline is the only entry point:
>
> ```bash
> # 0. Optional one-shot wrapper: runs prepare, then prints the exact finish
> #    command with paths pre-resolved (or, with --translated, gates in one go)
> python3 scripts/translate.py run source.md --direction encn
> # 1. Prepare — build and print the translation pack (locked terms, official effects, style rules)
> python3 scripts/translate.py prepare source.md --direction encn
> # 2. Translate using the printed pack (also saved as source.pack.md)  (the only LLM step)
> # 3. Finish — hard gate; the translation is NOT final until this PASSes
> python3 scripts/translate.py finish translated.txt --source source.md --direction encn
> ```

Step 2 (translate) is the only place judgment is applied. Steps 1 and 3 are
deterministic code — they run the same way every time and cannot be skipped, which
is the whole reason this pipeline exists: it removes the option to "forget" preprocessing
or the final gate.

---

### Step 1: Prepare (备料)

**Run this FIRST, before translating:**

```bash
python3 scripts/translate.py prepare source.md --direction encn
```

This runs all preprocessing and **prints the translation pack** (also saved as
`source.pack.md`). The command's output is your single source of truth for this
article — read it before translating; you do not need to open the file. It contains:

- **Section tags** — every pack section is tagged **[COPY 照抄]** (use verbatim, zero
  creativity: lock table, official effects, card quick reference, ambiguous candidates)
  or **[JUDGE 判断]** (apply with judgment: style, context and expression, balance direction, format, slang).
- **MANDATORY Term Lock Table [COPY]** — card names, terminology, resolved abbreviations/aliases
  (e.g. "OTB" → "Off the Books" → "黑市买卖"). Use these exact Chinese translations.
  **DO NOT translate locked terms literally.** A term that is in this table is settled: do not look it up again.
- **Term rule (pack top)** — any proper noun that could be a Gwent term uses the official
  rendering from [COPY] sections or `lookup.py`; **never coin one from memory**. Words you
  suspect are card names but that the lock missed: verify with
  `python3 scripts/lookup.py "<word>" --plain` before translating, batched into one command.
- **Ambiguous names [COPY]** — EN → CN: each candidate carries a context clue (e.g. "Shield/protection
  context" → "Geralt: Quen"). Pick the version the source context indicates and use its
  full subtitle form (not just "Geralt"). CN → EN: one Chinese name has several official
  English names — take any of the listed ones; no lookup needed.
- **Look-alike card names [COPY]** — different cards whose names share words: `Melitele` is the
  unit 梅里泰莉, `Temple of Melitele` the artifact 梅里泰莉神庙：众祷 / 朝圣; `Knight-Errant` is
  游侠骑士, `Toussaintois Knight-Errant` another card. When the source names the shorter one —
  in lowercase too (`melitele`) — the section says which card that is, with its type, and
  which longer-named card the source did **not** name: do not write that one. `finish` blocks
  it as `wrong card`.
- **Pending terms [JUDGE]** — not in the reference database (it was searched); translate by judgment (`finish` records new terms itself).
- **Official card effect text [COPY]** — copy verbatim; do not paraphrase.
- **Slang hints [JUDGE]** — translate by intended register (e.g. "on steroids" → 加强版), not literally.
  These are advisory; `finish` will warn if a detected slang was translated literally.
- **Context & Expression [JUDGE]** — read the whole source before you write; keep what each
  pronoun or short name refers to; write for the target-language reader, not along the
  source's word order.
- **Style rules + Phase C acceptance checklist** for your direction.

If `prepare` reports the context lock failed (empty lock table), translate cautiously and
re-run `prepare` — the lock is what lets `finish` verify terminology.

---

### Step 2: Translate (翻译)

Read the **full source** once before you write (the pack's Context & Expression
rules), then translate it following the pack's locked terms and style rules, and
save to a file (e.g. `translated.txt`).

Direction-specific style reference (also embedded in the pack):

**For EN → CN**:

| Dimension | Rule |
|-----------|------|
| Language | The output is Chinese: translate every sentence. Abbreviations (R1, BC) and short slang (gg wp) may stay; a locked card or faction abbreviation is written out (GN is 黄金孽鬼像, or 孽鬼 xx inside a deck name; NR alone is 北方领域); an output left in English is BLOCKED |
| Tone | Bilibili player community tone, concise, punchy, allow slang |
| Sentence length | Break long English sentences into 2-3 short Chinese sentences |
| Voice | Active voice. "对手不管她" not "未被解掉" |
| Numbers | Always Arabic numerals (5点, 12人口, R3, 4P) |
| Parentheses | Chinese brackets 「（中文括号）」, not English (parens) |
| Dash | No dash 「——」 to introduce or pad text: rewrite with commas, periods, or brackets. Keep one only where the source has a dash (em-dash or en-dash) at the same spot, inside official text copied verbatim, or inside code, links and Markdown syntax |
| Colon | No colon 「：/ :」 in prose: rewrite with commas or split the sentence. Keep one only where the source has a colon at the same spot, where official names and text copied verbatim already contain one (杰洛特：伊格尼法印, 部署：…; one added after an official name is prose), or where the format needs it (12:30, 3:1, links, code, Markdown table alignment). A kept colon is 「：」; official text quoted word for word keeps the colon it came with (「遗愿: …」) |
| Verbs | Oral Chinese: 塞进/拍下/骗出/处理掉/赚翻/撑过/不管她/改回去 |
| Rhetoric | 比喻/夸张/反讽/嘲讽：先识别，译意图不译字面，留住"咬人味"。见 style_reference.md《修辞与语气判断》 |
| Style | Apply user's style fingerprint preferences when available |

**For CN → EN**:

| Dimension | Rule |
|-----------|------|
| Language | The output is English: no Chinese at all. Romanize Chinese player IDs (pinyin or their usual Latin form) and keep code and links as they are; leftover Chinese is BLOCKED |
| Tone | Casual but natural English. Not stiff or academic. Like a native player talking |
| Sentence length | Combine short Chinese sentences into flowing English prose |
| Voice | Maintain active voice. "If left unanswered" not "If not dealt with by opponent" |
| Numbers | Arabic numerals. "5 power, 12 provision", "R3", not "Round Three" |
| Parentheses | English parentheses (), not Chinese 「（）」 |
| Dash | No em-dash (—) in the English output: use commas, periods, or parentheses. Keep one only where the source has a dash (「——」, — or –) at the same spot, inside official text copied verbatim, or inside code, links and Markdown syntax |
| Colon | No colon in prose: use commas or split sentences. Keep one only where the source has a colon at the same spot, where official names and text copied verbatim already contain one (Geralt: Igni; one added after an official name is prose), or where the format needs it (12:30, 3:1, links, code, Markdown table alignment). A kept colon is the ASCII colon, not 「：」 |
| Slang | Preserve community slang: "nerf sponge", "abusive combo", "braindead deck" |
| Rhetoric | Preserve figurative intent & sarcasm; don't flatten irony or drain hyperbole. See style_reference.md |
| Style | Match the source's register (casual guide vs. formal analysis) |

Optional background only — you need nothing from it to translate:
`references/translation_workflow.md`.

---

### Step 3: Finish (定稿门禁)

**Run AFTER saving your translation — this is the ONLY finalization gate:**

```bash
python3 scripts/translate.py finish translated.txt --source source.md --direction encn
```

- **`PASS`** = all checks passed (terminology, residue, Phase C, term authority); new terms
  recorded to the auto buffer (`pending_terms.auto.md`). You may finalize.
- **`BLOCKED`** = **DO NOT FINALIZE**. Fix the reported issues and re-run until PASS.
  `finish` also refuses to run when the source changed after `prepare` (the pack's
  `.lock.json` snapshot is stale) — re-run `prepare`, or pass `--allow-source-changed`
  to gate against a freshly rebuilt lock — and when the snapshot was not prepared for
  this direction (another direction, or none recorded): re-run `prepare` with the same
  `--direction` you pass to `finish`.

`finish` runs every check through `completeness_guard` and additionally refuses to pass if
the context lock could not be built from the source — so terminology is never silently
skipped. Always pass `--source` and `--direction` explicitly for a trustworthy gate.
It also blocks an output that is not a translation (`untranslated` violations). Preserved
spans — fenced and inline code, links, e-mail addresses, hashtags and mentions, link targets —
are excluded, and only when they come from the source verbatim: wrapping leftover text in code
or a link target does not buy an exemption.

- **CN → EN**: every run of Chinese left in the output is one violation, however many
  English card names surround it — so Chinese player IDs are romanized (pinyin or their
  usual Latin form), not kept. Beyond 30 runs the rest are summed up in one entry.
- **EN → CN**: no Chinese at all plus English prose (a lowercase word of 4+ letters, or in a
  sentence a common reply opener or a short function word: `Thanks.` / `My bad.`; abbreviations,
  bare names and short slang like `gg wp` may stay), or English dominating a long output. A
  name, event, version or score followed by a full stop (`Krentabol.` / `Season 12.`) passes.
- **Either direction**: a verbatim copy of the source, unless the source is nothing but
  IDs, numbers or kept slang.

The machine-checkable rules behind `finish` live in `references/phase_c_checklist.md`.

#### If `finish` is BLOCKED — the re-translate loop (agent-driven)

`finish` calls **no LLM** and never touches your translation file. (After a
genuine PASS it runs `learn.py --auto`, which appends newly discovered terms to
the gitignored auto buffer `references/pending_terms.auto.md` — nothing else is
written; `learn.py --commit` later merges the buffer into the local
`pending_terms.md` review inbox.) When it reports `BLOCKED`, the agent
drives the fix loop from the violation list. Entries come in two shapes:
**term_authority** entries carry `term`, `expected_official`, `severity`, and
`offending_quote` (the locatable snippet; empty for "missing" — the term was dropped,
so add it); **terminology / residue / phase_c** entries carry `category`, `severity`,
and a `message` that names the term and the correct rendering inline
(e.g. `English residue: 「Regis: Bloodlust」→ 「雷吉斯：血欲化身」`). Read whichever
field is present — do not key on `expected_official` alone or you will skip
residue-class violations. An `untranslated` entry (`中文原文留在了英文译文里` /
`译文仍是英文` / `译文与原文一字不差`) is not a term fix: the output is not a
translation — re-translate it into the target language (for CN → EN, romanize or
translate any Chinese left in the output). Each leftover run of Chinese is its own entry;
do not wrap leftovers in code or link targets, the gate only honours preserved spans that
come from the source.

1. Read `violations` from the `finish` JSON (or the `[BLOCKED]` lines). The list is
   always complete and deduped — one entry per independent problem, each carrying
   the fix to apply (structured field or inline in `message`).
2. For each violation, open the translation, jump to `offending_quote`, and re-render
   that segment using `expected_official`.
3. Save the file and re-run `finish`.
4. Repeat until `all_passed`, **up to 3 rounds**. If still `BLOCKED` after 3 rounds,
   stop and hand the translation to a human — **never finalize while `BLOCKED`**.

`finish` compares each BLOCKED round against the previous one (baseline next to
the source: `<source>.gate.json`). A `[REGRESS]` section means the edit introduced
violations that were not there before — fix or revert those first. After a full
rewrite rather than a spot fix, re-run with `--fresh` to start a new baseline.

`translate.py` is deterministic glue; all re-translation is done by the agent / human.

---

## Quick Reference

The pack's **Term Lock Table** lists the terms `prepare` found in this article, and
`python3 scripts/lookup.py "<word>" --plain` answers anything else. The reference
tables under `references/` are what `prepare` reads; you do not need to open them.

Two sayings the lock table misses, so `finish` does not check them: `disloyal`
is in no reference table, and `inspire` is in `keywords_map.md` only as
`inspired`. Use these renderings:

| English | Chinese |
|---------|---------|
| disloyal | 不忠 |
| inspire | 激励 |

昆特先后手用「硬币」术语表达，中文里「硬币」与「先手/后手」两套说法互通：**蓝币 = 先手、红币 = 后手**。原文写 blue coin / red coin 时照锁表译「蓝币 / 红币」；写 "going first" / "going second" 这类不带硬币的说法时，中文按语境用「先手 / 后手」（叙述更自然）。
