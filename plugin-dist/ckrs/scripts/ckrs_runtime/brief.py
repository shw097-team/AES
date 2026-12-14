"""Natural-language Research Brief construction (C01 foundation)."""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from .core import BUDGET_KEYS, BUDGET_UNITS, DEFAULT_LIMITS, SCHEMA_VERSION, utc_now


COMPLEX_MARKERS = (
    "深入", "比較", "評估", "反證", "多來源", "架構", "選型", "RCA",
    "根因", "實驗", "分工", "文獻", "版本差異", "系統性", "交叉", "取捨",
    "challenge", "compare", "architecture", "root cause", "experiment",
)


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
    raw = scope.get("budget") if isinstance(scope.get("budget"), dict) else {}
    categories = {}
    for key in BUDGET_KEYS:
        value = raw.get(key, DEFAULT_LIMITS[key])
        if isinstance(value, dict):
            limit = value.get("limit", DEFAULT_LIMITS[key])
        else:
            limit = value
        categories[key] = {
            "limit": limit, "used": 0, "unit": BUDGET_UNITS[key],
            "state": "EXHAUSTED" if limit <= 0 else "AVAILABLE",
        }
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


def parse_brief(question: str, scope=None, now: datetime | None = None) -> dict:
    question = (question or "").strip()
    today = (now or datetime.now()).date()
    lang = "zh-Hant" if re.search(r"[\u3400-\u9fff]", question) else "en"
    scope_out = _normalize_scope(scope)
    markers = [m for m in COMPLEX_MARKERS if m.lower() in question.lower()]
    multi_lane = len(question) >= 45 or len(markers) >= 2
    depth = "multi_lane" if multi_lane else "single_line"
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
        "budget": {
            "categories": _budget_categories(scope_out),
            "paid_effects_allowed": False,
        },
        "depth": depth,
        "complexity_markers": markers,
        "subquestions": _subquestions(question, multi_lane),
        "output": [
            "report", "evidence", "counterevidence", "limitations",
        ],
        "completion_criteria": [
            "findings cite readable original locators",
            "material claims include independent support or remain unverified",
            "coverage records HIT/NO_MATCH/unavailable/skipped honestly",
            "limits, alternatives and contrary evidence are preserved",
        ],
    }
