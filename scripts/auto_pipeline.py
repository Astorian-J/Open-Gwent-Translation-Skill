#!/usr/bin/env python3
"""
Gwent Translation Auto-Pipeline: pre-translation preprocessing (`pre`).

The full translation workflow is driven by translate.py (prepare/finish);
`pre` is the building block `prepare` runs. It prints a JSON envelope and
nothing else: there is no human-readable mode and no --json flag.

Usage:
    python3 auto_pipeline.py pre source.md --direction encn

--direction (encn | cnen) is the task's translation direction and is required:
`pre` needs it to extract the source's terms from the right language. It is
never inferred from the text.
"""

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _shared import (DIRECTIONS, json_output, lookalike_hints, run_utf8, terms_summary,
                     TermAuthority)


# Cap on how many official card effects the pre-translation report injects.
# The full set lives in references/effect_text.json for on-demand lookup;
# capping bounds agent context for card-heavy articles.
OFFICIAL_EFFECTS_CAP = 20

# Cap on how many slang hints the pre-translation report injects. Slang density
# is low in practice, but capping bounds agent context and keeps the hint list
# focused on this article's actual slang.
SLANG_HINTS_CAP = 15


def get_script_dir() -> Path:
    return Path(__file__).parent


def build_card_lookup_table(source_path: Path) -> list[tuple[str, str]]:
    """Build a quick reference table of card names found in the source text.

    Returns: list of (english_name, chinese_name) tuples.
    """
    from _shared import (
        extract_capitalized_phrases,
        extract_card_names,
        extract_card_names_no_colon,
        extract_terms_from_markdown,
        get_card_names_index,
    )

    source_text = source_path.read_text(encoding="utf-8")

    # Extract candidate card names from source
    candidates = set()
    for name in extract_card_names(source_text):
        candidates.add(name.strip())
    for name in extract_card_names_no_colon(source_text, max_words=5, min_length=4):
        candidates.add(name.strip())
    for name in extract_terms_from_markdown(source_text):
        candidates.add(name.strip())
    for name in extract_capitalized_phrases(source_text, max_words=3, min_length=4):
        candidates.add(name.strip())

    # Load card names (cards-only, from the 4lang table + card_overrides.md).
    card_map = get_card_names_index()

    # Match candidates against card database
    results = []
    seen = set()
    unresolved: list[str] = []
    for cand in sorted(candidates):
        key = cand.lower()
        if key in card_map:
            en, cn = card_map[key]
            if en.lower() not in seen:
                seen.add(en.lower())
                results.append((en, cn))
            continue
        # Partial match: collect ALL cards that contain or are contained by this candidate.
        # This surfaces ambiguous base names (e.g. "Geralt" matches all 6 variants).
        partial_hits = [
            (db_en, db_cn)
            for db_key, (db_en, db_cn) in card_map.items()
            if key in db_key or db_key in key
        ]
        if partial_hits:
            for db_en, db_cn in partial_hits:
                if db_en.lower() not in seen:
                    seen.add(db_en.lower())
                    results.append((db_en, db_cn))
        else:
            unresolved.append(cand)

    # Aggressive variant matching (reverse-containment + edit distance) for
    # variants the candidate/partial matchers miss (Double-Bladed Dagur, Froth,
    # Schirru). Delegates to TermAuthority so card_references stays in sync with
    # the lock produced by context_lock (get_all_for_text).
    from _shared import get_term_authority
    ta = get_term_authority()
    for canon_en, _variant in ta._aggressive_card_matches(source_text, unresolved):
        rec = card_map.get(canon_en.lower())
        if rec and rec[0].lower() not in seen:
            seen.add(rec[0].lower())
            results.append(rec)

    return results


def read_lock(lock_file: Path) -> dict:
    """The lock context_lock.py built; {} when it is missing or cannot be parsed."""
    try:
        return json.loads(lock_file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def build_term_authority_report(lock: dict) -> dict:
    """Build the mandatory term authority report from a context lock.

    The lock comes from context_lock.py build and holds terms with status:
    auto_locked, ambiguous, or pending. An empty lock gives the empty report.
    """
    default = {
        "locked_count": 0,
        "ambiguous_count": 0,
        "pending_count": 0,
        "locked_terms": [],
        "ambiguous_terms": [],
        "pending_terms": [],
    }
    if not lock:
        return default

    locked_terms: list[dict] = []
    ambiguous_terms: list[dict] = []
    pending_terms: list[dict] = []

    for term, info in lock.get("terms", {}).items():
        status = info.get("status", "pending")
        if status == "auto_locked":
            canonical = info.get("canonical_en", term)
            entry = {
                "canonical_en": canonical,
                "chinese": info.get("cn", ""),
            }
            # extracted 仅当与 canonical_en 不同时保留(缩写/别名展开，agent
            # 需知道源文形式对应)；相同时冗余，省 token。砍 type/source_ref
            # (agent 翻译不需要)；空 aliases/abbrevs 不输出。
            # 注意：校验脚本(term_enforcer 等)走 TermAuthority 对象+lock 文件，
            # 不读这里的 JSON 字段，所以精简不影响翻译校验准确性。
            if term != canonical:
                entry["extracted"] = term
            aliases = info.get("aliases", [])
            if aliases:
                entry["aliases"] = aliases
            abbrevs = info.get("abbrevs", [])
            if abbrevs:
                entry["abbrevs"] = abbrevs
            locked_terms.append(entry)
        elif status == "ambiguous":
            ambiguous_terms.append({
                "extracted": term,
                "canonical_en": info.get("canonical_en", term),
                "type": info.get("type", ""),
                "source_ref": info.get("source_ref", ""),
                "variants": info.get("variants", []),
            })
        else:
            pending_terms.append({"extracted": term, "status": status})

    return {
        "locked_count": len(locked_terms),
        "ambiguous_count": len(ambiguous_terms),
        "pending_count": len(pending_terms),
        "locked_terms": locked_terms,
        "ambiguous_terms": ambiguous_terms,
        "pending_terms": pending_terms,
    }


def run_script(name: str, args: list[str]) -> tuple[bool, str]:
    """Run a sibling script; return (succeeded, combined output)."""
    script = get_script_dir() / name
    if not script.exists():
        return False, f"Script not found: {script}"
    try:
        result = run_utf8([sys.executable, str(script), *args], timeout=120)
    except subprocess.TimeoutExpired as e:
        output = e.stdout or ""
        if e.stderr:
            output += "\n[stderr] " + e.stderr
        return False, output + "\n[timeout] Script exceeded 120s and was terminated."

    output = result.stdout
    if result.stderr:
        output += "\n[stderr] " + result.stderr
    return result.returncode == 0, output


def pre_translation(source_path: Path, direction: str, verbose_terms: bool = False) -> tuple[dict, bool]:
    """Run all preprocessing steps. Returns the report and overall success."""
    all_ok = True
    # 清理上次 pre 遗留的陈旧临时文件（>1 小时），避免 /tmp 长期累积。不能清理本次/
    # 并发刚创建的：lock 路径会返回给调用方，供后续 completeness_guard
    # --lock 跨进程复用（故不能用 TemporaryDirectory 包本函数）。
    _now = time.time()
    for _pat in ("gwent_lock_*.json",):
        for _stale in Path(tempfile.gettempdir()).glob(_pat):
            try:
                if _now - _stale.stat().st_mtime > 3600:
                    _stale.unlink()
            except OSError:
                pass
    # delete=False：文件要留给后续跨进程复用，这里只关闭句柄，不删文件。
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", prefix="gwent_lock_", delete=False
    ) as _tmp:
        lock_file = Path(_tmp.name)

    # Step 1: Context lock — extracted for the task's direction.
    ok, out = run_script(
        "context_lock.py",
        ["build", str(source_path), "--direction", direction, "--output", str(lock_file)],
    )
    lock_built = ok
    if not ok:
        all_ok = False
        # Diagnostic, not report data — stderr keeps stdout pure JSON.
        print(f"[WARN] context lock build failed: {out.strip()[-500:]}", file=sys.stderr)

    # Step 2: Build term authority report from the lock
    lock = read_lock(lock_file)
    term_authority = build_term_authority_report(lock)

    # Step 3: Build card name quick reference table
    quick_ref = build_card_lookup_table(source_path)

    # Step 4: Official effect text for cards in the source — inject so the agent
    # copies the official CN ability verbatim when quoting effects. Long
    # sentences can't be locked by term_enforcer, so this is the enforcement
    # lever for effect text. See references/effect_text.json.
    authority = TermAuthority()
    official_effects = []
    for en, _cn in quick_ref:
        rec = authority.get_official_ability(en)
        if rec and rec.get("cn_ability"):
            official_effects.append({
                "english": en,
                "chinese": rec.get("cn_name", ""),
                "official_ability": rec["cn_ability"],
            })

    # Step 5: Slang/jargon hints for terms found in the source — inject the
    # intended CN register so the agent translates community tone (加强版 for
    # "on steroids") instead of literal gibberish (类固醇). Prevention layer;
    # check_translation warns if a detected slang is translated literally.
    source_text = source_path.read_text(encoding="utf-8")
    slang_hits = authority.get_slang_for_text(source_text)

    # Step 6: Look-alike cards — a card of the source whose English name other
    # official cards hold (Melitele by Temple of Melitele), and those of them
    # the source does not name, each with its type. The lock row says Melitele
    # is 梅里泰莉 and nothing more; the unit was taken for the artifact
    # 梅里泰莉神庙 (user's report, 2026-12-27). The source is handed in beside
    # its lock: a card the source mentions in lowercase is not called unnamed.
    lookalikes = lookalike_hints(lock, source_path.read_text(encoding="utf-8"))

    card_refs = [{"english": en, "chinese": cn} for en, cn in quick_ref]
    ta_report = term_authority
    # By default emit COUNTS + a top-N sample of the big lists so a card-heavy
    # article cannot flood agent context; --verbose-terms returns the full
    # lists. Counts (card_references_found / *_count) stay complete.
    if not verbose_terms:
        card_refs = terms_summary(card_refs, False)
        ta_report = {
            **term_authority,
            "locked_terms": terms_summary(term_authority["locked_terms"], False),
            "ambiguous_terms": terms_summary(term_authority["ambiguous_terms"], False),
            "pending_terms": terms_summary(term_authority["pending_terms"], False),
        }
    data = {
        "command": "pre",
        "source": str(source_path),
        "direction": direction,
        "lock_built": lock_built,
        "lock_path": str(lock_file),
        "card_references_found": len(quick_ref),
        "card_references": card_refs,
        "official_effects": official_effects[:OFFICIAL_EFFECTS_CAP],
        "official_effects_total": len(official_effects),
        "slang_hints": slang_hits[:SLANG_HINTS_CAP],
        "slang_hints_total": len(slang_hits),
        "lookalikes": lookalikes,
        "term_authority": ta_report,
    }
    return data, all_ok


def main():
    parser = argparse.ArgumentParser(description="Gwent Translation Auto-Pipeline")
    subparsers = parser.add_subparsers(dest="command", required=True)

    pre = subparsers.add_parser("pre", help="Pre-translation preprocessing (prints a JSON envelope)")
    pre.add_argument("source", help="Source file to translate")
    pre.add_argument("--direction", choices=DIRECTIONS, required=True,
                     help="Translation direction (EN->CN or CN->EN): selects how the source's terms are extracted")
    pre.add_argument("--verbose-terms", action="store_true", help="Emit full term lists (default: counts + top 5)")

    args = parser.parse_args()

    source_path = Path(args.source)
    if not source_path.exists():
        json_output(None, errors=[f"Source file not found: {args.source}"], exit_code=1)

    report, ok = pre_translation(source_path, args.direction, verbose_terms=args.verbose_terms)
    json_output(report, exit_code=0 if ok else 1)


if __name__ == "__main__":
    main()
