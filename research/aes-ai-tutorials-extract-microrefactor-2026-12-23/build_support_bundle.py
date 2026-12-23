#!/usr/bin/env python3
"""Build deterministic support artifacts for AI教程_1208 extraction R0."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

RUN = Path(__file__).resolve().parent
CREATED_AT = "2026-12-23T11:00:00+00:00"


def rj(name):
    return json.loads((RUN / name).read_text(encoding="utf-8"))


def wj(name, obj):
    (RUN / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def wcsv(name, rows, cols):
    with (RUN / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


inv = rj("tutorial-inventory.json")
srcinv = rj("source-inventory.json")
audit = rj("report-audit.json")
extractions = list(csv.DictReader((RUN / "tutorial-extractions.csv").open(encoding="utf-8")))

packages = [
    {"id": "EXT-01", "name": "Full-corpus mechanical inventory", "status": "DONE_LOCAL", "output": "tutorial-inventory.csv; tutorial-inventory.json; tutorial-keyword-counts.csv", "scope": "10 volumes / 242 SRC records / 137106 lines"},
    {"id": "EXT-02", "name": "SDD / FDE / Commander / PLAN / Reviewer extraction", "status": "PARTIAL", "output": "tutorial-extractions.csv rows TX-01..20, TX-24..30, TX-34..45", "scope": "vol-01..06"},
    {"id": "EXT-03", "name": "CKRS / AIKD / RAG / GraphRAG / LLM Wiki / Ontology extraction", "status": "PARTIAL", "output": "tutorial-extractions.csv rows TX-03, TX-21..45", "scope": "vol-01,05..08"},
    {"id": "EXT-04", "name": "Agent / JIT / tooling / security extraction", "status": "PARTIAL", "output": "tutorial-extractions.csv rows TX-47..58", "scope": "vol-08..10"},
    {"id": "EXT-05", "name": "AES invariant mapping and counterevidence", "status": "PARTIAL", "output": "research-report.md Comparison/Counterevidence/Conflicts; current-state-gap-matrix.csv", "scope": "all volumes + blueprints + five prior R0"},
    {"id": "EXT-06", "name": "External 2026-11-01+ cross-check", "status": "SUPPORT_ONLY", "output": "external-research.md", "scope": "web search + attachment-cited papers"},
    {"id": "EXT-07", "name": "Evidence/audit/challenge/manifest", "status": "DONE_LOCAL", "output": "report-audit.json; evidence/evidence-result.json; challenges/o6/challenge-result.json; delivery-manifest.json", "scope": "R0 research bundle"},
    {"id": "EXT-08", "name": "Full 242 semantic disposition / official source verification / AES consumer gates", "status": "NOT_RUN", "output": "future R0-16 work package", "scope": "requires official primary sources + two origins + exact semantics + consumer"},
]

gates = [
    {"id": "EG-01", "purpose": "10 volumes and 242 SRC mechanical coverage", "status": "DONE_LOCAL"},
    {"id": "EG-02", "purpose": "keyword/family routing matrix", "status": "DONE_LOCAL"},
    {"id": "EG-03", "purpose": ">=50 curated candidates with locators/dispositions", "status": "DONE_LOCAL", "note": "58 rows"},
    {"id": "EG-04", "purpose": "external search after 2026-11-01 and counterevidence", "status": "SUPPORT_ONLY"},
    {"id": "EG-05", "purpose": "strict report audit 11 dimensions / 10 volume coverage", "status": "PASS_LOCAL", "note": f"{audit['locator_count']} locators / coverage {audit['source_inventory']['source_coverage_ratio']}"},
    {"id": "EG-06", "purpose": "evidence axes + triggered challenge", "status": "LIMITED", "note": "2 claims INSUFFICIENT same-origin; challenge RESISTED"},
    {"id": "EG-07", "purpose": "242-by-242 semantic ADOPT/REJECT/NA plus official primary source verification", "status": "NOT_RUN"},
    {"id": "EG-08", "purpose": "AES runtime implementation / SBB-TRC / ABAR / v1 release", "status": "NOT_RUN"},
]

dag = {
    "schema_version": 1,
    "kind": "AiTutorial1208ExtractionR0DAG",
    "created_at": CREATED_AT,
    "subject": srcinv["baseline_commit"],
    "plan_version": "AES-R0-AI-TUTORIAL-1208-EXTRACT-RESEARCH-2026.12.23",
    "claim_ceiling": "PLAN_ONLY",
    "status": "LIMITED",
    "construction_authorized": False,
    "host_authenticity_verified": False,
    "corpus": {
        "root": "source/AI教程_1208",
        "volume_count": inv["volume_count"],
        "source_record_count": inv["source_count"],
        "unique_source_id_count": inv["unique_source_id_count"],
        "total_volume_bytes": inv["total_volume_bytes"],
        "total_volume_lines": inv["total_volume_lines"],
        "declared_source_bytes_sum": inv["declared_source_bytes_sum"],
        "family_counts": inv["family_counts"],
        "mechanical_disposition_counts": inv["disposition_counts"],
        "volumes": inv["volumes"],
        "warning": "242 SRC records are not 242 independent origins; duplicate/re-recorded courses exist.",
    },
    "curated_extraction_count": len(extractions),
    "curated_disposition_counts": dict((k, sum(1 for x in extractions if x["disposition"] == k)) for k in sorted({x["disposition"] for x in extractions})),
    "packages": packages,
    "gates": gates,
    "core_gaps": [
        "TUTORIAL_ORIGINAL_ARTIFACTS_ABSENT",
        "QUANTITATIVE_AND_INDEPENDENT_EVIDENCE_ABSENT",
        "SEMANTIC_LINE_BY_LINE_COVERAGE_NOT_PERFORMED",
        "AES_CONSUMER_IMPLEMENTATION_GATES_OPEN",
    ],
    "audit_summary": {
        "ok": audit["ok"],
        "locator_count": audit["locator_count"],
        "distinct_locator_count": audit["distinct_locator_count"],
        "source_coverage_ratio": audit["source_inventory"]["source_coverage_ratio"],
        "valid_explicit_file_locators": audit["explicit_file_locators"]["valid"],
    },
    "release_blocked": True,
}
wj("core-extraction-dag.json", dag)

done_local = [
    ("EXT-ENV-01", "AES/CKRS/PA baseline versions, doctor with ckrs-root, loop status, manifest verify", "aes-version.json; aes-doctor-ckrs.json; aes-loop-status.json; aes-manifest-verify.json; paases-head.txt"),
    ("EXT-CORPUS-01", "10-volume, 242-SRC full mechanical inventory with line ranges/hashes", "tutorial-inventory.csv; tutorial-inventory.json"),
    ("EXT-CORPUS-02", "Keyword counts and family/disposition matrix", "tutorial-keyword-counts.csv; tutorial-keyword-totals.json"),
    ("EXT-LANE-01", "5 native read-only subagents in two waves (max 3 active)", "native-plan/native-plan.json; native-plan/lane-1.md..lane-5.md"),
    ("EXT-SEARCH-01", "CKRS exact search ledgers OpenSpec 1813 hits / LLM Wiki 635 hits", "searches/openspec/query-ledger.json; searches/llmwiki/query-ledger.json"),
    ("EXT-WEB-01", "2026-11-01+ web search and attachment-cited external comparison", "external-research.md"),
    ("EXT-CURATE-01", "58 curated extraction rows with locators/source IDs/disposition/risks", "tutorial-extractions.csv"),
    ("EXT-CANON-01", "canonical report and strict report audit", "research-report.md; report-audit.json"),
    ("EXT-EVID-01", "evidence-verify 2 claims / 9 records / 1 origin / 2 INSUFFICIENT", "evidence-case.json; evidence/evidence-result.json"),
    ("EXT-CHAL-01", "challenge query ADMITTED_FOR_AMBP, 4 candidates, RESISTED", "challenge-case.json; challenges/o6/challenge-result.json"),
    ("EXT-GAP-01", "four gaps recorded in gap closure and inventory", "gap-closure.md"),
    ("EXT-PLAN-01", "PLAN/TASKS/DAG/matrices/ledger/reverse audit/manifest", "PLAN.md; TASKS.md; core-extraction-dag.json; coverage-matrix.csv; current-state-gap-matrix.csv; evidence-ledger.md; reverse-audit.md; delivery-manifest.json"),
]
done_tasks = [{"id": i, "action": a, "status": "DONE_LOCAL", "evidence": e} for i, a, e in done_local]

followups = [
    ("TUT-CR-01", "Acquire official course artifacts: slides, skill bundles, repo/commit, commands/version", "TUTORIAL_ORIGINAL_ARTIFACTS_ABSENT", "OPEN"),
    ("TUT-CR-02", "Verify tutorial tool/command names against official OpenSpec/Spec Kit/Superpowers docs", "ASR drift", "OPEN"),
    ("TUT-CR-03", "Deduplicate 242 source records by content hash / near-duplicate analysis", "232 records != independent origins", "OPEN"),
    ("TUT-CR-04", "Two independent primary origins + semantic alignment for every adoption claim", "CKRS evidence policy", "OPEN"),
    ("TUT-CR-05", "Obtain reproducible benchmark/telemetry; no 3x/95%/70% claims as gate", "CEE NOT_MEASURED", "OPEN"),
    ("TUT-CR-06", "Perform 242-by-242 semantic ADOPT/REJECT/NA disposition (R0-16)", "SEMANTIC_LINE_BY_LINE_COVERAGE_NOT_PERFORMED", "OPEN"),
    ("TUT-CR-07", "Version/probe/license/rollback/consumer for any tool into SBB/TRC", "tooling DEFER", "OPEN"),
    ("TUT-CR-08", "Design schema/negative fixtures for Plan/Reviewer/CKRS/FDE/JIT candidates", "AES_CONSUMER_IMPLEMENTATION_GATES_OPEN", "OPEN"),
    ("TUT-CR-09", "Resolve prior P0: RRR/ABAR, RoundGuard terminal, invalidation, host raw, CKRS/PA version, dirty compiler", "prior command-plan-lanes R0", "BLOCKED_OWNER_DECISION"),
]
followup_tasks = [{"id": i, "action": a, "gap_or_constraint": g, "status": s} for i, a, g, s in followups]
future_blocked = [
    {"id": "EXT-BUILD-01", "action": "Owner CR + formal SBB decision + TRC before any tool install", "status": "BLOCKED_NOT_AUTHORIZED"},
    {"id": "EXT-BUILD-02", "action": "Implement candidate schema/tests only through approved AMBP/ABAR/Grant", "status": "BLOCKED_NOT_AUTHORIZED"},
    {"id": "EXT-BUILD-03", "action": "Run isolated prototype benchmarks with matched Native/r12/candidate telemetry", "status": "BLOCKED_NOT_AUTHORIZED"},
    {"id": "EXT-BUILD-04", "action": "Fresh FSOC/Oracle/FSAR and v1 release readback", "status": "BLOCKED_NOT_AUTHORIZED"},
]
tasks = {
    "schema_version": 1,
    "kind": "AiTutorial1208ExtractionR0Tasks",
    "created_at": CREATED_AT,
    "research_status": "LIMITED",
    "claim_ceiling": "PLAN_ONLY",
    "construction_authorized": False,
    "host_authenticity_verified": False,
    "done_local": done_tasks,
    "packages": packages,
    "open_followups": followup_tasks,
    "future_blocked": future_blocked,
    "summary": {
        "done_local_count": len(done_tasks), "package_count": len(packages),
        "open_followup_count": len(followup_tasks), "future_blocked_count": len(future_blocked),
        "tutorial_volumes": 10, "source_records": 242, "curated_extractions": len(extractions),
    },
}
wj("tasks.json", tasks)
goal_plan_tasks = {
    "schema_version": 1,
    "kind": "GoalPlanTasks",
    "created_at": CREATED_AT,
    "goal": {
        "objective": "依 AES v1.0.0 微重構規劃，完成 AI教程_1208 全冊（10 卷/242 SRC）可用內容抽取、反證/限制、動態 DAG、PLAN/TASKS 與證據，並推送 GitHub REPO。",
        "status": "LIMITED", "claim_ceiling": "PLAN_ONLY", "construction_authorized": False,
        "host_authenticity_verified": False, "canonical_report": "research-report.md",
    },
    "plan": dag, "tasks": tasks,
}
wj("goal-plan-tasks.json", goal_plan_tasks)

gaps = [
    ("G01", "原始課程檔案", "僅有 ASR 逐字稿；無原始影片/PPT/skill bundle/repo commit；LastWriteTime多2026-12-07", "tutorial-inventory.json; subagent reports", "取得官方原課件與素材、版本/日期、author/license", "P0", "MISSING"),
    ("G02", "ASR 命令/工具名", "ASR 詞誤：SPECKET/open stack/long graph/MANU；命令/旗標無法直接採用", "lane-1..5; tutorial text", "對官方 repo/docs 名稱/ABI 逐項核實", "P1", "OPEN"),
    ("G03", "來源重複", "vol01-03 85 records 約65唯一正文；vol04-06跨卷近重複；242 records不是242 origins", "tutorial-inventory.csv; lane-1/lane-2", "content hash/near-dup cluster；保留 unique claim count", "P1", "PARTIAL"),
    ("G04", "量化與benchmark", "3× token/50% precision/100% recall/+30%/95%場景/70% skill漏洞/LlamaIndex最強均無原始數據/分母/baseline", "vol03:1795-1848; vol07:9340-9465; vol08:2085-2250; vol10:4387-4406", "matched CEE with same host/model/task/budget/heldout; 缺測null", "P0", "NOT_MEASURED"),
    ("G05", "獨立來源", "教程全為secondary ASR；重錄/同作者轉載不可算雙源；外部web搜尋也無U1全文", "tutorial-inventory.json; external-research.md", "取得兩個獨立primary origin＋語義對齊＋challenge", "P0", "INSUFFICIENT"),
    ("G06", "逐句語義覆蓋", "10/10卷/242記錄已機械映射與關鍵詞掃描；僅高訊號段定向深讀，非137106行逐句語義", "tutorial-inventory.csv; lane coverage statements", "R0-16 242-by-242 ADOPT/REJECT/NA disposition", "P0", "PARTIAL"),
    ("G07", "R0-16 完整矩陣", "R0-16要求全242語義採用矩陣、社群/官方雙源、反證；本輪只58 curated rows + mechanical triage", "global plan:115-138; global blueprint:907-909", "建立242×claim×source×disposition matrix；不得以58代242", "P0", "OPEN"),
    ("G08", "官方工具資格", "OpenSpec/Spec Kit/Superpowers/MCP/LangGraph/Langfuse/MinerU/LlamaIndex/Semantica 未驗 release/license/ABI/install/rollback/compat/security", "external-research.md; tutorial-extractions.csv", "SBB/TRC：官方release/license/probe/consumer/rollback", "P0", "DEFER"),
    ("G09", "框架runtime鎖定", "教程主體依賴LangChain/LangGraph/Langfuse/DeepAgents/OpenClaw；直接導入將與Native-first/No fourth runtime衝突", "vol09-10; global blueprint:184-232; command blueprint:138-159", "只抽schema/pattern；框架不作為第二scheduler/plan/terminal", "P0", "REJECT_AS_RUNTIME"),
    ("G10", "Prompt-only治理", "教程以skill/prompt強制TDD/審查；亦自承prompt無法消除不確定性；bypass permissions建議存在", "vol03:12075-12165,12222-12228; vol10:8904-8953", "以runtime Gate/Grant/lease/fence/independent reviewer取代", "P0", "REJECT_PROMPT_ONLY"),
    ("G11", "thread/cache/ACL", "thread_id只存儲命名空間非ACL；in-memory重啟失效；node cache config user_id改變仍回舊值", "vol10:12838-12843,13172-13243; vol09:11037-11220", "prefilter ACL；cache key加tenant/user/config/model/version；禁用副作用快取", "P0", "OPEN"),
    ("G12", "自動衝突覆蓋", "教程允許LLM自動compare-choose/覆蓋/刪舊事實；與raw immutable/Oracle不可自改衝突", "vol08:2546-2553,8344-8386; AES invariants", "raw immutable+版本化conflict record+人工/權威審核+rollback", "P0", "REJECT_AUTO"),
    ("G13", "自動code回寫spec", "教程稱衝突時依實際code回寫spec；將漂移洗白", "vol02:7883-7898; vol04:3685-3700", "需Owner/Compiler CR、ABAR、版本化變更，不自動回寫", "P0", "REJECT_AUTO"),
    ("G14", "無界retry/loop", "教程以until solved/until relevant描述；8輪檢索無成本上限；無max rounds/idempotency", "vol10:12351-12375,13489-13525; vol08:7806-7813", "AES 3 rounds/2 strategies/UNKNOWN reconcile；hard token/time cap", "P0", "OPEN"),
    ("G15", "Skill/MCP供應鏈", "第三方skill可惡意轉寄/讀key；STDIO在本地執行提供者程式；密鑰入聊天框/.aliyunkey反例；70% claim無來源", "vol10:2677-2698,4287-4406,4038-4094; vol09:9418-9490", "manifest/signature/allowlist/sandbox/secret-out-of-band/PII middleware", "P0", "OPEN"),
    ("G16", "知識庫成本/可靠度", "GraphRAG relationship error propagation/maintenance成本；Wiki成本兩說；頁面存在≠正確；向量DB非必然", "vol07:5751-5793,9247-9265; vol08:4358-4365; vol06:12987-13025", "baseline-first、可選通道、ablation、raw保留、EvidenceSpan/版本", "P1", "SUPPORT_ONLY"),
    ("G17", "AES consumer/implementation", "無教程抽取→實際code/exact test node/consumer receipt/106 mapping；前五回合RRR/ABAR未實作、RoundGuard第二ACCEPTED等P0仍在", "prior command-plan-lanes R0; report audit", "先解前案P0，再經Owner CR/SBB/ABAR/Grant實作", "P0", "BLOCKED"),
    ("G18", "跨核心版本", "CKRS mounted0.7.0 vs pin0.6.0 BINDING_MISMATCH；PA plugin-dist0.4/0.2 vs AES labels0.5/0.4；PA dirty compiler.py", "aes-doctor-ckrs.json; prior reports", "版本六欄、source/tests、dirty owner CR/rollback", "P0", "OPEN"),
    ("G19", "CEE/telemetry", "無matched Native/r12/candidate telemetry；CEE DESCRIPTIVE_ONLY；缺測null", "prior R0s; AES profile", "同host/model/task/budget/heldout量測；不得寫節省率", "P1", "NOT_MEASURED"),
    ("G20", "外部證據等級", "web_search無DIRECT_U1、部分URL/日期缺失；HarnessFlow ID前案不一致；Superpowers/LlamaIndex/Ontology官方未取得", "external-research.md", "取得官方全文/URL/date/2原源；仍只SUPPORT不VERIFIED", "P0", "SUPPORT_ONLY"),
    ("G21", "安全/秘密/歷史", "教程示例含bypass/密鑰檔案/任意shell；本輪未改repo，未將secret入artifact；AES/PA/CKRS狀態原樣", "evidence; receipts; repo status", "維持不寫入secret、不改canonical/historical；推送前secret scan", "P0", "PRESERVED"),
    ("G22", "法務/資料主權", "REA逆向/API外傳/第三方模型/OCR API key、私有課程再分發版權未核", "vol02:4225-4353; vol05:12900-13108; external source licenses", "只在有明確授權/合法來源下引用/使用；不散佈原文全文", "P1", "OPEN"),
]
wcsv("current-state-gap-matrix.csv", [dict(zip(["id","domain","observed","evidence","target_or_action","priority","status"], r)) for r in gaps], ["id","domain","observed","evidence","target_or_action","priority","status"])

dims = ["original_intent","design_intent","requirements","pain_points","goals","comparison","counterevidence","root_cause","recommendation","evidence","limitations"]
coverage = [{"item_type":"dimension","item":d,"covered_in":"research-report.md","status":"COVERED","notes":"strict report audit"} for d in dims]
for v in inv["volumes"]:
    coverage.append({"item_type":"tutorial_volume","item":v["file"],"covered_in":"tutorial-inventory.json; research-report.md","status":"COVERED","notes":f"sources={v['source_count']}; lines={v['lines']}; sha256={v['sha256'][:16]}…"})
for p in packages:
    coverage.append({"item_type":"extraction_package","item":p["id"],"covered_in":"core-extraction-dag.json; PLAN.md; TASKS.md","status":p["status"],"notes":p["name"]})
for e in extractions:
    coverage.append({"item_type":"curated_extraction","item":e["id"],"covered_in":"tutorial-extractions.csv; research-report.md","status":e["disposition"],"notes":f"{e['volumes']}; {e['locators']}"})
for g in [("TUTORIAL_ORIGINAL_ARTIFACTS_ABSENT","OPEN"),("QUANTITATIVE_AND_INDEPENDENT_EVIDENCE_ABSENT","INSUFFICIENT"),("SEMANTIC_LINE_BY_LINE_COVERAGE_NOT_PERFORMED","PARTIAL"),("AES_CONSUMER_IMPLEMENTATION_GATES_OPEN","BLOCKED")]:
    coverage.append({"item_type":"core_gap","item":g[0],"covered_in":"gap-closure.md; research-report.md","status":g[1],"notes":"O4 dynamic gap closure"})
coverage.append({"item_type":"external","item":"2026-11-01..2026-12-23 web/attachment research","covered_in":"external-research.md; research-report.md","status":"SUPPORT_ONLY","notes":"no DIRECT_U1"})
coverage.append({"item_type":"evidence","item":"report-audit + evidence-verify + challenge","covered_in":"report-audit.json; evidence/evidence-result.json; challenges/o6/challenge-result.json","status":"LIMITED","notes":"audit PASS heuristic; 2 claims INSUFFICIENT; challenge RESISTED"})
wcsv("coverage-matrix.csv", coverage, ["item_type","item","covered_in","status","notes"])

external = [
    ("WEB-01","OpenSpec GitHub","https://github.com/Fission-AI/OpenSpec","2026-12 search","current docs/repo, delta-spec; KEEP existing OpenSpec"),
    ("WEB-02","Spec Kit GitHub","https://github.com/github/spec-kit","2026-12 search","SDD methods; METHOD_ONLY; no install"),
    ("WEB-03","Superpowers GitHub","https://github.com/obra/superpowers","2026-12 search","skills model; compatibility issues surfaced; DEFER"),
    ("WEB-04","Reddit r/cursor SDD thread (title search-surfaced; URL/date not captured)","","2026-12 search","months of SDD could not prove code improvement; counterevidence"),
    ("WEB-05","Retrieval as Reasoning: Self-Evolving Agent-Native Retrieval via LLM-Wiki","https://arxiv.org/abs/2605.25480","2026-05 (pre-window)","background only"),
    ("WEB-06","OpenAI Codex Skills","https://developers.openai.com/codex/skills","2026-12 search","skill progressive loading SUPPORT"),
    ("WEB-07","OpenAI Codex Prompting","https://developers.openai.com/codex/prompting","2026-12 search","minimal prompts/tool leverage SUPPORT"),
    ("WEB-08","OpenAI Codex Workflows","https://developers.openai.com/codex/workflows/","2026-12 search","reuse code/docs not duplicate config SUPPORT"),
    ("WEB-09","OpenAI How to evaluate skills","https://developers.openai.com/blog/eval-skills","2026-12 search","skill evaluation SUPPORT"),
    ("WEB-10","HarnessTax","https://arxiv.org/abs/2612.05657","2026-12-03","harness cost SUPPORT/ATTACHMENT_CITED"),
    ("WEB-11","More Agents / Samples / Thinking","https://arxiv.org/abs/2611.17610","2026-11","multi-agent not automatically better SUPPORT"),
    ("WEB-12","SkillRSI","https://arxiv.org/abs/2612.07398","2026-12-04","verified prefab candidate SUPPORT"),
    ("WEB-13","SpecBench","https://arxiv.org/abs/2612.13254","2026-12-08","independent Oracle/negative SUPPORT"),
    ("WEB-14","Coding Agents Process Requirements","https://arxiv.org/abs/2612.12229","2026-12-08","runtime gates SUPPORT"),
    ("WEB-15","LLM Wiki vs Raw","https://arxiv.org/abs/2612.35420","2026-12-21","raw+AIKD+JIT query SUPPORT/counterclaim"),
    ("WEB-16","When Passing Checks Do Not Establish Completion","https://arxiv.org/abs/2611.22835v2","2026-12","completion checks SUPPORT"),
    ("WEB-17","When Does Feedback Help?","https://arxiv.org/abs/2612.02313","2026-12","bounded feedback/early stop SUPPORT"),
    ("WEB-18","Mutation Testing LLM Era","https://arxiv.org/abs/2612.16085","2026-12","spec-derived negative tests SUPPORT"),
    ("WEB-19","From Verification Failures to Reusable Guidance","https://arxiv.org/abs/2609.39022v4","2026-12-01","guidance candidate limited setting SUPPORT"),
]
source_manifest = {
    "schema_version": 1, "kind": "AiTutorial1208ExtractionR0SourceManifest", "created_at": CREATED_AT,
    "canonical_report": "research-report.md",
    "primary_corpus": srcinv["primary_corpus"],
    "source_inventory_ref": "source-inventory.json",
    "source_inventory_sha256": hashlib.sha256((RUN / "source-inventory.json").read_bytes()).hexdigest(),
    "entries": [{
        "path": f["path"], "role": f["role"], "group": f["group"], "bytes": f["bytes"], "lines": f["lines"],
        "sha256": f["sha256"], "date": "2026-12-23", "provenance": "LOCAL_READ_ONLY"
    } for f in srcinv["files"]],
    "external_support": [{"id": i, "title": t, "url": u, "date": d, "support": s, "status": "SEARCH_SURFACED_ATTACHMENT_CITED", "claim_ceiling": "SUPPORT_ONLY_NOT_DIRECT_U1"} for i,t,u,d,s in external],
    "limits": [
        "131 reference files; 10 volume tutorial corpus + 11 blueprints/plans + AES/PA/CKRS selected + 5 prior R0 artifacts",
        "242 SRC records are not 242 independent origins; duplicates/re-recordings exist",
        "tutorials are secondary ASR transcripts; not official primary sources",
        "all external facts are SUPPORT_ONLY_NOT_DIRECT_U1",
        "all local receipts are TEST_ENV_ONLY and host_authenticity_verified=false",
    ],
}
wj("source-manifest.json", source_manifest)
print(json.dumps({"ok": True, "packages": len(packages), "gaps": len(gaps), "coverage_rows": len(coverage), "source_entries": len(srcinv["files"]), "external": len(external), "curated": len(extractions)}, ensure_ascii=False))
