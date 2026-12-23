#!/usr/bin/env python3
"""Generate the human-readable master blueprint, CR register and tool registry."""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverable" / "AMBP"
WS = Path(__file__).resolve().parents[3]


def dump(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def w(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def main():
    src = json.loads((ROOT / "inputs/source-index.json").read_text(encoding="utf-8"))
    sources = json.loads((OUT / "sources.json").read_text(encoding="utf-8"))
    bundle = json.loads((OUT / "bundle/bundle.json").read_text(encoding="utf-8"))
    review_path = ROOT / "checks/independent-review.json"
    review_ok = False
    review_sha = ""
    if review_path.exists():
        try:
            import hashlib
            rv = json.loads(review_path.read_text(encoding="utf-8"))
            review_ok = (rv.get("verdict") == "ACCEPT" and len(rv.get("blocking_findings", [1])) == 0
                         and rv.get("kind") == "AES_V1_INDEPENDENT_REVIEW"
                         and rv.get("reviewer_context") == "FRESH_INDEPENDENT"
                         and rv.get("bundle_digest_recomputed") == bundle.get("bundle_digest"))
            review_sha = hashlib.sha256(review_path.read_bytes()).hexdigest()
        except Exception:
            review_ok = False
    auth_path = ROOT / "checks/owner-construction-authorization.json"
    auth_ok = False
    if auth_path.exists() and review_ok:
        try:
            import hashlib as _hl
            auth = json.loads(auth_path.read_text(encoding="utf-8"))
            auth_ok = (auth.get("status") == "OWNER_AUTHORIZED"
                       and auth.get("authorized_status") == "AMBP_AUTHORIZED_FOR_CONSTRUCTION"
                       and auth.get("bundle_digest") == bundle.get("bundle_digest")
                       and auth.get("content_digest") == bundle.get("content_digest")
                       and auth.get("sources_sha256") == _hl.sha256((OUT / "sources.json").read_bytes()).hexdigest())
        except Exception:
            auth_ok = False
    ws = list(csv.DictReader((OUT / "WORKSTREAMS.tsv").open(encoding="utf-8"), delimiter="\t"))
    core_docs = [x["path"] for x in src["files"]
                 if (x["path"].startswith("source/AES v1.0.0 全棧全域面微重構升級/") and x["path"].endswith(".md"))
                 or x["path"].startswith("source/AI教程_1208/")]
    research_dirs = [
        "aes-v1.0.0-fullstack-microrefactor-2026-12-23",
        "aes-ckrs-microrefactor-2026-12-23",
        "aes-paases-blueprint-compiler-microrefactor-2026-12-23",
        "aes-paases-fde-stack-microrefactor-2026-12-23",
        "aes-command-plan-lanes-microrefactor-2026-12-23",
        "aes-ai-tutorials-extract-microrefactor-2026-12-23",
    ]

    # ---- CR register ----
    cr_rows = [
        ("CR-V1-01", "P0", "CKRS 0.6.0 product pin vs 0.7.0 mounted；PA Compiler 0.5.0/FDE 0.4.0 label vs 0.4.0/0.2.0 bytes 不一致", "107,110,125", "G00/G02/ABAR", "建立單一版本矩陣、live binding/shape 檢查與 Owner CR；保留歷史 bytes，一致後才施工", "Main/Owner"),
        ("CR-V1-02", "P0", "aes doctor 只檢舊 CKRS pin，不檢 live PA/CKRS semver/tree；metadata cache 被誤當 runtime", "107,112,129", "G00/G03", "doctor 增 live binding、tree/ZIP/sha 對照與 fail-closed BINDING_MISMATCH；cache ≠ runtime", "Main"),
        ("CR-V1-03", "P0", "RRR/ABAR profile、receipt、consumer 均缺失；FSAR 被不當借用", "113,114,121", "G02/G06", "實作三個獨立 profile/admission receipt 與負例；RRR→ABAR→Grant→FSAR 嚴格分層", "Main"),
        ("CR-V1-04", "P0", "RoundGuard.finish(ACCEPTED) 可能成為第二 Mission terminal；missions 雙表未交易一致", "115,116,117", "G05/G07", "移除旁路，所有 Mission ACCEPTED 只走 orchestrator.verify_accept(MISSION)；補雙表一致性/scope/terminal 負例", "Main"),
        ("CR-V1-05", "P0", "plan revision 全量撤銷且 reviewer/acceptance binding 無持久 stale 狀態；resume/UNKNOWN 邊界未證", "116,117,122", "G04/G05/G07", "實作最早受影響 closure 或 CR 明文全域 fail-closed；persist invalidated；保留 applied effect；UNKNOWN reconcile", "Main"),
        ("CR-V1-06", "P0", "缺真 host/model/provider/sandbox/subagent/worktree/time-overlap raw；caller/fixture 被當授權", "117,122,123,126", "G04/G07", "取得真 raw 並綁 digest，或保持 LOCAL/LIMITED 且不得作 host attested PASS；caller 自報一律拒絕", "Main/Host"),
        ("CR-V1-07", "P0", "SBB design consumer 與 FDE TRC consumer 不一致；缺同 decision_id/output_digest 雙消費收據", "111,119,120", "G02/G04/G05", "統一 SBB Decision Record，PACK03/04 與 TRC 同 digest readback；無 grant 不安裝", "Main"),
        ("CR-V1-08", "P0", "AMBP Compiler 六 payload/舊 reader 相容與 Delta 影響分析未全驗；dirty compiler.py 非 canonical", "107,112,116,125", "G03/G05", "以 canonical source 重建並驗六 member、legacy import、衝突/受影響案例負例；dirty 只能另案", "Main"),
        ("CR-V1-09", "P0", "Assure pytest parser A1 接受尾隨非摘要行、A2 拒絕合法 decorated summary", "118,126", "G04/G05", "修 parser、保留 approved token、exact negative/positive/raw；不得只靠正則截斷", "Main"),
        ("CR-V1-10", "P0", "AI教程 242 SRC 僅機械索引，缺逐源語義 disposition/quote/negative applicability", "110,128", "G01/G02/G04", "完成 242-row semantic ledger 或明列 OPEN/HOLD；不得宣稱 242/242 PASS", "Main"),
        ("CR-V1-11", "P0", "原始 AIKD ZIP/NRTV、45 REQ/32 drift 未完成語義收斂；mounted 0.7.0 只是 bounded structural runtime", "110,128", "G01/G02", "取得原始 bytes/NRTV 或保留 NOT_RUN/OPEN；Raw→Structure→Semantics 不可冒充", "Main"),
        ("CR-V1-12", "P0", "QMD 3 models missing、production ACL、Tier-2 U1 未證", "110,128", "G01/G02", "不做未授權下載；在授權後 probe/qualify/consumer 或誠實 blocked fallback", "Main/Owner"),
        ("CR-V1-13", "P0", "缺匹配 Native/r12/v1 三臂 CEE telemetry、held-out 與 blind judge；不得宣稱降本/增益", "123,126", "G02/G04/G08", "CEE 固定 DESCRIPTIVE_ONLY；缺值 null/NOT_MEASURED；不建 superiority gate", "Main"),
        ("CR-V1-14", "P0", "verified prefab 缺版本/expiry/正反 replay/actual consumer，可能一次成功即通用", "119,121", "G02/G04", "實作 prefab lifecycle、negative replay、consumer、expiry、fallback/rollback", "Main"),
        ("CR-V1-15", "P0", "缺真入口 install/readback/rollback/LKG；舊 ZIP hash 不等於正式 delivery", "118,129", "G06/G07/G08", "在授權目標做 clean install→readback→故障 rollback/LKG；無 raw 不宣稱 released", "Main"),
        ("CR-V1-16", "P1", "六份研究各自 CR namespace/OPEN 交叉重複、治理容易膨脹", "121,130", "G02/G04", "合併單一 CR crosswalk；義務不刪只映射；禁止新增常駐 runtime/daemon；metrics 檢查治理重量", "Main"),
        ("CR-V1-17", "P1", "legacy bubble/舊 reader/舊 evidence subject 與 v1 遷移未證", "125,126", "G03/G05", "保留舊 106 REQ/119 DAG/177 AC/歷史 bytes；additive ID、雙向相容/rollback 正反測", "Main"),
        ("CR-V1-18", "P1", "review/plan/source 變更可能未失效舊決策，來源反向 trace 易漏", "116,126,130", "G04/G05", "persist stale；scope/digest/tree 變更觸發最早階段；reverse/source coverage 自動檢測", "Main"),
        ("CR-V1-19", "P0", "工具/技術/選型/工作流/開源項目可能具名但未覆蓋、被靜默降級或預裝", "120,121,130", "G02/G04", "單一 registry + 具名檢查 + mandatory/JIT/candidate/reject 分類 + 防降級負例", "Main"),
        ("CR-V1-20", "P0", "遠端交付 readback、secret scan、history/ruleset 保護與真正 release grant 未完成", "127,129,130", "G06/G08", "manifest/secret scan/remote readback；token 只在記憶體；不改 ruleset；未授權不 push/tag", "Main/Owner"),
    ]
    cr_dir = OUT / "governance"; cr_dir.mkdir(parents=True, exist_ok=True)
    with (cr_dir / "CR-REGISTER.tsv").open("w", encoding="utf-8", newline="\n") as fh:
        wr = csv.writer(fh, delimiter="\t", lineterminator="\n")
        wr.writerow(["cr_id", "severity", "summary", "linked_reqs", "closure_gate", "closure_required", "owner", "status"])
        for r in cr_rows:
            wr.writerow(list(r) + ["ADDRESSED_BY_V1_SCOPE; MUST_CLOSE_BEFORE_GATE"])
    w(cr_dir / "CR-REGISTER.md", "# CR-REGISTER — v1.0.0 AMBP 升級缺口與施工前置\n\n"
      "所有列在 baseline 仍為 OPEN；本 AMBP 已將關閉義務納入 active scope/gate，不能說已關閉。P0 必須在對應 Gate/正式施工或 Release 前關閉，P1 可依 CR 安排但不得降級必要義務。\n\n"
      "| CR | Severity | Summary | Linked REQ | Closure Gate | Closure Required | Owner |\n|---|---|---|---|---|---|---|\n"
      + "\n".join(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} | {r[6]} |" for r in cr_rows))

    # ---- tools / technology registry ----
    tools = [
        # Mandatory toolchain (8/8 preserved unless Owner CR)
        ("T-OpenSpec", "OpenSpec 2.4.1", "mandatory_toolchain", "ACTIVE_REQUIRED", "canonical SDD spec/tasks/delta 投影", "Blueprint Compiler; Main", "REQ-109,112,125", "不得用自由 Markdown/第二 SSOT 取代；版本與 consumer receipt 留存"),
        ("T-mise", "mise 2026.12.14", "mandatory_toolchain", "ACTIVE_REQUIRED", "工具版本/runtime pin", "Main; CI", "REQ-120,127,129", "不得無 pin 升級或靜默切換"),
        ("T-REA", "REA 7.2.0", "mandatory_toolchain", "ACTIVE_REQUIRED", "候選/視覺/逆向研究能力，JIT 實際 consumer 才觸發", "CKRS/FDE", "REQ-110,120", "不得假冒 Native 或未經授權安裝"),
        ("T-zizmor", "zizmor 1.33.1", "mandatory_toolchain", "ACTIVE_REQUIRED", "GitHub Actions 安全審計", "CI/Main", "REQ-127,129", "不得省略；finding 必須修補或 CR"),
        ("T-Node", "Node.js 24.24.0", "mandatory_toolchain", "ACTIVE_REQUIRED", "OpenSpec/工具執行 runtime", "Main; CI", "REQ-120,129", "不得用系統未 pin Node 代替"),
        ("T-Python", "Python 3.11.9", "mandatory_toolchain", "ACTIVE_REQUIRED", "AES/PA/CKRS stdlib/測試 runtime", "All", "REQ-120,129", "不得未驗證版本/套件替代"),
        ("T-pytest", "pytest 9.1.1", "mandatory_toolchain", "ACTIVE_REQUIRED", "exact test node、正反/回歸 raw", "Main/Reviewer", "REQ-118,126", "A1/A2 修補後必須保留 approved summary token"),
        ("T-Git", "Git 2.53.0", "mandatory_toolchain", "ACTIVE_REQUIRED", "branch/commit/tag/clean worktree/readback", "Main", "REQ-125,129", "不改已發布 tags；push 需授權與 readback"),
        # Native platform & core repos
        ("T-Codex-Native", "Native Codex Goal/Plan/subagent/worktree/resume/sandbox/auto-review", "native_platform", "ACTIVE_REQUIRED", "唯一宿主引擎與編排能力", "AES; Commander; PLAN LANE", "REQ-108,114,122", "不得被第四 runtime/第二 planner 取代；真 receipt 非自報"),
        ("T-AES", "AES thin control plane 1.0.0", "core", "ACTIVE_REQUIRED", "單一 mission/grant/lease/effect/terminal authority", "Owner/Main", "REQ-108,115,117", "No fourth runtime；Main 唯一 writer"),
        ("T-CKRS", "AES-CKRS v1.0.0", "core", "ACTIVE_REQUIRED", "Research/Knowledge/AIKD/RRR/Evidence", "RRR; Compiler; FDE", "REQ-110,128", "0.6.0/0.7.0 pin 由 CR-V1-01 裁決；不得 metadata cache 代 runtime"),
        ("T-Compiler", "PA-ASES Blueprint Compiler v1.0.0", "core", "ACTIVE_REQUIRED", "OIRP/SBB/AMBP/四 PACK/OpenSpec/ABAR", "Main; FDE", "REQ-109,111,112", "必須 canonical source/tree/tests/ZIP；dirty tree 不 canonical"),
        ("T-FDE", "PA-ASES FDE Stack v1.0.0", "core", "ACTIVE_REQUIRED", "RCA/Execute/Assure/Deliver/TRC", "Main; AES", "REQ-111,118", "無真執行器取代 Native；A1/A2 必關"),
        # Methods/workflows
        ("W-OIRP", "OIRP / Adaptive Incremental Owner Intent Reconstruction", "method_workflow", "ACTIVE_REQUIRED", "Owner 意圖/來源/衝突/增量重建", "Compiler", "REQ-109", "不得把模型建議升 Owner；缺件 HOLD"),
        ("W-SBB", "Shared SBB Design/Execution Selection", "method_workflow", "ACTIVE_REQUIRED", "一份 decision 兩消費者、六級選型、fit-gap", "Compiler; FDE TRC", "REQ-111,120", "不得第二 registry；不得無 grant 安裝"),
        ("W-AMBP", "AMBP 2.0 Four PACK + 6 payload + Delta + OpenSpec", "method_workflow", "ACTIVE_REQUIRED", "canonical blueprint compile/admission/handoff", "Main", "REQ-112,125", "不得第二行為規格或縮 scope"),
        ("W-RRR", "Research Readiness Review", "review_workflow", "ACTIVE_REQUIRED", "研究准入/來源/缺口", "Fresh Reviewer", "REQ-110,113", "不得與 ABAR/FSAR 混同或作者自審"),
        ("W-ABAR", "Blueprint Assurance Review (12 axes)", "review_workflow", "ACTIVE_REQUIRED", "施工前藍圖全軸審查", "Fresh Reviewer", "REQ-113", "不是 Grant；不得用 FSAR 替代"),
        ("W-FSAR", "Full-Scope Acceptance Review", "review_workflow", "ACTIVE_REQUIRED", "施工後全量 fresh/read-only 審查", "Fresh Reviewer", "REQ-113,126", "不得持 terminal；不得修補後自審"),
        ("W-FDE", "FDE RCA Specialist→Execute→Assure→Deliver", "method_workflow", "ACTIVE_REQUIRED", "全棧工程交付閉環", "Main/FDE", "REQ-118", "不得越權；缺真 install/readback 不 delivered"),
        ("W-JIT7", "JIT 7: Context/Skill/Harness/Trajectory/ToolRealization/Verification/Evolution", "method_workflow", "ACTIVE_REQUIRED", "per-task exact-set 最小能力路由", "AES", "REQ-119", "不得每工作包常駐 Agent；不得缺失 receipt"),
        ("W-TRC", "Tool Realization Contract", "method_workflow", "ACTIVE_REQUIRED", "具名工具 probe/consumer/授權/rollback", "FDE/AES", "REQ-111,120", "Qualified≠Consumed；不得 alias/fixture 假裝"),
        ("W-Oracle", "Oracle Lock / FSOC / exact outcomes", "method_workflow", "ACTIVE_REQUIRED", "全 committed universe 與 exact case-outcome 映射", "Main/Reviewer", "REQ-112,118,124,126", "metric schema 分離；未全覆蓋不 ACCEPT"),
        ("W-EDL", "Evidence-Driven Loop (red→repair→same oracle→green)", "method_workflow", "ACTIVE_REQUIRED", "真實缺陷示範/回歸", "Main", "REQ-118,123", "缺值 NOT_MEASURED；不得降級 oracle"),
        ("W-CEE", "Engineering Convergence / CEE descriptive", "method_workflow", "ACTIVE_REQUIRED", "成本延遲/有界修復/複雜度描述", "Main", "REQ-123", "DESCRIPTIVE_ONLY；不得建立 superiority gate"),
        ("W-RCA", "RCA R0–R3 bounded root cause", "method_workflow", "ACTIVE_REQUIRED", "證據主導根因/反證/UNKNOWN", "FDE", "REQ-118", "同根因≤2 策略；不得無界重試"),
        ("W-Knowledge", "Knowledge Search / AIKD Raw→Structure→Semantics→JIT", "method_workflow", "ACTIVE_REQUIRED", "原文/EvidenceSpan/ACL/語義/增量", "CKRS", "REQ-110,128", "Raw 不可被摘要取代；機械索引≠語義 PASS"),
        ("W-Reviewer", "Shared Reviewer capability with RRR/ABAR/FSAR profiles", "method_workflow", "ACTIVE_REQUIRED", "fresh/read-only/no repair/no terminal", "Fresh Reviewer", "REQ-113,115,130", "不得新增常駐 Super-Agent 或第二 planner"),
        ("W-JITOrch", "JIT orchestration + HARNESS + LOOP + dynamic DAG", "method_workflow", "ACTIVE_REQUIRED", "無人值守自動化閉環", "AES/Main", "REQ-122,124,130", "不得固定 barrier/假 DONE；resume 不重置"),
        # Conditional / candidate tools
        ("T-Playwright", "Playwright", "conditional_tool", "JIT_ON_DEMAND", "真入口 UI/Install/readback 驗證", "FDE Deliver", "REQ-118,129", "觸發且授權才安裝；probe/consumer/rollback 必備"),
        ("T-Docling", "Docling", "conditional_tool", "JIT_ON_DEMAND", "PDF/Office 深度解析（需真來源/觸發）", "CKRS/AIKD", "REQ-110,128", "不是必需預裝；不得下載未授權模型"),
        ("T-MarkItDown", "MarkItDown", "conditional_tool", "JIT_ON_DEMAND", "簡易文件轉換", "CKRS/AIKD", "REQ-110", "不得取代 Raw/locator；需 consumer"),
        ("T-MCP", "MCP APIs / servers", "conditional_tool", "JIT_ON_DEMAND", "外部工具/知識接頭", "FDE/CKRS", "REQ-119,128", "以授權+最小權限+實際消費為準"),
        ("T-DevContainer", "Dev Container", "conditional_tool", "JIT_ON_DEMAND", "隔離可重現施工環境", "FDE", "REQ-117,122", "不新增 runtime；需 host 證據"),
        ("T-QMD", "QMD 2.9.0 / semantic model cache", "conditional_tool", "JIT_ON_DEMAND", "hybrid semantic retrieval", "CKRS", "REQ-110,128", "3 models missing/ready=false；未授權不安裝、不宣稱 semantic PASS"),
        ("T-GraphRAG", "GraphRAG / Neo4j", "candidate_tech", "CANDIDATE_EVAL", "圖譜檢索候選", "CKRS（若觸發）", "REQ-110,120,128", "不得預裝或升必要；先 SBB+真實需+評測"),
        ("T-LLMWiki", "LLM Wiki", "candidate_tech", "CANDIDATE_EVAL", "知識編譯/維基候選", "CKRS", "REQ-128", "與 Raw 並存；不得取代 Raw/AIKD semantic proof"),
        ("T-LangGraph", "LangChain 1.3 / LangGraph / LangSmith", "candidate_tech", "CANDIDATE_EVAL", "agent/graph 框架候選", "JIT 評估", "REQ-120,128", "不新增第四 runtime；未授權不安裝；不得取代 Native"),
        ("T-LlamaIndex", "LlamaIndex", "candidate_tech", "CANDIDATE_EVAL", "RAG 框架候選", "CKRS 評估", "REQ-120,128", "同上；需 SBB/評測"),
        ("T-Semantica", "Semantica / Ontology", "candidate_tech", "CANDIDATE_EVAL", "本體/業務語義候選", "CKRS 評估", "REQ-120,128", "不得強制所有領域；需適用性/ACL/consumer"),
        ("T-MinerU", "MinerU / PDF parser", "candidate_tech", "CANDIDATE_EVAL", "PDF/OCR 解析候選", "CKRS/AIKD", "REQ-110,120", "需輸入品質/授權/成本驗證；不得當必裝"),
        ("T-SpecKit", "Spec Kit", "candidate_tech", "CANDIDATE_EVAL", "SDD 流程候選", "Blueprint Compiler", "REQ-109,112,120", "不可取代現行 OpenSpec canonical 或重複 SSOT"),
        ("T-Superpowers", "Superpowers", "candidate_tech", "CANDIDATE_EVAL", "workflow/skill 候選", "JIT 評估", "REQ-119,120", "不常駐；不得增加無謂流程/成本"),
        ("T-OpenClaw", "OpenClaw", "candidate_tech", "CANDIDATE_EVAL", "私人助理/agent 框架候選", "JIT 評估", "REQ-120", "非本系統核心，不預裝"),
        ("T-DeepAgents", "DeepAgents", "candidate_tech", "CANDIDATE_EVAL", "agent 框架候選", "JIT 評估", "REQ-120", "非必要，不繞 Native"),
        ("T-AIKD-Corpus", "AIKD 原始 ZIP / NRTV 45 REQ / 32 drift", "input_asset", "CANDIDATE_EVAL", "語義對齊與替代評估", "CKRS K03/K04", "REQ-110,128", "原 bytes 未取得→保留 OPEN；不得補造"),
        ("T-Tutorials", "AI教程_1208（10 卷 242 SRC）", "input_asset", "CANDIDATE_EVAL", "方法/schema/測試/工具的 SUPPORT 抽取", "CKRS/R0-16", "REQ-110,128", "只 SUPPORT/候選；非 Owner 明示；242 機械索引≠語義 PASS"),
        # Rejected patterns
        ("X-Runtime4", "第四 plugin/runtime/planner/scheduler/daemon/第二 writer", "anti_pattern", "REJECTED", "禁止", "All", "REQ-108,114", "任何包裝/別名均拒絕"),
        ("X-ScopeShrink", "MVP/sample/P0-only/後補切割最終範圍", "anti_pattern", "REJECTED", "禁止", "All", "REQ-124", "階段只排序，不縮 v1 全量"),
        ("X-ReplaceRaw", "摘要/Wiki 取代 Raw，或 45/242 全量當語義 PASS", "anti_pattern", "REJECTED", "禁止", "CKRS/AIKD", "REQ-110,128", "Raw 必須保留；語義需逐源證據"),
        ("X-CallerAuth", "caller-supplied authorized_by / fixture / ZIP hash 冒充授權、host、安裝", "anti_pattern", "REJECTED", "禁止", "FDE/AES", "REQ-117,118,122", "必須獨立讀 current authoritative store 並驗真 raw"),
        ("X-SilentTool", "未授權下載/安裝或靜默 alias 替代必要工具", "anti_pattern", "REJECTED", "禁止", "TRC/Main", "REQ-120,127", "fail-closed + CR/rollback"),
        ("X-Unbounded", "無界巡檢/固定 barrier/重試超過 3 rounds 或同根因 2 策略", "anti_pattern", "REJECTED", "禁止", "AES", "REQ-115,122,123", "resume 不重置；UNKNOWN reconcile"),
        ("X-GovernanceBloat", "新增常駐角色/daemon/重複 SSOT 以增加治理感", "anti_pattern", "REJECTED", "禁止", "Governance", "REQ-121", "共享 Reviewer + 單一 CR registry；overhead 量化"),
        ("X-Overclaim", "把 r12 綠燈/STRUCTURAL_PASS_ONLY/研究報告當 v1 Release/host attested/CEE superiority", "anti_pattern", "REJECTED", "禁止", "All", "REQ-126,129", "claim ceiling + raw + exact node 才可說 PASS"),
    ]
    # ---- Canonical tool reconciliation (single SSOT output; lane evidence + explicit v1/r12 union) ----
    # Hardcoded v1 tools (short REQ-xxx tokens are validated strictly; no silent fallback).
    reg = []
    def canon_req_tokens(raw: str, owner: str) -> list[str]:
        out = []
        for part in [x.strip() for x in str(raw).split(",") if x.strip()]:
            if part.startswith("REQ-AES-"):
                num = part.split("-")[-1]
            elif part.startswith("REQ-"):
                num = part.split("-")[-1]
            elif part.isdigit():
                num = part
            else:
                raise ValueError(f"unrecognized required_by token in {owner}: {part!r}")
            if not num.isdigit() or not (1 <= int(num) <= 130):
                raise ValueError(f"unknown required_by token in {owner}: {part!r}")
            out.append(f"REQ-AES-{int(num):03d}")
        if not out:
            raise ValueError(f"empty required_by in {owner}")
        return list(dict.fromkeys(out))

    for t in tools:
        d = dict(zip(
            ["id", "name", "category", "disposition", "purpose", "consumer", "required_by", "anti_degradation_rule"], t))
        d["required_by"] = ",".join(canon_req_tokens(d["required_by"], d["id"]))
        d["aliases"] = []
        reg.append(d)

    # Merge the independent tools/workstreams research lane (189 named items) with full workstream->REQ union.
    not_covered = []
    lane_anti_rules = []
    lane_tools_path = ROOT / "lanes/lane-tools-workstreams.json"
    lane = json.loads(lane_tools_path.read_text(encoding="utf-8")) if lane_tools_path.exists() else {}
    not_covered = lane.get("not_covered", [])
    lane_anti_rules = lane.get("anti_degradation_rules", [])
    ws_to_reqs = {}
    for row in ws:
        reqs_for_ws = [f"REQ-AES-{int(c.strip()):03d}" for c in row["required_reqs"].split(",") if c.strip()]
        if not reqs_for_ws:
            raise ValueError(f"workstream {row['id']} has empty required_reqs")
        ws_to_reqs[row["id"]] = reqs_for_ws
    mandatory_ids = {"openspec", "mise", "rea", "zizmor", "nodejs", "python", "pytest", "git"}
    canonical = {}
    order = []
    mapping_errors = []
    for t in lane.get("tools", []):
        reqids = []
        for x in t.get("required_by", []):
            if isinstance(x, str) and x.startswith("REQ-AES-"):
                reqids.append(x)
            elif isinstance(x, str) and x in ws_to_reqs:
                reqids.extend(ws_to_reqs[x])
            else:
                mapping_errors.append((t.get("id"), x))
        if not reqids:
            mapping_errors.append((t.get("id"), "NO_MAPPED_REQ"))
        reqids = list(dict.fromkeys(reqids))
        d = {
            "id": t.get("id", "lane-tool"),
            "name": t.get("name", ""),
            "category": "mandatory_toolchain" if t.get("id") in mandatory_ids else t.get("category", "other"),
            "disposition": t.get("disposition", "CANDIDATE_EVAL"),
            "purpose": t.get("why", ""),
            "consumer": "; ".join(t.get("consumer", [])) if isinstance(t.get("consumer"), list) else str(t.get("consumer", "")),
            "required_by": ",".join(reqids),
            "anti_degradation_rule": "; ".join(t.get("anti_degradation_rule", [])) if isinstance(t.get("anti_degradation_rule"), list) else str(t.get("anti_degradation_rule", "")),
            "source_refs": list(t.get("source_refs", [])),
            "aliases": [],
        }
        if d["id"] in canonical:
            mapping_errors.append((d["id"], "DUPLICATE_LANE_TOOL_ID"))
        canonical[d["id"]] = d
        order.append(d["id"])
    if mapping_errors:
        raise ValueError(f"tool required_by mapping errors: {mapping_errors[:10]}")

    # Explicit alias map: hardcoded v1 duplicates are merged into the canonical lane entity.
    ALIASES = {
        "T-OpenSpec": "openspec", "T-mise": "mise", "T-REA": "rea", "T-zizmor": "zizmor",
        "T-Node": "nodejs", "T-Python": "python", "T-pytest": "pytest", "T-Git": "git",
        "T-Codex-Native": "codex-native", "T-AES": "aes-thin-control", "T-CKRS": "aes-ckrs",
        "T-Compiler": "blueprint-compiler", "T-FDE": "fde-stack",
        "W-OIRP": "oirp", "W-SBB": "sbb", "W-AMBP": "ambp", "W-RRR": "rrr", "W-ABAR": "abar",
        "W-FSAR": "fsar", "W-FDE": "fde-stack", "W-JIT7": "jit-seven-responsibilities", "W-TRC": "trc",
        "W-Oracle": "oracle-lock", "W-EDL": "edl", "W-CEE": "cee", "W-RCA": "rca-r0-r3",
        "W-Knowledge": "knowledge-search",
        "T-Playwright": "playwright", "T-Docling": "docling", "T-MarkItDown": "markitdown",
        "T-MCP": "mcp", "T-DevContainer": "devcontainers", "T-QMD": "qmd", "T-GraphRAG": "graphrag",
        "T-LLMWiki": "llm-wiki", "T-LangGraph": "langgraph", "T-LlamaIndex": "llama-index",
        "T-Semantica": "semantica", "T-MinerU": "mineru", "T-SpecKit": "spec-kit",
        "T-Superpowers": "superpowers", "T-OpenClaw": "openclaw", "T-DeepAgents": "deepagents",
    }
    for d in reg:
        target = ALIASES.get(d["id"], d["id"])
        if target in canonical:
            c = canonical[target]
            merged_reqs = list(dict.fromkeys(
                [x for x in (c.get("required_by", "") + "," + d.get("required_by", "")).split(",") if x]))
            c["required_by"] = ",".join(merged_reqs)
            c["aliases"] = list(dict.fromkeys(
                list(c.get("aliases", [])) + [d["id"]] + ([d["name"]] if d["name"].lower() != c["name"].lower() else [])))
            c["source_refs"] = list(dict.fromkeys(list(c.get("source_refs", [])) + list(d.get("source_refs", []))))
            if d.get("anti_degradation_rule") and d["anti_degradation_rule"] not in c.get("anti_degradation_rule", ""):
                c["anti_degradation_rule"] = (c.get("anti_degradation_rule", "") + "；" + d["anti_degradation_rule"]).strip("；")
        elif d["id"] in canonical:
            mapping_errors.append((d["id"], "DUPLICATE_CANONICAL_ID"))
        else:
            canonical[d["id"]] = d
            order.append(d["id"])

    # r12 committed matrix reconciliation: every named item from AES/AMBP/r12/TOOLCHAIN-COVERAGE.tsv
    # must be visible; missing items are added with the r12 disposition, never silently dropped.
    R12_EXTRA = [
        ("pdfplumber", "pdfplumber", "parser_library", "ACTIVE_REQUIRED", "既有 PDF 文字/表格解析（raw→structure）", "CKRS/AIKD", "110,128", "不得以摘要取代 raw；需 consumer receipt"),
        ("pypdfium2", "pypdfium2", "parser_library", "ACTIVE_REQUIRED", "既有 PDF 渲染/解析", "CKRS/AIKD", "110,128", "同上"),
        ("python-docx", "python-docx", "parser_library", "ACTIVE_REQUIRED", "既有 DOCX 解析", "CKRS/AIKD", "110,128", "保留 locator；需 consumer receipt"),
        ("openpyxl", "openpyxl", "parser_library", "ACTIVE_REQUIRED", "既有 XLSX 解析", "CKRS/AIKD", "110,128", "保留 locator；需 consumer receipt"),
        ("python-pptx", "python-pptx", "parser_library", "ACTIVE_REQUIRED", "既有 PPTX 解析", "CKRS/AIKD", "110,128", "保留 locator；需 consumer receipt"),
        ("pillow", "Pillow", "parser_library", "ACTIVE_REQUIRED", "既有影像解析", "CKRS/AIKD", "110,128", "保留 locator；不得未授權下載模型"),
        ("httpx", "HTTPX", "library", "ACTIVE_REQUIRED", "受控 HTTP 取用（來源抓取/驗證）", "CKRS/FDE", "110,127,128", "需 allowlist 與最小權限；不得繞過網路授權"),
        ("uv", "uv", "package_manager", "ACTIVE_REQUIRED", "授權下 Python 套件安裝/隔離環境", "Main/FDE Execute", "120,127,129", "僅在 Grant 下執行；需 rollback/pin"),
        ("npm-ci", "npm ci", "package_manager", "ACTIVE_REQUIRED", "授權下 Node 套件可重現安裝", "Main/FDE Execute", "120,127,129", "僅在 Grant 下執行；需 lock/pin/rollback"),
        ("official-plugin-installer", "official plugin installer", "installer", "ACTIVE_REQUIRED", "授權下外掛安裝/升級", "Main/FDE Execute", "120,127,129", "不得未授權安裝；安裝前 TRC probe/consumer/rollback"),
        ("gh-cli", "gh CLI", "delivery_helper", "SUPPORT_ONLY", "GitHub 交付輔助 CLI（非必要義務）", "Main Delivery", "129", "非阻斷可選；token 只在記憶體；不得替代 readback"),
        ("github-connector", "GitHub connector", "delivery_helper", "SUPPORT_ONLY", "GitHub 連接器輔助（非必要義務）", "Main Delivery", "129", "非阻斷可選；不得替代 readback 或授權"),
        ("beads", "Beads", "method_reference", "SUPPORT_ONLY", "方法參考：任務/議題分解", "K/BC/CORE 參考", "119,120,121", "METHOD_ONLY；不新增 runtime；不得升必要"),
        ("ralph", "Ralph", "method_reference", "SUPPORT_ONLY", "方法參考：迭代工作流", "JIT 參考", "119,120,121", "METHOD_ONLY；不新增 runtime"),
        ("harnessflow", "HarnessFlow", "method_reference", "SUPPORT_ONLY", "方法參考：harness 流程", "JIT 參考", "119,120,121,122", "METHOD_ONLY；不新增 runtime"),
        ("evoaudit", "EvoAudit", "method_reference", "SUPPORT_ONLY", "方法參考：演化審計", "JIT/Evolution 參考", "119,120,121", "METHOD_ONLY；不新增 runtime"),
        ("harness-of-harness", "Harness-of-Harness", "method_reference", "SUPPORT_ONLY", "方法參考：harness 評測", "JIT 參考", "119,120,121", "METHOD_ONLY；不新增 runtime"),
        ("symphony", "Symphony", "method_reference", "SUPPORT_ONLY", "方法參考：編排方法", "JIT 參考", "119,120,121", "METHOD_ONLY；不新增 runtime"),
        ("aris", "ARIS", "method_reference", "SUPPORT_ONLY", "方法參考：研究/代理流程", "CKRS 參考", "110,120,121", "METHOD_ONLY；不新增 runtime"),
        ("rlm", "RLM", "method_reference", "SUPPORT_ONLY", "方法參考：遞歸語言模型方法", "CKRS 參考", "110,120", "METHOD_ONLY；不新增 runtime"),
        ("external-benchmark-suites", "external benchmark suites / Scorecard scoring", "evaluation_reference", "SUPPORT_ONLY", "外部評測/Scorecard 分數僅 SUPPORT", "Owner/審查參考", "123,126", "NONBLOCKING_OPTIONAL_ONLY；Owner 裁定不執行、不阻斷、不提醒"),
        ("crag", "CRAG", "rag_framework", "REJECTED", "與既有 AES/Native 控制面重複，不採用", "—", "108,120", "REJECTED_DUPLICATE_CORE；不得復活除非 Owner CR"),
        ("haystack", "Haystack", "rag_framework", "REJECTED", "與既有 AES/Native 控制面重複，不採用", "—", "108,120", "REJECTED_DUPLICATE_CORE；不得復活除非 Owner CR"),
        ("dify", "Dify", "platform", "REJECTED", "與既有 AES/Native 控制面重複，不採用", "—", "108,120", "REJECTED_DUPLICATE_CORE；不得復活除非 Owner CR"),
        ("phoenix-otel", "Phoenix/OTel", "observability_tool", "REJECTED", "r12：與既有控制面重複，不採用為必要 runtime", "—", "108,120", "REJECTED_DUPLICATE_CORE；觀測標準見 opentelemetry"),
        ("ckrs-seven-specialists", "CKRS seven specialists", "internal_capability", "ACTIVE_REQUIRED", "按 trigger 取用的 CKRS 專業研究能力", "CKRS/RRR", "110,113,128", "不得以少數 specialist 冒充全量；需 consumer receipt"),
        ("scope-authority-validator", "Scope authority CR-sha validator", "internal_capability", "ACTIVE_REQUIRED", "驗證 CR/授權檔與 digest", "AES/Main", "115,126,130", "必須 fail-closed；不得以自報取代"),
        ("trusted-full-scope-evidence", "Trusted full-scope evidence table", "internal_capability", "ACTIVE_REQUIRED", "註冊 bundle/runner sha 與 exact scope 證據", "AES/Main/Reviewer", "124,126,130", "不得漏列或降級 oracle"),
    ]
    for t in R12_EXTRA:
        d = dict(zip(["id", "name", "category", "disposition", "purpose", "consumer", "required_by", "anti_degradation_rule"], t))
        d["required_by"] = ",".join(canon_req_tokens(d["required_by"], d["id"]))
        d["source_refs"] = ["AES/AMBP/r12/TOOLCHAIN-COVERAGE.tsv"]
        d["aliases"] = []
        if d["id"] not in canonical:
            canonical[d["id"]] = d
            order.append(d["id"])

    # r12 disposition overrides: committed decisions must not be silently upgraded/reintroduced.
    DISPOSITION_OVERRIDES = {
        "mcp": "JIT_ON_DEMAND", "mineru": "JIT_ON_DEMAND", "spec-kit": "SUPPORT_ONLY",
        "superpowers": "SUPPORT_ONLY", "matt-pocock-skills": "SUPPORT_ONLY",
        "langgraph": "REJECTED", "langchain": "REJECTED", "llama-index": "REJECTED", "graphrag": "REJECTED",
        "raptor": "REJECTED", "dspy": "REJECTED", "openclaw": "REJECTED", "temporal": "REJECTED",
        "promptfoo": "SUPPORT_ONLY", "inspect-ai": "SUPPORT_ONLY", "deepeval": "SUPPORT_ONLY",
        "ragas": "SUPPORT_ONLY", "trulens": "SUPPORT_ONLY", "openssf-scorecard": "SUPPORT_ONLY",
    }
    for tid, disp in DISPOSITION_OVERRIDES.items():
        if tid in canonical:
            canonical[tid]["disposition"] = disp
    # Alias/rg visibility on canonical entries.
    if "ripgrep" in canonical and "rg 15.x" not in canonical["ripgrep"].get("aliases", []):
        canonical["ripgrep"]["aliases"] = list(dict.fromkeys(list(canonical["ripgrep"].get("aliases", [])) + ["rg", "rg 15.x"]))
    # Rebuild in stable canonical order (lane order, then hardcoded extras, then r12 extras).
    reg = [canonical[i] for i in order]

    # Normalize/validate every tool->requirement link; no lossy regex extraction or fallback.
    for d in reg:
        d["required_by"] = ",".join(canon_req_tokens(d.get("required_by", ""), d["id"]))
    # Every tool must bind at least one valid ADR rule.
    default_adr = {
        "ACTIVE_REQUIRED": "ADR-01；ADR-03；ADR-11",
        "JIT_ON_DEMAND": "ADR-11；ADR-21",
        "CANDIDATE_EVAL": "ADR-11；ADR-19；ADR-25",
        "REJECTED": "ADR-03；ADR-11；ADR-25",
        "SUPPORT_ONLY": "ADR-25；ADR-26",
        "NOT_APPLICABLE": "ADR-01；ADR-25",
    }
    for d in reg:
        if not re.search(r"ADR-\d+", str(d.get("anti_degradation_rule", ""))):
            extra = "ADR-01；ADR-03；ADR-29" if d.get("category") == "anti_pattern" else default_adr[d["disposition"]]
            d["anti_degradation_rule"] = (str(d.get("anti_degradation_rule", "")).strip("；") + "；" + extra).strip("；")
    # Final canonical duplicate/disposition-conflict assertion.
    def norm_ident(s: str) -> str:
        s = re.sub(r"^(T-|W-|X-)", "", str(s).strip(), flags=re.I)
        s = re.sub(r"\b\d+(?:\.\d+)*\b", "", s)
        return re.sub(r"[^a-z0-9]+", "", s.lower())
    ident_disp = {}
    for d in reg:
        for key in {norm_ident(d["id"]), norm_ident(d["name"])}:
            if key and key in ident_disp and ident_disp[key][1] != d["disposition"]:
                raise ValueError(f"alias disposition conflict: {ident_disp[key]} vs {(d['id'], d['disposition'])}")
            if key:
                ident_disp[key] = (d["id"], d["disposition"])
    if len({d["id"] for d in reg}) != len(reg):
        raise ValueError("duplicate canonical tool id after reconciliation")

    # Structured TRC/contract fields: target state is explicit; execution receipts remain pending.
    for d in reg:
        disp = d.get("disposition")
        active = disp in ("ACTIVE_REQUIRED", "JIT_ON_DEMAND", "CANDIDATE_EVAL")
        d["probe"] = "PENDING_V1_TRC_PROBE" if active else "NOT_APPLICABLE"
        d["probe_receipt"] = "PENDING_V1_EXECUTION" if active else "NOT_APPLICABLE"
        d["authorization"] = "V1_GRANT_OR_OWNER_CR_REQUIRED" if active else "NOT_APPLICABLE"
        d["rollback"] = "ROLLBACK_AND_PIN_REQUIRED_AT_TRC" if active else "NOT_APPLICABLE"
        d["version_pin"] = (d["name"] if d.get("category") == "mandatory_toolchain"
                            else ("PIN_REQUIRED_AT_TRC" if active else "NOT_APPLICABLE"))
        d["sha256"] = "PENDING_TRC_QUALIFICATION" if active else "NOT_APPLICABLE"
        d["license"] = "PENDING_LICENSE_REVIEW" if active else "NOT_APPLICABLE"
        d["consumer_receipt"] = "PENDING_ACTUAL_CONSUMER" if active else "NOT_APPLICABLE"
        d["trigger"] = ("MANDATORY_SCOPE" if disp == "ACTIVE_REQUIRED" else
                        "SBB_TRIGGER_AND_GRANT_REQUIRED" if disp in ("JIT_ON_DEMAND", "CANDIDATE_EVAL") else
                        "FAIL_CLOSED_NEGATIVE_TEST" if disp == "REJECTED" else "EVIDENCE_ONLY")
        d["expiry"] = "SUBJECT_OR_CR_CHANGE" if active else "NOT_APPLICABLE"
        if not d.get("source_refs"):
            d["source_refs"] = ["source/AES v1.0.0 全棧全域面微重構升級/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md"]
    dump(OUT / "TOOLCHAIN-REGISTRY.json", {
        "schema_version": 1,
        "kind": "AES_V1_TOOLCHAIN_REGISTRY",
        "status_rule": "ACTIVE_REQUIRED must never be downgraded; JIT_ON_DEMAND requires trigger+grant+consumer; CANDIDATE_EVAL requires SBB+authorization; REJECTED cannot be silently reintroduced",
        "tool_count": len(reg),
        "mandatory_toolchain_count": sum(1 for x in reg if x["disposition"] == "ACTIVE_REQUIRED" and x["category"] == "mandatory_toolchain"),
        "tools": reg,
        "not_covered": not_covered,
        "anti_degradation_rules": lane_anti_rules,
    })
    w(OUT / "TOOL-COVERAGE.md", "# Tool / Technology / Workflow Coverage & Anti-Degradation\n\n"
      f"- Registry: `TOOLCHAIN-REGISTRY.json` ({len(reg)} named items).\n"
      "- Mandatory toolchain: OpenSpec 2.4.1, mise 2026.12.14, REA 7.2.0, zizmor 1.33.1, Node 24.24.0, Python 3.11.9, pytest 9.1.1, Git 2.53.0. Required target: 8/8 qualified+consumed or CR replacement; **current v1 receipts: pending/absent (only r12 baseline evidence exists; not a v1 qualification claim)**.\n"
      "- JIT_ON_DEMAND: no preinstall; trigger + grant + probe + consumer receipt + rollback.\n"
      "- CANDIDATE_EVAL: SBB + scope + authorization + objective evaluation; never silently mandatory.\n"
      "- REJECTED anti-patterns are fail-closed negative tests.\n\n"
      "| ID | Name | Category | Disposition | Consumer | Req | Rule |\n|---|---|---|---|---|---|---|\n"
      + "\n".join(f"| {x['id']} | {x['name']} | {x['category']} | {x['disposition']} | {x['consumer']} | {x['required_by']} | {x['anti_degradation_rule']} |" for x in reg)
      + "\n\n## Explicit not-covered / OPEN rows\n\n"
      + "\n".join(f"- **{x.get('id','')}** — {x.get('scope','')}：{x.get('state','')}；{x.get('reason','')}（next: {x.get('next_gate','')}）" for x in not_covered))

    # ---- Master blueprint ----
    source_lines = "\n".join(f"- `{p}`" for p in core_docs)
    appendix = "\n".join(f"- `research/{d}/`" for d in research_dirs)
    status_line = (
        "**狀態**：`AMBP_AUTHORIZED_FOR_CONSTRUCTION`；Owner 已明確授權依本 r14 AMBP 進行全量施工"
        "（授權見 `OWNER-AUTHORIZATION-2026-12-23-r14-construction.md` 與 `../../checks/owner-construction-authorization.json`）；"
        "本包已完成 self-check（0 blocking）與 fresh 獨立 review ACCEPT"
        f"（sha256 `{review_sha}`）；runtime v1.0.0 與 Release 尚未實作，施工前仍依 ABAR/Grant/Lease/FSAR 分層與 P0 CR gates 取得正式收據。"
        if auth_ok else (
        "**狀態**：`AMBP_ADMITTED_READY_FOR_IMPLEMENTATION`；本包已完成 self-check（0 blocking）與 fresh 獨立 review ACCEPT"
        f"（sha256 `{review_sha}`），已從候選升格為可進入實作施工的 AMBP 定案（見 `IMPLEMENTATION-ENTRY.md`）；"
        "runtime v1.0.0 施工與 Release 尚未執行，仍須依 AMBP 進場 Grant/CR 取得真實驗收。"
        if review_ok else
        "**狀態**：`AMBP_R14_PENDING_FRESH_REVIEW`；在 `../../checks/final-gate.json` PASS 且 fresh independent review ACCEPT 前，不得宣稱 admitted／runtime 完成或 Release。")
    )
    master = f"""# AES v1.0.0 全棧完整正式版暨雙核心協同 — AMBP 微重構升級定案（`{sources['revision']}`）

> **法位**：本文件是 v1.0.0 AMBP 的主定案藍圖；canonical 行為規格為 `sources.json` 與 `openspec/changes/build-aes/specs/aes/spec.md`。本文件不得自行變更那些需求的含義。  
> {status_line}  
> **宣稱邊界**：本地證據 `TEST_ENV_ONLY`；`host_authenticity_verified=false`；FSAR `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`。v1 runtime 與 Release 尚未由本 AMBP 宣稱完成。

## 0. 執行摘要與最終決議

**ADOPT**：以 AES 0.11.0 控制面為基線，在不新增第四 runtime/第二 planner/第二 scheduler/第二 canonical writer 的前提下，微重構為 **一個 Native Codex 引擎 + 雙核心（AES-CKRS、PA-ASES）+ 三個功能外掛（CKRS、Blueprint Compiler、FDE Stack）+ 七個 JIT 能力 + 三成果 + 三收斂**。

**HOLD**：v1 runtime 施工與 Release 仍受真 P0 缺口阻塞。本 AMBP 不是把它們藏起來，而是把每一項轉成 active 工作要求、gate 與 negative test：版本/綁定真實性、RRR/ABAR 准入、唯一 Mission terminal、plan 失效擴散、SBB 雙消費者、AMBP 六 payload、pytest A1/A2、真 host、242 教程語義、AIKD 原始/NRTV、CEE held-out、真 install/readback/rollback。

**NO-SHRINK**：施工 LOOP 允許 R0→E→K/BC/FDE/CORE→Gate 分階段解鎖，但**最終必須全量落地** 18 R0 + 12 E + 12 K + 12 BC + 12 FDE + 12 CORE = **78 個具名工作包**，另有 11 個 Gate/Delivery tasks；不接受 MVP、sample、P0-only、後補或把必要義務變 optional。

## 1. 現況基線與真實缺口（來源導向）

- 基線：AES `0.11.0` / AMBP `2026.12.22-r12` / commit `6a11fa9870a674c336712f65616215bf11c6e196`；r13 前置 bundle digest `dc3d83e0bed291fe93b405e235cb722d661ab7967e57b780e88aa87518dfed69`；r12 FSAR 本地 ACCEPT 只覆蓋 r12 舊 subject（14 active + 92 inherited），不是 v1。
- 版本真相：mounted CKRS `0.7.0` vs AES product pin `0.6.0` 回 `BINDING_MISMATCH`；PA label `0.5.0/0.4.0` vs 本地 plugin-dist/ZIP bytes `0.4.0/0.2.0` 不一致；metadata cache 不是 runtime 升級證明。
- 准入缺陷：`RRR`／`ABAR` 無 profile/receipt/consumer；FSAR 不得借用；`.codex/agents` 只有 FSAR 角色。
- 終態缺陷：`RoundGuard.finish(ACCEPTED)` 存在繞過 `orchestrator.verify_accept(MISSION)` 成為第二 Mission terminal 的風險；missions 雙表須一致。
- 變更缺陷：plan revision 全量撤銷 tickets/grants/leases，但 reviewer/acceptance stale 狀態未持久化；需受影響 closure 或 CR 明文全域 fail-closed。
- 工具選型：SBB design consumer 與 FDE TRC consumer 未同 `decision_id/digest` 雙消費；六 payload bundle 與舊 reader 相容未全驗；dirty PA `compiler.py` 不 canonical。
- 驗收：`A1` 尾隨非摘要接受、`A2` 合法 decorated pytest summary 被拒；未取得真 host/provider/sandbox/subagent/worktree raw；CEE 缺 matched held-out；無真入口 install/readback/rollback。
- 語料：10 卷／4,683,839 bytes／137,106 行／242 SRC 已完成機械索引；**不是** 242 條語義採用 PASS；AIKD 原始 ZIP/NRTV/45 REQ/32 drift 仍未全證。

完整 pin 與 hash 見 `../../inputs/source-index.json`、`../../lanes/` 與各前序研究收據；原始文件位於 workspace `source/`（唯讀）。

## 2. Authority Stack 與衝突裁決

優先序：**Owner 最新明示 > `OWNER-AUTHORIZATION-2026-12-23-r14.md` > `sources.json`/OpenSpec > 本 MASTER-BLUEPRINT > research reports/AI 教程/模型建議（SUPPORT）**。

已裁決衝突：
1. **縮 scope vs 全量**：Owner 明確要求不可縮小/切片 → 採全量最終交付 + 分階段施工，拒絕 MVP/後補。
2. **常駐 Super-Agent vs thin control plane**：外部 HarnessTax/More Agents/研究藍圖均支持 thin Native-first；採 Thin Commander + JIT PLAN + 共用 Reviewer，拒絕第四 runtime/常駐 agent。
3. **AI 教程/模型建議法位**：只可 SUPPORT 或候選方法/schema；不得升格 Owner 明示；242 條需逐源 disposition，不得把機械計數當語義 PASS。
4. **研究 LIMITED vs 正式就緒**：保留 LIMITED 事實，本 AMBP 以 active closure tasks/gates 處理；不由文件自稱已關閉。
5. **r12 accepted vs v1**：r12 只作 lineage/回歸基線；v1 要 fresh subject、fresh review、fresh evidence。
6. **治理與交付**：保留 RRR/ABAR/FSAR、Grant/Lease、唯一 terminal 等必要閘門；不新增重複 registry、常駐角色或 daemon；以 bounded overhead metrics 檢查治理過重。

## 3. Owner 原始意圖、需求與目標

Owner 原始痛點：非工程背景單人 Owner 需要一套能從意圖/研究一路到可靠施工與交付的 AES 全棧系統；痛點包含 AI 假完成、需求漂移、研究證據不足、工具版本失真、施工超出 scope、自我審查、無界修復、歷史 bytes 被污染、無法遠端參照與復現。

目標（`sources.json` 完整 130 REQ）：
- **Research Readiness**：OIRP、CKRS/AIKD、來源/ACL/EvidenceSpan、RRR、完整 242 語義與缺口透明。
- **Blueprint Readiness**：共享 SBB、AMBP 2.0 四 PACK/六 payload/OpenSpec/Delta/雙向 trace、ABAR 12 軸、Owner CR/Grant。
- **Engineering Delivery**：Native Plan、single ACTIVE revision、Grant/Lease/Fence、RCA R0–R3、Execute/Assure/Deliver、TRC、七 JIT、Oracle/FSOC/FSAR、Mission Gate、真安裝/readback/rollback。
- **三收斂**：COST_LATENCY、BOUNDED_REPAIR、ARCHITECTURE_COMPLEXITY；缺測=null/NOT_MEASURED；CEE 描述性、不作 superiority gate。

不可破壞的不變量：單一 Owner/Main writer；無第四 runtime；歷史 bytes/tags/evidence 唯讀；三層 review 分離；唯一 terminal；effect exactly-once/reconcile；3 rounds/2 strategies/3 children；resume 不重置；全量不縮水；邊界誠實；憑證不外洩；0 blocking 才交付。

## 4. 目標架構（唯一權威）

```text
Owner (單一)
  └─ Native Codex：Goal / Plan / TASKS / subagent / worktree / resume / sandbox / auto-review
       └─ AES 1.0 thin control plane（唯一 mission/activation/grant/lease/effect/acceptance）
            ├─ PA Blueprint Compiler：OIRP → SBB → AMBP 2.0 → OpenSpec → ABAR
            ├─ PA FDE Stack：RCA Specialist → Execute → Assure → Deliver
            ├─ AES-CKRS：Knowledge Search / AIKD / Adaptive Research / Evidence / RRR
            └─ JIT Harness 7 + TRC + Oracle/FSOC + EDL/CEE + Evidence/Readback
```

**唯一權威關係**：Main 是唯一 canonical writer 與 effect 授權決策者；所有子代理在授權/互斥 write scope 工作或只讀；Reviewer 只讀、fresh、無修補/terminal 權；工具只是被 TRC 管制的 consumer，不具狀態主權。

## 5. 完整施工範圍（不可縮減）

| 類別 | 工作包 | 任務 IDs | 義務摘要 |
|---|---|---|---|
| R0 | R0-01..18 | T120..T137 | 來源/意圖/現況/host 矩陣、Native overlap、stage graph、CKRS/AIKD、知識、OIRP/AMBP、SBB、FDE、RCA、JIT、prefab、Oracle/FSOC、242 教程、CEE、單一 R0 報告 |
| E | E01..E12 | T138..T149 | baseline/migration、Thin Commander、Native Plan/Review、shared knowledge、CKRS/AIKD、Compiler/AMBP、SBB/Tool、FDE、RCA/recovery、Prefab/RSI、Native E2E/full regression、Packaging/Release |
| K | K01..K12 | T150..T161 | CKRS 版本矩陣、CEE raw、AIKD 義務、corpus 覆蓋、retrieval/ACL、Context、JIT state、Prefab、claim ledger、RCA handoff、同 digest consumer、research handoff/fresh RRR |
| BC | BC01..BC12 | T162..T173 | Compiler 能力/版本、單一主權、mandatory atoms、CKRS/RRR、SBB 兩消費、六 payload/Delta、雙向 trace、JIT context/skills、prefab、CEE、審查分層、canonical handoff |
| FDE | FDE-01..12 | T174..T185 | FDE source map、Native overlap、RCA、effect/crash、Task Harness、TRC、Execute、Assure A1/A2、review handoff、Deliver/install/rollback、prefab/CEE、FDE handoff |
| CORE | CORE-01..12 | T186..T197 | Authority、Native overlap、lifecycle/sole terminal、plan boundary、host qualification、RRR、ABAR、FSAR/task、JIT composition、recovery/invalidation、CEE/convergence、global handoff |
| Gate | G00..G09/FINAL | T198..T208 | baseline、source/R0、architecture、compile、destructive audit、remediation、fresh review、Native E2E、release/readback、cleanup/handoff |

總計：**130 REQ / 208 DAG / 228 AC / 89 workstream rows（78 工作包 + 11 gate）**。`WORKSTREAMS.tsv`、`dag.tsv`、`acceptance/cases.tsv` 為機器清單；任何階段不得只取其中一子集當最終。

## 6. 核心工作流與契約

### 6.1 Stage Admission / Review
`Owner/Intent → OIRP → CKRS R0 → RRR → AMBP 2.0 Compile → ABAR 12 軸 → Owner CR/Grant → Plan/Lease → Execute/Effect → Oracle/Assure → FSAR → Mission E2E → Deliver/Readback`

- RRR/ABAR/FSAR 共用 Native Reviewer 能力但**獨立 profile/收據**；fresh context、read-only、不得自我修補、不得 terminal；review root 必須在 candidate subject/digest 上。
- ABAR 12 軸：來源/法位、Owner 意圖、現況/RCA、範圍非縮水、需求/驗收雙向、架構/主權、工具/SBB/TRC、安全/邊界、施工可行性、測試/負例、治理/收斂、交付/rollback。
- review 後的任何 in-subject 變更使舊 digest 失效；對 plan/source/scope 變更，必須持久化 stale/invalidated 並重跑受影響階段。

### 6.2 唯一 terminal 與 plan lifecycle
只有 `orchestrator.verify_accept(MISSION)` 可寫 Mission ACCEPTED。RoundGuard、Reviewer、子代理、工具與文件不能寫 terminal；RoundGuard.finish(ACCEPTED) 必被 guard 拒絕或導向 orchestrator。Plan revision 使用 CAS（expected_revision/base_digest），同 mission 只能一個 ACTIVE；修改必須回報 invalidated tasks/tickets/grants/leases/reviews/acceptance，保留 applied effects，UNKNOWN 先 reconcile；resume 不重置回合/策略/UNKNOWN。

### 6.3 共享 SBB → AMBP → TRC
一份 SBB Decision Record 須有 `decision_id`、`output_digest`、候選集合/ disposition/fit-gap/why-reject、版本/freshness/expiry、consumer；Compiler 的 PACK03/04 與 FDE Execute/TRC 必須讀到同 digest 的決策；工具安裝前必須有授權/scope/probe/consumer receipt/rollback。任何必要工具不得降級為 optional 或以別名/fixture 代替。

### 6.4 AMBP 2.0 與六 payload
Canonical Blueprint Compiler 輸出四 PACK、`dag.tsv`、`discovery.json`；bundle schema_version=1、`scope_state=OPEN`、member sha/digest 自洽、所有 ref 非空；CREATE/COMPILE/REVISE、Delta/影響案例、RCA 重編、向後匯入、雙向 traceability 零孤兒；不得另造第二行為規格或第二 DAG SSOT。

### 6.5 CKRS / AIKD / 教程
- 來源/ACL/版本/locator/EvidenceSpan；raw→structure→semantics→JIT；負面發現保留；檢索路由/失敗降級可驗。
- AI 教程 10 卷 242 SRC：只 SUPPORT/候選，逐源 semantic disposition 未完成前不得 PASS；`LIMITED` 如實保留。
- AIKD 原始 ZIP/NRTV/45 REQ/32 drift 是 active obligation；部分 runtime 不等於語義替代。

### 6.6 FDE Execute/Assure/Deliver
- Execute：Grant/Lease/Fence + current plan/subject；effect_id 穩定；NOT_APPLIED 一次重試；UNKNOWN reconcile；crash-window recovery 正反例；子代理/worktree 隔離。
- Assure：Oracle Lock、九道硬閘、exact case-outcome、metric schema 分離、fresh review；修正 A1/A2 pytest parser 並保留 approved summary 全部 token；部分 checks 不作 complete。
- Deliver：真封裝/入口 install/readback/LKG/rollback/SHA256SUMS/remote readback；缺真安裝不宣稱 delivered/released。
- RCA：R0–R3 證據主導、反證/UNKNOWN、同根因≤2 策略、總 3 rounds。

### 6.7 JIT 七能力
Context、Skill、Harness、Trajectory、Tool Realization、Verification、Evolution；每 task 的 exact-set、trigger_basis、INVOKED/NOT_TRIGGERED/BLOCKED/SKIPPED_BY_POLICY、consumer/consumption_ref/digest；漸進揭露、預算；verified prefab 需版本/expiry/positive-negative replay/consumer，不得一次成功通用；不得以 JIT 取代 Native scheduler 或無界演化。

### 6.8 工具/技術/選型/工作流/開源 registry
`TOOLCHAIN-REGISTRY.json` 逐項 named、disposition、consumer、required_by、probe/consumer/授權/rollback 與 anti-degradation rule；8 個 mandatory toolchain 不得降級；JIT_ON_DEMAND 未觸發/未授權不預裝；CANDIDATE 需 SBB+評測；REJECTED anti-pattern 必須有 negative test。完整表見 `TOOL-COVERAGE.md`。

### 6.9 治理、CEE 與安全
- 單一 CR namespace/crosswalk、Owner 決策、影響分析；不改 GitHub ruleset/required checks；CEE 固定 DESCRIPTIVE_ONLY；作品授權/外部評測/J5/宿主簽章非阻斷可選。
- 治理重量不得壓過交付：無新 runtime/daemon；共享 Reviewer；overhead 度量與回滚。
- 憑證只在記憶體，不在 log/argv/repo/artifact；secret scan 0 findings；least privilege；依賴版本/sha/SBOM/rollback。

## 7. 施工計畫（JIT + HARNESS + LOOP + 動態 DAG）

1. **S0 baseline**：讀 `AGENTS.md`、r12 sources、full scope、CR、6 組 R0；固定 baseline/source index；不可改原上游。
2. **S1 research consolidation**：R0-01..18 + K/BC/FDE/CORE 中研究包；按 ready 動態解鎖；缺真 raw 即 `LIMITED`，O4 gap 時加 O1b/O3b 節點。
3. **S2 design freeze**：完成架構/契約/角色/tool registry/78 工作包 no-shrink gate；不得在 gate 前施工。
4. **S3 compile**：以 Blueprint Compiler canonical 流程編譯 130 REQ/208 DAG/228 AC/六 payload/OpenSpec；目標版本 0.5.0 的 live source/tree/tests/ZIP 尚未全證，依 CR-V1-01/02 保留為 open P0，本 AMBP 用現有已掛載 compiler 產生候選 bundle 並記錄版本邊界。
5. **S4 audit**：跑全部 13 類自檢：destructive-gap、source-reverse、integration-regression、drift、requirements-coverage、tool-coverage-anti-degradation、feasibility、single-owner、native-e2e-autonomy、unattended-resume、internal-conflict、blocker-linkage、governance-weight。
6. **S5 repair loop**：`Detect → RCA → Patch → Recompile → Negative + Regression → Recheck`；blocking 必須修補或 HOLD；每種根因最多 2 策略、總 3 rounds、resume 不重置。
7. **S6 fresh review**：以 immutable snapshot、outside anchor、fresh context 做 ABAR/FSAR 分層審查；作者不得自審；0 blocking。
8. **S7 blueprint E2E drill**：以 `blueprint-e2e-drill` 做結構演練（非真 runtime E2E）；真正的 Native Plan→Grant/Lease→effect→Assure→orchestrator.verify_accept(MISSION)→idempotent read/verify 屬 DAG G07，必須在 E01–E12 全量施工完成後執行；真 raw 缺失即明示 LOCAL/LIMITED，不得偽造。
9. **S8 deliver**：manifest、secret scan、clean install/readback/rollback、GitHub branch/commit/release/readback、Owner handoff。

失敗路由見 `../../PLAN.md` 與 `../../checks/task-ledger.json`；不允許固定 barrier 假等待、無界重試、繞過 grant 直接寫 state、或把未跑項目標 DONE。

## 8. 自檢、修補與驗收閘門（詳見 `../../checks/`）

必須全部有機器讀數與正反例，結果以報告為準：
1. `destructive-gap-tests.json`：破壞性缺漏/負例（缺 payload/digest 篡改/orphan/cycle/scope shrink/optional 降級/self-auth/second terminal/stale review）。
2. `source-reverse.json`：所有核心/子域/教程來源與研究包反向可追，未覆蓋列入 backlog。
3. `integration-regression.json`：r12 106 REQ/119 DAG/177 AC 精確保留；v1 130/208/228 一致；bundle/OpenSpec/blueprint 同步。
4. `drift.json`：版本/計數/邊界/禁止主張無漂移；r12 不冒充 v1。
5. `requirements-coverage.json`：24 新 REQ 每個有來源、DAG、AC 正反、workstream；無孤兒。
6. `tool-coverage-anti-degradation.json`：所有 named 工具/技術/工作流/開源有 disposition；mandatory 無降級。
7. `feasibility.json`：DAG acyclic、scope 可寫、閘門/round/策略/UNKNOWN 邊界完整。
8. `single-owner.json`：Main 唯一 writer、Reviewer 無 terminal、No fourth runtime。
9. `native-e2e-autonomy.json` / `unattended-resume.json`：Goal/Plan/TASKS/DAG/Grant/Effect/Resume 規則、3 rounds/2 strategies、idempotence、UNKNOWN reconcile。
10. `internal-conflict.json`、`blocker-linkage.json`、`governance-weight.json`：矛盾=0、CR/gap 全有 linked REQ/gate/owner/closure、runtime=0 與 overhead 指標在界內。
11. `final-gate.json`：所有 structural checks 0 blocking、checker negative receipt 綁定當前 `run_checks.py` sha、fresh independent review schema 完整且綁定 bundle/content/sources digest；若任何 false → `FAIL_CLOSED`。交付 manifest/SHA256SUMS/remote readback 由交付後 `../../delivery/readback-verification.json` 另行 fail-closed 驗證，不由 final-gate 冒充。

自檢通過後仍不可自稱正式 Release；需由 Owner 依真實驗收結果 release。

## 9. CR_OPEN、風險與誠實邊界

完整 20 條 CR 見 `governance/CR-REGISTER.md`。重點 P0：CR-V1-01/02（版本/live binding）、03（RRR/ABAR）、04（唯一 terminal）、05（invalidation/resume）、06（真 host raw）、07（SBB 雙消費）、08（六 payload/legacy）、09（pytest A1/A2）、10/11/12（242 語義、AIKD raw/NRTV、QMD/ACL）、13（CEE telemetry）、14（prefab）、15（install/rollback/readback）、19（tool anti-degradation）、20（remote readback/release grant）。P1：16/17/18。

**本研究已實際做到**：來源 hash/盤點、6 組 R0 研究收斂整合、130 REQ/208 DAG/228 AC AMBP 生成、Blueprint Compiler 編譯/validate、自檢與負例演練、交付上傳（若 readback 成功）。**未做到**：runtime v1.0.0 實作、242 逐源語義、AIKD 原始/NRTV、真 host/provider attestation、匹配 CEE、真入口 install/rollback、v1 Release。不得把前者說成後者。

外部獨立評測、J5/宿主簽章、作品授權為非阻斷可選；本地一切收據 `TEST_ENV_ONLY`；`host_authenticity_verified=false`；FSAR 獨立性 `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`。

## 10. 來源清單與反向覆蓋

### 核心藍圖、研究計劃與討論（全部唯讀納入）
{source_lines}

來源索引範圍註記：`../../inputs/source-index.json` 的 354 個檔案僅覆蓋 8 個已宣告 roots（`source/AES v1.0.0 全棧全域面微重構升級`、`source/AI教程_1208` 與 6 組前序研究 packs），不是整個 workspace 的完整檔案清單，也不把未列入的檔案宣稱為已索引。

### 六組前序 R0 研究收斂包（跨 SESSION）
{appendix}

### 來源反向規則
每個核心文件至少映射到 PACK02/03/04、R0/DAG 或 lane report；教程 SRC 逐源 disposition 未完成者明列 OPEN，不由 242 機械索引推論語義 PASS；子域藍圖之間的衝突以 Owner/sources 為上位裁決並保留於 `sources.json`、`governance/CR-REGISTER.md`、`../../lanes/`。

## 11. 結案定義與下一步
**交付完成**：本 AMBP 130 REQ/208 DAG/228 AC/78 workstreams 通過結構/負例/覆蓋/防降級/可行性/治理檢查；bundle 可獨立 validate；fresh Review ACCEPT；E2E/readback 實證；GitHub 遠端 readback 一致。
**實作施工入口**：Owner CR + ABAR + AES Grant 後，Main 依 `WORKSTREAMS.tsv`/`dag.tsv` 全量施工；任何只取 R0/K/BC/FDE/CORE 一部分的提案必須拒絕；施工完成以 `orchestrator.verify_accept(MISSION)` + fresh FSAR + real install/rollback/readback 為唯一終態。

## 12. r14 審查修補註記（相對 r13）
- 保留 r13 全量 130 REQ / 208 DAG / 228 AC / 78 具名工作包 + 11 gates / 229 tools / 20 CR；不刪除、不降級、不切片。
- `acceptance/cases.tsv` 額外攜帶 r12 原 `phase`/`status` 欄位；v1 新 AC 標 `PLANNED_V1`，不冒充已測試。
- destructive-gap 改用真實 validator 負例（非 synthetic label）；final-gate 加嚴 fresh review schema/axes/evidence/claim_boundary/revision 綁定；保存 checker negative generator。
"""
    w(OUT / "MASTER-BLUEPRINT.md", master)
    print(json.dumps({"master": str(OUT / "MASTER-BLUEPRINT.md"), "bundle_digest": bundle["bundle_digest"],
                      "tools": len(reg), "core_sources": len(core_docs), "cr": len(cr_rows)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
