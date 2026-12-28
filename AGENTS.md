# Agent Interface

This document describes how any AI agent can use the Gwent translation skill.
The interface is purely mechanical: commands, arguments, exit codes, and JSON
schemas. No Claude Code-specific knowledge is required.

## 你现在的任务 / Your Task Now

**本 skill 一被调用 = 你现在要做昆特牌（Gwent）翻译。**
不是聊天、不是分析、不是总结——是翻译。
**This skill being loaded means: TRANSLATE Gwent text now — not chat, not analyze, not summarize.**

立刻做三件事 / Do this right now:

1. **拿到要翻译的内容** — 用户已贴在对话里；若没有，主动问「把要翻译的昆特牌文章发给我」
2. **判断方向** — 英文→中文 (`encn`) 还是 中文→英文 (`cnen`)，并作为 `--direction` 传给 `prepare` 和 `finish`
3. **走流程** — `translate.py prepare` → 翻译 → `translate.py finish`（见下方 Quick Start）

> 只要用户贴了昆特牌相关的中文或英文，哪怕没明说「翻译」，默认就是要翻译，直接开干。
> If the user posts Gwent text in either language without explicit instruction, default to translating it.
>
> The agent decides the direction and states it with `--direction`; the scripts never
> infer it (see Global Conventions). The user's stated target language wins; otherwise
> translate into the other language.

## Quick Start

```bash
# 1. Prepare — build and print the translation pack (locked terms, official effects, style rules)
python3 scripts/translate.py prepare source.md --direction encn

# 2. Translate using the printed pack (also saved as source.pack.md) — the only LLM step, performed by the agent

# 3. Finish — hard gate; the translation is NOT final until this PASSes
python3 scripts/translate.py finish translated.txt --source source.md --direction encn

# One-shot wrappers:
#   run = prepare + prints the exact finish command (paths pre-resolved);
#   with --translated it gates the file right after prepare
python3 scripts/translate.py run source.md --direction encn
#   finish --lite = chat-length content gate (skips the Phase C checklist, learn,
#   effect audit; terminology / residue / untranslated output / term-authority gate,
#   and so do check_translation's numeral, passive-voice, parenthesis and
#   abbreviation rules)
python3 scripts/translate.py finish translated.txt --source source.md --direction encn --lite
```

> `translate.py` is the ONLY entry point. `auto_pipeline.py`, `phase_c_check.py`,
> `term_enforcer.py`, and `completeness_guard.py` are now **internal steps** of
> `translate.py` — do NOT run them manually. Their JSON schemas are documented
> below only for programmatic / advanced inspection of intermediate output.

## Installation

No installation step is required beyond cloning the repository. All scripts
live in `scripts/` and read reference data from `references/`. Run them from
the project root.

Requirements:
- Python 3.10 or later
- No third-party dependencies (stdlib only)

## Translation Workflow

A complete translation goes through `translate.py` — a two-command deterministic
pipeline. The agent drives only the translation step in between; everything else
is deterministic code. Do NOT run `auto_pipeline`, `phase_c_check`, `term_enforcer`,
or `completeness_guard` manually — they are internal steps of `translate.py` now.

| Step | Command | Who runs it |
|------|---------|-------------|
| 1. Prepare | `translate.py prepare source.md --direction encn` | `translate.py` (deterministic; internally calls `auto_pipeline pre`) |
| 2. Translate | Agent reads the pack `prepare` printed, translates the full source, saves to `translated.txt` | Agent (the only LLM step) |
| 3. Finish | `translate.py finish translated.txt --source source.md --direction encn` | `translate.py` (deterministic gate; internally runs `completeness_guard` + `learn`; add `--lite` for chat-length content) |
| 0. (optional) Run | `translate.py run source.md --direction encn [--translated out.txt]` | `translate.py` (prepare + exact finish command; with `--translated`, prepare + finish in one shot) |

### Finish extras (repair-loop tracking)

Each BLOCKED round is fingerprinted to `<source>.gate.json`; the next BLOCKED
round against the same source reports `repair_tracking` (`fixed_count` /
`regressed_count` + the regressed entries). A `[REGRESS]` section means the edit
introduced violations absent last round — fix or revert those first. `--fresh`
starts a new baseline (use after a full rewrite). PASS clears the baseline.
Baseline tracking keys on the source and the gate mode (`full` vs `lite`), so
renamed outputs and mixed modes never compare against the wrong round.

`prepare` snapshots its term lock as `<source>.lock.json` next to the pack;
`finish` reuses that snapshot (`lock_reused` in the JSON) and BLOCKS if the
source changed since `prepare` (`--allow-source-changed` rebuilds instead) or if
the snapshot was not prepared for this direction — another direction, or no
direction recorded (it predates explicit directions, or was built by hand).
Neither case can be bypassed: re-run `prepare` with the same `--direction`.
The finish JSON also carries `effect_check` — an INFORMATIONAL count of
source-mentioned cards whose official ability text was not copied verbatim
(never affects the exit code).

`finish` also blocks an output that is not a translation (`untranslated`
violations, in both `--lite` and full mode). Preserved spans — fenced and inline
code, links, e-mail addresses, hashtags and mentions, Markdown link targets —
are excluded, and with the source at hand only when they occur in it verbatim:
the format rules keep them as the source has them, so a span the translator
wrapped around leftover text is judged like any other text.

- CN→EN: every run of Chinese left in the output is one violation, however
  many English card names surround it — so Chinese player IDs are romanized
  (pinyin or their usual Latin form), not kept. One violation per run keeps the
  messages stable while the others are fixed, so the repair loop shows progress
  instead of regressions. Beyond 30 runs only the first 30 are listed and the
  rest are summed up in one count-free entry, so a whole untranslated article
  does not flood the context.
- EN→CN: no Chinese at all plus English prose — a lowercase word of 4+
  letters, or in a sentence a common reply opener (`Thanks.` / `Cheers.`) or a
  short function word (`My bad.` / `How are you.`); abbreviations, bare names
  and short slang like `gg wp` may stay — or English dominating a long output.
  A name, event, version or score followed by a full stop (`Krentabol.` /
  `Gwent Masters.` / `Season 12.` / `Lerio2 vs Krentabol.`) is not prose and
  passes.
- Either direction: a verbatim copy of the source, unless the source is nothing
  but IDs, numbers or kept slang.

Known gaps of this rule on EN→CN. Not caught: a reply made only of capitalized
or very short words that neither starts with a common reply opener nor holds a
short function word — with or without a full stop (`Nice try`, `BRACE YOURSELVES`,
`Disconnected.`, `Crashed.`) — and an output with a little Chinese around
untranslated English. Falsely caught in an output without any Chinese: bare
lowercase names (`kappa pride`), bare domains with neither a scheme nor `www.`
(`playgwent.com/decks`), names built from common reply words (`Nice Guy.`), and
a name, expansion or date that holds a short function word once a full stop
follows (`Way of the Witcher.` / `Price of Power.` / `May 5.` / `Best of 3.`).

`finish` returns `PASS` (finalize) or `BLOCKED` (fix and re-run, up to 3 rounds,
never finalize while BLOCKED). See `SKILL.md` Step 3 for the agent-driven
re-translate loop on BLOCKED.

## Global Conventions

- All scripts but the three card-data build scripts accept an optional `--json`
  flag, with two exceptions: `translate.py run` takes none, and `auto_pipeline pre`
  prints a JSON envelope and nothing else.
- Without `--json`, output is human-readable text for terminals and logs.
- With `--json`, output is a single JSON object to stdout.
- Exit codes: `0` = success, `1` = failure or blocked — both emit the JSON
  envelope with `--json`; `2` = invalid arguments (argparse, e.g. a missing
  `--direction`) — reported on stderr, with no JSON envelope.
- For exit codes 0 and 1, the envelope emitted with `--json` is always:

```json
{
  "success": true,
  "exit_code": 0,
  "data": { ... },
  "errors": []
}
```

- **Translation direction**: `--direction {encn,cnen}` is a REQUIRED argument on
  every command that extracts or checks terms — `translate.py prepare /
  finish / run`, `auto_pipeline pre`, `context_lock build`, `term_enforcer`,
  `check_translation`, `phase_c_check`, `completeness_guard`. `encn` = EN→CN, `cnen` = CN→EN. It is the task's own direction,
  decided by the agent from the request, and is never inferred from the text:
  mixed Chinese/English Gwent text defeats any heuristic, and a wrong direction
  makes the pack, the lock and the gate all push the translation toward the wrong
  language. Omitting it is an argument error (exit code 2). Pass the same value
  to `prepare` and `finish`; `finish` refuses a snapshot prepared for another
  direction, and one that records no direction (made before directions were
  recorded, or built by hand) — re-run `prepare`. The direction used is reported
  in each command's JSON output (`direction`).

## Script Reference

### `auto_pipeline.py`

Pre-translation preprocessing. It prints a JSON envelope and nothing else: there is
no human-readable mode and no `--json` flag.

#### `pre`

```bash
python3 scripts/auto_pipeline.py pre source.md --direction encn
```

- `--direction`: REQUIRED. Translation direction, `encn` (EN→CN) or `cnen`
  (CN→EN). Selects how the source is extracted for the lock: English card
  names/terms for `encn`, Chinese ones for `cnen`. Never inferred from the text.
- `--verbose-terms`: emit the FULL `card_references` / `locked_terms` /
  `ambiguous_terms` / `pending_terms` lists. By default the envelope carries complete
  counts plus a top-5 sample of each big list (so a card-heavy article cannot
  flood agent context); if you need every locked term, pass this flag or read
  the lock file at `lock_path`.

JSON data:

```json
{
  "command": "pre",
  "source": "source.md",
  "direction": "encn",
  "lock_built": true,
  "lock_path": "/tmp/lock.json",
  "card_references_found": 12,
  "card_references": [
    {"english": "Geralt: Igni", "chinese": "杰洛特：伊格尼法印"}
  ],
  "slang_hints": [
    {"english": "on steroids", "intended_cn": "加强版/打了鸡血版", "literal_forbidden": "类固醇", "note": "hyperbole"}
  ],
  "slang_hints_total": 1,
  "lookalikes": [
    {
      "english": "Melitele",
      "chinese": "梅里泰莉",
      "type": "Unit",
      "others": [
        {"english": "Temple of Melitele", "chinese": "梅里泰莉神庙：众祷 / 梅里泰莉神庙：朝圣", "type": "Artifact"}
      ]
    }
  ],
  "term_authority": {
    "locked_count": 45,
    "ambiguous_count": 3,
    "pending_count": 2,
    "locked_terms": [
      {
        "canonical_en": "Off the Books",
        "chinese": "黑市买卖"
      }
    ],
    "ambiguous_terms": [
      {
        "extracted": "Geralt",
        "canonical_en": "Geralt",
        "type": "ambiguous",
        "source_ref": "ambiguous_names.md",
        "variants": [
          {"en": "Geralt: Igni", "cn": "杰洛特：伊格尼法印"}
        ]
      }
    ],
    "pending_terms": []
  }
}
```

The `term_authority` block is the **mandatory translation reference** for this
article. Agents must use the provided `chinese` values for all `locked_terms`
and must disambiguate all `ambiguous_terms` with a full subtitle variant.

`lookalikes` are the look-alike cards of the article (see
`_shared.lookalike_hints`): one row per card the source names whose English
name other official cards hold as whole words, and those of them the source
does not name. They are different cards, and the type is what tells them
apart — the unit 梅里泰莉 and the artifact 梅里泰莉神庙. The lock row alone
says `Melitele | 梅里泰莉` and nothing about the Temple; the pack puts this
list in its own section (`translate.py build_pack`). Versions of one ambiguous
base the source does not name are one entry, under the base's English name.
Two kinds of card are left out of the list: one the source mentions in a
spelling the lock does not take (crow messenger, lowercase), and one a deck
name of the lock holds (`_covered_by_deck_names`: Golden Nekker by GN deck,
黄金孽鬼像卡组) — the lock has the translator write that name, card and all.

### `check_translation.py`

Detailed terminology checker. Direction-aware: for EN->CN output it runs the
full terminology check set and reports English residue; for CN->EN output it
reports Chinese residue instead. The direction is the task's own, passed with
the required `--direction`. A source file (or pre-built lock) supplies the
lock (`load_lock`): its Chinese phrases for the ambiguous-name check, its
cards for the wrong-card check, and it enables the source-aware structure
checks. Term authority is not checked here: the gate
(`completeness_guard.py`) runs `term_enforcer.py` once, in its `term_authority`
check, for both directions. Old names (outdated card names and typos, from
`card_overrides.md` and `cn_fuzzy_fixes.md`) are reported only where they stand
on their own (`_shared.stands_alone`): 怀柔 inside the card 怀柔兼济 and 夜宴
inside 女巫夜宴 are those cards. Forbidden terms (correction_guide.md, section 1)
are not reported inside official card names (`blank_chinese_card_names`): the
力量 in 巨人力量腰带 is part of the name. Nor where the match shares a
character with the wording that replaces it (`_overlaps_replacement`):
抽滤牌组 already says 抽滤. Nor is any official ability sentence quoted word
for word read by a check that scans the translation for a literal string
(`blank_official_abilities`, every sentence of `effect_text.json` of four
characters or more): forbidden terms, outdated card names, ambiguous names,
Chinese numerals, passive voice, parentheses, the colon, typos and homophones
here, and in `phase_c_check.py` every pattern rule but `encn-09`. The colon
is judged by its own position (`in_official_text`), not by blanking first:
a colon inside an official sentence is the sentence's own, one right after
a quotation is the translator's. `encn-09` reads the text with the card
names still in it (a wrong colon form inside a card name, 希里:新星, is
what it reports). Only a word-for-word copy is official text, spaces and
line breaks included: one character of the translator's own and the
sentence is judged again. The colon rule (`english_colon`) reports a
half-width colon after Chinese characters when a space, the end of the
line, a non-ASCII character or an ASCII double quote follows it. CN→EN output has no colon rule
here: that one is the Phase C rule `cnen-05`, which `finish --lite` skips.

With the lock of the source the checker reports a **wrong card**, in either
direction and under `finish --lite` too (`_shared.wrong_lookalike_cards`).
Look-alike cards are different official cards whose English name holds another
card's name as whole words: Melitele (the unit 梅里泰莉) inside Temple of
Melitele: Congregation (the artifact 梅里泰莉神庙：众祷), Nekker inside Golden
Nekker, Knight-Errant inside Toussaintois Knight-Errant. A `Base: subtitle`
form of a card is not one — that is an ambiguous name. The relation is derived
from the card table when first used (`_shared.lookalike_cards`); there is no
file to keep in step. The source says `Melitele` and the translation wrote
梅里泰莉神庙：

```
wrong card: 「梅里泰莉神庙」→ 「梅里泰莉」 — 「梅里泰莉神庙」 is Temple of Melitele (神器), which the source does not name. The source says Melitele = 「梅里泰莉」 (单位): a different card
```

What the source names is read from its lock (`cards_named_in_lock`) and, where
the source is at hand, from the source itself. A card the lock holds by a
version, by its base or by an abbreviation is named, and so is one the source
writes in a spelling the lock does not take — crow messenger, lowercase; gn,
a lowercase abbreviation that stands as a word of its own (`_not_in_source`;
the lock takes a name only as the table spells it, save where it is the
game's own, below). Only a card that is in neither is reported. An
abbreviation written inside Chinese — a Han character beside it, a run of
whitespace aside — is not read there: whether that names a deck (GN卡组, GN
卡组) or not (GN很强) is in no table, and the source says what its lock says.
It is a word of its own only where no Han character stands on either side
that way: GN，孽鬼也强 names the card, 孽鬼和 GN，都很强 does not. The shorter card, the one the source is said to name, has to be one
the source writes by name — as the card table spells it, in its regular
plural or possessive, or by a known alias or abbreviation (`_names_its_card`);
a misspelt name the lock guessed at is no ground for "the source says".

A card whose name is the game's own is locked from a lowercase mention too
(owner's ruling, 2026-12-27: 小写也要认): the 15 look-alike cards of
`_shared.LOWERCASE_CARD_NAMES` — melitele, nekker, sihil, ciri, ard feainn,
the witcher-school cards — and every card and deck named with one of them,
masterful sihil, nekker warrior, melitele deck (`TermAuthority.get_all_for_text`
and `lookup_names`). Nothing else are they the names of, which is what sets
them apart from the other 29 look-alike cards, ordinary words (scout, siege,
congregation). They are locked as the table's spelling of them is: in the
lock table of the pack, their official Chinese required, a look-alike card
reported. A name inside a longer name is not locked on its own, as for any
card (`_drop_subsumed`): melitele deck is the deck, nekker warrior that card.

A name glued into an address, a handle, a tag or an identifier is not a
mention of the card, whatever its case: the lock builder blanks those before
it reads the text (`_without_glued_names`, positions kept) — u/melitele_fan,
#Nekker, sihil2026, …/melitele-guide. A translation copies them as they are.
Nekker/Melitele is two names. An underscore glues the name into an
identifier only with a letter or a digit beyond it — before the name, with a
tag's # or a mention's @ as well: _Nekker_ is Markdown emphasis, and the name
is a word of its own; #_Nekker_ is a tag.

A deck name that holds a card's name does not make the source name that card:
GN deck is 黄金孽鬼像卡组, but a translation that then writes 黄金孽鬼像 as a
card of its own has named a card the source never did. Nor is a name the
translation shows only inside a longer known name the translation naming the
card — 黄金孽鬼像 in 黄金孽鬼像卡组, Golden Nekker in Golden Nekker Movement
(`stands_alone`, `_first_outside`); the term lock judges those, and a chain of
look-alike cards is reported once, for the card that stands in the text.

An ambiguous base written alone (梅里泰莉神庙) is a wrong card only where the
source names none of that base's versions. Where it names one, the text has a
version to pick and the ambiguous-name check says so; only in the first case
does that check leave the base to this one, its advice there — pick a version
of that card — being what would send the translation further from a source
that never names the card.

EN→CN reads the translation without the official ability sentences quoted
word for word (they name cards). CN→EN reads the English as a translation
writes a name (`_card_written`): the words that are the shorter card's own as
the table spells them (Melitele, Nekker), the other words in any case, each
word with its regular plural and an optional possessive, and any spacing after
a colon — the temple of Melitele, Temples of Melitele, Letho:Kingslayer. The
term lock is satisfied by the word Melitele inside each of them, so this is
what reports them. A phrase with the shorter card's words in lowercase is the
ordinary phrase, not the card — offering to the sea, amphibious assault,
siege towers — which is the table's own rule for a lowercase name, on the one
part that cannot be an ordinary phrase.

Limits are known. A card name in lowercase locks nothing but where its name
is the game's own, as above: scout, siege tower and congregation decks are
the words, and nothing is locked, listed or reported for them; so is a deck
name that holds none of the 15 names (temple deck locks nothing, Temple deck
does). A misspelt name in the source is not locked either. And where the
source names one version of the longer card, a translation that writes the
base for the shorter card elsewhere (「梅里泰莉和梅里泰莉神庙」 for Melitele and
Temple of Melitele: Congregation) gets the ambiguous-name advice, not a wrong
card: the source does name the longer card. A look-alike card whose shorter
card's words the English text does not spell as the table has them (The
Temple of melitele, Golden nekker, TEMPLE OF MELITELE) is not reported, by
the rule above.

```bash
python3 scripts/check_translation.py translated.txt --direction encn --json
python3 scripts/check_translation.py translated.txt --source source.md --direction encn --json
python3 scripts/check_translation.py translated.txt --direction cnen --json
```

JSON data:

```json
{
  "direction": "encn",
  "issue_count": 5,
  "warning_count": 1,
  "auto_fixable_count": 2,
  "auto_fixed_count": 0,
  "issues": [
    {
      "category": "provision_mix",
      "severity": "error",
      "message": "provision mix: 「12费换8战力」→ should be 「12人口换8战力」"
    }
  ],
  "warnings": [
    {
      "category": "slang_not_preserved",
      "severity": "warning",
      "message": "slang not preserved: source「on steroids」→ expected one of ['加强版', '打了鸡血版'] (avoid literal「类固醇」)"
    }
  ]
}
```

Issue categories include: `provision_mix`, `identical_numbers`,
`forbidden_term`, `outdated_card_name`, `wrong_card`, `ambiguous_name`,
`chinese_numerals`, `passive_voice`, `english_parentheses`, `english_colon`,
`abbreviation`, `typo`, `homophone`, `deck_abbreviation`, `english_residue`,
`chinese_residue`, `untranslated`.

`untranslated` fires in both directions (and under `finish --lite`) when the
output is not a translation — the reverse check of `--direction`: given the
direction, does the output actually read as the target language? The exact
rules are listed under "Finish extras" above.

### `phase_c_check.py`

Runs the structured Phase C self-check rules from
`references/phase_c_checklist.md`.

```bash
python3 scripts/phase_c_check.py translated.txt --direction encn --json
python3 scripts/phase_c_check.py translated.txt --source source.md --direction encn --json
```

`--direction` is required. Choices: `encn` (EN→CN), `cnen` (CN→EN).
Rule `encn-10` (locked terms used consistently) is not checked here: the
`completeness_guard.py` gate runs `term_enforcer.py` once, in its `term_authority`
check; this script reports the rule as a manual note.

JSON data:

```json
{
  "direction": "encn",
  "automated_failed": 2,
  "automated_issues": [
    {"rule_id": "encn-01", "message": "forbidden provision term: ..."}
  ],
  "manual_warning_count": 2,
  "manual_warnings": [
    {"rule_id": "encn-07", "description": "Abbreviations expanded on first use", "message": "..."}
  ],
  "ready": false
}
```

### `completeness_guard.py`

Final check. Combines terminology, residue, Phase C, and term authority checks.
Direction-aware: the required `--direction` is the task's own and is passed
unchanged to every downstream check, so the gate can never verify one language
here and another elsewhere. The residue check looks for English residue (EN→CN)
or Chinese residue (CN→EN); term authority enforcement runs in BOTH directions
(EN→CN asserts the official Chinese appears in the Chinese translation, CN→EN
asserts the official English appears in the English translation). The
`term_authority` check carries a `status` field: `ran` (executed), `skipped`
(no `--source`/lock provided; not run), or `error` (the check itself raised).

```bash
python3 scripts/completeness_guard.py translated.txt --direction encn --json
python3 scripts/completeness_guard.py translated.txt --source source.md --direction encn --json
python3 scripts/completeness_guard.py translated.txt --source source.md --direction cnen --json
```

The `--source` flag is required for the `term_authority` check; without it,
term authority enforcement is skipped.

JSON data:

```json
{
  "direction": "encn",
  "all_passed": false,
  "blocked": true,
  "checks": [
    {"name": "file_exists", "passed": true, "issue_count": 0, "message": "..."},
    {"name": "terminology", "passed": false, "issue_count": 3, "message": "..."},
    {"name": "residue_scan", "passed": true, "issue_count": 0, "message": "..."},
    {"name": "phase_c", "passed": false, "issue_count": 1, "message": "..."},
    {"name": "term_authority", "passed": false, "issue_count": 2, "status": "ran", "message": "..."}
  ]
}
```

### `term_enforcer.py`

Term authority enforcement. Validates that locked terms from the pre-translation
phase are correctly used in the translation. The required `--direction` selects
which side is enforced — the official Chinese for `encn`, the official English
for `cnen` — and is the same value the rest of the run received. With `--source`
it also selects how the lock is built.

```bash
python3 scripts/term_enforcer.py translated.txt --lock lock.json --direction encn --json
python3 scripts/term_enforcer.py translated.txt --source source.md --direction cnen --json
```

JSON data:

```json
{
  "violation_count": 2,
  "violations": [
    {
      "term": "Off the Books",
      "canonical_en": "Off the Books",
      "expected_cn": "黑市买卖",
      "found_in_translation": "OTB",
      "issue_type": "term_left_untranslated",
      "context": "...",
      "severity": "error"
    }
  ],
  "pass_count": 43,
  "locked_terms_checked": 45,
  "direction": "encn"
}
```

Issue types:
- `term_left_untranslated`: English term, abbreviation, or alias left in the target text.
- `term_missing_or_literal`: Locked term is absent or possibly translated with an unrecognized phrase.
- `ambiguous_not_disambiguated`: Ambiguous base name used without specifying the variant.

A locked Chinese name counts as present when the translation reads it as one
string. Two things do not break that reading: an English gloss in brackets
inside the name, with or without spaces around it (黄金孽鬼像（GN）卡组 and
黄金孽鬼像 (GN) 卡组 read as 黄金孽鬼像卡组) and the separator
dot typed either way (弗农·罗契, 伊瓦‧邪眼). Brackets holding Chinese are part
of the name (赤诚黑市（带剧情）).

A card's or a faction's abbreviation never stays in the Chinese (GN, NR). It
is reported once per abbreviation, wherever it sits — glued to Chinese
(GN卡组, 两张GN) or inside a locked deck name (GN decks, NR Devotion Knights)
— and not only where the official Chinese is missing elsewhere. A gloss in
brackets after a Chinese name is no leftover (黄金孽鬼像（GN）卡组); neither
are the characters of a link, an address or a tag. GN is written 黄金孽鬼像,
or 孽鬼 xx where the source names a deck with it (in a deck name of the
table, or before a capitalized word, deck or "with": 孽鬼赏金, and the
nickname GN deck as 孽鬼卡组). A deck may carry the card's full name
(黄金孽鬼像卡组) or its short form (孽鬼卡组); the card's full name before a
deck word counts as naming a deck just as the abbreviation does (Golden
Nekker decks is 孽鬼卡组 as GN decks is). That holds for the whole article:
which GN named the card and which the deck cannot be told apart. Written on
its own, after a function word or a pronoun (孽鬼是, 孽鬼很强, 孽鬼的, 孽鬼比它强),
or cut short (孽鬼像), 孽鬼 is not a deck's name: it is the official Chinese of
the card Nekker and it shows Golden Nekker written short. After a conjunction
(雷蒂娅孽鬼和丹德里恩, 雷蒂娅孽鬼或丹德里恩) it is one deck in a list: neither
a deck's name nor a short form of the card. 和谐 and 同化 are deck words, not
和 and 同 (孽鬼和谐, 孽鬼同化). Where the translation shows it so, naming the
deck — with its short form or with the full name inside the longer deck name
— no longer vouches for the card; the card's own 黄金孽鬼像 has to stand
outside a deck name. The exception: the source also names Nekker, whose
Chinese is 孽鬼, so a bare 孽鬼 may be that card. A 孽鬼 directly followed by a
verb or an adjective (孽鬼贵, 孽鬼赢) reads as a deck's name; the gate cannot
tell those apart. BC and OP are not among them: one left in the Chinese is
judged like any other term, by whether the official Chinese appears.

A faction abbreviation that only occurs inside a deck name of the table
(Devotion Knights (NR), NR Devotion Knights, NR's Devotion Knights) or next
to an archetype of that faction, before or after it on the same line (Armor
spam (SK), SK Armor abuse, and Armor abuse (SK) as the quick tables spell it
— all are 互口岛) accepts that deck name's Chinese (赤诚骑士北, 互口岛) as
well as the faction's full name; one that also stands alone requires the full
name (北方领域 — 北方 and 群岛 on their own are not the full name). A card's
abbreviation is never widened that way: GN next to a deck name is the card.
An archetype is a row whose abbreviations column says "<faction> archetype",
whichever table registered the term; one of them is rain, the SK archetype.
Deck names the table spells in lowercase (knights nr) carry their faction
abbreviation the same way. A no-break space (U+00A0, U+202F) in pasted web
text counts as a space on the same line. The gap between an abbreviation
and a deck name never crosses a line break; a deck name of the table is
still found when it is itself hard-wrapped (NR\nDevotion Knights is NR
Devotion Knights).

### `health_check.py`

Verifies that the skill installation is complete and functional. It fails when the regression suite (`scripts/test_rebuild.py`) cannot run.

The README promises Python 3.10 or later. Before committing a change under `scripts/`, compile every script and run `scripts/test_rebuild.py` with the oldest supported Python as well as your default one (for example `uv python install 3.10`, then `python3.10 -B scripts/test_rebuild.py`). An interpreter newer than 3.11 accepts f-string expressions that 3.10 and 3.11 reject, and compiling alone does not show modules or names that exist only from 3.11 on.

```bash
python3 scripts/health_check.py --json
```

JSON data:

```json
{
  "pass_count": 32,
  "fail_count": 0,
  "warn_count": 0,
  "info_count": 4,
  "results": [
    {"status": "PASS", "message": "Correction rules: correction_guide.md"}
  ]
}
```

## Utility Scripts

The following scripts also support `--json` and can be used independently:

- `scripts/lookup.py` — Search reference files for a term.
- `scripts/context_lock.py` — Build the per-document terminology lock.
- `scripts/term_enforcer.py` — Enforce locked terms in a translation.
- `scripts/learn.py` — Discover new terms from the source text.

## Releases

One release per merged pull request (decided by the repository owner on 2026-12-22: version tags plus GitHub Releases, semantic versioning). Steps 1–3 are done inside the pull request that carries the change; steps 4–6 after it is merged.

1. Add a section `## vX.Y.Z — YYYY-MM-DD` at the top of `RELEASE_NOTES.md`, written for people who use the skill: what changed, what to watch for after updating, plus an English summary. Every statement must trace to a section of `references/changelog.md` — check it against the source and a fresh run before writing it.
2. Update the "What's new" section of all four READMEs: version, date and highlights, each written in its own language.
3. Version number (the repository owner's rule, 2026-12-26). Patch: bug fixes and small rule changes, including a gate check that starts reporting something it missed. Minor: a new feature — a new tier, a new command or option. Major: a removed command, subcommand or option, so that an old command no longer runs. When the owner names the version for a change, that number is used.
4. After the merge, fast-forward local `main` to the merge commit shown on the pull request page, then tag that commit and push the tag: `git tag -a vX.Y.Z -m "vX.Y.Z"` and `git push origin vX.Y.Z`. Pull requests here are merged with merge commits.
5. Publish the release from the new section only: `awk '/^## /{n++} n==1' RELEASE_NOTES.md | sed '1d' > /tmp/notes-vX.Y.Z.md`, drop its closing update-instructions subsection by hand (the page title already carries the version), then `gh release create vX.Y.Z --verify-tag --title "vX.Y.Z" --notes-file /tmp/notes-vX.Y.Z.md`. Open the Releases page afterwards and check the text and the commit the tag points to.
6. Deployment: `git pull` brings tags down by itself. After each pro clone is updated, `git -C <pro dir> describe --tags --exact-match` prints the installed version; it fails when the clone is not exactly on a tagged commit. lite and flash are plain file copies and carry no version.

## Reference Files

All translation rules and data live in `references/`:

- `phase_c_checklist.md` — Machine-checkable Phase C rules.
- `card_names_4lang.json` — Verified English↔Chinese card name mappings (build-time generated; see `card_overrides.md` for hand-maintained aliases/renamed).
- `terminology_map.md` — Core concept translations.
- `keywords_map.md` — Game keyword translations.
- `competitive_terms.md` — Community slang and deck names. A short deck nickname
  (GN deck, Eist Warriors) is locked wherever it sits in the source; a descriptive
  name (Traps with Mahakam Horn) is not locked and covers the cards named inside
  it, and so does one the article makes up on the spot (<term> with <card>:
  Patricidal Fury with Regis); the term in front of "with" is not locked on its
  own, the card after it is locked as anywhere else. "Abbreviations Inside Deck
  Names" says how a card's abbreviation is written at the start of a deck name
  (GN → 孽鬼). A name registered again by a later row keeps its first Chinese
  and type: that row adds only its aliases and abbreviations to the entry, but
  its own Chinese still becomes a known name and a CN->EN key. So no second
  row for a variant of a deck type — 罪行迪迦 is the type, 宝箱罪行迪迦 only
  a variant: a term's Chinese is not counted inside a longer known name, and
  the type would be absorbed inside its own variant — and none that carries
  another term's Chinese (cultist is 邪教徒; 火誓者 is firesworn). A second
  row is right only for another spelling of the same name: `siege nr` is
  registered once as `攻城北 / 围攻北` — the slash lets EN->CN take either —
  and once more per spelling, so that each becomes a known name and a CN->EN
  key. A row can also give a Chinese a second English: `Crimes | 罪行迪迦`
  merges into the existing `crimes` entry, whose Chinese stays 罪行, and
  adds Crimes to the English that CN->EN takes for 罪行迪迦 — so the row stays
  below the `crimes` row. A slashed cell lists several writings of one term:
  the string as a whole is no name and is not part of the absorb set, so a
  translation may copy the cell as written.
- `ambiguous_names.md` — One base name, several cards (the headings give the
  Chinese and the English of each base; `_shared.TermAuthority` reads both). A
  Chinese source that writes a base alone locks it ambiguous where the base is
  no card of its own and a shorter known name sits inside it: 「梅里泰莉神庙」
  holds the unit 梅里泰莉 and 「树人螳螂」 the keyword 树人, and longest-first
  matching used to lock those — the unit Melitele for the artifact Temple of
  Melitele. The base is a key of its own now and holds its versions, so either
  English version passes and the shorter card is blocked. Other bare bases
  lock as before: one that is a card of its own (雷吉斯) locks to that card,
  one with no shorter name inside (篡位者) locks nothing.
- The Chinese -> English lock (`_shared.TermAuthority.get_all_for_text_cn`)
  matches a name on its own only where it does not lie inside a longer name
  it took, at any occurrence of that name: 松鼠 inside 松鼠党, the second
  time the text has 松鼠党 as well as the first; 雷吉斯 and 鸣镝动怒 inside
  雷吉斯的鸣镝动怒, the old name of Regis: Bloodlust that
  `cn_fuzzy_fixes.md` corrects; 女海妖 inside 尖瞟女海妖, which the fuzzy
  pass finds. A key that overlaps a longer name taken only in part is part
  of it too (士兵 at the end of a second 陶森特游侠骑士). The fuzzy pass for
  card names misspelt in one character reads every all-hanzi window that is
  one character away from a card name of the same length, the window that
  explains the most characters first (a matched name's characters do not
  count); a window with an edge inside any name taken is not read
  (鹫学派猎魔人 is not a misspelt 猫学派猎魔人), nor is one that is a known
  name with one character more before or after it (和女海妖, 吸血鬼很), nor
  one written as it is in a part of a name with a separator in it
  (布洛克莱昂之怒 in 艾思娜：布洛克莱昂之怒 is not a misspelt
  布洛克莱昂之水). Each misspelt name found is a name taken. Where two card names are one
  character away from the same window, the one the tables list first is the
  card. Two keys that overlap only in part (金卡 and 赏金 in 大赏金卡组)
  keep the rule they always had: the one the tables list first is matched,
  the other only where it does not overlap its first occurrence.
- `correction_guide.md` — Mandatory terminology swaps.
- `common_pitfalls.md` — Common error patterns.
- `cn_fuzzy_fixes.md` — Chinese typo/abbreviation fixes. Chinese -> English takes a
  wrong->correct entry only where the old name stands on its own: 迪迦 inside the deck
  nicknames 大奖迪迦, 火誓者迪迦 is part of that name, not the faction nickname. An
  English key with one spelling only that ends with a faction abbreviation (jackpot sy,
  knights nr) locks Chinese -> English to the key and to the name before the
  abbreviation, so natural English (Knights is strong, Skellige Alchemy) passes; a name
  with several spellings keeps them as they are (互口岛 is not satisfied by the bare
  word armor). The fuzzy pass takes no window that is a known name and one more
  character for a card, whichever card it is near (吸血鬼很 is not 吸血鬼女, and 炼金岛士
  is not found as 炼金术士: only the 炼金岛 inside stays locked — translated as Alchemy,
  the sentence passes).

## Notes for Agent Implementers

- Do not finalize a translation while `completeness_guard.py` reports BLOCKED.
- Decide the direction from the request and pass the same
  `--direction {encn,cnen}` to every command. It is required and never
  inferred: a missing direction is an argument error, not a guess.
- Using the scripts as a library: the direction is a required argument there
  too — `check_translation(text, *, direction, ...)` takes it keyword-only, and
  `term_enforcer.enforce_terms(translated_path, lock, direction)`,
  `context_lock.build_lock(source_file, lock_file, direction)` and
  `_shared.build_lock_from_source(source, direction)` require it positionally.
  A value other than `encn` / `cnen` raises `ValueError`.
- `check_translation.check_translation(text, locked_phrases, *, direction,
  source_text=None, lock=None)` reports a wrong card only with `lock`, the
  context lock of the source (`load_lock(lock_path, source_path, direction)`);
  without one the check runs as it did before v1.0.6. `locked_phrases` is
  `extract_cn_variants(lock)`. Pass `source_text` too: the wrong-card check
  reads the source for a card it mentions in a spelling the lock does not take.
- Always pass `--source source.md` to `completeness_guard.py` so that term
  authority enforcement runs.
- Use the `term_authority.locked_terms` block from `auto_pipeline.py pre` as the
  mandatory translation reference; never translate those terms literally.
- `phase_c_check.py` returns `ready: true` when automated checks pass, but
  manual warnings may still require review.
- After a PASS, `translate.py finish` runs `learn.py --auto` (with
  `--from-lock <lock>` when the prepare snapshot was reused), which appends
  new terms — source-scan discoveries plus the lock's status=pending machine
  candidates (`from_lock_candidates`) — to the gitignored auto buffer
  `references/pending_terms.auto.md`.
  `learn.py --commit` merges the buffer into the local
  `references/pending_terms.md` review inbox (gitignored runtime data);
  committed entries are intended
  for verification and should not be silently promoted to reference files.
- The default (non-JSON) output is formatted for readability in terminals and
  logs; use `--json` when building deterministic tool pipelines.
