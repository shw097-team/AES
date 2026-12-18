"""Natural-language Research Brief construction (C01 foundation)."""

from __future__ import annotations

import re
import math
from datetime import date, datetime, timedelta

from .core import (BUDGET_KEYS, BUDGET_UNITS, CliError, DEFAULT_LIMITS,
                   SCHEMA_VERSION, utc_now)


COMPLEX_MARKERS = (
    "深入", "比較", "評估", "反證", "多來源", "架構", "選型", "RCA",
    "根因", "實驗", "分工", "文獻", "版本差異", "系統性", "交叉", "取捨",
    "challenge", "compare", "architecture", "root cause", "experiment",
)

RESEARCH_MODES = ("quick", "standard", "exhaustive")


def _deliverable_manifest(mode: str) -> dict:
    common_sections = ["summary", "findings", "evidence", "limitations"]
    if mode == "quick":
        return {
            "research_mode": "quick",
            "required_files": ["answer.md"],
            "required_sections": ["answer", "source_locator", "limitations"],
            "evidence_ledger": False,
            "source_manifest": False,
            "coverage_matrix": False,
            "reverse_audit": False,
            "native_subagents": "not_required",
            "cost_policy": "lean: direct manifest search; avoid full index unless needed",
        }
    if mode == "standard":
        return {
            "research_mode": "standard",
            "required_files": ["research-report.md", "source-manifest.json"],
            "required_sections": common_sections,
            "evidence_ledger": False,
            "source_manifest": True,
            "coverage_matrix": False,
            "reverse_audit": False,
            "native_subagents": "when_needed",
            "cost_policy": "balanced: summary-first retrieval; bounded findings",
        }
    return {
        "research_mode": "exhaustive",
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
        "native_subagents": "required_for_multi_source_lanes",
        "cost_policy": "evidence_complete: explicit soft token/wall cap and checkpoints",
    }


def _select_mode(question: str, markers: list[str], requested: str | None) -> str:
    if requested is not None:
        if requested not in RESEARCH_MODES:
            raise CliError(
                "BAD_RESEARCH_MODE",
                f"research_mode 必須是 {'/'.join(RESEARCH_MODES)}", 2)
        return requested
    # Default to exhaustive so even a simple research prompt can produce the
    # auditable bundle; callers may explicitly choose quick or standard.
    return "exhaustive"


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


def parse_brief(question: str, scope=None, now: datetime | None = None,
                research_mode: str | None = None) -> dict:
    question = (question or "").strip()
    today = (now or datetime.now()).date()
    lang = "zh-Hant" if re.search(r"[\u3400-\u9fff]", question) else "en"
    # Validate budget on the raw scope even when scope is unresolved.
    if isinstance(scope, dict):
        _budget_categories(scope)
    scope_out = _normalize_scope(scope)
    markers = [m for m in COMPLEX_MARKERS if m.lower() in question.lower()]
    multi_lane = len(question) >= 45 or len(markers) >= 2
    depth = "multi_lane" if multi_lane else "single_line"
    mode = _select_mode(question, markers, research_mode)
    manifest = _deliverable_manifest(mode)
    completion = [
        "findings cite readable original locators",
        "material claims include independent support or remain unverified",
        "coverage records HIT/NO_MATCH/unavailable/skipped honestly",
        "limits, alternatives and contrary evidence are preserved",
    ]
    if manifest["source_manifest"]:
        completion.append("source manifest records paths, hashes, dates and roles")
    if manifest["reverse_audit"]:
        completion.extend([
            "exhaustive mode emits evidence ledger, coverage matrix and reverse audit",
            "all required deliverable files are materialized with matching manifest hashes",
        ])
    budget_categories = _budget_categories(scope_out)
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
        "deliverable_manifest": manifest,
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
        # Compatibility semantic outputs; concrete filenames live only in
        # deliverable_manifest.required_files.
        "output": ["report", "evidence", "counterevidence", "limitations"],
        "completion_criteria": completion,
    }
