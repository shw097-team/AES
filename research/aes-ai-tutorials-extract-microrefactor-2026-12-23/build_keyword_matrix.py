#!/usr/bin/env python3
"""Mechanical keyword-frequency matrix across AI教程_1208 volumes (read-only)."""
from __future__ import annotations

import csv
import json
from pathlib import Path

RUN = Path(__file__).resolve().parent
TUT = RUN.parents[1] / "source" / "AI教程_1208"
TERMS = [
    "OpenSpec", "Superpowers", "Spec Kit", "Spec-Kit", "SDD", "PRD", "AGENTS.md",
    "CLAUDE.md", "Skills", "MCP", "Subagent", "Worktree", "Reviewer", "Review",
    "Verify", "TDD", "Eval", "Ontology", "本体", "RAG", "GraphRAG", "LLM Wiki",
    "Wiki", "知识图谱", "向量", "MinerU", "文档解析", "LangChain", "LangGraph",
    "OpenClaw", "多智能体", "Multi-Agent", "Harness", "上下文", "Token",
]
rows = []
for path in sorted(TUT.glob("AI教程_1208_vol-*.md")):
    text = path.read_text(encoding="utf-8").lower()
    vol = path.stem.split("_")[-1]
    rec = {"volume": vol}
    for term in TERMS:
        rec[term] = text.count(term.lower())
    rows.append(rec)
with (RUN / "tutorial-keyword-counts.csv").open("w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["volume"] + TERMS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
totals = {t: sum(r[t] for r in rows) for t in TERMS}
(RUN / "tutorial-keyword-totals.json").write_text(
    json.dumps({
        "schema_version": 1, "kind": "AiTutorial1208KeywordTotals",
        "method": "case-insensitive substring count across each volume (mechanical, overlapping/context not adjudicated)",
        "terms": totals,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
)
print(json.dumps(totals, ensure_ascii=False))
