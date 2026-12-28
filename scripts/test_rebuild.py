#!/usr/bin/env python3
"""Committed synthetic behavior tests for the gwent-translation rebuild (01-07b).

Locks the EXTERNALLY OBSERVABLE behavior of the rebuild into committed (no
samples, no copyright) assertions, so a regression fails `health_check`. Pure
stdlib; runnable standalone (`python3 scripts/test_rebuild.py [--json]`) or
imported by `health_check` via `run()`.

Each check asserts public behavior only (get_all_for_text / get_all_for_text_cn
/ count_occurrences / enforce_terms via a real built lock) — never internals.

Categories:
  1. EN extraction        — Dagur/Froth/Schirru/Geraltt variants resolve
  2. CN extraction        — 希里/烧灼 + 迪门家族水手 collision (Pirate|Corsair)
  3. False-lock guard     — Deploy/Armor/Boost/cat/rat not mis-locked to cards
  4. Check block (both)   — missing/wrong -> BLOCKED; correct -> PASS
  5. CJK absorb           — 希里 inside 冒牌希里 -> NOT present
  6. True unknown         — out-of-dict fabricated words -> not falsely locked
  7. Gate integrity       — H1 fail-closed (the guard's term_authority check),
                            H2 --fix rewrites in place, M9 lock build failure,
                            M5 degradation signal (producer + the guard's use)
  8. Direction             — the task direction is required everywhere and
                            reaches the lock; checkers act on it even when the
                            text suggests the other one; mixed-language sources
                            gate correctly; untranslated output cannot PASS
  9. Retired surface      — the commands and switches the 2026-12-19 cleanup
                            removed stay removed; a blocking term violation is
                            labelled error, not warning
  10. Report order        — the gate's JSON is the same under every hash seed:
                            what the translation can be pointed at is reported
                            where it occurs, the rest by term name; the lock
                            lists a source's terms in the source's own order
  11. Retired metadata    — --date / --type are argument errors, and the pack
                            and the JSON carry neither
  12. Look-alike cards    — a different card whose English name holds a
                            card's name (Melitele / Temple of Melitele): the
                            pack names both with their types, the gate blocks
                            the one the source never names in either
                            direction, and a bare ambiguous base in a Chinese
                            source locks as that base, not as the card its
                            name begins with"""

import argparse
import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _shared import (TermAuthority, build_lock_from_source, candidate_english, format_issue,  # noqa: E402
                     parse_ta_envelope, run_utf8, stands_alone)
import check_translation  # noqa: E402
import translate  # noqa: E402
from translate import _aggregate_violations, _card_db_status, _load_lock_terms  # noqa: E402
from phase_c_check import run_phase_c_check  # noqa: E402
from term_enforcer import enforce_terms, count_occurrences, _build_cjk_suppress  # noqa: E402

SCRIPT_DIR = Path(__file__).resolve().parent

# The shape the pre-fix text heuristic misread: more English words (16) than Han
# characters (14), so a character-ratio guess took it for an English source and
# locked the English side of a CN->EN task. Purely Chinese sources, and mixes
# where the Han characters outnumber the English words, were read correctly even
# before the fix — only this shape tells a guesser from the stated direction.
MIXED_CN_SOURCE = (
    "Royal Decree, Golden Nekker, Roche: Cold Blood, Lacerate, Geralt: Igni, "
    "Villen: Whitehall Launch, Oneiromancy, Royal Commentator "
    "配上黄金孽鬼像和皇家谕令很稳。"
)
MIXED_EN_SOURCE = "孽鬼跳松 is strong in R1, use 黄金孽鬼像 to tutor for 皇家谕令."


def _lock_from(source_text: str, direction: str) -> dict:
    """Build a real context lock from synthetic source text (temp file)."""
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "source.md"
        p.write_text(source_text, encoding="utf-8")
        lp = build_lock_from_source(str(p), direction)
        try:
            return json.loads(lp.read_text(encoding="utf-8"))
        finally:
            lp.unlink(missing_ok=True)


def _enforce(source_text: str, translation_text: str, direction: str) -> dict:
    lock = _lock_from(source_text, direction)
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td) / "translated.txt"
        tp.write_text(translation_text, encoding="utf-8")
        return enforce_terms(tp, lock, direction)


def _t_en_extraction() -> tuple[str, str]:
    ta = TermAuthority()
    text = ("Double-Bladed Dagur hits hard. Froth is strong. "
            "Schirru and Geraltt of Rivia are also good.")
    got = {r["canonical_en"] for r in ta.get_all_for_text(text)}
    need = {"Dagur Two Blades", "Golden Froth", "Schirrú", "Geralt of Rivia"}
    missing = need - got
    if missing:
        return ("FAIL", f"EN extraction missed: {sorted(missing)} (got {sorted(got)})")
    return ("PASS", "EN extraction: Dagur/Froth/Schirru/Geraltt variants resolve")


def _t_cn_extraction() -> tuple[str, str]:
    ta = TermAuthority()
    text = "希里很强，烧灼可以解场，迪门家族水手也很强。"
    res = {r["term"]: r for r in ta.get_all_for_text_cn(text)}
    detail = []
    if res.get("希里", {}).get("canonical_en") != "Ciri":
        detail.append("希里!=Ciri")
    if res.get("烧灼", {}).get("canonical_en") != "Scorch":
        detail.append("烧灼!=Scorch")
    dmn = res.get("迪门家族水手")
    ens = {c["en"] for c in (dmn or {}).get("candidates", [])}
    if not dmn or dmn.get("match_type") != "cn_collision":
        detail.append("迪门家族水手 not a collision")
    if "Dimun Pirate" not in ens or "Dimun Corsair" not in ens:
        detail.append(f"collision missing Pirate/Corsair (got {sorted(ens)})")
    # 2026-12-21 rulings: 围攻北 is the second spelling of 攻城北 (siege nr), 罪行迪迦
    # is the crime archetype as a whole (Crimes beside Lined Pockets Crimes), and
    # 怀柔 is the shorthand of 怀柔兼济 (Double Cross), not of Tactical Decision.
    if "siege nr" not in [e.lower() for e in ta._cn_to_ens.get("围攻北", [])]:
        detail.append(f"围攻北 is not a CN->EN key of siege nr: {ta._cn_to_ens.get('围攻北')}")
    # The Crimes row merges into the `crimes` entry and must not take it over:
    # the first row decides an entry's Chinese.
    if ta._cn_to_ens.get("罪行迪迦") != ["lined pockets crimes", "Crimes"]:
        detail.append(f"the English of 罪行迪迦 is not [lined pockets crimes, Crimes]: {ta._cn_to_ens.get('罪行迪迦')}")
    if ta.resolve("crimes")["cn"] != "罪行":
        detail.append(f"the Crimes row took over the crimes entry: {ta.resolve('crimes')}")
    if ta._cn_entries.get("罪行迪迦", {}).get("canonical_en") != "lined pockets crimes":
        detail.append("罪行迪迦 no longer points at the lined pockets crimes entry")
    if ta._entries["crimes"]["abbrevs"] != ["SY mechanic"]:
        detail.append(f"the Crimes row adds a tag to the crimes entry: {ta._entries['crimes']['abbrevs']}")
    hr = ta.resolve("怀柔") or {}
    if (hr.get("canonical_en"), hr.get("cn")) != ("Double Cross", "怀柔兼济"):
        detail.append(f"怀柔 resolves to {hr.get('canonical_en')!r} {hr.get('cn')!r}, not Double Cross 怀柔兼济")
    if detail:
        return ("FAIL", f"CN extraction failed: {detail}")
    return ("PASS", "CN extraction: 希里/烧灼 + 迪门家族水手 collision (Pirate|Corsair); "
                     "围攻北 → siege nr, 罪行迪迦 takes Crimes, 怀柔 → Double Cross")


def _t_false_lock_guard() -> tuple[str, str]:
    ta = TermAuthority()
    res = ta.get_all_for_text("Deploy the unit. The cat and rat sit. Armor and boost.")
    # Common/game words must NOT resolve to a CARD (Deploy->Decoy was the bug).
    bad = [(r["term"], r["canonical_en"]) for r in res
           if r["term"].lower() in ("deploy", "cat", "rat", "armor", "boost")
           and r.get("type") == "card"]
    decoy = any(r["term"].lower() == "deploy" and r["canonical_en"] == "Decoy"
                for r in res)
    if bad or decoy:
        return ("FAIL", f"false lock to a card: {bad} (decoy={decoy})")
    return ("PASS", "False-lock guard: Deploy/Armor/Boost/cat/rat not mis-locked to cards")


def _t_subsume_guard() -> tuple[str, str]:
    ta = TermAuthority()

    def locked(text: str) -> set[str]:
        # Ambiguous bases lock too (cn empty, variants non-empty) — a bare
        # "Avallac'h" resolves ambiguous since the base-priority fix.
        keys: set[str] = set()
        for r in ta.get_all_for_text(text):
            if r.get("canonical_en") and (r.get("cn") or r.get("variants")):
                keys.add(r["term"].lower())
                keys.add(r["canonical_en"].lower())
        return keys

    # Substring card names occurring ONLY inside longer locked card names must
    # NOT keep standalone locks (Avallac'h inside "Avallac'h: Sage", Illusionist
    # inside "Yennefer: Illusionist" — CJK absorb made those locks unpassable).
    res = locked("Rank 4 is Avallac'h: Sage, rank 5 Yennefer: Illusionist.")
    subsumed_bad = [t for t in ("avallac'h", "illusionist") if t in res]
    full_ok = {"avallac'h: sage", "yennefer: illusionist"} <= res
    if subsumed_bad or not full_ok:
        return ("FAIL", f"subsumed locks kept={subsumed_bad}, full names locked={full_ok}")

    # A standalone occurrence keeps the short lock (only subsumed ones drop).
    res2 = locked("Avallac'h: Sage and plain Avallac'h both see play.")
    if not {"avallac'h", "avallac'h: sage"} <= res2:
        return ("FAIL", f"standalone Avallac'h lost its lock: {sorted(res2)}")

    # "Eternal" must not fuzzy-lock to Ethereal (edit distance 2; blocklisted).
    res3 = ta.get_all_for_text("Eternal Eclipse Deacon is rank 10.")
    ethereal = [r for r in res3 if r.get("canonical_en") == "Ethereal"]
    if ethereal:
        return ("FAIL", f"Eternal fuzzy-locked to Ethereal: {ethereal}")
    return ("PASS", "Subsume guard: substring-only drops, standalone keeps, no Eternal->Ethereal")


def _t_ambiguous_base_priority() -> tuple[str, str]:
    """Ambiguous bases resolve ambiguous even when the base is itself a card.

    Before the fix, the exact registry won for Regis/Dandelion/Ciri-style
    bases, pinning the gate to the BASE version and rejecting a
    context-chosen subtitle version (vampire context -> Regis: Bloodlust).
    Full names must keep resolving exactly.
    """
    ta = TermAuthority()

    for base in ("Regis", "Geralt", "Avallac'h"):
        r = ta.resolve(base)
        if not r or r.get("type") != "ambiguous" or not r.get("variants"):
            return ("FAIL", f"resolve({base!r}) -> {r and r.get('type')} (expected ambiguous with variants)")

    full = ta.resolve("Regis: Bloodlust")
    if not full or full.get("match_type") == "ambiguous_base" or not full.get("cn"):
        return ("FAIL", f"full name resolve degraded: {full}")

    # Gate-level: a context-chosen subtitle version satisfies the ambiguous
    # lock for a bare-base source mention.
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "s.md"
        src.write_text("Regis kept bleeding the opponent.\n", encoding="utf-8")
        lock_path = build_lock_from_source(src, "encn")
        lock = json.loads(Path(lock_path).read_text(encoding="utf-8"))
        regis = lock.get("terms", {}).get("Regis") or {}
        if regis.get("status") != "ambiguous" or len(regis.get("variants", [])) < 2:
            return ("FAIL", f"lock Regis status={regis.get('status')} variants={len(regis.get('variants', []))}")
        # The translation renders the context-chosen SUBTITLE version
        # (blood context -> Regis: Bloodlust). The ambiguous lock must
        # accept any official variant, not just the base 雷吉斯.
        out = Path(td) / "out.md"
        out.write_text("雷吉斯：血欲化身持续给对面挂重伤。\n", encoding="utf-8")
        res = enforce_terms(out, lock, "encn")
        viol_terms = [v.get("term") for v in res.get("violations", [])]
        if "Regis" in viol_terms:
            return ("FAIL", f"context-chosen variant rejected: {res.get('violations')}")
    return ("PASS", "Ambiguous base priority: bare base ambiguous, full name exact, variant accepted")


def _t_format_issue_shapes() -> tuple[str, str]:
    ta = format_issue({"term": "Avallac'h", "expected_official": "阿瓦拉克"})
    if "Avallac'h" not in ta or "阿瓦拉克" not in ta:
        return ("FAIL", f"TA shape lost fields: {ta!r}")
    cat = format_issue({"category": "provision_mix", "message": "12 provisions"})
    if "provision_mix" not in cat or "12 provisions" not in cat:
        return ("FAIL", f"category shape lost fields: {cat!r}")
    rule = format_issue({"rule_id": "encn-10", "message": "quote residue"})
    if "encn-10" not in rule or "quote residue" not in rule:
        return ("FAIL", f"rule_id shape lost fields: {rule!r}")
    if format_issue("bare") != "bare":
        return ("FAIL", "bare string not passed through")
    weird = format_issue({"weird": "shape"})
    if "weird" not in weird:
        return ("FAIL", f"unknown-dict fallback broken: {weird!r}")
    return ("PASS", "format_issue: 4 known shapes + unknown-dict fallback render")


def _t_lock_terms_filter() -> tuple[str, str]:
    lock = {"terms": {
        "Confirmed Card": {"canonical_en": "Confirmed Card", "cn": "已确认", "status": "confirmed"},
        "Auto Card": {"canonical_en": "Auto Card", "cn": "自动", "status": "auto_locked"},
        "Ambig": {"canonical_en": "Ambig", "cn": "", "status": "ambiguous"},
        "Pend": {"canonical_en": "Pend", "cn": "", "status": "pending"},
        "NoStatus": {"canonical_en": "NoStatus", "cn": "无状态"},
    }}
    with tempfile.TemporaryDirectory() as td:
        lp = Path(td) / "lock.json"
        lp.write_text(json.dumps(lock), encoding="utf-8")
        got = {t["canonical_en"] for t in _load_lock_terms(lp)}
    if got != {"Confirmed Card", "Auto Card"}:
        return ("FAIL", f"status filter wrong: {sorted(got)}")
    return ("PASS", "lock_terms filter: only confirmed/auto_locked kept (dict + list forms)")


def _t_violations_aggregation() -> tuple[str, str]:
    checks = [
        {"name": "term_authority", "passed": False, "issue_count": 2,
         "violations": [{"term": "T", "expected_official": "X"}], "issues": []},
        {"name": "terminology", "passed": False, "issue_count": 1,
         "issues": [{"category": "c", "message": "m"}, "bare"]},
        {"name": "file_exists", "passed": True, "issues": [{"message": "ignored"}]},
    ]
    out = _aggregate_violations(checks)
    tags = {v["check"] for v in out}
    if tags != {"term_authority", "terminology"}:
        return ("FAIL", f"failed-check filter/tags wrong: {sorted(tags)}")
    if len(out) != 3 or not any(v.get("term") == "T" for v in out) \
            or not any(v.get("message") == "bare" for v in out):
        return ("FAIL", f"aggregation contents wrong: {out}")
    return ("PASS", "violations aggregation: dual keys + check tag + bare wrap")


def _t_card_db_cache() -> tuple[str, str]:
    saved = translate._CARD_DB_CACHE
    try:
        translate._CARD_DB_CACHE = (1234, True)
        if _card_db_status() != (1234, True):
            return ("FAIL", "cache hit not honored")
        translate._CARD_DB_CACHE = None
        count, ready = _card_db_status()
        if translate._CARD_DB_CACHE is None:
            return ("FAIL", "fresh read did not repopulate cache")
        if ready != (count >= 1000):
            return ("FAIL", "readiness threshold mismatch")
    finally:
        translate._CARD_DB_CACHE = saved
    return ("PASS", "card_db cache: hit honored, miss repopulates")


def _t_parse_ta_envelope() -> tuple[str, str]:
    ok, n, v, err = parse_ta_envelope({"data": {"violation_count": 0, "violations": [], "warnings": []}})
    if not (ok and n == 0 and v == [] and err is None):
        return ("FAIL", f"clean envelope misread: ok={ok} n={n} err={err}")
    ok, n, v, err = parse_ta_envelope({"data": {"violation_count": 2, "violations": [{"term": "T"}, {"term": "U"}]}})
    if ok or n != 2 or len(v) != 2:
        return ("FAIL", f"violations envelope misread: ok={ok} n={n}")
    ok, n, v, err = parse_ta_envelope({"data": {"violation_count": 0, "violations": [], "warnings": ["references degraded"]}})
    if ok or n != 1 or v[0].get("term") != "[checker warning]":
        return ("FAIL", "degraded warning must flip to a counted violation")
    ok, n, v, err = parse_ta_envelope({"data": None, "errors": ["boom"]})
    if ok or err is None:
        return ("FAIL", "data:null error envelope must fail closed")
    ok, n, v, err = parse_ta_envelope("not-a-dict")
    if ok or err is None:
        return ("FAIL", "non-dict input must fail closed")
    return ("PASS", "parse_ta_envelope: clean/violations/degraded/crash shapes")


def _t_pipeline() -> tuple[str, str]:
    """End-to-end orchestration: prepare -> good/bad translation -> finish.

    Locks the BC34 bug class into an assertion: the substring card name
    "Avallac'h" (only occurring inside "Avallac'h: Sage") must NOT get a
    standalone lock row, and a correct translation must PASS finish while a
    residue+provision-reversed one must BLOCK with actionable violations.
    Runs against a throwaway copy of this repo (learn --auto writes runtime
    files and the last leg deletes the build-time card DB), so the working
    tree stays pristine. GWENT_CARD_DB points at an empty dir so a missing
    card DB fails closed OFFLINE (never the ~3-min online fetch).
    """
    import re as _re
    source_md = "Avallac'h: Sage sees play. Geralt: Igni costs 12 provisions for 8 points.\n"
    good_cn = "阿瓦拉克：贤者能上场。杰洛特：伊格尼法印是12人口8战力。\n"
    bad_cn = "Avallac'h: Sage sees play. 杰洛特：伊格尼法印是8战力12人口。\n"
    with tempfile.TemporaryDirectory() as td:
        repo, env = _fresh_repo(td)
        src = repo / "pipeline_source.md"
        src.write_text(source_md, encoding="utf-8")

        def run(args_: list[str]) -> subprocess.CompletedProcess:
            return _run(repo, args_, env)

        # 1) prepare: ready + pack lock-table shape (full names locked, no
        #    standalone substring row — the _drop_subsumed regression)
        r = run(["prepare", str(src), "--direction", "encn", "--json"])
        if r.returncode != 0:
            return ("FAIL", f"prepare exit {r.returncode}: {r.stdout[-200:]}")
        pdata = json.loads(r.stdout)["data"]
        if not pdata.get("ready") or not pdata.get("cards_ready"):
            return ("FAIL", f"prepare not ready: {pdata.get('card_db_count')} cards")
        pack = (repo / "pipeline_source.pack.md").read_text(encoding="utf-8")
        if "Geralt: Igni" not in pack:
            return ("FAIL", "pack missing full-name lock (Geralt: Igni)")
        # Scope to the MANDATORY lock table only — the quick-reference table
        # legitimately lists a base card AND its variants for lookup.
        mand = pack.split("MANDATORY Term Lock Table", 1)[1].split("\n## ", 1)[0]
        if _re.search(r"^\| Avallac'h \|", mand, _re.M):
            return ("FAIL", "MANDATORY table still carries a standalone Avallac'h row")

        # 2) finish on a correct translation -> PASS
        good = repo / "pipeline_good.md"
        good.write_text(good_cn, encoding="utf-8")
        r = run(["finish", str(good), "--source", str(src), "--direction", "encn", "--json"])
        if r.returncode != 0:
            return ("FAIL", f"finish(good) exit {r.returncode}: {r.stdout[-300:]}")

        # 2.5) pack/lock binding: a source edited after prepare BLOCKS, and
        # --allow-source-changed re-gates against a REBUILT lock — the stale
        # snapshot must NOT be reused (lock_reused False on that path).
        src.write_text(source_md + "An extra closing line.\n", encoding="utf-8")
        r = run(["finish", str(good), "--source", str(src), "--direction", "encn", "--json"])
        if r.returncode == 0 or "source changed" not in (json.loads(r.stdout)["data"].get("block_reason") or ""):
            return ("FAIL", "source-changed must BLOCK with a clear reason")
        r = run(["finish", str(good), "--source", str(src), "--direction", "encn",
                 "--allow-source-changed", "--json"])
        if r.returncode != 0:
            return ("FAIL", f"--allow-source-changed exit {r.returncode}: {r.stdout[-200:]}")
        if json.loads(r.stdout)["data"].get("lock_reused"):
            return ("FAIL", "--allow-source-changed must NOT reuse the stale snapshot")
        src.write_text(source_md, encoding="utf-8")

        # 3) finish on residue + provision-reversed translation -> BLOCKED
        #    with actionable violations
        bad = repo / "pipeline_bad.md"
        bad.write_text(bad_cn, encoding="utf-8")
        r = run(["finish", str(bad), "--source", str(src), "--direction", "encn", "--json"])
        if r.returncode == 0:
            return ("FAIL", "finish(bad) unexpectedly PASSED")
        fdata = json.loads(r.stdout)["data"]
        if not fdata.get("blocked"):
            return ("FAIL", "finish(bad) exit 1 but blocked flag not set")
        if not fdata.get("violations") or not fdata.get("violations_total"):
            return ("FAIL", "finish(bad) BLOCKED without actionable violation detail")

        # 4) card DB missing -> prepare fails closed (offline, never fetches)
        (repo / "references" / "card_names_4lang.json").unlink()
        r = run(["prepare", str(src), "--direction", "encn", "--json"])
        if r.returncode == 0:
            return ("FAIL", "prepare PASSED with card DB missing (should fail closed)")
        mdata = json.loads(r.stdout).get("data") or {}
        if mdata.get("cards_ready", True):
            return ("FAIL", "cards_ready should be False when the card DB is missing")
    return ("PASS", "pipeline: prepare pack shape, good PASS, bad BLOCKED w/ detail, DB-missing fail-closed")


def _t_ambiguous_rebuild() -> tuple[str, str]:
    """2026-09 ambiguous_names.md rebuild invariants.

    (a) Roche (BC35 misidentification trap): bare base resolves ambiguous
        with BOTH cards as variants; full names stay exact.
    (b) Accented names: 'Dana Méadbh: Caretaker' extracts from EN text as
        one exact lock (extractor word classes include the À-ÿ range), and
        the accented group header parses (base 'Dana Méadbh' loads).
    (c) CN gate: a translation using bare 罗契 with no full version
        anywhere gets an ambiguous-name issue that names both candidates.
    """
    ta = TermAuthority()

    r = ta.resolve("Roche")
    variants = {(v["en"], v["cn"]) for v in (r or {}).get("variants", [])}
    if (r or {}).get("type") != "ambiguous" or \
            ("Vernon Roche", "弗农·罗契") not in variants or \
            ("Roche: Merciless", "罗契：冷酷之心") not in variants:
        return ("FAIL", f"resolve('Roche') -> {r}")
    full = ta.resolve("Roche: Merciless")
    if not full or full.get("match_type") != "exact" or full.get("cn") != "罗契：冷酷之心":
        return ("FAIL", f"resolve('Roche: Merciless') degraded: {full}")

    got = {t["canonical_en"]: t["match_type"]
           for t in ta.get_all_for_text("Dana Méadbh: Caretaker is underrated.")}
    if got.get("Dana Méadbh: Caretaker") != "exact":
        return ("FAIL", f"accented colon extraction: {got}")
    if "dana méadbh" not in ta._ambiguous:
        return ("FAIL", f"accented header not loaded, bases={sorted(ta._ambiguous)[:3]}...")

    got2 = {t["canonical_en"]: t["match_type"]
            for t in ta.get_all_for_text("Éibhear Hattori boosts artifacts.")}
    if got2.get("Éibhear Hattori") != "exact":
        return ("FAIL", f"accent-initial extraction: {got2}")

    from check_translation import check_translation
    issues, _ = check_translation(
        "罗契这个版本很强。",
        locked_phrases=set(),
        direction="encn",
        source_text="Roche is a strong pick this patch.",
    )
    amb = [i for i in issues if i.startswith("ambiguous name: 「罗契」") and "弗农·罗契" in i]
    if not amb:
        return ("FAIL", f"bare 罗契 not flagged, issues={issues}")
    issues_ok, _ = check_translation(
        "弗农·罗契这个版本很强。",
        locked_phrases=set(),
        direction="encn",
        source_text="Vernon Roche is a strong pick this patch.",
    )
    if any(i.startswith("ambiguous name:") for i in issues_ok):
        return ("FAIL", f"full name falsely flagged: {issues_ok}")
    return ("PASS", "Ambiguous rebuild: Roche both-variant resolve + accented extract + CN bare-name gate")


def _t_subprocess_utf8() -> tuple[str, str]:
    """run_utf8 pins UTF-8 on both sides of every child-process pipe.

    Windows regression (2026-09-01 user report): capture_output + text=True
    alone decodes child stdout with the platform locale — GBK on Chinese
    Windows — while our scripts emit UTF-8 (Chinese reference data, JSON
    envelopes), so prepare/finish crashed with UnicodeDecodeError. The
    first child writes raw UTF-8 bytes straight to the buffer, making the
    parent's decode choice the only variable (meaningful on any platform);
    the second asserts both halves of the env contract directly — the
    caller's env key survives layering AND the child's stdout encoding is
    forced to UTF-8 (reported by the child itself, so the assertion holds
    on GBK Windows and UTF-8 POSIX alike).
    """
    child_raw = "import sys; sys.stdout.buffer.write('中文锁定术语'.encode('utf-8'))"
    r = run_utf8([sys.executable, "-c", child_raw], timeout=30)
    if "中文锁定术语" not in (r.stdout or ""):
        return ("FAIL", f"parent decode not UTF-8: {r.stdout!r}")

    import os
    child_print = ("import os, sys; "
                   "print(os.environ.get('GWENT_TEST_MARKER', 'MISSING'), "
                   "sys.stdout.encoding)")
    custom_env = {**os.environ, "GWENT_TEST_MARKER": "1"}
    r2 = run_utf8([sys.executable, "-c", child_print], timeout=30, env=custom_env)
    out = (r2.stdout or "").strip()
    if "MISSING" in out or not out.startswith("1 "):
        return ("FAIL", f"caller env var lost under layering: {out!r}")
    if "utf-8" not in out.lower():
        return ("FAIL", f"child stdout encoding not forced: {out!r}")
    return ("PASS", "run_utf8: parent decodes UTF-8, child emits UTF-8 (env layered)")


def _t_lite_pack() -> tuple[str, str]:
    """prepare --lite: the chat pack drops article-grade sections; plain prepare keeps them.

    finish --lite never gates on balance direction / markdown format / official
    effect text / Phase C — a lite pack carrying them only pads what the model
    reads (and the Phase C checklist would ask the agent to self-check gates
    that never fire). The term lock content must be identical in both packs.
    """
    # Filter consistency: every LITE_STYLE label must exist in the full table
    # (a typo in a label would silently drop a style row from the lite pack),
    # and no label may repeat.
    for lite_labels, full_rows, name in (
        (translate.LITE_STYLE_ENC, translate.STYLE_ENC, "ENC"),
        (translate.LITE_STYLE_CN, translate.STYLE_CN, "CN"),
    ):
        full = {label for label, _ in full_rows}
        missing = [label for label in lite_labels if label not in full]
        if missing:
            return ("FAIL", f"LITE_STYLE_{name} label not in full style table: {missing}")
        if len(set(lite_labels)) != len(lite_labels):
            return ("FAIL", f"LITE_STYLE_{name} has duplicate labels")
    source_md = "Syndicate with double crossbreed is griefing, blue coin is unplayable into NG\n"
    with tempfile.TemporaryDirectory() as td:
        repo, env = _fresh_repo(td)
        src = repo / "chat_source.md"
        src.write_text(source_md, encoding="utf-8")

        def run(args_: list[str]) -> subprocess.CompletedProcess:
            return _run(repo, args_, env)

        # 1) lite prepare: ready, lite flag on, article sections gone, essentials kept
        r = run(["prepare", str(src), "--direction", "encn", "--lite", "--json"])
        if r.returncode != 0:
            return ("FAIL", f"prepare --lite exit {r.returncode}: {r.stdout[-200:]}")
        pdata = json.loads(r.stdout)["data"]
        if not pdata.get("ready"):
            return ("FAIL", f"lite prepare not ready: {pdata.get('card_db_count')} cards")
        if not pdata.get("lite"):
            return ("FAIL", "prepare --lite JSON missing lite=true")
        lite_pack = (repo / "chat_source.pack.md").read_text(encoding="utf-8")
        for gone in ("Balance Change Direction", "Markdown Format Preservation",
                     "Phase C Acceptance Checklist", "Official Effect Text"):
            if gone in lite_pack:
                return ("FAIL", f"lite pack still carries article-grade section: {gone}")
        for need in ("MANDATORY Term Lock Table", "blue coin", "NEXT STEP", "--lite"):
            if need not in lite_pack:
                return ("FAIL", f"lite pack missing essential: {need}")
        # style table is the filtered subset: chat rows present, article rows gone.
        # "Language" is the untranslated-output rule itself — the lite pack must
        # state it before the agent translates, not only the gate afterwards.
        for label in ("Language", "Tone", "Dash", "Colon", "Rhetoric"):
            if f"| {label} |" not in lite_pack:
                return ("FAIL", f"lite pack style table missing row: {label}")
        for label in ("Sentence length", "Style"):
            if f"| {label} |" in lite_pack:
                return ("FAIL", f"lite pack style table kept article-grade row: {label}")

        # 2) plain prepare on the same source keeps the article-grade sections
        r = run(["prepare", str(src), "--direction", "encn", "--json"])
        if r.returncode != 0:
            return ("FAIL", f"plain prepare exit {r.returncode}: {r.stdout[-200:]}")
        if json.loads(r.stdout)["data"].get("lite"):
            return ("FAIL", "plain prepare must not set lite=true")
        full_pack = (repo / "chat_source.pack.md").read_text(encoding="utf-8")
        for keep in ("Balance Change Direction", "Markdown Format Preservation",
                     "Phase C Acceptance Checklist", "| Sentence length |"):
            if keep not in full_pack:
                return ("FAIL", f"plain pack lost article-grade section: {keep}")
        # the lite trim must not touch the lock: the same terms stay mandatory
        for term in ("blue coin", "Syndicate", "Nilfgaard"):
            if term not in lite_pack:
                return ("FAIL", f"lite pack lost locked term: {term}")
    return ("PASS", "lite pack: article sections dropped, lock intact; plain pack unchanged")


def _t_pack_context_and_ambiguity() -> tuple[str, str]:
    """Both packs, both directions: the context & expression rules are there, and
    the ambiguous-names section says, per direction, what the gate accepts.

    CN->EN a collision passes on ANY listed English name; the EN->CN wording
    ("pick the version the context indicates") never said so, and the agent
    looked up names the pack had already listed.
    """
    collision = {
        "term_authority": {
            "locked_terms": [], "pending_terms": [],
            "ambiguous_terms": [{
                "extracted": "孽鬼跳松", "canonical_en": "孽鬼跳松",
                "variants": [{"en": "GN Movement", "cn": "孽鬼跳松", "clue": ""},
                              {"en": "Golden Nekker Movement", "cn": "孽鬼跳松", "clue": ""}],
            }],
        },
        "lock_path": None,
    }
    ambiguous_base = {
        "term_authority": {
            "locked_terms": [], "pending_terms": [],
            "ambiguous_terms": [{
                "extracted": "Geralt", "canonical_en": "Geralt",
                "variants": [{"en": "Geralt: Igni", "cn": "杰洛特：伊格尼法印", "clue": "Fire/damage"},
                              {"en": "Geralt: Quen", "cn": "杰洛特：昆恩法印", "clue": "Shield"}],
            }],
        },
        "lock_path": None,
    }
    for lite in (False, True):
        # (direction, pre output, the direction's intro sentence, the rendered entry)
        for direction, pre, intro, entry in (
            ("cnen", collision, "任选其一照抄即可，不用再查库",
             "- **孽鬼跳松** — GN Movement / Golden Nekker Movement"),
            ("encn", ambiguous_base, "按语境线索（括号内）判断是哪个版本",
             "Geralt: Igni->杰洛特：伊格尼法印（Fire/damage）"),
        ):
            pack = translate.build_pack(Path("source.md"), direction, pre,
                                        True, lite=lite)
            for need in ("## [JUDGE] Context & Expression", "先通读，再动笔",
                         "表达以目标语言的读者为准", intro, entry):
                if need not in pack:
                    return ("FAIL", f"pack ({direction}, lite={lite}) missing: {need}")
    cnen_pack = translate.build_pack(Path("source.md"), "cnen", collision, True)
    # The EN->CN intro and its "en->cn" arrow rendering must not leak into a cnen pack.
    for stranger in ("按原文语境选一个版本", "孽鬼跳松->"):
        if stranger in cnen_pack:
            return ("FAIL", f"cnen pack carries EN->CN-only wording: {stranger}")
    # One Chinese name with several near-identical English candidates (what the
    # lock built for 人口 in a real run): list each option once, slashed ones split.
    slashed = {
        "term_authority": {
            "locked_terms": [], "pending_terms": [],
            "ambiguous_terms": [{
                "extracted": "人口", "canonical_en": "人口",
                "variants": [{"en": "provision", "cn": "人口"}, {"en": "deck-building cost", "cn": "人口"},
                             {"en": "provision / cost", "cn": "人口"}, {"en": "provision", "cn": "人口"}],
            }],
        },
        "lock_path": None,
    }
    pack = translate.build_pack(Path("source.md"), "cnen", slashed, True)
    if "- **人口** — provision / deck-building cost / cost" not in pack:
        return ("FAIL", "cnen ambiguous candidates not deduplicated / slashed ones not split")
    return ("PASS", "packs: context & expression rules in all four packs; ambiguous "
                     "names worded per direction (cnen: any listed name passes, listed once)")


def _t_punctuation_rule_exceptions() -> tuple[str, str]:
    """Dashes and colons: no, unless the source has one there, the official text
    keeps it, or the format needs it, in every pack and every tier document.

    The rule used to be an absolute ban ("even when the source uses em-dashes").
    The translating agent reads the pack; lite and flash also read their own
    documents; the style reference is what the agent opens for examples. Each of
    them has to state the exceptions, and none may still state the old ban.

    The phrases are pinned on purpose: these texts are the whole change, and a
    synonym slipped into one tier would make the tiers disagree again. Rewording
    a rule means updating the phrases here in the same commit.
    """
    def cells(rows: list[tuple[str, str]]) -> dict[str, str]:
        return dict(rows)

    enc, cn = cells(translate.STYLE_ENC), cells(translate.STYLE_CN)
    shared = {
        "Dash": ("No ", "Keep one only where the source has", "at the same spot",
                 "official text copied verbatim", "code, links and Markdown syntax"),
        "Colon": ("No ", "Keep one only where the source has", "at the same spot",
                  "official names and text copied verbatim already contain one",
                  "one added after an official name is prose", "12:30", "3:1", "links, code",
                  "Markdown table alignment", "A kept colon is"),
    }
    for direction, table in (("encn", enc), ("cnen", cn)):
        for label, phrases in shared.items():
            for phrase in phrases:
                if phrase not in table[label]:
                    return ("FAIL", f"pack style table ({direction}, {label}) lacks {phrase!r}: {table[label]}")

    for phrase, cell in (("em-dash or en-dash", enc["Dash"]), ("–", cn["Dash"])):
        if phrase not in cell:
            return ("FAIL", f"the Dash row does not say which dashes in the source count; lacks {phrase!r}: {cell}")

    repo_root = SCRIPT_DIR.parent
    stale = ("even when the source uses em-dashes", "原文有 em-dash 也改写", "No dash 「——」 anywhere",
             "Dash allowed for supplementary clauses", "Translations NEVER use")
    docs = ("SKILL.md", "lite/SKILL.md", "lite/AGENTS.md", "flash/SKILL.md",
            "references/style_reference.md", "references/correction_guide.md", "references/common_pitfalls.md",
            "scripts/translate.py")
    texts = {doc: (repo_root / doc).read_text(encoding="utf-8") for doc in docs}
    for doc, text in texts.items():
        for phrase in stale:
            if phrase in text:
                return ("FAIL", f"{doc} still states the absolute ban: {phrase!r}")

    # SKILL.md mirrors the pack rows word for word, both directions.
    for label in ("Dash", "Colon"):
        for table in (enc, cn):
            if f"| {label} | {table[label]} |" not in texts["SKILL.md"]:
                return ("FAIL", f"SKILL.md {label} row differs from the pack's: {table[label][:60]}")
    # lite and flash carry the exceptions in their own Chinese bullets.
    for doc in ("lite/SKILL.md", "flash/SKILL.md"):
        lines = texts[doc].split("\n")
        dash = next((line for line in lines if line.startswith("- **禁用破折号**")), "")
        colon = next((line for line in lines if line.startswith("- **禁用冒号**")), "")
        for phrase in ("原文在同一个位置就用了", "照抄的官方文本里本来就有的", "代码、链接、Markdown 语法"):
            if phrase not in dash:
                return ("FAIL", f"{doc}: the dash bullet lacks {phrase!r}")
        for phrase in ("原文在同一个位置就用了", "照抄的官方文本里本来就有的", "加在官方名字后面的不算",
                       "转述过的效果文字不算照抄", "时间、比分、链接、代码", "Markdown 表格对齐",
                       "12:30、3:1", "中文用「：」，英文用 :"):
            if phrase not in colon:
                return ("FAIL", f"{doc}: the colon bullet lacks {phrase!r}")
    # lite's agent interface states them in English, one pair of bullets (read
    # with its line wraps flattened: the bullets are hard-wrapped).
    agents = " ".join(texts["lite/AGENTS.md"].split())
    for phrase, times in (("Keep one only where the source uses", 2), ("at the same spot", 2),
                          ("official text copied verbatim", 1), ("code, links and Markdown syntax", 1),
                          ("already contain one", 1), ("one added after an official name is prose", 1),
                          ("a paraphrased ability is not verbatim text", 1),
                          ("links, code, Markdown table alignment", 1), ("12:30", 1),
                          ("A kept colon is", 1), ("and : in English", 1)):
        if agents.count(phrase) < times:
            return ("FAIL", f"lite/AGENTS.md states {phrase!r} {agents.count(phrase)} time(s), expected at least {times}")
    # The style reference lists the three cases and no longer bans by default.
    for phrase in ("## Punctuation: No Dashes, No Colons", "Keep a dash or a colon only in these three cases",
                   "The source has one at the same spot", "Official names and official text copied verbatim keep the one they already",
                   "A colon added after an official name", "a paraphrased ability is",
                   "not verbatim text", "The format cannot do without it**: times (12:30), scores (3:1), links",
                   "code, Markdown table alignment", "takes the target language's form",
                   "an em-dash or an en-dash; a hyphen is not one", "A hyphen inside a compound",
                   "an ability quoted word for word keeps its 「部署：…」"):
        if phrase not in " ".join(texts["references/style_reference.md"].split()):
            return ("FAIL", f"style_reference.md lacks {phrase!r}")
    for phrase in ("unless the source has one at that spot", "the official text it belongs to keeps it",
                   "or the format needs it"):
        if phrase not in texts["references/correction_guide.md"]:
            return ("FAIL", f"correction_guide.md lacks {phrase!r}")
    # the EN->CN colon row names verbatim official text beyond card names
    if "部署：" not in enc["Colon"]:
        return ("FAIL", "the EN->CN colon row does not name official ability text (部署：…)")
    # Official text quoted word for word keeps the colon it came with. Five
    # official ability sentences are written with a half-width colon (「遗愿: …」),
    # and "a kept colon is 「：」" on its own reads as "change that one too"; the effect
    # audit then no longer finds the quote. It is said where the rule is stated:
    # beside it in the EN->CN row, in the pack's checklist, in the colon bullet of
    # lite and flash, in the "No colons" bullet of lite's agent interface, in the Rule
    # paragraph of Trap 5.2 and the colon item of the self-check list of
    # common_pitfalls.md, and in the Punctuation section of the style reference.
    # Each place is checked inside its own line, bullet, paragraph or section, so
    # the sentence cannot drift to another rule. The CN->EN
    # row has no such clause: the card data holds no English ability text, and
    # none of the 1381 English names has a full-width colon (2026-12-26).
    keeps = "official text quoted word for word keeps the colon it came with"
    if enc["Colon"].count("A kept colon is 「：」; " + keeps) != 1:
        return ("FAIL", "the EN->CN colon row does not say that official text quoted word for word keeps its colon")
    if not any('a kept colon is "："; official ability text quoted word for word keeps its own' in line
               for line in translate.CHECKLIST_ENC):
        return ("FAIL", "the pack's EN->CN checklist does not say that official ability text keeps its colon")
    for doc in ("lite/SKILL.md", "flash/SKILL.md"):
        colon = next((line for line in texts[doc].split("\n") if line.startswith("- **禁用冒号**")), "")
        if "照抄的官方效果文字保留它自带的冒号" not in colon:
            return ("FAIL", f"{doc}: the colon bullet does not say that official ability text quoted word for word keeps its colon")

    def section(text: str, start: str, end: str) -> str:
        """The text from `start` up to `end`, with line wraps flattened; "" when
        `start` is not in `text`."""
        pos = text.find(start)
        if pos == -1:
            return ""
        stop = text.find(end, pos + len(start))
        return " ".join(text[pos:stop if stop != -1 else len(text)].split())

    if keeps not in section(texts["lite/AGENTS.md"], "- No colons:", "\n- "):
        return ("FAIL", "the No colons bullet of lite/AGENTS.md does not say that official text quoted word for word keeps its colon")
    if "the half-width colon of 「遗愿: …」 included" not in section(texts["references/style_reference.md"], "## Punctuation:", "\n## "):
        return ("FAIL", "the Punctuation section of style_reference.md does not say that official text keeps a half-width colon")
    pitfalls = texts["references/common_pitfalls.md"]
    trap = section(pitfalls, "### Trap 5.2", "\n### ")
    rule = trap[trap.find("**Rule**:"):] if "**Rule**:" in trap else ""
    if "official ability text quoted word for word, which keeps the colon it came with" not in rule:
        return ("FAIL", "the Rule paragraph of Trap 5.2 in common_pitfalls.md does not say that official ability text keeps its colon")
    if not any(line.startswith('- [ ] Chinese colon "："') and "official ability text quoted word for word keeps its own" in line
               for line in pitfalls.split("\n")):
        return ("FAIL", "the colon item of the self-check list in common_pitfalls.md does not say that official ability text keeps its colon")

    # All four pack shapes carry the new rows.
    pre = {"term_authority": {"locked_terms": [], "pending_terms": [], "ambiguous_terms": []},
           "lock_path": None}
    for lite in (False, True):
        for direction, table in (("encn", enc), ("cnen", cn)):
            pack = translate.build_pack(Path("source.md"), direction, pre, True, lite=lite)
            for label in ("Dash", "Colon"):
                if f"| {label} | {table[label]} |" not in pack:
                    return ("FAIL", f"pack ({direction}, lite={lite}) does not carry the {label} row")
    return ("PASS", "dash and colon: no by default, three exceptions stated in all four packs and every tier document")


def _t_colon_form_rules() -> tuple[str, str]:
    """The two colon-form rules: what they report, what they leave alone, in
    both checkers; and whether each checklist regex matches the example
    printed beside it.

    encn-09 / english_colon: a half-width colon standing where Chinese takes
    「：」. It used to need Latin letters between the Chinese character and the
    colon, so 「这张卡很强: …」 passed. cnen-05: a full-width colon in English
    output. Its regex used to need a Chinese character before the colon,
    which its own example ("Geralt：Igni") does not have, and no test noticed.
    Official ability text quoted word for word keeps whichever colon it came
    with, so the EN->CN rule reads the text without it.
    """
    import check_translation as ct
    from _shared import parse_markdown_table
    from phase_c_check import load_rules

    ref_dir = SCRIPT_DIR.parent / "references"

    def colon_issues(text: str, direction: str, source: str | None = None) -> tuple[list[str], list[str]]:
        source_path = None
        if source is not None:
            with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as fh:
                fh.write(source)
                source_path = Path(fh.name)
        try:
            issues, _ = ct.check_translation(text, direction=direction, source_text=source)
            auto, _ = run_phase_c_check(text, direction, ref_dir, source_path=source_path)
        finally:
            if source_path is not None:
                source_path.unlink(missing_ok=True)
        rid = "encn-09" if direction == "encn" else "cnen-05"
        return ([i for i in issues if i.startswith("English colon:")],
                [i for i in auto if i.startswith(f"[{rid}]")])

    # check_translation has no CN->EN colon rule of its own; phase_c has both.
    reported_encn = ("我的ID: 是小明", "这张卡很强: 光靠它就能赢回合。", "这张卡很强:光靠它就能赢回合。",
                     "作者: /u/Kubson_18", "- **杰洛特**: 很强", "杰洛特:伊格尼法印很强。", '标题:"欧菲尔"',
                     # a wrong colon form inside a card name: Phase C reads the text with the card names in it
                     "希里:新星很强。",
                     "作者 : /u/x", "作者:\n下一行")
    for text in reported_encn:
        first, second = colon_issues(text, "encn")
        if not first or not second:
            return ("FAIL", f"a half-width colon after Chinese characters is not reported by both checkers: {text!r} "
                            f"check_translation={first} phase_c={second}")
    spared_encn = ("这张卡很强：光靠它就能赢回合。", "杰洛特：伊格尼法印很强。", "直播 12:30 开始，最后的比分是 3:1。",
                   "比分是3:1，直播12:30开始。", "谢谢反馈 :)", "写得不错 :D", "详见https://example.com/a",
                   # a colon followed directly by any ASCII character but the double quote is left alone
                   # (作者:/u/x, 时间:2026…): an emoticon or a bare URL looks the same. A choice the
                   # repository owner may tighten; see RELEASE_NOTES.md, v1.0.4.
                   "杰洛特:Igni 很强。", "作者:/u/x", "时间:2026-08-26", "标题:'欧菲尔'",
                   # a colon on the line after the Chinese text is not "after Chinese characters"
                   "作者\n: x")
    for text in spared_encn:
        first, second = colon_issues(text, "encn")
        if first or second:
            return ("FAIL", f"a colon that is not prose punctuation is reported: {text!r} "
                            f"check_translation={first} phase_c={second}")
    # A code span the source holds is kept verbatim, so its colon is not the
    # translation's. The example is one the rule reports when it reads the raw
    # text, so a checker that stops sparing kept spans fails here. A span the
    # source does not hold was written by the translator and is judged like any
    # other text.
    first, second = colon_issues("这里用 `作者: x`。\n", "encn", "Use `作者: x` here.\n")
    if first or second:
        return ("FAIL", f"a code span kept from the source is reported: {first} {second}")
    first, second = colon_issues("这里用 `作者: x`。\n", "encn", "Use `y` here.\n")
    if not first or not second:
        return ("FAIL", f"a code span the translator wrote is not judged like other text: "
                        f"check_translation={first} phase_c={second}")

    # Official ability text quoted word for word keeps its colon, whichever
    # one that is. Checked with a stand-in list so it does not depend on what
    # the card data holds today; the sentence names a card, because phase_c
    # blanks card names and must still recognise the sentence as official.
    from check_translation import load_chinese_card_names
    card_name = next(iter(sorted(load_chinese_card_names(), key=len, reverse=True)), "老鼠")
    official = f"遗愿: 在同排生成 2 只“{card_name}”。"
    original_loader = ct.official_ability_sentences
    try:
        ct.official_ability_sentences = lambda: (official,)
        first, second = colon_issues(official, "encn")
        if first or second:
            return ("FAIL", f"official ability text quoted word for word is reported: {first} {second}")
        first, second = colon_issues(official.replace("2 只", "3 只"), "encn")
        if not first or not second:
            return ("FAIL", "an ability that is not the official text keeps being spared: "
                            f"check_translation={first} phase_c={second}")
        first, second = colon_issues("遗愿: 随便写的，不是官方效果。", "encn")
        if not first or not second:
            return ("FAIL", f"prose with the same keyword is spared: check_translation={first} phase_c={second}")
        first, second = colon_issues(f"这张卡很烦。{official}别小看它。{official}", "encn")
        if first or second:
            return ("FAIL", f"a second quotation of the official text is reported: {first} {second}")
    finally:
        ct.official_ability_sentences = original_loader
    # With the card data of today: the loader holds every official sentence of
    # four characters or more (the other checks that read without them are
    # _t_official_text_quoted_word_for_word's business), and each sentence in
    # which the EN->CN pattern matches passes both checkers.
    data = json.loads((ref_dir / "effect_text.json").read_text(encoding="utf-8"))
    all_sentences = {piece.strip() for record in data.values() for piece in re.split(r"[\n。]", record.get("cn_ability") or "")
                     if len(piece.strip()) >= 4}
    if set(ct.official_ability_sentences()) != all_sentences:
        return ("FAIL", "official_ability_sentences() is not the set of official sentences of the card data: "
                        f"{len(ct.official_ability_sentences())} loaded, {len(all_sentences)} in the card data")
    expected = {sentence for sentence in all_sentences if ct.ENGLISH_COLON.search(sentence)}
    for sentence in sorted(expected):
        first, second = colon_issues(sentence + "。", "encn")
        if first or second:
            return ("FAIL", f"an official ability sentence from the card data is reported: {sentence!r} {first} {second}")

    for text in ("Geralt： Igni sees play.", "This card is strong： it wins rounds alone.", "：foo"):
        first, second = colon_issues(text, "cnen")
        if not second:
            return ("FAIL", f"a full-width colon in English output is not reported: {text!r} {second}")
    for text in ("Geralt: Igni sees play.", "The stream starts at 12:30 and the score was 3:1."):
        first, second = colon_issues(text, "cnen")
        if first or second:
            return ("FAIL", f"a correct English colon is reported: {text!r} {first} {second}")

    # The message says what to write, and is categorised as the colon issue.
    first, _ = colon_issues("我的ID: 是小明", "encn")
    if not first[0].endswith("use Chinese colon 「：」"):
        return ("FAIL", f"the English colon message does not name the colon to use: {first[0]!r}")
    category = check_translation.categorize_issue(first[0])["category"]
    if category != "english_colon":
        return ("FAIL", f"the English colon message is categorised as {category!r}")
    _, second = colon_issues("我的ID: 是小明", "encn")
    if 'use Chinese colon "："' not in second[0]:
        return ("FAIL", f"the encn-09 message does not name the colon to use: {second[0]!r}")
    _, second = colon_issues("Geralt： Igni sees play.", "cnen")
    if 'use English colon ":"' not in second[0]:
        return ("FAIL", f"the cnen-05 message does not name the colon to use: {second[0]!r}")

    # Both checkers share one EN->CN pattern, and every regex in the checklist
    # matches the example printed beside it.
    rules = {rule["id"]: rule for rule in load_rules(ref_dir)}
    if rules["encn-09"]["pattern"] != ct.ENGLISH_COLON.pattern:
        return ("FAIL", f"encn-09 and check_translation disagree on the pattern: {rules['encn-09']['pattern']!r} "
                        f"vs {ct.ENGLISH_COLON.pattern!r}")
    for row in parse_markdown_table((ref_dir / "phase_c_checklist.md").read_text(encoding="utf-8"), min_columns=5):
        notes = row.get("notes", "")
        if "e.g." not in notes or not row["check_type"].strip().startswith("regex"):
            continue
        pattern = row["pattern"].strip().strip("`").replace("\\|", "|")
        for example in re.findall(r'"([^"]+)"', notes.split("e.g.", 1)[1]):
            try:
                hit = re.search(pattern, example) is not None
            except re.error as exc:
                return ("FAIL", f"{row['id']}: its pattern does not compile: {exc}")
            if hit != (row["check_type"].strip() == "regex_forbidden"):
                return ("FAIL", f"{row['id']}: the regex does not {'match' if hit is False else 'leave'} its own example "
                                f"{example!r}")
    # GitHub splits a table row at every pipe not written as \|, inside backticks
    # too, and then shows a truncated row; load_rules is more forgiving, so
    # nothing else notices a broken one.
    header_pipes = None
    for line in (ref_dir / "phase_c_checklist.md").read_text(encoding="utf-8").split("\n"):
        if not line.startswith("|"):
            header_pipes = None
            continue
        pipes = len(re.findall(r"(?<!\\)\|", line))
        if header_pipes is None:
            header_pipes = pipes
        elif pipes != header_pipes:
            return ("FAIL", "phase_c_checklist.md: a table row has "
                            f"{pipes - 1} cells where its header has {header_pipes - 1}: {line[:60]!r}")

    # The real entry point blocks on it.
    with tempfile.TemporaryDirectory() as td:
        repo, env = _fresh_repo(td)
        for direction, source, wrong, right in (
            ("encn", "This card is strong: it wins rounds alone.\n", "这张卡很强: 光靠它就能赢回合。\n", "这张卡很强：光靠它就能赢回合。\n"),
            ("cnen", "这张卡很强：能单独赢下整局。\n", "This card is strong： it wins rounds alone.\n", "This card is strong: it wins rounds alone.\n"),
        ):
            src = repo / "colon_source.md"
            src.write_text(source, encoding="utf-8")
            codes = []
            for label, text in (("wrong", wrong), ("right", right)):
                out = repo / f"colon_{label}.md"
                out.write_text(text, encoding="utf-8")
                r = _run(repo, ["finish", str(out), "--source", str(src), "--direction", direction, "--json"], env)
                codes.append(r.returncode)
            if codes != [1, 0]:
                return ("FAIL", f"the gate's exit codes for a wrong and a right colon form ({direction}) are {codes}, expected [1, 0]")
    return ("PASS", "colon form: half-width after Chinese and full-width in English are reported by both checkers; "
                    "times, scores, URLs, emoticons, a kept code span and official ability text are not; "
                    "every checklist regex matches each of its examples; every table row has the header's cells")


def _t_prepare_prints_pack() -> tuple[str, str]:
    """prepare (plain output) ends with the pack itself, byte for byte.

    The agent used to get only the pack's path and spent a second step opening
    the file. --json stays machine-only: nothing but the envelope on stdout.
    """
    with tempfile.TemporaryDirectory() as td:
        repo, env = _fresh_repo(td)
        src = repo / "chat_source.md"
        src.write_text("gg wp, that GN deck is nuts\n", encoding="utf-8")
        for extra in ([], ["--lite"]):
            r = _run(repo, ["prepare", str(src), "--direction", "encn", *extra], env)
            if r.returncode != 0:
                return ("FAIL", f"prepare {' '.join(extra)} exit {r.returncode}: {r.stdout[-200:]}")
            pack = (repo / "chat_source.pack.md").read_text(encoding="utf-8")
            if not r.stdout.endswith(pack):
                return ("FAIL", f"prepare {' '.join(extra)} output does not end with the pack")
            if r.stdout.count("# Gwent Translation Pack") != 1:
                return ("FAIL", f"prepare {' '.join(extra)} prints the pack more than once")
        r = _run(repo, ["prepare", str(src), "--direction", "encn", "--json"], env)
        try:
            envelope = json.loads(r.stdout)
        except json.JSONDecodeError:
            return ("FAIL", "prepare --json stdout is not a bare JSON envelope")
        if "term_counts" not in envelope.get("data", {}):
            return ("FAIL", "prepare --json envelope changed")
    return ("PASS", "prepare: plain output ends with the pack (full and --lite); --json unchanged")


def _fresh_repo(td: str) -> tuple[Path, dict]:
    """A throwaway copy of the checkout plus an env whose card-db mirror is empty
    (so nothing is ever fetched): what the subprocess tests below run against."""
    import os
    repo = Path(td) / "skill"
    shutil.copytree(
        SCRIPT_DIR.parent, repo,
        ignore=shutil.ignore_patterns(".git", ".claude", ".scratch", "__pycache__", "*.pyc"),
    )
    offline_db = Path(td) / "empty-card-db"
    offline_db.mkdir()
    if not (repo / "references" / "card_names_4lang.json").exists():
        raise RuntimeError("card DB missing in this checkout — build first (or run install.sh)")
    return repo, {**os.environ, "GWENT_CARD_DB": str(offline_db)}


def _run(repo: Path, args_: list[str], env: dict):
    return run_utf8([sys.executable, str(repo / "scripts" / "translate.py"), *args_],
                    timeout=300, env=env, cwd=str(repo))


def _t_pack_lists_every_ambiguous() -> tuple[str, str]:
    """The pack's ambiguous-names section lists every ambiguous base of the source.

    pre's JSON kept the first 5 of each list while finish enforces the complete
    lock: on a card-heavy article the agent translated base names it never saw
    candidates for, and was blocked for exactly those."""
    names = ["Geralt", "Regis", "Triss", "Yennefer", "Zoltan", "Ciri", "Leo"]
    with tempfile.TemporaryDirectory() as td:
        repo, env = _fresh_repo(td)
        src = repo / "bases.md"
        src.write_text(", ".join(names) + " are all good cards.\n", encoding="utf-8")
        r = _run(repo, ["prepare", str(src), "--direction", "encn", "--json"], env)
        if r.returncode != 0:
            return ("FAIL", f"prepare exit {r.returncode}: {r.stdout[-200:]}")
        lock = json.loads((repo / "bases.lock.json").read_text(encoding="utf-8"))
        ambiguous = [t for t, info in lock["terms"].items() if info.get("status") == "ambiguous"]
        if len(ambiguous) < 6:
            return ("FAIL", f"sample no longer yields 6+ ambiguous bases (got {len(ambiguous)})")
        section = (repo / "bases.pack.md").read_text(encoding="utf-8")
        section = section.split("## [COPY] Ambiguous Names", 1)[1].split("\n## ", 1)[0]
        missing = [t for t in ambiguous if f"- **{t}**" not in section]
        if missing:
            return ("FAIL", f"pack lists {len(ambiguous) - len(missing)} of {len(ambiguous)} "
                             f"ambiguous bases; missing {missing}")
    return ("PASS", f"pack lists all {len(ambiguous)} ambiguous bases of the sample (was capped at 5)")


def _t_lite_rerun_hint_keeps_lite() -> tuple[str, str]:
    """BLOCKED under --lite, the printed re-run command carries --lite.

    Copied without it, the next run is the full gate on chat content: the Phase C
    style rules and learn.py run, and the repair baseline changes mode."""
    with tempfile.TemporaryDirectory() as td:
        repo, env = _fresh_repo(td)
        src = repo / "chat.md"
        src.write_text("皇家谕令检索黄金孽鬼像。\n", encoding="utf-8")
        out = repo / "chat.out.md"
        out.write_text("Royal Decree finds the golden card.\n", encoding="utf-8")
        for flags, want_lite in ((["--lite"], True), ([], False)):
            r = _run(repo, ["finish", str(out), "--source", str(src), "--direction", "cnen", *flags], env)
            if r.returncode == 0:
                return ("FAIL", "sample no longer blocked; the test needs a wrong rendering")
            last = r.stdout.strip().splitlines()[-1]
            if last.rstrip().endswith("--lite") != want_lite:
                return ("FAIL", f"finish {' '.join(flags) or '(full)'}: re-run hint is {last[-40:]!r}")
    return ("PASS", "BLOCKED re-run hint: --lite kept under finish --lite, absent in the full gate")


def _t_finish_prints_every_violation() -> tuple[str, str]:
    """BLOCKED output lists every violation, not the first 20 — and stops at a cap.

    A truncated list sends the agent back for `--json` before it can fix the
    rest; an uncapped one buries the re-run command under hundreds of lines
    when a long text was not translated at all."""
    cards = json.loads((SCRIPT_DIR.parent / "references" / "card_names_4lang.json")
                       .read_text(encoding="utf-8"))
    names: list[str] = []
    for info in cards.values():
        en = info["en"]
        if ":" not in en and en not in names and len(names) < 90:
            names.append(en)
    cap = translate.VIOLATIONS_PRINT_CAP
    if cap <= 20:
        return ("FAIL", f"the print cap ({cap}) is back at or below the old 20")
    with tempfile.TemporaryDirectory() as td:
        repo, env = _fresh_repo(td)
        src, out = repo / "many.md", repo / "many.out.md"
        for count, capped in ((30, False), (90, True)):
            src.write_text(", ".join(names[:count]) + " are all cards.\n", encoding="utf-8")
            out.write_text("这些都是卡。\n", encoding="utf-8")
            (repo / "many.gate.json").unlink(missing_ok=True)
            r = _run(repo, ["finish", str(out), "--source", str(src), "--direction", "encn"], env)
            if r.returncode == 0:
                return ("FAIL", f"sample of {count} cards is no longer blocked")
            total = re.search(r"Violations \((\d+) total", r.stdout)
            printed = sum(1 for line in r.stdout.splitlines() if line.startswith("   - ["))
            if not total or int(total.group(1)) <= 20:
                return ("FAIL", f"sample yields too few violations to test the cap: {total.group(1) if total else None}")
            if capped:
                if not (int(total.group(1)) > cap and printed == cap and "showing" in r.stdout):
                    return ("FAIL", f"{total.group(1) if total else '?'} violations: printed {printed}, cap {cap}")
                if not r.stdout.rstrip().endswith("--direction encn"):
                    return ("FAIL", "the re-run command is no longer the last line of a capped output")
            elif printed != int(total.group(1)) or "showing" in r.stdout:
                return ("FAIL", f"printed {printed} of {total.group(1)} violations below the cap")
    return ("PASS", f"BLOCKED output lists every violation up to {cap} and says so beyond that "
                     "(was capped at 20)")


def _t_lookup_card_db() -> tuple[str, str]:
    """lookup.py must search the 1381-card DB (plain card names live ONLY there).

    The markdown reference tables carry terms/slang/keywords but not plain card
    names; without the card-DB search a lookup for a plain card name finds
    nothing — which made the "look up suspicious proper nouns" rule weaker than
    advertised (flash's table-first fallback and lite's term rule both lean on it).
    """
    if not (SCRIPT_DIR.parent / "references" / "card_names_4lang.json").exists():
        return ("FAIL", "card DB missing in this checkout — build first: "
                "python3 scripts/build_card_names_reference.py --src ~/gwent-card-db "
                "(or run install.sh)")

    def lookup(q: str, *extra: str) -> dict:
        r = run_utf8(
            [sys.executable, str(SCRIPT_DIR / "lookup.py"), q, "--json", *extra],
            timeout=60)
        return json.loads(r.stdout)

    exact = lookup("Villentretenmerth")
    cards = [x for x in exact["data"]["results"] if x["file"] == "card_names_4lang.json"]
    if exact["exit_code"] != 0 or not cards:
        return ("FAIL", "exact EN card name not found in card DB")
    if cards[0]["row"].get("cn") != "维伦特瑞坦梅斯":
        return ("FAIL", f"wrong CN rendering: {cards[0]['row'].get('cn')}")

    cn = lookup("希里")
    cards = [x for x in cn["data"]["results"] if x["file"] == "card_names_4lang.json"]
    if not cards or cards[0]["score"] != 1.0 or cards[0]["row"].get("en") != "Ciri":
        return ("FAIL", "CN query did not exact-match Ciri in card DB")
    # merged sources: a CN query must hit BOTH the md tables and the card DB
    if not any(x["file"] == "ambiguous_names.md" for x in cn["data"]["results"]):
        return ("FAIL", "card DB hits crowded out markdown-table hits (merge broken)")
    return ("PASS", "lookup card DB: exact EN + CN queries hit the 1381-card corpus, md+DB merged")


def _t_lookup_shows_what_it_finds() -> tuple[str, str]:
    """Every cell of a row lookup.py printed is shown: both sides of a pair and what else the row says.

    A reference file holds several tables with different columns; the deck names of
    competitive_terms.md sit under `english_deck_name / community_chinese`. The
    plain layout used to be chosen by file alone and to read one table's columns:
    of 887 rows with 2825 cells, 613 cells were left out — 102 rows came back as
    a bare file name, 103 lost one side of a pair, and explanatory columns
    (slang_map's `literal_forbidden`, a pitfall's `severity`, a keyword's
    `faction`...) were dropped. The list of searched files is pinned here too: a
    file dropped from it is no longer searched, and would also drop out of the
    check below.
    """
    import lookup
    from _shared import parse_markdown_table

    ref_dir = SCRIPT_DIR.parent / "references"
    if lookup.REFERENCE_FILES != (
            "terminology_map.md", "reverse_terminology_map.md", "card_overrides.md", "keywords_map.md",
            "competitive_terms.md", "ambiguous_names.md", "category_map.md", "correction_guide.md",
            "common_pitfalls.md", "style_fingerprint.md", "version_map.md", "cn_fuzzy_fixes.md",
            "slang_map.md"):
        return ("FAIL", "the list of files lookup.py searches changed — update this test with it if intended")
    missing = [f for f in lookup.REFERENCE_FILES if not (ref_dir / f).exists()]
    if missing:
        return ("FAIL", f"lookup.py searches files that do not exist: {missing}")
    # A cell that only says "nothing here" (a dash) need not be shown.
    placeholders = {"", "—", "–", "-"}
    hidden, rows = [], 0
    for fname in lookup.REFERENCE_FILES:
        for row in parse_markdown_table((ref_dir / fname).read_text(encoding="utf-8"), min_columns=1):
            rows += 1
            shown = "\n".join(lookup.format_result(
                {"file": fname, "value": "", "row": row, "score": 1.0, "field": ""}).splitlines()[1:])
            for column, cell in row.items():
                if (not column.startswith("_") and str(cell).strip() not in placeholders
                        and str(cell) not in shown):
                    hidden.append(f"{fname}: {column} = {str(cell)[:30]}")
    if hidden:
        return ("FAIL", f"lookup.py leaves out {len(hidden)} cells of the rows it found, e.g. {hidden[:4]}")
    if rows < 800:
        return ("FAIL", f"only {rows} reference rows checked — the tables were not read")

    # Through the command: a query taken from one side of a row brings back the other side.
    # The row is the first whose query side occurs in no other row of its file, so the
    # hit cannot be answered by some other table.
    def unique_row(fname: str, query_side: str, *columns: str) -> dict:
        table = parse_markdown_table((ref_dir / fname).read_text(encoding="utf-8"), min_columns=1)

        def text_of(row: dict) -> str:
            return " ".join(str(v) for k, v in row.items() if not k.startswith("_"))

        for row in table:
            if row.get(query_side) and all(c in row for c in columns) \
                    and sum(row[query_side] in text_of(other) for other in table) == 1:
                return row
        return {}

    for fname, query_side, other_side, columns in (
            ("competitive_terms.md", "community_chinese", "english_deck_name",
             ("english_deck_name", "community_chinese")),
            ("common_pitfalls.md", "wrong", "correct", ("severity", "wrong", "correct"))):
        row = unique_row(fname, query_side, *columns)
        if not row:
            return ("FAIL", f"no row in {fname} whose {query_side} occurs once — nothing to look up")
        r = run_utf8([sys.executable, "-B", str(SCRIPT_DIR / "lookup.py"), row[query_side], "--plain"],
                     timeout=60)
        if r.returncode != 0 or row[other_side] not in r.stdout:
            return ("FAIL", f"lookup.py {row[query_side]!r} --plain did not bring back "
                            f"{row[other_side]!r} from {fname}: exit {r.returncode} {r.stdout[-200:]}")
    return ("PASS", "lookup output: every printed row shows all of its cells (deck names, forbidden literals "
                     "included); the searched files are the pinned 13")


def _t_repair_tracking() -> tuple[str, str]:
    """finish repair-regression tracking: baseline -> REGRESS across renamed
    output -> PASS clears the baseline.

    The strict-subset borrow (llm-translation-poc): a sloppy repair that fixes
    some violations while introducing new ones must be VISIBLE, and the
    baseline must key on the SOURCE so round 2 saved under a new filename is
    still tracked."""
    source_md = "Ciri and Scorch are strong. Iorveth sees play.\n"
    with tempfile.TemporaryDirectory() as td:
        repo, env = _fresh_repo(td)
        src = repo / "repair_source.md"
        src.write_text(source_md, encoding="utf-8")

        def run(args_):
            return _run(repo, args_, env)

        if run(["prepare", str(src), "--direction", "encn"]).returncode != 0:
            return ("FAIL", "prepare failed")
        # R1: everything untranslated -> BLOCKED, baseline written
        bad1 = repo / "r1.md"
        bad1.write_text("这张卡很强。\n", encoding="utf-8")
        r = run(["finish", str(bad1), "--source", str(src), "--direction", "encn", "--json"])
        d1 = json.loads(r.stdout)["data"]
        if not d1["blocked"] or d1["repair_tracking"] is not None:
            return ("FAIL", f"R1 must BLOCK with no tracking: {d1.get('violations_total')}")
        if not (repo / "repair_source.gate.json").exists():
            return ("FAIL", "R1 did not write the gate baseline")
        # R2: fixed two names but introduced a new untranslated one -> REGRESS
        bad2 = repo / "r2.md"
        bad2.write_text("希里和烧灼都很强。Vernon Roche 很强。\n", encoding="utf-8")
        r = run(["finish", str(bad2), "--source", str(src), "--direction", "encn", "--json"])
        t = json.loads(r.stdout)["data"]["repair_tracking"]
        if not t or t["regressed_count"] < 1 or t["fixed_count"] < 1:
            return ("FAIL", f"R2 must show fixed+regressed across renamed file: {t}")
        # R3: fully correct -> PASS, baseline cleared
        good = repo / "r3.md"
        good.write_text("希里和烧灼都很强。伊欧菲斯能上场。\n", encoding="utf-8")
        r = run(["finish", str(good), "--source", str(src), "--direction", "encn", "--json"])
        d3 = json.loads(r.stdout)["data"]
        if d3["blocked"] or (repo / "repair_source.gate.json").exists():
            return ("FAIL", "R3 must PASS and clear the gate baseline")
    return ("PASS", "repair tracking: baseline -> REGRESS (renamed file) -> PASS clears")


def _t_new_format_checks() -> tuple[str, str]:
    """Source-aware structural checks: protected tokens (URL/code), bold total
    loss, severe omission; empty translation without a source."""
    from check_translation import check_translation
    src = ("Geralt: Igni costs 12 provisions. See https://example.com/a and `Deploy:`.\n"
           "\n**Balance** changed twice.\n\nLine three content here.\nLine four content here.\n")
    lossy = "这张卡很强，没提任何东西。"
    issues, _ = check_translation(lossy, direction="encn", source_text=src)
    cats = {i.split(":")[0] for i in issues}
    for need in ("protected token", "format", "completeness"):
        if need not in cats:
            return ("FAIL", f"lossy translation missed {need}: {sorted(cats)}")
    empty_issues, _ = check_translation("   \n", direction="encn")
    if not any(i.startswith("empty:") for i in empty_issues):
        return ("FAIL", f"empty translation not flagged: {empty_issues}")
    return ("PASS", "format checks: protected token / bold loss / omission / empty all fire")


def _t_block_encn() -> tuple[str, str]:
    wrong = _enforce("Ciri and Scorch are strong.", "这张卡很强，没提任何卡名。", "encn")
    right = _enforce("Ciri and Scorch are strong.", "希里和烧灼都很强。", "encn")
    flagged_wrong = [v["term"].lower() for v in wrong["violations"]
                     if v["term"].lower() in ("ciri", "scorch")]
    flagged_right = [v["term"].lower() for v in right["violations"]
                     if v["term"].lower() in ("ciri", "scorch")]
    if not flagged_wrong:
        return ("FAIL", "encn: missing official CN not blocked")
    if flagged_right:
        return ("FAIL", f"encn: correct CN falsely blocked: {flagged_right}")
    return ("PASS", "encn block: missing->BLOCKED, correct->PASS")


def _t_block_cnen() -> tuple[str, str]:
    wrong = _enforce("希里与烧灼是核心卡。", "This output drops every card name.", "cnen")
    right = _enforce("希里与烧灼是核心卡。", "Ciri and Scorch are core cards.", "cnen")
    flagged_wrong = [v["term"] for v in wrong["violations"]
                     if v["term"] in ("希里", "烧灼")]
    flagged_right = [v["term"] for v in right["violations"]
                     if v["term"] in ("希里", "烧灼")]
    if not flagged_wrong:
        return ("FAIL", "cnen: missing official EN not blocked")
    if flagged_right:
        return ("FAIL", f"cnen: correct EN falsely blocked: {flagged_right}")
    return ("PASS", "cnen block: missing->BLOCKED, correct->PASS")


def _t_cnen_inflection() -> tuple[str, str]:
    """CN->EN: a regular inflection of the locked official English is that term.

    The lock holds the dictionary form (brick, tutor). Natural English writes
    "it bricks"; a whole-word match on the base form blocked it, which cost a
    repair round and pushed the agent toward stilted English.
    """
    source = "没检索就会卡手。"
    natural = _enforce(source, "It bricks without a tutor.", "cnen")
    stuck = [v["term"] for v in natural["violations"] if v["term"] in ("卡手", "检索")]
    if stuck:
        return ("FAIL", f"cnen: regular inflection blocked as a missing term: {stuck}")
    wrong = _enforce(source, "It gets stuck without a tutor.", "cnen")
    if not [v for v in wrong["violations"] if v["term"] == "卡手"]:
        return ("FAIL", "cnen: a wrong rendering of 卡手 is no longer blocked")
    # Everywhere else the whole-word match stays: the flag is opt-in per call.
    plain = count_occurrences("it bricks", ["brick"])
    inflected = count_occurrences("it bricks", ["brick"], inflect=True)
    if (plain, inflected) != (0, 1):
        return ("FAIL", f"count_occurrences: plain={plain} inflected={inflected}, want 0 and 1")
    # The ending rules shape by shape. "Rejects" are other words the endings
    # must not turn the target into (a system-dictionary scan of every single-word
    # CN->EN lock target found exactly stat / unit / rat).
    accepts = [("spied", "spy"), ("seized", "seize"), ("passes", "pass"), ("boxes", "box"),
               ("changed", "change"), ("two royal decrees", "royal decree"),
               ("echoes", "echo"), ("ratios", "ratio")]
    rejects = [("states", "stat"), ("stated", "stat"), ("united", "unit"), ("unites", "unit"),
               ("rating", "rat"), ("rates", "rat"), ("battle stations", "battle stations!"),
               ("brain", "rain")]
    for text, target in accepts:
        if count_occurrences(text, [target], inflect=True) != 1:
            return ("FAIL", f"inflection: {target!r} is not accepted in {text!r}")
    for text, target in rejects:
        if count_occurrences(text, [target], inflect=True) != 0:
            return ("FAIL", f"inflection: {target!r} is wrongly matched in {text!r}")
    return ("PASS", "cnen lock: inflected official English passes (bricks); a wrong "
                     "rendering still blocks; other words are not matched; whole-word match "
                     "unchanged elsewhere")


def _t_cnen_false_blocks() -> tuple[str, str]:
    """CN->EN: three ways the gate blocked correct English (user's rulings,
    2026-12-21).

    1. A wrong->correct entry (迪迦 -> 辛迪加) fired wherever the old name
       occurred, so every deck nickname ending in 迪迦 asked for Syndicate.
       It fires only where the old name stands on its own now.
    2. An English key ending with a faction abbreviation (jackpot sy,
       knights nr) was demanded as written; natural English (Knights is
       strong, Skellige Alchemy) was blocked. The name before the
       abbreviation is accepted beside the key.
    3. The fuzzy pass took a known name and one more character for a card one
       character longer (吸血鬼是 ~ 吸血鬼女, 鹰身女妖很 ~ 鹰身女妖蛋). Such a
       window is the known name running on into the text; a typo elsewhere in
       a card name is still found.
    """
    ta = TermAuthority()
    # 1. The correction fires where 迪迦 stands on its own, not inside a name.
    terms = {r["term"] for r in ta.get_all_for_text_cn("大奖迪迦和火誓者迪迦都很强。")}
    if "迪迦" in terms:
        return ("FAIL", "cnen: 迪迦 inside deck nicknames is still taken for the faction nickname")
    alone = {r["term"]: r for r in ta.get_all_for_text_cn("迪迦很强。")}
    if (alone.get("迪迦") or {}).get("canonical_en") != "Syndicate":
        return ("FAIL", f"cnen: a standalone 迪迦 no longer resolves to Syndicate: {alone.get('迪迦')}")
    for source, translation in (("大奖迪迦很强。", "Jackpot SY is a strong deck."),
                                ("罪行迪迦很强。", "Crimes is strong.")):
        left = _gate(source, translation, "cnen")
        if left:
            return ("FAIL", f"cnen: {source!r} is blocked with {translation!r}: {left}")
    left = _gate("迪迦很强。", "SY is strong.", "cnen")
    if left != ["迪迦 -> Syndicate"]:
        return ("FAIL", f"cnen: a standalone 迪迦 is no longer locked to Syndicate: {left}")
    # 2. The name before a faction abbreviation satisfies the key. One sentence
    #    for each of the six abbreviations: nr, sk, sy here, ng, st, mo below.
    entry = _lock_from("骑士北这个版本很强。", "cnen")["terms"].get("骑士北")
    if not entry or entry.get("aliases") != ["knights"]:
        return ("FAIL", f"cnen: the lock does not list the name before the abbreviation: {entry}")
    for source, translation in (("骑士北这个版本很强。", "Knights is strong this patch."),
                                ("骑士北这个版本很强。", "Northern Realms Knights is strong this patch."),
                                ("骑士北这个版本很强。", "Knights NR is strong this patch."),
                                ("炼金岛这个版本很强。", "Skellige Alchemy is strong this patch."),
                                ("炼金迪迦这个版本很强。", "Syndicate Alchemy is strong this patch."),
                                ("攻城北这个版本很强。", "Siege is strong this patch."),
                                ("间谍帝这个版本很强。", "Spy is strong this patch."),
                                ("和谐松这个版本很强。", "Harmony is strong this patch."),
                                ("成长怪这个版本很强。", "Thrive is strong this patch.")):
        left = _gate(source, translation, "cnen")
        if left:
            return ("FAIL", f"cnen: natural English blocked for {source!r}: {left}")
    for source, want in (("骑士北这个版本很强。", ["骑士北 -> knights nr"]),
                         ("炼金岛这个版本很强。", ["炼金岛 -> alchemy sk"])):
        left = _gate(source, "Whatever deck is strong.", "cnen")
        if left != want:
            return ("FAIL", f"cnen: {source!r} is no longer locked: {left}")
    if _gate("Knights NR is strong this patch.", "骑士北这个版本很强。", "encn"):
        return ("FAIL", "encn: Knights NR no longer takes 骑士北")
    # Only a single key gets its stem. 互口岛 is a collision that holds the
    # legacy alias "armor sk" beside Armor abuse: the bare word armor is no
    # name for the deck.
    left = [v for v in _gate("互口岛这个版本很弱。", "Armor is weak this patch.", "cnen") if v.startswith("互口岛")]
    if left != ["互口岛 -> Armor abuse / armor sk / armor spam / Armor Exploit deck"]:
        return ("FAIL", f"cnen: 互口岛 with the bare word armor: {left}")
    # 3. A known name and one more character is not a card.
    for text in ("吸血鬼是这套卡组的核心。", "鹰身女妖很多。"):
        fuzzy = [r for r in ta.get_all_for_text_cn(text) if r["match_type"] == "cn_fuzzy"]
        if fuzzy:
            return ("FAIL", f"cnen: prose after a known name is still taken for a card: {fuzzy}")
    for source, translation in (("吸血鬼是这套卡组的核心。", "Vampires are the core of this deck."),
                                ("鹰身女妖很多。", "There are many Harpies."),
                                ("吸血鬼女是张好卡。", "Alp is a good card."),
                                ("吸血女女是张好卡。", "Alp is a good card.")):
        left = _gate(source, translation, "cnen")
        if left:
            return ("FAIL", f"cnen: {source!r} is blocked with {translation!r}: {left}")
    if not _gate("吸血女女是张好卡。", "Whatever card is good.", "cnen"):
        return ("FAIL", "cnen: a misspelt 吸血鬼女 is no longer locked")
    # Read as decided, for every known name: a window that is a known name and
    # one more character is no card, whichever card it is near. Ordinary prose
    # after a deck name passes, and a card name misspelt into that shape
    # (炼金术士 as 炼金岛士) is no longer found by the fuzzy pass — the sentence
    # is still held by the known name's own lock.
    for source, translation in (("骑士北从此崛起。", "Knights NR has been on the rise since then."),
                                ("法师北会赢。", "Mages NR will win."),
                                ("精灵松知道的人不多。", "Not many know the Elves deck."),
                                ("攻城北援军到了。", "The Siege NR reinforcements have arrived.")):
        left = _gate(source, translation, "cnen")
        if left:
            return ("FAIL", f"cnen: prose after a deck name is taken for a card: {source!r}: {left}")
    if [r for r in ta.get_all_for_text_cn("炼金岛士是张好卡。") if r["match_type"] == "cn_fuzzy"]:
        return ("FAIL", "cnen: 炼金岛士 is taken for a card again; a known name and one more character is no card")
    left = _gate("炼金岛士是张好卡。", "Whatever card is good.", "cnen")
    if left != ["炼金岛 -> alchemy sk"]:
        return ("FAIL", f"cnen: the known name inside 炼金岛士 no longer holds the sentence: {left}")
    return ("PASS", "cnen: a correction fires only where the old name stands alone; a faction key "
                    "takes the name before the abbreviation; a known name and one more character "
                    "is no card")


def _t_pack_and_gate_agree_on_collisions() -> tuple[str, str]:
    """CN->EN collisions: every English form the pack lists is one the gate takes.

    The pack says "take any of these". It listed each side of a slashed candidate
    (cost) while the gate matched the candidates as whole strings only, so
    following the pack was blocked — on 人口, the most common collision. Both
    read one shared list now, and the gate accepts regular inflections."""
    source = "这套卡组还剩十五点人口，人口不够用，孽鬼跳松和罪行卡组都很强。"
    lock = _lock_from(source, "cnen")
    collisions = {t: info for t, info in lock["terms"].items()
                  if info.get("status") == "ambiguous" and info.get("variants")}
    if "人口" not in collisions:
        return ("FAIL", "人口 is no longer a collision in the lock; the sample needs it")
    for term, info in collisions.items():
        for form in candidate_english(info["variants"]):
            res = _enforce(source, f"We are talking about {form} here.", "cnen")
            if [v for v in res["violations"] if v["term"] == term]:
                return ("FAIL", f"the gate rejects {form!r} for {term!r}, a form the pack lists")
    if [v for v in _enforce(source, "We have 15 provisions left.", "cnen")["violations"] if v["term"] == "人口"]:
        return ("FAIL", "the gate rejects the natural plural 'provisions' for 人口")
    pre = {"term_authority": {"locked_terms": [], "pending_terms": [], "ambiguous_terms": [
        {"extracted": t, "canonical_en": info.get("canonical_en", t), "variants": info["variants"]}
        for t, info in collisions.items()]}, "lock_path": None}
    pack = translate.build_pack(Path("source.md"), "cnen", pre, True)
    for term, info in collisions.items():
        line = f"- **{term}** — " + " / ".join(candidate_english(info["variants"]))
        if line not in pack:
            return ("FAIL", f"the pack does not list the gate's forms for {term!r}: {line!r}")
    return ("PASS", f"cnen collisions: for {len(collisions)} names the pack lists exactly the forms "
                     "the gate takes (slashed sides split, plurals accepted)")


def _t_pack_skips_repeated_cards_and_empty_advice() -> tuple[str, str]:
    """The card quick reference repeats no card the lock table shows, and the
    "prepare already looked everything up" hint is not printed when the lock
    failed to build (the very next lines then say the table is empty)."""
    pre = {"term_authority": {"locked_terms": [], "pending_terms": [], "ambiguous_terms": []},
           "lock_path": None,
           "card_references": [{"english": "Geralt: Igni", "chinese": "杰洛特：伊格尼法印"},
                               {"english": "Nekker", "chinese": "孽鬼"}]}
    locked = {"term_authority": {**pre["term_authority"], "locked_terms": [
        {"canonical_en": "Geralt: Igni", "chinese": "杰洛特：伊格尼法印"},
        {"canonical_en": "tutor", "chinese": "检索"}]}}
    pack = translate.build_pack(Path("source.md"), "encn", {**pre, **locked}, True)
    halves = pack.split("## [COPY] Card Name Quick Reference", 1)
    if len(halves) != 2:
        return ("FAIL", "the quick reference is gone although one card is in no other section")
    if "Geralt: Igni" in halves[1].split("\n## ", 1)[0]:
        return ("FAIL", "a card the lock table already shows is repeated in the quick reference")
    if "Nekker" not in halves[1].split("\n## ", 1)[0]:
        return ("FAIL", "the card that is only in the quick reference was dropped")
    if "已把全篇查过一遍" not in pack:
        return ("FAIL", "the lookup hint is missing from a healthy pack")
    degraded = translate.build_pack(Path("source.md"), "encn", locked, False)
    if "已把全篇查过一遍" in degraded:
        return ("FAIL", "a pack whose lock failed to build claims everything was looked up")
    return ("PASS", "pack: the quick reference holds only cards no other section shows; the lookup "
                     "hint is withheld when the lock failed to build")


def _gate(source: str, translation: str, direction: str) -> list[str]:
    """Violations of the full term gate for one (source, translation) pair, as
    `term -> expected` strings; empty means PASS."""
    res = _enforce(source, translation, direction)
    return [f"{v['term']} -> {v.get('expected_official')}" for v in res["violations"]]


def _guard(source: str, translation: str, direction: str, lite: bool = False) -> tuple[int, list[str]]:
    """The real gate for one (source, translation) pair — completeness_guard
    with the lock it builds from the source: its exit code and every issue
    and term violation it reports, as ``[check] text``. 0 and [] is a PASS."""
    with tempfile.TemporaryDirectory() as td:
        src, out = Path(td) / "source.md", Path(td) / "translated.txt"
        src.write_text(source + "\n", encoding="utf-8")
        out.write_text(translation + "\n", encoding="utf-8")
        r = run_utf8([sys.executable, "-B", str(SCRIPT_DIR / "completeness_guard.py"), str(out),
                      "--source", str(src), "--direction", direction, "--json", "--verbose-terms"]
                     + (["--lite"] if lite else []), timeout=120)
        lines: list[str] = []
        for check in json.loads(r.stdout)["data"]["checks"]:
            for item in (check.get("issues") or []) + (check.get("violations") or []):
                text = item.get("message") or f"{item.get('term')} -> {item.get('expected_official')}"
                lines.append(f"[{check['name']}] {text}")
        return r.returncode, lines


def _t_single_char_official_cn() -> tuple[str, str]:
    """EN->CN: a one-character official Chinese (rain → 雨) can be satisfied.

    The counter skipped such targets as too noisy, so the count was 0 whatever
    the translation said: every article that mentioned Rain (下雨岛) was blocked
    on `rain`, with nothing to fix."""
    def rain_violations(translation: str) -> list[str]:
        return [v for v in _gate("Rain is cool this patch.", translation, "encn")
                if v.lower().startswith("rain")]

    if rain_violations("下雨的构筑不酷。"):
        return ("FAIL", f"rain → 雨: 雨 inside 下雨 is still blocked: {rain_violations('下雨的构筑不酷。')}")
    if not rain_violations("这套很酷。"):
        return ("FAIL", "rain → 雨: a translation without 雨 is no longer blocked")
    # The counter itself: a one-character target is absent or present, never skipped.
    if (count_occurrences("召唤一只羊。", ["牛"]), count_occurrences("召唤一头牛。", ["牛"])) != (0, 1):
        return ("FAIL", "single-character CN target is still skipped by the counter")
    return ("PASS", "single-character official CN: counted as a substring (雨 in 下雨岛 passes, "
                     "its absence still blocks)")


def _t_names_are_looked_up() -> tuple[str, str]:
    """EN->CN extraction: card and deck names are looked up in the table, not
    guessed from the shape of the sentence.

    The phrase extractors guess a name from capitalization, and a guess is
    only as good as its pattern: each run was taken greedily from its first
    word ("Because Brokilon Sentinel" -> "Because Brokilon", "Call of Harmony
    a"), a hyphen ended a word ("Half-Elf Hunter" -> "Elf Hunter"), a function
    word could not precede a colon ("Temple of Melitele: Congregation" ->
    "Melitele: Congregation"). The name itself was not locked and the words
    inside it were, so a translation that carried the official Chinese was
    blocked. A lookup is a membership test: a name is found wherever it sits,
    however the sentence continues and over a line break, and nothing that is
    not in the table can be found.

    Deck names follow the user's ruling (term_decisions 2026-12-19). A short
    nickname — every word capitalized, or only deck / decks in lowercase — is
    locked wherever it sits. A descriptive name, one carrying a lowercase
    word, is the article's own wording and is not locked. Either way the cards
    named inside a deck name are not locked on their own, unless the card is
    also mentioned on its own."""
    ta = TermAuthority()

    def locked(text: str) -> dict[str, str]:
        return {r["canonical_en"]: r["cn"] for r in ta.get_all_for_text(text)}

    cards = ("Brokilon Sentinel", "Inspired Zeal", "Call of Harmony", "Half-Elf Hunter",
             "Alzur's Double-Cross", "Temple of Melitele: Congregation")
    text = ("Because Brokilon Sentinel is strong, NR | Inspired Zeal Viraxas (a.k.a. Homelander). "
            "I like Call of Harmony a lot. Half-Elf Hunter and Alzur’s Double-Cross saw play. "
            "Temple of Melitele: Congregation is the deck.")
    got = locked(text)
    for card in cards:
        if got.get(card) != ta.resolve(card)["cn"]:
            return ("FAIL", f"the card {card!r} is not locked with its official Chinese "
                            f"(got {got.get(card)!r})")
    if "inspired" in {k.lower() for k in got}:
        return ("FAIL", "inspired is still locked on its own although every occurrence "
                        "sits inside the locked name Inspired Zeal")
    if locked("I won with Brokilon\nSentinel on the ladder.").get("Brokilon Sentinel") != ta.resolve("Brokilon Sentinel")["cn"]:
        return ("FAIL", "a card name split by a line break is no longer found")
    # The nine cards main blocked when their official Chinese was copied, each
    # gated on its own: a stray lock inside one name must not be satisfied by
    # the Chinese of another sentence. And the name is the whole lock.
    for card in ("Alzur's Double-Cross", "Avallac'h: Sage", "Call of Harmony", "Dandelion: Poet",
                 "Half-Elf Hunter", "Shupe: Mage", "Temple of Melitele: Congregation",
                 "Terror Crew Axe-wielder", "Toussaintois Knight-Errant"):
        source = f"I like {card} a lot."
        if set(locked(source)) != {card}:
            return ("FAIL", f"{card!r} is not locked whole: {sorted(locked(source))}")
        violations = _gate(source, f"我很喜欢{ta.resolve(card)['cn']}。", "encn")
        if violations:
            return ("FAIL", f"the official Chinese of {card!r} is blocked on its own: {violations}")
    # A hyphen is written several ways, and a line break may be the only thing
    # the old extractors could not cross: only the lookup finds these. (With a
    # typographic dash, "Half-Elf Hunter" is still found by the old matching,
    # so it would not show whether the lookup accepts the dash.)
    for source, name in (("I like Half-Elf\nHunter a lot.", "Half-Elf Hunter"),
                         ("I like Alzur\u2019s Double\u2013Cross a lot.", "Alzur's Double-Cross")):
        if set(locked(source)) != {name}:
            return ("FAIL", f"a name with a line break or a typographic dash is not locked whole: "
                            f"{source!r}: {sorted(locked(source))}")
    # An ambiguous base name is a name too: the words inside it are not locked
    # on their own ("treant" in "Because Treant Mantis").
    for source, name in (("Because Treant Mantis is strong.", "Treant Mantis"),
                         ("Because Gigascorpion Decoction is strong.", "Gigascorpion Decoction")):
        if set(locked(source)) != {name}:
            return ("FAIL", f"words inside the ambiguous name {name!r} are locked on their own: "
                            f"{sorted(locked(source))}")

    # A short nickname is locked wherever it sits; the card named inside it
    # ("Lippy" in "Lippy decks") is not locked on its own.
    short = locked("Because Cache Scenario is strong, I faced the Eist Warriors build and two Lippy decks.")
    for nickname, cn in (("Cache Scenario", "剧情黑市"), ("Eist Warriors", "埃斯特征战"), ("Lippy decks", "现冥卡组")):
        if short.get(nickname) != cn:
            return ("FAIL", f"the short deck nickname {nickname!r} is not locked (got {short.get(nickname)!r})")
    if "Lippy Gudmund" in short:
        return ("FAIL", "the card inside the nickname Lippy decks is locked on its own")

    # A descriptive name is not locked, and neither are the cards inside it.
    descriptive = locked("Blaze of Glory Eist Warriors and Traps with Mahakam Horn are strong.")
    for name in ("Blaze of Glory Eist Warriors", "Traps with Mahakam Horn", "Eist Warriors", "Mahakam Horn"):
        if name in descriptive:
            return ("FAIL", f"{name!r} is locked although it only occurs inside a descriptive deck name")
    # Mentioned on its own next to the descriptive name, the card is locked as before.
    if "Mahakam Horn" not in locked("I played Traps with Mahakam Horn. Mahakam Horn is a good card."):
        return ("FAIL", "Mahakam Horn mentioned on its own next to the descriptive name is no longer locked")
    # The descriptive name may stand in the possessive as a whole: the cards
    # inside it are still not locked on their own. The entry used to keep the
    # 's ("Mahakam Horn's"), never lay inside its covering name, and blocked a
    # translation that named the deck without the card ("号角陷阱…").
    possessive = "Traps with Mahakam Horn's worst matchup is Soldiers."
    if locked(possessive):
        return ("FAIL", f"a descriptive name in the possessive leaves its cards locked: {sorted(locked(possessive))}")
    violations = _gate(possessive, "号角陷阱最怕的对手是士兵。", "encn")
    if violations:
        return ("FAIL", f"a translation that names the deck without the card is blocked: {violations}")
    if "Mahakam Horn" not in locked("Traps with Mahakam Horn's worst matchup is Mahakam Horn itself."):
        return ("FAIL", "Mahakam Horn mentioned on its own after the possessive is no longer locked")
    return ("PASS", "extraction: card names found wherever they sit (function words, hyphen, colon, "
                    "line break); short deck nicknames locked, descriptive names and the cards inside "
                    "them not locked")


def _t_subsume_matches_whole_words() -> tuple[str, str]:
    """EN->CN extraction: a word that only occurs inside a longer locked name
    is not locked on its own, and the check reads whole words.

    The occurrence scan removed every separator from the text before looking
    for the term, so "zeal" was also found inside "Red Haze a lot" and "rain"
    inside "train". One such coincidence anywhere in the article kept the
    subsumed word locked, and with it the false block it causes: the official
    Chinese of the long name (灼心狂热) does not count as the short one's
    (狂热), so the translation could never satisfy the leftover lock. A
    possessive is still the name ("Cleaver's Muscle" holds Cleaver); a word on
    its own next to the long name is locked as before."""
    ta = TermAuthority()

    def locked(text: str) -> set[str]:
        return {r["canonical_en"].lower() for r in ta.get_all_for_text(text)}

    for text, word in (("Inspired Zeal is strong. I love the blaze a lot, and Red Haze sees play.", "zeal"),
                       ("Torrential Rain is strong. I take the train home.", "rain"),
                       ("I won with Cleaver's Muscle.", "cleaver"),
                       ("Top SY is Lined Pockets Crimes, then Pockets Crimes.", "crime"),
                       ("Half-Elf Hunter is a good card.", "elf")):
        if word in locked(text):
            return ("FAIL", f"{word!r} is still locked although it only occurs inside a longer name: {text!r}")
    if "cleaver" not in locked("I won with Cleaver's Muscle. Cleaver is the engine."):
        return ("FAIL", "Cleaver mentioned on its own next to Cleaver's Muscle is no longer locked")
    # The name may stand in the text with its last word pluralized.
    if "golden nekker" in locked("I faced GN decks twice."):
        return ("FAIL", "the card inside the nickname is locked on its own when the text writes GN decks")
    if "crime" not in locked("SY crimes are strong this patch."):
        return ("FAIL", "the category crime is no longer locked when it is mentioned on its own")
    # A hyphen separates words in the text as it does in the name; it is no
    # glue. "Zeal-driven" is a mention of zeal, and a "-style" after a nickname
    # neither hides the nickname nor leaves the cards inside it locked.
    source = "Inspired Zeal is strong. Zeal-driven builds are fun."
    if "zeal" not in locked(source):
        return ("FAIL", "zeal mentioned on its own in Zeal-driven is no longer locked")
    violations = _gate(source, "灼心狂热很强。热情驱动的构筑很好玩。", "encn")
    if not any(v.startswith("zeal ->") for v in violations):
        return ("FAIL", f"a wrong rendering of zeal in Zeal-driven is not blocked: {violations}")
    if _gate(source, "灼心狂热很强。狂热驱动的构筑很好玩。", "encn"):
        return ("FAIL", "a correct rendering of Zeal-driven is blocked: "
                        f"{_gate(source, '灼心狂热很强。狂热驱动的构筑很好玩。', 'encn')}")
    for source, translation in (("I played a Rain Renfri Beasts-style deck.", "我玩了一套下雨野兽岛风格的卡组。"),
                                ("It is anti-Rain Renfri Beasts tech.", "这是针对下雨野兽岛的手段。")):
        violations = _gate(source, translation, "encn")
        if violations:
            return ("FAIL", f"a nickname followed by a hyphen is blocked: {source!r}: {violations}")
    # The word may stand in the text with an -s ending outside the name: "It
    # rains" is a mention of rain even though the nickname holds "Rain".
    if "rain" not in locked("Rain Renfri Beasts is strong. It rains in round three."):
        return ("FAIL", "rain mentioned with an -s ending outside the nickname is no longer locked")
    return ("PASS", "subsumption reads whole words: a coincidence inside another word or across two "
                    "no longer keeps the covered word locked; a possessive still holds the name")


def _t_every_official_card_name_passes() -> tuple[str, str]:
    """EN->CN: every official card name passes the gate when its official
    Chinese is copied verbatim.

    The whole card table is gated in one lock: each name in a sentence of its
    own ("I like … a lot." — the shape that made the old extractors greedy),
    the translation carrying the official Chinese. Nine names used to be
    blocked with nothing missing (Alzur's Double-Cross, Call of Harmony,
    Temple of Melitele: Congregation, …). Ambiguous base names are left out:
    a bare base is blocked by design until a full name is chosen
    (see _t_ambiguous_rebuild)."""
    ta = TermAuthority()
    names = sorted({(e["canonical_en"], e["cn"]) for e in ta._entries.values()
                    if e["type"] == "card" and e["cn"] and e["canonical_en"].lower() not in ta._ambiguous},
                   key=lambda x: x[0].lower())
    if len(names) < 1300:
        return ("FAIL", f"card table incomplete: {len(names)} names")
    source = "\n".join(f"I like {en} a lot." for en, _ in names)
    translation = "\n".join(f"我很喜欢{cn}。" for _, cn in names)
    violations = _gate(source, translation, "encn")
    if violations:
        return ("FAIL", f"{len(violations)} of {len(names)} official card names are blocked although the "
                        f"translation carries their official Chinese: {violations[:5]}")
    return ("PASS", f"official card names: all {len(names)} pass the gate with their official Chinese")


def _t_official_keyword_data() -> tuple[str, str]:
    """Two reference rows that made correct translations fail the gate.

    armor: the Protective Status row said 破甲, but the official bilingual card
    data pairs "Armor" with 护甲 in all 65 cards; 破甲 is the rendering of
    Exposed. CN->EN deck nicknames 互口岛 / 下雨岛 / 蛆妈 carried internal keys
    (armor abuse SK, rain deck (SK), Fruits (MO)) as their English, so natural
    English was blocked for three of the most common deck nicknames. The
    deck-name row "Lined Pockets Crimes | 宝箱罪行迪迦" (2026-12-21) made the
    gate not count 罪行迪迦 inside the variant 宝箱罪行迪迦; two more rows
    that registered a name again named a Skellige deck for Fruits Midrange
    (传统破烂岛) and Firesworn for cultist (火誓者). Later the same day the
    user ruled three more rows (2026-12-21): Siege NR is one deck spelled
    攻城北 or 围攻北, 怀柔 is the shorthand of 怀柔兼济 (Double Cross), and
    罪行迪迦 is the crime archetype as a whole — Crimes passes beside Lined
    Pockets Crimes."""
    if TermAuthority().resolve("armor")["cn"] != "护甲":
        return ("FAIL", "armor still does not resolve to 护甲")
    if _gate("Deploy: gain 2 armor.", "部署：获得2点护甲。", "encn"):
        return ("FAIL", f"correct 护甲 is blocked: {_gate('Deploy: gain 2 armor.', '部署：获得2点护甲。', 'encn')}")
    for source, translation, alias in (
            ("互口岛这个版本很弱。", "Armor abuse is weak this patch.", "armor sk is weak this patch."),
            ("下雨岛这个版本很弱。", "The Rain deck is weak this patch.", None),
            ("蛆妈这个版本很弱。", "Fruits is weak this patch.", None)):
        if _gate(source, translation, "cnen"):
            return ("FAIL", f"cnen: natural English blocked for {source!r}: {_gate(source, translation, 'cnen')}")
        if alias and _gate(source, alias, "cnen"):
            return ("FAIL", f"cnen: the registered alias stopped passing for {source!r}")
    # The English the gate asks for 互口岛 is still spelled and ordered as
    # decided on 2026-12-18, and it is asked for 互口岛 alone. The row that
    # marks Armor abuse an SK archetype in competitive_terms.md (2026-12-21)
    # registers the name a second time, and a second table only adds to the
    # entry: another order would show in what is asked, another Chinese in
    # that row would add a CN->EN lock of its own without EN->CN noticing.
    left = [v for v in _gate("互口岛这个版本很弱。", "这个版本很弱。", "cnen") if v.startswith("互口岛")]
    asked = left[0].split(" -> ", 1)[-1] if left else ""
    if asked != "Armor abuse / armor sk / armor spam / Armor Exploit deck":
        return ("FAIL", f"cnen: the English asked for 互口岛 was re-spelled or re-ordered: {left}")
    stray = sorted(cn for cn, ens in TermAuthority()._cn_to_ens.items() if "Armor abuse" in ens and cn != "互口岛")
    if stray:
        return ("FAIL", f"cnen: Armor abuse is asked for another Chinese than 互口岛: {stray}")
    # The other direction gains from the same rows: lowercase armor abuse / rain deck
    # used to be locked only as their single words (armor, rain).
    source = "The armor abuse deck and the rain deck are strong."
    if _gate(source, "互口岛和下雨岛都很强。", "encn"):
        return ("FAIL", f"encn: 互口岛 / 下雨岛 are blocked: {_gate(source, '互口岛和下雨岛都很强。', 'encn')}")
    if not [v for v in _gate(source, "互口岛和雨卡组都很强。", "encn") if v.startswith("Rain deck")]:
        return ("FAIL", "encn: rain deck is no longer locked to 下雨岛")
    # "Fruits" is the accepted English of 蛆妈 only for CN->EN. EN->CN must not
    # scan the bare word: it is an ordinary noun and the first word of a card.
    for source, translation in (
            ("Reap the fruits of your labor with this engine.", "用这个引擎收获你劳动的果实。"),
            ("fruits of ysgith is a good card.", "沼泽果实是一张好卡。")):
        if [v for v in _gate(source, translation, "encn") if v.startswith("Fruits")]:
            return ("FAIL", f"encn: bare 'fruits' is locked to the nickname: "
                            f"{_gate(source, translation, 'encn')}")
    # Capitalized, a word that names something of its own is not read as the
    # first word of a card either: "Fruits" is the nickname, "Tutor" the
    # keyword. They used to be locked to Fruits of Ysgith and Ban Ard Tutor,
    # so 蛆妈 / 果实卡组 / 检索 were blocked for not naming a card.
    for source, translation in (
            ("Fruits is strong this patch.", "蛆妈这个版本很强。"),
            ("The Fruits matchup is fine.", "果实卡组的对局没问题。"),
            ("Tutor effects got nerfed this patch.", "检索效果这个版本削了。")):
        if [v for v in _gate(source, translation, "encn") if v.split(" ->")[0] in ("Fruits", "Tutor")]:
            return ("FAIL", f"encn: {source!r} is still locked to a card: "
                            f"{_gate(source, translation, 'encn')}")
    if not [v for v in _gate("Fruits of Ysgith is a good card.", "这张卡不错。", "encn")
            if v.startswith("Fruits of Ysgith")]:
        return ("FAIL", "encn: the full card name Fruits of Ysgith is no longer locked")
    # Rows of competitive_terms.md that registered a name a second time
    # (user's rulings, 2026-12-21). A second registration leaves the entry's
    # Chinese and type as they were and adds only its aliases and
    # abbreviations to it — but its own Chinese still becomes a known name
    # and a CN->EN key, which is where each of these rows did its harm.
    ta = TermAuthority()
    # 罪行迪迦 is a deck type; the words around it only name a variant
    # (宝箱罪行迪迦, 罪行迪迦配鬼面天蛾号). The deck-name row "Lined Pockets
    # Crimes | 宝箱罪行迪迦" made the variant a longer known name, so the gate
    # did not count 罪行迪迦 inside 宝箱罪行迪迦 and blocked the user's own June
    # translation. A variant is no name of its own.
    longer = sorted(c for c in ta.cn_entries if "罪行迪迦" in c and c != "罪行迪迦")
    if longer:
        return ("FAIL", f"a variant of 罪行迪迦 is registered as a name of its own: {longer}")
    for source, translation in (
            ("Lined Pockets Crimes is strong this patch.", "宝箱罪行迪迦这个版本很强。"),
            ("Lined Pockets Crimes is strong this patch.", "宝箱罪行迪迦 (Lined Pockets Crimes) 这个版本很强。"),
            ("Lined Pockets Crimes with Acherontia are strong.", "罪行迪迦配鬼面天蛾号很强。"),
            ("Lined Pockets Crimes is strong this patch.", "带宝箱的那套罪行迪迦这个版本很强。")):
        left = _gate(source, translation, "encn")
        if left:
            return ("FAIL", f"encn: a variant of 罪行迪迦 is blocked: {translation!r}: {left}")
    left = _gate("Lined Pockets Crimes is strong this patch.", "盆满钵满罪行这个版本很强。", "encn")
    if left != ["Lined Pockets Crimes -> 罪行迪迦"]:
        return ("FAIL", f"encn: Lined Pockets Crimes is no longer locked to 罪行迪迦 alone: {left}")
    # CN->EN: a variant carries the deck type, so it asks for the English too.
    # (Syndicate is asked for by another lock of this source: 迪迦 is
    # Syndicate's nickname.)
    left = _gate("宝箱罪行迪迦很强。", "Lined Pockets Crimes is a strong Syndicate deck.", "cnen")
    if left:
        return ("FAIL", f"cnen: the variant 宝箱罪行迪迦 is blocked: {left}")
    left = _gate("宝箱罪行迪迦很强。", "The treasure-crime deck is strong.", "cnen")
    if not [v for v in left if "罪行迪迦" in v]:
        return ("FAIL", f"cnen: 宝箱罪行迪迦 no longer asks for Lined Pockets Crimes: {left}")
    # 破烂怪 is the Monsters deck with the Fruits leader; 破烂岛 is the
    # Skellige deck of the same kind. The deck-name row "Fruits Midrange |
    # 传统破烂岛" named the Skellige one, so it is no name for Fruits Midrange.
    # The only longer known names around 破烂怪 are the table's own deck
    # names; another one would absorb 破烂怪 inside it, as 宝箱罪行迪迦 did.
    # A new deck name of the table that holds 破烂怪 passes the gate as these
    # four do: add it to the list when it is added to the table.
    if "传统破烂岛" in ta.cn_entries or "传统破烂岛" in ta._cn_to_ens:
        return ("FAIL", "传统破烂岛 is registered as a name: it is the Skellige deck, not Fruits Midrange")
    longer = sorted(c for c in ta.cn_entries if "破烂怪" in c and c != "破烂怪")
    if longer != ["带丹德里恩传奇诗人的破烂怪", "蟹蜘蛛破烂怪", "蟹蜘蛛领袖破烂怪", "雅加婆婆破烂怪"]:
        return ("FAIL", f"another name around 破烂怪 is registered: {longer}")
    left = _gate("Fruits Midrange is strong this patch.", "破烂怪这个版本很强。", "encn")
    if left:
        return ("FAIL", f"encn: 破烂怪 for Fruits Midrange is blocked: {left}")
    left = _gate("Fruits Midrange is strong this patch.", "传统破烂怪这个版本很强。", "encn")
    if left:
        return ("FAIL", f"encn: 破烂怪 with a modifier is blocked for Fruits Midrange: {left}")
    left = _gate("Fruits Midrange is strong this patch.", "传统破烂岛这个版本很强。", "encn")
    if left != ["Fruits Midrange -> 破烂怪"]:
        return ("FAIL", f"encn: Fruits Midrange is no longer locked to 破烂怪 alone: {left}")
    left = _gate("破烂怪这个版本很强。", "Fruits Midrange is strong this patch.", "cnen")
    if left:
        return ("FAIL", f"cnen: 破烂怪 is blocked: {left}")
    left = _gate("传统破烂岛这个版本很强。", "The Skellige jank deck is strong this patch.", "cnen")
    if left:
        return ("FAIL", f"cnen: 传统破烂岛 still asks for Fruits Midrange: {left}")
    # Cultist is 邪教徒 (Svalblod Cultist = 斯瓦勃洛邪教徒); 火誓者 is Firesworn
    # (火誓书吏, 火誓狂热者). A second "cultist | 火誓者" row made 火誓者 take
    # "cultist" as its English. The SK archetype mark stays with the entry.
    entry = ta._entries["cultist"]
    if entry["cn"] != "邪教徒" or "SK archetype" not in entry["abbrevs"]:
        return ("FAIL", f"cultist is no longer 邪教徒 with the SK archetype mark: {entry['cn']!r} {entry['abbrevs']}")
    if "cultist" in [e.lower() for e in ta._cn_to_ens.get("火誓者", [])]:
        return ("FAIL", f"火誓者 still takes cultist as its English: {ta._cn_to_ens['火誓者']}")
    left = _gate("SK cultist is strong.", "岛邪教徒很强。", "encn")
    if left:
        return ("FAIL", f"encn: SK next to cultist no longer takes 邪教徒: {left}")
    left = _gate("火誓者这个版本很强。", "Firesworn are strong this patch.", "cnen")
    if left:
        return ("FAIL", f"cnen: 火誓者 is blocked: {left}")
    left = _gate("火誓者这个版本很强。", "Cultists are strong this patch.", "cnen")
    if left != ["火誓者 -> firesworn"]:
        return ("FAIL", f"cnen: 火誓者 is no longer locked to firesworn alone: {left}")
    # Siege NR is one deck under two spellings (user's ruling, 2026-12-21): the
    # Chinese may say 攻城北 or 围攻北. The slash in the active row lets EN->CN
    # take either; two more rows make each spelling a known name and a CN->EN key.
    for spelling in ("攻城北这个版本很强。", "围攻北这个版本很强。"):
        left = _gate("Siege NR is strong this patch.", spelling, "encn")
        if left:
            return ("FAIL", f"encn: {spelling!r} is blocked for Siege NR: {left}")
    left = _gate("Siege NR is strong this patch.", "攻城卡组这个版本很强。", "encn")
    if left != ["Siege NR -> 攻城北 / 围攻北"]:
        return ("FAIL", f"encn: Siege NR is no longer locked to its two spellings: {left}")
    for spelling in ("攻城北", "围攻北"):
        left = _gate(spelling + "这个版本很强。", "Whatever deck is strong.", "cnen")
        if left != [spelling + " -> siege nr"]:
            return ("FAIL", f"cnen: {spelling!r} is not locked to siege nr alone: {left}")
    # 怀柔 is the shorthand of 怀柔兼济 (Double Cross). Its correction row used to
    # send it to 战术决策, so the right English was blocked and the wrong one passed.
    for translation, want in (("Double Cross is strong.", []), ("Tactical Decision is strong.", ["怀柔 -> Double Cross"])):
        left = _gate("怀柔很强。", translation, "cnen")
        if left != want:
            return ("FAIL", f"cnen: 怀柔 with {translation!r}: {left}")
    left = _gate("怀柔兼济是张好卡。", "Double Cross is a good card.", "cnen")
    if left:
        return ("FAIL", f"cnen: the card 怀柔兼济 is blocked: {left}")
    # EN->CN: two checks of the style checker read these tables — outdated card
    # names and typos — and each used to flag an old name inside a longer card
    # name (怀柔 inside 怀柔兼济, 夜宴 inside 女巫夜宴). The whole result is
    # asserted, not one category: when only the first check was fixed, the
    # second went on flagging 女巫夜宴 as a typo.
    def issues_of(translation: str) -> list[str]:
        return check_translation.check_translation(translation, direction="encn")[0]
    # Every occurrence is read on its own: the card's name does not cover the
    # old name next to it, and three times the card's name is still no old name.
    for translation in ("不管配奴役蛮夷、牢狱之灾，还是怀柔兼济，都能触发。", "还是女巫夜宴更好。",
                        "女巫夜宴，女巫夜宴，还是女巫夜宴。"):
        found = issues_of(translation)
        if found:
            return ("FAIL", f"encn: a correct card name is reported: {found}")
    for translation, want in (("这张怀柔很强。", "outdated card name: 「怀柔」→ 「怀柔兼济」"),
                              ("这张夜宴很强。", "outdated card name: 「夜宴」→ 「女巫夜宴」"),
                              ("女巫夜宴和这张夜宴都行。", "outdated card name: 「夜宴」→ 「女巫夜宴」"),
                              ("伊魅柯很强。", "outdated card name: 「伊魅柯」→ 「伊魅珂」")):
        found = issues_of(translation)
        if found != [want]:
            return ("FAIL", f"encn: {translation!r} is reported as {found}, not as {[want]}")
    # 罪行迪迦 is the crime archetype as a whole: in Chinese -> English, Crimes
    # passes beside Lined Pockets Crimes.
    for translation in ("Crimes is strong.", "Lined Pockets Crimes is strong."):
        left = [v for v in _gate("罪行迪迦很强。", translation, "cnen") if v.startswith("罪行迪迦")]
        if left:
            return ("FAIL", f"cnen: 罪行迪迦 with {translation!r}: {left}")
    left = [v for v in _gate("罪行迪迦很强。", "Whatever is strong.", "cnen") if v.startswith("罪行迪迦")]
    if not left:
        return ("FAIL", "cnen: 罪行迪迦 is no longer locked to Crimes / Lined Pockets Crimes")
    return ("PASS", "reference data: armor → 护甲 passes; 互口岛 / 下雨岛 / 蛆妈 accept Armor abuse / "
                     "Rain deck / Fruits (aliases kept); EN->CN locks armor abuse and rain deck "
                     "but neither the bare word fruits nor capitalized Fruits / Tutor as cards; "
                     "罪行迪迦 is a deck type whose variants are no names of their own; Fruits "
                     "Midrange is 破烂怪 alone; 火誓者 is Firesworn alone; Siege NR takes 攻城北 "
                     "and 围攻北; 怀柔 is Double Cross; 罪行迪迦 takes Crimes")


def _t_chinese_name_matching() -> tuple[str, str]:
    """EN->CN: a Chinese name is read as one string. An English gloss set in
    brackets inside it, or the separator dot typed the other way, does not
    hide the name.

    A translator may set the English abbreviation inside a name
    (黄金孽鬼像（GN）卡组), as the user's own November translation does; with the
    nickname locked as a whole, that rendering no longer read as
    黄金孽鬼像卡组. And the card table itself writes the dot two ways (弗农·罗契,
    伊瓦‧邪眼): a translation that typed the other character was blocked for a
    name it carried. The gloss may be set off with spaces, which go with it:
    黄金孽鬼像 (GN) 卡组 was blocked although main, which did not lock the
    nickname, let it through. Brackets holding Chinese are part of a name
    (赤诚黑市（带剧情）) and stay; a name written without its dot is not the name.
    The absorb guard is unchanged (冒牌希里 is not 希里), and a deck nickname
    absorbs the card it is built from like any longer name: 黄金孽鬼像 inside
    黄金孽鬼像卡组 alone does not render a GN mentioned on its own — the
    abbreviation has to be written out there, as on main."""
    for source, translation in (
            ("I faced GN decks twice.", "我碰了两次黄金孽鬼像（GN）卡组。"),
            ("I faced GN decks twice.", "我碰了两次黄金孽鬼像 (GN) 卡组。"),
            ("I faced GN decks twice.", "我碰了两次黄金孽鬼像(GN)卡组。"),
            ("I faced the Jackpot Yago list.", "大奖船长 (Jackpot Yago) 卡组很好玩。"),
            ("I faced the Jackpot Yago list.", "大奖船长（Jackpot Yago）卡组很好玩。"),
            ("Ivar Evil-Eye got buffed.", "伊瓦·邪眼增强了。"),
            ("I played Cache Devo Scenario.", "我玩了赤诚黑市（带剧情）。"),
            # GN is locked on its own by the second sentence; the first may
            # carry it as the nickname, with or without the gloss.
            ("GN decks don't run it. It fits GN range too.", "黄金孽鬼像（GN）卡组不带它。它也在黄金孽鬼像的范围内。"),
            ("GN decks don't run it. It fits GN range too.", "黄金孽鬼像卡组不带它。它也在黄金孽鬼像的范围内。")):
        if _gate(source, translation, "encn"):
            return ("FAIL", f"a correct translation is blocked: {source!r} -> {translation!r}: "
                            f"{_gate(source, translation, 'encn')}")
    for source, translation in (
            ("Ivar Evil-Eye got buffed.", "伊瓦邪眼增强了。"),
            ("I played Cache Devo Scenario.", "我玩了赤诚黑市。"),
            ("GN decks don't run it. It fits GN range too.", "黄金孽鬼像卡组不带它。它也在 GN 的范围内。"),
            ("Devotion Knights is back. Devotion matters.", "赤诚骑士北回来了。忠诚度很关键。")):
        if not _gate(source, translation, "encn"):
            return ("FAIL", f"a name written differently is no longer blocked: {translation!r}")
    sup, degraded = _build_cjk_suppress({})
    counts = (count_occurrences("黄金孽鬼像（GN）卡组", ["黄金孽鬼像卡组"]),
              count_occurrences("黄金孽鬼像 (GN) 卡组", ["黄金孽鬼像卡组"]),
              count_occurrences("伊瓦‧邪眼增强了。", ["伊瓦·邪眼"]),
              count_occurrences("赤诚黑市（带剧情）", ["赤诚黑市（带剧情）"]),
              count_occurrences("玩家用了冒牌希里解场", ["希里"], cjk_suppress=sup),
              count_occurrences("黄金孽鬼像卡组很强。", ["黄金孽鬼像"], cjk_suppress=sup))
    if degraded or counts != (1, 1, 1, 1, 0, 0):
        return ("FAIL", f"name matching counts {counts} (degraded: {degraded})")
    return ("PASS", "Chinese name matching: an English gloss in brackets and either separator dot "
                    "keep the name readable; brackets holding Chinese stay; absorb unchanged")


def _t_provision_above_power_is_normal() -> tuple[str, str]:
    """EN->CN: a provision far above the power is a card's real stat, not a
    reversed "X for Y".

    check_translation flagged every "X人口Y战力" whose provision exceeded the
    power by more than 5 as a suspicious order. 373 of the 1381 cards are built
    that way (Geralt: Igni is 2 power for 10 provisions), so the rule blocked
    the correct figure and asked for a reversal. The order is still checked
    where a reversal shows: an "N人口N战力" the source does not state is caught
    by the identical-numbers rule (see _t_style_rules_spare_correct_text)."""
    from check_translation import check_translation
    for source, text in (("Geralt: Igni is 2 for 10.", "杰洛特：伊格尼法印是10人口2战力。"),
                         ("It is a 5 for 20 unit.", "它是20人口5战力的单位。")):
        issues, _ = check_translation(text, direction="encn", source_text=source)
        if issues:
            return ("FAIL", f"a real stat is still flagged: {text!r}: {issues}")
    # The rule that remains: a figure the source does not state, with the two
    # numbers equal, is still reported.
    issues, _ = check_translation("这张卡是10人口10战力。", set(), direction="encn")
    if not any(issue.startswith("identical numbers:") for issue in issues):
        return ("FAIL", f"10人口10战力 is no longer caught by the identical-numbers rule: {issues}")
    return ("PASS", "provision above power: 10人口2战力 and 20人口5战力 pass as the cards' real stats; "
                    "10人口10战力 is still caught")


def _t_slang_table_merge() -> tuple[str, str]:
    """The Community Slang table that was never loaded is gone; what it alone
    knew lives in the loaded tables (user ruling, term_decisions 2026-12-19).

    competitive_terms takes armor spam and the three single-word community
    names (Compass, Constructs, Sesame); slang_map takes poison spam as a
    hint. Not taken: PTS (the table already uses pts for the test server —
    `ptr / pts`), and three phrases that are ordinary Chinese once written
    down (full-fledged buff, two-step change, placeholder — taken out again
    on 2026-12-20), because a slang row's Chinese is also registered as a
    CN->EN lock. The quick tables of the three
    SKILL / AGENTS documents now agree with the gate: Arachas Swarm is the card
    不息虫群, and with the nickname locked the source's Enemy Boost needs
    帝国毒奶, not the bare 毒奶."""
    ta = TermAuthority()
    refs = SCRIPT_DIR.parent / "references"
    if "Community Slang" in (refs / "terminology_map.md").read_text(encoding="utf-8"):
        return ("FAIL", "terminology_map.md still carries the unloaded Community Slang table")
    for row, cn in (("poison spam", "毒奶"),):
        if ta._slang.get(row, {}).get("intended_cn") != cn:
            return ("FAIL", f"slang_map lacks {row!r} -> {cn!r}")
    for row in ("full-fledged buff", "two-step change", "placeholder", "pts"):
        if row in ta._slang:
            return ("FAIL", f"slang_map carries {row!r} although it was ruled out")
    if ta.resolve("PTS") is not None:
        return ("FAIL", "PTS is registered although the table uses pts for the test server")
    if ta.resolve("Cache Scenario")["cn"] != "剧情黑市":
        return ("FAIL", "the deck-name row Cache Scenario -> 剧情黑市 is gone")
    if _gate("Armor spam got nerfed.", "互口岛被削了。", "encn"):
        return ("FAIL", f"armor spam locked to something else: {_gate('Armor spam got nerfed.', '互口岛被削了。', 'encn')}")
    if not [v for v in _gate("Armor spam got nerfed.", "护甲堆砌被削了。", "encn") if v.lower().startswith("armor spam")]:
        return ("FAIL", "armor spam is no longer locked to 互口岛")
    for row in ("Compass", "Constructs", "Sesame"):
        if not ta.resolve(row):
            return ("FAIL", f"competitive_terms lacks the community name {row!r}")

    if "placeholder" in {r["canonical_en"].lower() for r in ta.get_all_for_text_cn("这是一张占位牌。")}:
        return ("FAIL", "placeholder is still a CN->EN lock (a filler card was blocked on it)")

    for doc in ("lite/SKILL.md", "lite/AGENTS.md", "flash/SKILL.md"):
        rows = [line for line in (SCRIPT_DIR.parent / doc).read_text(encoding="utf-8").split("\n")
                if line.startswith("|")]
        for en, cn in (("Arachas Swarm", "不息虫群"), ("Enemy Boost (NG)", "帝国毒奶")):
            if f"| {en} | {cn} |" not in rows:
                return ("FAIL", f"{doc}: the quick table does not say {en!r} -> {cn!r}")
    if _gate("Arachas Swarm is a good leader.", "不息虫群是个好领袖。", "encn"):
        return ("FAIL", f"the official card name Arachas Swarm is blocked: "
                        f"{_gate('Arachas Swarm is a good leader.', '不息虫群是个好领袖。', 'encn')}")
    if _gate("I faced Enemy Boost twice.", "我碰了两次帝国毒奶。", "encn"):
        return ("FAIL", f"the quick table's 帝国毒奶 is blocked: {_gate('I faced Enemy Boost twice.', '我碰了两次帝国毒奶。', 'encn')}")
    if not [v for v in _gate("I faced Enemy Boost twice.", "我碰了两次毒奶。", "encn") if v.startswith("Enemy Boost")]:
        return ("FAIL", "Enemy Boost is no longer locked to 帝国毒奶")
    return ("PASS", "slang table merged: armor spam / Compass / Constructs / Sesame enforced or listed, "
                    "poison spam hinted, placeholder / PTS / two ordinary phrases not taken; "
                    "quick tables of lite / flash agree with the gate")


def _t_extraction_is_seed_independent() -> tuple[str, str]:
    """The EN->CN lock does not depend on the process's hash seed.

    The aggressive matcher iterated a set of capitalized words. With a
    possessive in the text ("Cleaver's Muscle") and the base card mentioned on
    its own ("Cleaver"), whichever the set yielded first decided whether
    Cleaver was locked: 1 process in 8 left it out."""
    import os
    text = ("I like to use Cleaver's Muscle as a placeholder (Cleaver); Geralt's Igni, "
            "Regis and Dagur's blade are fine.\n")
    code = ("import json, sys; sys.path.insert(0, '.'); from _shared import TermAuthority; "
            "print(json.dumps(sorted(r['canonical_en'] for r in "
            "TermAuthority().get_all_for_text(sys.argv[1]))))")
    seeds = [str(n) for n in range(12)]
    seen = set()
    for seed in seeds:
        r = run_utf8([sys.executable, "-B", "-c", code, text], timeout=60,
                     env={**os.environ, "PYTHONHASHSEED": seed}, cwd=str(SCRIPT_DIR))
        if r.returncode != 0:
            return ("FAIL", f"extraction failed under PYTHONHASHSEED={seed}: {r.stderr[-200:]}")
        seen.add(tuple(json.loads(r.stdout)))
    if len(seen) != 1:
        return ("FAIL", f"the extracted terms differ between hash seeds: "
                        f"{[len(s) for s in seen]} terms per result among {len(seen)} distinct results")
    got = set(next(iter(seen)))
    missing = [need for need in ("Cleaver", "Cleaver's Muscle") if need not in got]
    if missing:
        return ("FAIL", f"not locked although the source mentions them: {missing}")
    return ("PASS", f"extraction identical under {len(seeds)} hash seeds; Cleaver and "
                     "Cleaver's Muscle are both locked")


def _t_forbidden_term_inside_card_name() -> tuple[str, str]:
    """A forbidden term is reported where it is the translator's own word, not
    where it is part of an official card name.

    力量 is on the correction list (力量 → 战力), and the official name
    巨人力量腰带 (Girdle of Giant Strength) contains it. The term lock requires
    that name word for word, and the forbidden-term scan then blocked it, so a
    translation that named the card could not pass. The scan now reads the text
    without its official card names, as the Phase C pattern rules do.
    """
    def forbidden(text: str) -> list[str]:
        issues, _ = check_translation.check_translation(text, direction="encn")
        return [i for i in issues if i.startswith("forbidden term")]

    def phase_c(text: str) -> list[str]:
        auto, _ = run_phase_c_check(text, "encn", SCRIPT_DIR.parent / "references")
        return auto

    names = sorted(check_translation.load_chinese_card_names())
    if "巨人力量腰带" not in names:
        return ("FAIL", "the card data does not hold 巨人力量腰带; this is not the card data the test was written for")
    if forbidden("巨人力量腰带是张好卡。"):
        return ("FAIL", f"an official card name is reported as a forbidden term: {forbidden('巨人力量腰带是张好卡。')}")
    if not forbidden("这张卡的力量很高。"):
        return ("FAIL", "力量 as the translator's own word is no longer reported")
    mixed = forbidden("巨人力量腰带的力量很高。")
    if len(mixed) != 1 or "带的力量很高" not in mixed[0]:
        return ("FAIL", f"only the translator's own 力量 is to be reported, once, with its own context: {mixed}")
    if forbidden("巨人力量腰带和另一张巨人力量腰带都很强。"):
        return ("FAIL", "a card name is reported as a forbidden term when it is used twice")
    # The context is quoted from the translation at the match's own offsets, so
    # the blanked text has to keep the text's length.
    far = "巨人力量腰带。另外这张卡力量很高，别的都不重要，后面再补几个字。"
    at = far.find("力量", 6)
    expected = f"forbidden term: 「力量」→ 「战力」 (context: ...{far[at - 10:at + 12]}...)"
    issues = forbidden(far)
    if issues != [expected]:
        return ("FAIL", f"the translator's own 力量 is not reported exactly once with the ten characters around it: {issues}")
    # The mechanism itself, with a stand-in card list: whatever is a card name
    # is spared, down to a name of two characters.
    real_names = check_translation.load_chinese_card_names
    try:
        check_translation.load_chinese_card_names = lambda: {"修血": "Stand-in Card"}
        if forbidden("修血是张好卡。"):
            return ("FAIL", f"a two-character card name is not spared: {forbidden('修血是张好卡。')}")
    finally:
        check_translation.load_chinese_card_names = real_names
    if not forbidden("修血是张好卡。"):
        return ("FAIL", "with the real card data 修血 is the translator's word again and must be reported")
    for text, term in (("这张卡的出场率很高。", "出场率"), ("能站住场。", "站住"), ("修血一次。", "修血")):
        if not any(f"「{term}」" in issue for issue in forbidden(text)):
            return ("FAIL", f"the forbidden term {term} is no longer reported")
    # No official card name is reported as a forbidden term, today's data and
    # whatever a later patch adds.
    for name in names:
        issues = forbidden(f"{name}是张好卡。")
        if issues:
            return ("FAIL", f"an official card name is reported as a forbidden term: {name!r} {issues}")
    # The Phase C pattern rules read the text without its card names as before.
    if any("encn-01" in issue for issue in phase_c("希拉德·费兹奥耶斯泰兰很强。")):
        return ("FAIL", "Phase C no longer spares an official card name")
    if not any("encn-01" in issue for issue in phase_c("这张卡要 5 费。")):
        return ("FAIL", "Phase C no longer reports 费 outside a card name")
    # The real entry point, in both modes.
    with tempfile.TemporaryDirectory() as td:
        repo, env = _fresh_repo(td)
        src = repo / "girdle_source.md"
        src.write_text("Girdle of Giant Strength is a good card.\n", encoding="utf-8")
        for extra in ([], ["--lite"]):
            out = repo / "girdle.md"
            out.write_text("巨人力量腰带是张好卡。\n", encoding="utf-8")
            r = _run(repo, ["finish", str(out), "--source", str(src), "--direction", "encn", "--json", *extra], env)
            if r.returncode != 0:
                return ("FAIL", f"a translation that names the card verbatim does not pass the gate {' '.join(extra)}: "
                                f"exit {r.returncode}: {r.stdout[-300:]}")
    return ("PASS", "forbidden terms: reported where they are the translator's own word, not inside an official card name "
                    "(巨人力量腰带); every official card name passes; the gate lets the card be named")


def _t_table_wordings_pass_the_gate() -> tuple[str, str]:
    """No Chinese wording that a term table lists is reported by a check that
    reads the translation's own wording literally, apart from the wordings
    that wait for the owner's ruling (KNOWN_PENDING below).

    滤牌 and 费用 are on the correction list (滤牌 → 抽滤, 费用 → 人口), and the
    forbidden-term scan reads the translation as written. The tables listed
    both anyway: thin → 滤牌 / 压缩 in competitive_terms.md and in the quick
    tables of lite and flash, cost/fee (SY Tribute) → 费用/献金 in
    terminology_map.md. Neither entry is term-locked, so a translator who
    followed the table was blocked and had nothing else to go by. Since
    2026-12-26 (the owner's ruling) the tables give 抽滤 / 压缩 and 献金; this
    test keeps the tables and the gate from drifting apart again.

    What is checked, each on its own: every wording of the EN->CN term tables
    and of the slang table; the Chinese of every reverse-table entry that is
    locked EN->CN as well (its Chinese is then a wording the lock demands);
    and the Chinese column of every quick table of the four tier documents (a
    table whose header names an English column and a Chinese column). The
    checks: the ones of check_translation that scan the translation for a
    literal string (forbidden terms, outdated card names, typos, homophones)
    and the Phase C rules for EN->CN that are a regex over the text. Left out:
    card names, which the gate spares
    (_t_forbidden_term_inside_card_name); the other Chinese of the reverse
    table, which says what a Chinese source may contain; and the
    ambiguous-name check, which looks for a disambiguating phrase and so
    cannot judge a wording on its own.

    KNOWN_PENDING lists wordings that are reported although the entry is
    locked too, so for them no translation passes. They are the owner's to
    settle (term_decisions.md, 2026-12-26). A wording that is not in it fails
    the test; one of it that is no longer reported, or whose row is gone,
    fails it too, so the list cannot outlive the problem.
    """
    from phase_c_check import check_regex_forbidden, load_rules

    rules = [r for r in load_rules(SCRIPT_DIR.parent / "references")
             if r["check_type"] == "regex_forbidden" and r["id"].startswith("encn-")]
    literal = ("forbidden_term", "outdated_card_name", "typo", "homophone")
    # (wording, check): the rows it applies to, spelled as the test names a
    # row ("<file>: <English>") and matched as a whole. Pinned to its rows, so
    # that the exemption cannot cover the same wording in another table, nor
    # a row whose English only starts the same way.
    known_pending = {
        ("夜宴", "outdated_card_name"): ("terminology_map.md: Sabbath",),
        ("费用", "forbidden_term"): ("reverse_terminology_map.md: cost/fee",),
        ("费用", "encn-01"): ("reverse_terminology_map.md: cost/fee",),
    }

    def reported(text: str) -> list[str]:
        issues, _ = check_translation.check_translation(text, direction="encn")
        hits = {check_translation.categorize_issue(issue)["category"] for issue in issues}
        hits &= set(literal)
        for rule in rules:
            if check_regex_forbidden(text, rule["pattern"]):
                hits.add(rule["id"])
        return sorted(hits)

    wordings: dict[str, set[str]] = {}

    def add(cell: str, where: str) -> None:
        for wording in [w.strip() for w in cell.split("/") if w.strip()]:
            if re.search(r"[一-鿿]", wording):
                wordings.setdefault(wording, set()).add(where)

    def quick_tables(doc: str) -> list[tuple[str, str]]:
        """The English and the Chinese cell of every row of the tables in
        ``doc`` whose header names an English column and a Chinese column
        (a header cell that contains English / 英文, and one that contains
        Chinese / 中文 / 译名)."""
        lines = (SCRIPT_DIR.parent / doc).read_text(encoding="utf-8").split("\n")
        rows: list[tuple[str, str]] = []
        i = 0
        while i < len(lines) - 1:
            is_header = lines[i].startswith("|") and re.fullmatch(r"\|(\s*:?-+:?\s*\|)+", lines[i + 1].strip())
            if not is_header:
                i += 1
                continue
            header = [c.strip().lower() for c in lines[i].strip().strip("|").split("|")]
            en_cols = [n for n, h in enumerate(header) if any(k in h for k in ("english", "英文"))]
            cn_cols = [n for n, h in enumerate(header) if any(k in h for k in ("chinese", "中文", "译名"))]
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                cells = [c.strip() for c in lines[j].strip().strip("|").split("|")]
                if en_cols and cn_cols and len(cells) > max(en_cols + cn_cols):
                    rows.append((cells[en_cols[0]], cells[cn_cols[0]]))
                j += 1
            i = j
        return rows

    if not rules:
        return ("FAIL", "no literal EN->CN rule found in the Phase C checklist")
    ta = TermAuthority()
    entries = 0
    sources: set[str] = set()
    for entry in ta._entries.values():
        if entry.get("type") == "card" or entry.get("source") in ("card_names_4lang.json", "card_overrides.md"):
            continue
        source = entry.get("source") or ""
        if source == "reverse_terminology_map.md" and entry["canonical_en"].lower() not in ta._game_terms:
            continue
        entries += 1
        sources.add(source)
        add(entry.get("cn") or "", f"{source}: {entry.get('canonical_en')}")
    for key, slang in ta._slang.items():
        entries += 1
        sources.add("slang_map.md")
        add(str(slang.get("intended_cn") or ""), f"slang_map.md: {key}")
    docs = ("SKILL.md", "lite/SKILL.md", "lite/AGENTS.md", "flash/SKILL.md")
    quick = {doc: quick_tables(doc) for doc in docs}
    for doc, rows in quick.items():
        for english, chinese in rows:
            add(chinese, f"{doc}: {english}")
    missing = {"terminology_map.md", "keywords_map.md", "competitive_terms.md", "category_map.md",
               "card_attributes_map.md", "slang_map.md"} - sources
    thin = [doc for doc, rows in quick.items() if len(rows) < 2]
    if missing or thin or sum(len(rows) for rows in quick.values()) < 80:
        return ("FAIL", f"the tables did not load as expected: sources missing {sorted(missing)}, "
                        f"quick tables with fewer than two rows {thin}, {sum(len(rows) for rows in quick.values())} quick-table rows")
    seen_pending: set[tuple[str, str]] = set()
    seen_rows: set[str] = set()
    for wording, rows_of in sorted(wordings.items()):
        hits = reported(wording)
        if not hits:
            continue
        pending_rows = {row.lower() for (word, hit), prefixes in known_pending.items() if word == wording
                        for row in rows_of if row.lower() in {prefix.lower() for prefix in prefixes}}
        allowed_hits = {hit for (word, hit) in known_pending if word == wording}
        unsettled = {row for row in rows_of if row.lower() not in pending_rows}
        if unsettled or not set(hits) <= allowed_hits:
            return ("FAIL", f"a table lists a wording the gate reports: {wording!r} "
                            f"({sorted(unsettled or rows_of)}) is reported by {hits}")
        seen_pending.update((wording, hit) for hit in hits)
        seen_rows.update(pending_rows)
    pinned_rows = {prefix.lower() for prefixes in known_pending.values() for prefix in prefixes}
    if seen_pending != set(known_pending) or seen_rows != pinned_rows:
        return ("FAIL", "a wording waiting for the owner's ruling is no longer reported as expected: "
                        f"not seen {sorted(set(known_pending) - seen_pending)}, rows gone {sorted(pinned_rows - seen_rows)}; "
                        "settle it in term_decisions.md and take it out of this test")
    return ("PASS", f"table wordings pass the gate: {len(wordings)} Chinese wordings from {entries} term and slang entries "
                    f"and {sum(len(rows) for rows in quick.values())} quick-table rows; none is reported by the literal checks "
                    f"but the {len(known_pending)} hits of the wordings that wait for the owner's ruling")


def _t_official_text_quoted_word_for_word() -> tuple[str, str]:
    """Official ability text quoted word for word is not judged by the checks
    that read the translation's own wording; the translator's own words still
    are. The same test holds the other place where the forbidden-term scan
    reported a correct text: 抽滤牌组.

    v1.0.2 lets official text copied verbatim keep what it came with, and
    v1.0.3 took the official card names out of the forbidden-term scan. The
    sentences between them were still judged as the translator's wording: of
    the official ability sentences of 2026-12-26, 81 were reported when quoted
    as they are. 费用 in 费用 3：获得护盾 (the keyword Fee, although 费用 is on
    the correction list for the provision sense), 存活, 夜宴 in 夜宴：取消上述
    技能, 被打出, (1), and base names of quoted tokens (叶奈法的幻象). Every
    check of that kind in check_translation and every Phase C pattern rule now
    reads the translation without the official sentences it quotes word for
    word (blank_official_abilities).

    抽滤牌组 holds the forbidden 滤牌, but as the second half of its own
    replacement 抽滤: a match that shares a character with the wording that
    replaces it is not reported (_overlaps_replacement).

    The colon rule judges by the colon's own position (in_official_text), not
    by blanking the quotation first: a colon right after a quotation is the
    translator's, and the character the rule needs before that colon is the
    quotation's last one.
    """
    import check_translation as ct

    ref_dir = SCRIPT_DIR.parent / "references"
    literal = {"forbidden_term", "outdated_card_name", "typo", "homophone", "passive_voice",
               "english_parentheses", "english_colon", "chinese_numerals", "ambiguous_name"}

    def own_issues(text: str) -> list[str]:
        issues, _ = ct.check_translation(text, direction="encn", source_text=None)
        return [i for i in issues if ct.categorize_issue(i)["category"] in literal]

    def phase_c(text: str) -> list[str]:
        auto, _ = run_phase_c_check(text, "encn", ref_dir, source_path=None)
        return auto

    def forbidden(text: str) -> list[str]:
        return [i for i in own_issues(text) if i.startswith("forbidden term")]

    # 1. The replacement overlap. 滤牌 on its own is still the translator's.
    for text in ("这套卡组靠间谍抽滤牌组。", "这套卡组靠间谍抽滤牌库。", "这张牌能抽滤。"):
        if forbidden(text):
            return ("FAIL", f"a text that already says 抽滤 is reported: {text!r} {forbidden(text)}")
    alone = forbidden("这套卡组靠间谍滤牌。")
    if len(alone) != 1 or "间谍滤牌" not in alone[0]:
        return ("FAIL", f"滤牌 on its own is not reported once with its own context: {alone}")
    twice = forbidden("这套卡组能抽滤，那套靠滤牌。")
    if len(twice) != 1 or "那套靠滤牌" not in twice[0]:
        return ("FAIL", f"only the 滤牌 that is not part of 抽滤 is to be reported: {twice}")
    # A wrong colon form inside a card name is reported by both checkers:
    # Phase C reads the text with the card names still in it. (杰洛特 on its
    # own is not a card name, so 杰洛特:伊格尼法印 would prove nothing here.)
    card_colon = "希里:新星很强。"
    if (not any(i.startswith("English colon") for i in own_issues(card_colon))
            or not any("encn-09" in i for i in phase_c(card_colon))):
        return ("FAIL", f"a wrong colon form inside a card name is not reported by both checkers: {card_colon!r}")

    # 2. The mechanism, with a stand-in list so it does not depend on what the
    #    card data holds: each sentence stands for one check. With no official
    #    sentences every one of them is reported; quoted as official text none
    #    is, in check_translation and in Phase C; one character of the
    #    translator's own and it is reported again.
    passive = ct.PASSIVE_INDICATORS[0]
    fuzzy = ct.load_fuzzy_fixes()
    typo, homophone = next(iter(fuzzy["typos"])), next(iter(fuzzy["homophones"]))
    stand_in = (
        "费用 3：获得护盾",                 # forbidden term 费用, Phase C encn-01
        "若其尚存活，则自身获得 1 点护甲",   # forbidden term 存活
        "夜宴：取消上述技能",               # outdated card name
        f"己方每打出 1 个单位，若其{passive}",  # passive voice, Phase C encn-03
        "使 1 个友军单位获得活力 (1) 回合",  # English parentheses, Phase C encn-08
        "遗愿: 在同排生成 2 只“老鼠”",       # English colon, Phase C encn-09
        "获得十二点护甲",                   # Chinese numerals, Phase C encn-04
        "部署：生成“叶奈法的幻象”至同排",   # ambiguous name
        f"这张卡是{typo}的",               # typo (的 at the end: the changed copy below still holds it)
        f"这套卡组是{homophone}的",        # homophone
        "护盾，被削弱",                   # starts inside 费用 3：获得护盾: the two cross
    )
    real_loader = ct.official_ability_sentences
    try:
        ct.official_ability_sentences = lambda: ()
        for sentence in stand_in:
            if not own_issues(sentence) and not phase_c(sentence):
                return ("FAIL", f"the sentence no longer stands for a check and proves nothing: {sentence!r}")
        ct.official_ability_sentences = lambda: stand_in
        for sentence in stand_in:
            for text in (sentence, sentence + "。", f"这张卡的效果是「{sentence}」，很强。", f"{sentence}。{sentence}"):
                hits = own_issues(text) + phase_c(text)
                if hits:
                    return ("FAIL", f"official text quoted word for word is reported: {text!r} {hits}")
            changed = sentence.replace("1", "9", 1) if "1" in sentence else sentence[:-1] + "牌"
            if changed != sentence and not own_issues(changed) and not phase_c(changed):
                return ("FAIL", f"an ability that is not the official text keeps being spared: {changed!r}")
        # A quotation is taken as a whole: once taken, a sentence that starts
        # inside it is not matched across its end, so what follows the
        # quotation is the translator's and is judged.
        crossing = f"{stand_in[0]}，被削弱"
        if not any(i.startswith("passive voice") for i in own_issues(crossing)):
            return ("FAIL", f"the translator's words right after a quotation are taken for official text: {crossing!r}")
        # The translator's own colon right after a quotation: its anchor is
        # the quotation's last character, so it is reported as before.
        after = f"{stand_in[0]}:这张卡很强。"
        if (not any(i.startswith("English colon") for i in own_issues(after))
                or not any("encn-09" in i for i in phase_c(after))):
            return ("FAIL", f"the translator's own colon right after a quoted official sentence is not reported: {after!r}")
        ct.official_ability_sentences = real_loader
    finally:
        ct.official_ability_sentences = real_loader

    # 3. With the card data of today: no official ability sentence is reported
    #    when it is quoted as it is.
    sentences = ct.official_ability_sentences()
    if len(sentences) < 1000 or not any("费用" in s for s in sentences):
        return ("FAIL", "the card data does not hold the official sentences this test was written for")
    offenders = []
    for sentence in sentences:
        hits = own_issues(sentence) + phase_c(sentence)
        if hits:
            offenders.append((sentence, hits[:2]))
    if offenders:
        return ("FAIL", f"{len(offenders)} official ability sentences are reported when quoted as they are; "
                        f"first: {offenders[0]}")

    # 4. The translator's own words are still reported, next to the official text.
    mixed = "狡诈的美人儿\n费用 3：获得护盾。\n这张卡的费用是 3。"
    hits = forbidden(mixed)
    if len(hits) != 1 or "这张卡的费用是 3" not in hits[0]:
        return ("FAIL", f"the translator's own 费用 next to the official text is not reported once: {hits}")

    # 5. The real entry point, both modes: the quoted official text passes and
    #    the paraphrase does not; 抽滤牌组 passes.
    with tempfile.TemporaryDirectory() as td:
        repo, env = _fresh_repo(td)
        cases = [
            ("Sly Seductress is a strong card.\n", "狡诈的美人儿\n费用 3：获得护盾。\n", 0),
            ("Sly Seductress is a strong card.\n", "狡诈的美人儿的费用是 3，能获得护盾。\n", 1),
            ("The deck is thin, so it draws well.\n", "这套卡组靠间谍抽滤牌组。\n", 0),
            ("The deck is thin, so it draws well.\n", "这套卡组靠间谍滤牌。\n", 1),
        ]
        for n, (source, translated, expected) in enumerate(cases):
            src = repo / f"official_source_{n}.md"
            src.write_text(source, encoding="utf-8")
            for extra in ([], ["--lite"]):
                out = repo / f"official_{n}.md"
                out.write_text(translated, encoding="utf-8")
                r = _run(repo, ["finish", str(out), "--source", str(src), "--direction", "encn", "--json", *extra], env)
                passed = r.returncode == 0
                if passed != (expected == 0):
                    return ("FAIL", f"the gate {' '.join(extra) or 'full'}: {translated!r} of {source!r} "
                                    f"exits {r.returncode}, expected {expected}: {r.stdout[-300:]}")
    return ("PASS", f"official text: all {len(sentences)} official ability sentences pass every literal check when quoted word for word; "
                    "the translator's own 费用, 存活, 夜宴, passive voice, parentheses, colon, numerals and base names are still reported; "
                    "抽滤牌组 is not reported, 滤牌 on its own is")


def _t_lookalike_cards() -> tuple[str, str]:
    """Look-alike cards are the different official cards whose English name
    holds a card's name as whole words: Melitele by Temple of Melitele,
    Nekker by Golden Nekker. A "Base: subtitle" version of the card itself is
    not one (that is an ambiguous name), a word of a longer name is not one
    (Sapper in Vrihedd Sappers), the words of a name in another order are not
    one (Crow Messenger and Messenger Crow hold each other's words), and
    nothing but the card table decides it.

    The rule runs on a small table of its own, so it does not depend on what
    the card data holds. The card data of today supplies the pair the owner
    reported (2026-12-27: Melitele taken for the Temple) and the types that
    tell the two cards apart.
    """
    from _shared import card_type, card_type_word, lookalike_cards
    table = {
        "1": {"en": "Melitele", "cn": "梅里泰莉"},
        "2": {"en": "Temple of Melitele: Congregation", "cn": "梅里泰莉神庙：众祷"},
        "3": {"en": "Temple of Melitele: Pilgrimage", "cn": "梅里泰莉神庙：朝圣"},
        "4": {"en": "Regis", "cn": "雷吉斯"},
        "5": {"en": "Regis: Bloodlust", "cn": "雷吉斯：血欲化身"},
        "6": {"en": "Sapper", "cn": "工兵"},
        "7": {"en": "Vrihedd Sappers", "cn": "维里赫德旅工兵"},
        "8": {"en": "Caretaker", "cn": "看门人"},
        "9": {"en": "Dana Méadbh: Caretaker", "cn": "达娜梅碧：抚育者"},
        "10": {"en": "Golden Nekker", "cn": "黄金孽鬼像"},
        "11": {"en": "Crow Messenger", "cn": "信鸦"},
        "12": {"en": "Messenger Crow", "cn": " Crow Messenger 倒写"},
    }
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "card_names_4lang.json").write_text(json.dumps(table, ensure_ascii=False), encoding="utf-8")
        got = lookalike_cards(td)
    temples = ("Temple of Melitele: Congregation", "Temple of Melitele: Pilgrimage")
    if got != {"Melitele": temples, "Caretaker": ("Dana Méadbh: Caretaker",)}:
        return ("FAIL", f"look-alike cards of the small table: {got}")

    real = lookalike_cards()
    if real.get("Melitele") != temples:
        return ("FAIL", f"the card data no longer holds Melitele -> the two Temples: {real.get('Melitele')}")
    if "Golden Nekker" not in real.get("Nekker", ()) or any(en.startswith("Ciri:") for en in real.get("Ciri", ())):
        return ("FAIL", f"Nekker -> {real.get('Nekker')}, Ciri -> {real.get('Ciri')}")
    types = {card_type("Melitele"), card_type("Temple of Melitele: Congregation")}
    words = (card_type_word("Unit", "encn"), card_type_word("Artifact", "cnen"),
             card_type_word("Artifact", "encn"), card_type_word("Ability", "encn"))
    if types != {"Unit", "Artifact"} or words != ("单位", "artifact", "神器", ""):
        return ("FAIL", f"types {types}, words {words}")
    return ("PASS", "look-alike cards: whole-word containment between different cards on a table of its own; "
                    "Melitele -> the two Temples in the card data, told apart by Unit and Artifact")


def _lookalike_section(repo: Path, env: dict, name: str, text: str, direction: str, lite: bool = False) -> str:
    """The look-alike section of the pack `prepare` builds for `text` (written
    to `name` in the throwaway repo): the text from the heading up to the next
    section; "" where the pack has none."""
    src = repo / name
    src.write_text(text + "\n", encoding="utf-8")
    r = _run(repo, ["prepare", str(src), "--direction", direction] + (["--lite"] if lite else []), env)
    if r.returncode != 0:
        raise AssertionError(f"prepare exit {r.returncode}: {r.stdout[-200:]}")
    pack = (repo / f"{name[:-3]}.pack.md").read_text(encoding="utf-8")
    return pack.split("## [COPY] Look-alike Card Names", 1)[1].split("\n## ", 1)[0] \
        if "## [COPY] Look-alike Card Names" in pack else ""


def _pack_rows(section: str) -> list[str]:
    """The card rows of a look-alike section of a pack, in its order."""
    return [line for line in section.split("\n")
            if line.startswith("| ") and not line.startswith("| In the source") and not line.startswith("|---")]


def _t_lookalike_pack() -> tuple[str, str]:
    """The pack names the look-alike cards of a source: for a card the source
    names whose English name other official cards hold, those of them the
    source does not name, each with the type that tells them apart — in both
    packs and both directions. The lock row says Melitele is 梅里泰莉 and
    nothing about the artifact 梅里泰莉神庙 (owner's report, 2026-12-27).

    A source that names the Temple and a card it does not name, the Temple's
    other version: only the unnamed one is listed. A card the source names
    through a deck name (Golden Nekker in GN deck) is not listed either, nor
    one the source writes in lowercase (crow messenger). A Chinese deck name
    covers it through each English name it takes (孽鬼跳松: Golden Nekker
    Movement), and a name glued to other letters is not the name.

    The rows are those of the card data of 2026-12-27.
    """
    row = "| Melitele | 梅里泰莉（单位） | Temple of Melitele → 梅里泰莉神庙：众祷 / 梅里泰莉神庙：朝圣（神器） |"
    with tempfile.TemporaryDirectory() as td:
        repo, env = _fresh_repo(td)

        def section(name: str, text: str, direction: str, lite: bool = False) -> str:
            return _lookalike_section(repo, env, name, text, direction, lite)

        for lite in (False, True):
            got = section(f"unit{int(lite)}.md", "Melitele is still one of the top high ladder picks.", "encn", lite)
            if row not in got:
                return ("FAIL", f"{'lite' if lite else 'full'} pack lacks the Melitele row: {got!r}")
        if section("temple.md", "Temple of Melitele: Congregation is a strong pick.", "encn"):
            return ("FAIL", "a source that names only the Temple gets a look-alike row")
        both = section("both.md", "Melitele and Temple of Melitele: Congregation are both in this deck.", "encn")
        if ("| Melitele | 梅里泰莉（单位） | Temple of Melitele: Pilgrimage → 梅里泰莉神庙：朝圣（神器） |"
                not in both):
            return ("FAIL", f"with one version named, the other is not the one listed: {both!r}")
        gn = section("gn.md", "Nekker is strong. GN deck is the best archetype.", "encn")
        gn_row = [line for line in gn.split("\n") if line.startswith("| Nekker")]
        if (len(gn_row) != 1 or "Nekker Warrior → 孽鬼战士" not in gn_row[0]
                or "Golden Nekker →" in gn or "GN deck" in gn):
            return ("FAIL", f"with Golden Nekker named through GN deck, the row is: {gn!r}")
        cn_deck = section("cndeck.md", "孽鬼很强，孽鬼跳松也是。", "cnen")
        cn_rows = [line for line in cn_deck.split("\n") if line.startswith("| 孽鬼 ")]
        if len(cn_rows) != 1 or "Golden Nekker" in cn_rows[0] or "Nekker Warrior" not in cn_rows[0]:
            return ("FAIL", f"Golden Nekker is held by a deck name of the source (孽鬼跳松) and is listed: {cn_deck!r}")
        lower = section("lower.md", "Crow is a strong card, and so is crow messenger.", "encn")
        crow = [line for line in lower.split("\n") if line.startswith("| Crow ")]
        if (len(crow) != 1 or "Crow Messenger" in lower or "crow messenger" in lower
                or "Crow Clan Druid → 鸦母德鲁伊" not in crow[0]):
            return ("FAIL", f"a longer card the source writes in lowercase is listed: {lower!r}")
        cn = section("cn.md", "梅里泰莉依然是北方高分段最热门的选择之一。", "cnen")
        cn_row = ("| 梅里泰莉 | Melitele (unit) | 梅里泰莉神庙：众祷 / 梅里泰莉神庙：朝圣 "
                  "= Temple of Melitele (artifact) |")
        if cn_row not in cn:
            return ("FAIL", f"CN->EN pack lacks the 梅里泰莉 row: {cn!r}")
    # A name glued to other letters is not the name, deck name or not: a lock
    # built by hand, since no table holds such a deck name.
    from _shared import lookalike_hints
    nekker = {"canonical_en": "Nekker", "cn": "孽鬼", "status": "auto_locked", "type": "card"}
    for deck_en, listed in (("Golden NekkerMovement", True), ("Golden Nekker Movement", False)):
        deck = {"canonical_en": deck_en, "cn": "随便一套牌", "status": "auto_locked", "type": "deck_name"}
        rows = lookalike_hints({"terms": {"Nekker": nekker, "d": deck}})
        if len(rows) != 1 or (("Golden Nekker" in [o["english"] for o in rows[0]["others"]]) != listed):
            return ("FAIL", f"the deck name {deck_en!r}: Golden Nekker listed={not listed}, rows {rows}")
    return ("PASS", "look-alike cards in the pack: both packs, both directions; only the cards the source "
                    "does not name, with their types")


def _t_wrong_card_is_blocked() -> tuple[str, str]:
    """A look-alike card the source never names is blocked, and the message
    names both cards: the source says Melitele (the unit 梅里泰莉) and the
    translation wrote the artifact 梅里泰莉神庙, or the other way round.

    EN->CN used to report that as an ambiguous name — "pick one of the two
    versions" of a card the source never mentions — and CN->EN let it PASS:
    Melitele is a whole word of Temple of Melitele, so the lock was satisfied.
    What the source names is read from its lock, so a card it names by an
    abbreviation (GN) is not reported, nor is a look-alike card inside official
    ability text quoted word for word, nor one the source mentions in a
    spelling the lock does not take (crow messenger, lowercase).

    Three shapes the first review found are pinned here: the source names one
    version of the Temple and the text writes only the base (the ambiguous-name
    check's case, not a wrong card); a base that is a card of its own (达娜梅碧)
    is no look-alike card; and CN→EN reads the English in any case and with a
    plural on any word (temples of Melitele). Two more from the second review:
    an ordinary phrase is no card (offering to the sea, siege towers), and a
    name is found with a plural in y, a possessive, or no space after a colon.

    The cards are those of the card data of 2026-12-27. A card renamed or
    retyped upstream turns some of these red for that, not for the code.
    """
    unit = "Melitele is still one of the top high ladder picks."
    right = "梅里泰莉依然是高分段最热门的选择之一。"
    code, lines = _guard(unit, "梅里泰莉神庙依然是高分段最热门的选择之一。", "encn")
    wrong = [line for line in lines if "wrong card: 「梅里泰莉神庙」→ 「梅里泰莉」" in line]
    if code == 0 or len(wrong) != 1:
        return ("FAIL", f"EN->CN: the Temple written for the unit: exit {code}, wrong-card lines {wrong}")
    if not all(part in wrong[0] for part in ("Temple of Melitele (神器)", "which the source does not name",
                                             "Melitele = 「梅里泰莉」 (单位)")):
        return ("FAIL", f"the wrong-card message does not name both cards with their types: {wrong[0]}")
    if any("ambiguous name" in line for line in lines):
        return ("FAIL", f"the ambiguous-name message still points at a card the source does not name: {lines}")
    # The category the gate's JSON carries, which is what finish prints.
    if check_translation.categorize_issue(wrong[0].split("[terminology] ", 1)[1])["category"] != "wrong_card":
        return ("FAIL", f"the wrong-card issue has no category of its own: {wrong[0]}")

    code, lines = _guard(unit, "梅里泰莉神庙：众祷依然是高分段最热门的选择之一。", "encn")
    if code == 0 or not any("wrong card: 「梅里泰莉神庙：众祷」→ 「梅里泰莉」" in line for line in lines):
        return ("FAIL", f"EN->CN: one version of the Temple written for the unit: exit {code}, {lines}")
    code, lines = _guard("Two Meliteles in one deck is rare.", "一套牌里带两张梅里泰莉神庙的情况很少见。", "encn")
    if code == 0 or not any("wrong card:" in line for line in lines):
        return ("FAIL", f"EN->CN: a plural name of the unit: exit {code}, {lines}")
    code, lines = _guard(unit, "梅里泰莉神庙依然是高分段最热门的选择之一。", "encn", lite=True)
    if code == 0 or not any("wrong card:" in line for line in lines):
        return ("FAIL", f"finish --lite: exit {code}, {lines}")

    for source, translation in ((unit, right),
                                ("Temple of Melitele: Congregation is a strong pick.", "梅里泰莉神庙：众祷依然是很强的选择。"),
                                ("Nekker is strong, and so is GN.", "孽鬼很强，黄金孽鬼像也是。")):
        code, lines = _guard(source, translation, "encn")
        if code != 0 or any("wrong card" in line for line in lines):
            return ("FAIL", f"a correct text is reported ({source!r}): exit {code}, {lines}")
    code, lines = _guard("Nekker is strong.", "孽鬼战士很强。", "encn")
    if code == 0 or not any("wrong card: 「孽鬼战士」→ 「孽鬼」" in line for line in lines):
        return ("FAIL", f"a look-alike card that is no ambiguous base: exit {code}, {lines}")
    # The possessive is the source writing the name (a lock keeps the 's of a
    # name of several words: Viper Witcher's).
    code, lines = _guard("Viper Witcher's poison is strong.", "毒蛇学派猎魔人导师的毒很强。", "encn")
    if code == 0 or not any("wrong card: 「毒蛇学派猎魔人导师」→ 「毒蛇学派猎魔人」" in line for line in lines):
        return ("FAIL", f"a name in the possessive: exit {code}, {lines}")

    # A deck name that holds a card's name is the deck's: the translation
    # writes it as it is registered, and the card inside it is not the
    # translation naming the card. The source names Nekker and GN deck
    # (黄金孽鬼像卡组), Crow and a deck registered as 信鸦复活岛, Griffin and a
    # deck registered as 带狮鹫学派猎魔人和咯咯哒的孽鬼北.
    for source, translation in (
            ("Nekker is strong. GN deck is still the best archetype.", "孽鬼很强。黄金孽鬼像卡组依然是最强的体系。"),
            ("Crow is a strong card. Crowmandos and Otkell decks are fun.", "乌鸦是张强卡。信鸦复活岛很好玩。"),
            ("Griffin is a strong card. Golden Nekker with Griffin Witchers and Coodcoodak is the best deck.",
             "狮鹫是张强卡。带狮鹫学派猎魔人和咯咯哒的孽鬼北是最强的卡组。")):
        code, lines = _guard(source, translation, "encn")
        if any("wrong card" in line for line in lines):
            return ("FAIL", f"a card inside a deck name is reported ({source!r}): {lines}")
    code, lines = _guard("孽鬼很强，孽鬼跳松也是。", "Nekker is strong, and so is Golden Nekker Movement.", "cnen")
    if any("wrong card" in line for line in lines):
        return ("FAIL", f"CN->EN: a card inside a deck name is reported: {lines}")
    # The deck name does not hide a card written on its own, next to it or
    # after it: the source named the deck, not the card Golden Nekker.
    for translation, written in (("孽鬼战士很强。黄金孽鬼像卡组是最强的体系。", "「孽鬼战士」→ 「孽鬼」"),
                                 ("孽鬼很强。黄金孽鬼像卡组是最强的体系，黄金孽鬼像这张卡尤其强。", "「黄金孽鬼像」→ 「孽鬼」")):
        code, lines = _guard("Nekker is strong. GN deck is the best archetype.", translation, "encn")
        if code == 0 or not any(f"wrong card: {written}" in line for line in lines):
            return ("FAIL", f"a card of its own beside the deck name ({translation!r}): exit {code}, {lines}")
    # A chain is reported once, for the card that stands in the text.
    code, lines = _guard("Griffin is a strong card.", "狮鹫学派猎魔人学徒是张强卡。", "encn")
    wrong = [line for line in lines if "wrong card" in line]
    if code == 0 or len(wrong) != 1 or "「狮鹫学派猎魔人学徒」→ 「狮鹫」" not in wrong[0]:
        return ("FAIL", f"a chain of look-alike cards: exit {code}, {wrong}")

    # The source names one version of the Temple and the text writes only the
    # base: the source does name the Temple, so it is the ambiguous-name
    # check's case (pick a version), not a wrong card. A base that is a card
    # of its own (达娜梅碧, 叶奈法) is no look-alike card either: only one of its
    # versions is. What the gate said before v1.0.6 is what it says.
    for d, source, translation, kept in (
            ("encn", "Melitele and Temple of Melitele: Congregation are both in this deck.",
             "梅里泰莉和梅里泰莉神庙都在这套牌里。", "ambiguous name: 「梅里泰莉神庙」"),
            ("cnen", "梅里泰莉和梅里泰莉神庙：众祷都在这套牌里。",
             "Melitele and Temple of Melitele are both in this deck.",
             "梅里泰莉神庙：众祷 -> Temple of Melitele: Congregation"),
            ("encn", "Caretaker is strong.", "达娜梅碧很强。", "Caretaker -> 看门人"),
            ("encn", "Illusionist is strong.", "叶奈法很强。", "ambiguous name: 「叶奈法」")):
        code, lines = _guard(source, translation, d)
        if any("wrong card" in line for line in lines) or code == 0 or not any(kept in line for line in lines):
            return ("FAIL", f"a base the source does name ({source!r}): exit {code}, {lines}")

    # A card the lock only guessed at is not the source naming it: the source
    # misspells Melitele, or writes Crown Clan Adept — no such card — of which
    # the lock makes Crow, one letter away. No wrong card is claimed on a guess
    # (an article of 2026-08 wrote Crow Clan Druid for the author's Crown Clan
    # Adept, and the guess would have called it a wrong card).
    for source, translation in (("Melitel is strong.", "梅里泰莉神庙很强。"),
                                ("Leveraging the abilities of the Crown Clan Adept.", "撬动鸦母德鲁伊的能力。")):
        code, lines = _guard(source, translation, "encn")
        if any("wrong card" in line for line in lines):
            return ("FAIL", f"a guessed card is taken for one the source names ({source!r}): {lines}")

    # The source names the Temple by its base: that card is in the source, and
    # the ambiguous-name message stays, as before.
    code, lines = _guard("Temple of Melitele is a strong pick.", "梅里泰莉神庙依然是很强的选择。", "encn")
    if code == 0 or not any("ambiguous name:" in line for line in lines) or any("wrong card" in line for line in lines):
        return ("FAIL", f"a base the source does name: exit {code}, {lines}")

    # Official ability text names cards (乌鸦 turning into 信鸦). Quoted word
    # for word it is official text, not the translation's wording. Checked with
    # a stand-in sentence, so it does not depend on what the card data holds.
    import check_translation as ct
    from _shared import extract_cn_variants
    official = "部署：将相邻的“乌鸦”转变为“信鸦”"
    phrases = extract_cn_variants(_lock_from("Crow is a strong card.", "encn"))
    loader = ct.official_ability_sentences
    try:
        ct.official_ability_sentences = lambda: (official,)
        issues, _warnings = ct.check_translation(f"乌鸦是张强卡。{official}", phrases, direction="encn",
                                                 lock=_lock_from("Crow is a strong card.", "encn"))
    finally:
        ct.official_ability_sentences = loader
    if any("wrong card" in issue for issue in issues):
        return ("FAIL", f"official ability text naming a look-alike card is reported: {issues}")
    code, lines = _guard("Crow is a strong card.", "乌鸦是张强卡。信鸦也不错。", "encn")
    if code == 0 or not any("wrong card: 「信鸦」→ 「乌鸦」" in line for line in lines):
        return ("FAIL", f"the translator's own 信鸦: exit {code}, {lines}")

    # CN->EN, the mirror.
    cn_source = "梅里泰莉依然是高分段最热门的选择之一。"
    for translation, written in (("Temple of Melitele is still one of the top high ladder picks.", '"Temple of Melitele"'),
                                 ("Temple of Melitele: Congregation is still one of the top high ladder picks.",
                                  '"Temple of Melitele: Congregation"')):
        code, lines = _guard(cn_source, translation, "cnen")
        wrong = [line for line in lines if f"wrong card: {written} → \"Melitele\"" in line]
        if code == 0 or len(wrong) != 1:
            return ("FAIL", f"CN->EN: the Temple written for 「梅里泰莉」: exit {code}, wrong-card lines {wrong}")
        if not all(part in wrong[0] for part in ("(artifact)", "which the source does not name", "= Melitele (unit)")):
            return ("FAIL", f"the CN->EN wrong-card message does not name both cards: {wrong[0]}")
    # CN->EN reads the English as a translation writes a name: the words that
    # are the shorter card's own as the table spells them (Melitele), the
    # rest in any case, with a regular plural on any word and any spacing
    # after a colon. The term lock is satisfied by the word Melitele inside
    # each of these; nothing else used to report them.
    for translation, written in (("The temple of Melitele is strong.", '"temple of Melitele"'),
                                 ("Temples of Melitele are strong.", '"Temples of Melitele"'),
                                 ("Temple of Melitele:Congregation is strong.", '"Temple of Melitele:Congregation"')):
        code, lines = _guard(cn_source, translation, "cnen")
        wrong = [line for line in lines if f"wrong card: {written} → \"Melitele\"" in line]
        if code == 0 or len(wrong) != 1:
            return ("FAIL", f"CN->EN, the Temple as a name is written ({translation!r}): exit {code}, {lines}")
    # The shorter card's words in lowercase make an ordinary phrase, not the
    # name: the table's own rule for a lowercase name, on the one part that
    # cannot be an ordinary phrase. So none of these is a wrong card — the
    # price being that a look-alike card is not reported either where the
    # shorter card's words are not spelled as the table has them (the first
    # one; in capitals alike).
    for source, translation in (("梅里泰莉很强。", "temple of melitele is strong."),
                                ("贡品很强，渔民向大海献祭是老传统。",
                                 "Offering is strong; an offering to the sea is an old tradition of the fishermen."),
                                ("袭击很强。", "Assault is strong; an amphibious assault would not help."),
                                ("围攻很强。", "Siege is strong; siege towers are structures."),
                                ("鹰身女妖很强。", "Harpy is strong; harpy eggs are not.")):
        code, lines = _guard(source, translation, "cnen")
        if code != 0 or any("wrong card" in line for line in lines):
            return ("FAIL", f"CN->EN, an ordinary phrase taken for a card ({translation!r}): exit {code}, {lines}")
    # Written as names, they are wrong cards whatever the case of the words
    # around the shorter card's: with a plural in y, a possessive, or no
    # space after a colon.
    for source, translation, written in (
            ("围攻很强。", "Siege is strong; Siege Tower is not.", '"Siege Tower"'),
            ("鹰身女妖很强。", "Harpy is strong; Harpy Egg is not.", '"Harpy Egg"'),
            ("鹰身女妖很强。", "Harpies' eggs are strong.", "\"Harpies' eggs\""),
            ("弑王者很强。", "Letho:Kingslayer is strong.", '"Letho:Kingslayer"'),
            ("弑王者很强。", "Letho: Kingslayer is strong.", '"Letho: Kingslayer"'),
            ("日轮之师很强。", "Ard Feainn Heavy Cavalries are strong too.", '"Ard Feainn Heavy Cavalries"')):
        code, lines = _guard(source, translation, "cnen")
        wrong = [line for line in lines if f"wrong card: {written} → " in line]
        if code == 0 or len(wrong) != 1:
            return ("FAIL", f"CN->EN, a look-alike card written as a name ({translation!r}): exit {code}, {lines}")
    code, lines = _guard(cn_source, "Melitele is still one of the top high ladder picks.", "cnen")
    if code != 0 or any("wrong card" in line for line in lines):
        return ("FAIL", f"CN->EN: a correct text is reported: exit {code}, {lines}")
    # A source that writes the longer card in lowercase names it, though its
    # lock does not hold it.
    for d, source, translation in (("encn", "Crow is a strong card, and so is crow messenger.", "乌鸦是张强卡，信鸦也是。"),
                                   ("cnen", "乌鸦很强，crow messenger 也是。", "Crow is strong, and so is Crow Messenger.")):
        code, lines = _guard(source, translation, d)
        if code != 0 or any("wrong card" in line for line in lines):
            return ("FAIL", f"a longer card the source writes in lowercase ({source!r}): exit {code}, {lines}")
    return ("PASS", "wrong card blocked in both directions (full and lite), the message naming both cards with "
                    "their types; no ambiguous-name advice for a card the source does not name; what the source "
                    "names by an abbreviation or in quoted official text is not reported")


def _t_bare_ambiguous_base_in_chinese_source() -> tuple[str, str]:
    """A Chinese source that writes an ambiguous base alone — 「梅里泰莉神庙」,
    no version — locks that base as ambiguous: either English version passes.

    It used to lock the shorter card inside it, the unit Melitele: the source
    named the artifact and the lock demanded the unit, so "Melitele is strong"
    PASSED for 「梅里泰莉神庙很强」. 树人螳螂 locked the keyword 树人 the same
    way. A base that is a card of its own (雷吉斯) and one with no shorter
    name inside (篡位者) lock as before.

    The names are those of the card data of 2026-12-27 and of ambiguous_names.md.
    """
    temples = ["Temple of Melitele: Congregation", "Temple of Melitele: Pilgrimage"]
    terms = _lock_from("梅里泰莉神庙很强。", "cnen")["terms"]
    base = terms.get("梅里泰莉神庙") or {}
    if base.get("status") != "ambiguous" or sorted(v["en"] for v in base.get("variants", [])) != temples:
        return ("FAIL", f"「梅里泰莉神庙」 locks as {base}")
    if "梅里泰莉" in terms:
        return ("FAIL", f"the unit 梅里泰莉 is locked inside 「梅里泰莉神庙」: {terms}")
    terms = _lock_from("树人螳螂很强。", "cnen")["terms"]
    if (terms.get("树人螳螂") or {}).get("status") != "ambiguous" or "树人" in terms:
        return ("FAIL", f"「树人螳螂」 locks as {terms}")
    if (terms := _lock_from("梅里泰莉很强。", "cnen")["terms"]).get("梅里泰莉", {}).get("canonical_en") != "Melitele":
        return ("FAIL", f"the unit alone no longer locks to Melitele: {terms}")
    if _lock_from("雷吉斯很强。", "cnen")["terms"].get("雷吉斯", {}).get("canonical_en") != "Regis":
        return ("FAIL", "a base that is a card of its own no longer locks to that card")
    if _lock_from("篡位者很强。", "cnen")["terms"]:
        return ("FAIL", "a base with no shorter name inside it is locked now")

    code, lines = _guard("梅里泰莉神庙很强。", "Melitele is strong.", "cnen")
    expected = "梅里泰莉神庙 -> Temple of Melitele: Congregation / Temple of Melitele: Pilgrimage"
    if code == 0 or not any(expected in line for line in lines):
        return ("FAIL", f"the unit written for 「梅里泰莉神庙」: exit {code}, {lines}")
    code, lines = _guard("梅里泰莉神庙很强。", "Temple of Melitele: Congregation is strong.", "cnen")
    if code != 0:
        return ("FAIL", f"a version of the Temple written for its base is blocked: {lines}")
    # The English base alone is not enough any more: it passed before v1.0.6.
    code, lines = _guard("梅里泰莉神庙很强。", "Temple of Melitele is strong.", "cnen")
    if code == 0 or not any(expected in line for line in lines):
        return ("FAIL", f"the English base written for the Chinese base: exit {code}, {lines}")
    return ("PASS", "a bare ambiguous base in a Chinese source locks as that base (「梅里泰莉神庙」, 「树人螳螂」); "
                    "the unit for the Temple is blocked; other bases lock as before")


def _t_lookalike_health_check() -> tuple[str, str]:
    """The integrity check of the look-alike cards: one PASS while every card
    of a pair has a type in card_meta.json, a FAIL naming the cards that lost
    theirs, and an INFO — no verdict — where no card table is built.

    The type is what tells the two cards apart in the pack and in the gate's
    message, and card_meta.json is a committed table that a rebuild can
    leave behind the card table. The check reads both tables of the
    directory it is given, which a directory of its own shows: two cards, and
    the type of one of them gone.
    """
    import health_check
    results = health_check.check_lookalike_names(SCRIPT_DIR.parent / "references")
    if [status for status, _message in results] != ["PASS"]:
        return ("FAIL", f"the check as it is: {results}")
    with tempfile.TemporaryDirectory() as td:
        if health_check.check_lookalike_names(Path(td)) != [("INFO", "look-alike cards: card_names_4lang.json 未构建，跳过")]:
            return ("FAIL", f"without a card table: {health_check.check_lookalike_names(Path(td))}")
        cards = {"1": {"en": "Melitele", "cn": "梅里泰莉"},
                 "2": {"en": "Temple of Melitele: Congregation", "cn": "梅里泰莉神庙：众祷"}}
        (Path(td) / "card_names_4lang.json").write_text(json.dumps(cards, ensure_ascii=False), encoding="utf-8")
        temple = {"type": "Artifact", "is_disloyal": False}
        unit = {"type": "Unit", "is_disloyal": False}
        (Path(td) / "card_meta.json").write_text(
            json.dumps({"temple of melitele: congregation": temple}), encoding="utf-8")
        results = health_check.check_lookalike_names(Path(td))
        if ([status for status, _message in results] != ["FAIL"]
                or "Melitele" not in results[0][1] or "Temple of Melitele" in results[0][1]):
            return ("FAIL", f"a card without a type: {results}")
        (Path(td) / "card_meta.json").write_text(
            json.dumps({"melitele": unit, "temple of melitele: congregation": temple}), encoding="utf-8")
        results = health_check.check_lookalike_names(Path(td))
        if [status for status, _message in results] != ["PASS"]:
            return ("FAIL", f"the type put back: {results}")
    return ("PASS", "look-alike integrity check: PASS as it is, FAIL naming a card that lost its type, "
                    "INFO without a card table; it reads the tables of the directory it is given")


def _t_deck_names_melitele_and_temple() -> tuple[str, str]:
    """Melitele deck and Temple deck are two decks, and the gate keeps them
    apart (owner's ruling, 2026-12-27). Melitele deck is 女神北, also written
    女神北方: the Northern Realms deck built on the unit Melitele, 梅里泰莉.
    Temple deck is 神庙北: the one built on the artifact Temple of Melitele,
    梅里泰莉神庙.

    The slang table had the two as one row, Melitele / Temple decks → 神庙北,
    which no source ever matched. "Temple decks are still strong." locked
    nothing, so 神庙卡组 and 女神北 passed for it. "Melitele decks are still
    strong." locked the card Melitele on its own: the correct 女神北还是很强
    was blocked, 梅里泰莉 was demanded, and a translation that wrote the other
    deck, 神庙北, was blocked for lacking the card rather than for the deck.
    CN->EN, 「神庙北还是很强。」 did not pass with Temple deck is still strong:
    the gate demanded the row as written, Melitele / Temple decks.

    The gate judges that each locked name is present, not where: with both
    decks in one source a translation that swaps the two names passes, as it
    does for any two locked terms.
    """
    from _shared import TermAuthority
    authority = TermAuthority()
    rows = {name: authority.resolve(name) or {} for name in ("Melitele deck", "Temple deck", "Melitele / Temple decks")}
    if (rows["Melitele deck"].get("cn"), rows["Melitele deck"].get("type")) != ("女神北", "deck_name"):
        return ("FAIL", f"Melitele deck resolves to {rows['Melitele deck']}")
    if (rows["Temple deck"].get("cn"), rows["Temple deck"].get("type")) != ("神庙北", "deck_name"):
        return ("FAIL", f"Temple deck resolves to {rows['Temple deck']}")
    if rows["Melitele / Temple decks"]:
        return ("FAIL", f"the row that made the two decks one is still a term: {rows['Melitele / Temple decks']}")
    # A plural of deck is the deck name; the card Melitele inside Melitele
    # decks is not locked on its own.
    for source, locked in (("Temple decks are still strong.", {"Temple deck": "神庙北"}),
                           ("Melitele decks are still strong.", {"Melitele deck": "女神北"}),
                           ("Melitele deck and Temple deck are not the same deck.",
                            {"Melitele deck": "女神北", "Temple deck": "神庙北"})):
        terms = {term: info.get("cn") for term, info in _lock_from(source, "encn")["terms"].items()}
        if terms != locked:
            return ("FAIL", f"{source!r} locks {terms}, not {locked}")
    terms = {term: info.get("canonical_en") for term, info in _lock_from("女神北和神庙北不是一套卡组。", "cnen")["terms"].items()}
    if terms != {"女神北": "Melitele deck", "神庙北": "Temple deck"}:
        return ("FAIL", f"the two decks in a Chinese source lock {terms}")

    for d, cases in (
        ("encn", (("Temple decks are still strong.", "神庙北还是很强。", ""),
                  ("Temple decks are still strong.", "神庙卡组还是很强。", "Temple deck -> 神庙北"),
                  ("Temple decks are still strong.", "女神北还是很强。", "Temple deck -> 神庙北"),
                  ("Melitele decks are still strong.", "女神北还是很强。", ""),
                  ("Melitele decks are still strong.", "女神北方还是很强。", ""),
                  ("Melitele decks are still strong.", "神庙北还是很强。", "Melitele deck -> 女神北"),
                  ("Melitele decks are still strong.", "梅里泰莉还是很强。", "Melitele deck -> 女神北"),
                  ("Melitele deck and Temple deck are not the same deck.", "女神北和神庙北不是一套卡组。", ""))),
        ("cnen", (("神庙北还是很强。", "Temple deck is still strong.", ""),
                  ("神庙北还是很强。", "Temple decks are still strong.", ""),
                  ("神庙北还是很强。", "Melitele deck is still strong.", "神庙北 -> Temple deck"),
                  ("神庙北还是很强。", "Temple archetype is still strong.", "神庙北 -> Temple deck"),
                  ("女神北还是很强。", "Melitele deck is still strong.", ""),
                  ("女神北方还是很强。", "Melitele decks are still strong.", ""),
                  ("女神北还是很强。", "Temple deck is still strong.", "女神北 -> Melitele deck"),
                  ("女神北和神庙北不是一套卡组。", "Temple deck and Melitele deck are not the same deck.", "")))):
        for source, translation, expected in cases:
            violations = _gate(source, translation, d)
            if expected:
                if not any(expected in violation for violation in violations):
                    return ("FAIL", f"{d}: {source!r} with {translation!r} is not blocked for the deck: {violations}")
            elif violations:
                return ("FAIL", f"{d}: a correct deck name is blocked ({translation!r}): {violations}")

    # The quick tables of the lite and flash packs carry both decks, spelled
    # as the slang table has them.
    for doc in ("lite/SKILL.md", "lite/AGENTS.md", "flash/SKILL.md"):
        text = (SCRIPT_DIR.parent / doc).read_text(encoding="utf-8")
        for line in ("| Melitele deck | 女神北", "| Temple deck | 神庙北"):
            if line not in text:
                return ("FAIL", f"{doc} lacks the row {line!r}")
        if "Melitele / Temple decks" in text:
            return ("FAIL", f"{doc} still has the row that made the two decks one")
    return ("PASS", "Melitele deck is 女神北 (女神北方) and Temple deck is 神庙北: two rows, locked and "
                    "told apart by the gate in both directions, both in the lite and flash quick tables")


def _t_lowercase_lookalike_is_named() -> tuple[str, str]:
    """A look-alike card is locked from a lowercase mention too (owner's
    ruling, 2026-12-27: 小写也要认) — where its name is the game's own:
    melitele, nekker, sihil and twelve more, _shared.LOWERCASE_CARD_NAMES —
    and so is every card and deck named with one of them: masterful sihil,
    nekker warrior, melitele deck.

    The lock takes a card name only as the card table spells it
    (_name_pattern: a name in lowercase English is the ordinary phrase). So
    "melitele is so strong." locked nothing: the pack had neither the lock
    row nor a look-alike row, and the gate let 梅里泰莉神庙：众祷很强 pass —
    the unit taken for the Temple, the confusion the look-alike check exists
    for — while 梅里泰莉神庙很强 got "pick one of the two versions", advice
    that points at a card the source never names. The 29 look-alike cards
    that are ordinary English words (scout, siege, congregation) and the
    cards named with them (Siege Tower) keep that rule: in lowercase they
    are the words, and nothing is locked, listed or reported for them.

    A name counts where it stands on its own: melitele inside golden nekker
    or melitele deck is that card or that deck, and melitele inside a handle,
    a tag, an identifier or an address (u/melitele_fan, #nekker, sihil2026,
    …/melitele-guide) is part of that — a translation copies those as they
    are. An underscore with a letter or a digit beyond it only: _nekker_ and
    __Melitele__ are Markdown emphasis, and the name is a word of its own.
    The lock builder blanks such names before it reads the text, so the
    table's spelling of a name is not locked from a handle either (v1.0.6
    locked u/Melitele_fan), and a glued name does not keep locked the card
    whose every other mention sits inside a longer name. A lowercase name is
    locked like the table's spelling of it, so its official Chinese is
    required too (梅莉泰莉 is blocked for melitele).

    A lowercase abbreviation is read where it stands as a word of its own
    (gn is still strong): the card, unless a deck name of the tables holds
    it (gn deck). Written inside Chinese — a Han character beside it, a run
    of whitespace aside — it is not read, and a card the translation writes
    on its own is reported, as in v1.0.6: whether what follows names a deck
    or not is in no table. It is a word of its own only where no Han
    character stands on either side that way (GN，孽鬼也强 is the card, which
    v1.0.6 got wrong; 孽鬼和 GN，都很强 is not).

    The cards are those of the card data of 2026-12-27. A card renamed or
    retyped upstream turns some of these red for that, not for the code.
    """
    from _shared import LOWERCASE_CARD_NAMES, lookalike_cards
    cards = {short.lower() for short in lookalike_cards()}
    if not LOWERCASE_CARD_NAMES <= cards:
        return ("FAIL", f"names that are no look-alike card of the card table: {sorted(LOWERCASE_CARD_NAMES - cards)}")
    if not {"melitele", "nekker", "sihil"} <= LOWERCASE_CARD_NAMES or {"scout", "siege", "congregation"} & LOWERCASE_CARD_NAMES:
        return ("FAIL", f"the names that count in lowercase: {sorted(LOWERCASE_CARD_NAMES)}")

    # What the lock holds: term -> canonical name.
    for source, locked in (
            ("melitele is so strong.", {"melitele": "Melitele"}),
            ("nekkers got a buff.", {"nekkers": "Nekker"}),
            ("nekker's poisons are strong.", {"nekker's": "Nekker"}),
            ("ard feainn crossbowman is strong.", {"Ard Feainn Crossbowman": "Ard Feainn Crossbowman"}),
            ("masterful sihil is so strong.", {"Masterful Sihil": "Masterful Sihil"}),
            ("nekker warrior is strong.", {"Nekker Warrior": "Nekker Warrior"}),
            ("temple of melitele: congregation is strong.", {"Temple of Melitele: Congregation": "Temple of Melitele: Congregation"}),
            ("false ciri is strong.", {"False Ciri": "False Ciri"}),
            ("melitele deck is strong.", {"Melitele deck": "Melitele deck"}),
            ("golden nekker movement is strong.", {"Golden Nekker Movement": "Golden Nekker Movement"}),
            ("melitele is strong, melitele decks too.", {"melitele": "Melitele", "Melitele deck": "Melitele deck"}),
            # A deck name is the deck, through a plural of the card's name too;
            # the cards inside it are not locked on their own.
            ("golden nekker with griffin witchers and coodcoodak is the best deck.", {}),
            # The base alone is the ambiguous base; with the card on its own
            # beside it, the card is locked too.
            ("temple of melitele is so strong.", {"Temple of Melitele": "Temple of Melitele"}),
            ("temple of melitele is strong, and melitele too.", {"Temple of Melitele": "Temple of Melitele", "melitele": "Melitele"}),
            # One lock for a card named in both spellings, and its term is the
            # table's spelling: the lowercase spelling is used only where no
            # other scan locked the card.
            ("Melitele is strong, melitele is too.", {"Melitele": "Melitele"}),
            ("melitele is strong, Melitele is too.", {"Melitele": "Melitele"}),
            # Ordinary words, and the cards named with them, keep the rule.
            ("scout is strong.", {}),
            ("siege tower is strong.", {}),
            # A misspelt name is not the card.
            ("melitel is so strong.", {}),
            # A name glued into a handle, a tag, an identifier or an address is
            # not the card; two names divided by a slash are two names.
            ("check u/melitele_fan for the list.", {}),
            ("ask u/melitele later.", {}),
            ("watch nekker_tv tonight.", {}),
            ("the sihil2026 event is on.", {}),
            ("the 2026nekker patch is out.", {}),
            ("post it with #nekker.", {}),
            ("melitele.example.com is up.", {}),
            ("see https://example.com/melitele-guide and www.gwent.net/sihil for the list.", {}),
            ("bring nekker/melitele.", {"nekker": "Nekker", "melitele": "Melitele"}),
            # In the table's spelling too (v1.0.6 locked u/Melitele_fan).
            ("check u/Melitele_fan for the list.", {}),
            ("#Nekker is trending.", {}),
            # A glued name is not a way around the longer name either: the
            # card inside Temple of Melitele: Congregation is not locked.
            ("Temple of Melitele: Congregation is strong, says u/melitele_fan.",
             {"Temple of Melitele: Congregation": "Temple of Melitele: Congregation"}),
            ("temple of melitele is strong, and nekker_tv agrees.", {"Temple of Melitele": "Temple of Melitele"}),
            # Markdown emphasis is not an identifier: the name is a word of its own.
            ("the _nekker_ is strong.", {"nekker": "Nekker"}),
            ("the _Nekker_ is strong.", {"Nekker": "Nekker"}),
            ("__melitele__ is strong.", {"melitele": "Melitele"}),
            # A handle's u or r in capitals is a handle; a tag with emphasis
            # is a tag.
            ("check U/nekker for the list.", {}),
            ("post it with #_nekker_.", {})):
        terms = {term: info.get("canonical_en") for term, info in _lock_from(source, "encn")["terms"].items()}
        if terms != locked:
            return ("FAIL", f"{source!r} locks {terms}, not {locked}")

    temple = "wrong card: 「梅里泰莉神庙」→ 「梅里泰莉」 — 「梅里泰莉神庙」 is Temple of Melitele (神器)"
    # (source, translation, what the gate must say, lite)
    blocked = (
        ("melitele is so strong.", "梅里泰莉神庙：众祷很强。",
         "wrong card: 「梅里泰莉神庙：众祷」→ 「梅里泰莉」 — 「梅里泰莉神庙：众祷」 is Temple of Melitele: Congregation (神器)", False),
        ("melitele is so strong.", "梅里泰莉神庙很强。", temple, False),
        ("melitele is so strong.", "梅里泰莉神庙很强。", temple, True),
        ("nekker got a buff.", "黄金孽鬼像吃到了增强。", "wrong card: 「黄金孽鬼像」→ 「孽鬼」 — 「黄金孽鬼像」 is Golden Nekker", False),
        ("gn is still strong, nekker got a buff.", "黄金孽鬼像还是强，孽鬼战士吃到了增强。",
         "wrong card: 「孽鬼战士」→ 「孽鬼」", False),
        ("two nekkers in one deck is a strong start.", "一套牌里两张黄金孽鬼像是很强的开局。", "wrong card:", False),
        ("sihil is still good.", "大师级矮人符文剑还是不错。", "wrong card: 「大师级矮人符文剑」→ 「矮人符文剑」", False),
        ("griffin witcher is still good.", "狮鹫学派猎魔人学徒还是不错。", "wrong card: 「狮鹫学派猎魔人学徒」", False),
        ("ard feainn is still strong.", "日轮之师十字弩手还是很强。", "wrong card: 「日轮之师十字弩手」", False),
        ("Melitele is strong, and nekker got a buff.", "梅里泰莉很强，黄金孽鬼像吃到了增强。",
         "wrong card: 「黄金孽鬼像」→ 「孽鬼」", False),
        ("ciri is still strong.", "冒牌希里还是很强。", "wrong card: 「冒牌希里」→ 「希里」", False),
        # The abbreviation of the longer card inside a deck name is the deck:
        # the card Golden Nekker, written on its own, is one the source does
        # not name.
        ("nekker got a buff and gn deck is the best.", "孽鬼吃到了增强，黄金孽鬼像卡组是最强的体系，黄金孽鬼像这张卡尤其强。",
         "wrong card: 「黄金孽鬼像」→ 「孽鬼」", False),
        # The longer card, named in lowercase, written for the shorter one:
        # the term lock, as for the table's spelling of the name.
        ("masterful sihil is so strong.", "矮人符文剑很强。", "Masterful Sihil -> 大师级矮人符文剑", False),
        # A lowercase name is locked like the table's spelling of it.
        ("melitele is so strong.", "梅莉泰莉很强。", "melitele -> 梅里泰莉", False),
        ("melitele is so strong.", "这位女神很强。", "melitele -> 梅里泰莉", False),
        # Two decks, lowercase alike.
        ("melitele deck is strong.", "神庙北很强。", "Melitele deck -> 女神北", False),
        ("melitele deck is not the same as temple deck.", "神庙北和神庙北不是一套卡组。", "Melitele deck -> 女神北", False),
    )
    for source, translation, said, lite in blocked:
        code, lines = _guard(source, translation, "encn", lite)
        if code == 0 or not any(said in line for line in lines):
            return ("FAIL", f"a lowercase name ({source!r} with {translation!r}): exit {code}, {lines}")
        if "wrong card" in said:
            wrong = [line for line in lines if "wrong card" in line]
            if len(wrong) != 1:
                return ("FAIL", f"{len(wrong)} wrong-card lines for {source!r}: {lines}")
            if any("ambiguous name" in line for line in lines):
                return ("FAIL", f"the ambiguous-name advice is still given for a card the source does not name ({source!r}): {lines}")
    for source, translation in (
            ("melitele is so strong.", "梅里泰莉很强。"),
            # The longer card in lowercase is the source naming it.
            ("temple of melitele is so strong.", "梅里泰莉神庙：众祷很强。"),
            ("masterful sihil is so strong.", "大师级矮人符文剑很强。"),
            ("golden nekker is still strong.", "黄金孽鬼像还是很强。"),
            ("gn is still strong, nekker got a buff.", "黄金孽鬼像还是强，孽鬼吃到了增强。"),
            # A lowercase name inside a longer card name or a deck name is that
            # card or that deck.
            ("nekker warrior is strong.", "孽鬼战士很强，黄金孽鬼像也是。"),
            ("golden nekker movement is strong.", "孽鬼跳松很强。"),
            ("melitele deck is strong.", "女神北很强。"),
            ("golden nekker with griffin witchers and coodcoodak is the best deck.",
             "带黄金孽鬼像、狮鹫学派猎魔人和咯咯哒的孽鬼北是最强的卡组，狮鹫学派猎魔人学徒另说。"),
            ("two nekkers in one deck is a strong start.", "一套牌里两张孽鬼是很强的开局。"),
            ("sihil is still good.", "矮人符文剑还是不错。"),
            ("griffin witcher is still good.", "狮鹫学派猎魔人还是不错。"),
            ("Melitele is strong, and nekker got a buff.", "梅里泰莉很强，孽鬼吃到了增强。"),
            # Ordinary words in lowercase are the words.
            ("scout is strong.", "蓝衣铁卫斥候很强。"),
            ("siege support is strong.", "攻城后援很强。"),
            ("congregation decks are still strong.", "集会布道卡组还是很强。"),
            # A handle, a tag or an address the translation copies as it is.
            ("check u/melitele_fan for the list.", "去看 u/melitele_fan 的清单。"),
            ("check u/Melitele_fan for the list.", "去看 u/Melitele_fan 的清单。"),
            ("post it with #nekker.", "带上 #nekker 发出来。"),
            ("see https://example.com/melitele-guide for the list.", "清单见 https://example.com/melitele-guide 。"),
            ("Temple of Melitele: Congregation is strong, says u/melitele_fan.",
             "梅里泰莉神庙：众祷很强，u/melitele_fan 说的。"),
            ("the _nekker_ is strong.", "孽鬼很强。"),
            ("check U/nekker for the list.", "去看 U/nekker 的清单。"),
            ("post it with #_nekker_.", "带上 #_nekker_ 发出来。")):
        code, lines = _guard(source, translation, "encn")
        if code != 0 or any("wrong card" in line for line in lines):
            return ("FAIL", f"a text wrongly reported ({source!r} with {translation!r}): exit {code}, {lines}")
    # A misspelt name is not the card: the bare 梅里泰莉神庙 gets the
    # ambiguous-name message, as for any text, and no wrong card.
    code, lines = _guard("melitel is so strong.", "梅里泰莉神庙很强。", "encn")
    if code == 0 or not any("ambiguous name:" in line for line in lines) or any("wrong card" in line for line in lines):
        return ("FAIL", f"a misspelt name: exit {code}, {lines}")
    # CN->EN: an abbreviation beside Chinese, a run of whitespace aside, does
    # not make the source name the card, as in v1.0.6 — GN卡组 and GN 卡组 are
    # decks, and the card Golden Nekker written on its own is one the source
    # does not name. What follows the abbreviation decides (GN很强 is the
    # card), and that is not in the tables.
    for source in ("GN卡组还是很强，孽鬼也是。", "gn跳松还是很强，孽鬼也是。",
                   "孽鬼和GN赏金卡组都很强。", "孽鬼和 GN 卡组都很强。"):
        code, lines = _guard(source, "The GN deck is still strong, and so is Nekker. Golden Nekker is the core card.", "cnen")
        wrong = [line for line in lines if 'wrong card: "Golden Nekker" → "Nekker"' in line]
        if code == 0 or len(wrong) != 1:
            return ("FAIL", f"CN->EN: an abbreviation before a deck's words names the card ({source!r}): exit {code}, {lines}")
    # Punctuation after the abbreviation parts it from the Chinese: there it
    # stands as a word of its own and is the card.
    code, lines = _guard("GN，孽鬼也强。", "Golden Nekker is strong, and so is Nekker.", "cnen")
    if code != 0 or any("wrong card" in line for line in lines):
        return ("FAIL", f"CN->EN: an abbreviation of its own before punctuation is not read as the card: exit {code}, {lines}")
    # CN->EN with an English lowercase name in the Chinese source: the card the
    # lock names in Chinese (黄金孽鬼像) is not one the source leaves unnamed.
    code, lines = _guard("孽鬼（nekker）和黄金孽鬼像都很强。", "Nekker and Golden Nekker are strong.", "cnen")
    if code != 0 or any("wrong card" in line for line in lines):
        return ("FAIL", f"CN->EN: a card the Chinese source names is reported: exit {code}, {lines}")

    melitele_row = "| Melitele | 梅里泰莉（单位） | Temple of Melitele → 梅里泰莉神庙：众祷 / 梅里泰莉神庙：朝圣（神器） |"
    nekker_row = "| Nekker | 孽鬼（单位） | Golden Nekker → 黄金孽鬼像（特殊牌）；Nekker Warrior → 孽鬼战士（单位） |"
    with tempfile.TemporaryDirectory() as td:
        repo, env = _fresh_repo(td)
        for lite in (False, True):
            got = _lookalike_section(repo, env, f"unit{int(lite)}.md", "melitele is so strong.", "encn", lite)
            if _pack_rows(got) != [melitele_row]:
                return ("FAIL", f"{'lite' if lite else 'full'} pack for a lowercase name: {got!r}")
            if "| Melitele | 梅里泰莉 |" not in (repo / f"unit{int(lite)}.pack.md").read_text(encoding="utf-8"):
                return ("FAIL", f"{'lite' if lite else 'full'} pack: a lowercase name is not in the lock table")
        # The cards the lock names come first, in the order of the source.
        got = _lookalike_section(repo, env, "order.md", "nekker is strong, melitele is too.", "encn")
        if _pack_rows(got) != [nekker_row, melitele_row]:
            return ("FAIL", f"two lowercase names: {got!r}")
        # A lowercase plural is the card.
        got = _lookalike_section(repo, env, "plural.md", "griffin witchers and coodcoodak make a fine deck.", "encn")
        if not _pack_rows(got) or not _pack_rows(got)[0].startswith("| Griffin Witcher | 狮鹫学派猎魔人（单位） | Griffin Witcher Adept → "):
            return ("FAIL", f"a lowercase plural of a name: {got!r}")
        # The longer card named in lowercase, on its own: no look-alike row,
        # its own lock row.
        for name, text, lock_row in (
                ("long.md", "masterful sihil is so strong.", "| Masterful Sihil | 大师级矮人符文剑 |"),
                ("deck.md", "melitele deck is strong.", "| Melitele deck | 女神北 |"),
                ("movement.md", "golden nekker movement is strong.", "| Golden Nekker Movement | 孽鬼跳松 |"),
                ("inside.md", "nekker warrior is strong.", "| Nekker Warrior | 孽鬼战士 |"),
                ("word.md", "scout is strong.", ""),
                ("typo.md", "melitel is so strong.", ""),
                ("cn.md", "梅里泰莉神庙很强。", "")):
            got = _lookalike_section(repo, env, name, text, "cnen" if name == "cn.md" else "encn")
            if got:
                return ("FAIL", f"a source that names no shorter look-alike card of its own ({text!r}) gets the section: {got!r}")
            if lock_row and lock_row not in (repo / f"{name[:-3]}.pack.md").read_text(encoding="utf-8"):
                return ("FAIL", f"the pack lacks the lock row {lock_row!r} for {text!r}")
            if not lock_row and "| scout |" in (repo / f"{name[:-3]}.pack.md").read_text(encoding="utf-8"):
                return ("FAIL", "an ordinary word in lowercase is in the lock table")
    return ("PASS", "a look-alike card the source writes in lowercase (15 names of the game's own) is locked like the "
                    "table's spelling of it, and so is every card and deck named with one of them: in the lock table of "
                    "both packs, in the look-alike rows, and the other card written for it is blocked without the "
                    "ambiguous-name advice; ordinary words in lowercase and a misspelling are not")


def _t_cn_lock_leaves_names_inside_names_alone() -> tuple[str, str]:
    """CN->EN lock: a name that lies inside a longer name the lock matched
    is not locked on its own — at every occurrence of the longer name, inside
    an old spelling the tables correct, inside a misspelt name the fuzzy pass
    found, and not through the fuzzy pass itself; at every occurrence of the
    misspelt name too. The fuzzy pass reads a window of every length a card
    name has, the one that explains the most characters first (a matched
    name's characters do not count), and finds a card's key by lookup: once
    a misspelt name is found it is a name taken like any other (owner,
    2026-12-27: the old bug is to be fixed).

    「狮鹫学派猎魔人很强。」 is the Griffin Witcher, seven characters. The
    exact lookup matched the whole name, and the fuzzy pass then took the six
    characters after the first, 鹫学派猎魔人, for a misspelt 猫学派猎魔人 and
    locked the Cat Witcher as well: the correct "Griffin Witcher is strong."
    was blocked for lacking it. The exact lookup kept a shorter name out at
    the first occurrence of the longer one only: 松鼠党 twice locked 松鼠,
    and 狮鹫学派猎魔人 twice 狮鹫 and the keyword 猎魔人; 游侠骑士, held by
    陶森特游侠骑士, was locked again where a second one ran into 士兵. The
    old name 雷吉斯的鸣镝动怒 of Regis: Bloodlust, which the tables correct,
    locked 雷吉斯 and 鸣镝动怒 — Patricidal Fury is another card — so that
    "Regis: Bloodlust is strong." was blocked; with the new name in the text
    too, the old one was not even looked at. A misspelt name brought other
    cards with it: 尖瞟女海妖 locked Little Havfrue for its last four
    characters and the Siren for the three inside it, 女海妖之累 the Siren,
    黄金孽鬼象 the Nekker. A misspelt name of seven characters or more was
    never found, since the fuzzy pass read windows of four to six characters
    only: 囧森格林的劝告 locked 伊森格林 for what its name had lost at the
    end, and a misspelt name's last characters with the next one were a
    card of their own (囧侵者奥贝伦很强 locked 奥贝伦很 as Auberon: King). A
    window made of the last character of a name and the words after it was
    read too (希里对好友 locked Bloody Good Friends), and one of a function
    word and a card's name was taken for a misspelt 小女海妖 (和女海妖). In
    the card data of 2026-12-28, 24 card names were locked with a second
    card or keyword through the fuzzy pass: nine of five to seven characters
    and fifteen of eight to fourteen (卓尔坦：矮人战士 locked 矮人战士 as
    another card).

    A misspelt name is still found where it holds a shorter matched name
    inside it (黄金孽鬼象 holds 孽鬼) or begins with one (女海妖之累). What
    lies inside a misspelt name the fuzzy pass found is part of it (女海妖
    inside 尖瞟女海妖 is not the Siren on its own, 护甲 inside 活体护甲 not
    the keyword), and the same name a character shorter is no other card
    (瞟女海妖 is not Little Havfrue). A shorter name that also stands on its
    own in the text stays. A window that is one character and a known name is
    that name with something before it, as one that is a known name and one
    character is that name running on into the text. Two keys that overlap
    only in part (金卡 and 赏金 in 大赏金卡组) keep the rule they always had:
    the one the tables list first is matched, the other only where it does
    not overlap its first occurrence. Every proper-noun card name but the
    one-character 牛 locks itself and nothing else; each card name of seven
    Han characters or more misspelt in its first character is found. A part
    of a name with a separator in it, written as it is in that name, is not
    another card misspelt (艾思娜:布洛克莱昂之怒 with a half-width colon
    locks nothing). At most 25 misspelt names are locked in one text.

    The names are those of the card data of 2026-12-28. A card renamed or
    removed upstream turns some of these red for that, not for the code.
    """
    for source, locked in (
            ("狮鹫学派猎魔人很强。", {"狮鹫学派猎魔人": "Griffin Witcher"}),
            ("毒蛇学派猎魔人很强。", {"毒蛇学派猎魔人": "Viper Witcher"}),
            ("尖啸女海妖很强。", {"尖啸女海妖": "Deafening Siren"}),
            ("入侵者奥贝伦很强。", {"入侵者奥贝伦": "Auberon: Invader"}),
            ("橡树之地护卫很强。", {"橡树之地护卫": "Duén Canell Guardian"}),
            ("狮鹫学派猎魔人很强，狮鹫学派猎魔人也贵。", {"狮鹫学派猎魔人": "Griffin Witcher"}),
            ("松鼠党很强，松鼠党也贵。", {"松鼠党": "Scoia'tael"}),
            ("松鼠党很强，松鼠党也贵，松鼠是另一张卡。", {"松鼠": "Squirrel", "松鼠党": "Scoia'tael"}),
            ("孽鬼很强，孽鬼跳松也是。", {"孽鬼": "Nekker", "孽鬼跳松": "孽鬼跳松"}),
            ("雷吉斯的鸣镝动怒很强。", {"雷吉斯的鸣镝动怒": "Regis: Bloodlust"}),
            ("雷吉斯的鸣镝动怒很强，雷吉斯的鸣镝动怒也贵。", {"雷吉斯的鸣镝动怒": "Regis: Bloodlust"}),
            ("雷吉斯的鸣镝动怒和鸣镝动怒都很强。", {"雷吉斯的鸣镝动怒": "Regis: Bloodlust", "鸣镝动怒": "Patricidal Fury"}),
            ("雷吉斯的鸣镝动怒和雷吉斯都很强。", {"雷吉斯": "Regis", "雷吉斯的鸣镝动怒": "Regis: Bloodlust"}),
            ("雷吉斯：血欲化身很强。", {"雷吉斯：血欲化身": "Regis: Bloodlust"}),
            # The old spelling beside the new one: the new one is locked, the
            # old one is still a name whose parts are not locked on their own.
            ("雷吉斯的鸣镝动怒和雷吉斯：血欲化身都很强。", {"雷吉斯：血欲化身": "Regis: Bloodlust"}),
            ("雷吉斯：血欲化身和雷吉斯的鸣镝动怒、雷吉斯都很强。", {"雷吉斯": "Regis", "雷吉斯：血欲化身": "Regis: Bloodlust"}),
            # A key that overlaps a longer name only in part.
            ("陶森特游侠骑士 陶森特游侠骑士兵", {"陶森特游侠骑士": "Toussaintois Knight-Errant"}),
            ("雷吉斯：高阶吸血鬼 雷吉斯：高阶吸血鬼婆", {"雷吉斯：高阶吸血鬼": "Regis: Higher Vampire"}),
            ("加强型弩炮 加强型弩炮击", {"加强型弩炮": "Reinforced Ballista"}),
            ("梅里泰利很强。", {"梅里泰利": "Melitele"}),
            ("孽鬼很强，黄金孽鬼象也强。", {"孽鬼": "Nekker", "黄金孽鬼象": "Golden Nekker"}),
            # A misspelt name the fuzzy pass found is a name: its parts and
            # its shorter windows are not locked on their own.
            ("尖瞟女海妖很强。", {"尖瞟女海妖": "Deafening Siren"}),
            ("这根本不再是活体护甲了。", {"活体护甲": "Living Armor"}),
            # A misspelt name longer than six characters is found as itself,
            # and its parts are not other cards.
            ("伊森囧林的劝告很强。", {"伊森囧林的劝告": "Isengrim's Council"}),
            ("女海妖之累很强。", {"女海妖之累": "Tears of Siren"}),
            # The last characters of a misspelt name with the character after
            # it are not a card of their own (奥贝伦很 is not 奥贝伦王).
            ("囧侵者奥贝伦很强。", {"囧侵者奥贝伦": "Auberon: Invader"}),
            # A matched name with the beginning of the next, misspelt one is
            # not a misspelt card (松鼠党佣兵 is not 松鼠党新兵). A misspelt
            # name that holds a matched name at its start is still found.
            ("松鼠党佣兵囧约很强。", {"松鼠党": "Scoia'tael", "佣兵囧约": "Mercenary Contract"}),
            ("熊学派猎魔人军需囧很强。", {"熊学派猎魔人军需囧": "Bear Witcher Quartermaster"}),
            # A function word before a card's name is not a misspelt first
            # character of a longer one.
            ("和女海妖都很强。", {"女海妖": "Siren"}),
            # A misspelt name written twice: the name inside it is part of it
            # the second time as well.
            ("尖瞟女海妖很强，尖瞟女海妖也贵。", {"尖瞟女海妖": "Deafening Siren"}),
            ("小局开始时和女海妖冰巨魔。", {"小局开始时": "at the start of the round", "女海妖": "Siren", "冰巨魔": "Ice Troll"}),
            # The last character of a matched name with the words after it is
            # not a window: 里对好友 is not a misspelt card.
            ("希里对好友很强。", {"希里": "Ciri"}),
            # A part of a name with a separator in it, written as it is in
            # that name, is not another card misspelt. With the separator
            # written otherwise, the whole name is not matched: 布洛克莱昂之怒
            # is then not the card 布洛克莱昂之水, nor 海上恶狼 the 海上恶魔.
            ("艾思娜:布洛克莱昂之怒很强。", {}),
            ("哈尔玛:海上恶狼很强。", {}),
            # What the fix keeps. Two keys that overlap only in part are left
            # to the order they always had (金卡 comes first; 赏金 is matched
            # only where it does not overlap the first 金卡).
            ("金卡很贵，大赏金卡组现在很弱。", {"金卡": "gold", "赏金": "bounty"}),
            ("大赏金卡组现在很弱。", {"金卡": "gold"})):
        terms = {term: info.get("canonical_en") for term, info in _lock_from(source, "cnen")["terms"].items()}
        if terms != locked:
            return ("FAIL", f"{source!r} locks {terms}, not {locked}")
    # A corrected name is a matched name too: no fuzzy window runs into it
    # and no keyword inside it is locked on its own (checked on a made-up
    # correction, since the old spellings of the tables hold cards only).
    # Beside the new spelling it adds no lock, and the fuzzy pass does not
    # take it for a misspelt card either, though it is one character away
    # from the Griffin Witcher.
    authority = TermAuthority()
    authority._cn_corrections["大鹫学派猎魔人"] = "狮鹫学派猎魔人"
    for source, locked in (
            ("大鹫学派猎魔人很强。", {"大鹫学派猎魔人": "Griffin Witcher"}),
            ("大鹫学派猎魔人和狮鹫学派猎魔人都很强。", {"狮鹫学派猎魔人": "Griffin Witcher"})):
        got = {r["term"]: r["canonical_en"] for r in authority.get_all_for_text_cn(source)}
        if got != locked:
            return ("FAIL", f"{source!r} (made-up correction) locks {got}, not {locked}")

    for source, translation, expected in (
            ("狮鹫学派猎魔人很强。", "Griffin Witcher is strong.", []),
            ("雷吉斯的鸣镝动怒很强。", "Regis: Bloodlust is strong.", []),
            ("松鼠党很强，松鼠党也贵。", "Scoia'tael is strong, and expensive too.", []),
            ("梅里泰利很强。", "Melitele is strong.", []),
            ("雷吉斯的鸣镝动怒和鸣镝动怒都很强。", "Regis: Bloodlust and Patricidal Fury are both strong.", []),
            ("雷吉斯的鸣镝动怒和雷吉斯：血欲化身都很强。", "Regis: Bloodlust is strong in both.", []),
            ("尖瞟女海妖很强。", "Deafening Siren is strong.", []),
            ("伊森囧林的劝告很强。", "Isengrim's Council is strong.", []),
            ("囧侵者奥贝伦很强。", "Auberon: Invader is strong.", []),
            ("松鼠党佣兵囧约很强。", "Scoia'tael and the Mercenary Contract are strong.", []),
            ("熊学派猎魔人军需囧很强。", "Bear Witcher Quartermaster is strong.", []),
            ("小局开始时和女海妖冰巨魔。", "At the start of the round, the Siren and the Ice Troll.", []),
            ("希里对好友很强。", "Ciri is strong against good friends.", []),
            ("艾思娜:布洛克莱昂之怒很强。", "Eithné: Wrath of Brokilon is strong.", []),
            ("尖瞟女海妖很强，尖瞟女海妖也贵。", "Deafening Siren is strong, and expensive too.", []),
            ("陶森特游侠骑士 陶森特游侠骑士兵", "Toussaintois Knight-Errant, twice over.", []),
            ("狮鹫学派猎魔人很强。", "Cat Witcher is strong.", ["狮鹫学派猎魔人 -> Griffin Witcher"]),
            ("雷吉斯的鸣镝动怒很强。", "Regis is strong.", ["雷吉斯的鸣镝动怒 -> Regis: Bloodlust"]),
            ("这根本不再是活体护甲了。", "This is no longer armor at all.", ["活体护甲 -> Living Armor"])):
        violations = _gate(source, translation, "cnen")
        missing = [part for part in expected if not any(part in violation for violation in violations)]
        if missing or (not expected and violations):
            return ("FAIL", f"{source!r} with {translation!r}: missing {missing}, violations {violations}")

    # Every proper-noun card name but the one-character 牛 (a fresh
    # authority, without the made-up correction; the lock reads no key of one
    # character) locks itself alone: no fuzzy window inside it is read, and
    # none of the windows that cross into it or out of it is a card.
    clean = TermAuthority()
    index = clean._cn_to_ens_index()
    names = sorted(cn for cn, entries in index.items()
                   if len(cn) >= 2 and all(e.get("type") == "card" for e in entries))
    for name in names:
        got = {r["term"] for r in clean.get_all_for_text_cn(name + "很强。")}
        if got != {name}:
            return ("FAIL", f"{name}很强。 locks {sorted(got)}")
    # Every proper-noun card name of seven Han characters or more, misspelt
    # in its first character: found through a window of its length — the lock
    # holds the misspelt window alone, for a card one character away from it.
    # Where two names are (囧色突变诱发物 is one character from the red, the
    # green and the blue mutagen), the one the tables list first is the card,
    # as for any misspelling.
    long_names = sorted(cn for cn, entries in index.items()
                        if len(cn) >= 7 and all(e.get("type") == "card" for e in entries) and all("一" <= c <= "鿿" for c in cn))
    for name in long_names:
        bad = "囧" + name[1:]
        got = {r["term"]: r["canonical_en"] for r in clean.get_all_for_text_cn(bad + "很强。")}
        near = [e["canonical_en"] for k, entries in index.items() if len(k) == len(bad)
                and sum(1 for a, b in zip(k, bad) if a != b) == 1 for e in entries]
        if list(got) != [bad] or got[bad] not in near:
            return ("FAIL", f"{bad}很强。 locks {got}; one character away: {near}")
    # No more than 25 misspelt names are locked in one text (the cap the
    # fuzzy pass has always had): 30 in one text lock 25 of them. Two card
    # names can misspell into the same form (科德温骑士 and 科德温骑兵 both
    # give 科德温骑囧): it is taken once.
    misspelt = []
    for name in names:
        if len(name) < 4 or not all("一" <= c <= "鿿" for c in name):
            continue
        bad = name[:-1] + "囧"
        if bad not in misspelt and {r["term"]: r["match_type"] for r in clean.get_all_for_text_cn(bad + "很强。")} == {bad: "cn_fuzzy"}:
            misspelt.append(bad)
        if len(misspelt) == 30:
            break
    fuzzy = [r["term"] for r in clean.get_all_for_text_cn("，".join(misspelt) + "很强。") if r["match_type"] == "cn_fuzzy"]
    if len(misspelt) < 30 or len(fuzzy) != 25 or not set(fuzzy) <= set(misspelt):
        return ("FAIL", f"30 misspelt names in one text lock {len(fuzzy)} of them through the fuzzy pass, not 25: {fuzzy}")
    return ("PASS", f"CN->EN lock: a name inside a longer matched name is not locked on its own — at any occurrence, "
                    f"inside an old spelling the tables correct or a misspelt name the fuzzy pass found, and not through "
                    f"the fuzzy pass; each of the {len(names)} proper-noun card names of two characters or more locks "
                    f"itself alone; each of the {len(long_names)} card names of seven Han characters or more misspelt in "
                    "its first character is found as a card one character away; 25 misspelt names at most in one text")


def _t_style_rules_spare_correct_text() -> tuple[str, str]:
    """EN->CN style rules no longer block correct translations: the adverb 一点
    (有一点强, 多一点增益), a Markdown link kept from the source, 免费, and as
    many "N for N" as the source itself states. The controls (a real numeral,
    获得一点充能, parentheses the translator wrote, 费, a reversed pair, a second
    copied "N人口N战力") still block — in both the checker and the Phase C rules,
    which each carry a copy.

    The same run covers two keyword words inside ordinary English phrases
    (in order to — across a line break too —, a gold mine): they are not locked
    there, while the keyword itself still is (金卡, 指令). And it covers the
    five official card names that contain 费 (希拉德·费兹奥耶斯泰兰, 邓戈·费特,
    费边·黑尔, 费卡特, 费恩·瓦·盖内尔): Phase C reads the translation without the
    official card names it uses, because their characters belong to the name —
    while the same characters outside a card name, or in a mis-written name,
    still trip the rule.

    The same run draws the line for code and links. A Markdown link is syntax
    in every case, kept from the source, built around a source address or
    added by the translator: its target `](url)` is never read as an English
    bracket. Code is only the source's: `4费` in a code span the translator
    wrote is still a forbidden provision term, where the source's own code
    span is left alone — also when that code holds a link target, or the
    translator's does. A stray `](` inside the translator's inline code is
    not a link target and does not hide the bracket that follows it."""
    pass_cases = [
        ("这张卡有一点强，差一点就赢了。", "这张卡有一点强，差一点就赢了。", "numeral"),
        ("It is a 4 for 4 unit.", "它是4人口4战力的单位。", "identical"),
        ("免费拿到这张卡。", "免费拿到这张卡。", "forbidden provision"),
        ("看[这份攻略](https://example.com/x)就懂了。", "看[这份攻略](https://example.com/x)就懂了。", "parentheses"),
        ("See https://example.com/x for more.", "更多见[这里](https://example.com/x)。", "parentheses"),
        ("This deck is strong.", "这套卡组很强，见[攻略](https://example.com/y)。", "parentheses"),
        ("The snippet `f(x) [a](b)` is literal.", "这段代码`f(x) [a](b)`是原样。", "parentheses"),
        ("Example:\n\n```\n[a](b) 4费\n```\n\nDone.", "示例：\n\n```\n[a](b) 4费\n```\n\n完。", "forbidden provision"),
        ("I built the deck this way in order to win round one.", "我这样组牌是为了赢下第一局。", "ordinary phrase: in order to"),
        ("I built the deck this way in order\nto win round one.", "我这样组牌是为了赢下第一局。", "ordinary phrase: in order to, line break"),
        ("a gold mine of Gwent content", "昆特内容的一座金矿", "ordinary phrase: gold mine"),
        ("Shilard Fitz-Oesterlen, Djenge Frett, Fabian Hale, Fercart and Ffion var Gaernel see play.",
         "希拉德·费兹奥耶斯泰兰、邓戈·费特、费边·黑尔、费卡特和费恩·瓦·盖内尔都能上场。", "official card names containing 费"),
        ("A bit more boost never hurts.", "多一点增益总没错。", "adverb 多一点"),
        ("I was short of a bit of damage.", "差一点伤害就够了。", "adverb 差一点"),
    ]
    block_cases = [
        ("This card has 5 power.", "这张卡有五点战力。", "numerals"),
        ("This card deals 1 damage.", "这张卡有一点伤害。", "numerals"),
        ("This card gains 1 charge.", "这张卡获得一点充能。", "numerals"),
        ("This card has 11 power.", "这张卡有十一点战力。", "「十一点」"),
        ("This deck is strong.", "这套卡组 (SK) 很强。", "parentheses"),
        ("This deck is strong.", "这套卡组很强([攻略](https://example.com/y))。", "parentheses"),
        ("This card costs 4 provisions.", "这张卡4费。", "forbidden provision"),
        ("This card costs 4 provisions.", "这张卡`4费`。", "forbidden provision"),
        ("This deck is strong.", "这套卡组很强，`f(x) [a](b)`。", "parentheses"),
        ("This deck is strong.", "这套卡组很强：\n\n```\n[a](b) 4费\n```", "forbidden provision"),
        ("This deck is strong.", "这套卡组`a](b` (SK) 很强。", "parentheses"),
        ("It is a 5 for 4 unit.", "它是4人口4战力的单位。", "identical"),
        ("Renfri is 4 for 4. Draug is 5 for 4.", "伦弗里是4人口4战力。德劳格是4人口4战力。", "identical"),
        ("It is a gold card.", "它是一张金色卡。", "gold」 -> 金卡"),
        ("Order NR took a nerf.", "命令北被削了。", "order」 -> 指令"),
        ("It costs too many provisions.", "它的费用太高。", "forbidden provision"),
        ("Shilard Fitz-Oesterlen sees play.", "夏拉德·费兹·奥斯特伦能上场。", "Shilard Fitz-Oesterlen」 -> 希拉德·费兹奥耶斯泰兰"),
        ("See https://example.com/x for more.", "更多见(https://example.com/x)。", "「(https://example.com/x)」"),
    ]
    with tempfile.TemporaryDirectory() as td:
        repo, env = _fresh_repo(td)
        src, out = repo / "s.md", repo / "t.md"

        def finish(source: str, translation: str) -> str:
            src.write_text(source + "\n", encoding="utf-8")
            out.write_text(translation + "\n", encoding="utf-8")
            (repo / "s.gate.json").unlink(missing_ok=True)
            r = _run(repo, ["finish", str(out), "--source", str(src), "--direction", "encn"], env)
            return r.stdout if r.returncode else ""

        for source, translation, label in pass_cases:
            output = finish(source, translation)
            if output:
                shown = [line.strip() for line in output.splitlines() if line.startswith("   - ")]
                return ("FAIL", f"{label}: a correct translation is still blocked: {shown[:3]}")
        for source, translation, label in block_cases:
            if label not in finish(source, translation):
                return ("FAIL", f"{label}: a wrong translation is no longer blocked")
        # The hint quotes what the translator wrote, link and all: the rule
        # reads the text with the link target blanked.
        hint = finish("This deck is strong.", "这套卡组很强([攻略](https://example.com/y))。")
        if "「([攻略](https://example.com/y))」" not in hint:
            return ("FAIL", "the parentheses hint no longer quotes the link the translator wrote")
    return ("PASS", "style rules: 一点 (adverb) / links kept, built or added / 免费 / source N-for-N / "
                     "in order to / gold mine pass; numerals, written parentheses, 费 (in the "
                     "translator's code span too), reversed pairs, wrong keyword renderings still block")


def _t_cjk_absorb() -> tuple[str, str]:
    sup, degraded = _build_cjk_suppress({})
    if degraded:
        return ("FAIL", f"healthy references flagged degraded: {degraded}")
    bare = count_occurrences("玩家用了冒牌希里解场", ["希里"])
    fixed = count_occurrences("玩家用了冒牌希里解场", ["希里"], cjk_suppress=sup)
    real = count_occurrences("我用希里解场", ["希里"], cjk_suppress=sup)
    if not (bare == 1 and fixed == 0 and real == 1):
        return ("FAIL", f"CJK absorb broken: bare={bare} fixed={fixed} real={real}")
    # A deck nickname absorbs the keywords it is built from, like any longer
    # name: 赤诚 inside 赤诚骑士北 is not a rendering of a Devotion mentioned
    # on its own. Leaving nicknames out let "Devotion matters" pass as 忠诚度.
    if count_occurrences("赤诚骑士北回来了。", ["赤诚"], cjk_suppress=sup) != 0:
        return ("FAIL", "a deck nickname no longer absorbs the keyword inside it")
    if count_occurrences("赤诚骑士北回来了。赤诚很关键。", ["赤诚"], cjk_suppress=sup) != 1:
        return ("FAIL", "a keyword mentioned on its own next to the nickname is no longer found")
    # A slashed cell lists several writings of one term (攻城北 / 围攻北). The
    # string as a whole is no name: left in the set, it absorbed both writings
    # when a translation copied the cell as written.
    if any("/" in n for n in sup):
        return ("FAIL", "a slashed list of writings is in the absorb set")
    copied = _gate("Siege NR is strong this patch.", "攻城北 / 围攻北这个版本很强。", "encn")
    if copied:
        return ("FAIL", f"a translation that copies the slashed cell is blocked: {copied}")
    if not stands_alone("攻城北 / 围攻北", "攻城北", TermAuthority().cn_entries):
        return ("FAIL", "stands_alone: a slashed cell counts as a longer name that covers its writings")
    # The same for the Chinese a lock's own variants carry (no table row does
    # it today; a lock built elsewhere may).
    variant_lock = {"terms": {"siege nr": {"cn": "", "variants": [{"en": "siege nr", "cn": "攻城北 / 围攻北"}]}}}
    sup_lock, _ = _build_cjk_suppress(variant_lock)
    if "攻城北 / 围攻北" in sup_lock:
        return ("FAIL", "a slashed cell among a lock's variants is in the absorb set")
    return ("PASS", "CJK absorb: 希里 in 冒牌希里 -> NOT-present; real adjacency stays; "
                    "a nickname absorbs its keyword the same way; a slashed cell is no name")


def _t_true_unknown() -> tuple[str, str]:
    ta = TermAuthority()
    en_res = ta.get_all_for_text("The Zyxqwopt card and a Blarghuffle unit appear.")
    cn_res = ta.get_all_for_text_cn("卡兹克沃普和弗拉古弗尔是虚构词。")
    bogus_en = [r["term"] for r in en_res
                if r["term"].lower() in ("zyxqwopt", "blarghuffle")]
    bogus_cn = [r["term"] for r in cn_res
                if r["term"] in ("卡兹克沃普", "弗拉古弗尔")]
    if bogus_en or bogus_cn:
        return ("FAIL", f"unknown words falsely locked: en={bogus_en} cn={bogus_cn}")
    return ("PASS", "True unknown: fabricated out-of-dict words not falsely locked")


def _t_h1_guard_fail_closed() -> tuple[str, str]:
    """An unusable lock (corrupted, or of the wrong shape) reaches the guard as
    [checker error], never as a PASS.

    completeness_guard runs term_enforcer once, in its term_authority check
    (check 5). A lock term_enforcer cannot read makes it exit without a usable
    envelope; the guard must turn that into a failing check that carries a
    "[checker error]" violation and exit 1 — a checker that could not run must
    NOT read as "no violations"."""
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td) / "translated.txt"
        tp.write_text("这张卡很强。", encoding="utf-8")
        bad = Path(td) / "lock.json"
        bad.write_text("{broken json", encoding="utf-8")
        r = run_utf8(
            [sys.executable, str(SCRIPT_DIR / "completeness_guard.py"), str(tp),
             "--lock", str(bad), "--direction", "encn", "--json"],
            timeout=120)
        # A lock that parses but has the wrong shape: no usable envelope from
        # term_enforcer either — same clause, same verdict.
        shaped = Path(td) / "shaped.json"
        shaped.write_text("null", encoding="utf-8")
        r2 = run_utf8(
            [sys.executable, str(SCRIPT_DIR / "completeness_guard.py"), str(tp),
             "--lock", str(shaped), "--direction", "encn", "--json"],
            timeout=120)
    verdicts = []
    for run in (r, r2):
        try:
            data = json.loads(run.stdout)["data"]
        except (json.JSONDecodeError, KeyError) as e:
            return ("FAIL", f"guard stdout not clean JSON: {e}: {run.stdout[:200]}")
        ta = next((c for c in data.get("checks", []) if c.get("name") == "term_authority"), {})
        verdicts.append((run.returncode, data.get("all_passed"), ta.get("passed"),
                         [v.get("term") for v in ta.get("violations", [])]))
    # (exit, all_passed, term_authority passed, violation terms)
    if verdicts != [(1, False, False, ["[checker error]"])] * 2:
        return ("FAIL", f"an unusable lock is not fail-closed in the guard: {verdicts}")
    return ("PASS", "H1 fail-closed: a corrupted lock and a wrong-shaped lock -> guard term_authority "
                    "[checker error], BLOCKED")


def _t_h2_fix_applies() -> tuple[str, str]:
    """--fix rewrites 费->人口 in the file, and the re-check is clean."""
    with tempfile.TemporaryDirectory() as td:
        trans = Path(td) / "translated.txt"
        trans.write_text("这张12费换8战力的卡很多人带。\n", encoding="utf-8")
        r = run_utf8(
            [sys.executable, str(SCRIPT_DIR / "check_translation.py"),
             str(trans), "--fix", "--direction", "encn"],
            timeout=60)
        fixed = trans.read_text(encoding="utf-8")
    if "Auto-fixed" not in r.stdout or r.returncode != 0:
        return ("FAIL", f"--fix did not resolve the issue (exit {r.returncode}): {r.stdout[:300]}")
    if fixed != "这张12人口换8战力的卡很多人带。\n":
        return ("FAIL", f"--fix wrote back something else: {fixed!r}")
    return ("PASS", "H2: --fix rewrites 费→人口 in place and the re-check is clean")


def _t_m9_guard_lock_build_fail() -> tuple[str, str]:
    """Guard with --source whose lock build fails -> TA status=error, BLOCKED."""
    with tempfile.TemporaryDirectory() as td:
        trans = Path(td) / "translated.txt"
        trans.write_text("这张卡很强。\n", encoding="utf-8")
        bad_source = Path(td) / "a_directory.md"  # a directory: lock build must fail
        bad_source.mkdir()
        r = run_utf8(
            [sys.executable, str(SCRIPT_DIR / "completeness_guard.py"),
             str(trans), "--source", str(bad_source), "--direction", "encn", "--json"],
            timeout=120)
        try:
            data = json.loads(r.stdout)["data"]
        except (json.JSONDecodeError, KeyError) as e:
            return ("FAIL", f"guard stdout not clean JSON: {e}: {r.stdout[:200]}")
    checks = {c["name"]: c for c in data.get("checks", [])}
    ta = checks.get("term_authority", {})
    if (data.get("all_passed") is not False or ta.get("passed") is not False
            or ta.get("status") != "error" or r.returncode != 1):
        return ("FAIL", f"lock build failure not fail-closed: ta={ta} exit={r.returncode}")
    return ("PASS", "M9: --source lock build failure -> TA status=error, BLOCKED")


def _t_m5_degradation_signal() -> tuple[str, str]:
    """TermAuthority load failure -> degraded list + enforce_terms data.warnings."""
    import term_enforcer
    orig = term_enforcer.get_term_authority

    def _boom():
        raise RuntimeError("simulated load failure")

    term_enforcer.get_term_authority = _boom
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            _sup, degraded = _build_cjk_suppress({})
            res = _enforce("Ciri is strong.", "希里很强。", "encn")
    finally:
        term_enforcer.get_term_authority = orig
    if not degraded:
        return ("FAIL", "TA load failure produced no degradation warning")
    if not res.get("warnings"):
        return ("FAIL", "enforce_terms result missing warnings (degradation not in data)")
    return ("PASS", "M5: TA load failure -> degraded list + enforce_terms data.warnings")


def _t_m5_consumer_propagation() -> tuple[str, str]:
    """Degraded term_enforcer -> the guard's term_authority check fails, exit 1.

    Locks the CONSUMER side of M5 (the producer side is _t_m5_degradation_signal):
    when TermAuthority fails to load inside the term_enforcer subprocess, its
    data.warnings must surface in completeness_guard's term_authority check as
    a "[checker warning]" violation that fails the check and the exit code —
    otherwise a degraded run reads as a false PASS. Degradation is triggered by
    appending a non-UTF-8 byte to the terminology_map.md of a TEMP COPY of
    scripts/ + references/ (scripts resolve references relative to
    __file__.parent.parent, so the copy is self-contained) — the tracked repo
    tree is never touched, so even SIGKILL mid-test cannot corrupt it.
    """
    lock = _lock_from("Ciri is strong.", "encn")  # built while references are healthy
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        shutil.copytree(SCRIPT_DIR, root / "scripts",
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(SCRIPT_DIR.parent / "references", root / "references")
        (root / "references" / "terminology_map.md").write_bytes(b"\xff")  # non-UTF-8
        tp = root / "translated.txt"
        tp.write_text("这张卡很强。\n", encoding="utf-8")
        lp = root / "lock.json"
        lp.write_text(json.dumps(lock, ensure_ascii=False), encoding="utf-8")
        r = run_utf8(
            [sys.executable, str(root / "scripts" / "completeness_guard.py"),
             str(tp), "--lock", str(lp), "--direction", "encn", "--json"],
            timeout=60)
    try:
        envelope = json.loads(r.stdout)
        data = envelope["data"]
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        return ("FAIL", f"guard stdout not a clean JSON envelope: {e}: {r.stdout[:200]}")
    ta = next((c for c in data.get("checks", []) if c.get("name") == "term_authority"), {})
    if not any(v.get("term") == "[checker warning]" for v in ta.get("violations", [])):
        return ("FAIL", f"degradation warning not propagated to the guard: {ta}")
    if r.returncode != 1 or data.get("all_passed") is not False or ta.get("passed") is not False:
        return ("FAIL", f"a degraded run must BLOCK (exit {r.returncode}, all_passed={data.get('all_passed')})")
    return ("PASS", "M5 consumer: degraded term_enforcer -> guard term_authority [checker warning] + exit 1")


def _t_subprocess_timeout_str() -> tuple[str, str]:
    """C1: run_utf8 normalizes TimeoutExpired.stdout/.stderr to str.

    POSIX raises TimeoutExpired with partial output as undecoded BYTES (only
    the Windows branch backfills decoded str); both run_script* handlers
    concatenate e.stdout into str diagnostics, so a child that wrote anything
    before hanging crashed the handler itself (TypeError) instead of
    reporting "[timeout]". Locks the single-point normalization in run_utf8.

    Platform scope: the bytes-vs-str distinction only exists on POSIX — on
    Windows this test passes with or without the normalization (the bug was
    never there), so this is a POSIX-side guard, not a cross-platform one.
    """
    child = ("import sys, time; "
             "print('partial输出', flush=True); "
             "print('err部分', file=sys.stderr, flush=True); "
             "time.sleep(30)")
    try:
        run_utf8([sys.executable, "-c", child], timeout=1)
    except subprocess.TimeoutExpired as e:
        if not isinstance(e.stdout, str) or not isinstance(e.stderr, str):
            return ("FAIL",
                    f"TimeoutExpired output not str: stdout={type(e.stdout).__name__}, "
                    f"stderr={type(e.stderr).__name__}")
        if "partial输出" not in e.stdout or "err部分" not in e.stderr:
            return ("FAIL",
                    f"partial output lost: stdout={e.stdout!r} stderr={e.stderr!r}")
        return ("PASS", "C1: TimeoutExpired stdout/stderr normalized to str, partial output intact")
    return ("FAIL", "run_utf8 did not raise TimeoutExpired for a sleeping child")


def _t_phase_c_ambiguous_direction() -> tuple[str, str]:
    """I1: encn-06 forwards the task direction into check_translation.

    The direction is a required parameter that is never inferred, so the
    ambiguous gate inside check_ambiguous_names can only run for the task's
    direction. Locks the forwarding: on heavily mixed text (English prose
    around a short Chinese fragment) bare "Roche" (two cards share the base
    name) must be flagged when the direction is encn.
    """
    text = "Roche is great. " * 40 + "罗契很强。"
    issues, _manual = run_phase_c_check(
        text, "encn", SCRIPT_DIR.parent / "references")
    if not any("ambiguous name:" in i for i in issues):
        return ("FAIL", f"encn-06 silent on mixed text with explicit encn: {issues}")
    return ("PASS", "I1: encn-06 ambiguous gate fires on mixed text under explicit encn")


def _t_direction_required() -> tuple[str, str]:
    """D1: every direction-taking command rejects a missing --direction (exit 2).

    Direction is the task's own parameter. It used to be inferred from the
    text by a character-ratio heuristic, which reads a Chinese source full of
    English card names as English — prepare then built an EN->CN pack and the
    gate pushed the translation toward Chinese. A missing direction must be an
    argument error, never a guess.
    """
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "source.md"
        src.write_text("Golden Nekker, Royal Decree, Roche: Cold Blood, Lacerate, "
                       "Geralt: Igni 这套很稳。\n", encoding="utf-8")
        cases = [
            ("translate.py", ["prepare", str(src)]),
            ("translate.py", ["finish", str(src), "--source", str(src)]),
            ("translate.py", ["run", str(src)]),
            ("auto_pipeline.py", ["pre", str(src)]),
            ("context_lock.py", ["build", str(src), "--output", str(Path(td) / "out.json")]),
            ("term_enforcer.py", [str(src), "--source", str(src)]),
            ("check_translation.py", [str(src)]),
            ("phase_c_check.py", [str(src)]),
            ("completeness_guard.py", [str(src)]),
        ]
        for script, args_ in cases:
            r = run_utf8([sys.executable, str(SCRIPT_DIR / script), *args_], timeout=60)
            if r.returncode != 2 or "--direction" not in (r.stderr or ""):
                return ("FAIL", f"{script} {args_[0]}: missing --direction not rejected "
                                f"(exit {r.returncode}): {(r.stderr or r.stdout)[-160:]}")
        if src.with_name("source.pack.md").exists():
            return ("FAIL", "a pack was written although --direction was missing")

    # The doc guard judges commands where commands are written, and only there.
    import health_check

    def lacking(text: str) -> list[str]:
        return health_check._commands_lacking_direction(text)[0]

    # Each entry is a documented command without --direction and must be caught.
    # (The second one is the shape SKILL.md's own examples use: a code fence
    # inside a blockquote.)
    caught = [
        "```\npython scripts/translate.py prepare source.md\n```",
        "> ```bash\n> # 0. a comment line\n> python scripts/translate.py finish translated.txt --source source.md\n> ```",
        "run `context_lock.py build source.md` first",
        '| 1 | `translate.py prepare source.md --lite` | x |',
        '```\n"$PY" scripts/check_translation.py translated.txt\n```',
        "```\npy scripts/translate.py prepare source.md\n```",
        "```\npython3 -B scripts/translate.py prepare source.md # TODO pass --direction\n```",
        "```\npython scripts/translate.py prepare source.md\t# --direction\n```",
        "```\npython3 -m scripts.translate prepare source.md\n```",
        "```\n./scripts/check_translation.py translated.txt\n```",
        "```\npython scripts/translate.py prepare s.md --direction encn && "
        "python scripts/translate.py finish t.txt --source s.md\n```",
        "```\npython scripts/translate.py prepare source.md, then finish with the same --direction.\n```",
        "```\npython scripts/translate.py prepare source.md, then "
        "python scripts/translate.py finish t.txt --direction encn\n```",
        # A comma before the script name must neither crash the guard nor
        # hide the command: inside a token it is ignored, and after a prose
        # comma the rest of the line is judged as its own command.
        "```\n./skill,v2/scripts/translate.py prepare source.md\n```",
        "```\npython a,b/translate.py prepare source.md\n```",
        "```\npython a, b/translate.py prepare source.md\n```",
        # A comment that is itself a commented-out command is still a command,
        # and a commented-out command line is judged like any command line:
        # every command on it, indented or not, inside a fence or an indented block.
        "```\n# python scripts/translate.py prepare source.md\n```",
        "```\n# python scripts/translate.py prepare source.md --direction encn; "
        "python scripts/translate.py finish t.txt --source s.md\n```",
        "```\n    # python scripts/translate.py prepare source.md\n```",
        "Intro:\n\n    # python scripts/translate.py prepare source.md\n\nOutro.",
        # The module form is read on every command of a line, not only the first.
        "```\npython3 -m scripts.translate prepare s.md --direction encn && "
        "python3 -m scripts.translate finish t.txt --source s.md\n```",
        # An apostrophe that never closes is not a quote: the comment is stripped.
        "```\npython scripts/translate.py prepare O'Brien.md  # add --direction\n```",
        # Indented code blocks and backtick spans with a text prefix are commands too.
        "Intro:\n\n    python scripts/translate.py prepare source.md\n\nOutro.",
        "> Intro:\n>\n>     python scripts/translate.py prepare source.md",
        "the `old: python scripts/translate.py prepare source.md` call",
        # A 3-backtick line does not close a 4-backtick fence.
        "````\n```\n````\n\n```python\npython scripts/translate.py prepare source.md\n```",
    ]
    for text in caught:
        if not lacking(text):
            return ("FAIL", f"doc guard let a command without --direction through: {text[:70]!r}")
    # None of these states a violating command and none may be reported.
    allowed = [
        "Without --direction, python scripts/translate.py prepare exits with code 2.",
        "Before this fix, python scripts/translate.py prepare source.md guessed the direction.",
        "```\npython scripts/translate.py prepare \"my #1 deck.md\" --direction encn\n```",
        # A script that takes no direction at all is not a direction command,
        # and a script whose name merely ends with a direction script's name
        # is not that script.
        '```\npython3 scripts/lookup.py "Geralt" --plain\n```',
        "```\npython3 scripts/retranslate.py source.md translated.md\n```",
        "run `translate.py finish` after translating",
        '```\npython3 "$SK/scripts/translate.py" prepare /tmp/a.md --direction encn --lite && \\\n'
        "cat /tmp/a.pack.md\n```",
        # A reference that only names the script and its options is not a command.
        "use `check_translation.py --fix` to repair",
        # A comment that talks about a command is prose — whatever separators
        # it holds: the marker is read before the line is split into commands,
        # so a command after the separator is still inside the comment.
        "```\n# this replaces the old python scripts/translate.py prepare source.md call\n```",
        "```\n# step 1; python scripts/translate.py prepare source.md\n```",
        "```\n# step 1 && python scripts/translate.py finish t.txt --source s.md\n```",
        "```\n# step 1 | python scripts/translate.py finish t.txt --source s.md\n```",
        # A comma inside an argument does not end the command.
        "```\npython scripts/translate.py prepare \"patch, notes.md\" --direction encn\n```",
        # A trailing comment runs to the end of the line, separators included:
        # a command it mentions is not judged, in a fence or an indented block.
        "```\npython scripts/translate.py prepare source.md --direction encn  # old form; "
        "python scripts/translate.py prepare source.md\n```",
        "```\npython scripts/translate.py prepare source.md --direction encn  # old form | "
        "python scripts/translate.py prepare source.md\n```",
        "Intro:\n\n    python scripts/translate.py prepare source.md --direction encn  # old form; "
        "python scripts/translate.py prepare source.md\n\nOutro.",
        "```\n# python scripts/translate.py prepare source.md --direction encn  # old form; "
        "python scripts/translate.py finish t.txt\n```",
        # An interpreter flag ending in a prose comma cuts the match short of
        # the script name: no readable command, so skipped — never crashed on.
        "```\npython -x, scripts/translate.py prepare source.md\n```",
    ]
    for text in allowed:
        if lacking(text):
            return ("FAIL", f"doc guard reported a non-violating text: {text[:70]!r} -> {lacking(text)}")
    return ("PASS", "D1: all 9 direction-taking commands reject a missing --direction (exit 2); "
                     "the doc guard judges commands where they are written")


def _t_direction_reaches_lock() -> tuple[str, str]:
    """D2: the stated direction selects how the source is extracted; the lock itself carries none.

    On MIXED_CN_SOURCE a CN->EN task must lock the Chinese side (皇家谕令 /
    黄金孽鬼像 → official English) while an EN->CN task locks the English side of
    the very same text. A build_lock that ignores `direction` and guesses from the
    text locks the English side for both and fails here.
    """
    cn_lock = _lock_from(MIXED_CN_SOURCE, "cnen")
    en_lock = _lock_from(MIXED_CN_SOURCE, "encn")
    cn_terms, en_terms = cn_lock.get("terms", {}), en_lock.get("terms", {})
    for cn, en in (("黄金孽鬼像", "Golden Nekker"), ("皇家谕令", "Royal Decree")):
        info = cn_terms.get(cn) or {}
        if info.get("canonical_en") != en or info.get("status") != "auto_locked":
            return ("FAIL", f"cnen lock lost {cn}->{en}: {info or sorted(cn_terms)}")
    if "Golden Nekker" not in en_terms or "皇家谕令" in en_terms:
        return ("FAIL", f"encn lock must be keyed by the English side: {sorted(en_terms)}")
    if "direction" in cn_lock or "direction" in en_lock:
        return ("FAIL", "lock still carries a direction field (a second source of truth beside --direction)")
    return ("PASS", "D2: --direction selects the extraction side on the misread mixed source; "
                     "the lock carries no direction of its own")


def _t_direction_mixed_sources() -> tuple[str, str]:
    """D3 (the reported bug), end to end on the misread mixed source.

    prepare --direction cnen must lock the Chinese side — so term authority has
    something to enforce — gate a correct English translation as PASS (it used
    to be BLOCKED with "expected 黄金孽鬼像"), and BLOCK the source returned
    untranslated, whether verbatim or with the card names swapped and the
    punctuation normalized. finish must refuse a snapshot prepared for another
    direction, with or without --allow-source-changed, and one that records no
    direction at all. The mirror case (EN->CN on an English source with Chinese
    card names) gates a correct Chinese translation as PASS and the source as-is
    as BLOCKED.
    """
    import os
    good_en = ("Royal Decree, Golden Nekker, Roche: Cold Blood, Lacerate, Geralt: Igni, "
               "Villen: Whitehall Launch, Oneiromancy and Royal Commentator with "
               "Golden Nekker and Royal Decree is really solid.\n")
    near_copy = ("Royal Decree, Golden Nekker, Roche: Cold Blood, Lacerate, Geralt: Igni, "
                 "Villen: Whitehall Launch, Oneiromancy, Royal Commentator 配上和很稳!\n")
    good_cn = "孽鬼跳松第一小局很强，用黄金孽鬼像检索皇家谕令。\n"
    with tempfile.TemporaryDirectory() as td:
        # scripts/ + references/ are self-contained (references resolve
        # relative to __file__), so the copy stays small.
        repo = Path(td) / "skill"
        shutil.copytree(SCRIPT_DIR, repo / "scripts",
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(SCRIPT_DIR.parent / "references", repo / "references")
        if not (repo / "references" / "card_names_4lang.json").exists():
            return ("FAIL", "card DB missing in this checkout — build first: "
                            "python3 scripts/build_card_names_reference.py --src ~/gwent-card-db "
                            "(or run install.sh)")
        env = {**os.environ, "GWENT_CARD_DB": str(Path(td) / "empty-card-db")}
        t = repo / "scripts" / "translate.py"

        def run(*args_: str) -> subprocess.CompletedProcess:
            return run_utf8([sys.executable, str(t), *args_], timeout=300, env=env, cwd=str(repo))

        def finish(translation: str, src: Path, direction: str, *extra: str) -> dict:
            out_file = repo / "out.md"
            out_file.write_text(translation, encoding="utf-8")
            r = run("finish", str(out_file), "--source", str(src), "--direction", direction,
                    "--lite", "--json", *extra)
            return json.loads(r.stdout)["data"]

        def untranslated(data: dict) -> list[str]:
            return [v["message"] for v in data.get("violations", []) if v.get("category") == "untranslated"]

        def refused(data: dict, reason: str) -> str:
            """Return "" when the snapshot was refused for `reason`, else a failure message."""
            if not data.get("blocked") or data.get("lock_reused"):
                return f"snapshot not refused: reused={data.get('lock_reused')} reason={data.get('block_reason')}"
            if reason not in (data.get("block_reason") or ""):
                return f"wrong reason: {data.get('block_reason')}"
            if "repair_tracking" not in data:
                return "early-exit JSON lacks the repair_tracking key of the normal path"
            return ""

        src = repo / "mixed_cn.md"
        src.write_text(MIXED_CN_SOURCE + "\n", encoding="utf-8")
        r = run("prepare", str(src), "--direction", "cnen", "--lite", "--json")
        pdata = json.loads(r.stdout)["data"]
        if r.returncode != 0 or not pdata.get("ready"):
            return ("FAIL", f"prepare cnen not ready: exit {r.returncode}: {r.stdout[-200:]}")
        if pdata.get("direction") != "cnen" or "direction_auto_detected" in pdata:
            return ("FAIL", f"prepare direction fields wrong: {pdata.get('direction')}")
        if pdata.get("term_counts", {}).get("locked", 0) < 2:
            return ("FAIL", f"cnen lock is empty on the mixed source, term authority would check "
                            f"nothing: {pdata.get('term_counts')}")
        pack = src.with_name("mixed_cn.pack.md").read_text(encoding="utf-8")
        if "**Direction**: CN -> EN" not in pack:
            return ("FAIL", "pack is not a CN->EN pack for the mixed Chinese source")
        sidecar_path = src.with_name("mixed_cn.lock.json")
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
        if sidecar.get("_prepare_meta", {}).get("direction") != "cnen":
            return ("FAIL", f"prepare snapshot does not record the direction: {sidecar.get('_prepare_meta')}")

        # a correct English translation PASSes (used to be BLOCKED)
        fdata = finish(good_en, src, "cnen")
        if fdata.get("blocked"):
            return ("FAIL", f"correct EN translation BLOCKED: {fdata.get('violations', [])[:3]}")

        # untranslated output is BLOCKED: verbatim, and the realistic near-copy
        for name, out in (("verbatim", MIXED_CN_SOURCE + "\n"),
                          ("card names swapped, punctuation normalized", near_copy)):
            fdata = finish(out, src, "cnen")
            if not fdata.get("blocked") or not untranslated(fdata):
                return ("FAIL", f"untranslated output ({name}) not blocked: {fdata.get('violations', [])[:3]}")

        # finish for the other direction refuses the snapshot; --allow-source-changed cannot bypass that
        for extra in ((), ("--allow-source-changed",)):
            problem = refused(finish(good_en, src, "encn", *extra), "was prepared for CN->EN")
            if problem:
                return ("FAIL", f"other-direction finish {extra}: {problem}")

        # a snapshot that records no direction (made before directions were recorded, or by hand) is never reused
        sidecar_sha = sidecar["_prepare_meta"]["source_sha256"]
        sidecar["_prepare_meta"] = {"source_sha256": sidecar_sha}
        sidecar_path.write_text(json.dumps(sidecar, ensure_ascii=False), encoding="utf-8")
        problem = refused(finish(good_en, src, "cnen"), "records no direction")
        if problem:
            return ("FAIL", f"directionless snapshot: {problem}")

        # ...and one whose direction is not a direction name is refused the same way, not crashed on
        sidecar["_prepare_meta"] = {"source_sha256": sidecar_sha, "direction": ["cnen"]}
        sidecar_path.write_text(json.dumps(sidecar, ensure_ascii=False), encoding="utf-8")
        problem = refused(finish(good_en, src, "cnen"), "records no direction")
        if problem:
            return ("FAIL", f"malformed-direction snapshot: {problem}")

        # re-running prepare restores the PASS
        run("prepare", str(src), "--direction", "cnen", "--lite", "--json")
        fdata = finish(good_en, src, "cnen")
        if fdata.get("blocked") or not fdata.get("lock_reused"):
            return ("FAIL", f"re-prepare did not restore PASS with the snapshot reused: "
                            f"reused={fdata.get('lock_reused')} {fdata.get('violations', [])[:3]}")

        # mirror: EN->CN on an English source with Chinese card names
        src2 = repo / "mixed_en.md"
        src2.write_text(MIXED_EN_SOURCE + "\n", encoding="utf-8")
        r = run("prepare", str(src2), "--direction", "encn", "--lite", "--json")
        if r.returncode != 0:
            return ("FAIL", f"prepare encn not ready: exit {r.returncode}: {r.stdout[-200:]}")
        fdata = finish(good_cn, src2, "encn")
        if fdata.get("blocked"):
            return ("FAIL", f"correct CN translation BLOCKED: {fdata.get('violations', [])[:3]}")
        fdata = finish(MIXED_EN_SOURCE + "\n", src2, "encn")
        if not fdata.get("blocked") or not untranslated(fdata):
            return ("FAIL", f"untranslated EN source not blocked: {fdata.get('violations', [])[:3]}")

        # The repair loop must see progress, never a regression: one violation
        # per leftover run keeps the untouched runs' messages unchanged.
        src3 = repo / "repair.md"
        src3.write_text("这套卡组很稳。推荐大家试试。下把继续。\n", encoding="utf-8")
        run("prepare", str(src3), "--direction", "cnen", "--lite", "--json")
        fdata = finish("This deck is really solid. 推荐大家试试。下把继续。\n", src3, "cnen")
        first_round = untranslated(fdata)
        if len(first_round) != 2:
            return ("FAIL", f"two leftover runs must give two untranslated violations: {first_round}")
        fdata = finish("This deck is really solid. Give it a try. 下把继续。\n", src3, "cnen")
        tracking = fdata.get("repair_tracking") or {}
        if tracking.get("regressed_count") != 0 or tracking.get("fixed_count") != 1:
            return ("FAIL", f"fixing one leftover must read as progress, not a regression: {tracking}")
        if untranslated(fdata) != first_round[1:]:
            return ("FAIL", f"the untouched leftover's message changed: {untranslated(fdata)}")

        # Crossing the listing limit must still read as progress: runs that were
        # summed up last round and are listed this round are not regressions.
        # (Chinese numerals keep each run distinct: a digit would split a run
        # in two, and identical messages are deduplicated.)
        digits = "零一二三四五六七八九"

        def chinese(n: int) -> str:
            tens, ones = divmod(n, 10)
            return (digits[tens] if tens > 1 else "") + ("十" if tens else "") + (digits[ones] if ones or not tens else "")

        from check_translation import UNTRANSLATED_RUN_LISTING_LIMIT
        runs = [f"第{chinese(i)}段没有翻译" for i in range(UNTRANSLATED_RUN_LISTING_LIMIT + 5)]
        if len(set(runs)) != len(runs):
            return ("FAIL", "test data: leftover runs are not distinct")
        src4 = repo / "many.md"
        src4.write_text("".join(f"{run}。" for run in runs) + "\n", encoding="utf-8")
        run("prepare", str(src4), "--direction", "cnen", "--lite", "--json")
        round_one = finish("All of it is translated. " + " ".join(runs) + "!\n", src4, "cnen")
        if len(untranslated(round_one)) != UNTRANSLATED_RUN_LISTING_LIMIT + 1:
            return ("FAIL", f"above the limit: {UNTRANSLATED_RUN_LISTING_LIMIT} listed + 1 summary expected, "
                            f"got {len(untranslated(round_one))}")
        fdata = finish("All of it is translated. " + " ".join(runs[6:]) + "!\n", src4, "cnen")
        tracking = fdata.get("repair_tracking") or {}
        if tracking.get("regressed_count") != 0 or tracking.get("fixed_count", 0) < 6:
            return ("FAIL", f"crossing the listing limit must read as progress: {tracking}")
        remaining = len(runs) - 6
        if len(untranslated(fdata)) != remaining:
            return ("FAIL", f"{remaining} leftover runs are under the limit and are all listed: "
                            f"{len(untranslated(fdata))} listed")

        # The exemption is for the truncated listing only. When everything was
        # listed last round, an edit that adds leftovers is a regression.
        src5 = repo / "regress.md"
        src5.write_text("这套卡组很稳。推荐大家试试。下把继续。\n", encoding="utf-8")
        run("prepare", str(src5), "--direction", "cnen", "--lite", "--json")
        finish("This deck is really solid. 推荐大家试试。下把继续。\n", src5, "cnen")
        # (the original two leftovers stay, so nothing counts as fixed)
        worse = ("This deck is really solid. 推荐大家试试。下把继续。"
                 + " ".join(f"第{chinese(i)}段新添的中文" for i in range(40)))
        fdata = finish(worse, src5, "cnen")
        tracking = fdata.get("repair_tracking") or {}
        if tracking.get("regressed_count", 0) < 1 or tracking.get("fixed_count") != 0:
            return ("FAIL", f"an edit that adds leftovers must be reported as a regression: {tracking}")

    return ("PASS", "D3: mixed-language sources gate correctly for the stated direction; "
                     "other-direction and directionless snapshots refused")


def _t_untranslated_output() -> tuple[str, str]:
    """D4: an output still in the source language, or a copy of the source, is BLOCKED.

    Given the direction, the gate checks the reverse: does the output read as
    the TARGET language? CN->EN convicts on any Han character outside code and
    links, however many English card names surround it. EN->CN convicts on
    English prose — lowercase words of 4+ letters — because abbreviations,
    capitalized names and kept slang legitimately stay in a Chinese output.
    Code, links and link targets are excluded on both sides. A direction value
    that is not a known task direction is an error, never a silent default.
    """
    from check_translation import check_translation

    def flagged(text: str, direction: str, source: str | None) -> list[str]:
        issues, _ = check_translation(text, direction=direction, source_text=source)
        return [i for i in issues if i.startswith("untranslated:")]

    cn_src = "这卡太超模了，建议削到五人口。"
    en_src = "This card is way too strong, nerf it to 5 provision."
    # Community-tone short sentences with no function word at all — each one
    # passed the whole gate untranslated before prose evidence replaced the
    # function-word list.
    short_en = [
        "Brace yourselves, changes incoming.",
        "Moms gone wild again.",
        "Weekend ladder feels rough.",
        "New season, same problems.",
        "Lagged out twice today.",
        "Nerf incoming, brace yourselves.",
    ]
    must_flag = [
        ("CN->EN 中文原样交回", cn_src, "cnen", cn_src, "一字不差"),
        ("CN->EN 只改标点的原样交回", "这卡太超模了，建议削到五人口!", "cnen", cn_src, "中文原文留在"),
        ("CN->EN 卡名换成英文、行文保留",
         "Royal Decree with Golden Nekker 配上和很稳!", "cnen", MIXED_CN_SOURCE, "中文原文留在"),
        ("CN->EN 译文末尾留一整句中文",
         "Golden Nekker with Royal Decree is really solid. 推荐大家试试。", "cnen", MIXED_CN_SOURCE,
         "中文原文留在"),
        ("CN->EN 中文玩家 ID 未转写（英文输出里不应出现中文）",
         "昆特小霸王 played well.", "cnen", "昆特小霸王打得真好。", "中文原文留在"),
        ("EN->CN 英文原样交回", en_src, "encn", en_src, "一字不差"),
        ("EN->CN 英文行文夹中文卡名原样交回", MIXED_EN_SOURCE, "encn", MIXED_EN_SOURCE, "一字不差"),
        ("EN->CN 英文占优的长文",
         "This deck is really strong and it wins. " * 30 + "很强。", "encn", None, "仍是英文"),
        # A link followed by Chinese on the same line: Chinese puts no space
        # after a URL, so the link must not swallow the rest of the line.
        ("CN->EN 链接后跟中文，只改标点", "https://t.co/abc123，下把继续!", "cnen",
         "https://t.co/abc123，下把继续。", "中文原文留在"),
        ("CN->EN 链接后跟中文，原样交回", "https://t.co/abc123，下把继续。", "cnen",
         "https://t.co/abc123，下把继续。", "一字不差"),
        # A preserved span counts only when the source has it: wrapping leftover
        # Chinese in code or a link target must not buy an exemption.
        ("CN->EN 中文被包进反引号（源文没有）", "Royal Decree with Golden Nekker `配上和很稳`!",
         "cnen", MIXED_CN_SOURCE, "中文原文留在"),
        ("CN->EN 中文被包进链接目标（源文没有）", "Royal Decree with Golden Nekker [x](配上和很稳)",
         "cnen", MIXED_CN_SOURCE, "中文原文留在"),
        ("CN->EN 中文被包进代码围栏（源文没有）",
         "Royal Decree with Golden Nekker\n```\n配上和很稳\n```", "cnen", MIXED_CN_SOURCE,
         "中文原文留在"),
        # Short replies whose content words are capitalized or too short for a
        # lowercase-word count alone.
        ("EN->CN Good luck", "Good luck", "encn", "Good luck", "一字不差"),
        ("EN->CN Well played", "Well played", "encn", "Well played", "一字不差"),
        ("EN->CN Thanks.", "Thanks.", "encn", "Thanks.", "一字不差"),
        ("EN->CN Nice try!", "Nice try!", "encn", "Nice try!", "一字不差"),
        # Capitalized replies caught through a common reply opener or a short
        # function word plus sentence punctuation.
        ("EN->CN Cheers.", "Cheers.", "encn", "Cheers.", "一字不差"),
        ("EN->CN My bad.", "My bad.", "encn", "My bad.", "一字不差"),
        ("EN->CN How are you.", "How are you.", "encn", "How are you.", "一字不差"),
        ("EN->CN Come on.", "Come on.", "encn", "Come on.", "一字不差"),
        # A stray backtick must not pair with a later one and hide what lies
        # between (no source here, so nothing is exempt by the source).
        ("CN->EN 游离反引号后的五段中文", "Typo`s there.\n\n第一段中文。\n\n第二段中文。\n\n第三段中文。\n\n"
         "第四段中文。\n\n最后一段 use `code`\n", "cnen", None, "中文原文留在"),
        ("CN->EN 游离反引号后紧跟代码围栏", "Typo`s there.\n```\ncode\n```\n这一段中文没翻译。\n",
         "cnen", None, "中文原文留在"),
    ] + [(f"EN->CN 短句原样交回: {s}", s, "encn", None, "仍是英文") for s in short_en]
    long_cn = "R1 用 GN 检索，R2 用 BC 展开，NR 打头，SK 收尾。" * 40
    must_pass = [
        ("CN->EN 正确英文", "This card is Overpowered, nerf it to 5 provision.", "cnen", cn_src),
        ("CN->EN 保留玩家 ID", "Lerio2 played that one really well.", "cnen", "Lerio2 这把打得真好。"),
        ("CN->EN 代码块里的中文按格式规则原样保留",
         "Run this first:\n```\n# 初始化配置\nfoo = 1\n```\nThen play Golden Nekker.", "cnen", None),
        ("CN->EN 链接目标里的中文按格式规则原样保留",
         "See [Meta analysis](#本月环境) for details.", "cnen", None),
        ("EN->CN 正确中文", "孽鬼跳松第一小局很强，用黄金孽鬼像检索皇家谕令。", "encn", MIXED_EN_SOURCE),
        ("EN->CN 保留俚语 gg wp", "gg wp", "encn", "gg wp"),
        ("EN->CN 保留俚语 lol", "lol", "encn", "lol"),
        ("EN->CN 缩写密集的中文", "GN 和 NR 都很强，BC 也砍了。", "encn",
         "GN and NR are both strong, and BC got hit too."),
        ("EN->CN 玩家 ID 榜单", "Lerio2、awi3、MetallicDanny 都进了前十。", "encn",
         "Lerio2, awi3 and MetallicDanny all made top ten."),
        ("EN->CN 长文夹大量缩写", long_cn, "encn",
         "Tutor with GN in R1, develop with BC in R2, NR opens and SK closes. " * 40),
        ("EN->CN 只有链接", "https://example.com/how-to-play", "encn",
         "https://example.com/how-to-play"),
        ("EN->CN 不含汉字的纯 ID 名单", "Lerio2 awi3 MetallicDanny Krentabol", "encn",
         "Lerio2 awi3 MetallicDanny Krentabol"),
        ("EN->CN 含英文的代码块", "```\nrun_this_now\n```\n先这样配置。", "encn", None),
        ("CN->EN 链接后跟中文，正确译文", "https://t.co/abc123, see you next game.", "cnen",
         "https://t.co/abc123，下把继续。"),
        ("CN->EN 源文自带的代码块原样保留",
         "Run this:\n```\n# 初始化配置\nfoo = 1\n```\nThen play Golden Nekker.", "cnen",
         "先运行：\n```\n# 初始化配置\nfoo = 1\n```\n再带黄金孽鬼像。"),
        # Identifier-only outputs: kept as they are, never read as English prose.
        ("EN->CN 不带协议头的链接", "www.playgwent.com/decks/guide", "encn",
         "www.playgwent.com/decks/guide"),
        ("EN->CN 邮箱", "contact@gwent.community", "encn", "contact@gwent.community"),
        ("EN->CN 话题标签", "#gwent #meta", "encn", "#gwent #meta"),
        ("EN->CN @ 提及", "@krentabol @metallicdanny", "encn", "@krentabol @metallicdanny"),
        # Names, events, versions and scores followed by a full stop translate
        # to themselves; the full stop must not turn them into English prose.
        ("EN->CN 人名加句号", "Krentabol.", "encn", "Krentabol."),
        ("EN->CN 赛事名加句号", "Gwent Masters.", "encn", "Gwent Masters."),
        ("EN->CN 版本号加句号", "Season 12.", "encn", "Season 12."),
        ("EN->CN 比分加句号", "Lerio2 2:0 Krentabol.", "encn", "Lerio2 2:0 Krentabol."),
        ("EN->CN 对阵行加句号", "Lerio2 vs Krentabol.", "encn", "Lerio2 vs Krentabol."),
        # Slang interjections may stay; they are not prose to translate.
        ("EN->CN 俚语感叹 BRUH.", "BRUH.", "encn", "BRUH."),
        ("EN->CN 俚语感叹 RIP.", "RIP.", "encn", "RIP."),
        # Inline code may hold a backtick run of another length (CommonMark):
        # the whole span is preserved, so nothing of it is a leftover.
        ("CN->EN 双反引号内含单个反引号的行内代码",
         "The end ``配置 ` 文件`` here.", "cnen", "结尾``配置 ` 文件``。"),
        # The full stop after a link is translated, the link itself is kept.
        ("EN->CN www 链接后的句号由半角变全角", "www.example.com/x。", "encn", "More at www.example.com/x."),
        # A correct Chinese translation with a stray backtick is not English prose.
        ("EN->CN 正确中文译文含游离反引号", "这里是正确的中文译文。\n\nTypo`s there.\n\nGG\n",
         "encn", "Here is the correct translation.\n\nTypo`s there.\n\nGG\n"),
    ]
    for name, text, direction, source, expect in must_flag:
        hits = flagged(text, direction, source)
        if not hits or expect not in hits[0]:
            return ("FAIL", f"{name}: expected a '{expect}' violation, got {hits}")
    for name, text, direction, source in must_pass:
        hits = flagged(text, direction, source)
        if hits:
            return ("FAIL", f"{name}: falsely flagged: {hits}")

    # The other half of the link case: Chinese puts no space after a URL, so a
    # link match that runs on to the end of the line would make the link
    # protection check reject the CORRECT translation of such a source.
    issues, _ = check_translation("https://t.co/abc123, see you next game.", direction="cnen",
                                  source_text="详见https://t.co/abc123，这套很稳。")
    link_issues = [i for i in issues if i.startswith("protected token")]
    if link_issues:
        return ("FAIL", f"link protection rejected a correct translation: {link_issues}")

    # A whole untranslated article must not flood the agent's context: beyond
    # the listing limit the leftover runs are summed up in ONE count-free entry,
    # so its key is stable from round to round.
    from check_translation import UNTRANSLATED_RUN_LISTING_LIMIT
    many = "。".join(f"第{i}段中文没有翻译" for i in range(UNTRANSLATED_RUN_LISTING_LIMIT + 10))
    hits = flagged(many, "cnen", None)
    if len(hits) != UNTRANSLATED_RUN_LISTING_LIMIT + 1:
        return ("FAIL", f"{UNTRANSLATED_RUN_LISTING_LIMIT + 10} leftover runs should give "
                        f"{UNTRANSLATED_RUN_LISTING_LIMIT} listed + 1 summary, got {len(hits)}")
    if any("更多段落" in h for h in hits[:-1]) or "更多段落" not in hits[-1]:
        return ("FAIL", f"the summary entry must be the single last one: {hits[-1][:60]}")
    if any(ch.isdigit() for ch in hits[-1]):
        return ("FAIL", f"the summary entry must not carry a count: {hits[-1]}")

    # Inside such a span only the surrounding prose is a leftover — never the
    # second half of the inline code, which an equal-length pairing used to lose.
    hits = flagged("译文结尾``配置 ` 文件``结束。", "cnen", "结尾``配置 ` 文件``。")
    if {h.split("「")[1].split("」")[0] for h in hits} != {"译文结尾", "结束"}:
        return ("FAIL", f"inline code with an inner backtick run must be preserved as a whole: {hits}")

    # A direction that is not a known task direction is an error at the library
    # level too — the CLI's argparse choices do not protect import callers.
    for bad in ("", "cn-en", "ENCN", None):
        try:
            check_translation("This is English text.", direction=bad)
        except ValueError:
            continue
        return ("FAIL", f"check_translation accepted the invalid direction {bad!r}")
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td) / "translated.txt"
        tp.write_text("这张卡很强。", encoding="utf-8")
        try:
            enforce_terms(tp, {"terms": {}}, "ENCN")
        except ValueError:
            pass
        else:
            return ("FAIL", "enforce_terms accepted the invalid direction 'ENCN'")

        # ...and so do the two lock builders, which decide which side of the
        # source gets extracted.
        from _shared import build_lock_from_source
        from context_lock import build_lock
        source = Path(td) / "source.md"
        source.write_text(MIXED_CN_SOURCE, encoding="utf-8")
        for builder in (lambda: build_lock(str(source), str(Path(td) / "lock.json"), "ENCN"),
                        lambda: build_lock_from_source(source, "ENCN")):
            try:
                builder()
            except ValueError:
                continue
            return ("FAIL", "a lock builder accepted the invalid direction 'ENCN'")
    return ("PASS", f"D4: {len(must_flag)} untranslated shapes BLOCKED, {len(must_pass)} legitimate "
                     "outputs not flagged; invalid directions rejected")


def _t_direction_is_taken_from_the_argument() -> tuple[str, str]:
    """D5: every checker acts on the stated direction, not on what the text looks like.

    The pre-fix gate read the direction off the text, so an output's own language
    could override the task's. Each command is therefore driven with a direction
    that contradicts its input: an English-only output gated as EN->CN is
    untranslated, the EN->CN half of the Phase C checklist runs on it, and a
    Chinese-keyed lock enforced as EN->CN is violated. A checker that re-guesses
    the direction from the text returns the opposite verdict and fails here.
    """
    def run(script: str, *args_: str) -> tuple[int, dict]:
        result = run_utf8([sys.executable, str(SCRIPT_DIR / script), *args_, "--json"], timeout=120)
        return result.returncode, json.loads(result.stdout)["data"]

    english = "This card is way too strong, nerf it to 5 provision.\n"
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "out.md"
        out.write_text(english, encoding="utf-8")

        code, data = run("check_translation.py", str(out), "--direction", "encn")
        categories = {issue["category"] for issue in data["issues"]}
        if code != 1 or "untranslated" not in categories:
            return ("FAIL", f"check_translation --direction encn did not treat English-only output "
                            f"as untranslated: exit {code} {sorted(categories)}")

        # The guard must flag it as untranslated specifically — a guard that
        # crashes inside its terminology check is also "blocked", and must not pass here.
        code, data = run("completeness_guard.py", str(out), "--direction", "encn", "--lite",
                         "--verbose-terms")
        terminology = next((c for c in data["checks"] if c["name"] == "terminology"), {})
        categories = {issue.get("category") for issue in terminology.get("issues", [])}
        if code != 1 or "untranslated" not in categories:
            return ("FAIL", f"guard --direction encn did not flag English-only output as "
                            f"untranslated: exit {code} {sorted(str(c) for c in categories)}")

        parens = Path(td) / "parens.md"
        parens.write_text("Geralt: Igni (8 power) is strong.\n", encoding="utf-8")
        code, data = run("phase_c_check.py", str(parens), "--direction", "encn")
        rule_ids = {issue["rule_id"] for issue in data["automated_issues"]}
        if code != 1 or "encn-08" not in rule_ids:
            return ("FAIL", f"phase_c --direction encn did not run the EN->CN half of the checklist: "
                            f"exit {code} {sorted(rule_ids)}")

        lock = Path(td) / "lock.json"
        lock.write_text(json.dumps(_lock_from("希里与烧灼是核心卡。", "cnen"), ensure_ascii=False),
                        encoding="utf-8")
        good = Path(td) / "good.md"
        good.write_text("Ciri and Scorch are core cards.\n", encoding="utf-8")
        code_cnen, _ = run("term_enforcer.py", str(good), "--lock", str(lock), "--direction", "cnen")
        code_encn, _ = run("term_enforcer.py", str(good), "--lock", str(lock), "--direction", "encn")
        if code_cnen != 0 or code_encn != 1:
            return ("FAIL", f"term_enforcer did not follow --direction on the same lock and output: "
                            f"cnen exit {code_cnen}, encn exit {code_encn}")
    return ("PASS", "D5: checkers act on the stated direction when the text suggests the other one")


def _t_health_section_crash_is_a_fail() -> tuple[str, str]:
    """R4-1: a check that raises is one FAIL, not a dead health check.

    The doc guard crashed three times on its way here (each time on a comma
    before a script name), and each crash took the whole health check down
    with a traceback instead of reporting its other sections. A crashing
    section is now reported as failed — with the traceback on stderr, where it
    does not get in the way of the `--json` envelope — and the rest still run.
    """
    import health_check

    def boom() -> list[tuple[str, str]]:
        raise RuntimeError("injected")

    failed = [("FAIL", "Injected: 检查自身抛出异常 RuntimeError: injected")]
    stderr = io.StringIO()
    with contextlib.redirect_stderr(stderr):
        results = health_check._section_results("Injected", boom)
    if results != failed:
        return ("FAIL", f"a crashing section must be exactly one FAIL that names it: {results}")
    if "RuntimeError: injected" not in stderr.getvalue() or "in boom" not in stderr.getvalue():
        return ("FAIL", f"the traceback of a crashing section must reach stderr: {stderr.getvalue()!r}")
    if health_check._section_results("Healthy", lambda: [("PASS", "fine")]) != [("PASS", "fine")]:
        return ("FAIL", "a section that runs must be reported as it is")

    # With stderr closed, print() falls back to stdout: the traceback must not
    # get in the way of the envelope there.
    out, real_stderr = io.StringIO(), sys.stderr
    sys.stderr = None
    try:
        with contextlib.redirect_stdout(out):
            results = health_check._section_results("Injected", boom)
    finally:
        sys.stderr = real_stderr
    if results != failed or out.getvalue():
        return ("FAIL", f"with stderr closed the traceback leaked or the FAIL changed: "
                        f"{results} {out.getvalue()[:80]!r}")

    # health_check exits through SystemExit: the boundary must let it pass.
    def quit() -> None:
        raise SystemExit(3)

    try:
        health_check._section_results("Quits", quit)
    except SystemExit as exc:
        if exc.code != 3:
            return ("FAIL", f"SystemExit came through with another code: {exc.code}")
    else:
        return ("FAIL", "the boundary swallowed SystemExit")

    # main() wires every section through the boundary. A stand-in that runs
    # nothing counts the sections it is handed; the two slow sections are
    # stubbed so that broken wiring cannot run them (one of them is this suite).
    import inspect

    real, routed = health_check._section_results, []
    stubs = (health_check.run_test_cases, health_check._run_rebuild_behavior_tests)
    health_check._section_results = lambda name, func: routed.append(name) or [("PASS", name)]
    health_check.run_test_cases = health_check._run_rebuild_behavior_tests = lambda *_: []
    argv, no_color = sys.argv, health_check._no_color
    sys.argv = ["health_check.py", "--json"]
    out, code = io.StringIO(), None
    try:
        with contextlib.redirect_stdout(out):
            try:
                health_check.main()
            except SystemExit as exc:
                code = exc.code
    finally:
        health_check._section_results, sys.argv = real, argv
        health_check.run_test_cases, health_check._run_rebuild_behavior_tests = stubs
        health_check._no_color = no_color
    call_sites = sum(1 for part in inspect.getsource(health_check.main).splitlines()
                     if "= run_section(" in part)
    passed = json.loads(out.getvalue())["data"]["pass_count"]
    if len(routed) != call_sites or code != 0 or passed != call_sites:
        return ("FAIL", f"main() must route its {call_sites} sections through the boundary: "
                        f"routed {len(routed)}, passed {passed}, exit {code}")
    return ("PASS", "R4-1: a crashing check is one FAIL with its traceback on stderr; "
                     "the other sections still run")


def _t_retired_commands_stay_retired() -> tuple[str, str]:
    """R1: what the 2026-12-19 cleanup retired stays retired.

    backtranslate.py, diff_review.py and format_skeleton.py were on no
    execution path, and agent.json was a command manifest nothing read. The
    same goes for auto_pipeline's `scan` and its human-readable report (the
    gate derives residue from the terminology check), the `add` / `check`
    subcommands of context_lock (the lock is built by `prepare` and enforced
    by the gate), and the term-authority pass that check_translation and
    phase_c_check each ran on their own behind `--skip-ta`: the gate runs
    term_enforcer once, in completeness_guard. A retired command is an
    argument error — never a command that still works and drifts from the
    gate — and the term check it used to duplicate is still the gate's."""
    for gone in ("backtranslate.py", "diff_review.py", "format_skeleton.py"):
        if (SCRIPT_DIR / gone).exists():
            return ("FAIL", f"scripts/{gone} was retired and is back")
    if (SCRIPT_DIR.parent / "agent.json").exists():
        return ("FAIL", "agent.json was retired and is back")

    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "source.md"
        src.write_text("Ciri is a strong gold card.\n", encoding="utf-8")
        lock = Path(td) / "lock.json"
        lock.write_text('{"document": "", "terms": {}}', encoding="utf-8")
        retired = [
            ("auto_pipeline.py", "scan", ["scan", str(src), "--direction", "encn"]),
            ("auto_pipeline.py", "--json", ["pre", str(src), "--direction", "encn", "--json"]),
            ("context_lock.py", "add", ["add", "Ciri", "希里"]),
            ("context_lock.py", "check", ["check", str(src), "--lock", str(lock), "--direction", "encn"]),
            ("check_translation.py", "--skip-ta", [str(src), "--source", str(src), "--direction", "encn", "--skip-ta"]),
            ("phase_c_check.py", "--skip-ta", [str(src), "--source", str(src), "--direction", "encn", "--skip-ta"]),
        ]
        for script, token, args_ in retired:
            r = run_utf8([sys.executable, str(SCRIPT_DIR / script), *args_], timeout=60)
            if r.returncode != 2 or token not in (r.stderr or ""):
                return ("FAIL", f"retired {script} {token} is still accepted: exit {r.returncode} "
                                f"{(r.stderr or r.stdout)[-160:]}")

        # `pre` prints a JSON envelope and nothing else; it takes no --json.
        r = run_utf8([sys.executable, str(SCRIPT_DIR / "auto_pipeline.py"), "pre", str(src),
                      "--direction", "encn", "--verbose-terms"], timeout=120)
        try:
            pre = json.loads(r.stdout)["data"]
        except (json.JSONDecodeError, KeyError, TypeError):
            return ("FAIL", f"auto_pipeline pre did not print a JSON envelope: {r.stdout[:200]}")
        if r.returncode != 0 or not pre.get("lock_built") or pre.get("direction") != "encn":
            return ("FAIL", f"auto_pipeline pre did not build the lock: exit {r.returncode} {str(pre)[:200]}")

        # Term authority runs once, in the gate. The translation drops Ciri:
        # the checker alone reports nothing about it, the gate blocks.
        out = Path(td) / "translated.txt"
        out.write_text("这张金卡很强。\n", encoding="utf-8")
        r = run_utf8([sys.executable, str(SCRIPT_DIR / "check_translation.py"), str(out),
                      "--source", str(src), "--direction", "encn", "--json"], timeout=60)
        categories = {i.get("category") for i in json.loads(r.stdout)["data"]["issues"]}
        if "term_authority_violation" in categories or r.returncode != 0:
            return ("FAIL", f"check_translation still runs term authority on its own: "
                            f"exit {r.returncode} {sorted(str(c) for c in categories)}")
        r = run_utf8([sys.executable, str(SCRIPT_DIR / "completeness_guard.py"), str(out),
                      "--source", str(src), "--direction", "encn", "--json"], timeout=120)
        data = json.loads(r.stdout)["data"]
        ta = next((c for c in data["checks"] if c["name"] == "term_authority"), {})
        if (r.returncode != 1 or data.get("all_passed") is not False or ta.get("status") != "ran"
                or ta.get("passed") is not False or ta.get("issue_count") != 1):
            return ("FAIL", f"the gate no longer owns the term check: exit {r.returncode} {ta}")
    return ("PASS", "R1: retired scripts, subcommands and switches are argument errors; "
                    "pre prints JSON only; term authority runs once, in the gate")


def _t_blocking_violation_is_an_error() -> tuple[str, str]:
    """R2: a violation that blocks is labelled error, not warning.

    term_missing_or_literal failed the gate all along, but its label said
    "warning" — which reads as optional to the agent driving the repair loop.
    Every violation the gate reports now carries severity "error"."""
    for source, translation, direction in (
            ("Golden Nekker is a strong gold card.", "这张金卡很强。", "encn"),
            ("黄金孽鬼像很强。", "This card is really strong.", "cnen")):
        res = _enforce(source, translation, direction)
        kinds = {v["issue_type"] for v in res["violations"]}
        if kinds != {"term_missing_or_literal"}:
            return ("FAIL", f"setup: expected exactly a missing-term violation for {source!r}: {kinds}")
        bad = [v for v in res["violations"] if v.get("severity") != "error"]
        if bad or '"warning"' in json.dumps(res):
            return ("FAIL", f"a blocking violation is not labelled error: {bad} {json.dumps(res, ensure_ascii=False)[:300]}")
    return ("PASS", "R2: term_missing_or_literal carries severity error in both directions")


def _t_deck_expressions_cover_their_terms() -> tuple[str, str]:
    """EN->CN extraction: a deck said in passing is covered like a descriptive deck name.

    "<term> with <term>" ("greedy Patricidal Fury with Regis", "but Zeal with
    Viraxas") is how the table's descriptive names read, and an article makes
    them up on the spot. The user's 7月 L&S post rendered the first as 带雷吉斯
    的贪爆鸣镝动怒卡组 and his 6月 review the second as 维拉克萨斯的灼心狂热;
    both were blocked for the card / the keyword, whose Chinese only sat inside
    a longer name. The term in front of "with" is part of the deck's name, not
    a mention of the card or keyword on its own. Prose is not a deck:
    "Units with Zeal" holds a real keyword, and so does "Zeal-driven"."""
    ta = TermAuthority()

    def locked(text: str) -> set[str]:
        return {r["canonical_en"].lower() for r in ta.get_all_for_text(text)}

    for source, translation, term in (
            ("Nobody even played Knights, but Zeal with Viraxas.",
             "根本没人玩骑士，大家玩的是维拉克萨斯的灼心狂热。", "zeal"),
            ("It fits aggressive engines, or even in greedy Patricidal Fury with Regis.",
             "能进激进的引擎卡组，甚至能进带雷吉斯的贪爆鸣镝动怒卡组。", "patricidal fury")):
        if term in locked(source):
            return ("FAIL", f"{term!r} is locked on its own inside a deck said in passing: {source!r}")
        left = [v for v in _gate(source, translation, "encn") if v.lower().startswith(term)]
        if left:
            return ("FAIL", f"a deck said in passing, rendered with its nickname, is blocked: {left}")
    for source, term in (("Units with Zeal are strong.", "zeal"),
                         ("Inspired Zeal is strong. Zeal-driven builds are fun.", "zeal"),
                         ("Patricidal Fury is strong this patch.", "patricidal fury")):
        if term not in locked(source):
            return ("FAIL", f"{term!r} is no longer locked where it is mentioned on its own: {source!r}")
    # The card after "with" stays locked, ambiguous bases included: it lies
    # inside the expression but is still a term of its own.
    for source, term in (("Nobody even played Knights, but Zeal with Viraxas.", "viraxas"),
                         ("It fits aggressive engines, or even in greedy Patricidal Fury with Regis.", "regis")):
        if term not in locked(source):
            return ("FAIL", f"the card after \"with\" is no longer locked: {source!r}")
    # The expression ends with that one card. A capitalized word on the next
    # line is the next sentence, not part of the name; so is a second card on
    # the same line.
    for source, term in (("Patricidal Fury with Regis\nDevotion Knights is strong.", "devotion knights"),
                         ("Zeal with Viraxas   \n\nRegis is strong.", "regis"),
                         ("Zeal with Viraxas Devotion Knights is strong.", "zeal")):
        if term not in locked(source):
            return ("FAIL", f"the deck expression ran past its last card and swallowed {term!r}: {source!r}")
    if "patricidal fury" in locked("Patricidal Fury with Regis\nDevotion Knights is strong."):
        return ("FAIL", "a hard-wrapped deck expression is no longer covered")
    # Prose is not a deck: a keyword after "with" describes a mechanic, and an
    # ambiguous base in front of one does not make a name. Both words keep
    # their locks, the one before "with" included.
    for source, terms in (("Pair Order with Zeal.", ("order", "zeal")), ("Synergy with Zeal.", ("zeal",)),
                          ("You want Devotion with Zeal.", ("devotion", "zeal")),
                          ("Units with Zeal are strong.", ("zeal",)),
                          ("I beat John with Geralt.", ("john", "geralt")),
                          ("Zeal with Viraxas's help.", ("zeal",))):
        for term in terms:
            if term not in locked(source):
                return ("FAIL", f"prose is covered as a deck and {term!r} lost its lock: {source!r}")
    # Known limit, written down in the changelog: "<keyword> with <card>" is
    # also how a deck is said in passing ("but Zeal with Viraxas"), so "Pair
    # Order with Radeyah." is read as one and Order is not locked there. The
    # user's own posts hold seven expressions of this shape, every one a deck.
    if not [v for v in _gate("Pair Order with Zeal.", "指令配表。", "encn") if v.lower().startswith("zeal")]:
        return ("FAIL", "a keyword left out of the translation is not reported because prose was read as a deck")
    # A nickname of the table in front of "with" is a nickname plus a phrase.
    for source in ("NR Devotion Knights with Zeal is strong.", "Devotion Knights with Armor spam is strong."):
        if not any(name.endswith("devotion knights") for name in locked(source)):
            return ("FAIL", f"a deck nickname before \"with\" lost its lock: {source!r}")
    # Text pasted from a web page has a no-break space between words: the
    # expression is still covered, also when the space sits inside a
    # multi-word name before "with" (Patricidal Fury, Golden Nekker).
    nb = "\u00a0"
    for wrapped, term, card in ((f"It fits greedy Patricidal{nb}Fury with Regis.", "patricidal fury", "regis"),
                                (f"But Zeal with Golden{nb}Nekker.", "zeal", "golden nekker")):
        if term in locked(wrapped) or card not in locked(wrapped):
            return ("FAIL", f"a deck said in passing is not covered when a no-break space sits inside a name: {wrapped!r}")
    return ("PASS", "a deck said in passing (<term> with <card>) covers the term in front of \"with\"; "
                    "the card after it stays locked; prose and nicknames are not covered")


def _t_misspelt_card_name_locks_whole() -> tuple[str, str]:
    """EN->CN extraction: a card name the article misspells is still the card.

    The user's 9月 L&S post links "Crow-eye Rhizome" for Crow's-eye Rhizome.
    The lookup wanted the table's spelling, so the name fell to the guessing
    extractors, and its pieces locked three cards (Crow, Crow's Eye, the real
    one): the post was blocked for 乌鸦, a card it never mentions."""
    ta = TermAuthority()

    def locked(text: str) -> set[str]:
        return {r["canonical_en"].lower() for r in ta.get_all_for_text(text)}

    for spelled in ("Crow's-eye Rhizome", "Crow’s-eye Rhizome", "Crows-eye Rhizome", "Crow-eye Rhizome"):
        source = f"Play it with [{spelled}](https://gwent.one/en/card/202517) (x2)."
        if locked(source) != {"crow's-eye rhizome"}:
            return ("FAIL", f"{spelled!r} is not locked as the one card it is: {sorted(locked(source))}")
        violations = _gate(source, "配合乌鸦眼块茎（两张）。", "encn")
        if violations:
            return ("FAIL", f"the official Chinese of {spelled!r} is blocked: {violations}")
    return ("PASS", "a card name the article misspells is locked as the one card it is, pieces included")


def _t_plural_card_names_lock_whole() -> tuple[str, str]:
    """EN->CN extraction: a card named in the plural is the card.

    "I faced two Beggars yesterday": the lookup did not read the plural, so
    the name fell back to the fuzzy matcher, which locked a different card
    (乞丐王 for Beggars, 玛哈坎志愿军 for Volunteers). 11 of the 1366 official
    names were blocked while the translation carried theirs verbatim."""
    ta = TermAuthority()

    def plural(en: str) -> str:
        words = en.split(" ")
        last = words[-1]
        if last.endswith(("s", "x", "z", "ch", "sh")):
            last += "es"
        elif last[-2:-1] not in "aeiou" and last.endswith("y"):
            last = last[:-1] + "ies"
        else:
            last += "s"
        return " ".join(words[:-1] + [last])

    def locked(text: str) -> set[str]:
        return {r["canonical_en"] for r in ta.get_all_for_text(text)}

    for en in ("Alzur's Double-Cross", "Beggar", "Crow's-eye Rhizome", "Half-Elf Hunter", "Mutant", "Sapper",
               "She-Troll of Vergen", "Temple of Melitele: Congregation", "Terror Crew Axe-wielder",
               "Toussaintois Knight-Errant", "Volunteer", "Call of Harmony"):
        source = f"I faced two {plural(en)} yesterday."
        if en not in locked(source):
            return ("FAIL", f"the plural of {en!r} is not locked as the card: {sorted(locked(source))}")
        violations = _gate(source, f"我昨天碰了两次{ta.resolve(en)['cn']}。", "encn")
        if violations:
            return ("FAIL", f"the official Chinese of the plural {plural(en)!r} is blocked: {violations}")
    # A short card whose plural ends a longer card's name: the translation may
    # carry either Chinese (two Volunteers: 志愿军 or 玛哈坎志愿军).
    for short, plural, long_cn in (("Beggar", "Beggars", "乞丐王"), ("Sapper", "Sappers", "维里赫德旅工兵"),
                                   ("Volunteer", "Volunteers", "玛哈坎志愿军")):
        source = f"I faced two {plural} yesterday."
        for translation in (f"我昨天碰了两次{ta.resolve(short)['cn']}。", f"我昨天碰了两次{long_cn}。"):
            if _gate(source, translation, "encn"):
                return ("FAIL", f"{source!r} -> {translation!r} is blocked: {_gate(source, translation, 'encn')}")
    # An ordinary plural whose singular happens to be a card is not a card
    # mention: nothing is locked where nothing was locked before.
    for source, term in (("Rats are strong this patch.", "rat"), ("Cows are strong this patch.", "cow"),
                         ("Harpies are strong this patch.", "harpy")):
        if term in {r["canonical_en"].lower() for r in ta.get_all_for_text(source)}:
            return ("FAIL", f"an ordinary plural is locked as the card {term!r}: {source!r}")
        if _gate(source, "鼠群很强。" if term == "rat" else "这些很烦。", "encn"):
            return ("FAIL", f"an ordinary plural is reported as a missing card: {source!r}")
    return ("PASS", "a card named in the plural is locked as the card, not as a different one; either Chinese "
                    "of a plural that ends a longer card's name passes; ordinary plurals lock nothing")


def _t_no_unit_is_not_the_keyword() -> tuple[str, str]:
    """EN->CN extraction: "no-unit" is a deck trait, not the keyword unit.

    The compound was split at the hyphen and unit locked as the keyword, so
    the gate demanded 单位; the quick tables render no-unit decks 气宗, and the
    7月 sample writes 气宗遗愿. "no unit" with a space is the community term
    气宗 and is locked as before."""
    ta = TermAuthority()

    def locked(text: str) -> set[str]:
        return {r["canonical_en"].lower() for r in ta.get_all_for_text(text)}

    if "unit" in locked("This card would be used in no-unit Deathwish with buffed Giant Toad."):
        return ("FAIL", "unit is still locked as the keyword inside no-unit")
    for translation in ("这张牌适合气宗构筑。", "这张牌适合无单位构筑。"):
        violations = _gate("This card fits no-unit builds.", translation, "encn")
        if violations:
            return ("FAIL", f"no-unit rendered as {translation!r} is blocked: {violations}")
    if "unit" not in locked("This card needs a unit on the board."):
        return ("FAIL", "the keyword unit is no longer locked where it is mentioned on its own")
    if "no unit" not in locked("This fits the no unit archetype."):
        return ("FAIL", "no unit (community term) is no longer locked")
    return ("PASS", "no-unit is one saying: the keyword unit is not locked inside it; "
                    "unit on its own and no unit are locked as before")


def _t_faction_abbreviation_in_deck_names() -> tuple[str, str]:
    """EN->CN gate: a faction abbreviation is read in context (user's ruling, 2026-12-20).

    Standing alone it is the faction's full name (NR is 北方领域; 北 alone does
    not do). Inside a deck name it is the deck name's last character:
    "Devotion Knights (NR)" is 赤诚骑士北, and the gate used to demand 北方领域
    on top of it. The abbreviation itself never stays in the Chinese."""
    # "Armor abuse (SK)" is how the quick tables spell the deck (lite/SKILL.md,
    # lite/AGENTS.md, flash/SKILL.md). The gate knew only armor spam and armor
    # sk, so it demanded 史凯利格 on top of 互口岛 (user's ruling, 2026-12-21:
    # the table takes the spelling, the quick tables stay as they are).
    for source, translation in (("Devotion Knights (NR) is strong.", "赤诚骑士北很强。"),
                                ("NR Devotion Knights is strong.", "赤诚骑士北很强。"),
                                ("Devotion Knights (NR) is strong.", "北方领域的赤诚骑士北很强。"),
                                ("Armor spam (SK) is strong.", "互口岛很强。"),
                                ("Armor abuse (SK) is strong.", "互口岛很强。"),
                                ("armor abuse (SK) is strong.", "互口岛很强。"),
                                ("Armor abuse (SK) is strong.", "史凯利格的互口岛很强。")):
        violations = _gate(source, translation, "encn")
        if violations:
            return ("FAIL", f"a faction abbreviation inside a deck name is blocked: {source!r}: {violations}")
    if _gate("NR is strong this patch.", "北方领域这个版本很强。", "encn"):
        return ("FAIL", "a faction abbreviation alone rendered as the full name is blocked")
    if not [v for v in _gate("NR is strong this patch.", "北这个版本很强。", "encn") if v.startswith("NR")]:
        return ("FAIL", "a faction abbreviation alone no longer requires the full name")
    if not [v for v in _gate("NR is strong. Devotion Knights (NR) too.", "北很强。赤诚骑士北也是。", "encn")
            if v.startswith("NR")]:
        return ("FAIL", "a faction abbreviation that also stands alone no longer requires the full name")
    if not [v for v in _gate("Devotion Knights (NR) is strong.", "NR 赤诚骑士北很强。", "encn")
            if v.startswith("NR")]:
        return ("FAIL", "a faction abbreviation left in the Chinese is not reported")
    # The possessive is allowed between the abbreviation and the deck name.
    violations = _gate("NR's Devotion Knights is strong.", "赤诚骑士北很强。", "encn")
    if violations:
        return ("FAIL", f"NR's Devotion Knights is not read as a deck name: {violations}")
    # A blank line, or any other word, ends the deck name: the abbreviation
    # that follows is on its own, before the name as after it.
    for source, translation in (("NG\n\nDevotion Knights is strong.", "帝国的赤诚骑士北很强。"),
                                ("Devotion Knights and NR are strong.", "赤诚骑士北很强。"),
                                ("Devotion Knights\n\n(NR) is strong.", "赤诚骑士北很强。")):
        left = [v for v in _enforce(source, translation, "encn")["violations"]
                if v["canonical_en"] in ("Nilfgaard", "Northern Realms")]
        if not left:
            return ("FAIL", f"an abbreviation that is not next to the deck name is read into it: {source!r}")
    # Text pasted from a web page has a no-break space between words: it is a
    # space, also right before the bracketed abbreviation.
    nb = "\u00a0"
    for source in (f"Devotion Knights{nb}(NR) is strong.", f"NR{nb}Devotion Knights is strong.",
                   f"Devotion Knights{nb}and{nb}NR are strong."):
        violations = _gate(source, "赤诚骑士北很强。" if "and" not in source else "北方领域的赤诚骑士北很强。", "encn")
        if violations:
            return ("FAIL", f"words separated by a no-break space are not read as one line: {source!r}: {violations}")
    # Inside a locked deck name the abbreviation itself never stays either.
    if not [v for v in _enforce("NR Devotion Knights is strong.", "NR 赤诚骑士北很强。", "encn")["violations"]
            if "NR" in v.get("found_in_translation", "")]:
        return ("FAIL", "an NR left in front of its own deck name is not reported")
    # The same for the quick tables' spelling: SK still never stays, and an SK
    # that also stands alone still needs the full name.
    if not [v for v in _enforce("Armor abuse (SK) is strong.", "SK 的互口岛很强。", "encn")["violations"]
            if "SK" in v.get("found_in_translation", "")]:
        return ("FAIL", "an SK left in front of Armor abuse is not reported")
    if not [v for v in _gate("SK is strong this patch. Armor abuse (SK) is strong too.", "互口岛很强。", "encn")
            if v.startswith("SK")]:
        return ("FAIL", "an SK that also stands alone no longer requires the full name next to Armor abuse")
    # The same the other way round: an archetype term does not reach an SK
    # that stands alone after it.
    for deck in ("Armor abuse (SK)", "Armor spam (SK)"):
        if not [v for v in _gate(f"{deck} is strong. SK is fine too.", "互口岛很强。", "encn") if v.startswith("SK")]:
            return ("FAIL", f"an SK that stands alone after {deck} no longer requires the full name")
    # An archetype is whatever row carries the mark in its abbreviations
    # column, so no card name and no deck name of the table may carry it.
    # (A keyword that is an archetype of a faction, like rain, sits in
    # competitive_terms.md as a competitive row.)
    marked = [e["canonical_en"] for e in TermAuthority()._entries.values()
              if e.get("type") not in ("competitive", "terminology")
              and any(a.strip().endswith(" archetype") for a in e.get("abbrevs", []))]
    if marked:
        return ("FAIL", f"a card or a deck name of the table carries an archetype mark: {marked}")
    # A card's abbreviation next to a deck name is the card, not the deck.
    left = [v for v in _enforce("GN Eist Warriors is strong.", "埃斯特征战很强。", "encn")["violations"]
            if v["canonical_en"] == "Golden Nekker"]
    if not left:
        return ("FAIL", "GN next to a deck name was widened to that deck name's Chinese")
    return ("PASS", "a faction abbreviation alone is the full name, inside a deck name the deck name's "
                    "Chinese, and it never stays in the Chinese")


def _t_abbreviation_never_stays() -> tuple[str, str]:
    """EN->CN gate: a card's abbreviation is never left in the Chinese (user's ruling, 2026-12-20).

    GN is always written out: 黄金孽鬼像, or 孽鬼 xx inside a deck name (孽鬼赏金).
    The gate used to put up with a GN left here and there as long as the full
    name stood somewhere else. A gloss in brackets is no leftover
    (黄金孽鬼像（GN）卡组), and the community's BC may stay, as the pack's
    style rule says."""
    for source, translation in (
            ("GN decks are strong. GN Bounty is too.", "黄金孽鬼像卡组很强。孽鬼赏金也是。"),
            ("GN decks are strong. GN Bounty is too.", "黄金孽鬼像卡组很强。黄金孽鬼像赏金也是。"),
            ("I faced GN decks twice.", "我碰了两次黄金孽鬼像（GN）卡组。"),
            ("I faced GN decks twice.", "我碰了两次孽鬼卡组。"),
            ("Golden Nekker is a strong card.", "黄金孽鬼像是张强卡。"),
            ("The Balance Council meets monthly. BC proposals are due soon.", "平衡委员会每月开会。BC 提案很快截止。")):
        violations = _gate(source, translation, "encn")
        if violations:
            return ("FAIL", f"a correct translation is blocked: {source!r} -> {translation!r}: {violations}")
    for source, translation in (
            ("GN decks are strong. GN Bounty is too.", "黄金孽鬼像卡组很强。GN 赏金也是。"),
            ("Golden Nekker is strong. GN Bounty is too.", "黄金孽鬼像很强。GN 赏金也是。"),
            ("GN decks are strong. GN Bounty is too.", "孽鬼卡组很强。GN 赏金也是。"),
            # Bracketed, but no Chinese name in front of it: not a gloss.
            ("GN decks are strong. GN Bounty is too.", "（GN）卡组很强。孽鬼赏金也是。")):
        left = [v for v in _enforce(source, translation, "encn")["violations"] if "GN" in v.get("found_in_translation", "")]
        if not left:
            return ("FAIL", f"a GN left in the Chinese is not reported: {translation!r}")
    # The card itself is never 孽鬼: that is Nekker.
    if "Golden Nekker" not in {v["canonical_en"] for v in _enforce("Golden Nekker is a strong card.", "孽鬼是张强卡。", "encn")["violations"]}:
        return ("FAIL", "the card Golden Nekker is satisfied by 孽鬼 (the card Nekker)")
    # The source names no deck with GN: 孽鬼 is not accepted, bare or longer.
    for translation in ("孽鬼是张强卡。", "孽鬼卡组很强。"):
        if "Golden Nekker" not in {v["canonical_en"] for v in _enforce("Golden Nekker is a strong card.", translation, "encn")["violations"]}:
            return ("FAIL", f"the card Golden Nekker is satisfied by {translation!r} although the source names no deck")
    # A bare 孽鬼 is the card Nekker, deck context or not; and a line break
    # after GN is not a deck being named.
    for translation in ("孽鬼很强。赤诚骑士北很强。", "孽鬼卡组很强。赤诚骑士北很强。"):
        if "Golden Nekker" not in {v["canonical_en"] for v in _enforce("GN\nDevotion Knights is strong.", translation, "encn")["violations"]}:
            return ("FAIL", f"GN before a line break is read as naming a deck: {translation!r}")
    # Once the source names a deck with GN, a deck is written 孽鬼 xx, or with
    # the card's full name. A bare 孽鬼 is still the card Nekker there.
    if "Golden Nekker" not in {v["canonical_en"] for v in _enforce("GN decks are strong. GN is the best card.", "孽鬼卡组很强。两张孽鬼。", "encn")["violations"]}:
        return ("FAIL", "a bare 孽鬼 satisfied GN in an article that names a deck with GN")
    deck_article = "GN decks are strong. GN is the best card."
    # (A 孽鬼 followed by a verb or an adjective reads as a deck's name, 孽鬼赢
    # included: a limit, written down in the changelog.)
    for translation in ("孽鬼卡组很强。孽鬼赏金也是。", "黄金孽鬼像卡组很强。黄金孽鬼像赏金也是。",
                        "孽鬼卡组很强。黄金孽鬼像是最强的卡。",
                        # One deck in a list: 雷蒂娅孽鬼或丹德里恩.
                        "孽鬼卡组很强。雷蒂娅孽鬼或丹德里恩都行。"):
        if _enforce(deck_article, translation, "encn")["violations"]:
            return ("FAIL", f"a deck written 孽鬼 xx is blocked in an article that names a deck with GN: {translation!r}")
    if _enforce("GN Bounty is strong. GN is the best card.", "孽鬼赏金很强。雷蒂娅孽鬼或丹德里恩都行。", "encn")["violations"]:
        return ("FAIL", f"a 孽鬼 that is one deck in a list is read as the card written short: "
                        f"{_gate('GN Bounty is strong. GN is the best card.', '孽鬼赏金很强。雷蒂娅孽鬼或丹德里恩都行。', 'encn')}")
    # A conjunction lists two decks: 孽鬼 itself names neither, so without
    # another deck name in the article GN still needs 黄金孽鬼像. 和 is a
    # conjunction too (雷蒂娅孽鬼和丹德里恩). 比/同/如 are function words: they
    # show the card written short. 和谐 / 同化 are deck words, not 和 / 同.
    for translation in ("雷蒂娅孽鬼或丹德里恩都行。", "雷蒂娅孽鬼和丹德里恩都行。", "孽鬼和丹德里恩都行。"):
        if "Golden Nekker" not in {v["canonical_en"] for v in _enforce(deck_article, translation, "encn")["violations"]}:
            return ("FAIL", f"a 孽鬼 in a list satisfies GN although it names no deck: {translation!r}")
    for translation in ("孽鬼卡组很强。雷蒂娅孽鬼和丹德里恩都行。", "孽鬼卡组很强。雷蒂娅孽鬼或丹德里恩都行。"):
        if _enforce(deck_article, translation, "encn")["violations"]:
            return ("FAIL", f"a deck named 孽鬼卡组 with a 孽鬼 in a list is blocked: {translation!r}")
    for translation in ("孽鬼卡组很强。孽鬼比丹德里恩强。", "孽鬼卡组很强。孽鬼同丹德里恩都行。",
                        "孽鬼卡组很强。孽鬼如丹德里恩。"):
        if "Golden Nekker" not in {v["canonical_en"] for v in _enforce(deck_article, translation, "encn")["violations"]}:
            return ("FAIL", f"a function word after 孽鬼 does not show the card written short: {translation!r}")
    for source, translation in (("GN Harmony decks are strong.", "孽鬼和谐卡组很强。"),
                                ("GN Assimilate decks are strong.", "孽鬼同化卡组很强。")):
        if _gate(source, translation, "encn"):
            return ("FAIL", f"a deck word after 孽鬼 is read as a function word: {source!r} -> {translation!r}: "
                            f"{_gate(source, translation, 'encn')}")
    # "with" after GN / Golden Nekker also names a deck, on its own (something
    # that is not a card, so no <term> with <card> expression covers it).
    for source in ("GN with something strong.", "Golden Nekker with something strong."):
        if _gate(source, "孽鬼卡组很强。", "encn"):
            return ("FAIL", f"\"with\" after GN / Golden Nekker no longer names a deck: {source!r}: "
                            f"{_gate(source, '孽鬼卡组很强。', 'encn')}")
    # The card itself is not written short, whichever form the deck's name
    # took: a 孽鬼 before a function word or a pronoun, or the card's own name
    # cut short, gives it away. Nor does another deck's name of the table
    # vouch for it: 孽鬼跳松 is GN Movement, and has its own lock.
    for source, translation in (
            (deck_article, "孽鬼卡组很强。孽鬼是最强的卡。"),
            (deck_article, "黄金孽鬼像卡组很强。孽鬼是最强的卡。"),
            (deck_article, "孽鬼卡组很强。孽鬼很强。"),
            (deck_article, "黄金孽鬼像卡组很强。用孽鬼的构筑都赢了。"),
            (deck_article, "黄金孽鬼像卡组很强。孽鬼像是最强的卡。"),
            ("GN Movement is strong. GN is the best card.", "孽鬼跳松很强。"),
            ("Golden Nekker decks are strong. Golden Nekker is the best card.", "黄金孽鬼像卡组很强。孽鬼是最强的卡。")):
        if "Golden Nekker" not in {v["canonical_en"] for v in _enforce(source, translation, "encn")["violations"]}:
            return ("FAIL", f"the card is written short and passes in an article that names a deck with GN: {translation!r}")
    # 孽鬼 is Nekker's own Chinese: where the article names that card, a bare
    # 孽鬼 may be it, and the deck's name vouches for GN.
    if _enforce("GN decks are strong. Nekker is weak. GN is the best card.", "孽鬼卡组很强。孽鬼很弱。孽鬼是必备的。", "encn")["violations"]:
        return ("FAIL", f"an article that names Nekker is blocked although its deck is written 孽鬼 xx: "
                        f"{_gate('GN decks are strong. Nekker is weak. GN is the best card.', '孽鬼卡组很强。孽鬼很弱。孽鬼是必备的。', 'encn')}")
    # The deck named with the card's full name (Golden Nekker decks) is the
    # same deck: its short form serves too.
    for source, translation in (("Golden Nekker decks are strong.", "孽鬼卡组很强。"),
                                ("Golden Nekker decks are strong.", "黄金孽鬼像卡组很强。")):
        if _gate(source, translation, "encn"):
            return ("FAIL", f"a deck named with the card's full name is blocked: {source!r} -> {translation!r}: "
                            f"{_gate(source, translation, 'encn')}")
    # Text pasted from a web page has a no-break space between words: GN
    # before a deck's name is read the same, and so is a gloss in brackets
    # and a deck said in passing.
    nb = "\u00a0"
    for source, translation in ((f"Shani is strong. GN{nb}Mobilization is the deck.", "夏妮很强。孽鬼战场动员就是那套卡组。"),
                                (f"Golden Nekker{nb}(GN) is strong.", "黄金孽鬼像很强。")):
        if _gate(source, translation, "encn"):
            return ("FAIL", f"words separated by a no-break space are not read as one line: {source!r}: "
                            f"{_gate(source, translation, 'encn')}")
    if [v for v in _gate(f"Nobody even played Knights, but Zeal{nb}with{nb}Viraxas.", "根本没人玩骑士，大家玩维拉克萨斯的灼心狂热。", "encn")
            if v.lower().startswith("zeal")]:
        return ("FAIL", "a deck said in passing is no longer covered when a no-break space separates its words")
    # A multi-word card's full name split by no-break spaces triggers the
    # deck context too (Golden Nekker decks); and a multi-word term before
    # "with" is covered (greedy Patricidal Fury with Regis).
    for source, translation in ((f"Golden{nb}Nekker{nb}decks are strong.", "孽鬼卡组很强。"),
                                (f"Golden{nb}Nekker{nb}decks are strong.", "黄金孽鬼像卡组很强。")):
        if _gate(source, translation, "encn"):
            return ("FAIL", f"a deck named with a full name split by no-break spaces is blocked: {source!r}: "
                            f"{_gate(source, translation, 'encn')}")
    if "Golden Nekker" in {v["canonical_en"] for v in _enforce(
            f"Golden{nb}Nekker{nb}with{nb}Musicians is strong.", "孽鬼配乐师很强。", "encn")["violations"]}:
        return ("FAIL", "Golden Nekker with ... is not read as naming a deck when split by no-break spaces")
    if _gate(f"It fits greedy Patricidal Fury{nb}with{nb}Regis.", "带雷吉斯的贪爆鸣镝动怒卡组。", "encn"):
        return ("FAIL", f"a multi-word term before \"with\" is not covered when split by no-break spaces: "
                        f"{_gate(f'It fits greedy Patricidal Fury{nb}with{nb}Regis.', '带雷吉斯的贪爆鸣镝动怒卡组。', 'encn')}")
    # A link, an address or a tag keeps its characters: they are no leftover.
    for translation in ("北方领域很强，见 [x](https://example.com/nr)。", "北方领域很强，见 https://example.com/nr/decks。",
                        "北方领域很强，#nr 的讨论很多。"):
        left = [v for v in _enforce("NR is strong this patch.", translation, "encn")["violations"]
                if "NR" in v.get("found_in_translation", "")]
        if left:
            return ("FAIL", f"an abbreviation inside a link is read as a leftover: {translation!r}: {left}")
    # A deck whose name the table spells in lowercase (knights nr) carries its
    # abbreviation all the same.
    if _gate("Knights NR is strong.", "骑士北很强。", "encn"):
        return ("FAIL", f"Knights NR written 骑士北 is blocked: {_gate('Knights NR is strong.', '骑士北很强。', 'encn')}")
    if not [v for v in _enforce("Knights NR is strong.", "骑士北很强，NR也不错。", "encn")["violations"]
            if "NR" in v.get("found_in_translation", "")]:
        return ("FAIL", "an NR left next to a deck name the table spells in lowercase is not reported")
    # Glued to Chinese, or inside a locked deck name: still a leftover.
    for source, translation, abbrev in (
            ("Golden Nekker is strong.", "黄金孽鬼像很强。GN卡组也很强。", "GN"),
            ("Golden Nekker is strong.", "黄金孽鬼像很强，两张GN。", "GN"),
            ("NR is strong this patch.", "北方领域很强，NR卡组也多。", "NR"),
            ("NR is strong this patch.", "北方领域很强，NR很强。", "NR"),
            ("GN decks are strong.", "黄金孽鬼像卡组很强，GN decks也不弱。", "GN"),
            ("GN Movement is strong.", "孽鬼跳松很强，GN Movement也不弱。", "GN"),
            ("NR Devotion Knights is strong.", "赤诚骑士北很强，NR牌也多。", "NR")):
        left = [v for v in _enforce(source, translation, "encn")["violations"]
                if abbrev in v.get("found_in_translation", "")]
        if not left:
            return ("FAIL", f"{abbrev} left in the Chinese is not reported: {translation!r}")
    # Other card abbreviations are leftovers too, not only GN: OTB, RSS.
    for source, translation, abbrev in (("Off the Books is strong.", "黑市买卖很强，OTB 卡组也很强。", "OTB"),
                                        ("Redanian Secret Service is strong.", "瑞达尼亚情报处很强，RSS 也强。", "RSS")):
        if not [v for v in _enforce(source, translation, "encn")["violations"]
                if abbrev in v.get("found_in_translation", "")]:
            return ("FAIL", f"{abbrev} left in the Chinese is not reported: {translation!r}")
    # A gloss in brackets after a Chinese name, on a lock that carries the
    # abbreviation itself.
    if _gate("I faced GN twice.", "我碰了两次黄金孽鬼像（GN）。", "encn"):
        return ("FAIL", f"a gloss in brackets is read as a leftover: {_gate('I faced GN twice.', '我碰了两次黄金孽鬼像（GN）。', 'encn')}")
    # The nickname's short form; CN->EN still knows the one Chinese of the row.
    if _gate("GN decks are strong.", "孽鬼卡组很强。", "encn"):
        return ("FAIL", f"the nickname GN deck is not satisfied by 孽鬼卡组: {_gate('GN decks are strong.', '孽鬼卡组很强。', 'encn')}")
    ta = TermAuthority()
    if "GN deck" not in {r["canonical_en"] for r in ta.get_all_for_text_cn("黄金孽鬼像卡组很强。")}:
        return ("FAIL", "CN->EN no longer reads 黄金孽鬼像卡组 as the deck GN deck")
    if _gate("黄金孽鬼像卡组很强。", "GN decks are strong.", "cnen"):
        return ("FAIL", f"CN->EN: 黄金孽鬼像卡组 -> GN decks is blocked: {_gate('黄金孽鬼像卡组很强。', 'GN decks are strong.', 'cnen')}")
    # flash has no gate: its rules must say the same as the pack's.
    flash = (SCRIPT_DIR.parent / "flash" / "SKILL.md").read_text(encoding="utf-8")
    # (The CN->EN rule also names "Golden Nekker、GN、R1": in an English reply they may stay.)
    if "可以留英文的有 GN、R1" in flash or "孽鬼卡组" not in flash:
        return ("FAIL", "flash/SKILL.md still lets GN stay in a Chinese reply or lacks 孽鬼卡组")
    return ("PASS", "a card's or faction's abbreviation never stays in the Chinese, glued or inside a deck "
                    "name; a gloss in brackets is no leftover; 孽鬼 xx serves GN where the source names a "
                    "deck; BC may stay")
# Report-order samples. EN->CN: the names grow longer while the text has them
# shorter first, so the lock's own order (longest name first) is not the
# translation's; one name the table records in lowercase ("lined pockets
# crimes") and the text capitalizes — two candidates of one length, and the one
# a set yielded first used to become the lock's key; two links the translation
# drops; abbreviations, numerals and an English parenthesis to locate.
_ORDER_EN_SOURCE = (
    "Read the [notes](https://example.com/a/notes) and the [list](https://example.com/b/list), "
    "then the [wiki](https://example.com/c/wiki) and the [tiers](https://example.com/d/tiers).\n\n"
    "Golden Nekker is great, Cleaver's Muscle too, and Arachas Mammuna. "
    "Triss: Butterflies and Philippa Eilhart round it out; Lined Pockets Crimes as well.\n"
)
_ORDER_EN_TRANSLATION = (
    "先看[说明](https://example.com/a/notes)，再看[列表](https://example.com/b/list)。\n\n"
    "Golden Nekker 很强，Cleaver's Muscle 也不错，Arachas Mammuna 同理 (Triss: Butterflies)。"
    "三点战力，十人口，加一点护甲；OP 和 CA 都同意。\n"
)
# CN->EN: three four-character typos of card names. The lock finds each in a
# window of the text (the fuzzy pass), and the windows of one length were read
# from a set.
_ORDER_CN_SOURCE = "皇家谕今、终末只战、刺骨冰箱都改了，配合拉尔维克的埃兰很强。\n"


def _seeded(script: str, args_: list[str], seed: int):
    """Run scripts/`script` under one hash seed — what a set's order depends on."""
    import os
    return run_utf8([sys.executable, "-B", str(SCRIPT_DIR / script), *args_], timeout=120,
                    env={**os.environ, "PYTHONHASHSEED": str(seed)})


def _first_offset(text: str, forms: list[str]) -> int | None:
    """Offset of the first of `forms` in `text` (lowercase on both sides); None when none is there."""
    lowered = text.lower()
    offsets = [o for o in (lowered.find(form.lower()) for form in forms) if o >= 0]
    return min(offsets) if offsets else None


def _t_gate_report_order_is_fixed() -> tuple[str, str]:
    """O1: the gate's report is the same under every hash seed, in a fixed order.

    Several checks collected what they found in a set and reported it in the
    set's order: leftover English card names, abbreviations, Chinese numerals,
    the links a translation dropped, the typo hits of a CN->EN lock, the cards
    effect_verifier lists. term_authority reported in the lock's order, and a
    name the text and the table spell in a different case became the lock's key
    by seed. Under another PYTHONHASHSEED the same translation got another
    report.

    Now what the translation can be pointed at is reported where it occurs and
    the rest by term name: residue at the offset of the leftover name, a term
    authority violation at the offset of the source form the translation still
    shows, a missing term after those by term. A lock lists the terms of a
    source in the source's own order.
    """
    import os
    with tempfile.TemporaryDirectory() as td:
        src, out = Path(td) / "source.md", Path(td) / "translated.txt"
        src.write_text(_ORDER_EN_SOURCE, encoding="utf-8")
        out.write_text(_ORDER_EN_TRANSLATION, encoding="utf-8")
        gate = [str(out), "--source", str(src), "--direction", "encn", "--json", "--verbose-terms"]
        seeds = (0, 1, 2, 3, 4, 5)
        reports = [_seeded("completeness_guard.py", gate, seed).stdout for seed in seeds]
        if len(set(reports)) != 1:
            return ("FAIL", f"the gate's JSON differs between hash seeds {seeds}: "
                            f"{len(set(reports))} distinct reports")
        checks = {c["name"]: c for c in json.loads(reports[0])["data"]["checks"]}
        text = out.read_text(encoding="utf-8")

        # Term authority: pointed at, by offset; missing, by term.
        keys = []
        for v in checks["term_authority"].get("violations", []):
            found = v.get("found_in_translation", "")
            forms = found.split(", ") if found not in ("", "(english term)") else [v["term"]]
            offset = _first_offset(text, forms)
            keys.append((offset is None, offset or 0, v["term"].lower()))
        pointed = sum(1 for key in keys if not key[0])
        if pointed < 4 or len(keys) - pointed < 2:
            return ("FAIL", f"sample no longer yields 4+ pointed-at and 2+ missing terms: {keys}")
        if keys != sorted(keys):
            return ("FAIL", f"term authority is not in report order (pointed at by offset, "
                            f"then missing by term): {keys}")
        # A leftover abbreviation glued to Chinese (两张GN卡组) sits at its
        # offset too, not in the missing bucket by term: the ASCII boundary
        # finds what _abbreviation_leftovers found, for offset and snippet.
        glued = _enforce("GN decks and Royal Decree are strong. Golden Nekker is a card.",
                         "两张GN卡组。先出 Royal Decree 吧。", "encn")["violations"]
        glued_names = [v["term"] for v in glued]
        if ("GN" not in glued_names or "Royal Decree" not in glued_names
                or glued_names.index("GN") > glued_names.index("Royal Decree")):
            return ("FAIL", f"a leftover abbreviation glued to Chinese is not reported where it occurs: "
                            f"{glued_names}")
        gn_violation = glued[glued_names.index("GN")]
        if gn_violation.get("found_in_translation") != "GN ×1" or "两张GN卡组" not in gn_violation.get("context", ""):
            return ("FAIL", f"the glued abbreviation's snippet is not where it occurs: {gn_violation}")

        # English residue: at the offset of each leftover name.
        residue = [i["message"] for i in checks["terminology"].get("issues", [])
                   if i.get("category") == "english_residue"]
        offsets = [text.find(m.split("「", 1)[1].split("」", 1)[0]) for m in residue]
        if len(offsets) < 4 or -1 in offsets or offsets != sorted(offsets):
            return ("FAIL", f"English residue is not at the offsets of the translation: {offsets} {residue}")
        # Chinese numerals and abbreviations: each at its own offset, too.
        for category in ("chinese_numerals", "abbreviation"):
            messages = [i["message"] for i in checks["terminology"].get("issues", [])
                        if i.get("category") == category]
            offsets = [text.find(m.split("「", 1)[1].split("」", 1)[0]) for m in messages]
            if len(offsets) < 2 or -1 in offsets or offsets != sorted(offsets):
                return ("FAIL", f"{category} is not at the offsets of the translation: {offsets} {messages}")

        # The lock (both directions) and effect_verifier's cards: one order
        # under every hash seed, and the source's own.
        code = ("import json, sys; sys.path.insert(0, '.'); "
                "from _shared import TermAuthority; from effect_verifier import _cards_in_source; "
                "ta = TermAuthority(); print(json.dumps({"
                "'en': [r['term'] for r in ta.get_all_for_text(sys.argv[1])], "
                "'cn': [r['term'] for r in ta.get_all_for_text_cn(sys.argv[2])], "
                "'cards': _cards_in_source(sys.argv[1])}, ensure_ascii=False))")
        orders = set()
        for seed in (0, 1, 2):
            r = run_utf8([sys.executable, "-B", "-c", code, _ORDER_EN_SOURCE, _ORDER_CN_SOURCE],
                         timeout=60, env={**os.environ, "PYTHONHASHSEED": str(seed)},
                         cwd=str(SCRIPT_DIR))
            if r.returncode != 0:
                return ("FAIL", f"extraction failed under PYTHONHASHSEED={seed}: {r.stderr[-200:]}")
            orders.add(r.stdout)
        if len(orders) != 1:
            return ("FAIL", f"the lock's term order differs between hash seeds: {len(orders)} distinct")
        terms = json.loads(orders.pop())
        if "Lined Pockets Crimes" not in terms["en"]:
            return ("FAIL", f"the lock's key is not the spelling the source uses: {terms['en']}")
        for source_text, names in ((_ORDER_EN_SOURCE, terms["en"]),
                                   (_ORDER_EN_SOURCE, terms["cards"]),
                                   (_ORDER_CN_SOURCE, terms["cn"])):
            offsets = [source_text.lower().find(name.lower()) for name in names]
            if -1 in offsets or offsets != sorted(offsets):
                return ("FAIL", f"not in the order the source has them: "
                                f"{list(zip(names, offsets))}")
        # CN->EN: Chinese residue in an English output is listed where the
        # translation has it, not longest name first.
        cn_src, cn_tr = Path(td) / "cn-source.md", Path(td) / "cn-translated.txt"
        cn_src.write_text("希里、皇家谕令、黄金孽鬼像和拉尔维克的埃兰都很强。\n", encoding="utf-8")
        cn_tr.write_text("Ciri 希里 is strong. Royal Decree 皇家谕令 and Golden Nekker 黄金孽鬼像 too; "
                         "Erland of Larvik 拉尔维克的埃兰 as well.\n", encoding="utf-8")
        r = _seeded("completeness_guard.py",
                    [str(cn_tr), "--source", str(cn_src), "--direction", "cnen", "--json"], 0)
        if r.returncode not in (0, 1) or not r.stdout:
            return ("FAIL", f"the CN->EN gate did not report: exit {r.returncode} {r.stderr[-200:]}")
        cn_checks = {c["name"]: c for c in json.loads(r.stdout)["data"]["checks"]}
        residue_cn = [i["message"] for i in cn_checks["terminology"].get("issues", [])
                      if i.get("category") == "chinese_residue"]
        cn_text = cn_tr.read_text(encoding="utf-8")
        cn_offsets = [cn_text.find(m.split("「", 1)[1].split("」", 1)[0]) for m in residue_cn]
        if len(cn_offsets) < 4 or -1 in cn_offsets or cn_offsets != sorted(cn_offsets):
            return ("FAIL", f"CN->EN Chinese residue is not at the offsets of the translation: "
                            f"{list(zip(residue_cn, cn_offsets))}")
        # CN->EN fuzzy pass past its cap (25): more hits than the cap must
        # leave the same hits under every seed. The windows came from a set, so
        # which hits were kept changed with the hash seed.
        ta = TermAuthority()
        cn_card_names = sorted({v.strip() for e in ta._entries.values() if e.get("type") == "card"
                                for v in e.get("cn", "").split("/")
                                if len(v.strip()) in (4, 5, 6)
                                and all("\u4e00" <= ch <= "\u9fff" for ch in v.strip())},
                               key=lambda x: (-len(x), x))
        mutated: list[str] = []
        for name_cn in cn_card_names:
            if len(mutated) >= 40:
                break
            typo = name_cn[:-1] + "鼍"
            if typo not in mutated and typo not in cn_card_names:
                mutated.append(typo)
        fuzzy_source = "、".join(mutated) + "。\n"
        fuzzy_code = ("import json, sys; sys.path.insert(0, '.'); "
                      "from _shared import TermAuthority; "
                      "ta = TermAuthority(); "
                      "print(json.dumps([[r['term'], r['canonical_en']] "
                      "for r in ta.get_all_for_text_cn(sys.argv[1]) if r['match_type'] == 'cn_fuzzy'], "
                      "ensure_ascii=False))")
        fuzzy_outputs = set()
        for seed in (0, 1, 2):
            r = run_utf8([sys.executable, "-B", "-c", fuzzy_code, fuzzy_source], timeout=60,
                         env={**os.environ, "PYTHONHASHSEED": str(seed)}, cwd=str(SCRIPT_DIR))
            if r.returncode != 0:
                return ("FAIL", f"the CN fuzzy pass failed under PYTHONHASHSEED={seed}: {r.stderr[-200:]}")
            fuzzy_outputs.add(r.stdout)
        if len(fuzzy_outputs) != 1:
            return ("FAIL", f"the CN fuzzy pass keeps different hits under different hash seeds: "
                            f"{len(fuzzy_outputs)} distinct")
        fuzzy_hits = json.loads(fuzzy_outputs.pop())
        if len(fuzzy_hits) < 25:
            return ("FAIL", f"the fuzzy-cap sample no longer reaches the cap (25): {len(fuzzy_hits)} hits")
    return ("PASS", "O1: the gate's JSON is the same under PYTHONHASHSEED=0..5; pointed-at violations by "
                    "offset, missing ones by term; residue, numerals and abbreviations by offset; CN->EN "
                    "residue by offset; the lock's order is the source's under 3 hash seeds; the fuzzy "
                    "pass past its cap keeps the same hits")


def _t_date_and_type_are_retired() -> tuple[str, str]:
    """O2: --date and --type are gone from prepare, run and pre, arguments included.

    No logic read them: they were written into the pack's Date / Type lines and
    the date / type fields of the JSON, nothing else. A pack that still carries
    them states a metadata step that does not exist.
    """
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "source.md"
        src.write_text("Golden Nekker is a strong gold card.\n", encoding="utf-8")
        retired = [
            ("translate.py", "--date", ["prepare", str(src), "--date", "2026-05", "--direction", "encn"]),
            ("translate.py", "--type", ["prepare", str(src), "--type", "patch-notes", "--direction", "encn"]),
            ("translate.py", "--date", ["run", str(src), "--date", "2026-05", "--direction", "encn"]),
            ("translate.py", "--type", ["run", str(src), "--type", "general", "--direction", "encn"]),
            ("auto_pipeline.py", "--date", ["pre", str(src), "--date", "2026-05", "--direction", "encn"]),
            ("auto_pipeline.py", "--type", ["pre", str(src), "--type", "general", "--direction", "encn"]),
        ]
        for script, token, args_ in retired:
            r = run_utf8([sys.executable, str(SCRIPT_DIR / script), *args_], timeout=120)
            if r.returncode != 2 or token not in (r.stderr or ""):
                return ("FAIL", f"retired {script} {args_[0]} {token} is still accepted: exit {r.returncode} "
                                f"{(r.stderr or r.stdout)[-160:]}")
        if src.with_name("source.pack.md").exists():
            return ("FAIL", "a pack was written although --date / --type were rejected")

        data = json.loads(_seeded("translate.py", ["prepare", str(src), "--direction", "encn", "--json"],
                                  0).stdout)["data"]
        pre = json.loads(_seeded("auto_pipeline.py", ["pre", str(src), "--direction", "encn"], 0).stdout)["data"]
        pack = src.with_name("source.pack.md").read_text(encoding="utf-8")
        for label, keys in (("prepare", data), ("pre", pre)):
            if {"date", "type"} & set(keys):
                return ("FAIL", f"{label} --json still carries date / type: {sorted(keys)}")
        if "- **Date**" in pack or "- **Type**" in pack:
            return ("FAIL", "the pack still carries a Date / Type line")
    return ("PASS", "O2: --date / --type are argument errors (exit 2) on prepare, run and pre; "
                    "pack and JSON carry neither")


_TESTS = [
    _t_en_extraction,
    _t_cn_extraction,
    _t_false_lock_guard,
    _t_subsume_guard,
    _t_ambiguous_base_priority,
    _t_ambiguous_rebuild,
    _t_subprocess_utf8,
    _t_format_issue_shapes,
    _t_lock_terms_filter,
    _t_violations_aggregation,
    _t_card_db_cache,
    _t_parse_ta_envelope,
    _t_pipeline,
    _t_lite_pack,
    _t_block_encn,
    _t_block_cnen,
    _t_cjk_absorb,
    _t_true_unknown,
    _t_lookup_card_db,
    _t_lookup_shows_what_it_finds,
    _t_pack_context_and_ambiguity,
    _t_punctuation_rule_exceptions,
    _t_colon_form_rules,
    _t_prepare_prints_pack,
    _t_pack_lists_every_ambiguous,
    _t_lite_rerun_hint_keeps_lite,
    _t_finish_prints_every_violation,
    _t_cnen_inflection,
    _t_cnen_false_blocks,
    _t_pack_and_gate_agree_on_collisions,
    _t_pack_skips_repeated_cards_and_empty_advice,
    _t_single_char_official_cn,
    _t_names_are_looked_up,
    _t_subsume_matches_whole_words,
    _t_every_official_card_name_passes,
    _t_official_keyword_data,
    _t_chinese_name_matching,
    _t_provision_above_power_is_normal,
    _t_slang_table_merge,
    _t_deck_expressions_cover_their_terms,
    _t_misspelt_card_name_locks_whole,
    _t_plural_card_names_lock_whole,
    _t_no_unit_is_not_the_keyword,
    _t_faction_abbreviation_in_deck_names,
    _t_abbreviation_never_stays,
    _t_extraction_is_seed_independent,
    _t_style_rules_spare_correct_text,
    _t_forbidden_term_inside_card_name,
    _t_table_wordings_pass_the_gate,
    _t_official_text_quoted_word_for_word,
    _t_lookalike_cards,
    _t_lookalike_pack,
    _t_wrong_card_is_blocked,
    _t_bare_ambiguous_base_in_chinese_source,
    _t_lookalike_health_check,
    _t_deck_names_melitele_and_temple,
    _t_lowercase_lookalike_is_named,
    _t_cn_lock_leaves_names_inside_names_alone,
    _t_repair_tracking,
    _t_new_format_checks,
    _t_h1_guard_fail_closed,
    _t_h2_fix_applies,
    _t_m9_guard_lock_build_fail,
    _t_m5_degradation_signal,
    _t_m5_consumer_propagation,
    _t_subprocess_timeout_str,
    _t_phase_c_ambiguous_direction,
    _t_direction_required,
    _t_direction_reaches_lock,
    _t_direction_mixed_sources,
    _t_untranslated_output,
    _t_direction_is_taken_from_the_argument,
    _t_health_section_crash_is_a_fail,
    _t_retired_commands_stay_retired,
    _t_blocking_violation_is_an_error,
    _t_gate_report_order_is_fixed,
    _t_date_and_type_are_retired,
]


def run() -> list[tuple[str, str]]:
    """Run all rebuild behavior tests; return [(status, message), ...]."""
    results: list[tuple[str, str]] = []
    for test in _TESTS:
        try:
            results.append(test())
        except Exception as e:  # noqa: BLE001
            results.append(("FAIL", f"{test.__name__}: raised {type(e).__name__}: {e}"))
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild behavior tests (committed synthetic)")
    parser.add_argument("--json", action="store_true", help="Emit a JSON envelope")
    args = parser.parse_args()
    results = run()
    passed = sum(1 for s, _ in results if s == "PASS")
    failed = sum(1 for s, _ in results if s == "FAIL")
    if args.json:
        from _shared import json_output
        json_output(
            {"passed": passed, "failed": failed, "total": len(results), "results": results},
            exit_code=0 if failed == 0 else 1,
        )
    print("=" * 60)
    print("REBUILD BEHAVIOR TESTS (committed synthetic)")
    print("=" * 60)
    for status, msg in results:
        print(f"  [{status}] {msg}")
    print()
    print(f"PASS: {passed}  FAIL: {failed}")
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
