#!/usr/bin/env python3
"""
Context Lock (上下文一致性锁).
Builds a per-document terminology lock table: every term of the source that the
reference tables know, with the translation the gate enforces.

Usage:
    python3 context_lock.py build source_en.txt --direction encn --output lock.json

--direction (encn | cnen) is the task's translation direction and is required:
it selects the extraction strategy for the source. It is never inferred from
the text — mixed Chinese/English Gwent text defeats any such guess.

Lock table format:
    {
        "document": "article_slug",
        "created_at": "2026-12-19T09:58:44.242702",
        "terms": {
            "Golden Nekker": {
                "canonical_en": "Golden Nekker",
                "cn": "黄金孽鬼像",
                "status": "auto_locked",
                "first_seen": "auto-detected",
                "source_ref": "card_names_4lang.json",
                "type": "card",
                "aliases": [],
                "abbrevs": ["GN"]
            }
        }
    }

`status` is "auto_locked", "ambiguous" (one base name, several cards — the
entry carries `variants`) or "pending" (in no reference table, `cn` is empty).

`terms` is in the order the source has them: each entry where its term first
occurs, an entry whose term the source does not hold literally after those,
by term (see _shared._text_order).
"""

import argparse
import json
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))
from _shared import (
    DIRECTIONS,
    json_output,
    TermAuthority,
    validate_direction,
)

# --output defaults to the script directory, not the caller's cwd, so running
# from elsewhere never drops lock.json into a random folder.
_DEFAULT_LOCK = str(Path(__file__).resolve().parent / "lock.json")


def save_lock(lock: dict, lock_file: str) -> None:
    """Save lock table to file."""
    Path(lock_file).write_text(json.dumps(lock, ensure_ascii=False, indent=2), encoding="utf-8")


def build_lock(source_file: str, lock_file: str, direction: str) -> dict:
    """Build a new lock table from source text.

    Direction-aware: a CN->EN task (direction "cnen") extracts the Chinese
    source with the Chinese dictionary lookup (TermAuthority.get_all_for_text_cn);
    an EN->CN task keeps the existing English regex extraction. The direction is
    the task's own, passed in by the caller — a Chinese source full of English
    card names must still be extracted as Chinese, which no text heuristic can
    decide. Official translations are pre-filled from TermAuthority when
    available; unknown terms remain pending.
    """
    validate_direction(direction)
    source_text = Path(source_file).read_text(encoding="utf-8")
    ref_dir = Path(__file__).parent.parent / "references"
    authority = TermAuthority(ref_dir)
    source_cn = direction == "cnen"

    lock = {
        "document": Path(source_file).stem,
        "created_at": datetime.now().isoformat(),
        "terms": {}
    }

    resolved_iter = (
        authority.get_all_for_text_cn(source_text) if source_cn
        else authority.get_all_for_text(source_text)
    )

    for resolved in resolved_iter:
        term = resolved["term"]
        if resolved["match_type"] in ("ambiguous_base", "cn_collision"):
            lock["terms"][term] = {
                "canonical_en": resolved.get("canonical_en") or term,
                "cn": resolved.get("cn", ""),
                "status": "ambiguous",
                "first_seen": "auto-detected",
                "source_ref": resolved["source"],
                "type": resolved["type"],
                "variants": resolved.get("candidates") or resolved.get("variants", []),
            }
        elif resolved["cn"]:
            lock["terms"][term] = {
                "canonical_en": resolved["canonical_en"],
                "cn": resolved["cn"],
                "status": "auto_locked",
                "first_seen": "auto-detected",
                "source_ref": resolved["source"],
                "type": resolved["type"],
                "aliases": resolved.get("aliases", []),
                "abbrevs": resolved.get("abbrevs", []),
                **({"deck_short": resolved["deck_short"]} if resolved.get("deck_short") else {}),
            }
        else:
            lock["terms"][term] = {
                "cn": "",
                "status": "pending",
                "first_seen": "auto-detected"
            }

    save_lock(lock, lock_file)
    return lock


def main():
    parser = argparse.ArgumentParser(description="Context Lock — per-document terminology consistency")
    subparsers = parser.add_subparsers(dest="command", required=True)

    build = subparsers.add_parser("build", help="Build lock table from source text")
    build.add_argument("source", help="Source file")
    build.add_argument("--direction", choices=DIRECTIONS, required=True,
                       help="Translation direction (EN->CN or CN->EN): selects how the source is extracted")
    build.add_argument("--output", default=_DEFAULT_LOCK, help="Output lock file")
    build.add_argument("--json", action="store_true", help="Output structured JSON")

    args = parser.parse_args()

    source_path = Path(args.source)
    if not source_path.exists():
        if args.json:
            json_output(None, errors=[f"source file not found: {args.source}"], exit_code=1)
        print(f"Error: source file not found: {args.source}")
        sys.exit(1)
    lock = build_lock(args.source, args.output, args.direction)
    term_count = len(lock["terms"])
    if args.json:
        json_output({
            "lock_file": args.output,
            "term_count": term_count,
            "document": lock["document"],
        }, exit_code=0)
    print(f"Built lock table with {term_count} terms")
    print(f"Save to: {args.output}")


if __name__ == "__main__":
    main()
