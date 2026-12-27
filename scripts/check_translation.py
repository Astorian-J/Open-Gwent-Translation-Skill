#!/usr/bin/env python3
"""
Gwent translation terminology checker.
Detects common errors: provision mixing, number reversal, forbidden terms,
abbreviations, passive voice, Chinese numerals, English parentheses.

Usage:
    python3 check_translation.py <file> --direction encn|cnen [--fix]

--direction is the task's translation direction and is required: it selects
which checks apply and which language counts as residue. It is never inferred
from the text — mixed Chinese/English Gwent text defeats any such guess.

Rules are loaded from references/ directory to stay in sync.
"""

import argparse
import functools
import json
import re
import sys
from collections.abc import Iterable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _shared import (
    DIRECTIONS,
    SKIP_WORDS_MINIMAL,
    build_lock_from_source,
    card_type_word,
    extract_card_names,
    extract_card_names_no_colon,
    extract_cn_variants,
    get_card_name_corrections,
    get_card_names_cn_index,
    get_card_names_index,
    get_term_authority,
    json_output,
    load_lock_file,
    stands_alone,
    validate_direction,
    wrong_lookalike_cards,
)

# --- Load rules from references ---


def _get_ref_path(filename: str) -> Path:
    return Path(__file__).parent.parent / "references" / filename


@functools.lru_cache(maxsize=1)
def load_forbidden_terms():
    """Load forbidden terms from correction_guide.md Section 1"""
    terms = {}
    guide = _get_ref_path("correction_guide.md")
    if not guide.exists():
        raise FileNotFoundError(
            f"Correction guide not found: {guide}. "
            "Run from the project root or verify the references directory."
        )

    text = guide.read_text(encoding="utf-8")
    in_section = False
    in_table = False
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("## 1.") and "Terminology" in line:
            in_section = True
            continue
        if in_section and line.startswith("## 2."):
            break
        if in_section and line.startswith("|") and "---" in line:
            in_table = True
            continue
        if in_table and line.startswith("|") and "---" not in line:
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 4 and parts[1] and parts[2]:
                wrong, right = parts[1], parts[2]
                if wrong and right and wrong != "Wrong":
                    for w in wrong.split("/"):
                        w = w.strip()
                        if w:
                            terms[w] = right
        if in_table and not line.startswith("|"):
            in_table = False

    return terms


@functools.lru_cache(maxsize=1)
def load_card_corrections():
    """Load outdated Chinese card names (wrong -> correct) from card_overrides.md."""
    return dict(get_card_name_corrections())


def load_lock(lock_path: Path | None, source_path: Path | None, direction: str) -> dict | None:
    """The context lock the source-aware checks read: the pre-built lock file,
    else one built from the source file.

    Its Chinese phrases are what the translation has to use (see
    extract_cn_variants): an ambiguous base name counts as disambiguated only
    when one of them is in the translation. Its cards are what tells a
    look-alike card the source never named from one it did (see
    _shared.wrong_lookalike_cards). A lock file is read, never rebuilt: the
    caller built it once (e.g. completeness_guard). Only when there is none,
    or it holds no Chinese phrase, does the source supply the lock, built
    exactly as the gate's own. None when there is neither, or the file could
    not be read: the checks then run without a lock, as they do for a text
    checked on its own.
    """
    lock = None
    if lock_path and lock_path.exists():
        try:
            lock = load_lock_file(lock_path)
        except (json.JSONDecodeError, ValueError, OSError):
            lock = None
    if extract_cn_variants(lock or {}):
        return lock
    if not (source_path and source_path.exists()):
        return lock
    validate_direction(direction)
    try:
        built = build_lock_from_source(source_path, direction)
    except RuntimeError:
        return lock
    try:
        return load_lock_file(built)
    finally:
        Path(built).unlink(missing_ok=True)


def _wrong_card_issue(hit: dict, direction: str) -> str:
    """The message for a look-alike card the source never names (a hit of
    _shared.wrong_lookalike_cards): what to write, then the two cards that
    were mixed up, each with its type where the card table has one."""
    kind = card_type_word(hit["type"], direction)
    other = card_type_word(hit["written_type"], direction)
    if direction == "encn":
        return (f"wrong card: 「{hit['written']}」→ 「{hit['expected_cn']}」 — "
                f"「{hit['written_cn']}」 is {hit['written_en']} ({other}), which the source does not name. "
                f"The source says {hit['term']} = 「{hit['expected_cn']}」 ({kind}): a different card")
    return (f"wrong card: \"{hit['written']}\" → \"{hit['term']}\" — "
            f"\"{hit['written_en']}\" is 「{hit['written_cn']}」 ({other}), which the source does not name. "
            f"The source says 「{hit['expected_cn']}」 = {hit['term']} ({kind}): a different card")


@functools.lru_cache(maxsize=1)
def load_abbreviations():
    """Load abbreviations that should be expanded on first use.
    Returns dict: abbreviation -> (full_form, english)
    """
    abbrevs = {}
    terms_file = _get_ref_path("competitive_terms.md")
    if not terms_file.exists():
        return abbrevs

    text = terms_file.read_text(encoding="utf-8")
    in_table = False
    headers = []
    for line in text.split("\n"):
        line = line.strip()
        # Detect table header row with English/Chinese/Abbreviations
        if line.startswith("|") and "English" in line and "Abbreviations" in line:
            headers = [p.strip() for p in line.split("|")]
            in_table = False  # Wait for separator
            continue
        if line.startswith("|") and "---" in line and headers:
            in_table = True
            continue
        if in_table and line.startswith("|") and "---" not in line:
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 5:
                en = parts[1] if len(parts) > 1 else ""
                cn = parts[2] if len(parts) > 2 else ""
                abbr = parts[3] if len(parts) > 3 else ""
                if abbr and abbr not in ("Abbreviations", "—", ""):
                    for a in abbr.split(";"):
                        a = a.strip()
                        if a:
                            abbrevs[a] = (cn, en)
        # Table ended, but keep headers so next separator triggers new table
        if in_table and not line.startswith("|"):
            in_table = False
            # Don't clear headers — next separator starts new table

    return abbrevs


@functools.lru_cache(maxsize=1)
def load_ambiguous_names():
    """Load ambiguous card names (base name -> list of (en, cn) tuples)."""
    ambiguous: dict[str, list[tuple[str, str]]] = {}
    ambig_file = _get_ref_path("ambiguous_names.md")
    if not ambig_file.exists():
        return ambiguous

    text = ambig_file.read_text(encoding="utf-8")
    current_base = None
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("## ") and "versions" in line:
            # e.g., "## 杰洛特 (Geralt) — 6 versions"
            match = re.search(r'##\s+(.+?)\s+\(', line)
            if match:
                current_base = match.group(1)
                ambiguous[current_base] = []
        elif current_base and line.startswith("|") and "---" not in line and "Full Name" not in line:
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 4 and parts[1] and parts[1] != "Full Name":
                en = parts[1]
                cn = parts[2] if len(parts) > 2 else ""
                if en:
                    ambiguous[current_base].append((en, cn))

    return ambiguous


@functools.lru_cache(maxsize=1)
def load_fuzzy_fixes():
    """Load Chinese fuzzy fixes: typos and homophones.

    §3 (deck-name abbreviations) is intentionally skipped — SKILL.md encourages
    those community short forms, so they must not be machine-enforced.
    """
    fixes = {
        "typos": {},      # wrong -> correct
        "homophones": {}, # wrong -> correct (with context)
    }

    fuzzy_file = _get_ref_path("cn_fuzzy_fixes.md")
    if not fuzzy_file.exists():
        return fixes

    text = fuzzy_file.read_text(encoding="utf-8")
    current_section = None

    for line in text.split("\n"):
        line = line.strip()

        # Detect section
        if "## 1. Typo" in line:
            current_section = "typos"
            continue
        elif "## 2. Homophone" in line:
            current_section = "homophones"
            continue
        elif "## 3. Deck Name" in line:
            current_section = None  # deck abbreviations not enforced; skip section
            continue
        elif line.startswith("## ") and current_section:
            # New section ends deck abbreviation section
            if "## 4." in line or "## 5." in line:
                current_section = None
            continue

        if not current_section:
            continue

        # Parse table row
        if line.startswith("|") and "---" not in line:
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 4:
                wrong = parts[1]
                correct = parts[2]
                notes = parts[3] if len(parts) > 3 else ""

                # "✓" in the Type column (notes) marks "actually correct" rows
                # (气宗/毒奶/弃牌岛/...) — not corrections. Also skip wrong==correct.
                if (wrong and correct
                        and wrong not in ("Wrong", "Abbreviation")
                        and notes != "✓"
                        and wrong != correct):
                    fixes[current_section][wrong] = {
                        "correct": correct,
                        "notes": notes,
                    }

    return fixes


# --- Tunable thresholds ---

# 中文残留名最短长度，跳过单字避免「的/了」等误匹配
MIN_CN_RESIDUE_LEN = 2
# 「译文仍是源语言」的优势判定门槛（英→中）：英文词超过汉字两倍且多于这个数才判
# 「英文占优」——零星几个没翻的卡名、缩写不能被读成「整段没翻」
UNTRANSLATED_MIN_TOKENS = 20

# --- Patterns ---

# "X费换X点战力" / "X费X战力"
PROVISION_FEE_PATTERN = re.compile(r'(\d+)\s*费\s*换\s*(\d+)\s*点?\s*战力')
PROVISION_FEE_PARALLEL = re.compile(r'(\d+)\s*费\s*(\d+)\s*点?\s*战力')

# Identical numbers (likely reversed)
IDENTICAL_NUMBERS = re.compile(r'(\d+)\s*人口\s*\1\s*战力')

# Chinese numerals. 「一点」 is a numeral only in front of a stat noun and not
# right after 多 / 差 / 早 / …: 有一点强, 多一点增益, 差一点伤害 are ordinary
# adverbs, not "1 power" — the fix the message suggests would change the meaning.
CHINESE_NUMERALS = re.compile(
    r'[二三四五六七八九十]+点|[一二三四五六七八九十]+人口'
    r'|(?<![多差早晚快慢再更还稍])[二三四五六七八九十]*一点'
    r'(?=战力|伤害|增益|护甲|护盾|治疗|人口|充能)')

# Passive voice indicators
PASSIVE_INDICATORS = ["未被", "被解", "被削", "被增强", "被削弱", "被打出", "被移除"]

# English parentheses
ENGLISH_PARENS = re.compile(r'\([^）]*\)')

# A half-width colon standing where Chinese text takes 「：」: right after a
# Chinese character, or after a Latin word or closing Markdown marks that
# follow one. Not a colon that belongs to something else: a URL ("://"), a
# time or a score ("12:30" follows a digit), an emoticon. What follows the
# colon decides: a space, the end of the line, a non-ASCII character or an
# ASCII double quote is reported, any other ASCII character is left alone,
# so 作者:/u/x and 时间:2026… are left alone too. A link or an address is
# blanked before this rule reads (see _style_surface), so 链接:https://…
# is reported: its colon then has a space after it. The rule reads the text
# without official ability sentences quoted word for word
# (blank_official_abilities).
ENGLISH_COLON = re.compile(r'[一-鿿][A-Za-z]*(?:[*_])*[ \t]*:(?=\s|$|[^!-~]|")')

# Abbreviations that should be expanded.
# Uses explicit lookaround because \b (word boundary) doesn't work reliably
# with CJK text — we only want to match these abbreviations when surrounded
# by non-ASCII letters or punctuation.
ABBREV_PATTERN = re.compile(r'(?<![A-Za-z])(BC|OP|UP|OTB|RSS|CA|GG|BM|PTS|R[123])(?![A-Za-z])')

# 「译文仍是源语言」用的语言计量。
# 英文行文的证据有两种。
# - 小写开头、4 个字母以上的英文词（luck、played）：直接算。
# - 句末标点 + 一个只有行文里才会出现的词：常见的英文回复开头词（Thanks. / Cheers. /
#   Nice try!），或两三个字母的小写功能词（My bad. / How are you. / Come on.）。
# 后一种要带句末标点、且只认这两小类词，是因为同样「首字母大写 + 句号」的还有不需要翻译的
# 人名、赛事名、版本号、比分（Krentabol. / Gwent Masters. / Season 12. / Lerio2 vs
# Krentabol.）。带数字的 token（Lerio2）、驼峰 token（MetallicDanny）、短 token（GN、R1、
# gg wp、lol）都不算行文；俚语式的感叹（BRUH. / RIP.）可以留在中文输出里，也不算。
HAN_CHAR = re.compile(r'[一-鿿]')
HAN_RUN = re.compile(r'[一-鿿]+')
ENGLISH_WORD = re.compile(r'[A-Za-z]{2,}')
ENGLISH_LOWERCASE_WORD = re.compile(r'\b[a-z][A-Za-z]{3,}\b')
ENGLISH_REPLY_OPENER = re.compile(
    r"\b(?:thanks|thank|congrats|congratulations|grats|nice|good|well|happy|merry|sorry|welcome|"
    r"cheers|hello|sure|okay|fine|respect|indeed|great|same|agreed|exactly|yes|no|yeah|glad|"
    r"oops|wow|yikes|phew|let|what|how|why|when|who)\b",
    re.I,
)
ENGLISH_FUNCTION_WORD = re.compile(
    r"\b(?:am|is|are|was|be|do|does|did|has|had|can|may|not|no|yes|on|in|of|to|at|by|up|my|me|we|"
    r"us|you|it|he|she|her|his|our|its|and|but|or|so|as|if|the|for|out|off)\b",
    re.I,
)
SENTENCE_END = re.compile(r'[.!?。！？]')
# 中→英逐段列出违规的上限：残留段数超过它时只列前这么多段，其余并入一条汇总。
UNTRANSLATED_RUN_LISTING_LIMIT = 30
# 那条汇总的文案。不带计数，所以逐轮之间键不变；finish 据此认出「上一轮的清单被截断过」。
UNTRANSLATED_SUMMARY = "还有更多段落没有译成英文，把全文译成英文"

# 行文里的链接。中文不在链接后面加空格，所以匹配到汉字和全角标点为止——否则同一行
# 后面的中文都会被当成链接吞掉。
_URL_END = r"\s)\]>'\"\u4e00-\u9fff\u3000-\u303f\uff00-\uffef"
URL_IN_TEXT = rf"https?://[^{_URL_END}]+"
# 原样保留、不翻译的内容。格式规则要求它们逐字保留，所以其中的字符不代表译文的语言：
# - 围栏代码块：从开头围栏到收尾围栏（同一种字符、不短于开头）或文末
# - 行内代码：一个反引号串，到下一个等长的反引号串为止，中间可以夹着别的长度的反引号串，
#   但不跨空行（行内代码不跨段落，所以一个游离的反引号藏不掉后面的大段正文）
# - 链接、不带协议头的链接、邮箱、话题标签与 @ 提及、Markdown 链接目标
#   （链接目标不跨反引号：行内代码里游离的 `](` 不是链接目标）
LINK_TARGET = r"\]\([^\n)`]*\)"
_LINK_TARGET_RE = re.compile(LINK_TARGET)
PROTECTED_SPANS = re.compile(
    r"(?ms)^[ \t]*(?P<fence>`{3,}|~{3,})[^\n]*\n?.*?(?:^[ \t]*(?P=fence)[`~]*[ \t]*$|\Z)"
    r"|(?P<open>`+)(?:[^`\n]|\n(?![ \t]*(?:\n|$))|(?!(?P=open)(?!`))`+(?!`))+?(?P=open)(?!`)"
    r"|" + URL_IN_TEXT
    + rf"|www\.[^{_URL_END}]+"
    r"|[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+"
    r"|[#@][A-Za-z0-9_]+"
    r"|" + LINK_TARGET
)

# Gameplay-context words that, within a ±20 char window, indicate a slang term is
# used in its community sense (not literal). Filters literal "broken link" / "loud
# noise" false positives so the reverse-scan warns only on slang usage.
SLANG_CONTEXT_WORDS = {"card", "deck", "meta", "strong", "weak", "play",
                       "nerf", "buff", "build", "run", "tier", "win", "lose"}
# Half-window (chars each side of a slang hit) that must contain a gameplay
# context word to treat the occurrence as slang rather than literal.
SLANG_CONTEXT_WINDOW = 20


def _slang_in_context(source: str, slang: str) -> bool:
    """True if `slang` appears in a gameplay context (not a literal use).

    Slang words (broken / loud / nuts) have common literal meanings. Require a
    gameplay-context word within ±20 chars to treat the occurrence as slang.
    Lowers false positives; false negatives only miss a (non-blocking) warn.
    """
    low = source.lower()
    for m in re.finditer(rf"\b{re.escape(slang.lower())}s?\b", low):
        start = max(0, m.start() - SLANG_CONTEXT_WINDOW)
        end = min(len(low), m.end() + SLANG_CONTEXT_WINDOW)
        if any(w in low[start:end] for w in SLANG_CONTEXT_WORDS):
            return True
    return False


def _slang_warnings(source_text: str | None, translation: str) -> list[str]:
    """Warn (never block) when source slang lacks any intended CN form in translation."""
    if not source_text:
        return []
    authority = get_term_authority()
    warnings: list[str] = []
    for rec in authority.get_slang_for_text(source_text):
        if not _slang_in_context(source_text, rec["english"]):
            continue
        intended = [s.strip() for s in rec["intended_cn"].split("/") if s.strip()]
        if intended and not any(c in translation for c in intended):
            warnings.append(
                f"slang not preserved: source「{rec['english']}」→ "
                f"expected one of {intended} (avoid literal「{rec['literal_forbidden']}」)"
            )
    return warnings


def _unprotected_text(text: str, source_text: str | None, same_length: bool = False) -> str:
    """Return `text` with its preserved spans removed.

    Code, links, link targets, e-mail addresses, hashtags and mentions are kept
    verbatim by the format rules, so their characters say nothing about the
    output's language. With the source at hand, only a span that occurs in the
    source verbatim (whitespace aside) counts as preserved: a span that appears
    in the output alone was written by the translator, so its characters are
    judged like any other text.

    With ``same_length`` a removed span becomes as many spaces as it had
    characters, so every index of the result still points into ``text``.
    """
    def key(span: str) -> str:
        # Whitespace aside, and without a trailing sentence stop of either width:
        # the punctuation after a link is translated, the link itself is kept.
        return "".join(span.split()).rstrip(".,;:!?。．！？，；：")

    blank = (lambda span: " " * len(span)) if same_length else (lambda span: " ")
    if source_text is None:
        return PROTECTED_SPANS.sub(lambda m: blank(m.group(0)), text)
    preserved = {key(m.group(0)) for m in PROTECTED_SPANS.finditer(source_text)}
    return PROTECTED_SPANS.sub(
        lambda m: blank(m.group(0)) if key(m.group(0)) in preserved else m.group(0), text)


def _style_surface(text: str, source_text: str | None) -> str:
    """Return the text as the bracket and colon rules read it.

    First the preserved spans the source contains are removed, exactly as in
    _unprotected_text; then every link target that is left. `](url)` is
    Markdown syntax, kept or added: its parentheses are never a bracket of
    the translation, and "use Chinese brackets" is a fix that cannot be made
    there. The order matters: a source code span may itself hold a link
    target, and it must still be recognised as the source's. Whatever is
    removed becomes as many spaces as it had characters, so every index
    still points into `text`.
    """
    surface = _unprotected_text(text, source_text, same_length=True)
    return _LINK_TARGET_RE.sub(lambda m: " " * len(m.group(0)), surface)


@functools.lru_cache(maxsize=1)
def official_ability_sentences() -> tuple[str, ...]:
    """Sentences of official Chinese ability text, four characters or longer.

    Quoted word for word, an official sentence is official text and keeps
    what it came with: the half-width colon of 「遗愿: …」, its 费用 (the
    keyword Fee is written 费用 N：, although 费用 is on the correction list
    for the provision sense), its 存活. The colon rule, the forbidden-term
    scan and the Phase C pattern rules read a translation without them
    (blank_official_abilities). Without the card data there is nothing to
    spare.
    """
    path = _get_ref_path("effect_text.json")
    if not path.exists():
        return ()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ()
    sentences: set[str] = set()
    for record in data.values() if isinstance(data, dict) else ():
        ability = record.get("cn_ability") if isinstance(record, dict) else None
        if not isinstance(ability, str):
            continue
        for sentence in re.split(r"[\n。]", ability):
            sentence = sentence.strip()
            if len(sentence) >= 4:
                sentences.add(sentence)
    return tuple(sorted(sentences, key=lambda s: (-len(s), s)))


def official_ability_spans(text: str) -> list[tuple[int, int]]:
    """Where ``text`` quotes an official ability sentence word for word: the
    ``(start, end)`` of every quotation. Longest sentences first, and a
    quotation is taken as a whole, so a shorter sentence never matches inside
    a longer one that was already taken.
    """
    taken = text
    spans: list[tuple[int, int]] = []
    for sentence in official_ability_sentences():
        start = taken.find(sentence)
        while start != -1:
            end = start + len(sentence)
            spans.append((start, end))
            taken = taken[:start] + " " * len(sentence) + taken[end:]
            start = taken.find(sentence, start + len(sentence))
    return spans


def without_spans(text: str, spans: list[tuple[int, int]]) -> str:
    """``text`` with each ``(start, end)`` replaced by as many spaces as it had
    characters, so every index still points into ``text``.
    """
    for start, end in spans:
        text = text[:start] + " " * (end - start) + text[end:]
    return text


def blank_official_abilities(text: str) -> str:
    """``text`` with every official ability sentence it quotes word for word
    replaced by as many spaces as it had characters, so every index still
    points into ``text``.
    """
    return without_spans(text, official_ability_spans(text))


def in_official_text(pos: int, spans: list[tuple[int, int]]) -> bool:
    """True where the character at ``pos`` lies inside one of ``spans`` (see
    official_ability_spans). For a rule whose match needs the characters
    around it: blanking a quotation would take them away, so the rule reads
    the text as it is and asks where its own character sits.
    """
    return any(start <= pos < end for start, end in spans)


def _overlaps_replacement(text: str, start: int, end: int, replace: str) -> bool:
    """True where the match shares a character with the wording that replaces
    the forbidden term. 抽滤牌组 holds the forbidden 滤牌, but only as the
    second half of its own replacement 抽滤: the text already says it right.
    ``replace`` may list wordings separated by ``/``.
    """
    for wording in replace.split("/"):
        wording = wording.strip()
        if not wording:
            continue
        for found in re.finditer(re.escape(wording), text):
            if found.start() < end and start < found.end():
                return True
    return False


def _in_text_order(text: str, items: Iterable[str]) -> list[str]:
    """``items`` the way ``text`` reads: each at the offset of its first
    occurrence; one the text does not hold literally after those, by name. An
    item is listed once, at its first occurrence.

    For what a check finds in a text: a leftover card name, a numeral, an
    abbreviation, a link of the source. Iterating a set of them instead made
    the order of the issues depend on the process's hash seed.
    """
    def key(item: str) -> tuple[bool, int, str, str]:
        pos = text.find(item)
        return pos < 0, pos, item.lower(), item

    return sorted(dict.fromkeys(items), key=key)


def check_untranslated(text: str, direction: str, source_text: str | None = None) -> list[str]:
    """Flag a "translation" that is not one: still the source language, or a copy of the source.

    direction is the task's own ("encn" / "cnen"), never inferred from the text —
    the text only decides whether the output honours it. Preserved spans (code,
    links, link targets, e-mail addresses, hashtags and mentions) are excluded
    first: the format rules keep them verbatim, so their characters say nothing
    about the output's language. With the source at hand only spans that occur
    in the source verbatim count as preserved — see _unprotected_text.

    The two directions are deliberately not symmetric, because the two target
    languages behave differently in Gwent text:

    - CN->EN (target English): Chinese never belongs in the output. Every run of
      Han characters outside preserved spans is source text left untranslated and
      is reported on its own, however many English card names stand around it —
      "how much of each language" ratios get exactly that shape wrong. One
      violation per run keeps each message stable while the others are fixed, so
      the repair loop sees progress instead of regressions. Beyond
      UNTRANSLATED_RUN_LISTING_LIMIT runs the rest are summed up in one
      count-free message, so a whole untranslated article does not flood the
      agent's context. What to do with Chinese player IDs (romanize them) is
      stated where the agent reads before translating — the pack and SKILL.md —
      not repeated on every violation.
    - EN->CN (target Chinese): Latin tokens are routine in a Chinese output (R1,
      BC, player IDs, kept slang such as "gg wp"), so English counts only as
      prose: a lowercase word of 4+ letters, or — in a sentence — a common
      reply opener or a short function word (Thanks. / Cheers. / My bad.), with
      no Chinese at all, or dominating a long output. Names, events, versions
      and scores followed by a full stop (Krentabol. / Season 12. / Lerio2 vs
      Krentabol.) are not prose and stay.

    A verbatim copy of the source is blocked in either direction, provided the
    source holds translatable text (a Han character for CN->EN, prose for EN->CN):
    a source that is nothing but IDs, numbers or kept slang legitimately
    translates to itself.
    """
    validate_direction(direction)
    is_cnen = direction == "cnen"
    arrow = "CN->EN" if is_cnen else "EN->CN"
    target_lang = "英文" if is_cnen else "中文"

    def reads_as_english(body: str) -> bool:
        if ENGLISH_LOWERCASE_WORD.search(body) is not None:
            return True
        # A capitalized reply (Cheers. / My bad.) ends as a sentence and holds
        # a word only prose starts with, or a short function word.
        if SENTENCE_END.search(body) is None:
            return False
        return (ENGLISH_REPLY_OPENER.search(body) is not None
                or ENGLISH_FUNCTION_WORD.search(body) is not None)

    def holds_source_language(body: str) -> bool:
        if is_cnen:
            return HAN_CHAR.search(body) is not None
        return reads_as_english(body)

    # 1. A verbatim copy of the source (whitespace aside).
    if (source_text is not None
            and "".join(text.split()) == "".join(source_text.split())
            and holds_source_language(_unprotected_text(source_text, None))):
        return [f"untranslated: 译文与原文一字不差 (方向 {arrow}) — 根本没有翻译，必须把全文译成{target_lang}"]

    # 2. The output is still in the source language.
    body = _unprotected_text(text, source_text)
    if is_cnen:
        runs = HAN_RUN.findall(body)
        violations = [
            f"untranslated: 中文原文留在了英文译文里 (方向 {arrow}) — "
            f"「{run[:12] + '…' if len(run) > 12 else run}」没有译成英文"
            for run in runs[:UNTRANSLATED_RUN_LISTING_LIMIT]
        ]
        if len(runs) > UNTRANSLATED_RUN_LISTING_LIMIT:
            # Count-free on purpose: the key must not change from round to round.
            violations.append(
                f"untranslated: 中文原文留在了英文译文里 (方向 {arrow}) — {UNTRANSLATED_SUMMARY}")
        return violations

    han = len(HAN_CHAR.findall(body))
    if not reads_as_english(body):
        return []
    # With Chinese present, only English dominating a long output convicts: a
    # few leftover names or abbreviations do not.
    if han > 0 and not (len(ENGLISH_WORD.findall(body)) > 2 * han
                        and len(ENGLISH_WORD.findall(body)) > UNTRANSLATED_MIN_TOKENS):
        return []
    first = (ENGLISH_LOWERCASE_WORD.search(body) or ENGLISH_REPLY_OPENER.search(body)
             or ENGLISH_FUNCTION_WORD.search(body))
    quote = " ".join(body[first.start():first.start() + 24].split())
    return [f"untranslated: 译文仍是英文 (方向 {arrow}) — 「{quote}」没有被翻译，必须把全文译成{target_lang}"]


def check_translation(
    text: str,
    locked_phrases: set[str] | None = None,
    *,
    direction: str,
    source_text: str | None = None,
    lock: dict | None = None,
) -> tuple[list[str], list[str]]:
    """Check translation text, return (issues, warnings).

    With `lock` (the context lock of the source, see load_lock) a look-alike
    card the source never names is reported in either direction: the source
    says Melitele and the translation writes 梅里泰莉神庙 (wrong card).

    If `source_text` is given, slang terms in it are reverse-scanned and a
    non-blocking warning is emitted when the translation lacks any intended CN
    form for a slang term used in a gameplay context, and the output is checked
    against it for being a verbatim copy.

    direction ("encn" or "cnen") is the task's translation direction — required,
    never inferred. The full terminology check set (provision mix, forbidden
    terms, fuzzy fixes, English residue, ...) targets a Chinese *output* and
    runs only for EN->CN. A CN->EN output is scanned for untranslated Chinese
    card names instead, because running the EN->CN checks against English text
    would flag the target language itself as residue.
    """
    issues = []
    # 空译文: 任何方向都不该出现 (guard 消费为 blocking issue)
    if not text.strip():
        issues.append("empty: 译文为空 — 没有任何可交付内容")

    # 译文仍是源语言 / 与原文一字不差: 方向是任务参数, 这里反向核对——给定方向,
    # 译文到底是不是目标语言 (双向都要; lite 也跑, 所以放在方向分支之前)
    issues.extend(check_untranslated(text, direction, source_text))

    # 格式门禁: 分割线 --- 数量必须与原文一致 (双向都要; AI 易丢末尾 --- 当元数据扔掉)
    if source_text:
        hr_src = sum(1 for l in source_text.split("\n") if l.strip() == "---")
        hr_txt = sum(1 for l in text.split("\n") if l.strip() == "---")
        if hr_txt < hr_src:
            issues.append(
                f"format: 分割线 --- 数量不一致 (原文 {hr_src} vs 译文 {hr_txt}), "
                f"必须按原文数量原样补回所有 --- 分割线, 不能删"
            )

        # 受保护 token (对照 Weblate/zotero 校验清单): 链接与行内代码是不翻译的
        # 原样保留物, 译文里必须逐字存在。格式规则本就要求代码内容不译。
        # 尾部标点剥离: 正则会把紧随 URL 的逗号/句号吃进 token, 而忠实译文里
        # URL 后接的是全角标点, 不剥会误判「链接丢失」。
        for raw_url in _in_text_order(source_text, re.findall(URL_IN_TEXT, source_text)):
            url = raw_url.rstrip(".,;:!?'\"，。；：！？、）」』")
            if url and url not in text:
                issues.append(
                    f"protected token: 链接丢失/被改动 — 译文必须原样保留 {url}"
                )
        src_code = re.findall(r"`[^`\n]+`", source_text)
        if src_code and not re.findall(r"`[^`\n]+`", text):
            issues.append(
                f"protected token: 行内代码全部丢失 (原文 {len(src_code)} 处, 译文 0 处) — "
                f"代码内容不译, 原样保留 `...` 标记"
            )

        # 标记全丢: 粗体/代码标记允许随译文重排, 但一处不剩说明格式被剥掉
        if source_text.count("**") >= 2 and text.count("**") == 0:
            issues.append("format: 粗体 ** 标记全部丢失 — 按原文在对应文字上保留 ** 标记")

        # 严重漏译: 非空行数骤减 (原文 >=4 行且译文不足一半)。行级 1:1 是格式
        # 规则的要求, 这里只拦"砍掉近半内容"级别的遗漏, 不做逐行计数误报。
        src_lines = sum(1 for l in source_text.split("\n") if l.strip())
        txt_lines = sum(1 for l in text.split("\n") if l.strip())
        if src_lines >= 4 and txt_lines < src_lines // 2:
            issues.append(
                f"completeness: 非空行数骤减 (原文 {src_lines} 行 vs 译文 {txt_lines} 行) — "
                f"疑似整段/整表漏译, 逐段核对"
            )

    # CN->EN output: the only term-level residue is Chinese card names that
    # were not translated to English. The EN->CN checks below all assume a
    # Chinese output and would false-positive on English text. The wrong-card
    # check reads English here, so it comes first.
    if direction == "cnen":
        wrong_cards = wrong_lookalike_cards(text, lock, direction, source_text) if lock else []
        return (check_chinese_residue(text)
                + [_wrong_card_issue(hit, direction) for hit in wrong_cards] + issues, [])

    forbidden_terms = load_forbidden_terms()
    card_corrections = load_card_corrections()
    abbreviations = load_abbreviations()
    ambiguous = load_ambiguous_names()
    locked_phrases = locked_phrases or set()

    # 1. Check "X费" patterns
    fee_matches = PROVISION_FEE_PATTERN.findall(text)
    for match in fee_matches:
        x, y = match
        issues.append(
            f"provision mix: 「{x}费换{y}战力」→ should be 「{x}人口换{y}战力」"
        )

    fee_par = PROVISION_FEE_PARALLEL.findall(text)
    for match in fee_par:
        x, y = match
        if f"{x}费换{y}战力" not in text:
            issues.append(
                f"provision mix: 「{x}费{y}战力」→ should be 「{x}人口{y}战力」"
            )

    # 2. Check identical numbers. A card can be "N for N": each "N for N" the
    # source states covers one "N人口N战力" in the translation. A second one is
    # a number copied over, which is what this rule is for.
    stated: dict[str, int] = {}
    for match in IDENTICAL_NUMBERS.findall(text):
        if source_text:
            if match not in stated:
                stated[match] = len(re.findall(rf"\b{match}\s*for\s+{match}\b", source_text))
            if stated[match]:
                stated[match] -= 1
                continue
        issues.append(
            f"identical numbers: 「{match}人口{match}战力」— "
            f"check if 'X for Y' was reversed"
        )

    # The translation in the translator's own words: the text without the
    # official ability sentences it quotes word for word. Quoted word for
    # word, an official sentence is official text and keeps what it came with
    # (the 费用 of 费用 3：, the 夜宴 of 夜宴：取消上述技能, a (1), a 被打出), so
    # every check that reads the translation's own wording reads this text. It
    # has the text's length, so a context is quoted from the text at the
    # match's offsets.
    own = blank_official_abilities(text)

    # 3. Check forbidden terms, outside official text and outside the wording
    #    that replaces them: not inside an official card name
    #    (blank_chinese_card_names), not inside an official ability sentence
    #    quoted word for word (blank_official_abilities), and not where the
    #    match shares a character with its own replacement (抽滤牌组, see
    #    _overlaps_replacement). The official sentences are taken out first:
    #    they name cards.
    name_free = blank_chinese_card_names(own)
    for forbid, replace in forbidden_terms.items():
        for match in re.finditer(re.escape(forbid), name_free):
            if _overlaps_replacement(name_free, match.start(), match.end(), replace):
                continue
            idx = match.start()
            start = max(0, idx - 10)
            end = min(len(text), idx + len(forbid) + 10)
            ctx = text[start:end].replace('\n', ' ')
            issues.append(
                f"forbidden term: 「{forbid}」→ 「{replace}」 (context: ...{ctx}...)"
            )

    # 5. Check outdated card names, where the old name stands on its own: one
    #    that only sits inside a longer known name is that name — 怀柔 inside
    #    the card 怀柔兼济 — not the old name (user's ruling, 2026-12-21).
    known_cn = get_term_authority().cn_entries
    for old_name, new_name in card_corrections.items():
        if stands_alone(own, old_name, known_cn):
            issues.append(
                f"outdated card name: 「{old_name}」→ 「{new_name}」"
            )

    # 5b. Check look-alike cards: one the source never names (the source says
    #     Melitele, the unit 梅里泰莉) written for one it does (Temple of
    #     Melitele, 梅里泰莉神庙). The source is read beside its lock, so a
    #     card the source mentions in a spelling the lock does not take
    #     (crow messenger, lowercase) is not called unnamed. Read on the
    #     translator's own words: an official ability sentence names cards. Where the text shows the
    #     ambiguous base alone, the check below leaves that base to this one:
    #     its advice — pick a version of this card — would send the
    #     translation further from a source that never names that card.
    wrong_cards = wrong_lookalike_cards(own, lock, direction, source_text) if lock else []
    wrong_bases = {hit["base_cn"] for hit in wrong_cards if hit["base_cn"]}
    issues.extend(_wrong_card_issue(hit, direction) for hit in wrong_cards)

    # 6. Check ambiguous card names (base name without subtitle)
    for base_name, versions in ambiguous.items():
        if base_name not in own or base_name in wrong_bases:
            continue
        # Exempt only when a disambiguating locked phrase is actually present
        # in the text. Requiring `phrase in text` keeps the exemption local to
        # the disambiguating context (e.g. the locked deck name "蟹蜘蛛领袖破烂怪"
        # appears, so the bare base "蟹蜘蛛" inside it is treated as resolved)
        # instead of excusing every bare occurrence anywhere in the text.
        if any(phrase in text and base_name in phrase for phrase in locked_phrases):
            continue
        # Check if any full version (EN or CN) is present in the text
        has_full = any(en in text or (cn and cn in text) for en, cn in versions)
        if not has_full:
            cn_candidates = " / ".join(cn for _, cn in versions if cn)
            issues.append(
                f"ambiguous name: 「{base_name}」has multiple versions ({len(versions)}). "
                f"Pick ONE by source context and use its full name: {cn_candidates}. "
                f"See ambiguous_names.md"
            )

    # 7. Check Chinese numerals
    cn_nums = CHINESE_NUMERALS.findall(own)
    for match in _in_text_order(own, cn_nums):
        issues.append(
            f"Chinese numerals: 「{match}」→ use Arabic numerals"
        )

    # 8. Check passive voice
    for indicator in PASSIVE_INDICATORS:
        start_idx = 0
        while True:
            idx = own.find(indicator, start_idx)
            if idx == -1:
                break
            start = max(0, idx - 15)
            end = min(len(text), idx + len(indicator) + 15)
            ctx = text[start:end].replace('\n', ' ')
            issues.append(
                f"passive voice: 「{indicator}」detected (context: ...{ctx}...) → use active voice"
            )
            start_idx = idx + len(indicator)

    # 9. Check English parentheses, 10. English colon after Chinese characters.
    # Both read the text without its preserved spans (code, and links that occur
    # in the source) and without every link target: those are kept verbatim by
    # the format rules or are Markdown syntax, so their parentheses and colons
    # are not the translation's (see _style_surface). Neither is the official
    # ability text quoted word for word, as in every check above. The colon is
    # judged by its own position, not by blanking the quotation first: a colon
    # right after a quotation is the translation's, and the character the rule
    # needs before that colon is the quotation's last one.
    surface = _style_surface(text, source_text)
    official = official_ability_spans(surface)
    for m in list(ENGLISH_PARENS.finditer(without_spans(surface, official)))[:3]:
        # The surface is the text at full length with spans blanked: quote
        # what the translator wrote.
        match = text[m.start():m.end()]
        issues.append(
            f"English parentheses: 「{match}」→ use Chinese brackets 「（）」"
        )

    eng_colons = [m.group(0) for m in ENGLISH_COLON.finditer(surface)
                  if not in_official_text(m.end() - 1, official)]
    for match in eng_colons[:3]:
        issues.append(
            f"English colon: 「{match}」→ use Chinese colon 「：」"
        )

    # 11. Check abbreviations (warn if used without expansion)
    found_abbrevs = ABBREV_PATTERN.findall(text)
    for abbrev in _in_text_order(text, found_abbrevs):
        if abbrev in abbreviations:
            cn, en = abbreviations[abbrev]
            # Full Chinese term already appears anywhere in the text (e.g.
            # 平衡委员会（BC）) — abbreviation is expanded, textbook-correct, do not flag.
            if cn and cn in text:
                continue
            issues.append(
                f"abbreviation: 「{abbrev}」— consider expanding on first use: "
                f"{cn} ({en})"
            )
        elif abbrev in ("R1", "R2", "R3"):
            pass

    # 12. Check Chinese fuzzy fixes (typos, homophones)
    fuzzy_fixes = load_fuzzy_fixes()

    # Collect already-detected terms to avoid duplicates
    already_detected = set()
    for issue in issues:
        # Extract the wrong term from existing issues
        if "outdated card name:" in issue:
            m = re.search(r'「(.+?)」', issue)
            if m:
                already_detected.add(m.group(1))

    # 12a. Typos, read like the outdated names above: a wrong form that only
    #      sits inside a longer known name is part of that name (夜宴 inside
    #      the card 女巫夜宴), so the card's own name is no typo.
    for wrong, info in fuzzy_fixes["typos"].items():
        if wrong in already_detected:
            continue
        if stands_alone(own, wrong, known_cn):
            idx = own.index(wrong)
            start = max(0, idx - 10)
            end = min(len(text), idx + len(wrong) + 10)
            ctx = text[start:end].replace('\n', ' ')
            issues.append(
                f"typo: 「{wrong}」→ 「{info['correct']}」({info['notes']}) "
                f"(context: ...{ctx}...)"
            )

    # 12b. Homophones
    for wrong, info in fuzzy_fixes["homophones"].items():
        if wrong in own:
            idx = own.index(wrong)
            start = max(0, idx - 15)
            end = min(len(text), idx + len(wrong) + 15)
            ctx = text[start:end].replace('\n', ' ')
            issues.append(
                f"homophone: 「{wrong}」→ 「{info['correct']}」({info['notes']}) "
                f"(context: ...{ctx}...)"
            )

    # 12c. Deck abbreviations — intentionally NOT enforced.
    # SKILL.md's Community Slang table encourages these short forms (骑士北/破烂怪/
    # 位移松/孽鬼店店/互口岛/...). Forcing them to expand to full deck names would
    # contradict the skill's style. The deck_abbr table in cn_fuzzy_fixes.md remains
    # as a human reference and CN->EN reverse lookup, just not a machine gate.

    # 13. Check English residue (untranslated card names)
    residue_issues = check_english_residue(text)
    issues.extend(residue_issues)

    # 14. Slang reverse-scan (WARN only, never blocks): if the source contained a
    # known slang term in a gameplay context, the translation should carry at
    # least one intended CN form. Misses become warnings, not issues.
    warnings = _slang_warnings(source_text, text)

    return issues, warnings


def check_english_residue(text: str) -> list[str]:
    """Scan translated text for untranslated English card names.

    Extracts English capitalized phrases from the Chinese translation,
    looks them up in card_names.md, and reports any matches as
    likely missed translations, where the translation has them
    (see _in_text_order).
    """
    issues = []

    # Load card database (cards-only, from the 4lang table + card_overrides.md —
    # NOT the mixed TermAuthority entries, which would false-flag common words
    # like 'leader'/'mage' as untranslated card residue).
    card_map = get_card_names_index()
    if not card_map:
        return issues

    # Extract English phrases using shared logic (supports function words).
    # extract_card_names / extract_card_names_no_colon / SKIP_WORDS_MINIMAL are
    # imported from _shared at module level.
    candidates = set()

    # 1. Card names WITH colons (e.g., "Saskia: Commander")
    for name in extract_card_names(text):
        candidates.add(name.strip())

    # 2. Card names WITHOUT colons, multi-word (e.g., "Paulie Dahlberg")
    for name in extract_card_names_no_colon(text, max_words=5, min_length=4):
        candidates.add(name.strip())

    # 3. Simple 2-4 capitalized-word sequences (fallback)
    pattern = re.compile(
        r'\b([A-Z][a-zA-Z]*(?:\s+[A-Z][a-zA-Z]*){1,3})\b'
    )
    for match in pattern.finditer(text):
        candidates.add(match.group(1).strip())

    # 4. Single capitalized words (e.g., "Geralt", "Ciri", "Schirru")
    #    Must be length >= 4 and not a common skip word
    single_word_pattern = re.compile(r'\b([A-Z][a-zA-Z]{3,})\b')
    for match in single_word_pattern.finditer(text):
        word = match.group(1)
        if word not in SKIP_WORDS_MINIMAL:
            candidates.add(word)

    # Non-card-name filters
    skip_patterns = [
        re.compile(r'^\d+$'),                    # Pure numbers
        re.compile(r'[@#]'),                     # Player IDs / tags
        re.compile(r'https?://|www\.|\.com'),   # URLs
        re.compile(r'^v?\d+\.\d+'),             # Version numbers like v12.8
        re.compile(r'^[A-Z]$'),                  # Single letter
        re.compile(r'^(BC|OP|UP|OTB|RSS|CA|GG|BM|PTS|R[123]|MO|NR|NG|SK|ST|SY|NE)$'),
                                                  # Known abbreviations
    ]

    found = set()
    for phrase in _in_text_order(text, candidates):
        # Apply filters
        if any(p.match(phrase) for p in skip_patterns):
            continue

        # Check against card database
        key = phrase.lower()
        if key in card_map:
            en, cn = card_map[key]
            if phrase not in found:
                found.add(phrase)
                issues.append(
                    f"English residue: 「{phrase}」→ 「{cn}」 "
                    f"(found in card database, may be untranslated)"
                )
        else:
            # Try partial match for colon-style card names
            # e.g., "Geralt" might match multiple "Geralt: ..." variants.
            # Collect all matches so the user sees every possible translation.
            partial_hits = [
                (db_en, db_cn)
                for db_key, (db_en, db_cn) in card_map.items()
                if key in db_key or db_key in key
            ]
            if partial_hits:
                # Report once per phrase, listing all matching variants.
                variants = ", ".join(f"{db_en} → {db_cn}" for db_en, db_cn in partial_hits[:5])
                if len(partial_hits) > 5:
                    variants += f", ... ({len(partial_hits) - 5} more)"
                if phrase not in found:
                    found.add(phrase)
                    issues.append(
                        f"English residue: 「{phrase}」may be untranslated. "
                        f"Matches: {variants}"
                    )

    return issues


@functools.lru_cache(maxsize=1)
def load_chinese_card_names() -> dict[str, str]:
    """Build a Chinese card name -> English map (cards-only, from 4lang table).

    The mirror of the English card map used by check_english_residue, keyed
    by the Chinese name so a CN->EN translation can be scanned for Chinese
    card names that were not translated to English.
    """
    return dict(get_card_names_cn_index())


def blank_chinese_card_names(text: str) -> str:
    """``text`` with every official Chinese card name it uses replaced by as
    many spaces as it had characters, so every index still points into ``text``.

    The characters of a card name belong to the name, not to the translation's
    wording: the 力量 in 巨人力量腰带 is part of the name, not the word the
    forbidden-term rule replaces with 战力. Longest names first, so a name that
    sits inside a longer one is blanked with it.
    """
    for name in sorted(load_chinese_card_names(), key=len, reverse=True):
        if len(name) >= 2 and name in text:
            text = text.replace(name, " " * len(name))
    return text


def check_chinese_residue(text: str) -> list[str]:
    """Scan CN->EN output for untranslated Chinese card names.

    The direction-aware counterpart of check_english_residue: where that
    flags English card names left in a Chinese translation, this flags
    Chinese card names left in an English translation, where the translation
    has them (see _in_text_order).
    """
    mapping = load_chinese_card_names()
    if not mapping:
        return []

    names = _in_text_order(text, mapping)
    issues: list[str] = []

    for cn in names:
        if len(cn) < MIN_CN_RESIDUE_LEN:
            continue
        if cn in text:
            issues.append(f"Chinese residue: 「{cn}」→ 「{mapping[cn]}」")

    return issues


def auto_fix(text: str) -> tuple[str, int]:
    """Auto-fix deterministic provision-terminology errors.

    Currently handles:
      - "X费换Y战力" -> "X人口换Y战力"
      - "X费Y战力"   -> "X人口Y战力"

    Other issues (forbidden terms, outdated names, Chinese numerals, etc.)
    require manual review and are not auto-fixed.
    """
    fixed = text
    count = 0

    fixed, n = PROVISION_FEE_PATTERN.subn(r'\1人口换\2战力', fixed)
    count += n

    fixed, n = PROVISION_FEE_PARALLEL.subn(r'\1人口\2战力', fixed)
    count += n

    return fixed, count


# Issue prefixes used to derive structured categories for --json output.
# Category taxonomy aligns with MQM (GEMBA-MQM): terminology/accuracy classes
# (provision_mix, forbidden_term, residue, ...) map to MQM terminology-accuracy;
# format/protected_token/completeness map to MQM style/omission. Severity stays
# the binary error/warning contract — see AGENTS.md. Term authority is not among
# them: it is enforced once, by completeness_guard's term_authority check.
ISSUE_CATEGORIES = {
    "provision mix:": "provision_mix",
    "identical numbers:": "identical_numbers",
    "forbidden term:": "forbidden_term",
    "outdated card name:": "outdated_card_name",
    "wrong card:": "wrong_card",
    "ambiguous name:": "ambiguous_name",
    "Chinese numerals:": "chinese_numerals",
    "passive voice:": "passive_voice",
    "English parentheses:": "english_parentheses",
    "English colon:": "english_colon",
    "abbreviation:": "abbreviation",
    "typo:": "typo",
    "homophone:": "homophone",
    "English residue:": "english_residue",
    "Chinese residue:": "chinese_residue",
    "slang not preserved:": "slang_not_preserved",
    "format:": "format",
    "protected token:": "protected_token",
    "empty:": "empty_translation",
    "completeness:": "completeness",
    "untranslated:": "untranslated",
}


def categorize_issue(issue: str) -> dict[str, str]:
    """Map a human-readable issue string to a structured category."""
    for prefix, category in ISSUE_CATEGORIES.items():
        if issue.startswith(prefix):
            return {"category": category, "severity": "error", "message": issue}
    return {"category": "unknown", "severity": "error", "message": issue}


def main():
    parser = argparse.ArgumentParser(description="Gwent translation terminology checker")
    parser.add_argument("file", help="File to check")
    parser.add_argument("--source", help="Source file: supplies the locked phrases for the ambiguous-name check "
                        "and enables the source-aware structure checks")
    parser.add_argument("--lock", help="Pre-built context lock JSON (reuse, do not rebuild)")
    parser.add_argument("--fix", action="store_true", help="Auto-fix provision-terminology errors only (费→人口)")
    parser.add_argument("--direction", choices=DIRECTIONS, required=True,
                        help="Translation direction (EN->CN or CN->EN): selects which checks apply and which language counts as residue")
    parser.add_argument("--json", action="store_true", help="Output structured JSON for agent consumption")
    parser.add_argument("--quiet", action="store_true", help="Suppress stderr notes (e.g. --fix no-op on CN->EN)")
    args = parser.parse_args()

    path = Path(args.file)
    if not path.exists():
        if args.json:
            json_output(None, errors=[f"file not found: {args.file}"], exit_code=1)
        print(f"Error: file not found: {args.file}")
        sys.exit(1)

    text = path.read_text(encoding="utf-8")
    direction = args.direction

    # Independent of --lock: the guard passes BOTH (the lock file for the
    # enforced term set, the source for the structural checks), and only a lock
    # file without Chinese phrases, or none, is backfilled from the source.
    lock = load_lock(Path(args.lock) if args.lock else None,
                     Path(args.source) if args.source else None, direction)
    locked_phrases = extract_cn_variants(lock) if lock else set()
    source_text: str | None = None
    if args.source:
        source_path = Path(args.source)
        if source_path.exists():
            source_text = source_path.read_text(encoding="utf-8")

    issues, warnings = check_translation(text, locked_phrases, direction=direction,
                                         source_text=source_text, lock=lock)

    # Apply auto-fix before emitting any output so JSON reports accurate counts.
    auto_fixed_count = 0
    if args.fix:
        if direction == "cnen":
            # auto_fix corrects EN->CN provision terms (Chinese 「费→人口」);
            # a CN->EN output is English and would never match — explicit no-op.
            if not args.quiet:
                print("note: --fix applies to EN->CN provision terms only; ignored for CN->EN", file=sys.stderr)
        else:
            fixed_text, fix_count = auto_fix(text)
            auto_fixed_count = fix_count
            if fix_count > 0:
                path.write_text(fixed_text, encoding="utf-8")
                issues, warnings = check_translation(fixed_text, locked_phrases, direction=direction,
                                                    source_text=source_text, lock=lock)

    if args.json:
        structured = [categorize_issue(i) for i in issues]
        auto_fixable = sum(1 for i in structured if i["category"] == "provision_mix")
        structured_warnings = [
            {"category": "slang_not_preserved", "severity": "warning", "message": w}
            for w in warnings
        ]
        data = {
            "direction": direction,
            "issue_count": len(issues),
            "warning_count": len(warnings),
            "auto_fixable_count": auto_fixable,
            "auto_fixed_count": auto_fixed_count,
            "issues": structured,
            "warnings": structured_warnings,
        }
        json_output(data, exit_code=1 if issues else 0)

    if issues:
        print(f"Found {len(issues)} issue(s):")
        for issue in issues:
            print(f"  {issue}")
    else:
        print("No issues found")

    if warnings:
        print(f"\nFound {len(warnings)} warning(s) (non-blocking):")
        for warning in warnings:
            print(f"  {warning}")

    if args.fix:
        if auto_fixed_count > 0:
            print(f"\nAuto-fixed {auto_fixed_count} provision issue(s) (费→人口)")
            print("Written back to file")
            if issues:
                print(f"\nRemaining issues after fix: {len(issues)}")
            else:
                print("\nAll issues resolved after fix")
        else:
            print("\nNo auto-fixable provision issues")

    sys.exit(1 if issues else 0)


if __name__ == "__main__":
    main()
