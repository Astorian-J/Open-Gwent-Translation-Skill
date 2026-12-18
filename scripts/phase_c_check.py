#!/usr/bin/env python3
"""
Phase C Self-Check Runner.

Loads the structured Phase C checklist from references/phase_c_checklist.md
and runs the machine-checkable rules against a translated file.

Usage:
    python phase_c_check.py <translated_file> --direction encn|cnen

Exit code:
    0 = all automated checks passed (manual checks may still need review)
    1 = one or more automated checks failed
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _shared import DIRECTIONS, json_output, parse_markdown_table, parse_ta_envelope, run_utf8
from check_translation import (
    _style_surface,
    check_chinese_residue,
    check_english_residue,
    load_chinese_card_names,
)


def load_rules(ref_dir: Path) -> list[dict[str, str]]:
    """Load Phase C rules from references/phase_c_checklist.md."""
    checklist = ref_dir / "phase_c_checklist.md"
    if not checklist.exists():
        raise FileNotFoundError(f"Phase C checklist not found: {checklist}")

    text = checklist.read_text(encoding="utf-8")
    rows = parse_markdown_table(text, min_columns=5)

    rules = []
    for row in rows:
        rid = row.get("id", "").strip()
        check_type = row.get("check_type", "").strip().lower()
        pattern = row.get("pattern", "").strip()
        issue_message = row.get("issue_message", "").strip()
        description = row.get("description", "").strip()

        if not rid or not check_type:
            continue

        # Unescape pipes inside backtick-wrapped regex patterns.
        if pattern.startswith("`") and pattern.endswith("`"):
            pattern = pattern[1:-1]
        pattern = pattern.replace("\\|", "|")

        rules.append({
            "id": rid,
            "description": description,
            "check_type": check_type,
            "pattern": pattern,
            "issue_message": issue_message,
        })

    return rules


def check_regex_forbidden(text: str, pattern: str) -> list[str]:
    """Return issues for each match of a forbidden regex pattern."""
    issues = []
    try:
        compiled = re.compile(pattern)
    except re.error as e:
        return [f"[checker error] invalid regex '{pattern}': {e}"]

    for match in compiled.finditer(text):
        matched = match.group(0)
        issues.append(matched)
    return issues


def check_regex_required(text: str, pattern: str) -> bool:
    """Return True if required pattern is found."""
    try:
        return bool(re.search(pattern, text))
    except re.error as e:
        print(f"[checker error] invalid regex '{pattern}': {e}", file=sys.stderr)
        return False


def check_ambiguous_names(
    text: str,
    ref_dir: Path,
    source_path: Path | None = None,
    lock_path: Path | None = None,
    *,
    direction: str,
) -> list[str]:
    """Delegate ambiguous-name detection to check_translation.py.

    If lock_path is provided, reuse a pre-built lock; elif source_path is
    provided, build from source. Locked terms exempt ambiguous bases that
    appear inside locked deck/card names. direction is the task's own and is
    forwarded verbatim — the check must run for the task's direction, whatever
    the mix of languages in the text.
    """
    from check_translation import (
        check_translation,
        load_locked_phrases_from_lock,
        load_locked_phrases_from_source,
    )
    if lock_path:
        locked_phrases = load_locked_phrases_from_lock(lock_path)
    elif source_path:
        locked_phrases = load_locked_phrases_from_source(source_path, direction)
    else:
        locked_phrases = set()
    all_issues, _warnings = check_translation(text, locked_phrases, direction=direction)
    return [issue for issue in all_issues if "ambiguous name:" in issue]


def check_context_lock_terms(
    translated_path: Path,
    source_path: Path | None = None,
    lock_path: Path | None = None,
    *,
    direction: str,
) -> list[str]:
    """Delegate context-lock term enforcement to term_enforcer.py.

    Reuse a pre-built lock via lock_path (--lock); otherwise build from
    source_path (--source). If neither is provided, the check is skipped.
    direction is forwarded to term_enforcer so its lock and its enforcement
    match the task.
    """
    if source_path is None and lock_path is None:
        return []

    script = Path(__file__).parent / "term_enforcer.py"
    if not script.exists():
        # Fail-closed, same semantics as the crash guard below: a missing
        # sibling checker must NOT read as "no violations".
        return ["[checker error] scripts/term_enforcer.py missing — term authority check cannot run"]

    if lock_path:
        flag, ref = "--lock", str(lock_path)
    else:
        flag, ref = "--source", str(source_path)
    result = run_utf8(
        [sys.executable, str(script), str(translated_path), flag, ref,
         "--direction", direction, "--json"],
        timeout=60,
    )
    # No early-return on returncode==0: the envelope can still carry degraded
    # warnings (a rc-0 degraded run would silently read as "no violations").

    try:
        parsed = json.loads(result.stdout)
    except (json.JSONDecodeError, ValueError):
        parsed = None
    # Single-point envelope interpretation (fail-closed rules live there:
    # value-not-key data check, degraded warnings count as violations).
    _ok, _count, violations, err = parse_ta_envelope(parsed)
    if err is not None:
        detail = err
        if not (isinstance(parsed, dict) and parsed.get("errors")):
            detail = (result.stderr or "").strip()[-200:] or err
        return [f"[checker error] term_enforcer crashed (exit {result.returncode}): {detail}"]

    issues: list[str] = []
    for v in violations:
        if v.get("term") == "[checker warning]":
            issues.append(f"[checker warning] term_enforcer degraded: {v.get('offending_quote', '')}")
        else:
            msg = f"{v['issue_type']}: 「{v['term']}」expected 「{v['expected_cn']}」"
            if v.get("found_in_translation"):
                msg += f", found 「{v['found_in_translation']}」"
            issues.append(msg)
    return issues


def run_phase_c_check(
    text: str,
    direction: str,
    ref_dir: Path,
    translated_path: Path | None = None,
    source_path: Path | None = None,
    lock_path: Path | None = None,
    skip_ta: bool = False,
) -> tuple[list[str], list[str]]:
    """Run Phase C rules against text.

    Args:
        text: Translated text content.
        direction: "encn" or "cnen".
        ref_dir: References directory.
        translated_path: Path to translated file (needed for term_enforcer).
        source_path: Path to source file (term_enforcer; also decides which
            preserved spans the forbidden-pattern rules leave alone).

    Returns:
        (automated_issues, manual_warnings)
    """
    rules = load_rules(ref_dir)
    automated_issues: list[str] = []
    manual_warnings: list[str] = []

    # The forbidden-pattern rules read the text the way the bracket and colon
    # rules of check_translation do (see _style_surface there): without any
    # link target, and without the preserved spans (code, links, addresses)
    # the source contains. A span the translator wrote is judged like any
    # other text; without a source every preserved span is left out.
    source_text = None
    if source_path and source_path.exists():
        source_text = source_path.read_text(encoding="utf-8")
    surface = _style_surface(text, source_text)
    # The characters of an official card name belong to the name, not to the
    # translation's wording: 希拉德·费兹奥耶斯泰兰 or 邓戈·费特 carry 费 without
    # meaning "provision", and the rule above blocked the very names it exists
    # to protect. Blank every official Chinese card name the text uses before
    # the forbidden-pattern rules read it.
    if direction == "encn":
        for name in sorted(load_chinese_card_names(), key=len, reverse=True):
            if len(name) >= 2 and name in surface:
                surface = surface.replace(name, " " * len(name))

    for rule in rules:
        rid = rule["id"]
        check_type = rule["check_type"]
        pattern = rule["pattern"]
        message = rule["issue_message"]

        # Filter by direction prefix.
        if direction == "encn" and not rid.startswith("encn-"):
            continue
        if direction == "cnen" and not rid.startswith("cnen-"):
            continue

        if check_type == "manual":
            manual_warnings.append(f"[{rid}] {rule['description']} — {message}")
            continue

        if check_type == "regex_forbidden":
            matches = check_regex_forbidden(surface, pattern)
            if rid == "encn-08":
                # Parentheses the translator wrote around a kept link or address
                # show up blank, because the span is blanked above: quote what
                # they wrap, from the text.
                pos, quoted = 0, []
                for match in matches:
                    start = surface.find(match, pos)
                    pos = start + len(match)
                    quoted.append(text[start:start + len(match)]
                                  if start >= 0 and not match.strip("() ") else match)
                matches = quoted
            for match in matches:
                issue = message.replace("{match}", match)
                automated_issues.append(f"[{rid}] {issue}")
            continue

        if check_type == "regex_required":
            if not check_regex_required(text, pattern):
                automated_issues.append(f"[{rid}] {message}")
            continue

        if check_type == "regex":
            # Informational / conditional checks are not treated as failures here.
            continue

        if check_type == "reference":
            if rid == "encn-05":
                for issue in check_english_residue(text):
                    automated_issues.append(f"[{rid}] {issue}")
            elif rid == "encn-06":
                for issue in check_ambiguous_names(text, ref_dir, source_path, lock_path, direction=direction):
                    automated_issues.append(f"[{rid}] {issue}")
            elif rid == "encn-10":
                if skip_ta:
                    # The caller runs term_enforcer itself (completeness_guard's
                    # single check-5 execution) — keep this rule visible as a
                    # manual note instead of spawning a second TA run.
                    manual_warnings.append(f"[{rid}] {rule['description']} — normally covered by the guard's term_authority check (which itself needs a --source/--lock)")
                elif translated_path and (source_path or lock_path):
                    for issue in check_context_lock_terms(translated_path, source_path, lock_path, direction=direction):
                        automated_issues.append(f"[{rid}] {issue}")
                else:
                    manual_warnings.append(f"[{rid}] {rule['description']} — {message}")
            elif rid == "cnen-03":
                for issue in check_chinese_residue(text):
                    automated_issues.append(f"[{rid}] {issue}")
            continue

    return automated_issues, manual_warnings


def parse_issue(issue: str) -> dict[str, str]:
    """Parse an issue string like '[encn-01] message' into structured fields."""
    if issue.startswith("[") and "]" in issue:
        rule_id, message = issue.split("]", 1)
        return {"rule_id": rule_id[1:], "message": message.strip()}
    return {"rule_id": "unknown", "message": issue}


def parse_warning(warning: str) -> dict[str, str]:
    """Parse a warning string like '[encn-07] description — message'."""
    if warning.startswith("[") and "]" in warning:
        rule_id, rest = warning.split("]", 1)
        parts = rest.split("—", 1)
        return {
            "rule_id": rule_id[1:],
            "description": parts[0].strip(),
            "message": parts[1].strip() if len(parts) > 1 else "",
        }
    return {"rule_id": "unknown", "description": "", "message": warning}


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase C self-check runner")
    parser.add_argument("file", help="Translated file to check")
    parser.add_argument(
        "--direction",
        choices=DIRECTIONS,
        required=True,
        help="Translation direction (EN->CN or CN->EN): selects which half of the checklist runs",
    )
    parser.add_argument("--source", help="Source file: for the term authority check, "
                        "and for telling the source's preserved spans from the translator's")
    parser.add_argument("--lock", help="Pre-built context lock JSON (reuse, do not rebuild)")
    parser.add_argument("--json", action="store_true", help="Output structured JSON for agent consumption")
    parser.add_argument("--skip-ta", action="store_true",
                        help="Skip the encn-10 term-enforcement rule (for callers that run "
                             "term_enforcer separately, e.g. completeness_guard)")
    args = parser.parse_args()

    file_path = Path(args.file)
    if not file_path.exists():
        if args.json:
            json_output(None, errors=[f"file not found: {args.file}"], exit_code=1)
        print(f"Error: file not found: {args.file}")
        sys.exit(1)

    text = file_path.read_text(encoding="utf-8")
    direction = args.direction
    ref_dir = Path(__file__).parent.parent / "references"
    source_path = Path(args.source) if args.source else None
    lock_path = Path(args.lock) if args.lock else None

    automated_issues, manual_warnings = run_phase_c_check(
        text, direction, ref_dir, translated_path=file_path, source_path=source_path,
        lock_path=lock_path, skip_ta=args.skip_ta,
    )

    if args.json:
        data = {
            "direction": direction,
            "automated_failed": len(automated_issues),
            "automated_issues": [parse_issue(i) for i in automated_issues],
            "manual_warning_count": len(manual_warnings),
            "manual_warnings": [parse_warning(w) for w in manual_warnings],
            "ready": len(automated_issues) == 0,
        }
        json_output(data, exit_code=1 if automated_issues else 0)

    print("=" * 60)
    print("PHASE C SELF-CHECK")
    print("=" * 60)
    print(f"File:      {file_path}")
    print(f"Direction: {'EN→CN' if direction == 'encn' else 'CN→EN'}")
    print()

    if automated_issues:
        print(f"[FAIL] {len(automated_issues)} automated check(s) failed:")
        print()
        for issue in automated_issues:
            print(f"  • {issue}")
        print()
    else:
        print("[PASS] All automated checks passed.")
        print()

    if manual_warnings:
        print(f"[INFO] {len(manual_warnings)} manual check(s) need review:")
        print()
        for warning in manual_warnings:
            print(f"  • {warning}")
        print()

    print("=" * 60)
    if automated_issues:
        print("[BLOCKED] Fix automated failures before finalizing.")
        sys.exit(1)
    else:
        print("[READY] Automated checks passed. Confirm manual items before finalizing.")
        sys.exit(0)


if __name__ == "__main__":
    main()
