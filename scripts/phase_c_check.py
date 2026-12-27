#!/usr/bin/env python3
"""
Phase C Self-Check Runner.

Loads the structured Phase C checklist from references/phase_c_checklist.md
and runs the machine-checkable rules against a translated file.

Usage:
    python3 phase_c_check.py <translated_file> --direction encn|cnen

Exit code:
    0 = all automated checks passed (manual checks may still need review)
    1 = one or more automated checks failed

Locked-term enforcement (rule encn-10) is not run here: completeness_guard runs
term_enforcer.py once, in its own term_authority check, and calls this script
for the style and residue rules only.
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _shared import DIRECTIONS, json_output, parse_markdown_table
from check_translation import (
    _style_surface,
    blank_chinese_card_names,
    check_chinese_residue,
    check_english_residue,
    in_official_text,
    official_ability_spans,
    without_spans,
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
    from check_translation import check_translation, load_lock
    from _shared import extract_cn_variants
    # The lock built from the source, the same one the terminology check reads:
    # an ambiguous base a translation wrote for a look-alike card the source
    # never names is reported there as a wrong card, and is not one here.
    lock = load_lock(lock_path, source_path, direction)
    locked_phrases = extract_cn_variants(lock) if lock else set()
    all_issues, _warnings = check_translation(text, locked_phrases, direction=direction, lock=lock)
    return [issue for issue in all_issues if "ambiguous name:" in issue]


def run_phase_c_check(
    text: str,
    direction: str,
    ref_dir: Path,
    source_path: Path | None = None,
    lock_path: Path | None = None,
) -> tuple[list[str], list[str]]:
    """Run Phase C rules against text.

    Args:
        text: Translated text content.
        direction: "encn" or "cnen".
        ref_dir: References directory.
        source_path: Path to source file (decides which preserved spans the
            forbidden-pattern rules leave alone, and supplies the locked
            phrases for the ambiguous-name check when no lock is given).
        lock_path: Pre-built context lock (supplies those locked phrases).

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
    prose = _style_surface(text, source_text)
    surface = prose
    # Official ability sentences quoted word for word are official text and
    # keep what they came with (its 费用, its half-width colon), so no pattern
    # rule judges them. They are looked up before the card names are blanked:
    # an ability names cards (遗愿: … 2 只“老鼠”), and once the name is spaces
    # the sentence is no longer the official one. EN->CN only: the sentences
    # are Chinese, and CN->EN output is English.
    official = official_ability_spans(prose) if direction == "encn" else []
    # The characters of an official card name belong to the name, not to the
    # translation's wording: 希拉德·费兹奥耶斯泰兰 or 邓戈·费特 carry 费 without
    # meaning "provision", and the rule above blocked the very names it exists
    # to protect. Blank every official Chinese card name the text uses before
    # the other forbidden-pattern rules read it.
    if direction == "encn":
        surface = blank_chinese_card_names(without_spans(prose, official))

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
            if rid == "encn-09":
                # The colon rule reads the text with the card names still in
                # it (a wrong colon form inside a card name, 希里:新星, is
                # exactly what it reports) and asks where each colon sits: one
                # inside an official sentence is the sentence's own. Not by
                # blanking first: a colon right after a quotation is the
                # translation's, and the character the rule needs before it is
                # the quotation's last one.
                try:
                    matches = [m.group(0) for m in re.finditer(pattern, prose)
                               if not in_official_text(m.end() - 1, official)]
                except re.error as e:
                    matches = [f"[checker error] invalid regex '{pattern}': {e}"]
            else:
                matches = check_regex_forbidden(surface, pattern)
            if rid == "encn-08":
                # The surface is the text at full length with spans blanked:
                # quote what the translator wrote.
                pos, quoted = 0, []
                for match in matches:
                    start = surface.find(match, pos)
                    pos = start + len(match)
                    quoted.append(text[start:start + len(match)] if start >= 0 else match)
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
                # Enforced by the guard's single term_authority check, not
                # here: keep the rule visible as a manual note.
                manual_warnings.append(f"[{rid}] {rule['description']} — covered by the guard's term_authority check (which itself needs a --source/--lock)")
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
    parser.add_argument("--source", help="Source file: tells the source's preserved spans from the "
                        "translator's, and supplies the locked phrases for the ambiguous-name check")
    parser.add_argument("--lock", help="Pre-built context lock JSON (reuse, do not rebuild)")
    parser.add_argument("--json", action="store_true", help="Output structured JSON for agent consumption")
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
        text, direction, ref_dir, source_path=source_path, lock_path=lock_path,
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
