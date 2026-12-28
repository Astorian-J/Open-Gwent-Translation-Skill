# Gwent Translation Skill

**[English](README.md)** | [中文](README.zh-CN.md) | [Polski](README.pl.md) | [Русский](README.ru.md)

> Accurate bidirectional translation between English and Chinese for *Gwent: The Witcher Card Game* content — official card terminology, community deck names, slang, and a natural Bilibili-player tone. Works with any AI agent or human translator.
>
> **Unofficial fan work — not affiliated with or endorsed by CD PROJEKT RED.** Card ability text is fetched at build time from the public api.gwent.one and is NOT committed to this repo; see [NOTICE](NOTICE) for the full copyright / license boundary.

Machine translation of Gwent content breaks in predictable ways: official card names get translated literally, community deck nicknames become nonsense, English slang like "on steroids" or "sweet spot" turns into gibberish, and everything reads stiff. This toolkit fixes that with a three-layer pipeline that locks card data, guides rhetoric, and catches residue.

## Features

- **Bidirectional & direction-aware** — EN→CN with a Bilibili-player community tone (short punchy sentences, active voice); CN→EN into natural English that keeps community terms and never flags the English card names in its own output as residue. The direction is a required argument of every pipeline command (`--direction encn` / `cnen`) and drives the pack, the term lock and the gate; it is never inferred from the text.
- **1381 cards, locked verbatim** — Every card's official EN/CN name, category, attributes (rarity / faction), and ability text is loaded from CDPR's official data and enforced verbatim. Card info is never re-translated freely. Card data is fetched at install time (run `install.sh` or `scripts/build_effect_reference.py --fetch`); it is not committed to the repo — see NOTICE.
- **57 community deck names + 197 competitive terms** — The nicknames Chinese players actually use (大金北, 孽鬼跳松, 赤诚骑士北, 状态帝国...), not literal translations.
- **Untranslated output is blocked** — `finish` refuses an output that is not a translation: Chinese left in a CN→EN result, an EN→CN result that is still mostly English (judged by proportion — see the known gaps in [AGENTS.md](AGENTS.md)), or a verbatim copy of the source. The full and the lite gate both enforce it.
- **Slang & jargon injection** — English slang (op, brick, tutor, mulligan, on steroids, sweet spot...) is detected in the source and pre-injected with the intended translation, so it stops coming out as gibberish.
- **Rhetoric & tone preservation** — Metaphor, hyperbole, and sarcasm are translated by *intent*, not word-by-word. "Loud design" won't become "too loud". The pack also tells the translator to read the whole text before writing, keep every reference clear, and write for the target-language reader.
- **Three-layer defense** — Hard layer enforces card data verbatim; soft layer guides rhetoric and style; detection layer catches residue and missed terms at the end.
- **Agent-agnostic** — `--json` on every script but the three card-data build scripts, with a unified envelope `{success, exit_code, data, errors}` (`translate.py run` takes none, and `auto_pipeline.py pre` prints the envelope and nothing else). Works with Claude Code, OpenClaw, Hermes, or any agent. Python 3.10+ stdlib only, zero dependencies, and runs on macOS, Linux, and Windows.

## Before / After

| Source text | Plain machine translation | This skill |
|---|---|---|
| This build's sweet spot is at 8 provisions — loud design, on steroids. | 这个构建在8人口有甜点位置——大声的设计，在类固醇上。 | 这套的**甜点位**就在 8 人口——**存在感太强**，简直**打了鸡血**。 |
| Devotion Knights is the meta pick, but it bricks without a tutor. | 奉献骑士是元选择，但没有家庭教师它会变砖。 | **赤诚骑士北**是版本答案，没**检索**就会**卡手**。 |

## How it works

A two-command deterministic pipeline — `translate.py` — wraps every automated step around the single LLM translation step, so preprocessing and the final gate cannot be skipped:

| Step | What happens | Who runs it |
|---|---|---|
| 1. Prepare | Loads references, locks card terms, injects official effects + slang hints → builds the translation pack and prints it | `translate.py prepare` (deterministic) |
| 2. Translate | You or your agent translate, guided by the pack's locked term table | The only LLM step |
| 3. Finish | Hard gate: residue / untranslated output / term-authority / Phase C / completeness all re-verified; BLOCKED = do not finalize | `translate.py finish` (deterministic) |

`auto_pipeline.py`, `phase_c_check.py`, `term_enforcer.py`, and `completeness_guard.py` are now **internal steps** of `translate.py` — do not run them manually.

**The direction is stated, never inferred.** Every command in the pipeline takes `--direction` — `encn` for EN→CN, `cnen` for CN→EN. Without it a command stops with exit code 2 (an argument error: no JSON envelope). `finish` also refuses a pack that was prepared for another direction, so pass the same value to both.

Card data is **locked, not suggested**: if a card name or official effect appears in the source, the translation must use the official Chinese form. New community terms go through a review buffer (`pending_terms.md`) before permanent adoption. The buffer is local user data: installing or updating the skill never resets it.

## Three Tiers: Pro / Lite / Flash

The skill ships as three tiers, all installed together by `install.sh`.

For **short chat content** — group messages, Discord / QQ / Kook comments, single sentences — the full pipeline is overkill. The **lite** skill (`gwent-translation-lite`) runs the same pipeline in a chat-length form: **two commands around one translation pass**.

1. **`prepare --lite`** — save the source and build the chat-length pack (term locks plus ambiguity and slang guidance; article-grade sections dropped). `prepare` prints the pack (lock table included) straight to the command output.
2. **Translate** — same Bilibili-player / native-player tone, official card and term renderings. Read the whole message first and write for the target-language reader.
3. **`finish --lite`** — save the translation and gate it: terminology / residue / untranslated output / term-authority checks only. Term violations carry the official rendering to apply; an `untranslated` violation means: re-translate.

A source with no suspected proper nouns ("gg wp") can skip prepare and go straight to `finish --lite`. Both commands take the same required `--direction` as the full pipeline. Lite reuses the main skill's `scripts/` and `references/` (zero data duplication), so it works across Claude Code, opencode, and other agents.

| Content | Skill |
|---------|-------|
| Long articles (meta reports, BC proposals, card analysis) | `gwent-translation-pro` (full pipeline) |
| Chat messages, comments, single sentences | `gwent-translation-lite` (chat-length gate) |
| Live chat at full speed — single pass, in-turn self-check, no machine gate | `gwent-translation-flash` (direction from your request or the prose language, reply in the target language only; table first, hard triggers force full-corpus lookup) |

**flash** has no gate of its own: the model applies the rules and checks its own draft in the same turn. It takes the direction from what you ask for ("翻成英文") or, if you don't say, from the language the sentences are written in — never from the card names — and replies only in the target language, even when you wrote in Chinese. Off-table card names, deck names, terms and slang are looked up in the full corpus (`lookup.py`) before use: in CN→EN (names already written in English in the source are copied as is), and in EN→CN whenever they hit a hard trigger. That self-check is the model's own discipline, not a machine gate: when a translation matters, use lite or pro.

All three tiers install together via `install.sh`. Lite agent interface: [`lite/AGENTS.md`](lite/AGENTS.md).

## A note on token usage

This skill injects a locked term table, official card effects, and slang hints to enforce accuracy. A typical full run (prepare → translate → finish) processes roughly **30–60K tokens** depending on article length — about **3× a bare translation** (measured ~31K on a medium BC article; the term table is ~6K, the bulk is the article + reference docs). Since most of the pipeline is mechanical (term locking, residue detection, format checks), it runs well on **cheaper or free-tier models** (Claude Haiku/Sonnet, GPT-4o-mini, DeepSeek, etc.) or any agent with a free quota — you don't need the most expensive model.

*Token figure based on measuring pre-phase injection on a real BC article; actual usage varies with article length.*

## Quick Install

```bash
curl -fsSL https://raw.githubusercontent.com/Astorian-J/Open-Gwent-Translation-Skill/main/install.sh | bash
```

Or clone manually — you MUST run `install.sh` afterwards. The card database (`card_names_4lang.json`, `effect_text.json`) is CDPR-copyright data and is **not in the repo**; `install.sh` builds it locally. Without it the skill cannot lock card names:

```bash
git clone --depth 1 https://github.com/Astorian-J/Open-Gwent-Translation-Skill.git
cd Open-Gwent-Translation-Skill
bash install.sh
```

Requires Python 3.10+. No third-party dependencies.

## Updating

`git pull` alone is not enough: it updates **pro** only. Lite and flash are plain copies of `lite/*.md` and `flash/*.md`, and the flash rules rely on the current `lookup.py`, so pro has to be updated first.

The simplest way is to re-run `install.sh` (the same command as above): it fast-forwards the existing pro clone, rebuilds the card data and refreshes the lite / flash copies. Your `pending_terms.md` review buffer is kept. Read the note on backups below before re-running it.

To update by hand:

```bash
cd ~/.claude/skills/gwent-translation-pro     # or the INSTALL_DIR you used
git pull --ff-only                            # 1. pro first: scripts, docs, lookup.py
mkdir -p ../gwent-translation-lite ../gwent-translation-flash
cp lite/*.md ../gwent-translation-lite/       # 2. lite
cp flash/*.md ../gwent-translation-flash/     # 3. flash
```

These steps do not rebuild the card data. After a game patch adds cards, re-run `install.sh`, or run `python3 scripts/build_card_names_reference.py` and `python3 scripts/build_effect_reference.py` (they read the local card database; add `--fetch` to download from api.gwent.one instead).

If the fast-forward fails — or the directory is not a git clone — `install.sh` deletes the pro directory and clones again from GitHub. Only `pending_terms.md` and `pending_terms.auto.md` are carried over, so back up any other local change first. Keep that backup outside the skills directory, or at least not under a name starting with `gwent-translation-`: every `install.sh` run deletes sibling directories with that prefix that are not one of the three tiers.

## What's new

Current version: **v1.0.8** (2026-12-28). What changed since v1.0.7: a Chinese source no longer has another card or keyword locked on its own where the name only sits inside a longer one — 狮鹫学派猎魔人 locked the Cat Witcher as well, the old name 雷吉斯的鸣镝动怒 locked Patricidal Fury, and a misspelt name (尖瞟女海妖) locked the Little Havfrue and the Siren inside it — so a correct English translation is not blocked for lacking it. A misspelt card name of seven Han characters or more is found now as well. v1.0.7 made Melitele deck and Temple deck two different decks. Melitele deck is 女神北, the deck built on the unit 梅里泰莉; Temple deck is 神庙北, the one built on the artifact 梅里泰莉神庙. The slang table had the two as one row (神庙北 for both), so the gate blocked the correct 女神北 for Melitele decks and did not know Temple deck. A look-alike card is locked from a lowercase mention too (melitele is so strong), as the table's spelling of it is: its official Chinese is required, and the other card written for it is reported as a wrong card (both used to pass). This holds for the 15 such names that are the game's own and for the cards and decks named with them; an ordinary word in lowercase (scout, siege) is still the word. Copy the lite and flash files after updating pro. v1.0.6 kept apart cards whose names share words: Melitele is the unit 梅里泰莉 and Temple of Melitele is the artifact 梅里泰莉神庙, two different cards; the pack (pro and lite) has a section, Look-alike Card Names, and the quick reference of flash has one too; the gate reports a wrong card in both directions; and a Chinese source that writes 梅里泰莉神庙 without a version has to be translated with a full version name in English. v1.0.5 made two wordings of the term tables ones the gate passes (thin is 抽滤 / 压缩, cost/fee (SY Tribute) is 献金) and made the gate report less (official ability text copied word for word; 抽滤牌组). v1.0.4 made the gate report a half-width colon right after Chinese characters and a full-width colon in English output (the second in the full gate only); v1.0.3 stopped the gate reporting 力量 inside the official card name 巨人力量腰带; v1.0.2 gave the dash and colon rule its exceptions; v1.0.1 fixed a syntax error that stopped the regression suite on Python 3.10 and 3.11. Highlights of v1.0.0, the first tagged release:

- `prepare` prints the translation pack, and the pack has a new "Context & Expression" section: read the whole text first and keep one name per thing.
- Gate false blocks fixed in both directions (plural card names, `no-unit`, deck expressions, faction abbreviations inside deck names, CN→EN deck nicknames).
- New reports: card and faction abbreviations (`GN`, `NR`, `SK` …) left untranslated, and short deck nicknames that differ from the term table.
- Removed the `--date` / `--type` options and some unused scripts — old commands that use them now fail; all commands use `python3`.

Notes for every version: [RELEASE_NOTES.md](RELEASE_NOTES.md) and the [Releases page](https://github.com/Astorian-J/Open-Gwent-Translation-Skill/releases). The details of each change are in [references/changelog.md](references/changelog.md) (Chinese).
To see which version is installed: `git -C ~/.claude/skills/gwent-translation-pro describe --tags`. The output is exactly `v1.0.8` on this version; a suffix such as `-3-g1a2b3c4` means the clone has commits on top of it.

## Usage

```bash
# The direction is required: encn = EN→CN, cnen = CN→EN.
# 1. Prepare — build the translation pack (locked terms, official effects, style rules)
python3 scripts/translate.py prepare source.md --direction encn

# 2. Translate using the generated source.pack.md (the only LLM step), save to translated.txt

# 3. Finish — hard gate; the translation is NOT final until this PASSes
python3 scripts/translate.py finish translated.txt --source source.md --direction encn

# Re-gating an existing translation: prepare + finish in one go
python3 scripts/translate.py run source.md --translated translated.txt --direction encn
```

For CN→EN pass `--direction cnen` to both commands. A command without `--direction` stops with exit code 2 and prints no JSON envelope. Add `--json` to `prepare` or `finish` for machine-readable output (`run` has no `--json`). Full agent interface: [AGENTS.md](AGENTS.md).

## File Structure

```
gwent-translation-pro/
├── SKILL.md                 # Claude Code workflow + constraints
├── AGENTS.md                # Agent-agnostic interface (commands / JSON / exit codes)
├── install.sh               # One-line installer
├── RELEASE_NOTES.md         # What changed in each version (user-facing)
├── references/              # 24 reference & data files
│   ├── card_overrides.md       # Hand-maintained card aliases / renamed (committed)
│   ├── card_names_4lang.json   # Card names EN<->CN (build-time, gitignored)
│   ├── card_meta.json          # Card type / leader metadata (committed)
│   ├── terminology_map.md       # EN->CN terminology
│   ├── reverse_terminology_map.md  # CN->EN terminology
│   ├── keywords_map.md          # Keyword translations
│   ├── category_map.md          # Card categories (relict, construct...)
│   ├── card_attributes_map.md   # Rarity + faction names / aliases
│   ├── competitive_terms.md     # 57 deck names + 197 competitive terms / slang
│   ├── slang_map.md             # Slang / jargon hints (op, brick, tutor...)
│   ├── effect_text.json         # official ability text (build-time, fetched by build_effect_reference.py; see NOTICE)
│   ├── cn_fuzzy_fixes.md        # Chinese typo / abbreviation fixes
│   ├── correction_guide.md      # Translation rules
│   ├── common_pitfalls.md       # Common mistakes
│   ├── style_reference.md       # Style + rhetoric guidelines
│   ├── style_fingerprint.md     # Author style markers
│   ├── ambiguous_names.md       # Disambiguation (63 groups, machine-verified against the card db)
│   ├── version_map.md           # Version-specific terms
│   ├── phase_c_checklist.md     # Self-check rules
│   ├── translation_workflow.md  # Optional workflow background
│   ├── term_decisions.md        # Terminology ruling log (reference changes need a ruling entry first)
│   ├── pending_terms.md         # Terms awaiting review (runtime data, gitignored)
│   ├── pending_terms.template.md # Tracked template; installs seed the buffer from it
│   └── changelog.md             # Update history
├── scripts/                 # 15 scripts + shared core
│   ├── translate.py             # Main entry: prepare→translate→finish pipeline
│   ├── auto_pipeline.py         # Pre-processing (internal to translate.py)
│   ├── check_translation.py     # Residue + untranslated output + slang + structure checks
│   ├── completeness_guard.py    # Final gate
│   ├── phase_c_check.py         # Self-check
│   ├── term_enforcer.py         # Card data verification
│   ├── context_lock.py          # Context / abbreviation lock
│   ├── effect_verifier.py       # Official effect text check
│   ├── build_effect_reference.py      # Build effect_text.json (fetch-at-build: online/offline)
│   ├── build_card_names_reference.py  # Build card_names_4lang.json (--check: diff mode for patches)
│   ├── build_card_meta.py       # Build card_meta.json (reproducible, byte-identical)
│   ├── lookup.py                # Term + card lookup (md tables + full 1381-card corpus)
│   ├── learn.py                 # Learn new terms
│   ├── health_check.py          # Integrity check (129 PASS)
│   ├── test_rebuild.py          # Behavior regression suite (77 tests)
│   └── _shared.py               # Shared logic (TermAuthority, run_utf8)
├── lite/                    # Lite skill — chat translation (3-step)
│   ├── SKILL.md                  # Lite skill workflow
│   └── AGENTS.md                 # Agent-agnostic interface (chat / short content)
└── flash/                   # Flash skill — live-chat speed (1 pass, in-turn self-check)
    └── SKILL.md                  # Flash skill workflow
```

## Terminology Highlights

A small sample — the full set lives in `references/`.

**Deck names** (community-recognized):

| English | Chinese |
|---|---|
| Devotion Knights | 赤诚骑士北 |
| GN Movement | 孽鬼跳松 |
| Aristocrats | 状态帝国 |
| Lined Pockets Crimes | 罪行迪迦 |
| Blaze of Glory Eist Warriors | 荣耀圣焰征战 |

**Faction aliases**: Northern Realms → 北, Skellige → 岛, Monsters → 怪, Nilfgaard → 帝, Scoia'tael → 松, Syndicate → 迪迦.

## Claude Code Users

Install to `~/.claude/skills/gwent-translation-pro/` and restart Claude Code. The `install.sh` script installs **all three tiers together**: the main skill (`gwent-translation-pro`), `gwent-translation-lite`, and `gwent-translation-flash`. Triggers: `/gwent-translation-pro`, "Gwent translation", "昆特牌翻译", "meta report translation", "平衡委员会"; for lite — "昆特聊天翻译", "Gwent chat translation" (requests such as "翻一下这句"); for flash — "昆特秒翻", "gwent flash translate". To update an installed copy, see [Updating](#updating).

## Contributing

1. Fork the repository
2. Add or update terms in `references/`
3. New community terms must pass through `pending_terms.md`
4. Run `python3 scripts/health_check.py` before submitting
5. Open a pull request

## License

See [LICENSE](LICENSE).
