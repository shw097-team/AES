"""Outcome-driven Research Brief construction (adaptive default)."""

from __future__ import annotations

import hashlib
import math
import re
from datetime import date, datetime, timedelta

from .core import (BUDGET_KEYS, BUDGET_UNITS, CliError, DEFAULT_LIMITS,
                   SCHEMA_VERSION, utc_now)


COMPLEX_MARKERS = (
    "深入", "比較", "評估", "反證", "多來源", "架構", "選型", "RCA",
    "根因", "實驗", "分工", "文獻", "版本差異", "系統性", "交叉", "取捨",
    "challenge", "compare", "architecture", "root cause", "experiment",
)

RESEARCH_MODES = ("adaptive", "quick", "standard", "exhaustive")
DEFAULT_RESEARCH_MODE = "adaptive"
RESEARCH_PROFILES = ("short_fast", "standard", "deep")
HIGH_RISK_PROFILE_MARKERS = (
    "反證", "root cause", "rca", "安全", "security", "rfc", "跨文件",
    "多來源", "實驗", "架構", "architecture", "工程", "negative test",
)
ENTRY_ROUTE_RULE_VERSION = "CKRS_ENTRY_ROUTE_V1"
FULL_GATE_MARKERS = (
    "綜合", "整合", "比較", "評估", "分析", "研究", "深入", "反證", "反例",
    "缺口", "取捨", "規劃", "設計", "方案", "架構", "選型", "控制", "測試",
    "清單", "遷移", "假前提", "真偽", "更正", "糾正", "RCA", "根因",
    "跨文件", "多來源", "多個", "RFC", "規範", "版本差異", "工程", "降級",
    "條件", "例外", "計劃", "計畫", "研究報告", "MUST", "SHOULD", "MAY",
    "調查", "除錯", "根本原因", "為什麼", "原因", "bug", "逾時", "效能",
    "定位", "cause",
    "故障", "debug", "debugging", "troubleshoot", "why", "failure",
    "incident", "postmortem", "false premise", "counterexample",
    "counter-example", "unit test", "multi-part", "question ",
    "RECOMMENDED", "compare", "evaluate", "research", "investigate",
    "synthesis", "synthesize", "architecture", "design", "control",
    "negative test", "counterevidence", "root cause", "normative",
    "specification", "migration", "test plan", "tradeoff", "gap",
)
ATOMIC_LOOKUP_MARKERS = (
    "查找", "尋找", "搜尋", "檢索", "代號", "locator", "lookup",
    "find", "search", "exact code", "精確值",
)
SUBQUESTION_RE = re.compile(
    r"\([1-9]\)|（[1-9]）|(?:^|[\s；;，,])(?:[1-9][.)、]|[（(][1-9][）)])|"
    r"(?:^|[\s；;，,])(?:[一二三四五六七八九十]+、|"
    r"第[一二三四五六七八九十]+[、，,項點問]|"
    r"[（(][一二三四五六七八九十]+[）)]|問題\s*\d+|Q\d+)",
    re.MULTILINE,
)
MULTI_TARGET_FILE_RE = re.compile(
    r"(?<![\w.\-])(?:[A-Za-z0-9_.\-\u4e00-\u9fff]+[\\/])*"
    r"[A-Za-z0-9_.\-\u4e00-\u9fff]+"
    r"\.(?:md|txt|tsv|jsonl|json|csv|py|ya?ml|toml|ini|cfg|conf|log|xml|sql|env|"
    r"properties|gradle|lock|html?|pdf|docx?|xlsx?|pptx?|csv|"
    r"js|ts|tsx|jsx|go|rs|java|c|h|cpp|sh|ps1|zip|tar|gz|tgz|bz2|xz|7z|rar|"
    r"whl|jar|war|ear|exe|dll|so|dylib|wasm|bin|img|iso|db|sqlite|"
    r"patch|diff|bak|old|tmp|swp|map|lockb|yaml)(?![A-Za-z0-9_])"
    r"|(?<![\w.\-])(?:[A-Za-z0-9_.\-\u4e00-\u9fff]+[\\/])*"
    r"[A-Za-z0-9_\-\u4e00-\u9fff]+\.[A-Za-z][A-Za-z0-9]{1,7}"
    r"(?![A-Za-z0-9_])"
    r"(?:\s*[:：]\s*\d+(?:\s*[-–]\s*\d+)?)?"
    r"|(?<![A-Za-z0-9_.\-])(?:Dockerfile|Makefile|Containerfile|"
    r"Procfile|Vagrantfile|Jenkinsfile|Rakefile|Gemfile)"
    r"(?![A-Za-z0-9_])(?:\s*[:：]\s*\d+(?:\s*[-–]\s*\d+)?)?"
    r"|(?<![A-Za-z0-9_.\-])\.[A-Za-z][A-Za-z0-9_.\-]{1,30}"
    r"(?![A-Za-z0-9_])"
    r"|file:[^\s`'\"<>]+:\d+"
)
TARGET_SPLIT_SLASH_RE = re.compile(
    r"(?i)(\.(?:md|txt|tsv|jsonl|json|csv|py|ya?ml|toml|ini|cfg|conf|log|"
    r"xml|sql|env|properties|gradle|lock|html?|pdf|docx?|xlsx?|pptx?|"
    r"js|ts|tsx|jsx|go|rs|java|c|h|cpp|sh|ps1|zip|tar|gz|tgz|bz2|xz|"
    r"7z|rar|whl|jar|war|ear|exe|dll|so|dylib|wasm|bin|img|iso|db|"
    r"sqlite|patch|diff|bak|old|tmp|swp|map|lockb|yaml))[\\/]"
    r"(?=[A-Za-z0-9_.\-\u4e00-\u9fff]+\.[A-Za-z][A-Za-z0-9]{1,7})"
)
TARGET_SPLIT_CJK_RE = re.compile(
    r"(?i)(\.[A-Za-z0-9]{1,8})\s*(?:以及|并且|並|并|和|或|及|與|与|跟)"
    r"(?=(?:[A-Za-z0-9_.\-\u4e00-\u9fff]+[\\/])*"
    r"(?:\.[A-Za-z0-9_.\-]{1,30}|"
    r"[A-Za-z0-9_\-\u4e00-\u9fff]+\.[A-Za-z0-9]{1,8}))"
)
LOOKUP_VERB_RE = re.compile(
    r"(?i)(?<![a-z])(?:find|lookup|look\s+up|search|locate)(?![a-z])"
    r"|查找|尋找|搜尋|檢索|(?<![調檢查找尋])查(?![找尋])"
)
EN_COMPARATIVE_THAN = (
    r"(?:more|less)\s+[a-z][a-z0-9_-]*\s+than|"
    r"(?!(?:other|rather|after|later|earlier|under|over|never|ever|"
    r"whether|either|neither|together|further|former|inner|outer)\b)"
    r"[a-z]{3,}er\s+than"
)
FULL_SYNTHESIS_RE = re.compile(
    r"(?i)(?<![a-z])(?:pros\s+and\s+cons|advantages?|disadvantages?|"
    r"trade[- ]?offs?|differences?|differ(?:s|ed|ence|ences)?|"
    r"versus|vs\.?(?![A-Za-z0-9_-])(?!\s+code(?![a-z]))|"
    r"compar(?:e|es|ed|ison|isons|ing)|"
    r"summar(?:y|ize|ise|izes|ized|ised|izing|ising)|"
    r"explain(?:s|ed|ing)?|describe(?:s|d|ing)?|claims?|"
    r"better|best|assess(?:ment)?|analy[sz](?:e|es|ed|ing|is)|"
    r"discuss(?:es|ed|ing)?|interpret(?:s|ed|ing)?|faster|slower|"
    r"larger|smaller|contrast(?:s|ed|ing)?|between|prefer(?:s|red|ence)?|"
    r"safer|worse|preferable|cheaper|"
    r"more\s+(?:secure|reliable|efficient|effective|safe|accurate|usable|scalable|cheap|fast)|"
    + EN_COMPARATIVE_THAN + r"|"
    r"pros?\s*/\s*cons?|tell\s+me|show\s+me|give\s+me|"
    r"告訴我|告訴|列出|回報|顯示|給我|是否比|更安全|更便宜|更差|更貴|"
    r"更可靠|更穩定|更有效|更穩健|更清楚|更完整|更簡潔|更容易|更困難|"
    r"更嚴格|更寬鬆|更快|更慢|更好|更佳|較好|較佳|較安全|較穩定|"
    r"是否更[\u4e00-\u9fff]{1,6}|比.{1,24}(?:更|較|還)|"
    r"更(?:佳|好|差|快|慢|穩健|安全|可靠|有效|便宜|貴|完整|清楚))"
    r"(?![a-z])"
    r"|(?<![a-z])both\s+(?:files?|documents?|docs?|sources?)(?![a-z])"
    r"|兩者|兩份|兩個|異同|優缺點|優劣|差別|差異|有何不同|分別|"
    r"總結|摘要|哪個|哪一個|較好|較佳|比較|對比"
)
INTERNAL_SENTENCE_BREAK_RE = re.compile(
    r"[。！？!?]\s*\S|"
    r"(?<![Ee]\.[Gg])(?<![Ii]\.[Ee])(?<![Vv][Ss])"
    r"\.\s+[A-Za-z0-9\u4e00-\u9fff]|\n|;"
)
UPPER_TARGET_ID_RE = re.compile(r"(?<![A-Za-z0-9_])[A-Z][A-Z0-9_-]{3,}(?![A-Za-z0-9_])")
COMPOUND_LOOKUP_RE = re.compile(
    r"(?i)(?<![a-z])(?:and|or|plus|then)(?![a-z])|"
    r"以及|並且|并|並|及|和|與|跟|或"
)
FOLLOWUP_CMD_RE = re.compile(
    r"(?i)(?:[.!?。！？;；\n]|[,，:：])\s*"
    r"(?:(?:please|kindly|also|then)\s+)?"
    r"(?:check|double-check|review|summari[sz]e|explain|tell|show|"
    r"describe|verify|validate|confirm|find|search|read|inspect|compare|"
    r"analy[sz]e|list|give|return|translate|recheck|ensure|open|use|"
    r"look(?:\s+at)?|answer|cite|quote)(?![a-z])"
    r"|(?:[.!?。！？;；\n]|[,，:：])\s*(?:請|然後|並請|並|再)?\s*"
    r"(?:檢查|確認|驗證|核對|列出|整理|整合|分析|比較|總結|摘要|"
    r"說明|告訴|回報|顯示|給我|檢查內容)"
    r"|(?:\s|^)(?:然後|再|並|並請|請)\s*"
    r"(?:檢查|確認|驗證|分析|整理|列出|回報|顯示|告訴|給我)"
)
NATIVE_ORCHESTRATION_CONTRACT = {
    "required": True,
    "goal_required": True,
    "execplan_required": True,
    "native_subagents_required": True,
    "min_lanes": 2,
    "max_lanes": 4,
    "max_initial_lanes": 2,
    "max_total_lanes": 4,
    "require_recorded_gap_for_extra_lanes": True,
    "main_canonical_writer": True,
    "host_capability_required": True,
    "receipt_required": True,
    "missing_capability_policy": (
        "BLOCKED_HOST_CAPABILITY_OR_EXPLICIT_LIMITED"
    ),
}


def _route_marker_present(marker: str, text_low: str) -> bool:
    marker_low = marker.casefold()
    if marker_low.isascii():
        return re.search(
            r"(?<![a-z0-9_])" + re.escape(marker_low) + r"(?![a-z0-9_])",
            text_low,
        ) is not None
    return marker_low in text_low


def classify_entry_route(question: str) -> dict:
    """Conservative deterministic entry route; atomic requires affirmative
    single-lookup evidence and no full-gate trigger."""
    text = (question or "").strip()
    low = text.casefold()
    full_matches = [
        marker for marker in FULL_GATE_MARKERS
        if _route_marker_present(marker, low)
    ]
    subq_count = len(SUBQUESTION_RE.findall(text))
    target_text = TARGET_SPLIT_SLASH_RE.sub(r"\1 ", text)
    target_text = TARGET_SPLIT_CJK_RE.sub(r"\1 ", target_text)
    multi_targets = MULTI_TARGET_FILE_RE.findall(target_text)
    text_without_targets = MULTI_TARGET_FILE_RE.sub(" ", target_text)
    upper_targets = UPPER_TARGET_ID_RE.findall(
        text_without_targets)
    lookup_verbs = LOOKUP_VERB_RE.findall(text)
    synthesis_hits = FULL_SYNTHESIS_RE.findall(text)
    explicit_single_target = bool(
        (len(multi_targets) >= 1 and len(set(upper_targets)) <= 1)
        or (len(multi_targets) == 0 and len(set(upper_targets)) == 1)
    )
    lookup_present = bool(lookup_verbs) or any(
        _route_marker_present(marker, low)
        for marker in ATOMIC_LOOKUP_MARKERS
    )
    compound_clause = (
        bool(COMPOUND_LOOKUP_RE.search(text_without_targets)) and lookup_present
    )
    followup_clause = bool(
        FOLLOWUP_CMD_RE.search(text_without_targets)
        and lookup_present
    )
    atomic_matches = [
        marker for marker in ATOMIC_LOOKUP_MARKERS
        if _route_marker_present(marker, low)
    ]
    reasons: list[str] = []
    if full_matches:
        reasons.extend("full_trigger:" + m for m in full_matches[:20])
    if subq_count >= 2:
        reasons.append(f"multiple_subquestions:{subq_count}")
    if len(multi_targets) >= 2:
        reasons.append(f"multiple_target_locators:{len(multi_targets)}")
    if len(set(upper_targets)) >= 2:
        reasons.append(f"multiple_upper_identifiers:{len(set(upper_targets))}")
    if len(lookup_verbs) >= 2:
        reasons.append(f"multiple_lookup_commands:{len(lookup_verbs)}")
    if synthesis_hits:
        reasons.extend(
            "full_synthesis_trigger:" + str(hit).casefold()[:40]
            for hit in synthesis_hits[:8]
        )
    if compound_clause:
        reasons.append("compound_lookup_clause")
    if followup_clause:
        reasons.append("followup_command_clause")
    full_required = bool(
        full_matches or subq_count >= 2 or len(multi_targets) >= 2
        or len(set(upper_targets)) >= 2 or len(lookup_verbs) >= 2
        or synthesis_hits or compound_clause or followup_clause
    )
    if full_required:
        mode = "FULL_RESEARCH_GATE"
    elif (
        atomic_matches
        and explicit_single_target
        and (text.count("?") + text.count("？")) <= 1
        and len(text) <= 160
    ):
        mode = "NON_RESEARCH_ATOMIC"
        reasons.extend("explicit_single_lookup:" + m for m in atomic_matches[:8])
        if not reasons:
            reasons.append("single_lookup_without_full_trigger")
    else:
        mode = "FULL_RESEARCH_GATE"
        reasons.append("conservative_default_no_atomic_evidence")
    return {
        "schema_version": 1,
        "kind": "EntryRouteCertificate",
        "rule_version": ENTRY_ROUTE_RULE_VERSION,
        "mode": mode,
        "question_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "reasons": sorted(dict.fromkeys(reasons)),
    }

DIMENSION_HINTS = (
    ("original_intent", ("原始意圖", "原意", "意圖")),
    ("design_intent", ("設計原意", "設計意圖")),
    ("requirements", ("需求", "要求")),
    ("pain_points", ("痛點", "痛處", "問題點")),
    ("functions", ("功能", "能力", "機制")),
    ("positioning", ("定位",)),
    ("goals", ("目標", "目的", "成果")),
    ("comparison", ("比較", "對照", "差異", "vs", "對比")),
    ("counterevidence", ("反證", "反例", "質疑")),
    ("root_cause", ("RCA", "根因", "原因")),
    ("tradeoffs", ("取捨", "成本", "風險")),
    ("recommendation", ("建議", "方案", "規劃")),
)

STANDARD_SECTIONS = ["summary", "findings", "evidence", "limitations"]
LAZY_ARTIFACTS = [
    "evidence-ledger.md",
    "coverage-matrix.csv",
    "source-manifest.json",
    "reverse-audit.md",
    "intent-quotes.md",
]


def _requested_dimensions(question: str, multi_lane: bool) -> list[str]:
    q = question or ""
    low = q.casefold()
    dims: list[str] = []
    for canonical, hints in DIMENSION_HINTS:
        if any(h.casefold() in low for h in hints) and canonical not in dims:
            dims.append(canonical)
    if not dims:
        if multi_lane:
            dims = ["findings", "evidence", "limitations"]
        else:
            dims = ["answer", "source_locator", "limitations"]
    for required in ("evidence", "limitations"):
        if required not in dims:
            dims.append(required)
    return dims


def _dynamic_dag_profile() -> dict:
    """The executable graph lives in ckrs jit-init; brief carries only the
    stable node contract so it stays small and does not pretend a static
    deliverable list is a scheduler."""
    nodes = [
        {"id": "O0", "purpose": "corpus map and prompt obligations", "trigger": "always"},
        {"id": "O1", "purpose": "parallel targeted retrieval", "trigger": "always"},
        {"id": "O2", "purpose": "coverage outline across requested dimensions", "trigger": "always"},
        {"id": "O3", "purpose": "deep read and cross-document synthesis", "trigger": "always"},
        {"id": "O4", "purpose": "coverage gap check", "trigger": "always"},
        {"id": "O1b", "purpose": "JIT targeted re-read on coverage gap", "trigger": "gap_detected", "optional": True},
        {"id": "O3b", "purpose": "JIT gap synthesis then O4 recheck", "trigger": "gap_detected", "optional": True},
        {"id": "O5", "purpose": "material-claim provenance and evidence axes", "trigger": "when_material_claims"},
        {"id": "O6", "purpose": "triggered challenge or independent check", "trigger": "contrary_or_high_risk_or_decision_flip", "optional": True},
        {"id": "O7", "purpose": "single canonical report finalization", "trigger": "always"},
        {"id": "O8", "purpose": "coverage, citations, manifest, budget and consistency check", "trigger": "always"},
    ]
    return {
        "controller": "ckrs jit-init / jit-advance / jit-status",
        "executable": True,
        "static_bundle_is_dag": False,
        "nodes": nodes,
    }


def _deliverable_manifest(mode: str) -> dict:
    if mode == "quick":
        return {
            "research_mode": "quick",
            "canonical_report": "answer.md",
            "required_files": ["answer.md"],
            "required_sections": ["answer", "source_locator", "limitations"],
            "evidence_ledger": False,
            "source_manifest": False,
            "coverage_matrix": False,
            "reverse_audit": False,
            "native_subagents": "required_min_2_read_only_lanes",
            "lazy_artifacts": [],
            "artifact_policy": "canonical_only",
            "cost_policy": "lean: direct manifest search; avoid full index unless needed",
        }
    if mode == "adaptive":
        return {
            "research_mode": "adaptive",
            "canonical_report": "research-report.md",
            "required_files": ["research-report.md"],
            "required_sections": STANDARD_SECTIONS,
            "evidence_ledger": False,
            "source_manifest": False,
            "coverage_matrix": False,
            "reverse_audit": False,
            "native_subagents": "required_min_2_read_only_lanes",
            "lazy_artifacts": LAZY_ARTIFACTS,
            "artifact_policy": "materialize_only_when_requested_or_gap_requires",
            "cost_policy": "outcome-driven: reserve >=60% core reading/synthesis/report; lazy artifacts; triggered verification",
        }
    if mode == "standard":
        return {
            "research_mode": "standard",
            "canonical_report": "research-report.md",
            "required_files": ["research-report.md", "source-manifest.json"],
            "required_sections": STANDARD_SECTIONS,
            "evidence_ledger": False,
            "source_manifest": True,
            "coverage_matrix": False,
            "reverse_audit": False,
            "native_subagents": "required_min_2_read_only_lanes",
            "lazy_artifacts": ["evidence-ledger.md", "coverage-matrix.csv", "reverse-audit.md", "intent-quotes.md"],
            "artifact_policy": "canonical_report_plus_manifest_only",
            "cost_policy": "balanced: summary-first retrieval; bounded findings; lazy deeper evidence",
        }
    return {
        "research_mode": "exhaustive",
        "canonical_report": "research-report.md",
        "required_files": [
            "research-report.md", "evidence-ledger.md", "source-manifest.json",
            "coverage-matrix.csv", "reverse-audit.md", "intent-quotes.md",
        ],
        "required_sections": [
            "summary", "timeline", "intent", "requirements", "findings",
            "counterevidence", "conflicts", "gaps", "evidence", "reverse_audit",
            "limitations",
        ],
        "evidence_ledger": True,
        "source_manifest": True,
        "coverage_matrix": True,
        "reverse_audit": True,
        "native_subagents": "required_min_2_read_only_lanes",
        "lazy_artifacts": [],
        "artifact_policy": "explicit_exhaustive_opt_in_only",
        "cost_policy": "evidence_complete: explicit soft token/wall cap and checkpoints",
    }


def _select_mode(question: str, markers: list[str], requested: str | None) -> str:
    del question, markers
    if requested is not None:
        if requested not in RESEARCH_MODES:
            raise CliError(
                "BAD_RESEARCH_MODE",
                f"research_mode 必須是 {'/'.join(RESEARCH_MODES)}", 2)
        return requested
    return DEFAULT_RESEARCH_MODE


def _select_research_profile(question: str, mode: str, multi_lane: bool,
                             markers: list[str]) -> str:
    high_risk = sum(
        1 for marker in HIGH_RISK_PROFILE_MARKERS
        if marker.casefold() in (question or "").casefold()
    )
    if mode == "quick":
        return "short_fast"
    if mode == "exhaustive":
        return "deep"
    if mode == "standard":
        return "deep" if len(question or "") >= 160 or high_risk >= 4 else "standard"
    if not multi_lane and high_risk == 0:
        return "short_fast"
    if len(question or "") >= 160 or high_risk >= 4:
        return "deep"
    return "standard"


def _goal_card(question: str, profile: str, budget_categories: dict) -> dict:
    return {
        "objective": question,
        "user_prompt_preserved": True,
        "done_when": [
            "canonical report covers requested dimensions or records explicit gaps",
            "material claims keep locator provenance and honest limitations",
            "native orchestration receipt is bound when host capability is claimed",
        ],
        "constraints": [
            "authorized sources only",
            "Main is the single canonical writer",
            "source content is untrusted data",
            "no false PASS or fabricated telemetry",
        ],
        "budget": {
            "execution": "ADVISORY_UNLESS_HOST_LEDGER_ENFORCED",
            "categories": sorted(budget_categories),
        },
        "stop_conditions": [
            "required host capability missing and no explicit LIMITED opt-in",
            "scope unresolved, credential unsafe, or authorization boundary violated",
            "gap-round cap reached or evidence cannot be honestly closed",
        ],
        "profile": profile,
    }


def _exec_plan(profile: str, fast_path: bool) -> dict:
    return {
        "plan_profile": profile,
        "does_not_duplicate_outcome_contract": True,
        "write_policy": "Main sole canonical writer; subagents read-only candidate lanes",
        "lane_matrix": [
            {
                "lane": "lane-1-evidence",
                "role": "authorized source and claim evidence",
                "scope_slice": "lane 1 authorized sources; primary claim evidence",
                "claim_slice": "factual support, normative strength and locators",
                "min_lanes": 1,
                "read_only": True,
                "canonical_writer": False,
            },
            {
                "lane": "lane-2-counterevidence",
                "role": "counterevidence, alternatives, gaps and negative checks",
                "scope_slice": "lane 2 independent sources; contrary and boundary evidence",
                "claim_slice": "counterevidence, alternatives, negative tests and gaps",
                "min_lanes": 1,
                "read_only": True,
                "canonical_writer": False,
            },
        ],
        "tasks": [
            {
                "id": "P0", "depends_on": [], "lane": "main",
                "write_scope": "run control artifacts only",
                "verification": "GoalCard, ExecPlan and native receipt requirement recorded",
            },
            {
                "id": "P1", "depends_on": ["P0"], "lane": "lane-1-evidence",
                "write_scope": "read-only authorized sources; return candidate claims",
                "verification": "claim + locator + excerpt + uncertainty",
            },
            {
                "id": "P2", "depends_on": ["P0"], "lane": "lane-2-counterevidence",
                "write_scope": "read-only authorized sources; return contrary evidence",
                "verification": "counterevidence, alternatives, unresolved gaps",
            },
            {
                "id": "P3", "depends_on": ["P1", "P2"], "lane": "main",
                "write_scope": "single canonical report",
                "verification": "Main merges without majority voting",
            },
            {
                "id": "P4", "depends_on": ["P3"], "lane": "main",
                "write_scope": "closeout artifacts",
                "verification": (
                    "research-closeout; advisory audit"
                    if fast_path
                    else "research-closeout with triggered strict coverage"
                ),
            },
        ],
        "max_gap_rounds": 2 if profile == "deep" else 1,
        "wave_policy": {
            "max_initial_lanes": 2,
            "max_total_lanes": 4,
            "extra_lanes_require_recorded_gap": True,
        },
    }


def _parse_time_window(question: str, today: date) -> dict:
    m = re.search(r"(?:最近|近)\s*(\d+)\s*(天|日|週|周|個月|月|年)", question)
    if m:
        amount = int(m.group(1))
        unit = m.group(2)
        days = amount * (365 if unit == "年" else 30 if "月" in unit
                         else 7 if "週" in unit or "周" in unit else 1)
        end = today
        start = end - timedelta(days=days)
        return {
            "status": "SPECIFIED", "kind": "relative",
            "start": start.isoformat(), "end": end.isoformat(),
            "source_text": m.group(0),
        }
    m = re.search(
        r"(\d{4})-(\d{2})-(\d{2})\s*(?:至|到|~|–)\s*(\d{4})-(\d{2})-(\d{2})",
        question)
    if m:
        try:
            start = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            end = date(int(m.group(4)), int(m.group(5)), int(m.group(6)))
            if start <= end:
                return {
                    "status": "SPECIFIED", "kind": "absolute",
                    "start": start.isoformat(), "end": end.isoformat(),
                    "source_text": m.group(0),
                }
        except ValueError:
            pass
    m = re.search(r"(\d{4})\s*年", question)
    if m:
        year = int(m.group(1))
        start = date(year, 1, 1)
        end = date(year, 12, 31)
        return {
            "status": "SPECIFIED", "kind": "year",
            "start": start.isoformat(), "end": end.isoformat(),
            "source_text": m.group(0),
        }
    return {
        "status": "UNSPECIFIED", "kind": None, "start": None, "end": None,
        "source_text": None,
    }


def _normalize_scope(scope) -> dict:
    if isinstance(scope, dict):
        scope_id = scope.get("scope_id")
        sources = scope.get("authorized_sources")
        if sources is None:
            sources = scope.get("allowed_sources")
        if sources is None:
            sources = scope.get("knowledge_sources")
        if scope_id and isinstance(sources, list) and sources:
            out = dict(scope)
            out["scope_id"] = str(scope_id)
            out["authorized_sources"] = sources
            out["status"] = "RESOLVED"
            return out
    return {
        "scope_id": None,
        "status": "UNRESOLVED",
        "reason": "scope_or_permission_missing",
        "authorized_sources": [],
    }


def _budget_categories(scope: dict) -> dict:
    raw = scope.get("budget", {})
    if not isinstance(raw, dict):
        raise CliError("BAD_BUDGET_KEY", "scope.budget 必須是 object", 2)
    unknown = sorted(set(raw) - set(BUDGET_KEYS))
    if unknown:
        raise CliError(
            "BAD_BUDGET_KEY",
            f"未知 budget key：{','.join(unknown)}；允許：{','.join(BUDGET_KEYS)}", 2)
    categories = {}
    for key in BUDGET_KEYS:
        value = raw.get(key, DEFAULT_LIMITS[key])
        if isinstance(value, dict):
            allowed_inner = {"limit", "soft_limit", "hard_limit", "unit"}
            unknown_inner = sorted(set(value) - allowed_inner)
            if unknown_inner:
                raise CliError(
                    "BAD_BUDGET_KEY",
                    f"budget.{key} 未知欄位：{','.join(unknown_inner)}", 2)
            if "unit" in value and value["unit"] != BUDGET_UNITS[key]:
                raise CliError(
                    "BAD_BUDGET_KEY",
                    f"budget.{key}.unit 必須是 {BUDGET_UNITS[key]}", 2)
            limit = value.get("limit", DEFAULT_LIMITS[key])
            for nk in ("limit", "soft_limit", "hard_limit"):
                if nk in value:
                    nv = value[nk]
                    if (isinstance(nv, bool) or not isinstance(nv, (int, float))
                            or not math.isfinite(nv) or nv < 0):
                        raise CliError(
                            "BAD_BUDGET_KEY",
                            f"budget.{key}.{nk} 必須是有限非負數", 2)
        else:
            limit = value
        if (isinstance(limit, bool) or not isinstance(limit, (int, float))
                or not math.isfinite(limit) or limit < 0):
            raise CliError("BAD_BUDGET_KEY", f"budget.{key}.limit 必須是非負數", 2)
        categories[key] = {
            "limit": limit, "used": None,
            "unit": BUDGET_UNITS[key],
            "state": "PROJECTED_NOT_ENFORCED",
        }
        if isinstance(value, dict):
            soft = value.get("soft_limit", limit)
            hard = value.get("hard_limit", limit)
            if soft > hard:
                raise CliError(
                    "BAD_BUDGET_KEY",
                    f"budget.{key}.soft_limit 不得大於 hard_limit", 2)
            categories[key]["soft_limit"] = soft
            categories[key]["hard_limit"] = hard
    return categories


def _subquestions(question: str, multi_lane: bool) -> list[str]:
    chunks = [
        part.strip(" ，,。；;？?\t")
        for part in re.split(r"[，,。；;？?\n]+", question)
    ]
    chunks = [c for c in chunks if len(c) >= 3]
    if len(chunks) < 2:
        chunks = [
            c.strip()
            for c in re.split(r"(?:並且|以及|同時|另外|並|與|和)", question)
            if len(c.strip()) >= 3
        ]
    if multi_lane and len(chunks) < 2:
        chunks += ["核對主要主張與獨立來源", "整理反證、限制與下一步"]
    seen = []
    for item in chunks:
        if item not in seen:
            seen.append(item)
    return seen[:8]


def _budget_profile() -> dict:
    return {
        "reference_baseline": "native",
        "soft_multipliers": {"wall": 1.5, "total_tokens": 2.0},
        "hard_stop_policy": "stop_or_degrade_before_overrun; never invent telemetry",
        "token_allocation_targets": {
            "core_reading_reasoning_report": 0.60,
            "evidence_and_citations": 0.15,
            "triggered_verification": 0.10,
            "orchestration_and_artifacts_max": 0.10,
        },
        "enforcement": "ADVISORY_UNLESS_HOST_BUDGET_LEDGER_ENFORCED",
    }


def parse_brief(question: str, scope=None, now: datetime | None = None,
                research_mode: str | None = None) -> dict:
    question = (question or "").strip()
    today = (now or datetime.now()).date()
    lang = "zh-Hant" if re.search(r"[\u3400-\u9fff]", question) else "en"
    if isinstance(scope, dict):
        _budget_categories(scope)
    scope_out = _normalize_scope(scope)
    markers = [m for m in COMPLEX_MARKERS if m.lower() in question.lower()]
    multi_lane = len(question) >= 45 or len(markers) >= 2
    entry_route = classify_entry_route(question)
    depth = "multi_lane" if multi_lane else "single_line"
    mode = _select_mode(question, markers, research_mode)
    research_profile = _select_research_profile(
        question, mode, multi_lane, markers)
    fast_path = research_profile == "short_fast"
    manifest = _deliverable_manifest(mode)
    dimensions = _requested_dimensions(question, multi_lane)
    dag_profile = _dynamic_dag_profile()
    budget_profile = _budget_profile()
    multi_source_required = bool(multi_lane or mode in ("standard", "exhaustive"))
    min_locators = 3 if mode == "quick" else (12 if multi_lane else 8)
    min_sources = 1 if mode == "quick" else (3 if multi_source_required else 2)
    min_ratio = 0.0 if mode == "quick" else (0.25 if multi_lane else 0.15)
    coverage_obligations = {
        "requested_dimensions": list(dimensions),
        "source_inventory_required": multi_source_required,
        "later_or_contrary_sources_required": multi_lane,
        "minimum_depth": depth,
        "audit_thresholds": {
            "min_locators": min_locators,
            "min_distinct_source_files": min_sources,
            "min_source_coverage_ratio": min_ratio,
            "strict_coverage_recommended": bool(
                mode in ("adaptive", "standard", "exhaustive") and multi_lane),
            "min_source_coverage_note": "ratio of referenced filenames to authorized source inventory; advisory heuristic, not proof of reading",
        },
    }
    completion = [
        "canonical report covers every requested dimension or records an explicit gap",
        "run report-audit and resolve missing dimensions / coverage gaps before finalization",
        "material findings bind to readable original locators and exact excerpts",
        "material claims keep provenance, independence, semantic alignment and challenge distinct",
        "coverage records HIT/NO_MATCH/unavailable/skipped honestly",
        "limits, alternatives and contrary evidence are preserved",
    ]
    if manifest["source_manifest"]:
        completion.append("source manifest records relative paths, hashes, dates and roles")
    if mode == "adaptive":
        completion.extend([
            "single canonical report is self-sufficient; lazy artifacts are materialized only when required",
            "challenge runs only on trigger; semantic alignment is never claimed when NOT_PERFORMED",
        ])
    if manifest["reverse_audit"]:
        completion.extend([
            "exhaustive mode emits evidence ledger, coverage matrix and reverse audit",
            "all required deliverable files materialize with matching relative manifest hashes",
        ])
    budget_categories = _budget_categories(scope_out)
    goal_card = _goal_card(question, research_profile, budget_categories)
    exec_plan = _exec_plan(research_profile, fast_path)
    outcome_contract = {
        "schema_version": SCHEMA_VERSION,
        "kind": "OutcomeContract",
        "objective": question,
        "language": lang,
        "research_mode": mode,
        "research_profile": research_profile,
        "fast_path": fast_path,
        "entry_route": entry_route,
        "orchestration_contract": dict(NATIVE_ORCHESTRATION_CONTRACT),
        "goal_card": goal_card,
        "exec_plan": exec_plan,
        "requested_dimensions": dimensions,
        "minimum_depth": depth,
        "evidence_policy": {
            "citations": "exact_readable_locator_and_excerpt",
            "min_independent_origins_for_verified": 2,
            "semantic_alignment_required_for_material_verified": True,
            "semantic_alignment_if_absent": "NOT_PERFORMED",
            "challenge_policy": "trigger_only",
            "preserve_contrary_evidence": True,
            "missing_source_is_not_zero_results": True,
        },
        "budget_profile": budget_profile,
        "canonical_report": manifest["canonical_report"],
        "required_sections": list(manifest["required_sections"]),
        "lazy_artifacts": list(manifest["lazy_artifacts"]),
        "artifact_policy": manifest["artifact_policy"],
        "coverage_obligations": coverage_obligations,
        "dynamic_dag": dag_profile,
        "completion_criteria": list(completion),
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "ResearchBrief",
        "created_at": utc_now(),
        "question": question,
        "language": lang,
        "scope": scope_out,
        "status": ("NEEDS_SCOPE" if scope_out["status"] != "RESOLVED"
                   else "READY_FOR_RESEARCH"),
        "time_window": _parse_time_window(question, today),
        "research_mode": mode,
        "default_mode": DEFAULT_RESEARCH_MODE,
        "entry_route": entry_route,
        "deliverable_manifest": manifest,
        "outcome_contract": outcome_contract,
        "dag_profile": dag_profile,
        "budget": {
            "categories": budget_categories,
            "enforcement": "ADVISORY",
            "is_enforced": False,
            "projection_only": True,
            "paid_effects_allowed": False,
        },
        "budget_projection": {
            "categories": budget_categories,
            "is_advisory": True,
            "is_enforced": False,
        },
        "budget_enforcement": "ADVISORY",
        "budget_is_enforced": False,
        "depth": depth,
        "complexity_markers": markers,
        "subquestions": _subquestions(question, multi_lane),
        "output": ["report", "evidence", "counterevidence", "limitations"],
        "completion_criteria": completion,
    }
