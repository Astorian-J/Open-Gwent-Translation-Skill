#!/usr/bin/env python3
"""translate.py — Deterministic two-stage translation pipeline orchestrator.

The problem this solves: agents translating Gwent articles routinely skip the
SKILL.md workflow (no pre-processing, no final guard), producing translations
that *could* have been right but ship unverified, causing rework. translate.py
makes the deterministic shell around translation unavoidable:

    prepare  ->  [code] run pre-processing, build a "translation pack"
                       (no skipping: the pack is the only entry point)
        |
        v
    translate  ->  [LLM] the agent translates, guided by the pack
        |                  (the only non-deterministic step)
        v
    finish   ->  [code] run completeness_guard as a HARD gate (+ learn)
                       (no skipping: BLOCKED means the translation MUST NOT finalize)

Per SIMPLE-MCP-PLAN §2, translation itself stays with the LLM — this orchestrator
never calls an LLM API. It is a pure stdlib shell that reuses auto_pipeline.py
(pre) and completeness_guard.py (gate). No check logic is reimplemented here.

Usage:
    python3 scripts/translate.py prepare <source> --direction encn|cnen [--lite] [--json]
    python3 scripts/translate.py finish  <translated> --source <source> --direction encn|cnen [--json]

--direction is the task's translation direction and is required on every
stage: the agent decides it from the request (EN->CN or CN->EN) and states it
here. No stage infers it from the text — mixed Chinese/English Gwent text
defeats any such guess, and a wrong direction makes pack, lock and gate all
push the translation toward the wrong language.

Exit code:
    0 = PASS (prepare built a ready pack / finish gate passed)
    1 = BLOCKED (pre failed, gate failed, or the term-authority hole was hit)
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _shared import (DIRECTIONS, candidate_english, card_meta, card_type_word, format_issue,
                     json_output, run_utf8)
from check_translation import UNTRANSLATED_SUMMARY

SCRIPTS_DIR = Path(__file__).parent

# Sub-process timeouts (seconds). pre and guard each chain several sibling scripts.
PRE_TIMEOUT = 240
GUARD_TIMEOUT = 300
LEARN_TIMEOUT = 120
EFFECT_TIMEOUT = 120  # official-effect verbatim pass (informational; same budget as learn)

# Violations printed by a BLOCKED finish. Above it the list is cut and the rest
# stays in --json: a whole untranslated article otherwise prints one line per card.
VIOLATIONS_PRINT_CAP = 60


# --- Embedded style rules & checklists (mirrors SKILL.md Phase B/C) ---
# Inlined so the pack is self-contained: the agent does not have to bounce back
# to SKILL.md while translating. Keep these in sync with SKILL.md.

STYLE_ENC = [
    ("Language", "The output is Chinese: translate every sentence. Abbreviations (R1, BC) and short slang (gg wp) may stay; a locked card or faction abbreviation is written out (GN is 黄金孽鬼像, or 孽鬼 xx inside a deck name; NR alone is 北方领域); an output left in English is BLOCKED"),
    ("Tone", "Bilibili player community tone, concise, punchy, allow slang"),
    ("Sentence length", "Break long English sentences into 2-3 short Chinese sentences"),
    ("Voice", 'Active voice. "对手不管她" not "未被解掉"'),
    ("Numbers", "Always Arabic numerals (5点, 12人口, R3, 4P)"),
    ("Parentheses", "Chinese brackets （）, not English ()"),
    ("Dash", "No dash 「——」 to introduce or pad text: rewrite with commas, periods, or brackets. Keep one only where the source has a dash (em-dash or en-dash) at the same spot, inside official text copied verbatim, or inside code, links and Markdown syntax"),
    ("Colon", "No colon 「：/ :」 in prose: rewrite with commas or split the sentence. Keep one only where the source has a colon at the same spot, where official names and text copied verbatim already contain one (杰洛特：伊格尼法印, 部署：…; one added after an official name is prose), or where the format needs it (12:30, 3:1, links, code, Markdown table alignment). A kept colon is 「：」; official text quoted word for word keeps the colon it came with (「遗愿: …」)"),
    ("Verbs", "Oral Chinese: 塞进/拍下/骗出/处理掉/赚翻/撑过/不管她/改回去"),
    ("Rhetoric", "比喻/夸张/反讽/嘲讽：先识别意图，译意图不译字面，留住咬人味"),
    ("Style", "Apply user's style fingerprint preferences when available"),
]

STYLE_CN = [
    ("Language", "The output is English: no Chinese at all. Romanize Chinese player IDs (pinyin or their usual Latin form) and keep code and links as they are; leftover Chinese is BLOCKED"),
    ("Tone", "Casual but natural English. Not stiff or academic. Like a native player talking"),
    ("Sentence length", "Combine short Chinese sentences into flowing English prose"),
    ("Voice", 'Maintain active voice. "If left unanswered" not "If not dealt with by opponent"'),
    ("Numbers", 'Arabic numerals. "5 power, 12 provision", "R3", not "Round Three"'),
    ("Parentheses", "English parentheses (), not Chinese （）"),
    ("Dash", "No em-dash (—) in the English output: use commas, periods, or parentheses. Keep one only where the source has a dash (「——」, — or –) at the same spot, inside official text copied verbatim, or inside code, links and Markdown syntax"),
    ("Colon", "No colon in prose: use commas or split sentences. Keep one only where the source has a colon at the same spot, where official names and text copied verbatim already contain one (Geralt: Igni; one added after an official name is prose), or where the format needs it (12:30, 3:1, links, code, Markdown table alignment). A kept colon is the ASCII colon, not 「：」"),
    ("Slang", 'Preserve community slang: "nerf sponge", "abusive combo", "braindead deck"'),
    ("Rhetoric", "Preserve figurative intent & sarcasm; do not flatten irony or drain hyperbole"),
    ("Style", "Match the source's register (casual guide vs. formal analysis)"),
]

CHECKLIST_ENC = [
    "Written in Chinese, not left in the source (kept slang such as gg wp is fine)",
    'No "费/费用" in formal provision contexts (use 人口)',
    '"X for Y" -> "Y人口X战力" (not reversed, not identical numbers)',
    "Passive voice converted to active",
    "Arabic numerals throughout",
    "No English residue: all card names translated to Chinese",
    "Ambiguous card names include full subtitle",
    "Abbreviations expanded on first use (BC, OP, CA, etc.)",
    "Chinese parentheses （） used, not English ()",
    'Chinese colon "：" after Chinese characters, in card names and prose alike (a kept colon is "："; official ability text quoted word for word keeps its own)',
    "Term authority compliance: all locked terms used with official translations",
    "Context lock terms used consistently throughout",
    "Read once as a whole: every reference clear, paragraphs connect, terms and nicknames consistent throughout",
]

CHECKLIST_CN = [
    "No Chinese at all: everything translated, Chinese player IDs romanized",
    '"人口" -> "provision" (formal); "cost" only for SY Tribute',
    '"Y人口X战力" -> "X for Y" (correct order)',
    "No Chinese residue: all Chinese card names translated to English",
    "English parentheses () used, not Chinese （）",
    'English colon ":" throughout, never the full-width "：" (e.g. "Geralt: Igni")',
    'Community slang preserved: 气宗->"no unit", 互口岛->"armor abuse"',
    'Oral verbs mapped naturally: 赚翻->"generates huge value", 撑过->"survives"',
    "Tone: casual but not broken English. Reads like a native player wrote it",
    "Read once as a whole: every reference clear, paragraphs connect, terms and nicknames consistent throughout",
]

# Lite pack (chat-length content): style rows that matter for a short message.
# Filtered from the tables above BY LABEL so the two stay in sync — article-grade
# rows (sentence splitting, style fingerprint) would only pad what the model reads.
LITE_STYLE_ENC = ("Language", "Tone", "Voice", "Numbers", "Parentheses", "Dash", "Colon", "Verbs", "Rhetoric")
LITE_STYLE_CN = ("Language", "Tone", "Numbers", "Parentheses", "Dash", "Colon", "Slang", "Rhetoric")

# Balance change direction guidance — injected into the pack so the agent sees
# the buff/nerf direction rules inline (Gwent-specific: power/provision may be
# reversed for disloyal units and leaders). Mirrors style_reference.md.
PACK_BALANCE_GUIDE = [
    "## [JUDGE] Balance Change Direction（平衡调整增强削弱判断）",
    "",
    "翻译平衡调整（patch/buff/nerf）时必须准确判断增强/削弱方向。昆特牌设计特殊，方向不一定按数值直觉。",
    "",
    "**方向词：** `buff/buffed` = 增强；`nerf/nerfed` = 削弱；`change/adjust/tweak/rework` = 中性改动（别硬补方向）。",
    "",
    "**判断规则：**",
    "- 一般单位：战力+1=增强，战力−1=削弱；人口−1=增强，人口+1=削弱。",
    "- 间谍单位（Disloyal/不忠）：战力方向反 —— 战力−1=增强，战力+1=削弱（间谍战力算对方的，减战力对自己有利）。",
    "- 领袖卡（Leader，无战力只改人口）：人口方向反 —— 人口+1=增强，人口−1=削弱（人口高=能带更多牌）。",
    "",
    "**原则：** 原文明确 buff/nerf → 照原文方向译；只给数值 → 按规则判断方向**不要翻反**；无法判断 → 照翻事实不硬补。",
    "",
    "下方「官方效果」已按卡牌类型标注：[领袖·人口反向]/[间谍单位·战力反向]/[单位]，据此应用上述规则。",
    "",
]

# Markdown format preservation guidance — injected into the pack so the agent
# keeps the source's markdown structure 1:1. Mirrors style_reference.md.
PACK_FORMAT_GUIDE = [
    "## [JUDGE] Markdown Format Preservation（Markdown 格式保留）",
    "",
    "原文是 Markdown 时，译文必须 1:1 保留结构与标记，**只译文字不动标记**：",
    "- **逐行对应**：原文每行对应译文一行，不增减行、不合并/拆分、不改换行与空行（中→英把短句连成流畅英文时，只在行内合并）。",
    "- **标题**：`#` 数量一致，不改层级（`##` 还是 `##`）。",
    "- **列表**：`-`/`*`/`+` 标记与缩进一致，项数一致。",
    "- **表格**：`|` 列数一致，表头分隔行（`|---|`）原样保留，只译单元格文字。",
    "- **粗体/斜体**：`**xxx**`/`*xxx*` 标记保留在对应文字上。",
    "- **引用/代码/链接**：`>` 保留；`` `xxx` `` 与 ` ``` ` 围栏保留且代码内容不译；`[文字](url)` 只译文字，`---` 分隔线保留。",
    "",
]

# Context & expression guidance — injected into both packs, the full and the
# lite one. Every other rule is about terms and surface style; this is the one
# that tells the agent to read the whole text before writing, to keep what the
# text refers to, and to write for the target-language reader.
PACK_CONTEXT_GUIDE = [
    "## [JUDGE] Context & Expression（上下文与表达 — 先读懂全文，再按目标语言的习惯写）",
    "",
    "- **先通读，再动笔**：把全文（或整段对话）读完，弄清主题、作者的态度和行文线索，再逐段翻。",
    "- **上下文相连**：代词、被省略的主语、「这张牌」「这套」这类指代，按前文还原清楚；同一事物全文用同一个说法；句与句、段与段的承接（因果、转折、递进、追问）要译出来，不要逐句孤立地翻。",
    "- **表达以目标语言的读者为准**：先弄懂意思，再按目标语言的习惯重新组织，不贴着原文的语序和句式，读起来要像目标语言的玩家自己写的。锁表术语照抄，其余措辞按语境选。",
    "- **优先级**：[COPY] 节和门禁规则是硬的，在这个范围之内再谈读感。",
    "",
]

def _parse_json_envelope(stdout: str) -> dict | None:
    """Parse a JSON envelope from a script's stdout.

    Sub-scripts keep stdout pure JSON (their [WARN] diagnostics go to
    stderr), so a plain json.loads is the whole contract. A parse failure
    returns None and the caller treats the script as crashed — fail-closed,
    never a guess at "probably fine" output.
    """
    try:
        obj = json.loads(stdout)
    except (json.JSONDecodeError, ValueError):
        return None
    return obj if isinstance(obj, dict) else None


def _aggregate_violations(checks: list[dict]) -> list[dict]:
    """Collect the agent-actionable details of every failed guard check.

    Term authority entries carry term / expected_official / severity /
    offending_quote under "violations"; the other checks carry their own
    structured issue lists under "issues". Each aggregated entry is tagged
    with its source check so a BLOCKED report can be fixed without
    re-running the checkers by hand.
    """
    # residue_scan is a strict subset of terminology's issues (derived from the
    # same detector run) — aggregating it would duplicate every residue entry.
    # phase_c also re-runs the residue detector, so a further content-level
    # dedupe by message keeps one entry per independent problem.
    out: list[dict] = []
    seen: set[str] = set()
    for c in checks:
        if c.get("passed") or c.get("name") == "residue_scan":
            continue
        for i in (c.get("violations", []) or []) + (c.get("issues", []) or []):
            entry = {**i, "check": c.get("name", "?")} if isinstance(i, dict)                 else {"check": c.get("name", "?"), "message": str(i)}
            key = str(entry.get("message", "")) + "|" + str(entry.get("term", ""))
            if key in seen:
                continue
            seen.add(key)
            out.append(entry)
    return out


def run_script_json(script_name: str, args: list[str], timeout: int) -> tuple[bool, dict | None, str]:
    """Run a sibling script that prints a JSON envelope; return (returncode_zero, parsed_envelope, raw).

    How the script is asked for its JSON is the caller's business, stated in
    `args`: most scripts take --json; auto_pipeline.py pre prints JSON and
    nothing else. ok=False is NOT always fatal — a gate legitimately exits 1
    with valid JSON when it BLOCKS. Callers must inspect parsed["data"], not
    ok, to decide pass/fail. parsed is None only when the script crashed
    without emitting JSON.
    """
    script = SCRIPTS_DIR / script_name
    if not script.exists():
        return False, None, f"{script_name} not found"

    try:
        result = run_utf8(
            [sys.executable, str(script), *args],
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as e:
        raw = (e.stdout or "") + ("\n[stderr] " + e.stderr if e.stderr else "")
        return False, None, raw + f"\n[timeout] {script_name} exceeded {timeout}s"

    raw = result.stdout.strip()
    if result.stderr:
        raw += "\n[stderr] " + result.stderr.strip()

    parsed = None
    if result.returncode in (0, 1) and result.stdout:
        parsed = _parse_json_envelope(result.stdout)

    return result.returncode == 0, parsed, raw


def _join_list(value) -> str:
    """Render a lock-table field that may be a list or a scalar as a cell string."""
    if isinstance(value, list):
        return ", ".join(str(v) for v in value if v)
    return str(value) if value else ""


def _load_lock_terms(lock_path: str | None) -> list[dict]:
    """Read the FULL term lock from the context-lock file built by auto_pipeline pre.

    pre's JSON envelope trims `term_authority.locked_terms` down to a small subset
    (a token optimization), but the lock FILE written next to it holds every term
    that finish's term_authority will actually enforce. The translation pack must
    surface that complete set — otherwise the agent never sees mappings like
    终末之战 -> Ragh Nar Roog until finish rejects the translation, which forces a
    wasteful re-translate round (translate blind, then get corrected). Read the file.

    Returns a list of term dicts (each carrying canonical_en / cn / type / aliases /
    abbrevs). Empty list if the file is missing or unreadable; the caller falls back
    to the trimmed JSON subset in that case.
    """
    if not lock_path:
        return []
    try:
        data = json.loads(Path(lock_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    # Only enforced statuses belong in the MANDATORY table (same set as
    # context_lock's own enforcement filter): ambiguous entries carry an empty
    # official CN and pending entries are "translate by judgment" — rendering
    # either as a mandatory row with an empty Chinese cell contradicts the
    # pack's own ambiguous/pending sections.
    kept = ("confirmed", "auto_locked")
    terms = data.get("terms") or {}
    out: list[dict] = []
    if isinstance(terms, dict):
        for val in terms.values():
            if isinstance(val, dict) and val.get("status") in kept:
                out.append(dict(val))
    elif isinstance(terms, list):
        out = [t for t in terms if isinstance(t, dict) and t.get("status") in kept]
    return out


_CARD_DB_CACHE: tuple[int, bool] | None = None


def _card_db_status() -> tuple[int, bool]:
    """Return (card_count, ready) for the build-time card database.

    card_names_4lang.json is a build-time artifact (gitignored), built by
    build_card_names_reference.py. When it is missing or far below ~1381 cards,
    TermAuthority loads no card names and the lock is silently hollow — the agent
    then translates card names freely with no warning. Shared by build_pack (pack
    banner) and cmd_prepare (status line + ready flag).
    """
    global _CARD_DB_CACHE
    if _CARD_DB_CACHE is not None:
        return _CARD_DB_CACHE
    cards_json = SCRIPTS_DIR.parent / "references" / "card_names_4lang.json"
    count = 0
    if cards_json.exists():
        try:
            count = len(json.loads(cards_json.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError, ValueError):
            count = 0
    _CARD_DB_CACHE = (count, count >= 1000)
    return _CARD_DB_CACHE


def _card_type_tag(english_name: str) -> str:
    """Return a balance-direction type tag for a card name, or '' if unknown.

    Precedence: leader (provision-reversed) > disloyal unit (power-reversed) >
    plain unit. The tag hints which Balance Change Direction sub-rule applies to
    this card's effect, matching the guidance injected into the pack. Reads the
    card table _shared.card_meta loads: without it the tag is '', and the pack
    builds as it always did.
    """
    meta = card_meta()
    if not meta or not english_name:
        return ""
    entry = meta.get(english_name.lower().strip())
    if not entry:
        return ""
    if entry.get("is_leader"):
        return "[领袖·人口反向]"
    if entry.get("is_disloyal"):
        return "[间谍单位·战力反向]"
    if entry.get("type") == "Unit":
        return "[单位]"
    return ""


def _typed(entry: dict, direction: str) -> str:
    """A card as the target language writes it, with its type where the card
    table has one: 梅里泰莉（单位） for EN->CN, Melitele (unit) for CN->EN."""
    word = card_type_word(entry.get("type", ""), direction)
    if direction == "encn":
        return f"{entry.get('chinese', '')}（{word}）" if word else entry.get("chinese", "")
    return f"{entry.get('english', '')} ({word})" if word else entry.get("english", "")


def _lookalike_cells(entry: dict, direction: str) -> tuple[str, str]:
    """The two cells a card fills in the pack's look-alike table: the card in
    the language of the source (English for EN->CN, Chinese for CN->EN), and
    _typed. The entry of the "Not this card" column is written as
    ``english -> _typed`` (Temple of Melitele -> 梅里泰莉神庙：众祷（神器）),
    so both of its names are before the translator."""
    both = f"{entry.get('chinese', '')} = " if direction == "cnen" else f"{entry.get('english', '')} → "
    return (entry.get("english", "") if direction == "encn" else entry.get("chinese", ""),
            both + _typed(entry, direction))


def _ensure_card_db() -> tuple[int, bool]:
    """Ensure card_names_4lang.json is built; auto-build on first run if missing.

    The 4lang DB is a build-time artifact (CDPR copyright, gitignored). On a fresh
    clone with no install.sh run, it is absent and the lock would be silently
    hollow. Auto-build it here instead of failing: prefer a local card-db
    (offline, fast), else fetch online (~3 min, once; cached afterward). This makes
    the skill work out-of-the-box — users need not know to run install.sh first.
    Returns (count, ready) after the attempt.
    """
    count, ready = _card_db_status()
    if ready:
        return count, ready

    print("=" * 60, file=sys.stderr)
    print("[AUTO] Card database (card_names_4lang.json) not built — building now", file=sys.stderr)
    print("[AUTO] First run only; ~3 min if fetching online, needs internet.", file=sys.stderr)
    print("=" * 60, file=sys.stderr)
    build_script = SCRIPTS_DIR / "build_card_names_reference.py"
    src_dir = os.environ.get("GWENT_CARD_DB") or str(Path.home() / "gwent-card-db")
    if Path(src_dir).is_dir():
        build_args = ["--src", src_dir]
        print(f"[AUTO] Using local card-db: {src_dir}", file=sys.stderr)
    else:
        build_args = ["--fetch"]
        print("[AUTO] No local card-db found; fetching from api.gwent.one ...", file=sys.stderr)
    try:
        result = run_utf8(
            [sys.executable, str(build_script), *build_args],
            timeout=300,
        )
    except subprocess.TimeoutExpired:
        print("[WARN] Auto-build timed out (5 min). Build manually:", file=sys.stderr)
        print("       python3 scripts/build_card_names_reference.py --fetch", file=sys.stderr)
        return _card_db_status()
    if result.returncode != 0:
        msg = (result.stderr or result.stdout or "").strip()[:200]
        print(f"[WARN] Auto-build failed: {msg}", file=sys.stderr)
        print("[WARN] Build manually: python3 scripts/build_card_names_reference.py --fetch", file=sys.stderr)
        return _card_db_status()
    print("[AUTO] Card database built.", file=sys.stderr)
    global _CARD_DB_CACHE
    _CARD_DB_CACHE = None  # the file just changed on disk — re-read it fresh
    return _card_db_status()


def build_pack(source_path: Path, direction: str, pre_data: dict, lock_built: bool,
               lite: bool = False) -> str:
    """Assemble the Markdown translation pack from auto_pipeline pre's JSON output.

    lite=True builds the chat-length pack: sections finish --lite does not gate on
    (balance direction, markdown format, official effect text, Phase C checklist)
    are dropped and the style table is filtered to LITE_STYLE_* rows. The term
    lock / ambiguous / slang content — everything the lite gate enforces or that
    guides a short message — is identical to the full pack.
    """
    card_db_count, cards_ready = _card_db_status()

    ta = pre_data.get("term_authority", {}) or {}
    locked = ta.get("locked_terms", []) or []
    ambiguous = ta.get("ambiguous_terms", []) or []
    pending = ta.get("pending_terms", []) or []
    card_refs = pre_data.get("card_references", []) or []
    effects = pre_data.get("official_effects", []) or []
    slang = pre_data.get("slang_hints", []) or []
    lookalikes = pre_data.get("lookalikes", []) or []

    is_encn = direction == "encn"
    dir_label = "EN -> CN" if is_encn else "CN -> EN"
    dir_note = "Bilibili player community tone" if is_encn else "Casual natural English"
    style_rules = STYLE_ENC if is_encn else STYLE_CN
    if lite:
        keep = LITE_STYLE_ENC if is_encn else LITE_STYLE_CN
        style_rules = [row for row in style_rules if row[0] in keep]
    checklist = CHECKLIST_ENC if is_encn else CHECKLIST_CN

    L: list[str] = []
    L.append("# Gwent Translation Pack")
    L.append("")
    L.append(f"- **Source**: `{source_path}`")
    L.append(f"- **Direction**: {dir_label} ({dir_note})")
    if not lite:
        L.append("- **Generated by**: `translate.py prepare`")
    L.append("")
    L.append("> Read this pack BEFORE translating. Use locked terms exactly;")
    if lite:
        L.append("> do not translate literally.")
    else:
        L.append("> copy official effect text verbatim; do not translate literally.")
    L.append("")
    L.append("> **分节标记 Section tags** — content sections below are tagged (NEXT STEP 除外):")
    L.append("> - **[COPY 照抄]** — 现成译文/对照表/官方文本：逐字使用，零创造空间。违反会被 finish 拦下或属事实错误。")
    if lite:
        L.append("> - **[JUDGE 判断]** — 规则与提示：按引导用自己的判断执行（风格、俚语）。")
    else:
        L.append("> - **[JUDGE 判断]** — 规则与提示：按引导用自己的判断执行（风格、方向、格式、俚语）。")
    L.append("")
    L.append("> **专有名词铁律 Term rule**: 源文里的人名/卡牌名/关键词/机制词/地名，凡疑似昆特牌专有名词，")
    L.append("> 一律以 [COPY] 节的官方译名为准 — **禁止凭记忆自创译名**（自己「记得」的译名可能错）。")
    L.append("> 判断「疑似」看语境：对局/卡组/机制/平衡讨论里的词都算（日常词如 weather/shield/consume 在对局语境也算）。")
    if lock_built and cards_ready:
        L.append("> `prepare` 已把全篇查过一遍：锁表和歧义名就是查得到的结果，待定词一节是查不到的 — 这三处有的词不用再查。")
        L.append("> 三处都没有、你又怀疑是专名的词，先查证再翻，别赌记忆；攒成一批，一条命令查完：")
        L.append(f">   python3 {SCRIPTS_DIR / 'lookup.py'} \"<词>\" --plain")
    L.append("")

    if not lock_built:
        L.append("> WARNING: context lock failed to build — the MANDATORY term lock")
        L.append("> table below is EMPTY. Translate cautiously and re-run prepare.")
        L.append("")

    if not cards_ready:
        L.append("> **STOP — card database not ready**: `card_names_4lang.json` has only")
        L.append(f"> {card_db_count} cards (expected ~1381). The lock table below is INCOMPLETE")
        L.append("> — card names will NOT be extracted/locked, so they will be translated")
        L.append("> freely (unverified). Build it FIRST, then re-run prepare:")
        L.append(">   python3 scripts/build_card_names_reference.py   # then re-run prepare")
        L.append("")

    # Style rules
    L.append("## [JUDGE] Style Rules (风格规则)")
    L.append("")
    L.append("| Dimension | Rule |")
    L.append("|-----------|------|")
    for dim, rule in style_rules:
        L.append(f"| {dim} | {rule} |")
    L.append("")
    L.extend(PACK_CONTEXT_GUIDE)

    if not lite:
        L.extend(PACK_BALANCE_GUIDE)
        L.extend(PACK_FORMAT_GUIDE)

    # Mandatory term lock table — show the SAME complete lock set that finish's
    # term_authority enforces. pre's JSON `locked_terms` is a token-trimmed subset;
    # the lock FILE has the full set. Fall back to the JSON subset only if the file
    # is unreadable. Cards sorted first (the agent most needs card-name mappings).
    full_terms = _load_lock_terms(pre_data.get("lock_path"))
    lock_rows = full_terms if full_terms else locked
    lock_rows = sorted(lock_rows, key=lambda t: (0 if t.get("type") == "card" else 1,))
    L.append("## [COPY] MANDATORY Term Lock Table (强制术语锁表 — 卡牌在前，照此译名，勿字面直译)")
    L.append("")
    if lock_rows:
        L.append("| English | Chinese | Aliases | Abbrevs |")
        L.append("|---------|---------|---------|---------|")
        for t in lock_rows:
            en = t.get("canonical_en", "")
            cn = t.get("cn") or t.get("chinese", "")
            L.append(
                f"| {en} | {cn} "
                f"| {_join_list(t.get('aliases'))} | {_join_list(t.get('abbrevs'))} |"
            )
    else:
        L.append("_(no enforced terms — the lock held only ambiguous/pending entries; see the sections below)_")
    L.append("")

    # Ambiguous names. EN->CN: one base name, several Chinese cards — the
    # context clue picks the version. CN->EN: one Chinese name, several
    # official English names — any of them passes the gate. The EN->CN wording
    # never said so, and the agent looked names up that were already listed.
    if ambiguous:
        if is_encn:
            L.append("## [COPY] Ambiguous Names (歧义名 — 按原文语境选一个版本，照抄其全名)")
            L.append("")
            L.append("原文只出现基础名时，按语境线索（括号内）判断是哪个版本，译文用全名：")
        else:
            L.append("## [COPY] Ambiguous Names (一名多译 — 任选其一，照抄英文全名)")
            L.append("")
            L.append("下面的中文名对应几个官方英文名，任选其一照抄即可，不用再查库：")
        L.append("")
        for a in ambiguous:
            en = a.get("canonical_en") or a.get("extracted", "")
            variants = a.get("variants", []) or []
            if not is_encn:
                # The forms the gate accepts — one shared list, so the pack's
                # "take any of these" can never promise more than the gate takes.
                ens = candidate_english(variants)
                vstr = " / ".join(ens) if ens else a.get("type", "")
            elif variants:
                vstr = "; ".join(
                    f'{v.get("en", "")}->{v.get("cn", "")}'
                    + (f'（{v["clue"]}）' if v.get("clue") else "")
                    for v in variants
                )
            else:
                vstr = a.get("type", "")
            L.append(f"- **{en}** — {vstr}")
        L.append("")

    # Look-alike cards. A card the source names whose English name another
    # official card holds, next to that other card and its type: the lock row
    # (Melitele = 梅里泰莉) says which Chinese to write and nothing about the
    # artifact 梅里泰莉神庙 the name brings to mind. In the lite pack too: the
    # lite gate reports the same wrong card.
    if lookalikes:
        L.append("## [COPY] Look-alike Card Names (易混卡名 — 名字含在别的卡名里，是不同的卡)")
        L.append("")
        if is_encn:
            L.append("原文写的是第一列的卡，译文用第二列（第一列是歧义基础名的，版本按上一节选）。")
            L.append("第三列是别的卡，名字更长，原文没有提这张卡，别把它单独写成一张卡：")
            L.append("")
            L.append("| In the source | Translate as | Not this card |")
        else:
            L.append("原文写的是第一列的卡，译文用第二列。第三列是别的卡，英文名更长，原文没有提这张卡，别把它单独写成一张卡：")
            L.append("")
            L.append("| 原文 | Translate as | Not this card |")
        L.append("|---|---|---|")
        for h in lookalikes:
            L.append(f"| {_lookalike_cells(h, direction)[0]} | {_typed(h, direction)} | "
                     + "；".join(_lookalike_cells(o, direction)[1] for o in h.get("others", [])) + " |")
        L.append("")

    # Pending terms
    if pending:
        L.append("## [JUDGE] Pending Terms (待定词 — 参考库没有，凭判断翻；复现就记入)")
        L.append("")
        for p in pending:
            L.append(f"- {p.get('extracted', '')} ({p.get('status', '')})")
        L.append("")

    # Card quick reference. pre lists every card it spotted, lock table or not;
    # a card the lock table or the ambiguous section already shows would be a
    # second copy of a line the agent has just read, so only the rest are kept.
    listed = {str(t.get("canonical_en", "")).lower() for t in lock_rows}
    listed |= {str(a.get("canonical_en") or a.get("extracted") or "").lower() for a in ambiguous}
    extra_cards = [c for c in card_refs if str(c.get("english", "")).lower() not in listed]
    if extra_cards:
        L.append("## [COPY] Card Name Quick Reference (卡名快查 — 官方译名对照)")
        L.append("")
        L.append("| English | Chinese |")
        L.append("|---------|---------|")
        for c in extra_cards:
            L.append(f"| {c.get('english', '')} | {c.get('chinese', '')} |")
        L.append("")

    # Official effect text. Each entry is annotated with a card type tag
    # ([领袖·人口反向]/[间谍单位·战力反向]/[单位]) so the agent applies the
    # Balance Change Direction rule correctly when translating effect text.
    # Lite skips it: chat snippets never quote effects verbatim, and the
    # injected ability text is the single largest per-card payload.
    if effects and not lite:
        L.append("## [COPY] Official Effect Text (官方效果 — 逐字照抄，勿改写)")
        L.append("")
        for e in effects:
            en = e.get("english", "")
            tag = _card_type_tag(en)
            header = f"### {en} -> {e.get('chinese', '')}"
            if tag:
                header += f" {tag}"
            L.append(header)
            L.append("")
            L.append(e.get("official_ability", "") or "")
            L.append("")

    # Slang hints
    if slang:
        L.append("## [JUDGE] Slang / Jargon Hints (俚语提示 — 按意向译，勿字面)")
        L.append("")
        L.append("| English | Intended CN | Note |")
        L.append("|---------|-------------|------|")
        for s in slang:
            L.append(
                f"| {s.get('english', '')} | {s.get('intended_cn', '')} | {s.get('note', '')} |"
            )
        L.append("")

    # Phase C acceptance checklist — full flow only: finish --lite does not run
    # the Phase C checks, so a checklist in the lite pack would ask the agent to
    # self-check gates that will never fire.
    if not lite:
        L.append("## [JUDGE] Phase C Acceptance Checklist (验收清单 — 翻完逐条自检)")
        L.append("")
        for item in checklist:
            L.append(f"- [ ] {item}")
        L.append("")

    # Next-step hard rule
    L.append("## NEXT STEP (铁律)")
    L.append("")
    if lite:
        L.append("1. Translate the source now, following the locked terms above and the")
        L.append("   Context & Expression rules.")
        L.append("2. Save the translation, then gate it in ONE command (NOT final until PASS):")
        L.append("")
        L.append("   ```bash")
        L.append(
            f"   python3 {(SCRIPTS_DIR / 'translate.py').resolve()} finish <translated> "
            f"--source {source_path.resolve()} --direction {direction} --lite"
        )
        L.append("   ```")
        L.append("")
        L.append("> **BLOCKED** = fix per the violation list and re-run. Max 3 rounds.")
        L.append("> Term violations carry the official rendering to apply; an `untranslated`")
        L.append("> violation means: re-translate.")
        L.append("")
    else:
        L.append("1. Read the **full source** once before you write, then translate it following")
        L.append("   the style rules + locked terms above and the Context & Expression rules.")
        L.append("2. Save the translation to a file (e.g. `translated.txt`).")
        L.append("3. Run the hard gate — the translation is NOT final until it PASSes:")
        L.append("")
        L.append("   ```bash")
        L.append(
            f"   python3 {(SCRIPTS_DIR / 'translate.py').resolve()} finish translated.txt "
            f"--source {source_path.resolve()} --direction {direction}"
        )
        L.append("   ```")
        L.append("")
        L.append("> `finish` runs ALL checks. **BLOCKED = do not finalize.** Fix and re-run until PASS.")
        L.append("")

    return "\n".join(L)


def cmd_prepare(args: argparse.Namespace) -> None:
    source_path = Path(args.source)
    if not source_path.exists():
        if args.json:
            json_output(None, errors=[f"source file not found: {args.source}"], exit_code=1)
        print(f"Error: source file not found: {args.source}")
        sys.exit(1)

    # Direction is the task's own, stated by the agent via --direction. The
    # same value drives the pack (style, checklist) and, forwarded to pre, the
    # context lock — so the lock finish enforces is built for the direction the
    # pack was written for.
    direction = args.direction

    # Ensure the card DB BEFORE pre (pre loads it via TermAuthority; a missing DB
    # would silently produce a hollow lock). Auto-builds on first run.
    card_db_count, cards_ready = _ensure_card_db()

    # effect_text is an enhancement layer (official ability text injection). If
    # missing, translation still works — just warn, don't auto-build (slow fetch).
    if not (SCRIPTS_DIR.parent / "references" / "effect_text.json").exists():
        print("[INFO] effect_text.json 缺失（官方效果逐字注入不可用，翻译照跑）。", file=sys.stderr)
        print("       想补跑: python3 scripts/build_effect_reference.py --fetch  (约 3 分钟)", file=sys.stderr)

    # Run auto_pipeline pre (Phase A, reused wholesale). --verbose-terms: the pack
    # renders the ambiguous / pending / card-reference lists as they come back,
    # and finish enforces the complete lock — a top-5 sample had the agent
    # translate names it never saw listed. `pre` prints JSON and nothing else,
    # so it takes no --json.
    pre_args = ["pre", str(source_path), "--direction", direction, "--verbose-terms"]
    _ok, parsed, raw = run_script_json("auto_pipeline.py", pre_args, PRE_TIMEOUT)

    if not parsed or "data" not in parsed:
        if args.json:
            json_output(None, errors=[f"auto_pipeline pre failed to return JSON: {raw}"], exit_code=1)
        print("=" * 60)
        print("TRANSLATE — PREPARE")
        print("=" * 60)
        print(f"\n[ERROR] auto_pipeline pre did not return usable output:\n{raw}")
        sys.exit(1)

    pre_data = parsed["data"]
    pre_exit_code = parsed.get("exit_code", 1)
    lock_built = bool(pre_data.get("lock_built", False))

    pack_path = source_path.with_name(source_path.stem + ".pack.md")
    pack_content = build_pack(source_path, direction, pre_data, lock_built, lite=args.lite)
    try:
        pack_path.write_text(pack_content, encoding="utf-8")
    except OSError as e:
        if args.json:
            json_output(None, errors=[f"failed to write pack: {e}"], exit_code=1)
        print(f"Error: failed to write pack to {pack_path}: {e}")
        sys.exit(1)

    # Bind the pack to its source: snapshot the lock next to the pack (same
    # naming convention), stamped with the source's content hash and the task
    # direction. finish reuses this snapshot instead of rebuilding, and refuses
    # to gate against a source that changed after prepare (unless
    # --allow-source-changed) or a snapshot prepared for another direction —
    # closing the window where the agent translates pack A but the gate
    # rebuilds its lock from a mutated source, or verifies the other language.
    source_sha = hashlib.sha256(source_path.read_bytes()).hexdigest()
    lock_src = Path(pre_data.get("lock_path", "")) if pre_data.get("lock_path") else None
    lock_sidecar = source_path.with_name(source_path.stem + ".lock.json")
    if lock_src and lock_src.exists():
        try:
            lock_json = json.loads(lock_src.read_text(encoding="utf-8"))
            lock_json["_prepare_meta"] = {"source_sha256": source_sha, "direction": direction}
            lock_sidecar.write_text(json.dumps(lock_json, ensure_ascii=False), encoding="utf-8")
        except (OSError, json.JSONDecodeError) as e:
            print(f"[WARN] lock sidecar not written ({e}); finish will rebuild from source", file=sys.stderr)
            lock_sidecar = None

    ready = lock_built and pre_exit_code == 0 and cards_ready

    data = {
        "command": "prepare",
        "source": str(source_path),
        "direction": direction,
        "lite": bool(args.lite),
        "pack_path": str(pack_path),
        "pre_exit_code": pre_exit_code,
        "lock_built": lock_built,
        "lock_sidecar": str(lock_sidecar) if lock_sidecar else None,
        "source_sha256": source_sha,
        "term_counts": {
            "locked": pre_data.get("term_authority", {}).get("locked_count", 0),
            "ambiguous": pre_data.get("term_authority", {}).get("ambiguous_count", 0),
            "pending": pre_data.get("term_authority", {}).get("pending_count", 0),
        },
        "ready": ready,
        "cards_ready": cards_ready,
        "card_db_count": card_db_count,
    }

    if args.json:
        json_output(data, exit_code=0 if ready else 1)

    # Human-readable
    print("=" * 60)
    print("TRANSLATE — PREPARE")
    print("=" * 60)
    print(f"\nSource:    {source_path}")
    print(f"Direction: {'EN->CN' if direction == 'encn' else 'CN->EN'}")
    print(f"Pack:      {pack_path}")
    print(f"Lock:      {'built' if lock_built else 'FAILED (pack written with empty lock table)'}")
    print(f"CardDB:    {card_db_count} cards {'(READY)' if cards_ready else '(NOT READY — run build_card_names_reference.py, then re-run prepare)'}")
    print(f"Terms:     {data['term_counts']['locked']} locked, "
          f"{data['term_counts']['ambiguous']} ambiguous, "
          f"{data['term_counts']['pending']} pending")
    print("")
    if ready:
        print("[PASS] Pack ready. The pack is printed below: read it, translate the source,")
        print("         then run `finish` as its last section says.")
    else:
        if not cards_ready:
            print(f"[WARN] Card database NOT ready ({card_db_count} cards). Lock table is INCOMPLETE")
            print("       — card names will not be verified. Build it, then re-run prepare:")
            print("           python3 scripts/build_card_names_reference.py")
        else:
            print("[WARN] Pack written but incomplete (see above). Translate cautiously,")
            print("       and investigate the failed pre-step before finalizing.")
    # The pack follows the summary, so the agent reads one command's output
    # instead of opening the file in a second step. `--json` stays machine-only.
    print("")
    print(pack_content, end="")
    sys.exit(0 if ready else 1)


def cmd_finish(args: argparse.Namespace) -> None:
    translated_path = Path(args.translated)
    source_path = Path(args.source)

    if not translated_path.exists():
        if args.json:
            json_output(None, errors=[f"translated file not found: {args.translated}"], exit_code=1)
        print(f"Error: translated file not found: {args.translated}")
        sys.exit(1)
    if not source_path.exists():
        if args.json:
            json_output(None, errors=[f"source file not found: {args.source}"], exit_code=1)
        print(f"Error: source file not found: {args.source}")
        sys.exit(1)

    direction = args.direction

    # Hard gate. Prefer the prepare-time lock snapshot (pack/lock binding):
    # reusing it guarantees the gate judges against the same term set the
    # agent translated from. The snapshot is only valid for the task it was
    # prepared for. A source that changed after prepare invalidates it —
    # refuse unless --allow-source-changed (the right fix is re-running
    # prepare so pack and gate stay in sync). A snapshot prepared for another
    # direction holds a lock extracted from the other language, so it is
    # never reused: the agent translated from a pack for a different task.
    lock_sidecar = source_path.with_name(source_path.stem + ".lock.json")
    lock_reused = False
    source_changed = False
    block_before_guard = None
    # --source is ALWAYS forwarded (alongside --lock when a snapshot exists):
    # the guard's terminology check uses the lock, but check_translation's
    # source-aware structural checks (protected tokens, marker loss,
    # completeness) need the source text itself.
    guard_args = [str(translated_path), "--direction", direction, "--source", str(source_path)]
    if lock_sidecar.exists():
        try:
            sidecar = json.loads(lock_sidecar.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            sidecar = None
        # A snapshot that parses but has the wrong shape is as unusable as an
        # unreadable one: no direction can be read off it.
        meta = sidecar.get("_prepare_meta") if isinstance(sidecar, dict) else None
        sidecar_meta = meta if isinstance(meta, dict) else {}
        snapshot_direction = sidecar_meta.get("direction")
        if snapshot_direction != direction:
            state = (
                "was prepared for EN->CN" if snapshot_direction == "encn"
                else "was prepared for CN->EN" if snapshot_direction == "cnen"
                else "records no direction (it predates explicit directions, "
                     "was built by hand, or is unreadable)"
            )
            block_before_guard = (
                f"{lock_sidecar.name} {state}, but finish was called with --direction {direction}. "
                f"finish reuses a snapshot only when it was prepared for the same direction, so that "
                f"pack, lock and gate describe one task. Re-run prepare with --direction {direction}."
            )
        else:
            current_sha = hashlib.sha256(source_path.read_bytes()).hexdigest()
            if sidecar_meta.get("source_sha256") and sidecar_meta["source_sha256"] != current_sha:
                source_changed = True
                if not args.allow_source_changed:
                    block_before_guard = (
                        "source changed after prepare: the pack's term lock is stale. "
                        "Re-run prepare on the current source (or pass --allow-source-changed "
                        "to gate against a freshly rebuilt lock)."
                    )
            if not source_changed:
                guard_args.extend(["--lock", str(lock_sidecar)])
                lock_reused = True
            # A changed source NEVER reuses the snapshot: --allow-source-changed
            # only bypasses the BLOCK above, and the gate then rebuilds its lock
            # from the CURRENT source — that is the documented contract.
    if not lock_reused:
        # No prepare snapshot next to this source. Usually fine (prepare was
        # run elsewhere / old layout), but the #1 cause is a mistyped or
        # wrong --source — the gate would then verify against a DIFFERENT
        # article's terms. Name the snapshots that DO exist nearby so the
        # caller can spot the mismatch at a glance instead of debugging
        # weird violations later.
        siblings = sorted(source_path.parent.glob("*.lock.json"))
        if siblings and not lock_sidecar.exists():
            names = ", ".join(s.stem.replace(".lock", "") for s in siblings[:5])
            print(
                f"[WARN] no prepare snapshot for this source ({lock_sidecar.name} missing) — "
                f"the gate rebuilds its lock from the given file. Prepared sources here: {names}. "
                f"If that list doesn't include this source, fix --source.",
                file=sys.stderr,
            )
    # Always ask guard for the full violation lists. The fix loop consumes
    # finish's violations to repair the file in one pass — it needs every
    # entry with its expected_official, not a top-5 sample. Guard's default
    # top-N is a token guard for humans; machine-to-machine, the full list
    # is cheaper than a re-run.
    guard_args.append("--verbose-terms")
    if args.lite:
        guard_args.append("--lite")

    if block_before_guard:
        data = {
            "command": "finish",
            "translated": str(translated_path),
            "source": str(source_path),
            "direction": direction,
            "blocked": True,
            "block_reason": block_before_guard,
            "lock_reused": False,
            "source_changed": source_changed,
            "violations": [],
            "violations_total": 0,
            "repair_tracking": None,
            "guard_exit_code": None,
            "guard_all_passed": None,
            "guard": None,
            "learn": None,
            "effect_check": None,
        }
        if args.json:
            json_output(data, errors=[block_before_guard], exit_code=1)
        print("=" * 60)
        print("TRANSLATE — FINISH (HARD GATE)")
        print("=" * 60)
        print(f"\nTranslated: {translated_path}")
        print(f"Source:     {source_path}")
        print(f"Direction:  {'EN->CN' if direction == 'encn' else 'CN->EN'}")
        print("")
        print(f"[BLOCKED] {block_before_guard}")
        sys.exit(1)
    _ok, parsed, raw = run_script_json("completeness_guard.py", [*guard_args, "--json"], GUARD_TIMEOUT)

    if not parsed or "data" not in parsed:
        data = {
            "command": "finish",
            "translated": str(translated_path),
            "source": str(source_path),
            "direction": direction,
            "blocked": True,
            "block_reason": f"completeness_guard did not return JSON: {raw}",
            "guard": None,
            "learn": None,
        }
        if args.json:
            json_output(data, errors=[data["block_reason"]], exit_code=1)
        print("=" * 60)
        print("TRANSLATE — FINISH (HARD GATE)")
        print("=" * 60)
        print(f"\n[ERROR] completeness_guard did not return usable output:\n{raw}")
        sys.exit(1)

    guard_data = parsed["data"]
    guard_exit_code = parsed.get("exit_code", 1)
    all_passed = bool(guard_data.get("all_passed", False))
    checks = guard_data.get("checks", []) or []

    # --- Plug the "silent pass" hole (the safety core of this design) ---
    # completeness_guard.py swallows build_lock_from_source exceptions (returns
    # lock_path=None, prints [WARN], keeps going). With no lock, the term_authority
    # check returns status="skipped" -> passed=True, so the guard reports all_passed=True
    # WITHOUT ever checking terminology. We refuse to trust that in EITHER
    # direction: the term_authority check MUST have actually run (status=="ran"),
    # or we BLOCK.
    block_reason: str | None = None
    if not all_passed:
        failed = [c for c in checks if not c.get("passed")]
        block_reason = "guard checks failed: " + "; ".join(
            c.get("message", c.get("name", "?")) for c in failed
        )
    else:
        # Fail-closed for BOTH directions: term_authority must have actually run
        # (status=="ran"). The CN->EN direction now enforces official English too
        # (it is no longer "not_applicable"), so a skipped/missing check in EITHER
        # direction means terminology was NOT verified — refuse to trust the
        # guard's PASS. Absence of the signal must block (not pass).
        ta_check = next((c for c in checks if c.get("name") == "term_authority"), None)
        if ta_check is None or ta_check.get("status") != "ran":
            status = ta_check.get("status") if ta_check else "missing"
            block_reason = (
                "context lock could not be built from source; term authority unverifiable "
                f"(status={status}). The guard reported PASS, but terminology "
                "was NOT actually checked. Treat as BLOCKED."
            )

    blocked = block_reason is not None

    # Agent-actionable details of every failed check, top-level, tagged with
    # the source check (see _aggregate_violations).
    violations = _aggregate_violations(checks)
    # Independent-problem total: per-check issue_count sums double-count the
    # same problem across overlapping checks (residue lives in terminology
    # AND phase_c), so the deduped aggregate is the honest number. The raw
    # per-check counts stay visible in guard.checks[].
    violations_total = len(violations)

    # --- Repair-loop regression tracking (strict-subset guard) ---
    # The repair loop is agent-driven: finish BLOCKS, the agent edits, re-runs.
    # A sloppy repair can fix some violations while introducing new ones, and a
    # per-run report alone cannot show that. Persist this run's violation
    # fingerprints next to the SOURCE; on the next BLOCKED run against the same
    # source, surface regressions (violations absent last round) and progress.
    # PASS clears the baseline. The acceptance rule is still fail-closed (any
    # violation blocks) — this adds regression VISIBILITY so the loop cannot
    # silently churn (llm-translation-poc's strict-subset idea). Keyed to the
    # SOURCE (sibling of pack/lock sidecars), not the translated file: the
    # baseline tracks "this article's repair history", so an agent saving round
    # 2 under a new filename still gets regression detection.
    gate_sidecar = source_path.with_name(source_path.stem + ".gate.json")
    current_keys = sorted(
        f"{v.get('check', '?')}|{v.get('term', '')}|{v.get('message', '')}"
        for v in violations
    )
    source_sha = hashlib.sha256(source_path.read_bytes()).hexdigest()
    # Comparability needs only the source hash + gate mode: the term lock is a
    # deterministic function of the source (rebuilt or reused alike), a
    # re-prepare after a source edit changes source_sha (invalidating the
    # baseline on its own), and a lite round after a full round legitimately
    # runs fewer checks — only same-mode rounds are comparable.
    gate_mode = "lite" if args.lite else "full"
    repair_tracking = None
    if blocked:
        prev = None
        if not args.fresh:
            try:
                prev = json.loads(gate_sidecar.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError, ValueError):
                prev = None
        if (prev and prev.get("source_sha256") == source_sha
                and prev.get("mode") == gate_mode
                and isinstance(prev.get("keys"), list)):
            old_keys = set(prev["keys"])
            new_keys = set(current_keys)
            # An `untranslated` entry names a leftover by its text. When the
            # previous round's list was truncated (it ended in the summary
            # entry), leftovers that were summed up then and are listed now are
            # not defects the edit introduced, so they do not count as
            # regressions — they are still BLOCKED. When everything was listed
            # last round, a leftover that is new this round IS a regression,
            # like any other new key: the edit introduced it.
            was_truncated = any(k.endswith(UNTRANSLATED_SUMMARY) for k in old_keys)
            regressed = sorted(
                k for k in new_keys - old_keys
                if not (was_truncated and "|untranslated: " in k))
            repair_tracking = {
                "previous_violations": len(old_keys),
                "current_violations": len(new_keys),
                "fixed_count": len(old_keys - new_keys),
                "regressed_count": len(regressed),
                "regressed": regressed[:10],
            }
        try:
            # Atomic write (repo convention): a half-written baseline must not
            # become a corrupted comparison source.
            fd, tmp = tempfile.mkstemp(dir=str(gate_sidecar.parent), suffix=".tmp")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(
                        {"source_sha256": source_sha, "mode": gate_mode, "keys": current_keys},
                        f, ensure_ascii=False,
                    )
                os.replace(tmp, gate_sidecar)
            except BaseException:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise
        except OSError:
            pass  # tracking is advisory; never fail the gate over it
    else:
        try:
            gate_sidecar.unlink(missing_ok=True)
        except OSError:
            pass  # tracking is advisory; never fail the gate over it

    # Learn only after a genuine PASS; never let it affect the gate.
    learn_result = None
    if not blocked and not getattr(args, "lite", False):
        # Lite mode skips learn: chat snippets pollute the pending buffer
        # (see the BC34 noise rejections) and learn is article-grade.
        learn_args = [str(source_path), "--auto"]
        if lock_reused:
            learn_args.extend(["--from-lock", str(lock_sidecar)])
        _lok, lparsed, _lraw = run_script_json(
            "learn.py", [*learn_args, "--json"], LEARN_TIMEOUT
        )
        if lparsed and "data" in lparsed:
            learn_result = lparsed["data"]

    # Official-effect verbatim check — INFORMATIONAL ONLY, never blocks: tells
    # the agent which locked cards' official ability text was not copied
    # verbatim (the pack asked for verbatim injection; a miss is a quality
    # signal, not a gate failure). Runs in both PASS and BLOCK paths; skipped
    # in lite mode (chat snippets rarely quote effects verbatim).
    effect_check = None
    if not args.lite:
        _eok, eparsed, _eraw = run_script_json(
            "effect_verifier.py", [str(source_path), str(translated_path), "--json"], EFFECT_TIMEOUT
        )
        if eparsed and isinstance(eparsed.get("data"), dict):
            ed = eparsed["data"]
            effect_check = {
                "checked": ed.get("checked", 0),
                "not_found_count": len(ed.get("not_found", []) or []),
                # effect_verifier checks EVERY card the source mentions — no cap
                # (the pack's OFFICIAL_EFFECTS_CAP only limits what the pack
                # injects, not this audit); emit in full — an agent auditing
                # effect fidelity wants the complete list.
                "not_found_terms": [i.get("english", "?") for i in ed.get("not_found", []) or []],
            }

    data = {
        "command": "finish",
        "translated": str(translated_path),
        "source": str(source_path),
        "direction": direction,
        "guard_exit_code": guard_exit_code,
        "guard_all_passed": all_passed,
        "lock_reused": lock_reused,
        "source_changed": source_changed,
        "guard": guard_data,
        "blocked": blocked,
        "block_reason": block_reason,
        "violations": violations,
        "violations_total": len(violations),
        "repair_tracking": repair_tracking,
        "learn": learn_result,
        "effect_check": effect_check,
    }

    exit_code = 1 if blocked else 0

    if args.json:
        json_output(data, exit_code=exit_code)

    # Human-readable
    print("=" * 60)
    print("TRANSLATE — FINISH (HARD GATE)")
    print("=" * 60)
    print(f"\nTranslated: {translated_path}")
    print(f"Source:     {source_path}")
    print(f"Direction:  {'EN->CN' if direction == 'encn' else 'CN->EN'}")
    print("")

    if not blocked:
        print("[PASS] Guard: all checks passed.")
        if lock_reused:
            print("       Lock: reused the prepare-time snapshot (pack/gate in sync).")
        if learn_result is not None:
            learned = learn_result.get("added_to_buffer", 0) if isinstance(learn_result, dict) else 0
            print(f"       Learn: recorded {learned} new term(s) to the auto buffer"
                  " (merge with: python3 scripts/learn.py --commit).")
        elif args.lite:
            print("       Learn: skipped (--lite: chat-length content).")
        # effect_check stays JSON-only: it counts cards the source mentions
        # whose ability text the translation does not quote, which is the
        # normal case, and the printed line read like something to fix.
        print("")
        print("[PASS] TRANSLATION READY — you may finalize.")
    else:
        if not all_passed:
            print("[BLOCKED] Guard checks failed:")
            for c in checks:
                if not c.get("passed"):
                    print(f"   - {c.get('message', c.get('name', '?'))}")
        else:
            # The hole: guard said PASS but we overridden to BLOCKED.
            print("[BLOCKED] Guard reported PASS, BUT term authority was not actually checked")
            print("          (context lock could not be built from source).")
        if violations or violations_total:
            # Every violation up to a cap: a truncated list sends the agent back
            # for `--json` before it can fix the rest, but a wholly untranslated
            # long text yields hundreds of "card not translated" lines that bury
            # the re-run command.
            shown = violations if len(violations) <= VIOLATIONS_PRINT_CAP else violations[:VIOLATIONS_PRINT_CAP]
            print("")
            if len(shown) < len(violations):
                print(f"Violations ({violations_total} total, showing {len(shown)}; "
                      "the rest in --json output):")
            else:
                print(f"Violations ({violations_total} total):")
            for v in shown:
                print(f"   - [{v.get('check', '?')}] {format_issue(v)}")
            if any("中文原文留在了英文译文里" in (v.get("message") or "") for v in violations):
                print("       (中→英：人名和 ID 用拼音或其惯用的拉丁 ID，不要保留中文)")
        if repair_tracking:
            if repair_tracking["regressed_count"]:
                print("")
                print(f"[REGRESS] 本轮引入了 {repair_tracking['regressed_count']} 个上轮没有的新违规 — "
                      "先修掉或回退这些改动（strict-subset: 修复不得弄坏别处）:")
                for r in repair_tracking["regressed"][:5]:
                    print(f"   + {r}")
            if repair_tracking["fixed_count"]:
                print("")
                print(f"[FIXED] 已解决上轮 {repair_tracking['fixed_count']}"
                      f"/{repair_tracking['previous_violations']} 个违规，继续。")
        print("")
        print("[BLOCKED] DO NOT FINALIZE. Fix the issue(s) above and re-run:")
        # The same gate again: without --lite the copied command would run the
        # full check set on chat content, learn included.
        print(f"  python3 {(SCRIPTS_DIR / 'translate.py').resolve()} finish {translated_path} "
              f"--source {source_path.resolve()} --direction {direction}"
              + (" --lite" if args.lite else ""))

    sys.exit(exit_code)


def cmd_run(args: argparse.Namespace) -> None:
    """One-shot orchestration around the two deterministic stages.

    Shells out to prepare/finish as sibling processes (same pattern as
    finish -> guard): each stage keeps its own output and exit semantics
    untouched, so run is pure glue.

    - Without --translated: run prepare, then print the exact finish command
      with paths pre-resolved — the copy-paste answer to hand-assembled
      paths (the #1 friction dsh reported).
    - With --translated: prepare + finish back to back — re-gating an
      existing translation (e.g. after a source edit) in one command.
    """
    source_path = Path(args.source)
    self_py = (SCRIPTS_DIR / "translate.py").resolve()

    prep_cmd = [sys.executable, str(self_py), "prepare", str(source_path),
                "--direction", args.direction]
    if args.lite:
        prep_cmd.append("--lite")

    print("=" * 60)
    print("TRANSLATE — RUN (stage 1/2: prepare)")
    print("=" * 60)
    # Not captured (console passthrough) — pin PYTHONIOENCODING so a child
    # whose output is redirected to a file/pipe still emits UTF-8 instead of
    # the locale encoding (GBK on zh-CN Windows would UnicodeEncodeError on
    # Chinese output). Same contract run_utf8 enforces on captured calls.
    prep_rc = subprocess.run(
        prep_cmd, env={**os.environ, "PYTHONIOENCODING": "utf-8"}).returncode
    if prep_rc != 0:
        print("\n[RUN] prepare failed — fix the reported problem and re-run.")
        sys.exit(prep_rc)

    direction = args.direction

    translated_path = Path(args.translated) if args.translated else None
    if translated_path is None:
        print()
        print("=" * 60)
        print("TRANSLATE — RUN (stage 2 is YOURS: translate)")
        print("=" * 60)
        print("")
        print("[RUN] Pack ready. Read the pack, translate the full source, save it,")
        print("then run EXACTLY this command (paths pre-resolved):")
        print("")
        lite_flag = " --lite" if args.lite else ""
        print(f"  python3 {self_py} finish <translated> --source {source_path.resolve()} --direction {direction}{lite_flag}")
        print("")
        print("With the translation already saved, the whole gate in one command:")
        print(f"  python3 {self_py} run {source_path.resolve()} --translated <translated> --direction {direction}{lite_flag}")
        sys.exit(0)

    if not translated_path.exists():
        print(f"\n[RUN] translated file not found: {translated_path}")
        sys.exit(1)

    print()
    print("=" * 60)
    print("TRANSLATE — RUN (stage 2/2: finish gate)")
    print("=" * 60)
    fin_cmd = [
        sys.executable, str(self_py), "finish", str(translated_path),
        "--source", str(source_path.resolve()), "--direction", direction,
    ]
    if args.allow_source_changed:
        fin_cmd.append("--allow-source-changed")
    if args.lite:
        fin_cmd.append("--lite")
    sys.exit(subprocess.run(
        fin_cmd, env={**os.environ, "PYTHONIOENCODING": "utf-8"}).returncode)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="translate.py — deterministic two-stage translation pipeline (prepare / finish)"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    prep = subparsers.add_parser("prepare", help="Run pre-processing and build a translation pack")
    prep.add_argument("source", help="Source file to translate")
    prep.add_argument(
        "--direction", choices=DIRECTIONS, required=True,
        help="Translation direction (EN->CN or CN->EN): drives the pack's style/checklist and how the source's terms are locked",
    )
    prep.add_argument("--lite", action="store_true",
                      help="Chat-length pack: drops the article-grade sections finish --lite does "
                           "not gate on (balance direction, markdown format, official effect text, "
                           "Phase C checklist) and filters the style table. Term lock content is "
                           "identical. Pairs with finish --lite.")
    prep.add_argument("--json", action="store_true", help="Output structured JSON")

    fin = subparsers.add_parser("finish", help="Run the hard gate (guard + learn) on a translation")
    fin.add_argument("translated", help="Translated file to verify")
    fin.add_argument(
        "--source", required=True,
        help="Original source file (REQUIRED — needed to build the term lock for the gate)",
    )
    fin.add_argument("--direction", choices=DIRECTIONS, required=True,
                     help="Translation direction (EN->CN or CN->EN): the language the gate verifies — the direction prepare was run with")
    fin.add_argument("--json", action="store_true", help="Output structured JSON")
    fin.add_argument("--allow-source-changed", action="store_true",
                     help="Gate against a freshly rebuilt lock even when the source changed "
                          "after prepare (default: BLOCK until prepare is re-run)")
    fin.add_argument("--fresh", action="store_true",
                     help="Ignore the previous round's violation baseline for repair-regression "
                          "tracking (use after a full rewrite rather than a spot fix)")
    fin.add_argument("--lite", action="store_true",
                     help="Lite mode (chat-length content): skips the Phase C style/format rules "
                          "(incl. bare-N费 provision wording, passive voice, Chinese numerals, brackets), "
                          "learn, and the effect audit — term locks/residue/term-authority still gate")

    runp = subparsers.add_parser(
        "run",
        help="prepare, then (with --translated) finish in one shot; without it, print the exact finish command",
    )
    runp.add_argument("source", help="Source file to translate")
    runp.add_argument("--translated", help="Existing translation file: gate it right after prepare")
    runp.add_argument(
        "--direction", choices=DIRECTIONS, required=True,
        help="Translation direction (EN->CN or CN->EN): drives the pack's style/checklist and how the source's terms are locked",
    )
    runp.add_argument("--allow-source-changed", action="store_true",
                     help="Forwarded to finish when --translated is given")
    runp.add_argument("--lite", action="store_true",
                      help="Forwarded to prepare AND finish (chat-length pack + chat-length gate)")

    args = parser.parse_args()
    if args.command == "prepare":
        cmd_prepare(args)
    elif args.command == "finish":
        cmd_finish(args)
    elif args.command == "run":
        cmd_run(args)


if __name__ == "__main__":
    main()
