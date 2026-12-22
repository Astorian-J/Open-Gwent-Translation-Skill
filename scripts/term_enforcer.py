#!/usr/bin/env python3
"""Term Authority Enforcer.

Validates that a translated text uses the official translations locked during
pre-processing. Catches terms left untranslated (including abbreviations and
aliases) and ambiguous names that were not disambiguated.

Usage:
    python3 term_enforcer.py translated.txt --lock lock.json --direction encn
    python3 term_enforcer.py translated.txt --source source.md --direction cnen
    python3 term_enforcer.py translated.txt --lock lock.json --direction encn --json
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _shared import (
    _GAP,
    _QUOTE_NORM,
    DIRECTIONS,
    build_lock_from_source,
    candidate_english,
    extract_cn_variants,
    get_term_authority,
    json_output,
    locked_abbreviations,
    validate_direction,
)
from check_translation import _unprotected_text


def load_lock(lock_file: Path) -> dict:
    """Load a context lock file."""
    return json.loads(lock_file.read_text(encoding="utf-8"))


def _contains_cjk(target: str) -> bool:
    """Return True if target contains any CJK character."""
    return bool(re.search(r"[一-鿿]", target))


# Quote normalization moved to _shared._QUOTE_NORM (card data also carries
# typographic apostrophes in ENGLISH names — "Manor’s" — so the English-side
# loaders fold through the same table). See its comment there for the why.


# Nouns whose verbal endings spell a different word (united, stated, rating):
# only the plural is accepted for these. Found by scanning the system
# dictionary for every single-word CN->EN lock target that takes an ending.
_NO_VERBAL_ENDING: frozenset[str] = frozenset({"unit", "stat", "rat"})

# Separators inside Chinese names are typed several ways: the card table itself
# writes Vernon Roche as 弗农·罗契 and Ivar Evil-Eye as 伊瓦‧邪眼, and a
# translator may type either for either. They are one character here.
_NAME_SEPARATORS = str.maketrans({"\u2027": "\u00b7", "\u2022": "\u00b7", "\u30fb": "\u00b7"})
# An English gloss in brackets inside a Chinese name — 黄金孽鬼像（GN）卡组,
# 大奖船长 (Jackpot Yago) 卡组 — is not part of the name. A bracketed group
# without a single Han character is dropped, together with the space a
# translator may set around it (黄金孽鬼像 (GN) 卡组: Chinese names hold no
# space, so the two halves are the name once the gloss is gone); brackets
# holding Chinese are the name itself (帝国构造体（战术决策领袖）, 赤诚黑市（带剧情）).
_NON_CJK_BRACKETS = re.compile(r"\s*[(（][^()（）\u4e00-\u9fff]*[)）]\s*")


def cjk_name_text(text: str) -> str:
    """``text`` as the enforcer reads Chinese names in it.

    Lowercased, with the name separators and the English glosses folded away
    (see _NAME_SEPARATORS and _NON_CJK_BRACKETS). A dropped gloss shifts what
    follows it, so spans are computed on this text, never on the original.
    """
    folded = text.lower().translate(_QUOTE_NORM).translate(_NAME_SEPARATORS)
    return _NON_CJK_BRACKETS.sub("", folded)


# A gloss in brackets: a Latin-only bracketed group right after a Chinese
# character (黄金孽鬼像（GN）卡组, 大金北 (Viraxas Zeal)). It tells a leftover
# abbreviation from a gloss. For reading names every such group goes, wherever
# it sits (see cjk_name_text).
_GLOSS_AFTER_CJK = re.compile(rf"(?<=[\u4e00-\u9fff]){_GAP}*[(（][^()（）\u4e00-\u9fff]*[)）]")


def gloss_free_text(text: str) -> str:
    """``text`` lowercased, with the glosses after Chinese characters removed."""
    return _GLOSS_AFTER_CJK.sub("", text.lower().translate(_QUOTE_NORM))


# A conjunction after a bare 孽鬼 makes it one deck in a list (雷蒂娅孽鬼或
# 丹德里恩, 雷蒂娅孽鬼和丹德里恩): not the card written short, and not a
# deck's name either. 和 is one of them; the deck words 和谐 and 同化 are
# excepted in _short_form_uses.
_CONJUNCTIONS = frozenset("与或及而但并且即则和")
# What follows 孽鬼 when it is the card written short instead of its name
# 黄金孽鬼像: a function word or a pronoun (孽鬼是, 孽鬼很强, 孽鬼的, 孽鬼这套,
# 孽鬼比它强, 孽鬼同丹德里恩). None of these begins a deck's name, which is
# made of content words (孽鬼卡组, 孽鬼赏金, 孽鬼跳松); a conjunction is
# neither (see above).
_FUNCTION_WORDS = frozenset(
    "的了吗呢吧啊呀们"                                  # particles
    "是有会能可要应需想算属为"                         # the copula and the auxiliaries
    "在把被对向从给跟替于按照依凭靠比同如"             # prepositions
    "很也都更最就才还再只太又却仍尚未非均皆便越稍略将刚竟必不没"  # adverbs
    "这那它其"                                         # pronouns
    "里"                                               # the locative
)
# 和 and 同 read as function words above, but these begin a deck's name:
# 孽鬼和谐 is the deck GN Harmony, 孽鬼同化 the deck GN assimilate.
_DECK_WORDS = ("和谐", "同化")


def _short_form_uses(text: str, prefix: str, suppress: set[str], name: str = "") -> tuple[int, int]:
    """How often the deck short form of a card's abbreviation names a deck, and
    how often the translation shows the card itself written short.

    GN is 孽鬼 at the start of a deck's name (孽鬼卡组, 孽鬼赏金): `named` counts
    those — 孽鬼 followed by a content word, or by a deck word (和谐, 同化).
    The card itself is 黄金孽鬼像, so the translation shows it written short
    where 孽鬼 stands bare (that is the card Nekker), before a function word or
    a pronoun (孽鬼是, 孽鬼很强, 孽鬼的), or as its own name cut short (孽鬼像
    for `name` 黄金孽鬼像): `itself`. One inside any other known name is
    neither (孽鬼战士): that name's own lock verifies it.

    A 孽鬼 followed by a conjunction (雷蒂娅孽鬼或丹德里恩, 雷蒂娅孽鬼和丹德里恩)
    is one deck in a list: it neither names a deck nor shows the card written
    short. 和谐 and 同化 are deck words, not 和 / 同 (孽鬼和谐, 孽鬼同化).
    A 孽鬼 followed by a verb or an adjective (孽鬼贵, 孽鬼赢) reads as a deck's
    name: the gate cannot tell it from one.
    """
    folded = cjk_name_text(text)
    # What follows `prefix` in the card's own name: 像 in 黄金孽鬼像.
    own_tail = next((v.partition(prefix)[2] for v in name.split("/") if prefix in v), "")
    spans: list[tuple[int, int]] = []
    for known in suppress:
        n = cjk_name_text(known)
        if len(n) > len(prefix) and prefix in n:
            spans += [(m.start(), m.end()) for m in re.finditer(re.escape(n), folded)]
    named = itself = 0
    for m in re.finditer(re.escape(prefix), folded):
        s, e = m.start(), m.end()
        if any(p <= s and e <= q for p, q in spans):
            continue  # inside another known name (孽鬼战士)
        following = folded[e:e + 1]
        if folded.startswith(_DECK_WORDS, e):
            named += 1
        elif (not re.match(r"[\u4e00-\u9fff]", following) or following in _FUNCTION_WORDS
                or (own_tail and folded.startswith(own_tail, e))):
            itself += 1
        elif following not in _CONJUNCTIONS:
            named += 1
    return named, itself


def _short_form_is_a_card(lock: dict, info: dict) -> bool:
    """True where the deck short form is also the official Chinese of another
    locked card (孽鬼: Nekker). The article then names that card, and a bare
    孽鬼 in the translation may be it."""
    short = info["deck_short"]
    return any(other is not info and short in [v.strip() for v in other.get("cn", "").split("/")]
               for other in lock.get("terms", {}).values())


def _abbreviation_leftovers(translation: str, lock: dict) -> list[dict]:
    """Violations for the abbreviations a Chinese output may never keep.

    A card's (GN, OTB) and a faction's (NR, SK): the user ruled that GN is
    always written out and that a faction abbreviation standing alone is the
    faction's full name. Reported once per abbreviation, wherever it sits —
    glued to Chinese (GN卡组) or inside a locked deck name (GN decks, NR
    Devotion Knights) included — and not because the official name is missing
    elsewhere: a gloss in brackets after a Chinese name is no leftover
    (黄金孽鬼像（GN）卡组). Nor is a link, an address or a tag: the format rules
    keep those as they are, so their characters are not the output's wording
    (see check_translation._unprotected_text).
    """
    known: dict[str, str] = {}
    try:
        for entry in get_term_authority()._entries.values():
            for abbrev in locked_abbreviations(entry):
                known.setdefault(abbrev, entry.get("cn", ""))
    except Exception:  # noqa: BLE001 - _build_cjk_suppress reports the failed load as a warning that blocks
        return []
    used: set[str] = set()
    for info in lock.get("terms", {}).values():
        used.update(locked_abbreviations(info))
        # A deck's name carries an abbreviation (GN Movement, Knights NR),
        # also where the table spells the name in lowercase (knights nr).
        used.update(token.upper() for token in re.findall(r"[A-Za-z0-9]+", info.get("canonical_en", ""))
                    if len(token) <= 5 and token.upper() in known)
    text = gloss_free_text(_unprotected_text(translation, None))
    violations = []
    for abbrev in sorted(used):
        count = len(re.findall(rf"(?<![A-Za-z0-9]){re.escape(abbrev.lower())}(?![A-Za-z0-9])", text))
        if count:
            violations.append({
                "term": abbrev,
                "canonical_en": abbrev,
                "expected_cn": known[abbrev],
                "found_in_translation": f"{abbrev} ×{count}",
                "issue_type": "term_left_untranslated",
                "context": get_context_snippet(translation, abbrev),
                "severity": "error",
            })
    return violations


def _inflected_pattern(target: str) -> str:
    """``\b``-anchored pattern for a lowercase English target that also accepts
    the regular inflections of its last word.

    A CN->EN lock holds the dictionary form (brick, seize, spy). Natural English
    writes bricks / bricked / bricking, seizes / seized / seizing, spies /
    spied / spying, and a whole-word match on the base form reported each of
    them as a missing term. Only the regular endings are added; irregular forms
    are not guessed.
    """
    head, _, last = target.rpartition(" ")
    if re.search(r"[^aeiou]y$", last):
        stem, tail = last[:-1], r"(?:y|ies|ied|ying)"
    elif last.endswith("e"):
        stem, tail = last[:-1], r"(?:e(?:s|d)?|ing)"
    else:
        doubled = re.escape(last[-1])
        if re.search(r"(?:s|x|z|ch|sh)$", last):
            plural = "es"
        elif last.endswith("o"):
            plural = "s|es"  # echoes, cargoes — but ratios, pistoles
        else:
            plural = "s"
        verbal = "" if last in _NO_VERBAL_ENDING else rf"|ed|ing|{doubled}(?:ed|ing)"
        stem, tail = last, rf"(?:{plural}{verbal})?"
    head_prefix = re.escape(head + " ") if head else ""
    return rf"\b{head_prefix}{re.escape(stem)}{tail}\b"


def count_occurrences(text: str, targets: list[str], cjk_suppress: set[str] | None = None,
                      inflect: bool = False) -> int:
    """Count how many times any of the targets appears as a whole word/phrase.

    For CJK targets, word boundaries are unreliable (CJK has no delimiters and
    ``\b`` treats every Hanzi as a word char), so a bare substring match is used
    — but with one guard against false positives: an occurrence does NOT count
    when it is part of a longer KNOWN name. Otherwise the official name 希里
    would falsely match inside a different card like 冒牌希里 / 希里：冲刺 and the
    enforcer would report a false pass. ``cjk_suppress`` is the set of lowercased
    known CJK names; any occurrence of ``target`` fully covered by an occurrence
    of a longer suppress-name is absorbed. A structural two-sided boundary is
    deliberately NOT used: Chinese card names are normally glued to verbs /
    particles with no delimiter, so that would drop ~a third of real matches.

    Without ``cjk_suppress`` (other callers) behavior is unchanged bare-substring
    matching. Pure-ASCII/alphabetic targets keep ``\b`` word-boundary matching.
    ``inflect`` additionally accepts the regular English inflections of an
    alphabetic target (see ``_inflected_pattern``); it is for the official
    English of a CN->EN lock, which natural English inflects.
    A single-CJK-character target is a plain substring match: it can only occur
    inside other words (雨 in 下雨岛), so there is no longer name to absorb
    against.

    Chinese names are read on a folded text (see cjk_name_text): an English
    gloss in brackets inside a name does not split it, and a name is found
    whichever separator character it is typed with.
    """
    count = 0
    text_lower = text.lower().translate(_QUOTE_NORM)
    # Folded lazily: most calls pass no Chinese target at all.
    text_cjk: str | None = None
    suppress_norm: set[str] = set()
    for target in targets:
        target = target.strip().lower().translate(_QUOTE_NORM)
        if not target:
            continue
        if _contains_cjk(target):
            if text_cjk is None:
                text_cjk = cjk_name_text(text)
                suppress_norm = {cjk_name_text(n) for n in (cjk_suppress or ())}
            target = cjk_name_text(target)
            # A one-character target (rain → 雨, dragon → 龙, Cow → 牛) has no
            # longer name to be absorbed against: it only occurs inside other
            # words (雨 in 下雨岛). Skipping it, as this used to, made such a
            # lock impossible to pass — the count was 0 whatever the text said.
            longer = [
                n for n in suppress_norm
                if len(target) >= 2 and len(n) > len(target) and target in n
            ]
            if not longer:
                count += len(re.findall(re.escape(target), text_cjk))
                continue
            # Spans of every longer known name actually present in the text.
            spans: list[tuple[int, int]] = []
            for n in longer:
                if n in text_cjk:
                    for m in re.finditer(re.escape(n), text_cjk):
                        spans.append((m.start(), m.end()))
            spans.sort()
            for m in re.finditer(re.escape(target), text_cjk):
                s, e = m.start(), m.end()
                # Covered by some longer-name span [p, q) with p <= s and q >= e.
                # spans are sorted by start; once p > s no earlier span remains.
                absorbed = False
                for p, q in spans:
                    if p > s:
                        break
                    if q >= e:
                        absorbed = True
                        break
                if not absorbed:
                    count += 1
        else:
            if inflect and target[-1].isalpha():
                pattern = _inflected_pattern(target)
            elif re.match(r"[a-z0-9]", target[-1]):
                pattern = rf"\b{re.escape(target)}\b"
            else:
                # Target ends with punctuation (e.g. "Battle Stations!"): a
                # trailing \b would require a word char on the other side and
                # can never match, so use a lookahead instead.
                pattern = rf"\b{re.escape(target)}(?![a-z0-9])"
            count += len(re.findall(pattern, text_lower))
    return count


def _first_occurrence(text: str, form: str) -> re.Match[str] | None:
    """The first occurrence of ``form`` in ``text``, both read lowercased and
    with ASCII quotes; None when the text does not hold it.

    A Chinese form is a plain substring, as in count_occurrences (one
    character included); any other must stand as a whole word, with an ASCII
    boundary as in _abbreviation_leftovers — Python's \\b takes Chinese for a
    word character, so a leftover abbreviation glued to Chinese (两张GN卡组)
    would otherwise read as absent. One function for the snippet a violation
    quotes and for the offset it is reported at, so the two cannot disagree
    about where a form occurs.
    """
    form = form.lower().translate(_QUOTE_NORM)
    folded = text.lower().translate(_QUOTE_NORM)
    if _contains_cjk(form):
        return re.search(re.escape(form), folded)
    return re.search(rf"(?<![A-Za-z0-9]){re.escape(form)}(?![A-Za-z0-9])", folded)


def get_context_snippet(text: str, target: str, radius: int = 30) -> str:
    """Return a short snippet around the first occurrence of target."""
    match = _first_occurrence(text, target)
    if not match:
        return ""
    start = max(0, match.start() - radius)
    end = min(len(text), match.end() + radius)
    snippet = text[start:end].replace("\n", " ")
    return snippet.strip()


def _longest_common_substring(variants: list[str]) -> str:
    """Find the longest substring present in every variant."""
    if not variants:
        return ""
    shortest = min(variants, key=len)
    best = ""
    for start in range(len(shortest)):
        for end in range(start + 1, len(shortest) + 1):
            candidate = shortest[start:end]
            if len(candidate) <= len(best):
                continue
            if all(candidate in v for v in variants):
                best = candidate
    return best


def _locked_phrase_disambiguates(
    ambiguous_variants: list[str],
    locked_phrases: set[str],
    translation: str = "",
) -> bool:
    """Return True if a disambiguating locked phrase is present in the translation.

    The ambiguous base is approximated as the longest substring common to all
    Chinese variants (e.g. for Arachas variants the common substring is '蟹蜘蛛').
    The base counts as disambiguated only when some locked phrase that contains
    it actually appears in the translation; a bare base used elsewhere is still
    flagged. ``translation`` defaults to "" so a forgotten caller never silently
    passes a term.
    """
    if not ambiguous_variants:
        return False
    base = _longest_common_substring(ambiguous_variants)
    if not base:
        return False
    # ``translation`` is already folded (cjk_name_text); the phrases must be
    # read the same way or a separator typed differently hides the phrase.
    return any(base in phrase and cjk_name_text(phrase) in translation
               for phrase in locked_phrases)


def _build_cjk_suppress(lock: dict) -> tuple[set[str], list[str]]:
    """Set of lowercased known CJK names for count_occurrences absorption.

    Draws from the full TermAuthority CN index (so 希里 is absorbed by ANY known
    longer name like 冒牌希里, even one absent from this article's lock) plus this
    lock's own CN / variant phrases. Stops a short official CN from falsely
    matching inside a different, longer known name (false positive -> false pass).
    A slashed cell of a table (攻城北 / 围攻北) lists several writings of one
    term: the string as a whole is no name and stays out — left in, it absorbed
    both writings when a translation copied the cell as written.

    Returns ``(suppress, degraded)``: ``degraded`` lists human-readable warnings
    when the suppress set could not be built completely (TermAuthority load
    failure). Degradation can flip a BLOCKED into a false PASS, so callers must
    surface it as an issue, not a hint.
    """
    suppress: set[str] = set()
    degraded: list[str] = []
    try:
        ta = get_term_authority()
        suppress.update(cn.lower() for cn in ta.cn_entries if "/" not in cn)
    except Exception as e:
        # A failed TermAuthority load leaves the suppress set incomplete, so a
        # short official CN may be falsely counted inside a longer known name
        # (false positive -> false pass) — surface it instead of hiding it.
        msg = (f"TermAuthority failed to load ({e}); CJK suppress list "
               f"incomplete — results may contain false positives.")
        degraded.append(msg)
        print(f"[WARN] {msg}", file=sys.stderr)
    for info in lock.get("terms", {}).values():
        cn = info.get("cn", "")
        if cn:
            for v in cn.split("/"):
                v = v.strip()
                if v:
                    suppress.add(v.lower())
        for var in info.get("variants", []):
            vcn = var.get("cn", "")
            if vcn and "/" not in vcn:
                suppress.add(vcn.lower())
    return suppress, degraded


def enforce_terms(translated_path: Path, lock: dict, direction: str) -> dict:
    """Check translated text against the lock table (direction-aware).

    EN->CN (encn): each locked term's official Chinese must appear in the Chinese
    translation; an English/abbrev/alias left behind is untranslated; neither is
    missing-or-literal.

    CN->EN (cnen): the mirror — each locked term's official English must appear in
    the English translation (a regular inflection counts: `bricks`, `banished`,
    `tutoring`); the Chinese source form left behind is untranslated;
    neither is missing-or-literal. A collision (one Chinese name -> several
    English cards) passes when ANY candidate English is present.

    direction is the task's own ("encn" / "cnen"), supplied by the caller — the
    same value every other checker in the run received, so the gate can never
    verify one language here and another elsewhere.

    Returns:
        dict with violation_count, violations, pass_count, locked_terms_checked,
        warnings (degradation notices, e.g. CJK suppress built incompletely —
        these can flip a BLOCKED into a false PASS and must block finalization).
        violations is in report order: those the translation can be pointed at
        come where the source form first occurs, the missing ones after them
        by term (see report_key).
    """
    translation = translated_path.read_text(encoding="utf-8")
    validate_direction(direction)
    is_cnen = direction == "cnen"
    violations: list[dict] = []
    passed = 0
    checked = 0

    # Locked Chinese phrases from the lock. An ambiguous base is treated as
    # disambiguated only when a locked phrase containing it appears in the
    # translation (see _locked_phrase_disambiguates).
    locked_cn_phrases = extract_cn_variants(lock)
    # Known CJK names used to absorb false-positive substring matches.
    suppress, degraded_warnings = _build_cjk_suppress(lock)
    if not is_cnen:
        violations.extend(_abbreviation_leftovers(translation, lock))

    for term, info in lock.get("terms", {}).items():
        status = info.get("status", "pending")
        variants = info.get("variants", [])

        if status == "ambiguous" and variants:
            checked += 1
            if is_cnen:
                # Collision: one Chinese name -> several official English names.
                # Any of them present in the (English) translation passes — the
                # same forms the pack lists under "take any of these".
                candidate_ens = candidate_english(variants)
                found = count_occurrences(translation, candidate_ens, inflect=True) > 0
                expected = " / ".join(candidate_ens)
            else:
                name_text = cjk_name_text(translation)
                variant_cns = [v["cn"] for v in variants if v.get("cn")]
                found = any(cjk_name_text(vcn) in name_text for vcn in variant_cns) or \
                    _locked_phrase_disambiguates(variant_cns, locked_cn_phrases, name_text)
                expected = " / ".join(variant_cns)
            if found:
                passed += 1
            else:
                v = {
                    "term": term,
                    "canonical_en": info.get("canonical_en", term),
                    "expected_cn": "" if is_cnen else expected,
                    "found_in_translation": "",
                    "issue_type": "ambiguous_not_disambiguated",
                    "context": get_context_snippet(translation, term),
                    "severity": "error",
                }
                if is_cnen:
                    v["expected_en"] = expected
                violations.append(v)
            continue

        if status not in ("confirmed", "auto_locked"):
            continue

        if is_cnen:
            canonical_en = info.get("canonical_en", "")
            if not canonical_en:
                continue
            checked += 1
            cn_source = info.get("cn", "") or term
            en_targets = [canonical_en]
            # Slashed canonicals ("cost/fee", "Buff / Boost") list alternative
            # official renderings — match any single one, never the literal
            # slashed string.
            for part in canonical_en.split("/"):
                p = part.strip()
                if p and p not in en_targets:
                    en_targets.append(p)
            for alias in info.get("aliases", []):
                en_targets.append(alias.strip())
            for abbrev in info.get("abbrevs", []):
                en_targets.append(abbrev.strip())
            # Natural English inflects the locked dictionary form (it bricks,
            # banished, tutoring); each is the official term in use.
            en_in_translation = count_occurrences(translation, en_targets, inflect=True)
            cn_in_translation = (
                count_occurrences(translation, [cn_source], cjk_suppress=suppress)
                if cn_source else 0
            )
            if en_in_translation > 0:
                passed += 1
            elif cn_in_translation > 0:
                # Chinese source form left in the English output — untranslated.
                violations.append({
                    "term": term,
                    "canonical_en": canonical_en,
                    "expected_cn": "",
                    "expected_en": canonical_en,
                    "found_in_translation": cn_source,
                    "issue_type": "term_left_untranslated",
                    "context": get_context_snippet(translation, cn_source),
                    "severity": "error",
                })
            else:
                # Neither official English nor the CN source form appears — the
                # term may be missing or rendered with an unrecognized phrase.
                violations.append({
                    "term": term,
                    "canonical_en": canonical_en,
                    "expected_cn": "",
                    "expected_en": canonical_en,
                    "found_in_translation": "",
                    "issue_type": "term_missing_or_literal",
                    "context": get_context_snippet(translation, canonical_en),
                    "severity": "error",
                })
            continue

        # --- EN->CN (existing) ---
        cn_term = info.get("cn", "")
        if not cn_term:
            continue

        checked += 1
        canonical_en = info.get("canonical_en", term)
        cn_variants = [v.strip() for v in cn_term.split("/") if v.strip()]

        # Targets that should NOT appear in the target-language text.
        en_targets = [canonical_en, term]
        for abbrev in info.get("abbrevs", []):
            en_targets.append(abbrev.strip())
        for alias in info.get("aliases", []):
            en_targets.append(alias.strip())

        en_in_translation = count_occurrences(translation, en_targets)
        cn_in_translation = count_occurrences(translation, cn_variants, cjk_suppress=suppress)
        if not cn_in_translation and info.get("deck_short"):
            # GN is also written 孽鬼 xx where the source names a deck with it
            # (see _abbreviation_leftovers). A deck may be named with either
            # form of the card, 黄金孽鬼像卡组 or 孽鬼卡组; the card itself is
            # not written short. Where the translation shows it so (孽鬼是,
            # 孽鬼像), the deck's names do not help — unless 孽鬼 is another
            # locked card's Chinese (Nekker), which a bare 孽鬼 may be.
            if info.get("type") == "deck_name":
                cn_in_translation = count_occurrences(translation, [info["deck_short"]], cjk_suppress=suppress)
            else:
                named, itself = _short_form_uses(translation, info["deck_short"], suppress, info.get("cn", ""))
                # 黄金孽鬼像卡组: the full name inside the deck's longer name,
                # which the count above absorbed.
                named += count_occurrences(translation, cn_variants)
                cn_in_translation = 0 if itself and not _short_form_is_a_card(lock, info) else named

        if cn_in_translation > 0:
            passed += 1
        elif en_in_translation > 0:
            # English/abbreviation/alias still present — untranslated.
            violations.append({
                "term": term,
                "canonical_en": canonical_en,
                "expected_cn": cn_term,
                "found_in_translation": ", ".join(
                    t for t in en_targets
                    if count_occurrences(translation, [t], cjk_suppress=suppress) > 0
                ) or "(english term)",
                "issue_type": "term_left_untranslated",
                "context": get_context_snippet(translation, term),
                "severity": "error",
            })
        else:
            # Neither official CN nor EN/abbrev appears — term may be missing
            # or translated literally with an unrecognized phrase.
            violations.append({
                "term": term,
                "canonical_en": canonical_en,
                "expected_cn": cn_term,
                "found_in_translation": "",
                "issue_type": "term_missing_or_literal",
                "context": get_context_snippet(translation, term),
                "severity": "error",
            })

    # Report order. A violation the translation can be pointed at — the source
    # form it still shows (found_in_translation), or else the locked term
    # itself, as for a bare ambiguous base — comes where that form first
    # occurs, so the repair loop walks the translation top to bottom. A term
    # that is simply missing has nothing to point at and follows, by term.
    # Until now the violations came in the lock's own order, as found.
    def report_key(violation: dict) -> tuple[bool, int, str, str]:
        found = violation["found_in_translation"]
        # A leftover abbreviation is listed with its count ("GN ×2").
        forms = ([re.sub(r" ×\d+$", "", form) for form in found.split(", ")]
                 if found not in ("", "(english term)") else [violation["term"]])
        offsets = [m.start() for form in forms
                   if (m := _first_occurrence(translation, form))]
        term = violation["term"]
        return not offsets, min(offsets, default=0), term.lower(), term

    violations.sort(key=report_key)

    # Additive: precise, agent-actionable fields so a BLOCKED report tells the
    # agent exactly what to fix. expected_official is the official rendering to
    # use (CN for EN->CN, EN for CN->EN; a " / "-joined option list for a
    # collision / ambiguous name). offending_quote is the locatable snippet in
    # the translation (empty when the term is simply absent -> nothing to point
    # at). existing fields (expected_cn / expected_en / found_in_translation /
    # context) are preserved for back-compat.
    for v in violations:
        v["expected_official"] = v.get("expected_en") or v.get("expected_cn", "")
        v["offending_quote"] = v.get("context", "")

    return {
        "violation_count": len(violations),
        "violations": violations,
        "pass_count": passed,
        "locked_terms_checked": checked,
        "direction": direction,
        "warnings": degraded_warnings,
    }


def main():
    parser = argparse.ArgumentParser(description="Term Authority Enforcer")
    parser.add_argument("translated", help="Translated file to check")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--lock", help="Context lock JSON file")
    group.add_argument("--source", help="Source file (auto-build lock)")
    parser.add_argument("--direction", choices=DIRECTIONS, required=True,
                        help="Translation direction (EN->CN or CN->EN): which language the locked terms must appear in")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    args = parser.parse_args()

    translated_path = Path(args.translated)
    if not translated_path.exists():
        if args.json:
            json_output(None, errors=[f"translated file not found: {args.translated}"], exit_code=1)
        print(f"Error: translated file not found: {args.translated}")
        sys.exit(1)

    if args.lock:
        lock_file = Path(args.lock)
        if not lock_file.exists():
            if args.json:
                json_output(None, errors=[f"lock file not found: {args.lock}"], exit_code=1)
            print(f"Error: lock file not found: {args.lock}")
            sys.exit(1)
    else:
        source_path = Path(args.source)
        if not source_path.exists():
            if args.json:
                json_output(None, errors=[f"source file not found: {args.source}"], exit_code=1)
            print(f"Error: source file not found: {args.source}")
            sys.exit(1)
        lock_file = build_lock_from_source(source_path, args.direction)

    try:
        lock = load_lock(lock_file)
    finally:
        if not args.lock:
            # --source builds a /tmp/gwent_lock_*.json temp lock (the caller
            # owns cleanup, per build_lock_from_source's contract).
            lock_file.unlink(missing_ok=True)
    result = enforce_terms(translated_path, lock, args.direction)

    # Degradation (e.g. CJK suppress built incompletely) can flip a BLOCKED
    # into a false PASS, so it counts as an issue everywhere: JSON exit code,
    # the plain "Issues:" total (the guard parses it), and the final verdict.
    issue_total = result["violation_count"] + len(result["warnings"])

    if args.json:
        json_output(result, exit_code=1 if issue_total > 0 else 0)

    print("=" * 60)
    print("TERM AUTHORITY ENFORCEMENT")
    print("=" * 60)
    print()
    print(f"Checked: {result['locked_terms_checked']} locked terms")
    print(f"Passed:  {result['pass_count']}")
    print(f"Issues:  {issue_total}")
    print()

    if result["violations"]:
        print("VIOLATIONS")
        print("-" * 60)
        for v in result["violations"]:
            print(f"- {v['term']} ({v['issue_type']})")
            expected = v.get("expected_en") or v.get("expected_cn", "")
            print(f"  Expected: 「{expected}」")
            if v["found_in_translation"]:
                print(f"  Found:    「{v['found_in_translation']}」")
            if v.get("context"):
                print(f"  Context:  ...{v['context']}...")
            print()

    if result["warnings"]:
        print("DEGRADED")
        print("-" * 60)
        for w in result["warnings"]:
            print(f"- {w}")
        print()

    if issue_total > 0:
        print("[BLOCKED] Term authority violations must be resolved before finalizing.")
        sys.exit(1)

    print("[PASS] All locked terms correctly translated.")
    sys.exit(0)


if __name__ == "__main__":
    main()
