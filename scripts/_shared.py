#!/usr/bin/env python3
"""Shared utilities for gwent-translation-pro scripts.

Extracted to eliminate duplication of proper-noun extraction logic
across the checkers (learn.py, context_lock.py, check_translation.py, …).
"""

import json
import re
import sys

# Quote-shape normalization: card data and sources mix typographic and ASCII
# quotes ("Manor’s" vs "Manor's"). Everything that compares English names
# key-side folds through this table so both shapes meet.
_QUOTE_NORM = str.maketrans({
    "“": '"', "”": '"',
    "‘": "'", "’": "'",
})
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

# --- JSON output helper (agent-agnostic) ---


def json_output(data: Any, errors: list[str] | None = None, exit_code: int = 0) -> None:
    """Print a standard JSON envelope to stdout and exit.

    Args:
        data: Command-specific structured payload.
        errors: High-level error messages (not individual translation issues).
        exit_code: Process exit code. 0 means success; non-zero means failure.
    """
    import json

    if errors is None:
        errors = []

    envelope = {
        "success": exit_code == 0,
        "exit_code": exit_code,
        "data": data,
        "errors": errors,
    }

    print(json.dumps(envelope, ensure_ascii=False, indent=2))
    sys.exit(exit_code)


# --- Translation direction ---

# The task's translation direction: EN->CN ("encn") or CN->EN ("cnen"). It is a
# required parameter everywhere terms are extracted or checked — never inferred
# from the text, which is how a Chinese source full of English card names used
# to be read as English.
DIRECTIONS = ("encn", "cnen")


def validate_direction(direction: str) -> str:
    """Return `direction` when it is a known task direction, else raise ValueError.

    The CLI guards this with argparse choices; library callers have no such
    guard, and a misspelt direction would otherwise fall through to the EN->CN
    branch and produce a verdict for the wrong task.
    """
    if direction not in DIRECTIONS:
        raise ValueError(f"direction must be one of {DIRECTIONS}, got {direction!r}")
    return direction


# --- --verbose-terms output sizing ---

# Default cap for term/violation lists in --json output. Without --verbose-terms a
# report emits COUNTS plus this many entries (top N); with --verbose-terms it emits
# the full list. Keeps a card-heavy article from flooding agent context.
TERMS_SUMMARY_TOP_N = 5


def terms_summary(items, verbose: bool, n: int = TERMS_SUMMARY_TOP_N):
    """Return the full list when ``verbose`` else the first ``n`` items.

    Callers still report the true total count separately, so the default mode is
    "counts + top N" and ``--verbose-terms`` switches to the complete list.
    """
    return list(items) if verbose else list(items)[:n]


def format_issue(issue) -> str:
    """Render one checker issue as a single human-readable line.

    Tolerates the shapes the sub-checkers emit: term/expected pairs from
    term_enforcer, category+message dicts from check_translation, plain
    message dicts from the residue scan, or bare strings.
    """
    if not isinstance(issue, dict):
        return str(issue)
    parts: list[str] = []
    if issue.get("term"):
        parts.append(f"「{issue['term']}」")
    if issue.get("expected_official"):
        parts.append(f"-> {issue['expected_official']}")
    if issue.get("category"):
        parts.append(f"[{issue['category']}]")
    if issue.get("rule_id"):
        parts.append(f"[{issue['rule_id']}]")
    msg = issue.get("message") or issue.get("label") or issue.get("offending_quote")
    if msg:
        parts.append(str(msg))
    return " ".join(parts) if parts else json.dumps(issue, ensure_ascii=False)


def parse_ta_envelope(parsed) -> tuple[bool, int, list[dict], str | None]:
    """Single-point interpretation of a term_enforcer JSON envelope.

    Returns (passed, violation_count, violations, error_detail).

    Fail-closed rules (judge by VALUE, not key — json_output error envelopes
    carry "data": null with the key present):
      - parsed not a dict / data not a dict  -> (False, 1, [], error_detail)
      - degraded warnings count as violations and flip passed to False (a
        degraded checker must never read as "no violations")

    Every consumer of term_enforcer output goes through here so the
    interpretation can never drift between checkers again.
    """
    if not isinstance(parsed, dict) or not isinstance(parsed.get("data"), dict):
        errors = parsed.get("errors") if isinstance(parsed, dict) else None
        detail = "; ".join(str(e) for e in errors) if errors else "no usable data"
        return False, 1, [], detail
    data = parsed["data"]
    degraded = data.get("warnings", [])
    violations = list(data.get("violations", []))
    for w in degraded:
        violations.append({
            "term": "[checker warning]",
            "expected_official": "term_enforcer degraded",
            "severity": "error",
            "offending_quote": w,
        })
    count = data.get("violation_count", 0) + len(degraded)
    ok = data.get("violation_count", 0) == 0 and not degraded
    return ok, count, violations, None


# --- Regex patterns ---

# Word classes cover the Latin-1 accented letters — excluding the ×(U+00D7)
# and ÷(U+00F7) sign codepoints that sit inside the raw À-ÿ range — so names
# like "Dana Méadbh", "Eithné: Mother" and accent-initial "Éibhear Hattori"
# extract exactly like ASCII names.
_ACC_UPPER = "A-ZÀ-ÖØ-Þ"       # word-initial capitals (incl. É, À, Ø...)
_ACC_LOWER = "a-zà-öø-ÿ"       # lowercase (incl. é, à, ø...)
_ACC_ANY = "A-Za-zÀ-ÖØ-öø-ÿ"   # any-case letters

CARD_NAME_PATTERN = re.compile(
    rf'\b([{_ACC_UPPER}][{_ACC_ANY}]*(?:\'[{_ACC_ANY}]+)?(?:\s+[{_ACC_UPPER}][{_ACC_ANY}]*(?:\'[{_ACC_ANY}]+)?){{0,2}}:\s*(?:The\s+)?'
    rf'[{_ACC_UPPER}][{_ACC_ANY}]*(?:\'[{_ACC_ANY}]+)?(?:\s+[{_ACC_UPPER}][{_ACC_ANY}]*(?:\'[{_ACC_ANY}]+)?){{0,2}})\b'
)

ABBREVIATION_PATTERN = re.compile(r'\b([A-Z]{2,5})\b')

# Function words (articles, prepositions, conjunctions) that can appear
# between capitalized words in card names (e.g., "Geralt of Rivia",
# "Filavandrel aén Fidháil", "Horst Borsodi").
FUNCTION_WORDS: frozenset[str] = frozenset({
    "of", "the", "in", "a", "an", "to", "for", "and", "or",
    "de", "en", "el", "il", "la", "na", "van", "von", "zu",
    "var", "aep", "di", "du", "del", "den", "der", "dos",
    "aén", "áen",  # Elven function words (e.g., Filavandrel aén Fidháil)
})

# --- Skip sets ---

# Minimal skip words: the extractors below and check_translation.py use them.
SKIP_WORDS_MINIMAL: frozenset[str] = frozenset({
    "The", "This", "That", "These", "Those", "They", "There", "Then",
    "When", "What", "Where", "Which", "While", "Although", "However",
})

# Phrases in which a keyword word is ordinary English, not the Gwent keyword.
# The single-word term scan blanks them first: "in order to" must not lock
# `order`, "a gold mine" must not lock `gold`. Both blocked correct
# translations with nothing to fix. Grows as false locks surface.
COMMON_WORD_FRAMES: tuple[str, ...] = (
    "in order to", "in order for", "in order that",
    "gold mine", "gold mines",
    # "no-unit Deathwish": the compound names a deck trait, not the keyword
    # unit. Locked as the keyword it demanded 单位, while the quick tables
    # render no-unit decks 气宗.
    "no-unit",
)
# Any whitespace between the words, a line break included: hard-wrapped text
# writes "in order\nto". The replacement keeps the length, see the scan.
_COMMON_WORD_FRAMES_RE = re.compile(
    "|".join(r"\s+".join(re.escape(w) for w in phrase.split())
            for phrase in sorted(COMMON_WORD_FRAMES, key=len, reverse=True)))

# Full skip words used by learn.py for false-positive filtering.
# Kept intentionally small and focused on words that are genuinely not Gwent terms.
# Common adjective/adverb comparative/superlative forms are filtered via regex in
# the extraction functions rather than being enumerated here.
SKIP_WORDS_FULL: frozenset[str] = frozenset({
    # Articles and determiners
    "The", "A", "An", "This", "That", "These", "Those", "It", "Its",
    "Such", "Each", "Every", "All", "Both", "Either", "Neither",
    # Table/label markers — BC ranking tables and data dumps carry these as
    # column headers/footnotes (e.g. "| NOTE |"), never as terms.
    "Note", "Rank", "Name", "Type", "Date", "Total", "Top",
    # Personal pronouns
    "He", "She", "They", "We", "You", "I", "Me", "My", "His", "Her",
    "Their", "Our", "Your", "One", "Ones",
    # Common conjunctions
    "And", "Or", "But", "If", "Then", "Than", "Because", "Since", "Until",
    "Although", "However", "Therefore", "While", "Whereas",
    # Common interrogatives / relatives
    "When", "Where", "Why", "How", "What", "Who", "Which", "Whose", "Whom",
    # Common prepositions
    "In", "On", "At", "To", "For", "Of", "With", "From", "By", "About",
    "Into", "Onto", "Upon", "Over", "Under", "Above", "Below", "Between",
    "Among", "Through", "Throughout", "Across", "Along", "Against", "Toward",
    "Towards", "Before", "After", "During", "Within", "Without", "Behind",
    "Beyond", "Beside", "Besides", "Inside", "Outside", "Off", "Up", "Down",
    "Like", "As", "Near", "Around",
    # Common adverbs
    "Very", "Quite", "Rather", "Really", "Just", "Only", "Also", "Too",
    "Even", "Still", "Yet", "Already", "Always", "Never", "Often", "Sometimes",
    "Usually", "Maybe", "Perhaps", "Probably", "Possibly", "Certainly",
    "Definitely", "Actually", "Basically", "Essentially", "Generally",
    "Typically", "Finally", "Eventually", "Previously", "Currently",
    # Common generic adjectives
    "New", "Old", "Good", "Bad", "Big", "Small", "Long", "Short", "High",
    "Low", "Great", "Little", "Large", "Many", "Much", "More", "Most",
    "Some", "Any", "Other", "Another", "Same", "Different", "Own",
    "First", "Second", "Third", "Last", "Next", "Previous",
    # Common generic verbs / verb forms that are not card names
    "Is", "Are", "Was", "Were", "Be", "Been", "Being", "Have", "Has", "Had",
    "Do", "Does", "Did", "Done", "Get", "Gets", "Got", "Gotten", "Make",
    "Makes", "Made", "Take", "Takes", "Took", "Taken", "Come", "Comes", "Came",
    "Go", "Goes", "Went", "Gone", "See", "Sees", "Saw", "Seen", "Know",
    "Knows", "Knew", "Known", "Think", "Thinks", "Thought", "Use", "Uses",
    "Used", "Find", "Finds", "Found", "Give", "Gives", "Gave", "Given",
    "Tell", "Tells", "Told", "Work", "Works", "Worked", "Call", "Calls",
    "Called", "Try", "Tries", "Tried", "Need", "Needs", "Needed", "Feel",
    "Feels", "Felt", "Become", "Becomes", "Became", "Become", "Leave",
    "Leaves", "Left", "Put", "Puts", "Mean", "Means", "Meant", "Keep",
    "Keeps", "Kept", "Let", "Lets", "Begin", "Begins", "Began", "Begun",
    "Seem", "Seems", "Seemed", "Help", "Helps", "Helped", "Show", "Shows",
    "Showed", "Shown", "Hear", "Hears", "Heard", "Play", "Plays", "Played",
    "Run", "Runs", "Ran", "Move", "Moves", "Moved", "Live", "Lives", "Lived",
    "Believe", "Believes", "Believed", "Bring", "Brings", "Brought",
    "Happen", "Happens", "Happened", "Stand", "Stands", "Stood",
    # Numbers as words
    "Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight",
    "Nine", "Ten", "Eleven", "Twelve", "Twenty", "Thirty", "Hundred",
    "Thousand", "Million",
})


# Pattern for common English comparative/superlative adjectives and adverbs.
# Used as a fallback filter so the literal skip list does not need to enumerate
# every possible form.
_SKIP_COMPARATIVE_RE = re.compile(r'^[A-Z][a-z]+(er|est)$')


def is_likely_common_word(word: str) -> bool:
    """Return True if word looks like a common English word, not a card name.

    Combines the curated skip list with regex patterns for common suffixes.
    """
    if word in SKIP_WORDS_FULL:
        return True
    return bool(_SKIP_COMPARATIVE_RE.match(word))


# --- Aggressive card-variant matching -------------------------------------
# Catch-all layer for source-text card-name VARIANTS the strict regex
# extractors miss: "Double-Bladed Dagur" -> Dagur Two Blades (reverse
# containment), "Geraltt of Rivia" -> Geralt of Rivia (edit distance),
# "Schirru" -> Schirrú (accent-insensitive). Applied AFTER the strict
# extractors in get_all_for_text so exact matches keep their fast path.

CARD_VARIANT_MIN_TOKEN = 4   # reverse-containment: source-token min length (chars)
CARD_FUZZY_MAX_EDIT = 2      # normalized Levenshtein threshold for a fuzzy match (long tokens)
CARD_FUZZY_MIN_TOKEN = 5     # edit-distance source-token min length (short = noisy)
# Short tokens use a TIGHTER edit-distance threshold so a 6-char game keyword
# cannot fuzzy-lock an unrelated card 2 edits away (Deploy -> Decoy). Real
# single-char typos (Geraltt -> Geralt, 7 chars) and accent / reverse-containment
# variants (Schirru, Dagur, Froth) are unaffected.
CARD_FUZZY_SHORT_MAXLEN = 6
CARD_FUZZY_SHORT_MAX_EDIT = 1

# High-frequency game verbs / mechanics words that are NEVER card names but
# fuzzy- or substring-match one (Deploy -> Decoy, Boost -> 布荷特). Excluded from
# aggressive card matching outright; they belong to the keyword/terminology layer.
# (self._game_terms is the authoritative dynamic check; this set covers common
# verbs that may be typed as competitive/other and so absent from _game_terms.)
AGGRESSIVE_SKIP_GAME_WORDS: frozenset[str] = frozenset({
    "deploy", "deployed", "play", "played", "draw", "draws", "summon", "summoned",
    "bleed", "bleeding", "boost", "boosted", "order", "ordered", "armor",
    "cost", "buff", "buffed", "nerf", "nerfed", "discard", "banish", "heal",
    "damage", "lock", "locked", "reveal", "revealed", "spawn", "transform",
    "destroy", "purify", "poison", "shield",
})

# Common English nouns/adjectives that complete exactly one card name and so
# would be false-positive reverse-containment hits (Baron->Bloody Baron,
# Rain->Torrential Rain, Justice->Novigradian Justice). Proper card nouns
# (Donimir, Erland, Froth, Dagur) are NOT here. Grows as new collisions surface.
CARD_VARIANT_COMMON_WORDS: frozenset[str] = frozenset({
    "armor", "aristocrats", "baron", "books", "boost", "cache", "cave", "combat",
    "compass", "cost", "covenant", "decision", "dormant", "formation", "gale",
    "gift", "glory", "golem", "jackal", "justice", "knight", "lady", "larva",
    "lined", "muscle", "order", "poet", "rain", "scroll", "season", "seductress",
    "senior", "sentinel", "shadows", "stations", "steel", "sunset",
    "tainted", "thug", "wanderers", "zeal",
    # common fantasy/game nouns that also complete card names
    "blood", "fire", "storm", "gold", "wind", "death", "dream", "vision",
    "curse", "blessing", "rite", "ritual", "oath", "vow", "tome", "blade",
    "spear", "helm", "gem", "bone", "ash", "mist", "frost", "flame",
    "tomb", "tower", "gate", "bridge", "master", "guard", "warrior",
    "soldier", "hunter", "scout", "priest", "beast", "dragon", "wolf",
    "bear", "tree", "stone", "silver",
    # common English prose words that aggressive-matched onto card names.
    # right (from "Right now"), main / northern / seeing / shadow are not cards;
    # wagon is the fuzzy source that wrongly matched Dagon (-> "货车").
    # eternal is the fuzzy source that wrongly matched Ethereal (-> "虚无");
    # no card is named exactly "Eternal" (Eternal Fire/The Eternal Eclipse lock as full names).
    "main", "northern", "right", "seeing", "shadow", "wagon", "eternal",
})

# Single capitalized token (Latin accents / apostrophes / hyphens OK).
_VARIANT_TOKEN_RE = re.compile(r"[A-Z][A-Za-zÀ-ÿ'’\-]*")


def _fold_ascii(s: str) -> str:
    """Lowercase + NFKD accent-fold + drop non-alphanumerics.

    Accent/typo-insensitive comparison key: "Schirrú" and "Schirru" both fold to
    "schirru"; "Geralt of Rivia" folds to "geraltofrivia".
    """
    import unicodedata
    s = unicodedata.normalize("NFKD", s).lower()
    return re.sub(r"[^a-z0-9]", "", s)


def _fold_words(s: str) -> str:
    """Lowercase, accent-folded, one space between words.

    A name is one word across its apostrophes ("Avallac'h" -> avallach); the
    possessive 's is not part of the name ("Cleaver's Muscle" -> cleaver s
    muscle, so Cleaver is still found in it). A hyphen separates words like
    any punctuation does ("Half-Elf Hunter" -> half elf hunter): the table's
    name and the article's fold alike, while "Zeal-driven" leaves zeal a word
    of its own and "Rain Renfri Beasts-style" still holds the name. Everything
    else that is not a letter or a digit separates words, however it is
    written (line break, NBSP, punctuation). A term folded this way can only
    be found where it stands as whole words — never inside another word
    (border does not hold order) and never across two ("Red Haze a lot" does
    not hold zeal).
    """
    import unicodedata
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"['’]s(?![a-z])", " s", s)
    s = re.sub(r"['’]", "", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _find_whole(folded: str, term: str) -> list[re.Match[str]]:
    """Occurrences of `term` in `folded`, both already folded by _fold_words."""
    return list(re.finditer(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", folded))


def _at_word_edges(folded: str, m: "re.Match[str]") -> bool:
    """True where the match `m` stands as whole words in a text folded by _fold_words."""
    before = m.start() == 0 or not folded[m.start() - 1].isalnum()
    after = m.end() == len(folded) or not folded[m.end()].isalnum()
    return before and after


# A deck described in the article's own words: "<term> with <card>" ("greedy
# Patricidal Fury with Regis", "but Zeal with Viraxas"). The table's
# descriptive names nearly all read this way, and an article makes them up on
# the spot. The term in front of "with" is then part of the deck's name and is
# not locked on its own; the card after it is locked as anywhere else.
# Prose is not a deck: the run before "with" has to end with a locked card,
# keyword or term — an ambiguous card base does not do ("I beat John with
# Geralt") — and the run after it has to be exactly one locked card, a base
# included ("Pair Order with Zeal", "Zeal with Viraxas's help", "Units with
# Zeal" and "…with Regis\nDevotion Knights is strong" are not covered). A
# deck nickname in front of "with" is a nickname followed by a phrase, not a
# new name: it stays locked, wherever it sits.
#
# Space between words on one line: a space, a tab, or a no-break space — text
# pasted from a web page often has one between every pair of words. Never a
# line break: what the rules here read as one name ends with the line.
_GAP = r"[ \t\u00a0\u202f]"
_DECK_EXPRESSION_RE = re.compile(
    rf"(?<![A-Za-z0-9_])((?:[A-Z][\w'\u2019:\-]*{_GAP}+)+)with{_GAP}+((?:[A-Z][\w'\u2019:\-]*{_GAP}*)+)")

# What may sit between a deck name and the faction abbreviation that belongs
# to it: spaces, and an opening bracket when the abbreviation follows the
# name ("Devotion Knights (NR)"), the possessive and a closing bracket when it
# comes first ("NR's Devotion Knights"). Never a line break: the abbreviation
# of one paragraph is not part of a deck named in the next.
_AFTER_DECK_GAP = re.compile(rf"{_GAP}*(?:[(\[/]{_GAP}*)?")
_BEFORE_DECK_GAP = re.compile(rf"{_GAP}*(?:['\u2019]s)?{_GAP}*[\)/\]]*{_GAP}*")


def _cover_deck_expressions(results: list[dict], text: str, covers: list[str]) -> set[str]:
    """Cover every "<term> with <card>" deck expression of `text`.

    The expression joins `covers`, so the term in front of "with" is no longer
    locked on its own where that is its only occurrence. Returns the canonical
    names of the cards after "with": they lie inside the expression but stay
    locked as anywhere else. An ambiguous base after "with" is kept too: the
    entry is the base, and it is never dropped as subsumed.
    """
    by_surface: dict[str, dict] = {}
    for r in results:
        for spelling in (r["term"], r.get("canonical_en", "")):
            if spelling:
                by_surface.setdefault(spelling.lower(), r)
    heads = sorted((s for s, r in by_surface.items()
                    if r.get("type") in ("card", "keyword", "terminology", "competitive")),
                   key=len, reverse=True)
    keep: set[str] = set()
    for m in _DECK_EXPRESSION_RE.finditer(text):
        before, after = m.group(1).strip().lower(), m.group(2).strip().lower()
        # A no-break space between words is a space like any other (_GAP): read
        # the expression's words as the table spells them.
        before, after = re.sub(_GAP, " ", before), re.sub(_GAP, " ", after)
        tail = by_surface.get(after)
        head = next((h for h in heads if before.endswith(h)), None)
        if head is None or tail is None or tail.get("type") not in ("card", "ambiguous"):
            continue
        start = m.start(1) + len(m.group(1).rstrip()) - len(head)
        covers.append(text[start:m.end()].rstrip())
        keep.add(tail["canonical_en"].lower())
    return keep


def _deck_name_around(m: "re.Match[str]", text: str,
                      deck_spans: list[tuple[int, int, str, str]]) -> list[tuple[str, str]]:
    """The deck names a faction abbreviation occurrence sits in or right next to.

    Returns (canonical_en, cn) pairs.
    """
    before = text[:m.start()]
    after = text[m.end():]
    hits: list[tuple[str, str]] = []
    for start, end, canonical_en, cn in deck_spans:
        if start <= m.start() and m.end() <= end:
            hits.append((canonical_en, cn))
        elif end <= m.start() and _AFTER_DECK_GAP.fullmatch(before[end:]):
            hits.append((canonical_en, cn))
        elif m.end() <= start and _BEFORE_DECK_GAP.fullmatch(after[:start - m.end()]):
            hits.append((canonical_en, cn))
    return hits


def _deck_name_spans(text: str, surfaces: dict[str, set[str]], entries: dict[str, dict],
                     archetypes_of: frozenset[str] = frozenset()) -> list[tuple[int, int, str, str]]:
    """Where `text` holds the table's deck names: (start, end, canonical_en, cn).

    With `archetypes_of`, also the archetype terms of those factions
    ("Armor spam (SK)", "Armor abuse (SK)"): the row says so in the
    abbreviations column ("SK archetype"), whichever table registered the
    term. "Armor abuse" is registered by the reverse map and only marked in
    competitive_terms.md — the first table to register a name decides its
    type (see TermAuthority._register).
    """
    spans: list[tuple[int, int, str, str]] = []
    for key, entry in sorted(entries.items()):
        flags = 0
        if entry.get("type") == "deck_name":
            spellings = sorted(surfaces.get(entry["canonical_en"], ()))
        elif any(a.strip() in {f"{faction} archetype" for faction in archetypes_of}
                 for a in entry.get("abbrevs", [])):
            spellings = [entry["canonical_en"], *entry.get("aliases", [])]
            flags = re.IGNORECASE
        else:
            continue
        for spelling in spellings:
            for m in re.finditer(r"(?<![A-Za-z0-9])" + re.escape(spelling) + r"(?![A-Za-z0-9])", text, flags):
                spans.append((m.start(), m.end(), entry["canonical_en"], entry.get("cn", "")))
    return spans


def _names_a_deck(names: list[str], text: str,
                  deck_spans: list[tuple[int, int, str, str]]) -> bool:
    """True where one of `names` occurs inside a deck name of the table or right
    before what names a deck — a capitalized word, deck / decks, or "with"
    ("GN Bounty decks", "GN with Musicians") — on the same line. The
    abbreviation and the card's own name are alike in this: "Golden Nekker
    decks" is 孽鬼卡组 as "GN decks" is. A line break after it is running text
    hard-wrapped ("free from GN\nMobilization…"), not a deck being named.
    Spaces inside a name or after it may be no-break spaces from pasted web
    text (_GAP).
    """
    for name in names:
        words = rf"{_GAP}+".join(re.escape(word) for word in name.split())
        for m in re.finditer(r"(?<![A-Za-z0-9])" + words + r"(?![A-Za-z0-9])", text):
            if any(start <= m.start() and m.end() <= end for start, end, _canonical, _cn in deck_spans):
                return True
            if re.match(rf"{_GAP}+(?:[A-Z]\w*|decks?\b|with\b)", text[m.end():]):
                return True
    return False


def _attach_faction_abbreviations(
    results: list[dict], text: str, deck_spans: list[tuple[int, int, str, str]],
) -> None:
    """A faction abbreviation that only occurs inside a deck name is satisfied
    by that deck name's Chinese (user's ruling, 2026-12-20: standing alone it
    is the faction's full name 北方领域, inside a deck name it is the name's
    last character 围攻北, 跳松, 呓语帝). Such a lock accepts the full name or
    any of the deck names it sits in; one that also occurs on its own is left
    as it was. A card's abbreviation is never widened: GN next to a deck name
    is still the card Golden Nekker.
    """
    factions = [r for r in results
                if r.get("type") in ("terminology", "faction")
                and locked_abbreviations(r)]
    if not factions or not deck_spans:
        return
    for r in factions:
        attached: list[str] = []
        for abbrev in locked_abbreviations(r):
            for m in re.finditer(r"(?<![A-Za-z0-9])" + re.escape(abbrev) + r"(?![A-Za-z0-9])", text):
                names = _deck_name_around(m, text, deck_spans)
                if not names:
                    attached = []
                    break
                attached += [cn for _canonical, cn in names if cn]
            if not attached:
                break
        if attached:
            r["cn"] = "/".join(dict.fromkeys([r["cn"], *attached]))


def locked_abbreviations(info: dict) -> list[str]:
    """The abbreviations of a lock that may never stay in a Chinese output.

    A card's (GN, OTB) and a faction's (NR, SK): the user ruled that GN is
    always written out and that a faction abbreviation standing alone is the
    faction's full name. The community's (BC, OP) is not among them: one left
    in the Chinese is judged like any other term, by whether the official
    Chinese appears.
    """
    abbrevs = [a.strip() for a in info.get("abbrevs", []) if a.strip()]
    if info.get("type") == "card":
        return [a for a in abbrevs if re.fullmatch(r"[A-Z0-9]{2,5}", a)]
    if info.get("type") in ("terminology", "faction"):
        return [a for a in abbrevs if re.fullmatch(r"[A-Z]{2}", a)]
    return []


def _regular_plural(word: str) -> str:
    """The regular English plural of `word` (Beggar → Beggars, Harmony → Harmonies)."""
    if re.search(r"(?:s|x|z|ch|sh)$", word):
        return word + "es"
    if re.search(r"[^aeiou]y$", word):
        return word[:-1] + "ies"
    return word + "s"


def _drop_subsumed(
    results: list[dict], text: str, cover_only: list[str] = (),
    surfaces: dict[str, set[str]] | None = None, keep: frozenset[str] = frozenset(),
) -> list[dict]:
    """Drop locked terms whose EVERY source occurrence sits strictly inside a
    LONGER name (e.g. "Avallac'h" within "Avallac'h: Sage", "Illusionist"
    within "Yennefer: Illusionist", "Eternal" within "Eternal Eclipse
    Deacon", "Renfri" within the deck nickname "Rain Renfri Beasts").

    Such standalone locks are unpassable by design: the enforcer's CJK absorb
    rule (希里 inside 冒牌希里 -> not counted) means the short CN never counts
    when the translation correctly renders the FULL card name — so the shorter
    lock only produces false "term missing" violations. The longer name's own
    lock already verifies the official CN, so nothing is lost by dropping the
    subsumed entry. Entries whose term also occurs standalone are kept.

    The covering names are the names locked in `results` and those in
    `cover_only`: known names of the text that are deliberately not locked
    (see get_all_for_text). Their words are still part of one name, not free
    mentions of a card. The canonical names in `keep` are never dropped: the
    card after "with" in a deck expression lies inside the expression and is
    still a term of its own (see _cover_deck_expressions).

    `surfaces` maps a covering name to the spellings the text holds it with
    (see lookup_names): a name is looked for as the table spells it and as the
    article wrote it, or a misspelt name is never found and the words inside
    it stay locked.

    Matching is done on words: the text, the term and the covering name are all
    folded by _fold_words, so apostrophes and accents do not split a name
    ("Avallac'H" vs "Avallac'h"), and a term is only found where it stands as
    whole words — not inside another word (border does not hold order) and not
    across two ("Red Haze a lot" does not hold zeal). Matching on a text with
    every separator removed kept a subsumed term whenever such a coincidence
    existed anywhere in the article. Two shapes complete the picture. A term
    may stand in the text with its last word pluralized ("Crimes" for the
    category crime), so the plural is an occurrence too. And a word that a
    dropped apostrophe glues into a name is part of that name, not a word of
    the text on its own: it is an occurrence only where a covering name holds
    it. A hyphen is no glue — it separates words in the name and in the text
    alike — so "Inspired Zeal-heavy" is a mention of zeal and "Rain Renfri
    Beasts-style" still holds the nickname.
    """
    folded_text = _fold_words(text)
    canon_spans: dict[str, list[tuple[int, int]]] = {}
    # An ambiguous base ("Gigascorpion Decoction", a card that carries a clue)
    # is a covering name too: the words inside it are part of that name.
    covering_names = [r["canonical_en"] for r in results
                      if r.get("canonical_en") and (r.get("cn") or r.get("type") == "ambiguous")]
    for name in covering_names + list(cover_only):
        f = _fold_words(name)
        spellings = {name, *(surfaces or {}).get(name, set())}
        for spelling in sorted(spellings):
            # The text may carry the name with its last word pluralized: the
            # table says "Lippy deck", the article writes "Lippy decks".
            for form in (_fold_words(spelling), _fold_words(spelling) + "s"):
                if len(form) >= 2:
                    canon_spans.setdefault(f, []).extend(
                        (m.start(), m.end()) for m in _find_whole(folded_text, form)
                    )

    def within(span: tuple[int, int], m: "re.Match[str]") -> bool:
        p, q = span
        return p <= m.start() and m.end() <= q

    kept: list[dict] = []
    for r in results:
        if str(r.get("canonical_en", "")).lower() in keep:
            kept.append(r)
            continue
        # Ambiguous bases (cn empty) participate too: a base occurring ONLY
        # inside a longer locked name ("Avallac'h" within "Avallac'h: Sage")
        # would otherwise widen the gate to accept ANY version of the base
        # card, including versions the source never mentioned.
        is_ambiguous = r.get("type") == "ambiguous" and r.get("variants")
        if not r.get("canonical_en") or (not r.get("cn") and not is_ambiguous):
            kept.append(r)
            continue
        # The term may be a whole name in the possessive ("Mahakam Horn's"
        # for "Traps with Mahakam Horn's worst matchup"): the 's is not part
        # of the name, or the entry never lies inside its covering name.
        term_f = _fold_words(re.sub(r"['’]s\Z", "", r["term"]))
        canon_f = _fold_words(r["canonical_en"])
        if len(term_f) < 2:
            kept.append(r)
            continue
        # Spans of every OTHER, longer name of the text.
        covering: list[tuple[int, int]] = []
        for f, spans in canon_spans.items():
            if len(f) > len(term_f) and f != canon_f:
                covering.extend(spans)
        covering.sort()
        occ = _find_whole(folded_text, term_f) + _find_whole(folded_text, term_f + "s")
        occ += [m for m in re.finditer(re.escape(term_f), folded_text)
                if not _at_word_edges(folded_text, m) and any(within(span, m) for span in covering)]
        if not occ:
            kept.append(r)
            continue
        covered = sum(1 for m in occ if any(within(span, m) for span in covering))
        if covered == len(occ):
            continue  # fully subsumed by longer locked names — drop this lock
        kept.append(r)
    return kept


def _text_position(text: str, term: str) -> int:
    """Offset of the first occurrence of ``term`` in ``text``; -1 when the text
    does not hold it.

    Case aside: a name may be recorded in lowercase ("lined pockets crimes")
    and written capitalized in the text. A Chinese term is a plain substring,
    as Chinese has no word boundaries; any other term must stand as whole
    words, so the abbreviation GN is not found inside signature.
    """
    term = term.translate(_QUOTE_NORM)
    if not term:
        return -1
    if re.search(r"[一-鿿]", term):
        return text.find(term)
    match = re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text, re.IGNORECASE)
    return match.start() if match else -1


def _text_order(results: list[dict], text: str) -> list[dict]:
    """``results`` the way ``text`` reads: each entry at the offset where its
    term first occurs (see _text_position); an entry whose term the text does
    not hold after those, by term. The sort is stable, so between entries that
    share a term the extractors' own order still decides.

    The lock is written in this order, and so are the term lists pre reports.
    The extractors' order as found (longest name first, then the variants) is
    an order of resolving, not one anything reads.
    """
    def key(result: dict) -> tuple[bool, int, str, str]:
        pos = _text_position(text, result["term"])
        term = result["term"]
        return pos < 0, pos, term.lower(), term

    return sorted(results, key=key)


def _edit_distance(a: str, b: str) -> int:
    """Levenshtein edit distance (pure stdlib, two-row DP)."""
    if a == b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    lb = len(b)
    prev = list(range(lb + 1))
    for i, ca in enumerate(a, start=1):
        cur = [i] + [0] * lb
        for j in range(1, lb + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1,
                         prev[j - 1] + (0 if ca == b[j - 1] else 1))
        prev = cur
    return prev[lb]


def stands_alone(text: str, name: str, known: Iterable[str]) -> bool:
    """True where `name` occurs in `text` outside every longer name in `known`.

    A name that only sits inside a longer known name is part of that name:
    怀柔 inside the card 怀柔兼济, 夜宴 inside 女巫夜宴, 迪迦 inside the deck
    nickname 大奖迪迦. Old names are read this way in both directions: by the
    English -> Chinese checks and by the Chinese -> English corrections
    (user's rulings, 2026-12-21). A slashed cell of a table (攻城北 / 围攻北)
    lists several writings of one term: it is no name, so it never covers
    anything.
    """
    covered: list[tuple[int, int]] = []
    for key in known:
        if len(key) <= len(name) or name not in key or "/" in key:
            continue
        pos = text.find(key)
        while pos != -1:
            covered.append((pos, pos + len(key)))
            pos = text.find(key, pos + 1)
    pos = text.find(name)
    while pos != -1:
        end = pos + len(name)
        if all(end <= s or pos >= e for s, e in covered):
            return True
        pos = text.find(name, pos + 1)
    return False


_card_variant_index_cache: dict[str, dict] = {}


def _card_variant_index(ref_dir: "Path | str") -> dict:
    """Build + cache a folded card-name lookup index for aggressive matching.

      norm_to_display: folded-name -> canonical EN display (accent-insensitive exact)
      word_to_norms:   folded single word -> set of folded canonical names
                       (reverse-containment: source token ⊂ canonical name)
      by_len:          folded-length -> list of folded canonical names
                       (length-windowed edit distance)
    Cards-only (from get_card_names_index) so common terms never participate.
    """
    key = str(ref_dir)
    cached = _card_variant_index_cache.get(key)
    if cached is not None:
        return cached
    en_index = get_card_names_index(ref_dir)  # en_lower -> (display_en, cn)
    norm_to_display: dict[str, str] = {}
    word_to_norms: dict[str, set[str]] = {}
    by_len: dict[int, list[str]] = {}
    for display in (v[0] for v in en_index.values()):
        n = _fold_ascii(display)
        if not n:
            continue
        norm_to_display.setdefault(n, display)
        by_len.setdefault(len(n), []).append(n)
        # Split the display name into words BEFORE folding (folding drops the
        # spaces, which would fuse multi-word names into one blob) so each word
        # keys reverse-containment (Dagur -> Dagur Two Blades).
        for w in re.split(r"[\s\-:;,/'’]+", display.lower()):
            fw = _fold_ascii(w)
            if fw:
                word_to_norms.setdefault(fw, set()).add(n)
    idx = {"norm_to_display": norm_to_display,
           "word_to_norms": word_to_norms,
           "by_len": by_len}
    _card_variant_index_cache[key] = idx
    return idx


def _best_fuzzy(norm: str, by_len: dict[int, list[str]], max_edit: int = CARD_FUZZY_MAX_EDIT) -> str | None:
    """Return the folded canonical name within `max_edit` of `norm`
    (min distance; None if none qualifies). Length-windowed to bound the scan.

    Callers pass a tighter `max_edit` for short tokens (see CARD_FUZZY_SHORT_*),
    so a 6-char game keyword cannot fuzzy-lock an unrelated card 2 edits away."""
    L = len(norm)
    best_d = max_edit + 1
    best: str | None = None
    for cl in range(max(1, L - max_edit), L + max_edit + 1):
        for cand in by_len.get(cl, ()):
            if cand == norm:
                continue
            d = _edit_distance(norm, cand)
            if d < best_d:
                best_d, best = d, cand
    return best

# Minimal abbreviations skip set, used by the extractors below.
SKIP_ABBREVS_MINIMAL: frozenset[str] = frozenset({
    "THE", "AND", "FOR", "ARE", "BUT", "NOT", "YOU", "ALL", "ANY",
    "CAN", "HAD", "HER", "WAS", "ONE", "OUR", "OUT", "DAY", "GET",
    "HAS", "HIM", "HIS", "HOW", "ITS", "MAY", "NEW", "NOW", "OLD",
    "SEE", "TWO", "WAY", "WHO", "MAN", "MEN",
})

# Full abbreviations skip set (learn.py uses a slightly larger set).
SKIP_ABBREVS_FULL: frozenset[str] = frozenset({
    *SKIP_ABBREVS_MINIMAL,
    "BOY", "DID", "EYE", "MRS",
})


# --- Extraction functions ---

def extract_card_names(text: str, max_length: int = 40) -> Iterator[str]:
    """Extract card names with colons from text.

    Matches patterns like "Geralt: Igni", "Syanna: Duchess".
    """
    for match in CARD_NAME_PATTERN.finditer(text):
        name = match.group(1).strip()
        if len(name) <= max_length:
            yield name


def extract_card_names_no_colon(
    text: str,
    max_words: int = 5,
    min_length: int = 4,
    skip_words: frozenset[str] | None = None,
) -> Iterator[str]:
    """Extract card names WITHOUT colons from text.

    Matches patterns like "Paulie Dahlberg", "Horst Borsodi",
    "Geralt of Rivia", "Filavandrel aén Fidháil".

    Allows function words (of, the, de, van, von, etc.) between
    capitalized words.
    """
    if skip_words is None:
        skip_words = SKIP_WORDS_MINIMAL

    func_pattern = '|'.join(re.escape(w) for w in FUNCTION_WORDS)
    # Match: CapitalizedWord + (space + (function_word | CapitalizedWord)) repeated
    pattern = re.compile(
        rf'\b([{_ACC_UPPER}][{_ACC_ANY}]*(?:\'[{_ACC_ANY}]+)?(?:\s+(?:{func_pattern}|[{_ACC_UPPER}][{_ACC_ANY}]*(?:\'[{_ACC_ANY}]+)?))'
        rf'{{1,{max_words}}})\b'
    )
    for match in pattern.finditer(text):
        name = match.group(1).strip()
        # A name never ends in a function word. The pattern takes each run
        # greedily, so "I like Avallac'h: Sage a lot" yielded "Sage a": the
        # name plus the article of the sentence. Unresolved, that fragment
        # reached the fuzzy matcher and locked the card Yaga (sage a -> yaga).
        # What is left may be a single word, which is not a phrase.
        while name.rsplit(" ", 1)[-1] in FUNCTION_WORDS:
            name = name.rsplit(" ", 1)[0]
        if " " in name and len(name) >= min_length:
            first = name.split()[0]
            if first not in skip_words:
                yield name


def extract_terms_from_markdown(text: str) -> Iterator[str]:
    """Extract candidate terms from Markdown headers and bold text.

    Markdown headers (## Title) and bold markers (**Name**) often contain
    card names that paragraph scanners miss.
    """
    for line in text.split('\n'):
        stripped = line.strip()

        # Markdown headers
        if stripped.startswith('#'):
            clean = re.sub(r'^#+\s*', '', stripped).strip()
            clean = re.sub(r'\*\*', '', clean).strip()
            for name in extract_card_names(clean):
                yield name
            for name in extract_card_names_no_colon(clean):
                yield name

        # Bold text lines (e.g., "**Paulie Dahlberg (6 → 7)**")
        if '**' in stripped:
            clean = re.sub(r'\*\*', '', stripped).strip()
            for name in extract_card_names(clean):
                yield name
            for name in extract_card_names_no_colon(clean):
                yield name


# A deck nickname is a name: every word capitalized, or the common noun "deck"
# / "decks" ("GN deck", "Lippy decks"). It is locked wherever it occurs, like a
# card. One that spells out a list instead ("Traps with Mahakam Horn", "Fruits
# Thrive with Dandelion Poet") describes the deck in the article's own words:
# it is translated as the article reads and never locked. Either way the cards
# it names are not locked on their own inside it (see _drop_subsumed).
_DECK_NOUNS = frozenset({"deck", "decks"})
_HYPHENS = "-\u2010\u2011\u2012\u2013\u2014"


def is_descriptive_deck_name(name: str) -> bool:
    """True for a deck name that describes the deck in words rather than naming it."""
    return any(word[:1].islower() and word not in _DECK_NOUNS for word in name.split())


def _singular_forms(word: str) -> list[str]:
    """The singular spellings a regular English plural `word` may carry."""
    if len(word) > 4 and word.endswith("ies"):
        return [word[:-3] + "y"]
    if len(word) > 4 and word.endswith("es"):
        return [word[:-2], word[:-1]]
    if len(word) > 3 and word.endswith("s"):
        return [word[:-1]]
    return []


def _name_pattern(name: str, any_case: bool = False) -> "re.Pattern[str]":
    """Regex matching `name` as the table spells it, wherever it sits in a text.

    Words may be separated by any whitespace, a hard-wrapped line break
    included; a hyphen may be any dash; a colon may be followed by any
    spacing; "deck" and "decks" are one word. The case is the table's: a card
    name written in lowercase English is the ordinary phrase, not the card.
    ``any_case`` is set for a name that holds one of the game's own look-alike
    names (Masterful Sihil, Melitele deck; see lookup_names), which are no
    ordinary phrases.

    Two spellings of the same name are accepted. An apostrophe, and the 's
    after one, may be left out ("Crow's-eye Rhizome" is also written
    "Crows-eye" and "Crow-eye"): found strict only when spelled right, the
    misspelt name fell to the guessing extractors, and its pieces locked three
    cards. And the last word may carry its regular plural ("I faced two
    Beggars"), which used to send the name to the fuzzy matcher and lock a
    different card (乞丐王 for Beggars).
    """
    words = name.split(" ")
    parts: list[str] = []
    for i, word in enumerate(words):
        bare = word.rstrip(":")
        core = re.escape(bare).replace("\\'", "'")
        # One pass: the class written for an apostrophe holds one itself.
        core = re.sub(r"['’]s?", lambda m: r"(?:['’]?s)?" if m.group(0)[-1] == "s" else "['’]?", core)
        core = core.replace(r"\-", f"[{_HYPHENS}]")
        # The plural ends the word also when a hyphen does ("Double-Crosses").
        if i == len(words) - 1 and word not in _DECK_NOUNS and bare and bare[-1].isalpha():
            if re.search(r"[^aeiou]y$", bare):
                core = core[:-1] + r"(?:y|ies)"
            elif re.search(r"(?:s|x|z|ch|sh)$", bare):
                core += "(?:es)?"
            else:
                core += "s?"
        parts.append(r"decks?" if word in _DECK_NOUNS else core)
        if word.endswith(":"):
            parts.append(r":\s*")
        elif i < len(words) - 1:
            parts.append(r"\s+")
    return re.compile(r"(?<!\w)" + "".join(parts) + r"(?!\w)", re.IGNORECASE if any_case else 0)


def extract_capitalized_phrases(
    text: str,
    max_words: int = 3,
    min_length: int = 4,
    skip_words: frozenset[str] | None = None,
) -> Iterator[str]:
    """Extract multi-word capitalized phrases from text.

    Args:
        text: Source text to scan.
        max_words: Maximum number of words in a phrase (default 3).
        min_length: Minimum character length of a phrase (default 4).
        skip_words: Set of words to skip as first word.
    """
    if skip_words is None:
        skip_words = SKIP_WORDS_MINIMAL

    # Title-case semantics preserved: only lowercase letters (incl. accented
    # ones, e.g. "Méadbh") may follow the initial capital — which itself may
    # be accented ("Éibhear") — so all-caps abbreviations still never match.
    pattern = re.compile(
        rf'\b([{_ACC_UPPER}][{_ACC_LOWER}]+(?:\'[{_ACC_ANY}]+)?(?:\s+[{_ACC_UPPER}][{_ACC_LOWER}]+(?:\'[{_ACC_ANY}]+)?){{1,{max_words}}})\b'
    )
    for match in pattern.finditer(text):
        name = match.group(1).strip()
        if len(name) >= min_length:
            first = name.split()[0]
            if first not in skip_words:
                yield name


def extract_abbreviations(
    text: str,
    skip_abbrevs: frozenset[str] | None = None,
) -> Iterator[str]:
    """Extract all-caps abbreviations from text.

    Args:
        text: Source text to scan.
        skip_abbrevs: Set of abbreviations to skip.
    """
    if skip_abbrevs is None:
        skip_abbrevs = SKIP_ABBREVS_MINIMAL

    for match in ABBREVIATION_PATTERN.finditer(text):
        abbrev = match.group(1)
        if abbrev not in skip_abbrevs:
            yield abbrev


def parse_markdown_table(text: str, min_columns: int = 3) -> list[dict[str, str]]:
    """Parse markdown tables into a list of row dictionaries.

    Headers are normalized to lower-case keys. The special key `_raw` holds
    the original row values in order. Empty rows and header repeats are skipped.

    Args:
        text: Markdown text containing zero or more tables.
        min_columns: Minimum number of columns a data row must have.

    Returns:
        List of row dicts, one per data row across all tables in the text.
    """
    rows: list[dict[str, str]] = []
    headers: list[str] = []
    in_table = False

    for line in text.split("\n"):
        line = line.strip()
        if not line.startswith("|"):
            in_table = False
            headers = []
            continue

        # Escape pipes inside backticks so they don't split columns.
        # Markdown tables allow `\|` to represent a literal pipe; we preserve
        # the escaped form here and let callers unescape if needed.
        ESC = "\x00PIPE\x00"
        safe_line = line
        for quoted in re.findall(r'`[^`]*`', line):
            safe_quoted = quoted.replace("|", ESC)
            safe_line = safe_line.replace(quoted, safe_quoted, 1)

        parts = [p.strip() for p in safe_line.split("|")]
        # Remove leading/trailing empty slots introduced by the outer pipes.
        if parts and not parts[0]:
            parts = parts[1:]
        if parts and not parts[-1]:
            parts = parts[:-1]
        # Restore escaped pipes in each cell.
        parts = [p.replace(ESC, "|") for p in parts]

        if "---" in line:
            in_table = True
            continue

        if not in_table:
            # This is a header row.
            headers = [h.lower().replace(" ", "_") for h in parts]
            continue

        # Data row
        if len(parts) < min_columns:
            continue
        if not any(parts):
            continue
        # Skip repeated header text
        if parts[0].lower() in {"english", "wrong", "forbidden", "abbreviation"}:
            continue

        row: dict[str, str] = {"_raw": "|".join(parts)}
        for idx, value in enumerate(parts):
            if idx < len(headers):
                row[headers[idx]] = value
            else:
                row[f"col_{idx}"] = value
        rows.append(row)

    return rows


# The two-letter faction abbreviations that may end an English key of the
# tables ("jackpot sy", "knights nr", "alchemy sk"): there the abbreviation is
# a classification tag, not part of the name.
FACTION_ABBREVIATIONS: frozenset[str] = frozenset({"sy", "sk", "nr", "mo", "ng", "st"})


def stem_before_faction(english: str) -> str | None:
    """The name before a faction abbreviation that ends an English key
    ("knights nr" -> "knights"); None for every other key.

    Chinese -> English takes the stem beside the key. The gate used to demand
    the key as written, so natural English ("Knights is strong", "Skellige
    Alchemy") was blocked for 37 deck names (user's ruling, 2026-12-21).
    """
    words = english.split()
    if len(words) >= 2 and words[-1].lower() in FACTION_ABBREVIATIONS:
        return " ".join(words[:-1])
    return None


def candidate_english(variants: list[dict]) -> list[str]:
    """The English forms a CN->EN collision accepts, each once: every candidate
    and each side of a slashed one ("provision / cost").

    The pack lists exactly these under "take any of these", and the gate must
    accept exactly these. One function for both, so they cannot drift apart.
    """
    out: list[str] = []
    for v in variants:
        for part in str(v.get("en", "")).split("/"):
            if part.strip() and part.strip() not in out:
                out.append(part.strip())
    return out


def extract_cn_variants(lock: dict) -> set[str]:
    """Extract every Chinese variant phrase recorded in a context lock.

    A lock term's ``cn`` field may carry several variants separated by ``/``
    (e.g. ``"蟹蜘蛛领袖/装甲蟹蜘蛛"``). Each variant is a phrase the agent must
    use verbatim, so the check and enforce layers treat them as disambiguating
    context. Centralized here so the two enforcement layers cannot drift apart.
    """
    phrases: set[str] = set()
    for info in lock.get("terms", {}).values():
        cn = info.get("cn", "")
        if not cn:
            continue
        for variant in cn.split("/"):
            variant = variant.strip()
            if variant:
                phrases.add(variant)
    return phrases


def load_lock_file(lock_path: "Path | str") -> dict:
    """Load and parse a context lock JSON file."""
    import json

    return json.loads(Path(lock_path).read_text(encoding="utf-8"))


def run_utf8(
    cmd: list[str],
    timeout: float | None = None,
    env: dict[str, str] | None = None,
    cwd: str | None = None,
):
    """subprocess.run with UTF-8 pinned on BOTH sides (Windows-safe).

    capture_output + text=True alone decodes child stdout with the platform
    locale — GBK on Chinese Windows — while every script here emits UTF-8
    (Chinese reference data, JSON envelopes). That mismatch raised
    UnicodeDecodeError and bricked prepare/finish on Windows (2026-09-01
    user report). The parent decodes UTF-8 (errors="replace" keeps
    diagnostics alive on stray bytes instead of crashing), and children are
    forced to EMIT UTF-8 via PYTHONIOENCODING — fixing only the parent side
    would silently turn child GBK output into mojibake, so both ends move
    together. `env` (when given) is layered on top of os.environ — caller
    keys win, PATH/SystemRoot survive — with PYTHONIOENCODING forced last.
    """
    import os
    import subprocess

    child_env = {**os.environ, **(env or {}),
                 "PYTHONIOENCODING": "utf-8"}
    try:
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=child_env,
            cwd=cwd,
        )
    except subprocess.TimeoutExpired as e:
        # POSIX raises TimeoutExpired with partial output still as undecoded
        # BYTES (only the Windows branch backfills decoded str) — and every
        # handler concatenates e.stdout/e.stderr into a str diagnostic, so a
        # child that wrote anything before hanging crashed the handler itself
        # with TypeError instead of reporting "[timeout]". Normalize here, at
        # the single choke point, then re-raise.
        e.stdout = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        e.stderr = e.stderr.decode("utf-8", "replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
        raise


def build_lock_from_source(source_path: "Path | str", direction: str) -> Path:
    """Build a context lock from a source file by shelling out to context_lock.py.

    direction ("encn" / "cnen") is the task's translation direction — required,
    never inferred: it selects the extraction strategy for the source (English
    regexes vs. Chinese dictionary lookup), so a guessed direction would lock
    the other side's terms.

    Returns the path to the generated lock file — a temp file the caller is
    responsible for cleaning up. Raises RuntimeError on build failure so callers
    can decide whether to degrade or abort, instead of silently masking errors.
    """
    import tempfile

    validate_direction(direction)
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", prefix="gwent_lock_", delete=False
    ) as tmp:
        lock_file = Path(tmp.name)
    result = run_utf8(
        [sys.executable, str(Path(__file__).parent / "context_lock.py"),
         "build", str(source_path), "--direction", direction,
         "--output", str(lock_file)],
        timeout=120,
    )
    if result.returncode != 0:
        lock_file.unlink(missing_ok=True)
        raise RuntimeError(
            f"context_lock.py build failed: {result.stderr or result.stdout}"
        )
    return lock_file


# Category terms that should NOT be auto-enforced from category_map.md: either
# they collide with an earlier-loaded reference (card_names / keywords_map /
# competitive_terms / terminology_map — first-wins keeps the authoritative CN) or
# they are generic English words whose appearance in prose would cause
# term_missing_or_literal false positives. Everything else in category_map.md is
# Gwent-specific (relict, insectoid, construct, ...) and IS enforced.
SKIP_CATEGORY: frozenset[str] = frozenset({
    # collisions — other references own these
    "leader", "mage", "syndicate", "artifact", "stratagem", "dragon", "siren",
    "cutthroat", "alchemist", "cleric", "witcher", "tactic", "alchemy", "spell",
    "berserk", "berserker", "soldier", "machine", "knight", "bandit", "cultist",
    "druid", "pirate", "warrior", "hunter", "archer",
    # generic common words — false-positive risk (appear in non-category prose)
    "human", "agent", "support", "officer", "aristocrat", "scholar", "thief",
    "story", "location", "blind", "organic",
    "spirit", "beast", "cursed", "dryad", "ogre", "mutant", "devourer",
    "specter",  # same CN as spirit (鬼灵), rare in prose
})


# --- Unified Term Authority ---


class TermAuthority:
    """Unified resolver for Gwent terms, card names, aliases, and abbreviations.

    Loads all reference files under `references/` and provides a single lookup
    interface. This is the source-of-truth layer used by `context_lock.py`,
    `auto_pipeline.py`, `term_enforcer.py`, and other scripts.

    The authority is read-only: it never writes to reference files. It resolves
    English terms, Chinese terms, aliases, abbreviations, and misspellings to
    their canonical English + Chinese pair.
    """

    def __init__(self, ref_dir: "Path | str | None" = None) -> None:
        if ref_dir is None:
            ref_dir = Path(__file__).parent.parent / "references"
        self.ref_dir = Path(ref_dir)

        # canonical_en_lower -> entry dict
        self._entries: dict[str, dict] = {}
        # cn -> entry dict (multiple CN may map to same EN; first wins)
        self._cn_entries: dict[str, dict] = {}
        # alias/abbreviation -> canonical_en_lower
        self._alias_to_en: dict[str, str] = {}
        self._abbrev_to_en: dict[str, str] = {}
        # wrong_cn -> correct_cn (from renamed/corrected and fuzzy fixes)
        self._cn_corrections: dict[str, str] = {}
        # base name lower -> list of variant dicts
        self._ambiguous: dict[str, list[dict]] = {}
        # base_lower -> original display name from the header ("Avallac'h",
        # not the .title() artifact "Avallac'H") for candidate emission.
        self._ambiguous_display: dict[str, str] = {}
        # base_lower -> the base's Chinese, as the heading writes it
        # ("## 梅里泰莉神庙 (Temple of Melitele)": 梅里泰莉神庙).
        self._ambiguous_cn: dict[str, str] = {}
        # en_lower -> canonical_en for enforced category terms (relict, insectoid, ...)
        # Scanned separately: category words usually appear lowercase in prose and
        # the capitalized-phrase extractor would miss them.
        self._categories: dict[str, str] = {}
        # en_lower -> canonical_en for distinctive faction names (Nilfgaard, Skellige,
        # ...). Single capitalized words are missed by the capitalized-phrase
        # extractor, so distinctive faction names are scanned directly. Generic
        # faction words (Monsters, Neutral) are excluded to avoid false positives
        # and rely on their abbreviations (MO, NE) instead.
        self._factions: dict[str, str] = {}
        # en_lower -> {en, cn_name, cn_ability, card_id}: official effect text,
        # loaded from effect_text.json (built by build_effect_reference.py).
        # Used to inject the official CN ability so the agent copies it verbatim
        # when quoting a card's effect (term-enforcer can't lock long sentences).
        self._effects: dict[str, dict] = {}
        # en_lower -> {english, intended_cn, literal_forbidden, note}: community
        # slang/jargon loaded from slang_map.md. NOT registered as enforced terms
        # (slang is register guidance, not a hard lock). Used by auto_pipeline pre
        # (slang_hints injection) and check_translation (reverse-scan warn).
        self._slang: dict[str, dict] = {}
        # CN -> [canonical_en, ...]: reverse index for the CN->EN source
        # extractor (get_all_for_text_cn). Unlike _cn_entries (first-wins) this
        # keeps EVERY English candidate, so a CN name shared by several cards
        # (e.g. 迪门家族水手 -> Dimun Pirate AND Dimun Corsair) surfaces as a
        # collision. Only en values that START with an ASCII letter are kept, so
        # correction rows whose "english" field is itself Chinese
        # (出场率 -> 登场率) never pollute the CN->EN lock.
        self._cn_to_ens: dict[str, list[str]] = {}
        # en_lower -> canonical_en for keyword / terminology / competitive /
        # deck_name terms. Scanned directly in get_all_for_text (EN->CN source)
        # because these single-word game terms (deploy, provision, order, Meta, ...)
        # appear lowercase in prose and are missed by the capitalized card-name
        # extractors — without this the EN->CN lock drops them, an asymmetry vs the
        # CN->EN dictionary lookup (which already catches them via _cn_to_ens).
        self._game_terms: dict[str, str] = {}
        # Lazily-built list of (en_lower, canonical_en) for multi-word reference
        # terms whose FIRST token is a SKIP_WORDS_MINIMAL entry (e.g. "The Great
        # Oak", "The Guardian"). The capitalized-phrase extractors drop these at
        # extraction time (their first-word skip filter rejects "The"), so they
        # are scanned directly in get_all_for_text. Built once per instance.
        self._skip_first_terms: list[tuple[str, str]] | None = None
        # Lazily-built lookup of every multi-word name of the table (see
        # lookup_names): the letters a first word starts with -> [(pattern,
        # canonical_en)]. Built once per instance.
        self._name_index: dict[str, list[tuple["re.Pattern[str]", str]]] | None = None
        # How a card's abbreviation is written at the start of a deck name
        # (competitive_terms.md, "Abbreviations Inside Deck Names").
        self._deck_abbrevs: dict[str, str] = {}
        self._plural_homonyms: dict[str, str] | None = None

        self._loaded = False
        self._load_all()

    def _load_all(self) -> None:
        if self._loaded:
            return
        self._load_card_names()
        self._load_terminology_map()
        self._load_reverse_terminology_map()
        self._load_competitive_terms()
        self._load_keywords_map()
        self._load_category_map()
        self._load_card_attributes_map()
        self._load_ambiguous_names()
        self._load_cn_fuzzy_fixes()
        self._load_correction_guide()
        self._load_effect_text()
        self._load_slang_map()
        self._loaded = True

    # -- registration helpers --

    def _register(
        self,
        en: str,
        cn: str,
        source: str,
        term_type: str,
        aliases: list[str] | None = None,
        abbrevs: list[str] | None = None,
    ) -> None:
        """Register a canonical EN <-> CN mapping."""
        en = en.strip()
        cn = cn.strip()
        if not en or not cn:
            return

        en_lower = en.lower()
        entry = self._entries.get(en_lower)
        if entry is None:
            entry = {
                "canonical_en": en,
                "cn": cn,
                "source": source,
                "type": term_type,
                "aliases": list(aliases or []),
                "abbrevs": list(abbrevs or []),
            }
            self._entries[en_lower] = entry
        else:
            # Same canonical EN seen again; merge aliases/abbrevs, prefer earlier CN.
            for alias in aliases or []:
                if alias not in entry["aliases"]:
                    entry["aliases"].append(alias)
            for abbrev in abbrevs or []:
                if abbrev not in entry["abbrevs"]:
                    entry["abbrevs"].append(abbrev)

        if cn not in self._cn_entries:
            self._cn_entries[cn] = entry

        for alias in aliases or []:
            self._add_alias(alias, en)
        for abbrev in abbrevs or []:
            self._add_abbrev(abbrev, en)

        # Feed the multi-candidate CN->EN index used by CN-source extraction.
        if cn and re.match(r"[A-Za-z]", en):
            lst = self._cn_to_ens.setdefault(cn, [])
            if en not in lst:
                lst.append(en)
        # Track core game-mechanic terms (keywords / terminology / multi-word
        # competitive phrases) for the EN->CN direct scan in get_all_for_text.
        # These have fixed official renderings and routinely appear LOWERCASE
        # in prose/chat ("on blue coin"), which the capitalized extractors
        # never see — capitalization luck must not decide whether a term is
        # enforced. Single-word competitive terms stay OUT for now: they are
        # the ones that recur inside card names and deck shorthands
        # ("PF Warriors", "Eist Warriors"), so a bare lock over-flags until
        # those longer forms are themselves reliably extracted. Deck names
        # are the business of lookup_names instead: a short nickname is
        # locked wherever it sits, a descriptive name is left to the article
        # (user ruling, see is_descriptive_deck_name).
        if term_type in ("keyword", "terminology") or (
            term_type == "competitive" and " " in en_lower
        ):
            self._game_terms.setdefault(en_lower, en)

    def _add_alias(self, alias: str, canonical_en: str) -> None:
        alias = alias.strip().lower()
        canonical = canonical_en.strip().lower()
        if alias and canonical and alias != canonical:
            self._alias_to_en[alias] = canonical

    def _add_abbrev(self, abbrev: str, canonical_en: str) -> None:
        abbrev = abbrev.strip().upper()
        canonical = canonical_en.strip().lower()
        if abbrev and canonical:
            self._abbrev_to_en[abbrev] = canonical

    def _add_cn_correction(self, wrong: str, correct: str) -> None:
        wrong = wrong.strip()
        correct = correct.strip()
        if wrong and correct and wrong != correct:
            self._cn_corrections[wrong] = correct

    # -- reference loaders --

    def _load_card_names(self) -> None:
        # Main card data: the build-time 4-language table (card_names_4lang.json,
        # generated by build_card_names_reference.py from the official gwent.one
        # mirror). Supersedes the old hand-maintained card_names.md main table
        # (~1260 cards) with the full official set (1381 cards). EN drives
        # registration; CN is attached so resolve() can look up either direction.
        path = self.ref_dir / "card_names_4lang.json"
        if path.exists():
            import json
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (ValueError, OSError) as exc:
                # A truncated/corrupt card table would silently disable every
                # card-name lock downstream — surface it like _load_effect_text.
                print(f"[WARN] card_names_4lang.json failed to parse ({exc}); "
                      f"card-name locking degraded.", file=sys.stderr)
                data = {}
            for rec in data.values():
                en = (rec.get("en") or "").strip()
                cn = (rec.get("cn") or "").strip()
                if en and cn:
                    self._register(en, cn, "card_names_4lang.json", "card")

        # Manual overrides (aliases / renamed / direct EN->CN). Applied AFTER the
        # 4lang table so leader-alias canonicals are already registered; direct
        # Overrides force-win over the 4lang CN.
        self._load_card_overrides()

    def _load_card_overrides(self) -> None:
        """Load hand-maintained card overrides from card_overrides.md.

        Three section types (manual override wins over the 4lang table on
        conflict):
          ## Overrides        (English | Chinese | Notes)   direct EN->CN, force-win
          ## Leader Aliases   (Alias | Maps To | Notes)     EN alias -> canonical EN
          ## Renamed/Corrected (Skill原版 | 修正后 | 说明)   CN wrong -> correct

        Parsed via the shared module-level _parse_card_overrides so this resolver
        and the card-index helpers (get_card_names_index etc.) cannot drift apart.
        """
        parsed = _parse_card_overrides(self.ref_dir / "card_overrides.md")

        # Direct EN->CN overrides: force-win over the 4lang registration.
        for en, cn in parsed["overrides"]:
            self._force_card_override(en, cn)

        # Leader aliases: alias resolves to the canonical card (already registered
        # from the 4lang table). Copy the canonical's CN so the alias locks to it.
        for alias, maps_to in parsed["aliases"]:
            canonical = self._entries.get(maps_to.strip().lower())
            if canonical:
                self._register(
                    canonical["canonical_en"], canonical["cn"],
                    "card_overrides.md", "leader_alias", aliases=[alias],
                )
            else:
                # Canonical not registered (e.g. 4lang table missing) — record the
                # alias pointing at the EN literal so it is at least resolvable.
                self._register(alias, maps_to, "card_overrides.md", "leader_alias")

        # CN corrections (wrong -> correct): soft alias layer, additive.
        for wrong, correct in parsed["renamed"].items():
            self._add_cn_correction(wrong, correct)

    def _force_card_override(self, en: str, cn: str) -> None:
        """Register an EN->CN card mapping that WINS over an existing entry.

        Unlike _register (first-wins), this overwrites the CN of an existing card
        so a manual override in card_overrides.md takes precedence over the
        generated 4lang table. Also fixes the reverse (_cn_entries) index.
        """
        en = en.strip()
        cn = cn.strip()
        if not en or not cn:
            return
        en_lower = en.lower()
        entry = self._entries.get(en_lower)
        if entry is None:
            self._register(en, cn, "card_overrides.md", "card")
            return
        old_cn = entry.get("cn", "")
        if old_cn and old_cn != cn:
            # Drop the stale reverse mapping so resolve(cn) cannot double-resolve.
            if self._cn_entries.get(old_cn) is entry:
                del self._cn_entries[old_cn]
        entry["cn"] = cn
        entry["source"] = "card_overrides.md"
        if cn not in self._cn_entries:
            self._cn_entries[cn] = entry
        # Mirror the forced CN swap into the multi-candidate CN->EN index.
        if re.match(r"[A-Za-z]", en):
            lst = self._cn_to_ens.setdefault(cn, [])
            if en not in lst:
                lst.append(en)
            if old_cn and old_cn != cn:
                stale = self._cn_to_ens.get(old_cn)
                if stale and en in stale:
                    stale.remove(en)
                    if not stale:
                        del self._cn_to_ens[old_cn]

    def _load_terminology_map(self) -> None:
        path = self.ref_dir / "terminology_map.md"
        if not path.exists():
            return

        text = path.read_text(encoding="utf-8")
        rows = parse_markdown_table(text, min_columns=2)

        for row in rows:
            # Columns vary: "English | Chinese | Notes" or "Forbidden | Must Use | Example"
            en = row.get("english", "").strip() or row.get("forbidden", "").strip()
            cn = row.get("chinese", "").strip() or row.get("must_use", "").strip()
            if not en or not cn or en.lower() in ("english", "forbidden"):
                continue
            self._register(en, cn, "terminology_map.md", "terminology")

    def _load_reverse_terminology_map(self) -> None:
        path = self.ref_dir / "reverse_terminology_map.md"
        if not path.exists():
            return

        text = path.read_text(encoding="utf-8")
        rows = parse_markdown_table(text, min_columns=2)
        # First words of the multi-word card names ("fruits" of "Fruits of
        # Ysgith"); the card names are loaded before this table.
        card_starts = {key.split(" ", 1)[0] for key, entry in self._entries.items()
                       if " " in key and entry.get("type") == "card"}

        for row in rows:
            cn = row.get("chinese", "").strip()
            en = row.get("english", "").strip()
            if not cn or not en or cn.lower() == "chinese":
                continue
            en_lower = en.lower()
            new_entry = en_lower not in self._entries
            self._register(en, cn, "reverse_terminology_map.md", "terminology")
            # A bare word that also opens a card name is not scanned in English
            # prose. CN->EN needs it as the accepted English of a nickname
            # (蛆妈 -> Fruits); EN->CN would then lock "reap the fruits of your
            # labor" to a deck nickname and teach "fruits of ysgith" as one.
            # The card is still locked through its full name.
            if new_entry and " " not in en_lower and en_lower in card_starts:
                self._game_terms.pop(en_lower, None)

    def _load_competitive_terms(self) -> None:
        path = self.ref_dir / "competitive_terms.md"
        if not path.exists():
            return

        text = path.read_text(encoding="utf-8")
        rows = parse_markdown_table(text, min_columns=2)

        for row in rows:
            en = row.get("english", "").strip() or row.get("english_deck_name", "").strip()
            cn = row.get("chinese", "").strip() or row.get("community_chinese", "").strip()
            abbrev = row.get("abbreviations", "").strip()
            if not en or not cn or en.lower() == "english":
                continue

            abbrevs: list[str] = []
            aliases: list[str] = []
            if abbrev:
                # competitive_terms.md 缩写列实际用分号分隔（如 "Porv; cost; p"），
                # 同时兼容逗号，避免 TermAuthority 与 check_translation 解析漂移。
                for a in re.split(r"[;,]", abbrev):
                    a = a.strip()
                    if a:
                        abbrevs.append(a)

            # Community deck names section may use "English Deck Name" -> "Community Chinese".
            term_type = "competitive"
            if row.get("english_deck_name"):
                term_type = "deck_name"

            self._register(en, cn, "competitive_terms.md", term_type, aliases=aliases, abbrevs=abbrevs)

        # GN Bounty decks is 孽鬼赏金卡组, not 黄金孽鬼像赏金卡组. EN->CN only, and
        # only where the source has the abbreviation inside a deck name (see
        # get_all_for_text): 孽鬼 on its own is the card Nekker, so it can never
        # be a Chinese key of Golden Nekker.
        for row in rows:
            abbrev, written = row.get("card_abbreviation", "").strip(), row.get("in_deck_names", "").strip()
            if abbrev and written:
                self._deck_abbrevs[abbrev] = written

    def _load_keywords_map(self) -> None:
        path = self.ref_dir / "keywords_map.md"
        if not path.exists():
            return

        text = path.read_text(encoding="utf-8")
        rows = parse_markdown_table(text, min_columns=2)

        for row in rows:
            en = row.get("english", "").strip()
            cn = row.get("chinese", "").strip()
            if not en or not cn or en.lower() == "english":
                continue
            self._register(en, cn, "keywords_map.md", "keyword")

    def _load_category_map(self) -> None:
        """Load card category terms (relict / insectoid / construct / ...).

        Loaded AFTER keywords_map / competitive_terms / terminology_map so that
        collisions (leader, mage, syndicate, ...) keep the authoritative CN from
        those files via first-wins. Generic / colliding English words are skipped
        (SKIP_CATEGORY); the remaining Gwent-specific categories are registered AND
        recorded in self._categories so get_all_for_text can scan for them in
        lowercase prose (the capitalized-phrase extractor misses them).
        """
        path = self.ref_dir / "category_map.md"
        if not path.exists():
            return

        text = path.read_text(encoding="utf-8")
        rows = parse_markdown_table(text, min_columns=3)
        for row in rows:
            en = row.get("english", "").strip()
            cn = row.get("chinese", "").strip()
            if not en or en.lower() == "english":
                continue
            # category_map uses "—" for unmapped CN; _register would otherwise
            # store the em-dash as a real CN and the enforcer would match it.
            if not cn or cn in {"—", "－", "-"}:
                continue
            if en.lower() in SKIP_CATEGORY:
                continue
            self._register(en, cn, "category_map.md", "category")
            self._categories[en.lower()] = en

    def _load_slang_map(self) -> None:
        """Load community slang/jargon from slang_map.md.

        Slang is register guidance, NOT an enforced term: deliberately kept out of
        the _register lock (slang depends on tone; hard-locking it would break the
        hard-layer card-info / soft-layer rhetoric split). Stored in self._slang
        for auto_pipeline pre (slang_hints injection) and check_translation
        (reverse-scan warn).
        """
        path = self.ref_dir / "slang_map.md"
        if not path.exists():
            return
        text = path.read_text(encoding="utf-8")
        rows = parse_markdown_table(text, min_columns=3)
        for row in rows:
            en = row.get("english", "").strip()
            intended = row.get("intended_cn", "").strip()
            if not en or en.lower() == "english" or not intended:
                continue
            self._slang[en.lower()] = {
                "english": en,
                "intended_cn": intended,
                "literal_forbidden": row.get("literal_forbidden", "").strip(),
                "note": row.get("note", "").strip(),
            }
            # Surface slang CN in the CN->EN extraction index too: a CN source
            # using 加强版 should lock to "on steroids". intended_cn may carry
            # "/"-separated community variants; register each (>=2 chars).
            if re.match(r"[A-Za-z]", en):
                for variant in re.split(r"/", intended):
                    variant = variant.strip()
                    if variant and len(variant) >= 2:
                        lst = self._cn_to_ens.setdefault(variant, [])
                        if en not in lst:
                            lst.append(en)

    def _load_card_attributes_map(self) -> None:
        """Load rarity + faction (name & abbreviation) terms.

        Factions collide with terminology_map / reverse_terminology_map names, so
        this loads AFTER them: first-wins keeps the authoritative faction CN, while
        the abbreviations (NR/MO/SK/ST/SY/NE) are still attached via _add_abbrev.
        Neutral/中立 is new (no collision) so it registers fresh. Rarity words are
        generic English: registered, but they only enforce when capitalized in the
        source (no lowercase scan) to avoid false positives.
        """
        path = self.ref_dir / "card_attributes_map.md"
        if not path.exists():
            return

        text = path.read_text(encoding="utf-8")
        rows = parse_markdown_table(text, min_columns=2)
        for row in rows:
            en = row.get("english", "").strip()
            cn = row.get("chinese", "").strip()
            if not en or not cn or en.lower() == "english":
                continue
            abbr = row.get("abbreviation", "").strip()
            if abbr and abbr.lower() != "abbreviation":
                self._register(en, cn, "card_attributes_map.md", "faction",
                               abbrevs=[abbr])
                # Distinctive single-word faction names are scanned in prose too;
                # generic ones (monsters/neutral) rely on their abbreviation only.
                if en.lower() not in {"monsters", "neutral"}:
                    self._factions[en.lower()] = en
            else:
                self._register(en, cn, "card_attributes_map.md", "rarity")

    def _load_ambiguous_names(self) -> None:
        path = self.ref_dir / "ambiguous_names.md"
        if not path.exists():
            return

        text = path.read_text(encoding="utf-8")
        current_base_en: str | None = None
        current_base_cn: str = ""

        for line in text.split("\n"):
            line = line.strip()
            if line.startswith("## "):
                # Header format: "## 杰洛特 (Geralt) — 6 versions". The base
                # name may contain accented letters (Dana Méadbh, Eithné) —
                # including as the FIRST char (É...). Base names are
                # capital-initial by convention; lowercase stays accepted to
                # preserve the pre-accent grammar rather than silently
                # narrowing it.
                match = re.search(rf"\(([{_ACC_UPPER}a-z][^()]*)\)", line)
                if match:
                    current_base_en = match.group(1).strip()
                    # The Chinese before that parenthesis: "## 蟹蜘蛛 (Arachas)
                    # — 6 versions (deck slang)" has a second one.
                    cn_match = re.match(r"##\s+(.*?)\s+\(", line)
                    current_base_cn = cn_match.group(1).strip() if cn_match else ""
                continue

            if not line.startswith("|") or "---" in line or "Full Name" in line:
                continue
            if current_base_en is None:
                continue

            parts = [p.strip() for p in line.split("|")]
            # Remove leading/trailing empty slots introduced by outer pipes.
            if parts and not parts[0]:
                parts = parts[1:]
            if parts and not parts[-1]:
                parts = parts[:-1]
            if len(parts) < 3:
                continue
            full_en, cn = parts[0], parts[1]
            if not full_en or not cn or full_en.lower() == "full name":
                continue

            base_lower = current_base_en.lower()
            self._ambiguous_display[base_lower] = current_base_en
            if current_base_cn:
                self._ambiguous_cn.setdefault(base_lower, current_base_cn)
            # Column 3 is the context clue (e.g. "Fire/damage context") — it
            # rides along so the pack can show WHEN to pick this version.
            clue = parts[2] if len(parts) > 2 else ""
            variant = {"en": full_en, "cn": cn, "clue": clue}
            self._ambiguous.setdefault(base_lower, []).append(variant)

            # Also register the full name as a canonical card if not already present.
            self._register(full_en, cn, "ambiguous_names.md", "card")

    def _load_cn_fuzzy_fixes(self) -> None:
        # NOTE: this resolver intentionally ignores the "✓" Type-column marker that
        # check_translation.load_fuzzy_fixes uses to skip "actually correct" rows.
        # Here every wrong->correct pair is registered as a soft alias/correction,
        # which is desired (e.g. 迪迦 resolves to 辛迪加/Syndicate for lookups). If you
        # add a ✓-marked row expecting BOTH consumers to skip it, update this method.
        path = self.ref_dir / "cn_fuzzy_fixes.md"
        if not path.exists():
            return

        text = path.read_text(encoding="utf-8")
        rows = parse_markdown_table(text, min_columns=2)

        for row in rows:
            wrong = row.get("wrong", "").strip()
            correct = row.get("correct", "").strip()
            if not wrong or not correct or wrong.lower() == "wrong":
                continue
            self._add_cn_correction(wrong, correct)
            # If correct is a known CN, register wrong-CN as alias for the EN.
            if correct in self._cn_entries:
                entry = self._cn_entries[correct]
                self._add_alias(wrong, entry["canonical_en"])

    def _load_correction_guide(self) -> None:
        path = self.ref_dir / "correction_guide.md"
        if not path.exists():
            return

        text = path.read_text(encoding="utf-8")
        rows = parse_markdown_table(text, min_columns=2)

        for row in rows:
            wrong = row.get("wrong", "").strip()
            right = row.get("right", "").strip()
            if not wrong or not right or wrong.lower() == "wrong":
                continue
            # Correction guide Section 1 is EN wrong -> EN right; others may be mixed.
            # We treat "right" as canonical EN if it maps to a known CN; otherwise store as alias.
            right_lower = right.lower()
            if right_lower in self._entries:
                entry = self._entries[right_lower]
                self._register(
                    right,
                    entry["cn"],
                    "correction_guide.md",
                    "terminology",
                    aliases=[wrong],
                )
            else:
                self._add_alias(wrong, right)

    def _load_effect_text(self) -> None:
        """Load official card effect text (EN + CN) from effect_text.json.

        Built by build_effect_reference.py from the card-data SSOT. Holds the
        official CN ability per card so the translation pipeline can inject it
        for the agent to copy verbatim when quoting effects. Degrades to empty
        (no injection) if the file is missing; on a parse/encoding error it
        degrades to empty AND warns on stderr so the failure is not silent.
        health_check also validates parseability independently.
        """
        path = self.ref_dir / "effect_text.json"
        if not path.exists():
            return
        try:
            import json
            self._effects = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            # A truncated/corrupt file would silently disable effect injection
            # across the whole pipeline — surface it instead of hiding it.
            print(f"[WARN] effect_text.json failed to parse ({exc}); "
                  f"effect injection disabled.", file=sys.stderr)
            self._effects = {}

    # -- public API --

    @property
    def cn_entries(self) -> dict[str, dict]:
        """Read access to the CN index (official CN name -> entry, first wins)."""
        return self._cn_entries

    def resolve(self, term: str) -> dict | None:
        """Resolve any term (EN, CN, alias, abbreviation) to canonical info.

        Returns a dict with keys:
            canonical_en: str
            cn: str
            source: str
            type: str
            aliases: list[str]
            abbrevs: list[str]
            variants: list[dict]  # only populated for ambiguous base names
            match_type: str       # exact, alias, abbreviation, cn_exact, cn_correction, ambiguous_base
        """
        if not term or not term.strip():
            return None

        original = term.strip()
        key = original.lower()

        # Ambiguous base name — checked BEFORE the exact registry. Several
        # bases are themselves cards (Regis, Dandelion, Ciri): an exact hit
        # on the base used to pin the gate to the BASE version, rejecting a
        # context-chosen subtitle version (vampire context -> Regis:
        # Bloodlust) as a violation. Resolving the bare base to ambiguous
        # lets the gate accept any official version; full names ("Regis:
        # Bloodlust") still resolve exactly via the registry below.
        if key in self._ambiguous:
            return {
                "canonical_en": original,
                "cn": "",
                "source": "ambiguous_names.md",
                "type": "ambiguous",
                "aliases": [],
                "abbrevs": [],
                "variants": list(self._ambiguous[key]),
                "match_type": "ambiguous_base",
            }

        # Direct English match.
        if key in self._entries:
            return self._make_result(self._entries[key], "exact")

        # Alias -> English.
        if key in self._alias_to_en:
            canonical_key = self._alias_to_en[key]
            if canonical_key in self._entries:
                return self._make_result(self._entries[canonical_key], "alias")

        # Abbreviation -> English.
        upper = original.upper()
        if upper in self._abbrev_to_en:
            canonical_key = self._abbrev_to_en[upper]
            if canonical_key in self._entries:
                return self._make_result(self._entries[canonical_key], "abbreviation")

        # Direct Chinese match.
        if original in self._cn_entries:
            return self._make_result(self._cn_entries[original], "cn_exact")

        # Chinese correction.
        if original in self._cn_corrections:
            corrected = self._cn_corrections[original]
            if corrected in self._cn_entries:
                return self._make_result(self._cn_entries[corrected], "cn_correction")

        # Possessive fallback: "Schirru's" -> "Schirru". Full-name forms
        # ("Dragon's Dream") already matched exactly above; only a trailing
        # possessive that failed every path retries without it.
        if key.endswith("'s") and len(key) > 4:
            stripped = self.resolve(original[:-2])
            if stripped:
                return stripped
        return None

    def _make_result(self, entry: dict, match_type: str) -> dict:
        return {
            "canonical_en": entry["canonical_en"],
            "cn": entry["cn"],
            "source": entry["source"],
            "type": entry["type"],
            "aliases": list(entry.get("aliases", [])),
            "abbrevs": list(entry.get("abbrevs", [])),
            "variants": [],
            "match_type": match_type,
        }

    def get_official_ability(self, en_name: str) -> dict | None:
        """Return the official effect record for a card by English name, or None.

        Record: {en, cn_name, cn_ability, card_id}. cn_ability is the official
        Chinese ability text the agent should copy verbatim when quoting the
        card's effect.
        """
        if not en_name:
            return None
        return self._effects.get(en_name.strip().lower())

    def plural_homonym(self, word: str) -> str:
        """The Chinese of the one card whose name ends with the plural of the
        one-word card `word`; "" when there is none, or more than one.

        "two Volunteers" are two copies of Volunteer or of Mahakam Volunteers,
        and the translation may carry either Chinese (see get_all_for_text).
        """
        index = self._plural_homonyms
        if index is None:
            tails: dict[str, list[str]] = {}
            for entry in self._entries.values():
                words = entry.get("canonical_en", "").split()
                if entry.get("type") == "card" and len(words) > 1:
                    tails.setdefault(words[-1].lower(), []).append(entry.get("cn", ""))
            # One Chinese per last word; none where cards disagree.
            index = {k: v[0] if len(v) == 1 else "" for k, v in tails.items()}
            self._plural_homonyms = index
        return index.get(_regular_plural(word.lower()), "")

    def lookup_names(self, text: str) -> Iterator[tuple[str, str]]:
        """Yield ``(canonical_en, surface)`` for every card and deck name of the table in `text`.

        The names are looked up, not guessed: each word of the text is tried
        as the start of a name, and the name must follow as the table spells
        it, give or take an apostrophe or a plural (see _name_pattern). So a
        name is found wherever it sits, however the sentence continues, and
        nothing that is not in the table can be found. ``surface`` is the name
        as this text writes it. A name may be yielded more than once (several
        occurrences, or an alias next to its canonical name); callers collect
        the results.
        A name that holds one of the game's own look-alike names (see
        LOWERCASE_CARD_NAMES) is looked up in any case (_name_pattern): Masterful
        Sihil, Nekker Warrior and Melitele deck are the same written in
        lowercase, and no ordinary phrase reads like them.
        The other terms of the table (keywords, community phrases) are not
        names: they are found by the direct scans in get_all_for_text.

        Single words are not looked up: a single-word deck name ("Aristocrats")
        is an ordinary word whenever a sentence starts with it, and the
        single-word cards are the business of _aggressive_card_matches.
        """
        index = self._name_index
        if index is None:
            index = self._name_index = {}
            for entry in self._entries.values():
                if entry["type"] not in ("card", "deck_name"):
                    continue
                for name in (entry["canonical_en"], *entry.get("aliases", [])):
                    if " " not in name:
                        continue
                    first = re.match(r"\w+", name).group().lower()
                    any_case = any(_whole_words(short).search(name) for short in LOWERCASE_CARD_NAMES)
                    index.setdefault(first, []).append((_name_pattern(name, any_case), entry["canonical_en"]))
        for word in re.finditer(r"\w+", text):
            # The index is keyed by the name's first word as the table spells
            # it; the text may write that word in the plural ("Crows-eye").
            spelled = word.group().lower()
            keys = {spelled, *_singular_forms(spelled)}
            for key in sorted(keys):
                for pattern, canonical_en in index.get(key, ()):
                    found = pattern.match(text, word.start())
                    if found:
                        yield canonical_en, found.group(0)

    def _aggressive_card_matches(
        self, text: str, unresolved: list[str] | None = None,
    ) -> list[tuple[str, str]]:
        """Aggressive deterministic matching for card-name VARIANTS the strict
        regex extractors miss. Returns list of (canonical_en_display, variant)
        pairs for get_all_for_text to resolve exactly and lock.

        Order: accent-insensitive exact -> reverse containment -> edit distance.
        All paths guarded against common-word false positives (token ≥
        CARD_VARIANT_MIN_TOKEN, Capitalized/ALLCAPS, not is_likely_common_word).

          text:       source text (scanned for single capitalized words)
          unresolved: candidates the strict extractors produced but resolve()
                      rejected (phrases like "Geraltt of Rivia"); fed to edit
                      distance so the robust phrase extractor is reused.
        """
        idx = _card_variant_index(self.ref_dir)
        norm_to_display = idx["norm_to_display"]
        word_to_norms = idx["word_to_norms"]
        by_len = idx["by_len"]

        # Words that appear in LOWERCASE in the text. A proper-noun card name
        # (Donimir, Erland, Froth) is always capitalized; a common English word
        # that only coincidentally completes one card name (baron, rain, season)
        # virtually also appears lowercase in prose. Used to keep reverse
        # containment from locking generic words.
        lowercase_words = {_fold_ascii(w) for w in re.findall(r"\b[a-z][a-z]+\b", text)}

        results: list[tuple[str, str]] = []
        seen_canon: set[str] = set()

        def _emit(norm_canon: str, variant: str) -> None:
            display = norm_to_display.get(norm_canon)
            if display and norm_canon not in seen_canon:
                seen_canon.add(norm_canon)
                results.append((display, variant))

        def _word_ok(norm: str, span: str) -> bool:
            if len(_fold_ascii(span)) < CARD_VARIANT_MIN_TOKEN:
                return False
            # Common-word guard applies to the FUZZY path too (not only reverse
            # containment): otherwise Boost / Baron / Armor still fuzzy-lock a card.
            return not (is_likely_common_word(span)
                        or is_likely_common_word(span.title())
                        or norm in CARD_VARIANT_COMMON_WORDS)

        # 1. Single capitalized words from the text, in a fixed order. Iterating
        #    a set made the lock depend on the process's hash seed, and a
        #    possessive made the worst of it: "Cleaver's" fuzzy-matched the card
        #    Cleaver under the possessive's name, the standalone "Cleaver" that
        #    followed was skipped as a duplicate, and that result was then dropped
        #    as lying inside "Cleaver's Muscle" — so whether Cleaver was locked
        #    depended on which of the two the set yielded first. A possessive is
        #    matched as its base, as resolve() does.
        spans = {m.group(0) for m in _VARIANT_TOKEN_RE.finditer(text)}
        for span in sorted(s[:-2] if s.endswith("'s") and len(s) > 4 else s for s in spans):
            norm = _fold_ascii(span)
            if not norm or len(norm) < CARD_VARIANT_MIN_TOKEN:
                continue
            # Game keywords / terminology (deploy, boost, order, ...) and common
            # game verbs are NOT cards — never route them through card matching;
            # the keyword/terminology layer handles them. Fixes Deploy -> Decoy etc.
            if norm in self._game_terms or norm in AGGRESSIVE_SKIP_GAME_WORDS:
                continue
            # (a) accent-insensitive exact (Schirru -> Schirrú).
            if norm in norm_to_display:
                _emit(norm, span)
                continue
            # A single-word card named in the plural ("two Beggars") is the
            # card. Its plural is read as the name only where the steps below
            # would otherwise lock a DIFFERENT card for it (乞丐王 for Beggars):
            # read on its own, it also turned ordinary plurals whose singular
            # happens to be a card into locks (Rats, Cows, Harpies).
            singular = next((s for s in _singular_forms(norm) if s in norm_to_display), None)
            if (singular and (singular in self._game_terms
                              or singular in AGGRESSIVE_SKIP_GAME_WORDS)):
                singular = None
            # (b) reverse containment (Dagur -> Dagur Two Blades, Froth -> Golden
            #     Froth) — ONLY when unambiguous: the token must be a whole word
            #     of EXACTLY ONE longer canonical name, and not a faction, a
            #     common word, or a word that names something of its own.
            #     Ambiguous fragments (Knight, Brokvar, Arachas) and factions
            #     (Skellige) are left to the strict extractor, which catches the
            #     full names (Redanian Knight, Brokvar Warrior ...) they belong to.
            #     A keyword or nickname is never read as a card's first word:
            #     capitalized "Fruits" is the deck (蛆妈), "Tutor" the keyword,
            #     "John" an ambiguous base — locking them to Fruits of Ysgith,
            #     Ban Ard Tutor or John Natalis blocked the correct rendering.
            sl = span.lower()
            if (sl not in self._factions
                    and norm not in lowercase_words
                    and norm not in CARD_VARIANT_COMMON_WORDS
                    and not is_likely_common_word(span)
                    and not is_likely_common_word(span.title())
                    and self.resolve(span) is None):
                longer = [c for c in word_to_norms.get(norm, ())
                          if len(c) > len(norm)]
                if len(longer) == 1:
                    _emit(singular or longer[0], span)
                    continue
            # (c) edit distance for single words (Geraltt -> Geralt) — the risky
            #     step, so guard against common words (blacklist + comparative) and
            #     tighten the threshold for short tokens (<=6 chars use edit-dist 1
            #     so Deploy cannot reach Decoy at distance 2).
            if len(norm) >= CARD_FUZZY_MIN_TOKEN and _word_ok(norm, span):
                max_edit = (CARD_FUZZY_SHORT_MAX_EDIT
                            if len(norm) <= CARD_FUZZY_SHORT_MAXLEN
                            else CARD_FUZZY_MAX_EDIT)
                best = _best_fuzzy(norm, by_len, max_edit)
                if best:
                    _emit(singular if singular and best != singular else best, span)

        # 2. Unresolved candidates (phrases) -> accent-exact or edit distance.
        for cand in unresolved or ():
            s = cand.strip()
            if not s:
                continue
            first = s.split()[0] if s.split() else s
            # Blacklist-only guard (NOT the comparative regex): the -er/-est rule
            # would wrongly drop real card names ending in -er (Yennefer), so
            # phrases rely on the curated SKIP_WORDS_FULL list to drop pure prose.
            if first in SKIP_WORDS_FULL or first.title() in SKIP_WORDS_FULL:
                continue
            norm = _fold_ascii(s)
            if len(norm) < CARD_FUZZY_MIN_TOKEN:
                continue
            if norm in norm_to_display:
                _emit(norm, s)
                continue
            best = _best_fuzzy(norm, by_len)
            if best:
                _emit(best, s)

        return results

    def get_all_for_text(self, text: str) -> list[dict]:
        """Extract and resolve all known terms from a source text.

        Fully-subsumed entries are dropped: a term whose every occurrence sits
        inside a longer locked card name yields no standalone lock (the CJK
        absorb rule would make it unpassable at the gate), and so does one that
        sits inside a deck nickname that is not locked. See _drop_subsumed.
        The terms come back in the order the text has them (see _text_order).
        """
        # Typographic apostrophes/quotes -> ASCII (position-preserving 1:1
        # translate): sources write "Dragon’s Dream" while card data uses
        # "Dragon's Dream" — without this fold the phrase extractors miss the
        # real card and only its substrings get locked.
        text = _without_glued_names(text.translate(_QUOTE_NORM))
        candidates: set[str] = set()
        for name in extract_card_names(text):
            candidates.add(name.strip())
        for name in extract_card_names_no_colon(text, max_words=5, min_length=4):
            candidates.add(name.strip())
        for name in extract_terms_from_markdown(text):
            candidates.add(name.strip())
        for name in extract_capitalized_phrases(text, max_words=3, min_length=4):
            candidates.add(name.strip())
        for abbrev in extract_abbreviations(text):
            candidates.add(abbrev.strip())

        # The multi-word names of the table are looked up in the text directly.
        # The extractors above guess names from capitalization, and a guess can
        # only be as good as its pattern: each run of words is taken greedily
        # from its first word, a hyphen ends a word, a function word cannot
        # precede a colon. So "I like Call of Harmony a lot" yielded "Call of
        # Harmony a", "Half-Elf Hunter" only "Elf Hunter", "Temple of Melitele:
        # Congregation" only "Melitele: Congregation": the name itself was not
        # locked and the words inside it were. A lookup is a membership test,
        # so a name is found wherever it sits.
        covers: list[str] = []
        # The spellings the text holds each looked-up name with, by canonical
        # name: the table's own, a plural, a dropped 's.
        surfaces: dict[str, set[str]] = {}
        for canonical_en, surface in self.lookup_names(text):
            candidates.add(canonical_en)
            surfaces.setdefault(canonical_en, set()).add(surface)

        # Single-word ambiguous base names (e.g. "Geralt", "Regis") are not caught
        # by the regex extractors above. Scan for them directly.
        text_lower = text.lower()
        for base_lower, variants in self._ambiguous.items():
            # Match as a whole word to avoid false positives.
            if re.search(rf"\b{re.escape(base_lower)}\b", text_lower):
                candidates.add(self._ambiguous_display.get(base_lower, base_lower))

        # Category terms (relict, insectoid, ...) usually appear lowercase in
        # prose ("GN relicts", "vampire deck") and are missed by the capitalized
        # extractors above. Scan them directly, tolerating a trailing plural -s.
        for cat_lower, canonical_en in self._categories.items():
            if re.search(rf"\b{re.escape(cat_lower)}s?\b", text_lower):
                candidates.add(canonical_en)

        # Distinctive faction names (Nilfgaard, Skellige, Scoia'tael, Syndicate,
        # Northern Realms) — single capitalized words missed by the phrase
        # extractor. Plain word match (faction names are not pluralized).
        for fac_lower, canonical_en in self._factions.items():
            if re.search(rf"\b{re.escape(fac_lower)}\b", text_lower):
                candidates.add(canonical_en)

        # Game terms (deploy / provision / order / Meta / deck names) usually appear
        # as single lowercase or capitalized words in prose and are missed by the
        # capitalized card-name extractors above. Scan them directly (word-boundary)
        # so the EN->CN lock covers them, matching the CN->EN dictionary lookup.
        # Ordinary-English phrases are blanked first (see COMMON_WORD_FRAMES).
        term_scan = _COMMON_WORD_FRAMES_RE.sub(lambda m: " " * len(m.group(0)), text_lower)
        for gt_lower, canonical_en in self._game_terms.items():
            if re.search(rf"\b{re.escape(gt_lower)}\b", term_scan):
                candidates.add(canonical_en)

        # Multi-word reference terms whose FIRST token is a skip word (e.g.
        # "The Great Oak", "The Guardian") are dropped by the capitalized-phrase
        # extractors' first-word filter (SKIP_WORDS_MINIMAL includes "The"). Scan
        # the text directly for every such name, mirroring the
        # ambiguous/category/faction/game-term scans above. A word-boundary phrase
        # match is a strict membership test against the reference table, so
        # generic prose like "The player" or "The meta" can never lock here.
        if self._skip_first_terms is None:
            skip_lower = {w.lower() for w in SKIP_WORDS_MINIMAL}
            self._skip_first_terms = [
                (en_lower, e["canonical_en"])
                for en_lower, e in self._entries.items()
                if " " in en_lower and en_lower.split(" ", 1)[0] in skip_lower
            ]
        for en_lower, display_en in self._skip_first_terms:
            if re.search(rf"\b{re.escape(en_lower)}\b", text_lower):
                candidates.add(display_en)

        # Sort by length descending so full names are resolved before
        # abbreviations. The candidate itself breaks ties, which makes the
        # order total: two spellings of one name (the text's "Lined Pockets
        # Crimes" and the table's lowercase one) are the same length, and
        # whichever the set yielded first became the term of the lock — a
        # different one under each hash seed.
        candidates = sorted(candidates, key=lambda x: (-len(x), x.lower(), x))

        results: list[dict] = []
        seen: set[tuple[str, str]] = set()
        unresolved: list[str] = []
        for cand in candidates:
            resolved = self.resolve(cand)
            if not resolved:
                unresolved.append(cand)
                continue
            if (resolved["type"] == "deck_name"
                    and is_descriptive_deck_name(resolved["canonical_en"])):
                # A guess can hand over a descriptive name whole. It is not
                # locked wherever it comes from (see lookup_names).
                covers.append(resolved["canonical_en"])
                continue
            seen_key = (resolved["canonical_en"].lower(), resolved["cn"])
            if seen_key in seen:
                continue
            seen.add(seen_key)
            results.append({"term": cand, **resolved})

        # Aggressive catch-all for VARIANTS the strict extractors/resolve missed
        # (reverse containment + edit distance, e.g. Double-Bladed Dagur,
        # Froth, Schirru, Geraltt of Rivia). Each hit resolves to the canonical
        # card and locks its official CN via the same mechanism above; the source
        # variant is recorded as the matched term.
        for canonical_en, variant in self._aggressive_card_matches(text, unresolved):
            resolved = self.resolve(canonical_en)
            if not resolved:
                continue
            seen_key = (resolved["canonical_en"].lower(), resolved["cn"])
            if seen_key in seen:
                continue
            seen.add(seen_key)
            results.append({"term": variant, **resolved})

        # A look-alike card written as none of the scans above take a name: in
        # lowercase, in the plural, with a possessive (melitele is so strong,
        # nekkers got a buff). Only where its name is the game's own (see
        # _named_in_source): then it is the card as much as the table's
        # spelling of it is, and a name inside a longer one is dropped below
        # with every other.
        named = {str(r.get("canonical_en") or "").lower() for r in results}
        for surface, short in _named_in_source(text, named):
            resolved = self.resolve(short)
            if resolved:
                results.append({"term": surface, **resolved})

        # A one-word card locked through its plural may be named by the longer
        # card whose name ends with that plural (Volunteer / Mahakam Volunteers).
        for r in results:
            if (r.get("type") == "card" and " " not in r["canonical_en"]
                    and r["term"].lower() != r["canonical_en"].lower()):
                longer = self.plural_homonym(r["canonical_en"])
                if longer and longer not in r["cn"].split("/"):
                    r["cn"] = r["cn"] + "/" + longer
        keep = _cover_deck_expressions(results, text, covers)
        factions = frozenset(a for r in results if r.get("type") in ("terminology", "faction")
                             for a in locked_abbreviations(r))
        deck_spans = _deck_name_spans(text, surfaces, self._entries, factions)
        _attach_faction_abbreviations(results, text, deck_spans)
        # GN is written out: the card 黄金孽鬼像, or 孽鬼 xx where the source
        # names a deck with it (孽鬼赏金; the nickname GN deck as 孽鬼卡组).
        for r in results:
            for abbrev, short in self._deck_abbrevs.items():
                if r.get("type") == "card" and abbrev in r.get("abbrevs", []):
                    if _names_a_deck([abbrev, r["canonical_en"], *r.get("aliases", [])], text, deck_spans):
                        r["deck_short"] = short
                elif r.get("type") == "deck_name" and r["canonical_en"].split()[:1] == [abbrev]:
                    owner = next((e for e in self._entries.values()
                                  if e.get("type") == "card" and abbrev in e.get("abbrevs", [])), None)
                    card_cn = (owner or {}).get("cn", "")
                    if card_cn and r["cn"].startswith(card_cn):
                        r["deck_short"] = short + r["cn"][len(card_cn):]
        return _text_order(_drop_subsumed(results, text, covers, surfaces, frozenset(keep)), text)

    # --- CN->EN source extraction (dictionary lookup) -------------------------

    def _cn_to_ens_index(self) -> dict[str, list[dict]]:
        """Build the collision-aware CN -> [entry] map used by CN extraction.

        Joins self._cn_to_ens (CN -> [canonical_en]) to self._entries. Slang /
        community terms are deliberately NOT registered as hard terms, so their
        English is absent from _entries; a minimal synthetic record keeps them
        resolvable so they still surface from a Chinese source.
        """
        out: dict[str, list[dict]] = {}
        for cn, ens in self._cn_to_ens.items():
            entries: list[dict] = []
            for en in ens:
                e = self._entries.get(en.lower())
                if e:
                    entries.append(e)
                else:
                    entries.append({
                        "canonical_en": en, "cn": cn,
                        "source": "slang_map.md", "type": "slang",
                    })
            if entries:
                out[cn] = entries
        # An ambiguous base a source writes alone (梅里泰莉神庙, 树人螳螂) is one
        # name and a known one, but it is no card of its own, so it is not
        # among the keys above. Longest-first matching then reached the shorter
        # name inside it and locked that: 梅里泰莉, the unit Melitele, for the
        # artifact Temple of Melitele — a different card. Where a shorter key
        # sits inside such a base, the base is a key of its own and holds its
        # versions. Where none does (篡位者) nothing is claimed today, and
        # nothing changes.
        for base_lower, variants in self._ambiguous.items():
            base_cn = self._ambiguous_cn.get(base_lower, "")
            if len(base_cn) < 2 or base_cn in out:
                continue
            if not any(len(key) >= 2 and key != base_cn and key in base_cn for key in out):
                continue
            entries = [self._entries[v["en"].lower()] for v in variants
                       if self._entries.get(v["en"].lower())]
            if entries:
                out[base_cn] = entries
        return out

    @staticmethod
    def _emit_cn_result(
        term: str,
        entries: list[dict],
        match_type: str,
        canonical_cn: str | None,
        results: list[dict],
        seen_terms: set[str],
    ) -> None:
        """Append one resolved CN->EN hit (single candidate or collision).

        A single English key that ends with a faction abbreviation is accepted
        by the gate, and listed by the pack, beside its stem
        (stem_before_faction): "knights nr" also as "knights". A collision
        takes its candidates as they are: the stem of a legacy alias there
        ("armor sk" -> "armor") is a common keyword, and the collision already
        holds a natural name.
        """
        if term in seen_terms:
            return
        cc = canonical_cn or entries[0].get("cn", term)
        seen_terms.add(term)
        ens = [e["canonical_en"] for e in entries]
        if len({e.lower() for e in ens}) <= 1:
            e0 = entries[0]
            stem = stem_before_faction(e0["canonical_en"])
            results.append({
                "term": term,
                "canonical_en": e0["canonical_en"],
                "cn": cc,
                "source": e0.get("source", ""),
                "type": e0.get("type", ""),
                "match_type": match_type,
                "candidates": [{"en": e0["canonical_en"], "cn": cc}],
                "variants": [],
                "aliases": [stem] if stem else [],
                "abbrevs": [],
            })
        else:
            cands = [{"en": e["canonical_en"], "cn": e.get("cn", cc)}
                     for e in entries]
            results.append({
                "term": term,
                "canonical_en": "",
                "cn": cc,
                "source": entries[0].get("source", ""),
                "type": "ambiguous",
                "match_type": "cn_collision",
                "candidates": cands,
                "variants": cands,
                "aliases": [],
                "abbrevs": [],
            })

    def get_all_for_text_cn(self, text: str) -> list[dict]:
        """Extract known Chinese card/term names from a CN->EN source text.

        Mirror of get_all_for_text for the CN->EN direction. The existing
        extractors are English regexes and yield nothing on a Chinese source
        (empty lock -> silent-pass). This layer does dictionary lookup of every
        known Chinese name (4lang CN column + card_overrides + keywords /
        terminology / competitive / slang CN) found in the source, then:

          1. exact substring lookup (longest keys first),
          2. wrong->correct CN corrections (community / typo variants), where
             the old name stands on its own, and
          3. a bounded fuzzy pass for card names misspelt in one character:
             every all-hanzi window that is one character away from a card
             name, the window that explains the most characters first.

        A name is part of a longer name, not a name of its own, where it lies
        inside one at each of its occurrences: 松鼠 inside 松鼠党, the second
        time the text has 松鼠党 as well as the first; 雷吉斯 and 鸣镝动怒 inside
        the old name 雷吉斯的鸣镝动怒 of Regis: Bloodlust, which step 2
        corrects; 女海妖 inside 尖瞟女海妖, which step 3 finds. A key that
        overlaps a longer name matched only in part is part of it too (士兵 at
        the end of a second 陶森特游侠骑士), and so is a fuzzy window that
        overlaps a name taken without containing it: 鹫学派猎魔人 inside
        狮鹫学派猎魔人 is not a misspelt 猫学派猎魔人, nor is 奥贝伦很 at the
        end of 囧侵者奥贝伦 a misspelt 奥贝伦王. A window that holds a shorter
        name taken inside it is still read: that may be a longer name misspelt
        (黄金孽鬼象 holds 孽鬼). A window that is a known name with one
        character more before or after it is that name with something glued
        to it in the text (和女海妖, 吸血鬼很), not a misspelt card; nor is
        one written as it is in a name with a separator in it
        (布洛克莱昂之怒 in 艾思娜：布洛克莱昂之怒 is not a misspelt
        布洛克莱昂之水).

        Each hit resolves to its official English; a CN name shared by several
        cards (迪门家族水手 -> Dimun Pirate AND Dimun Corsair) is reported as a
        collision carrying every candidate. The terms come back in the order
        the text has them (see _text_order).
        """
        if not text:
            return []

        cn_to_entries = self._cn_to_ens_index()
        results: list[dict] = []
        seen_terms: set[str] = set()
        matched: set[str] = set()

        def spans_of(name: str) -> list[tuple[int, int]]:
            return [(m.start(), m.end()) for m in re.finditer(re.escape(name), text)]

        # Every occurrence of each name matched below. A name that lies inside
        # one of these spans is part of that name, not a name of its own.
        taken: list[tuple[int, int]] = []

        def take(name: str) -> None:
            taken.extend(spans_of(name))

        def over_a_longer_name(start: int, end: int) -> bool:
            """Whether a longer name taken lies over ``text[start:end]``: what
            is there belongs to that name, its last character included, to a
            key that begins with it (士兵 in 陶森特游侠骑士兵)."""
            return any(s < end and start < e and e - s > end - start for s, e in taken)

        def inside_names_taken(term: str, spans: list[tuple[int, int]]) -> bool:
            """Whether every occurrence of ``term`` lies inside a longer one
            of ``spans``."""
            return all(any(s <= a and b <= e and e - s > b - a for s, e in spans)
                       for a, b in spans_of(term))

        # 1. Exact dictionary-substring lookup, longest CN keys first so a
        #    longer card name is matched before a shorter one it contains.
        #    A short key is matched only outside every occurrence of a longer
        #    name matched already (松鼠 inside 松鼠党 -> Squirrel is not another
        #    card). A key that overlaps a name of its own length matched before
        #    it only in part (金卡 and 赏金 in 大赏金卡组) is left out where that
        #    name first matched, as it always was: which of the two the text
        #    means is in no table.
        consumed: list[tuple[int, int]] = []
        for cn in sorted(cn_to_entries, key=len, reverse=True):
            if len(cn) < 2 or cn in matched:
                continue
            # Literal substring scan via str.find — no regex needed for a plain
            # literal (re.finditer(re.escape(cn)) here thrashed the 512-entry
            # re compile cache across ~1700 CN keys).
            occ_start = -1
            pos = 0
            while (idx := text.find(cn, pos)) != -1:
                end = idx + len(cn)
                if not over_a_longer_name(idx, end) and all(end <= s or idx >= e for s, e in consumed):
                    occ_start = idx
                    break
                pos = idx + 1
            if occ_start == -1:
                continue
            consumed.append((occ_start, occ_start + len(cn)))
            matched.add(cn)
            take(cn)
            self._emit_cn_result(cn, cn_to_entries[cn], "cn_exact",
                                 cn, results, seen_terms)

        # 2. wrong->correct CN corrections (card_overrides Renamed/Corrected,
        #    cn_fuzzy_fixes): a community/typo CN in the source resolves to the
        #    corrected CN's official English candidates — where it stands on
        #    its own. One that only sits inside a longer known name is part of
        #    that name: 迪迦 in 大奖迪迦, 火誓者迪迦, ... is not the faction
        #    nickname on its own (user's ruling, 2026-12-21). The old spelling
        #    is a name taken even where the text has the new spelling too, and
        #    that is locked already: then it adds no result, and the names
        #    inside it are part of it all the same.
        for wrong, correct in self._cn_corrections.items():
            if len(wrong) < 2 or wrong in matched or not stands_alone(text, wrong, cn_to_entries):
                continue
            entries = cn_to_entries.get(correct)
            if not entries:
                continue
            matched.add(wrong)
            take(wrong)
            if correct not in matched:
                self._emit_cn_result(wrong, entries, "cn_correction",
                                     correct, results, seen_terms)

        # 3. Bounded fuzzy: all-hanzi windows not matched exactly, one
        #    character away from a known CN key of the same length. Restricted
        #    to PROPER-NOUN CARD names (>=4 chars): a 3-char or
        #    terminology/slang key collides too often with ordinary prose (e.g.
        #    测试句 ~ ptr/pts), and known typos are already covered by the
        #    correction layer above. Windows run to the length of the longest
        #    such name: a name of seven characters or more misspelt is that
        #    name, and read only in shorter windows it looks like other cards
        #    (伊森格林的劝告 less a character is 伊森格林). Once found, a
        #    misspelt name is a name taken like any other: a window with an
        #    edge inside it is not read. Capped to bound cost/noise.
        by_len: dict[int, list[str]] = {}
        for cn, entries in cn_to_entries.items():
            if len(cn) >= 4 and all(e.get("type") == "card" for e in entries):
                by_len.setdefault(len(cn), []).append(cn)
        # A window one character away from a key differs from it in exactly
        #    one position (same length): the key with that position masked is
        #    looked up, for each position of the window.
        near: dict[int, dict[tuple[int, str, str], list[str]]] = {}
        for L, keys in by_len.items():
            table: dict[tuple[int, str, str], list[str]] = {}
            for key in keys:
                for i in range(L):
                    table.setdefault((i, key[:i], key[i + 1:]), []).append(key)
            near[L] = table

        def key_one_char_away(window: str) -> str | None:
            """The first key of the window's length (in the tables' order)
            that differs from it in exactly one position."""
            found = []
            for i in range(len(window)):
                found += [key for key in near[len(window)].get((i, window[:i], window[i + 1:]), ())
                          if key[i] != window[i]]
            return min(found, key=by_len[len(window)].index) if found else None

        # A run of Han characters, four or more, of a key that has another
        # character in it too (布洛克莱昂之怒 in 艾思娜：布洛克莱昂之怒).
        # Written as it is in that key, it is that name's part, with the
        # separator written otherwise or the other part misspelt: not another
        # card misspelt (it is one character away from 布洛克莱昂之水).
        name_parts = {run for cn in cn_to_entries if re.search(r"[^一-鿿]", cn)
                      for run in re.findall(r"[一-鿿]{4,}", cn)}

        # Positions strictly inside a name taken (not at its two ends): a
        # window with an edge there overlaps that name without containing it.
        # The names taken are those the steps above matched and each misspelt
        # name the fuzzy pass finds; whether a window may be read is decided
        # where it is read. One byte per position up to len(text), for a
        # window that ends there.
        inside = bytearray(len(text) + 1)
        for s, e in taken:
            for i in range(s + 1, e):
                inside[i] = 1
        # Where each misspelt name was read, (start, end).
        fuzzy_spans: list[tuple[int, int]] = []

        def read(start: int, length: int) -> bool:
            """Whether the window of ``length`` characters at ``start`` has
            both of its edges outside every name taken."""
            return not inside[start] and not inside[start + length]

        # The characters the names taken account for, as a running total: a
        # window explains its other characters.
        named = bytearray(len(text))
        for s, e in taken:
            named[s:e] = b"\x01" * (e - s)
        running = [0]
        for flag in named:
            running.append(running[-1] + flag)

        # Every all-hanzi window: what it explains (less what a name taken
        # accounts for), its length, where it begins.
        windows: list[tuple[int, int, int]] = []
        for L in sorted(by_len):
            for m in re.finditer(rf"(?=([一-鿿]{{{L}}}))", text):
                start = m.start()
                windows.append((running[start + L] - running[start] - L, -L, start))
        # The window that explains the most is read first, then of two that
        # explain as much the longer one, then the earlier in the text. A
        # misspelt name explains all of its characters; a window made of a
        # matched name and the beginning of the next, misspelt one explains
        # two (松鼠党佣兵 in 松鼠党佣兵囧约); the tail of a misspelt name with
        # the character after it explains less than the name (奥贝伦很 in
        # 囧侵者奥贝伦很强). Each misspelt name found is a name taken: a
        # window with an edge inside it is not read after that. The order
        # does not depend on the process's hash seed, nor does what is kept
        # past the cap.
        windows.sort()
        fuzzy_emitted = 0
        FUZZY_CAP = 25
        for _explained, neg_length, start in windows:
            L = -neg_length
            w = text[start:start + L]
            # A window with an edge inside a name taken is part of that name,
            # or crosses from one name into the next (孽鬼战场动员 is 孽鬼 and
            # 战场动员, not a misspelt 孽鬼战士).
            if not read(start, L) or w in matched or w in seen_terms:
                continue
            # A window that is a known name with one character more
            # before or after it is that name with something glued to it
            # in the text (和女海妖, 吸血鬼很, 鹰身女妖很), not a misspelt
            # card that happens to be one character longer (小女海妖,
            # 吸血鬼女, 鹰身女妖蛋). A typo anywhere else in a card name is
            # still found (user's ruling, 2026-12-21 for the character
            # after the name; 2026-12-28 for the character before it).
            # Nor is a window that is written as a part of a name with a
            # separator in it (name_parts).
            if w[:-1] in cn_to_entries or w[1:] in cn_to_entries or w in name_parts:
                continue
            hit = key_one_char_away(w)
            if hit:
                self._emit_cn_result(w, cn_to_entries[hit], "cn_fuzzy",
                                     hit, results, seen_terms)
                found = [(s, s + L) for s, _e in spans_of(w) if read(s, L)]
                fuzzy_spans.extend(found)
                for s, _e in found:
                    for i in range(s + 1, s + L):
                        inside[i] = 1
                fuzzy_emitted += 1
                if fuzzy_emitted >= FUZZY_CAP:
                    break

        # 4. What step 1 matched before every longer name was known. A name
        #    that lies, at each of its occurrences, inside a longer name
        #    taken, or inside a misspelt name the fuzzy pass found, is part of
        #    that name: 鸣镝动怒 inside the old spelling 雷吉斯的鸣镝动怒 is
        #    not Patricidal Fury on its own, nor is 女海妖 the Siren inside
        #    尖瞟女海妖. Step 1 could not know: the longer name was not a key
        #    in the text, or was still to be found. One that also stands on
        #    its own in the text stays.
        results[:] = [r for r in results if not inside_names_taken(r["term"], taken + fuzzy_spans)]

        return _text_order(results, text)

    def get_slang_for_text(self, text: str) -> list[dict]:
        """Scan source text for community slang/jargon (lowercase-prose tolerant).

        Slang appears lowercase in prose (broken, on steroids) and is missed by
        the capitalized-phrase extractors. Mirrors the category lowercase scan in
        get_all_for_text but returns the slang record (intended CN + literal-forbidden)
        instead of a canonical term. Multi-word phrases (on steroids, sweet spot)
        match via re.escape on the whole phrase; trailing -s tolerated for plurals.
        """
        text_lower = text.lower()
        hits: list[dict] = []
        for key, rec in self._slang.items():
            if re.search(rf"\b{re.escape(key)}s?\b", text_lower):
                hits.append(rec)
        return hits


# Cached module-level instance for scripts that need repeated lookups.
_term_authority_cache: dict[str, TermAuthority] = {}


def get_term_authority(ref_dir: "Path | str | None" = None) -> TermAuthority:
    """Return a cached TermAuthority instance for the given references directory."""
    key = str(ref_dir) if ref_dir else "default"
    if key not in _term_authority_cache:
        _term_authority_cache[key] = TermAuthority(ref_dir)
    return _term_authority_cache[key]


# --- Card-name indices for the residue scanners / card-reference extractors ---
#
# TermAuthority above is the resolution/locking layer. The terminology checker's
# residue scanner (check_english_residue / load_chinese_card_names), the pipeline's
# card-reference extractor (build_card_lookup_table), and learn.py each used to
# parse card_names.md directly. Those readers need a CARDS-ONLY map — not the mixed
# term+keyword+card _entries of TermAuthority, which would false-positive on common
# words like 'leader'/'mage'. These helpers build that cards-only map from the new
# 4lang table + card_overrides.md, keeping the scanners' behavior identical while
# switching the data source. Shared _parse_card_overrides keeps this and
# TermAuthority._load_card_overrides from drifting apart.

_card_data_cache: dict[str, dict] = {}


def _parse_card_overrides(path: "Path | str") -> dict:
    """Parse card_overrides.md into {overrides, aliases, renamed}.

    Section-aware (walks ## headers) so the three table schemas do not collide.
      overrides: list[(en, cn)]   direct EN->CN (force-win)
      aliases:   list[(alias, maps_to_en)]
      renamed:   dict[wrong_cn -> correct_cn]
    """
    overrides: list[tuple[str, str]] = []
    aliases: list[tuple[str, str]] = []
    renamed: dict[str, str] = {}

    path = Path(path)
    if not path.exists():
        return {"overrides": overrides, "aliases": aliases, "renamed": renamed}
    text = path.read_text(encoding="utf-8")

    section: str | None = None
    for line in text.split("\n"):
        s = line.strip()
        if s.startswith("## "):
            low = s.lower()
            # "Overrides" must not match "Leader Aliases" — guard the word.
            if low.startswith("## override"):
                section = "overrides"
            elif "leader alias" in low or low.startswith("## alias"):
                section = "aliases"
            elif "renamed" in low or "corrected" in low:
                section = "renamed"
            else:
                section = None
            continue
        if section is None or not s.startswith("|") or "---" in s:
            continue
        parts = [p.strip() for p in s.split("|")]
        if parts and not parts[0]:
            parts = parts[1:]
        if parts and not parts[-1]:
            parts = parts[:-1]
        if len(parts) < 2:
            continue
        a, b = parts[0], parts[1]
        if section == "overrides":
            if a and b and a.lower() != "english":
                overrides.append((a, b))
        elif section == "aliases":
            if a and b and a.lower() != "alias":
                aliases.append((a, b))
        elif section == "renamed":
            if a and b and a != "Skill原版" and a.lower() != "wrong":
                renamed[a] = b
    return {"overrides": overrides, "aliases": aliases, "renamed": renamed}


def _load_card_data(ref_dir: "Path | str") -> dict:
    """Build + cache the cards-only name indices for a references directory.

    Returns {en_index, cn_index, corrections}:
      en_index:    en_lower -> (en, cn)   (EN-residue + card-reference extract)
      cn_index:    cn -> en              (CN-residue scanning)
      corrections: wrong_cn -> correct_cn (Renamed/Corrected section)
    Cards come from card_names_4lang.json; manual overrides (leader aliases,
    direct EN->CN) are applied on top with override-wins priority.
    """
    ref_dir = Path(ref_dir)
    key = str(ref_dir)
    if key in _card_data_cache:
        return _card_data_cache[key]

    en_index: dict[str, tuple[str, str]] = {}
    cn_index: dict[str, str] = {}

    path = ref_dir / "card_names_4lang.json"
    if path.exists():
        import json
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            data = {}
        for rec in data.values():
            en = (rec.get("en") or "").strip()
            cn = (rec.get("cn") or "").strip()
            if en and cn:
                en_index.setdefault(en.lower(), (en, cn))
                cn_index.setdefault(cn, en)

    parsed = _parse_card_overrides(ref_dir / "card_overrides.md")
    # Direct EN->CN overrides: force-win.
    for en, cn in parsed["overrides"]:
        en_index[en.lower()] = (en, cn)
        cn_index[cn] = en
    # Leader aliases: alias -> canonical's CN (canonical from the 4lang table).
    for alias, maps_to in parsed["aliases"]:
        canon = en_index.get(maps_to.lower())
        if canon:
            en_index[alias.lower()] = (alias, canon[1])
        else:
            en_index[alias.lower()] = (alias, maps_to)

    result = {
        "en_index": en_index,
        "cn_index": cn_index,
        "corrections": parsed["renamed"],
    }
    _card_data_cache[key] = result
    return result


def get_card_names_index(ref_dir: "Path | str | None" = None) -> dict[str, tuple[str, str]]:
    """Cards-only EN->CN index (en_lower -> (en, cn)) from card_names_4lang.json +
    card_overrides.md. Use for English-residue scanning and card-reference
    extraction. Contains ONLY card names (no terminology/keywords) so common
    words are not false-flagged as untranslated cards."""
    if ref_dir is None:
        ref_dir = Path(__file__).resolve().parent.parent / "references"
    return _load_card_data(ref_dir)["en_index"]


def get_card_names_cn_index(ref_dir: "Path | str | None" = None) -> dict[str, str]:
    """Cards-only CN->EN index (cn -> en): the mirror of get_card_names_index
    for scanning CN->EN translations for leftover Chinese card names."""
    if ref_dir is None:
        ref_dir = Path(__file__).resolve().parent.parent / "references"
    return _load_card_data(ref_dir)["cn_index"]


def get_card_name_corrections(ref_dir: "Path | str | None" = None) -> dict[str, str]:
    """CN wrong->correct corrections (wrong_cn -> correct_cn) from the
    Renamed/Corrected section of card_overrides.md."""
    if ref_dir is None:
        ref_dir = Path(__file__).resolve().parent.parent / "references"
    return _load_card_data(ref_dir)["corrections"]


# --- Look-alike card names ---
#
# One official card's English name held, as whole words, by a different
# official card's English name: Melitele (the unit 梅里泰莉) by Temple of
# Melitele: Congregation (the artifact 梅里泰莉神庙：众祷), Nekker by Golden
# Nekker, Ciri by False Ciri. They are different cards. A "Base: subtitle"
# form is not among them: that is one card's ambiguous name. The source names
# the short card and a translation writes the long one — the long Chinese name
# begins with the short one, 梅里泰莉神庙 with 梅里泰莉 — and no check of the
# names alone can tell.

_lookalike_cache: dict[str, dict[str, tuple[str, ...]]] = {}


def _whole_words(name: str) -> "re.Pattern[str]":
    """``name`` as one whole name, in any case: not glued to a letter or an
    apostrophe, so Crow is not held by Crowmother or by Crow's-eye."""
    return re.compile(r"(?<![A-Za-z'])" + re.escape(name) + r"(?![A-Za-z'])", re.IGNORECASE)


def _words_of(name: str) -> list[str]:
    """The words of a card name: apart as the table spells them, quotes as typed."""
    return [word for word in re.split(r"[\s\-\u2013\u2014]+", name.translate(_QUOTE_NORM)) if word]


def _spelt(words: list[str], strict_from: int | None = None, strict_to: int | None = None) -> "re.Pattern[str]":
    """``words`` as a text may write them: in any case, each with its regular
    plural and an optional possessive, apart as whitespace, a hyphen or a dash,
    and with any spacing after a colon (Letho:Kingslayer). The words from
    ``strict_from`` up to ``strict_to`` are taken as the table spells them, case
    included; nothing is when ``strict_from`` is None."""
    body = ""
    last = len(words) - 1
    for i, word in enumerate(words):
        colon = word.endswith(":")
        bare = word[:-1] if colon else word
        core = re.escape(bare)
        if bare[-1].isalpha():
            core = f"(?:{core}|{re.escape(_regular_plural(bare))})"
        piece = core + r"(?:'s?)?" + (r"\s*:\s*" if colon else "")
        if strict_from is None or not strict_from <= i < (strict_to or 0):
            piece = f"(?i:{piece})"
        body += piece
        if i < last and not colon:
            body += r"[\s\-\u2013\u2014]+"
    return re.compile(r"(?<![A-Za-z])" + body + r"(?![A-Za-z])")


def _mentioned(name: str) -> "re.Pattern[str]":
    """``name`` as a text may mention it, in any spelling (crow messenger,
    temples of Melitele). For reading a source: a card it mentions in a
    spelling the lock does not take is not unnamed."""
    return _spelt(_words_of(name))


def _card_written(name: str, short: str) -> "re.Pattern[str]":
    """``name``, a look-alike card of ``short``, as an English translation
    writes the card (Temple of Melitele, the temple of Melitele, Temples of
    Melitele): the words that are the shorter card's own — Melitele, Nekker —
    as the table spells them, case included; the other words as `_spelt` takes
    them.

    Those words are what a translation writes as a name, and the table's rule
    for a lowercase name holds on them: a phrase with them in lowercase is the
    ordinary phrase (offering to the sea, amphibious assault, siege towers),
    not the card. The term lock is satisfied by Melitele inside temple of
    Melitele, so this is what tells the two apart.

    A name with no word spelled as the shorter card's has nothing to be strict
    on, and every word is read as `_spelt` reads them. lookalike_cards holds
    the shorter name inside the longer one in any case, so such a name is one
    the table itself spells otherwise (Golden nekker for Nekker), or an
    ambiguous base whose versions hold the shorter card in their subtitles
    alone — base_unnamed needs every version to. No pair of the card table of
    2026-12-27 is either; the base of Melitele's two Temples holds Melitele.
    """
    words = _words_of(name)
    bare = [word[:-1] if word.endswith(":") else word for word in words]
    short_words = _words_of(short)
    at = next((i for i in range(len(bare) - len(short_words) + 1)
               if bare[i:i + len(short_words)] == short_words), None)
    if at is None:
        return _spelt(words)
    return _spelt(words, at, at + len(short_words))


def lookalike_cards(ref_dir: "Path | str | None" = None) -> dict[str, tuple[str, ...]]:
    """Official cards whose English name holds another official card's name as
    whole words, by that shorter card (both as the card table spells them):
    Melitele -> (Temple of Melitele: Congregation, Temple of Melitele:
    Pilgrimage). The longer names are sorted.

    Built from the cards-only index where it is first used, so it follows the
    card table: there is no file to keep in step with it.
    """
    key = str(ref_dir) if ref_dir else "default"
    if key in _lookalike_cache:
        return _lookalike_cache[key]
    index = get_card_names_index(ref_dir)
    names = sorted({en for en, _cn in index.values()}, key=str.lower)
    by_token: dict[str, set[str]] = {}
    for en in names:
        for token in set(re.findall(r"[a-z0-9']+", en.lower())):
            by_token.setdefault(token, set()).add(en)
    out: dict[str, tuple[str, ...]] = {}
    for short in names:
        tokens = set(re.findall(r"[a-z0-9']+", short.lower()))
        holders = set.intersection(*(by_token[t] for t in tokens)) if tokens else set()
        if len(holders) < 2:
            continue
        whole = _whole_words(short)
        longer = sorted(
            (en for en in holders
             if en != short and not en.lower().startswith(short.lower() + ":") and whole.search(en)),
            key=str.lower)
        if longer:
            out[short] = tuple(longer)
    _lookalike_cache[key] = out
    return out


# Look-alike cards the lock takes in lowercase too (melitele is so strong):
# the names that are the game's own. A card name written in lowercase English
# is the ordinary phrase, not the card (_name_pattern) — right for the other
# 29 look-alike cards, which are ordinary words or phrases (siege engines, a
# scout, congregation decks), and wrong for these: nothing else are they the
# names of. So are the cards and decks named with them (Masterful Sihil,
# Nekker Warrior, Melitele deck), which lookup_names takes in any case.
# The owner's ruling, 2026-12-27: 小写也要认. /usr/share/dict/words (web2) has
# no word of 18 of the 44; wyvern, infiltrator and kingslayer are English
# words all the same, and are left out. The test suite holds every name here
# to a look-alike card of the card table, so a name cannot outlive its card.
LOWERCASE_CARD_NAMES: frozenset[str] = frozenset({
    "ard feainn", "baccalà", "bear witcher", "cat witcher", "ciri",
    "dimun pirate", "fisstech", "foglet", "griffin witcher", "melitele",
    "melusine", "nekker", "sihil", "svalblod", "viper witcher",
})


_card_meta_cache: dict[Path, dict] = {}


def card_meta() -> dict:
    """references/card_meta.json: card (English, lowercased) -> its type and
    flags (see build_card_meta.py). Empty when the file is missing or cannot be
    read: the pack then builds without card types, as it always did."""
    path = Path(__file__).resolve().parent.parent / "references" / "card_meta.json"
    if path not in _card_meta_cache:
        try:
            _card_meta_cache[path] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        except (ValueError, OSError):
            _card_meta_cache[path] = {}
    return _card_meta_cache[path]


# How a card's type is said, (Chinese, English). Four are rows of
# keywords_map.md; a leader is the pack's own word for one.
_CARD_TYPE_WORDS = {
    "Unit": ("单位", "unit"),
    "Artifact": ("神器", "artifact"),
    "Special": ("特殊牌", "special"),
    "Stratagem": ("谋略", "stratagem"),
    "Leader": ("领袖", "leader"),
}


def card_type(english: str) -> str:
    """A card's type as card_meta.json names it (Unit, Artifact, ...), a
    leader's being Leader; "" for a card the table does not hold."""
    entry = card_meta().get(english.lower().strip())
    if not entry:
        return ""
    return "Leader" if entry.get("is_leader") else str(entry.get("type") or "")


def card_type_word(type_name: str, direction: str) -> str:
    """A card type in the target language of `direction`: 单位 for EN->CN,
    unit for CN->EN. "" for a type that has no word here (Ability)."""
    words = _CARD_TYPE_WORDS.get(type_name)
    return words[0 if direction == "encn" else 1] if words else ""


def cards_named_in_lock(lock: dict) -> dict[str, tuple[str, dict]]:
    """The cards a source names, by the lock built from it: English lowercased
    -> (the term as the source writes it, the lock's entry for the card). An
    ambiguous base counts for the base and for each of its versions.

    Cards only. A deck name that holds a card's name does not make the source
    name that card: GN deck is 黄金孽鬼像卡组, and Golden Nekker Movement holds
    Golden Nekker, but a translation that then writes 黄金孽鬼像 as a card of
    its own has named a card the source never did.
    """
    named: dict[str, tuple[str, dict]] = {}
    for term, info in ((lock or {}).get("terms", {}) or {}).items():
        canonical = str(info.get("canonical_en") or "").strip()
        status = info.get("status", "pending")
        if status == "ambiguous":
            ens = [canonical] + [str(v.get("en") or "").strip() for v in info.get("variants", [])]
        elif status in ("confirmed", "auto_locked") and info.get("type") == "card":
            ens = [canonical]
        else:
            continue
        for en in ens:
            if en:
                named.setdefault(en.lower(), (term, info))
    return named


def _non_card_names(ta: "TermAuthority") -> list[str]:
    """The English names of the tables that are not a card: deck names and
    competitive terms, aliases included, sorted."""
    return sorted({name for entry in ta._entries.values() if entry.get("type") != "card"
                   for name in (entry["canonical_en"], *entry.get("aliases", [])) if name})


def _not_in_source(others: tuple[str, ...], source_text: str | None) -> tuple[str, ...]:
    """The cards of ``others`` that the source does not mention in any spelling
    the lock does not take (see _mentioned_in_source). The lock takes a
    multi-word card only as the card table spells it, and a source may write
    the name in lowercase or by its abbreviation; the pack and the gate read
    the source for them, so that neither calls unnamed a card that is there."""
    if not source_text:
        return others
    source = source_text.translate(_QUOTE_NORM)
    return tuple(en for en in others if not _mentioned_in_source(en, source))


def _covered_by_deck_names(lock: dict, cards: dict[str, tuple[str, str]]) -> set[str]:
    """Look-alike cards that a deck name or a term of the lock holds, English
    lowercased: Golden Nekker by GN deck (黄金孽鬼像卡组) and by Golden Nekker
    Movement — also where that is one of the English names a Chinese deck
    name takes (孽鬼跳松: GN Movement, Golden Nekker Movement). The pack
    leaves them out: the lock has the translator write that name, card and
    all. The card's name has to stand as whole words in the term, not glued
    to other letters."""
    terms: list[tuple[str, str]] = []
    for info in ((lock or {}).get("terms", {}) or {}).values():
        if info.get("status") not in ("confirmed", "auto_locked", "ambiguous") or info.get("type") == "card":
            continue
        names = [str(info.get("canonical_en") or "")] + [str(v.get("en") or "") for v in info.get("variants", [])]
        terms += [(en, str(info.get("cn") or "")) for en in names if en]
    if not terms:
        return set()
    covered: set[str] = set()
    for longer in lookalike_cards().values():
        for en in longer:
            cn = cards[en.lower()][1]
            whole = _whole_words(en)
            if any(cn != deck_cn and cn in deck_cn or whole.search(deck_en) for deck_en, deck_cn in terms):
                covered.add(en.lower())
    return covered


def _names_its_card(term: str, info: dict, ta: "TermAuthority") -> bool:
    """True where a lock's term is the source writing the card's own name: as
    the card table spells it, in its regular plural or possessive, or by an
    alias, an abbreviation or a Chinese name the tables correct.

    False where the lock guessed: a misspelt name (Melitel for Melitele), or a
    word of a name no table holds (Crown, of the author's Crown Clan Adept,
    which is one letter from the card Crow). The gate may not tell a
    translation "the source says Crow" on a guess.
    """
    key = term.strip().lower().translate(_QUOTE_NORM)
    canonical = str(info.get("canonical_en") or "").strip().lower().translate(_QUOTE_NORM)
    if info.get("status") == "ambiguous" or not canonical:
        return True
    if key in [part.strip().lower() for part in str(info.get("cn") or "").split("/") if part.strip()]:
        return True  # a CN->EN lock: the term is the Chinese the source wrote
    bare = re.sub(r"['’]s\Z", "", key)
    head, _, last = canonical.rpartition(" ")
    if bare in (canonical, f"{head} {_regular_plural(last)}".strip()):
        return True
    known = [str(a).strip().lower() for a in [*info.get("aliases", []), *info.get("abbrevs", [])]]
    return bare in known or key in ta._cn_corrections


def _card_forms(english: str, ta: "TermAuthority") -> list[str]:
    """The names that mean the card `english` in a lock, lowercased: its own;
    the base it is a version of (Temple of Melitele for Temple of Melitele:
    Congregation); and, for a base, its versions."""
    lower = english.lower()
    forms = [lower]
    base = lower.partition(":")[0].strip()
    if ":" in lower and base in ta._ambiguous:
        forms.append(base)
    if lower in ta._ambiguous:
        forms += [str(v.get("en") or "").lower() for v in ta._ambiguous[lower]]
    return forms


_HAN = re.compile(r"[一-鿿]")


def _beside_chinese(text: str, start: int, end: int) -> bool:
    """A Han character next to ``text[start:end]``, a run of whitespace aside:
    the space set between the two scripts does not part them (GN 卡组 is
    GN卡组). Punctuation does, on both sides alike (GN，孽鬼也强 is the card;
    孽鬼和 GN，都很强 is not). A zero-width space is no whitespace here."""
    left, right = text[:start].rstrip(), text[end:].lstrip()
    return bool(left and _HAN.match(left[-1]) or right and _HAN.match(right[0]))


def _mentioned_in_source(english: str, source: str) -> bool:
    """Whether ``source`` (quotes normalized) writes the card ``english`` in a
    spelling the lock does not take: its name in lowercase (crow messenger —
    the lock takes a multi-word name only as the table spells it); or its
    abbreviation (GN for Golden Nekker) where that stands as a word of its
    own outside a deck name: gn is still strong names the card, gn deck is
    the deck. Written inside Chinese — a Han character beside it, a run of
    whitespace aside — it does not count: whether what follows names a deck
    (GN卡组, GN 卡组) or not (GN很强) is in no table. Punctuation after it
    parts them (GN，孽鬼也强): there it stands as a word of its own."""
    if _mentioned(english).search(source):
        return True
    ta = get_term_authority()
    abbrevs = [_mentioned(str(a).strip()) for a in (ta.resolve(english) or {}).get("abbrevs", [])
               if str(a).strip()]
    decks = [_mentioned(name) for name in _non_card_names(ta) if any(a.search(name) for a in abbrevs)]
    taken = [(x.start(), x.end()) for deck in decks for x in deck.finditer(source)]
    for abbrev in abbrevs:
        for m in abbrev.finditer(source):
            if any(p <= m.start() and m.end() <= q for p, q in taken):
                continue
            if not _beside_chinese(source, m.start(), m.end()):
                return True
    return False


def _unnamed(index: dict, short: str, named: dict, ta: "TermAuthority") -> tuple[str, ...]:
    """The look-alike cards of ``short`` that nothing in ``named`` (the cards
    of a lock, see cards_named_in_lock) names: a card, its base, its versions."""
    return tuple(en for en in index[short]
                 if not any(form in named for form in _card_forms(en, ta)))


_ADDRESS = re.compile(r"(?:[a-z][a-z0-9+.-]*://|www\.)\S+|[a-z0-9-]+(?:\.[a-z0-9-]+)+/\S*", re.IGNORECASE)


def _on_its_own(text: str, start: int, end: int, addresses: list[tuple[int, int]]) -> bool:
    """Whether the name at ``text[start:end]`` stands as a word of its own: not
    part of an address (…/melitele-guide), a handle (u/melitele), a tag
    (#nekker) or an identifier (melitele_fan, sihil2026, melitele.example.com).
    A translation copies those as they are, which is not the translator
    naming the card. Nekker/Melitele is two names: a slash after a word is a
    separator, after a handle's u or r it is the handle's, in capitals too.
    An underscore before the name glues it only with a letter, a digit, a
    tag's # or a mention's @ beyond; after the name, with a letter or a
    digit. _Nekker_ and __Melitele__ are Markdown emphasis, and the name is a
    word of its own; #_Nekker_ is a tag.
    """
    if any(p <= start and end <= q for p, q in addresses):
        return False
    before, after = text[start - 1:start], text[end:end + 2]
    handle = (before == "/" and text[start - 2:start - 1].lower() in ("u", "r")
              and not text[start - 3:start - 2].isalnum())
    glued = (handle or before in ("#", "@") or before.isdigit()
             or (before == "_" and (text[start - 2:start - 1].isalnum() or text[start - 2:start - 1] in ("#", "@")))
             or after[:1] in ("#", "@") or after[:1].isdigit()
             or (after[:1] == "_" and after[1:2].isalnum())
             or (after[:1] == "." and after[1:2].isalnum()))
    return not glued


def _without_glued_names(text: str) -> str:
    """``text`` (quotes normalized) with every look-alike card name of the
    game's own blanked where it is glued into an address, a handle, a tag or
    an identifier (_on_its_own): u/melitele_fan, #Nekker, sihil2026. The text
    keeps its length, so positions hold. A translation copies those as they
    are, which is not the translator naming the card; read afterwards, the
    text names a card only where its name stands as a word of its own — for
    every scan of the lock and for _drop_subsumed alike, which folds a glued
    name into a word like any other."""
    addresses = [(m.start(), m.end()) for m in _ADDRESS.finditer(text)]
    for short in sorted(lookalike_cards(), key=str.lower):
        if short.lower() not in LOWERCASE_CARD_NAMES:
            continue
        for m in _mentioned(short).finditer(text):
            if not _on_its_own(text, m.start(), m.end(), addresses):
                text = text[:m.start()] + " " * (m.end() - m.start()) + text[m.end():]
    return text


def _named_in_source(source: str, named: set[str]) -> list[tuple[str, str]]:
    """The look-alike cards ``source`` (quotes normalized, glued names
    blanked by _without_glued_names) writes in a spelling the lock does not
    take — lowercase, a plural, a possessive (melitele is so strong) — and
    ``named`` does not hold (the cards found so far, lowercased): (the name
    as the source writes it at its first mention, the card as the table
    spells it).

    Only a name that is the game's own counts (LOWERCASE_CARD_NAMES). A name
    that sits inside a longer name of the source — golden nekker, melitele
    deck — is dropped again by _drop_subsumed with every other name that does.
    """
    found: list[tuple[str, str]] = []
    for short in sorted(lookalike_cards(), key=str.lower):
        if short.lower() in LOWERCASE_CARD_NAMES and short.lower() not in named:
            m = _mentioned(short).search(source)
            if m:
                found.append((m.group(0), short))
    return found


def unnamed_lookalikes(lock: dict) -> list[dict]:
    """For every card a source names whose English name other official cards
    hold: those of them the source does not name. One row per named card, in
    the lock's order: {english, chinese, others}, the last a tuple of English
    names.

    A card is unnamed only when nothing of it is in the lock, which is when a
    translation has no business writing it. The named card itself has to be
    one the source writes by name: a card the lock only guessed at (see
    _names_its_card) is no ground to say the source names it.
    """
    named = cards_named_in_lock(lock)
    if not named:
        return []
    index = lookalike_cards()
    ta = get_term_authority()
    rows: list[dict] = []
    for lower, (term, info) in named.items():
        short = next((en for en in index if en.lower() == lower), None)
        if short is None or not _names_its_card(term, info, ta):
            continue
        others = _unnamed(index, short, named, ta)
        if others:
            cn = str(info.get("cn") or "").split("/")[0].strip() or ta._ambiguous_cn.get(lower, "")
            rows.append({"english": short, "chinese": cn, "others": others})
    return rows


def lookalike_hints(lock: dict, source_text: str | None = None) -> list[dict]:
    """What the pack lists of a source's look-alike cards, one row per named
    card: {english, chinese, type, others}, an entry of `others` being
    {english, chinese, type}. Where the source names none of the versions of
    an ambiguous base, they are one entry under the base's English name, with
    every version's Chinese (Temple of Melitele, 梅里泰莉神庙：众祷 /
    梅里泰莉神庙：朝圣); `type` is a card_type() name.

    ``source_text`` is the source, when the caller has it. Two kinds of card
    are left out of `others`: one the source mentions in a spelling the lock
    does not take (_not_in_source), and one a deck name of the lock holds
    (_covered_by_deck_names) — the lock has the translator write that name.
    """
    ta = get_term_authority()
    index = get_card_names_index()
    covered = _covered_by_deck_names(lock, index)
    rows: list[dict] = []
    for row in unnamed_lookalikes(lock):
        others_en = [en for en in _not_in_source(row["others"], source_text) if en.lower() not in covered]
        if not others_en:
            continue
        unnamed = {en.lower() for en in others_en}
        others: list[dict] = []
        shown_bases: set[str] = set()
        for en in others_en:
            cn = index[en.lower()][1]
            kind = card_type(en)
            base = en.lower().partition(":")[0].strip()
            if ":" in en and base in ta._ambiguous:
                versions = [v["en"] for v in ta._ambiguous[base]]
                if {v.lower() for v in versions} <= unnamed:
                    if base not in shown_bases:
                        shown_bases.add(base)
                        others.append({
                            "english": ta._ambiguous_display[base],
                            "chinese": " / ".join(index[v.lower()][1] for v in versions),
                            "type": kind,
                        })
                    continue
            others.append({"english": en, "chinese": cn, "type": kind})
        rows.append({"english": row["english"], "chinese": row["chinese"],
                     "type": card_type(row["english"]), "others": others})
    return rows


def _first_outside(text: str, pattern: "re.Pattern[str]", longer: list["re.Pattern[str]"]) -> "re.Match[str] | None":
    """The first match of ``pattern`` in ``text`` that no match of a pattern
    of ``longer`` covers: a card's name that is not part of a longer name."""
    covers = [(m.start(), m.end()) for long_pattern in longer for m in long_pattern.finditer(text)]
    for m in pattern.finditer(text):
        if not any(p <= m.start() and m.end() <= q for p, q in covers):
            return m
    return None


def wrong_lookalike_cards(text: str, lock: dict | None, direction: str,
                          source_text: str | None = None) -> list[dict]:
    """Look-alike cards the translation names that the source never names.

    The source says Melitele and the translation writes 梅里泰莉神庙, or the
    other way round 「梅里泰莉」 and Temple of Melitele: a different card. What
    the source names is never reported: a card in its lock in any form the
    lock knows (see unnamed_lookalikes), and — where ``source_text`` is given
    — a card it mentions in a spelling the lock does not take, lowercase
    (crow messenger) or by a lowercase abbreviation (gn). So this reads the
    lock and the source, not the lock alone. The shorter card is in the lock
    however the source writes it: a look-alike card whose name is the game's
    own is locked from a lowercase mention too (melitele is so strong).
    ``text`` is the translation in its target language; for EN->CN
    without the official ability sentences it quotes word for word, which
    name cards. A name the translation shows only inside a longer known name
    is not it naming the card: 黄金孽鬼像 in the deck name 黄金孽鬼像卡组,
    Golden Nekker in Golden Nekker Movement. The term lock judges those.

    An ambiguous base written alone (梅里泰莉神庙) is reported only where the
    source names none of that base's versions. Where it names one, the text
    has a version to pick, and the ambiguous-name check says so.

    EN->CN reads the Chinese as it is. CN->EN reads the English as a
    translation writes a name (`_card_written`): the words that are the
    shorter card's own as the table spells them, the other words in any case,
    each with its regular plural and a possessive, any spacing after a colon.
    A phrase with the shorter card's words in lowercase (offering to the sea,
    siege towers, temple of melitele) is the ordinary phrase, not the card;
    nor is the name in capitals (TEMPLE OF MELITELE).

    Each hit: term (the card the source names, English), expected_cn (its
    Chinese, the base's Chinese for an ambiguous base), type and written_type
    (card_type() names), written (what the translation shows), written_en and
    written_cn (the card that is), and base_cn (the ambiguous base a Chinese
    text wrote alone, 梅里泰莉神庙; "" when it did not) — the cue for the
    ambiguous-name check to leave that base to this one.
    """
    validate_direction(direction)
    if not lock:
        return []
    index = get_card_names_index()
    ta = get_term_authority()
    text = text.translate(_QUOTE_NORM)
    known_cn = [cn for cn in ta.cn_entries if "/" not in cn]
    deck_names = _non_card_names(ta)
    hits: list[dict] = []
    for row in unnamed_lookalikes(lock):
        others = _not_in_source(row["others"], source_text)
        if not others:
            continue
        shown: set[str] = set()
        done_bases: set[str] = set()
        for other in others:
            base_lower = other.lower().partition(":")[0].strip()
            versions = ta._ambiguous.get(base_lower, []) if ":" in other else []
            if versions and base_lower in done_bases:
                continue
            done_bases.add(base_lower)
            # A card, or the versions of an ambiguous base the source does not
            # name, taken together.
            group = ([other] if not versions else
                     [en for en in others if en.lower().partition(":")[0].strip() == base_lower])
            base_en = ta._ambiguous_display[base_lower] if versions else ""
            base_cn = ta._ambiguous_cn.get(base_lower, "") if versions else ""
            found: list[tuple[str, str, str, bool, str]] = []
            for en in group:
                cn = index[en.lower()][1]
                if direction == "encn":
                    if stands_alone(text, cn, known_cn):
                        found.append((cn, en, cn, False, card_type(en)))
                else:
                    # The longer names that may hold this one: other cards
                    # (lookalike_cards lists them by the shorter name) and the
                    # deck names and terms of the tables.
                    whole = _whole_words(en)
                    longer = [_mentioned(name) for name in
                              (*lookalike_cards().get(en, ()), *(n for n in deck_names if whole.search(n)))]
                    full = _first_outside(text, _card_written(en, row["english"]), longer)
                    if full:
                        found.append((full.group(0), en, cn, False, card_type(en)))
            # The base written alone is a card the source does not name only
            # where the source names none of its versions.
            base_unnamed = bool(versions) and {v["en"].lower() for v in versions} <= {en.lower() for en in others}
            if not found and base_unnamed:
                # The base has a type through its versions.
                base_type = card_type(versions[0]["en"])
                if direction == "encn":
                    if base_cn and stands_alone(text, base_cn, known_cn):
                        found.append((base_cn, base_en, base_cn, True, base_type))
                else:
                    longer = [_mentioned(v["en"]) for v in versions]
                    base = _first_outside(text, _card_written(base_en, row["english"]), longer)
                    if base:
                        found.append((base.group(0), base_en, base_cn, True, base_type))
            for written, card_en, card_cn, base_written, card_type_name in found:
                if written not in shown:
                    shown.add(written)
                    hits.append({"term": row["english"], "expected_cn": row["chinese"],
                                 "type": card_type(row["english"]),
                                 "written": written, "written_en": card_en,
                                 "written_cn": card_cn, "written_type": card_type_name,
                                 "base_cn": base_cn if base_written else ""})
    return hits
