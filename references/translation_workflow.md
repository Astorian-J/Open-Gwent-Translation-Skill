# Translation Workflow Detail (翻译流程详解)

> This file contains the detailed step-by-step translation workflow.
> The main SKILL.md references this file for agents who need in-depth guidance.
> Most agents only need the two commands in SKILL.md.

---

## Step 0: Context Setup

The pack carries the article's date and type and the style rules for the
direction. What helps beyond it is reading the whole source before translating
(the pack's Context & Expression section), not loading more files.

1. **Article date/version**: Check the article's publication date or expansion reference
   - Pre-2020: Base game cards only (11xxxx-16xxxx prefixes)
   - 2020-2021: Include 202xxx cards (Master Mirror, Witcher)
   - Post-2021: All cards including 203xxx (Black Sun onwards)
   - See `references/version_map.md` for full timeline

2. **Article type**: Meta report, BC proposal, card analysis, patch notes?
   - Meta reports: Casual tone, community slang OK
   - BC proposals: Semi-formal, precise terminology
   - Card analysis: Technical, detailed mechanics

## Step 1: References

Open nothing before translating. `translate.py prepare` has already read the
reference tables the gate uses for this article and put what the translation
needs into the pack: the term lock table, ambiguous names, official effect text
and slang hints. The pack is your reference for one article, and
`card_names_4lang.json` alone is about 200 KB.

Three files `prepare` does not read are optional background — worked examples
of the rules, not something to load up front: `common_pitfalls.md`,
`style_reference.md`, `style_fingerprint.md`. Open one only when you need an
example for a rule.

A name the pack does not cover: `python scripts/lookup.py "<name>" --plain`
(what the pack's term rule says). Nothing else to load.

## Step 2: Build Context Lock (for long articles)

For articles longer than 5 paragraphs, build a terminology lock table:

1. Scan source text for proper nouns (card names, abilities, abbreviations)
2. For each term, look up in references and decide translation
3. Record in mental lock table: "Term" → "翻译" (locked for this article)
4. Subsequent mentions MUST use the same translation

**This is done automatically by `translate.py prepare` (which runs `auto_pipeline.py pre`).**
Pass the task's direction as `--direction encn` (EN→CN) or `--direction cnen` (CN→EN): it is
required on every command and selects which side of the source is extracted (English card
names vs. Chinese ones). It is never inferred from the text, so a Chinese source full of
English card names is still locked from the Chinese side for a CN→EN task.
If you need to manually edit the lock table:
```bash
python scripts/context_lock.py add "English Term" "中文翻译" --lock /tmp/lock.json
```

## Step 3: Preserve Formatting (for formatted articles)

If the source has Markdown/HTML formatting, follow the pack's
**Markdown Format Preservation** section: translate line-by-line keeping
headings/lists/tables/quotes and their markers 1:1 — only translate the text
inside the markers.

`format_skeleton.py` is a **standalone** structure extract/restore tool
(it is no longer run by `translate.py prepare`). Use it only when you
manually extracted a skeleton and need to restore translated chunks back
into the original structure:
```bash
python scripts/format_skeleton.py restore /tmp/skeleton.json translated_chunks.txt --output result.md
```

## Step 4: Terminology Check

**For EN → CN**: Check against correction_guide.md.

| Wrong | Right | Context |
|-------|-------|---------|
| 费/费用/消耗 (formal) | 人口 | provision in deck-building |
| 出场率 | 登场率 | play rate |
| 惩罚卡牌 | 解场卡 | removal card |
| 修血 | 蹭血 | ping damage |
| 站住/存活 | 撑过 | survive |
| 力量/强度 | 战力 | power |

**For CN → EN**: Check against reverse_terminology_map.md.

| Wrong | Right | Context |
|-------|-------|---------|
| cost/fee (deck-building) | provision | 人口 → provision |
| appearance rate | play rate | 登场率 → play rate |
| penalty card | removal card | 解场卡 → removal card |
| health damage | ping damage | 蹭血 → ping damage |
| stand/survive | survive / last through | 撑过 → survive |
| strength | power | 战力 → power |

Exceptions:
- EN → CN: "synergy" → 协同配合 (technical), 康博 (card review), 配合 (general)
- CN → EN: "康博" → combo (casual), synergy (technical)

## Step 5: Number Format Check

**EN → CN**:
- "X for Y" format: X = power, Y = provision
- Output: "Y人口X战力" (e.g., "6 for 5" → "5人口6战力")
- Never mix: formal provision always 人口, never 费

**CN → EN**:
- "Y人口X战力" format: Y = provision, X = power
- Output: "X for Y" (e.g., "5人口6战力" → "6 for 5")
- Use "provision" in formal, "cost" only for SY Tribute context

## Step 6: Output

Present the final translation. If user provided their own translation,
first output analysis, then the corrected version.

Save the final translation to a file before running `translate.py finish`.
Work in a scratch directory OUTSIDE the skill directory (e.g., the article's
own folder or /tmp) — translation working files must not accumulate in the
skill installation.

## Step 7: Learn (Self-Evolution)

Learning is automatic: `translate.py finish` runs `learn.py --auto` after a PASS,
which scans the source for terms missing from the reference database. Do not
scan the source or search the reference files for them yourself.

1. **Record to pending buffer**:
   - `learn.py --auto` writes discoveries to the gitignored auto buffer
     `references/pending_terms.auto.md` (never the review inbox directly)
   - `python scripts/learn.py --commit` merges the buffer into the local
     `references/pending_terms.md` review inbox (gitignored runtime data;
     installs/updates never touch it)
   - Format: the entry template in that file's header
   - Mark confidence as `low` until verified

2. **Suggest to user** (brief, at end of response):
   - "本次翻译中发现 X 个新术语已记录到 auto buffer，用 learn.py --commit 并入 pending_terms.md 后请审核移入正式库"

**Important**: Never write directly to the confirmed reference files.
`--auto` only ever writes the auto buffer; only `--commit` (or a human)
moves entries into `pending_terms.md`; only human verification moves them
into the confirmed reference files.

Only run the learning script manually if the pipeline was skipped:
```bash
python scripts/learn.py source.txt --auto   # discover → auto buffer
python scripts/learn.py --commit            # buffer → local review inbox
```

## Special Modes

### Diff Review Mode (审校差异模式)

When user provides their own translation for review:

1. Do NOT retranslate from scratch
2. Run a structured diff analysis:
   - Check terminology against correction_guide.md
   - Check numbers are preserved and not reversed
   - Check for omissions (key terms from source missing in translation)
   - Check for additions (information not in source)
   - Check tone consistency

To use the diff review script (`--direction` is the direction of the reviewed
pair and is required; the built-in checks above are written for EN→CN, for
CN→EN the terminology checker's result carries the review):
```bash
python scripts/diff_review.py source.txt user_translation.txt --direction encn --output report.md
```

Output format: grouped by severity (high/medium/low), with specific suggestions.

### Back-Translation Validation (回译验证)

For critical translations (e.g., official announcements):

1. After finalizing Chinese translation, translate it back to English
2. Compare back-translation with original for semantic drift
3. Flag: missing key information, wrong numbers, reversed causality

To use the back-translation script:
```bash
# Step 1: Back-translate Chinese to English (via LLM)
# Step 2: Compare
python scripts/backtranslate.py source.txt translated.txt backtranslated.txt
```
