#!/usr/bin/env python3
"""Build full-corpus mechanical inventory and triage for AI教程_1208 (242 sources)."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

RUN = Path(__file__).resolve().parent
WS = RUN.parents[1]
TUT = WS / "source" / "AI教程_1208"

index_re = re.compile(r'^- \[SRC-(\d+)\] "(.*)" — (\d+) UTF8 bytes$')


def classify(title: str, folder: str) -> tuple[str, str, str, str]:
    """Return family, target AES domains, candidate disposition, rationale."""
    t = title + " " + folder
    if title.startswith("【3】AI知識庫/"):
        family = "knowledge_rag_ontology"
        domains = ["CKRS_AIKD_RAG", "EVIDENCE_SOURCE_GROUNDING", "JIT_RETRIEVAL"]
        if any(k in t for k in ["GraphRAG", "LangChain", "LlamaIndex", "MinerU", "MCP", "向量", "数据库", "框架", "Qdrant", "Milvus"]):
            disposition = "DEFER_TOOL_EVAL"
            rationale = "可作 CKRS/AIKD 檢索與文件解析工具候選，但須 SBB/TRC、license/probe/consumer 與回滾才可導入"
        else:
            disposition = "CANDIDATE_METHOD"
            rationale = "可抽取為 raw→結構→語義→JIT 檢索、原文溯源與審核候選方法；不得直接升格為 AIKD 效能或語義保證"
    elif title.startswith("【4】AGENT开发/"):
        family = "agent_orchestration_tooling"
        domains = ["AGENT_TOOLING_SBB", "JIT_SKILLS_RECIPE", "COMMANDER_PLAN_LANES"]
        disposition = "DEFER_TOOL_EVAL"
        rationale = "可作 SBB 工具/協議與 JIT 食譜候選；不得因教程熱度而另建第二 runtime/scheduler 或取代 AES 唯一控制面"
    elif title.startswith("【1】FDE/") and any(k in t for k in ["Ontology", "本体", "RAG", "知识图谱", "知识库", "GraphRAG", "Wiki"]):
        family = "knowledge_rag_ontology"
        domains = ["CKRS_AIKD_RAG", "EVIDENCE_SOURCE_GROUNDING", "FDE_RCA_EXECUTE_ASSURE_DELIVER"]
        disposition = "CANDIDATE_METHOD"
        rationale = "FDE 情境的本體/知識/檢索候選方法；可回饋 CKRS/AIKD 與需求交付，但非正式實作或效益證明"
    elif title.startswith("【1】FDE/"):
        family = "fde_workflow_delivery"
        domains = ["FDE_RCA_EXECUTE_ASSURE_DELIVER", "COMMANDER_PLAN_LANES", "COMPILER_OIRP_SBB"]
        disposition = "CANDIDATE_METHOD"
        rationale = "可抽取為 FDE 需求/流程/交付/驗收候選方法；教程敘述非正式 REQ/Owner CR"
    elif title.startswith("【2】开发方法/"):
        family = "sdd_fde_review_workflow"
        domains = ["COMMANDER_PLAN_LANES", "COMPILER_OIRP_SBB", "FDE_ASSURE_DELIVER"]
        if any(k in t for k in ["OpenSpec", "Spec Kit", "speckit", "SDD", "规格", "规范", "Spec"]):
            domains.append("COMPILER_SPEC_PROVENANCE")
        if any(k in t for k in ["Superpowers", "Verify", "验收", "审查", "TDD", "测试"]):
            domains.append("REVIEW_ASSURANCE")
        if any(k in t for k in ["REA", "Codex", "AGENTS.md", "CLAUDE.md"]):
            domains.append("JIT_CONTEXT_SKILLS")
        disposition = "CANDIDATE_METHOD"
        rationale = "可抽取為 SDD/FDE/PLAN/review/assure 候選程序；需對照既有 AMBP/OpenSpec 去重、以本地 raw 驗證"
    else:
        family = "general_context"
        domains = ["CONTEXT_SUPPORT"]
        disposition = "SUPPORT_CONTEXT"
        rationale = "背景/教學內容，只作 SUPPORT；不作 AES 規範或施工授權"
    return family, "|".join(dict.fromkeys(domains)), disposition, rationale


vol_files = sorted(TUT.glob("AI教程_1208_vol-*.md"))
rows: list[dict] = []
vol_summary: list[dict] = []
all_ids: list[str] = []

for path in vol_files:
    data = path.read_bytes()
    text = data.decode("utf-8-sig")
    lines = text.splitlines()
    vol = path.stem.split("_")[-1]  # vol-01
    index_rows = []
    for i, line in enumerate(lines, 1):
        m = index_re.match(line)
        if m:
            index_rows.append((f"SRC-{m.group(1)}", m.group(2), int(m.group(3))))

    # locate every source section by "- Source ID: SRC-xxxxx"
    sections: dict[str, list[dict]] = defaultdict(list)
    for i, line in enumerate(lines, 1):
        m = re.match(r"^- Source ID: (SRC-\d+)\s*$", line)
        if not m:
            continue
        sid = m.group(1)
        start = None
        for j in range(i - 1, max(0, i - 30), -1):
            if lines[j - 1].startswith("# "):
                start = j
                break
        end = len(lines)
        for j in range(i + 1, len(lines) + 1):
            if lines[j - 1].startswith("# "):
                end = j - 1
                break
        meta = {}
        for k in range(i - 1, min(end, i + 20)):
            mm = re.match(r"^- ([^:]+): (.*)$", lines[k])
            if mm:
                meta[mm.group(1).strip()] = mm.group(2).strip()
        sections[sid].append(
            {
                "heading_line": start or i,
                "start_line": i,
                "end_line": end,
                "meta": meta,
            }
        )

    vol_family_counts: Counter = Counter()
    for sid, title, declared_bytes in index_rows:
        secs = sections.get(sid, [])
        first = secs[0] if secs else {}
        meta = first.get("meta", {})
        folder = meta.get("Source Folder", "")
        source_file = meta.get("Source File", "")
        family, domains, disposition, rationale = classify(title, folder)
        vol_family_counts[family] += 1
        all_ids.append(sid)
        rows.append(
            {
                "volume": vol,
                "source_id": sid,
                "heading_line": first.get("heading_line", ""),
                "section_start_line": first.get("start_line", ""),
                "section_end_line": first.get("end_line", ""),
                "sections_count": len(secs),
                "title": title,
                "folder": folder,
                "source_file": source_file,
                "declared_utf8_bytes": declared_bytes,
                "topic_family": family,
                "aes_domains": domains,
                "disposition": disposition,
                "rationale": rationale,
            }
        )
    vol_summary.append(
        {
            "volume": vol,
            "file": path.name,
            "bytes": len(data),
            "lines": len(lines),
            "sha256": hashlib.sha256(data).hexdigest(),
            "source_count": len(index_rows),
            "source_id_first": index_rows[0][0] if index_rows else None,
            "source_id_last": index_rows[-1][0] if index_rows else None,
            "source_sections_found": sum(len(v) for v in sections.values()),
            "unique_source_ids_in_sections": len(sections),
            "families": dict(vol_family_counts),
            "headings_h1": sum(1 for l in lines if l.startswith("# ")),
        }
    )

cols = [
    "volume", "source_id", "heading_line", "section_start_line", "section_end_line",
    "sections_count", "title", "folder", "source_file", "declared_utf8_bytes",
    "topic_family", "aes_domains", "disposition", "rationale",
]
with (RUN / "tutorial-inventory.csv").open("w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)

inv = {
    "schema_version": 1,
    "kind": "AiTutorial1208FullCorpusInventory",
    "created_at": "2026-12-23T00:00:00+00:00",
    "source_root": "source/AI教程_1208",
    "volume_count": len(vol_summary),
    "source_count": len(rows),
    "unique_source_id_count": len(set(all_ids)),
    "total_volume_bytes": sum(v["bytes"] for v in vol_summary),
    "total_volume_lines": sum(v["lines"] for v in vol_summary),
    "declared_source_bytes_sum": sum(r["declared_utf8_bytes"] for r in rows),
    "family_counts": dict(Counter(r["topic_family"] for r in rows)),
    "disposition_counts": dict(Counter(r["disposition"] for r in rows)),
    "domains_counts": dict(Counter(d for r in rows for d in r["aes_domains"].split("|"))),
    "volumes": vol_summary,
    "source_inventory_ref": "tutorial-inventory.csv",
    "note": "Mechanical full-corpus index; classification is heuristic, not semantic verification. Tutorials remain SUPPORT/CANDIDATE input only, never Owner authority.",
}
(RUN / "tutorial-inventory.json").write_text(
    json.dumps(inv, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
)
print(json.dumps({
    "volumes": len(vol_summary),
    "sources": len(rows),
    "unique_ids": len(set(all_ids)),
    "bytes": inv["total_volume_bytes"],
    "lines": inv["total_volume_lines"],
    "families": inv["family_counts"],
    "dispositions": inv["disposition_counts"],
}, ensure_ascii=False))
