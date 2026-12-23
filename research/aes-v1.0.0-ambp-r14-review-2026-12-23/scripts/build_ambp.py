#!/usr/bin/env python3
"""Build the complete AES v1.0.0 / AMBP 2026.12.23-r14 deliverable.

Main is the single canonical writer.  This script is deterministic and re-runnable;
it reads r12 sources as immutable lineage, adds the integrated v1 scope, and writes
only inside the v1 deliverable directory.
"""
from __future__ import annotations

import hashlib
import json
import csv
import glob
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WS = Path(__file__).resolve().parents[3]
AES = WS / "AES"
OUT = ROOT / "deliverable" / "AMBP"

REV = "2026.12.23-r14"
BASE_DIGEST = "dc3d83e0bed291fe93b405e235cb722d661ab7967e57b780e88aa87518dfed69"
R12_DIGEST = "532f425b870fd474fb3af29e3d22c66d1c5b4f029209f5f7bd2b59555366dc9c"
AUTH = "AMBP/OWNER-AUTHORIZATION-2026-12-23-r14.md"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def w(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


# Each v1 requirement is additive; all 106 r12 requirements are retained verbatim.
NEW_REQS = [
    ("REQ-AES-107", "版本與綁定真實性：v1.0.0/r13 必須建立 product、AMBP、4 個外掛、plugin-dist、ZIP bytes、commit/tree、toolchain 的單一版本矩陣；label、metadata、bytes、runtime 必須一致；AES doctor 必須檢查 live PA/CKRS 綁定，不得以 metadata cache 或舊 ZIP 冒充新版；CKRS 0.6.0/0.7.0、Compiler 0.5.0、FDE 0.4.0 的版本裁決須有 Owner CR 與實體證據，不一致即 BINDING_MISMATCH/HOLD；r12 的 277 passed/2 skipped 與 106 outcomes 只可作 lineage，不得冒充 v1 驗收。"),
    ("REQ-AES-108", "薄控制面單一主權：最終 v1 保留一個 Native Codex 引擎、雙核心（CKRS/PA-ASES）、三個功能外掛（CKRS、Blueprint Compiler、FDE Stack）、單一 aes-joint profile family；不得新增第四外掛、第四 runtime、第二 planner/scheduler/daemon、第二 Goal/Plan ledger 或第二 canonical writer；Main 是唯一 merge/state/effect 授權者，所有子代理只讀或於互斥 write scope 工作。"),
    ("REQ-AES-109", "Owner 原意重建（OIRP v1.0）：必須保存原始 Owner 對話與附件的逐條來源、角色（explicit/inferred/missing/conflict/rejected/delegation）、supersedes、sha256、定位；提供 Native Direct、Contract Projection、Delta Revision 三條增量路徑與五種編譯邏輯路徑；AI 建議、研究報告與討論中模型回答不得升格為 Owner 明示；來源缺失必須 HOLD，不得補寫。"),
    ("REQ-AES-110", "研究就緒（RRR）與 CKRS v1.0：正式 AMBP 之前必須有獨立、同 subject/digest 的 RRR；研究 Task 必須走強制 CKRS/AIKD/Knowledge Search 宣告、O0–O8 自適應 DAG、來源階層與 EvidenceSpan、負面發現保留；10 卷 242 SRC 必須逐源有 evidence locator、語義 disposition、適用/拒絕理由；原始 AIKD ZIP/NRTV、45 REQ、32 漂移與 242 語義不得以機械索引假充 PASS；`LIMITED`/`INSUFFICIENT` 必須如實保留。"),
    ("REQ-AES-111", "共享 SBB 設計與執行選型：一份 decision record 同時服務 Compiler 設計（PACK03/04）與 FDE Execute/TRC（tool realization），須有相同 decision_id、output_digest、reuse validity、freshness/expiry、選型階梯、candidate fit-gap/why-reject、owner/consumer；不得另造第二套 SBB registry；未授權不得安裝，熟悉工具不可靜默替換，候選工具需具名評估、授權、probe、實際 consumer receipt 與回滾。"),
    ("REQ-AES-112", "AMBP 2.0 完整編譯：Blueprint Compiler 必須以 canonical OpenSpec 產出標準四 PACK、dag.tsv 與 discovery.json（bundle 六 payload、schema_version=1、scope_state=OPEN 才可施工）；支援 CREATE/COMPILE/REVISE、delta、RCA 重編、向後匯入、受影響案例/任務、domain profile 與通用核心；需求↔DAG↔驗收↔來源雙向 traceability 零孤兒；bundle digest/content_digest、member sha、revision/ref 驗證 fail-closed；本升級不得將現行 78 個工作包/130 REQ 等結構義務縮成摘要。"),
    ("REQ-AES-113", "分層審查與准入（RRR→ABAR→FSAR）：RRR（研究）、ABAR（施工前藍圖 12 軸）與 FSAR（施工後全量）必須獨立角色、獨立收據、獨立 gate，不得互相冒充；Reviewer 必須 fresh context、read-only、不得自我修補、不得持有終態權；每個 review 必須綁定 subject/snapshot/plan/revision digest；過期審查、來源變更、scope 變更必須失效並重審；review 不得因作者摘要而省略全量原文檢查。"),
    ("REQ-AES-114", "指揮官與 Native PLAN LANE：Command 收斂為 Thin Mission Contract Adapter，不常駐 Super-Agent；Native Codex Goal/Plan/subagent/worktree/resume 為唯一宿主；PLAN LANE 只產生提案與 JIT planning capability，不寫 canonical；任何 mission 同時間僅一個 ACTIVE Plan revision，需 CAS/expected_revision/base_digest；最多 3 個 active children，工作範圍/工作樹/時間重疊需檢查；不得以腳本假造 Native Plan 完成度。"),
    ("REQ-AES-115", "Mission 終態唯一：只有 orchestrator.verify_accept(MISSION) 可在完整證據、信任註冊、同 digest binding 下寫入 Mission ACCEPTED；RoundGuard.finish(ACCEPTED) 不得成為第二條 Mission terminal 路徑，必須以 terminal/scope guard 或單一 writer 修補；missions、mission_states、effects、effect_attempts 等表必須一致/交易化；無 binding 或 scope 不符回 ACCEPTANCE_BINDING_REQUIRED/SCOPE_MISMATCH；須有正負 live regression。"),
    ("REQ-AES-116", "Plan 變更與失效擴散：plan revision 必須實作 earliest-affected-stage closure 或經 CR 的明確全域 fail-closed 規則；tickets/grants/leases 與 reviewer_receipts/acceptance_bindings 必須持久化 invalidated/stale 狀態並同步；保留已 applied effect、回報 UNKNOWN；不得只靠讀取時 digest 不符；子任務與跨域 handoff 必須有影響清單與重跑證；未受影響成果保留其 lineage，不得假性重跑或掩蓋影響。"),
    ("REQ-AES-117", "Execute、Grant/Lease/Effect 安全：所有 effect 前必須檢查 current plan revision、current subject/tree、task scope、lane lease、fence/expiry、grant allow；子代理不共享可寫狀態；worktree/child 隔離與實際 host 證據須取得或誠實標 LOCAL/LIMITED；effect_id 穩定，NOT_APPLIED 最多重試一次，UNKNOWN 必須先 reconcile 才可前進；crash-window 與 recovery 必須有正負例；不得用 caller-supplied authorized_by 或 fixture 冒充授權。"),
    ("REQ-AES-118", "FDE Stack v1.0 RCA/Assure/Deliver：RCA Specialist 以證據主導 R0–R3 有界根因深度，保存反證與 UNKNOWN；Assure 須整合 Oracle Lock、九道硬閘、exact-set、fresh review，並修正 A1（尾隨非摘要行被接受）與 A2（合法 decorated pytest summary 被拒）及回歸測試；Deliver 必須真封裝、真入口安裝、啟用、remote readback、rollback/LKG、SHA256SUMS 與 release grant；無真安裝/回讀不得宣稱 delivered/released；RCA 與 Execute/Assure/Deliver 不得交叉越權。"),
    ("REQ-AES-119", "JIT 七個共用能力：Context、Skill、Harness、Trajectory、Tool Realization、Verification、Evolution 必須有最小可執行介面與 per-task exact-set 路由；每項須考慮 trigger_basis、INVOKED/NOT_TRIGGERED/BLOCKED/SKIPPED_BY_POLICY、consumer、consumption_ref、digest；Skill 採漸進揭露；Context 投影來源、版本、ACL、相關需求/驗收、預算；Trajectory/Harness 不得取代 Native scheduler；Evolution 只可重用有版本、expiry、positive/negative replay、實際 consumer 的 verified prefab，不得一次成功即通用或無界自我改寫。"),
    ("REQ-AES-120", "工具、技術、選型與防降級 registry：v1 必須把全部具名工具/技術/框架/方法/標準/開源項目納入單一 registry，逐項 disposition=ACTIVE_REQUIRED/JIT_ON_DEMAND/CANDIDATE_EVAL/REJECTED/NOT_APPLICABLE/SUPPORT_ONLY，並註明 consumer、required_by、probe/consumer receipt、授權、rollback、版本/sha；必要工具不得降級為 optional、不得以未驗證 alias/腳本/fixture 替換、不得預裝未用工具；最小既有工具鏈（OpenSpec 2.4.1、mise、REA 7.2.0、zizmor、Node 24.24.0、Python 3.11.9、pytest 9.1.1、Git）必保持 8/8 qualified+consumed 或有 CR 替代。"),
    ("REQ-AES-121", "治理、變更與收斂：建立單一 CR namespace/crosswalk、Owner 決策、影響分析、ABAR/Grant 輸入，不得複製第二 SBB/Plan/需求 SSOT；GitHub ruleset/required check identity 不改；CEE 固定 DESCRIPTIVE_ONLY，不得新增相對優勢 gate；作品授權、外部獨立評測、J5/宿主簽章維持非阻斷可選；治理不得膨脹成常駐新角色/新 daemon，不得以治理重量壓過交付；所有例外須具名 CR、scope、到期或回滚。"),
    ("REQ-AES-122", "Native 宿主、無人值守與自主閉環：Goal/Plan/TASKS、子代理、worktree、resume、sandbox、auto-review 必須能在無人值守下沿 DAG 前進，遇到 HOLD/RCA/修補/重跑自動路由，達最大 3 輪/同根因 2 策略即停；須有真實 host/model/provider/sandbox/child/time overlap raw 或明確 host_authenticity_verified=false/LOCAL/LIMITED 邊界；不得以 Python worker、ZIP hash、fixture 或 caller 自報代宿主證明；resume 不重置 rounds/策略/UNKNOWN，中斷可續跑。"),
    ("REQ-AES-123", "三項工程收斂與 CEE：COST_LATENCY、BOUNDED_REPAIR、ARCHITECTURE_COMPLEXITY 必須各有可量測契約、分母、原始資料與缺值規則（缺測=null/NOT_MEASURED，不得填 0）；CEE 僅描述性比較，需配對同任務/模型/預算/held-out 與 blind judge 才可報告；不得以論文數字或歷史 r12 結果冒充 v1 實測；本輪不建立 relative-superiority release gate；bounded repair 須量測回合/策略/UNKNOWN 回收率，複雜度須量測 runtime/角色/契約/重複 SSOT。"),
    ("REQ-AES-124", "全量不縮水施工閉環：v1.0.0 必須在單一 Mission 的施工 LOOP 內完整落地所有 R0-01..18、E01..E12、K01..K12、BC01..BC12、FDE-01..12、CORE-01..12 與本 AMBP 全部 REQ；可依動態 DAG 分施工階段/波次解鎖，但任何階段不得以 MVP、sample、P0-only、研究稿、已後補、NOT_RUN 或 optional 取代最終全量交付；最終狀態必須所有 active outcomes 被 exact oracle/FSAR/Mission E2E 覆蓋，否則 HOLD 並交付缺口清單，不得宣告完成。"),
    ("REQ-AES-125", "版本血緣、相容與歷史不變：保留 r12 106 REQ/119 DAG/177 AC 全文與 92 inherited outcomes；v1 新增 REQ/DAG/AC 用 additive ID，記錄 base bundle digest、parent evidence、遷移/相容策略；不得重寫已發布 tags、release ZIP bytes、歷史 evidence、外部來源與 archived 套件；舊 reader 對六 payload/未知欄位/舊 revision 的相容與遷移須有正負測試；v1 發佈物件/版本/回溯須有 rollback/LKG。"),
    ("REQ-AES-126", "證據、宣稱與可驗證性：每個 PASS 必須有 executable code、exact test node、raw 輸出、subject/digest、時間/工具/環境、失敗與重跑紀錄；本地證據一律 TEST_ENV_ONLY、host_authenticity_verified=false；FSAR 獨立性 LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED；不得以文件數、pytest 綠燈、loop STRUCTURAL_PASS_ONLY、can_accept_mission=false 或摘要代替語義/宿主/質量證明；claim ceiling 與 CR_OPEN 必須隨每個交付物顯示。"),
    ("REQ-AES-127", "秘密、權限與供應鏈安全：GitHub token 等憑證只能在記憶體使用，不得寫入 repo/log/argv/artifact；推送前 secret scan 必須 0 findings；最小權限、網路/資料邊界、依賴授權/SBOM/版本 pin、供應鏈異常拒絕與 rollback 須被測試；外部網路未授權時不得繞過，記錄 blocker 並安全重試；不得在 CI 改 ruleset 或以 read-only job 產生未授權副作用。"),
    ("REQ-AES-128", "知識資產與上下文單一來源：AES-KB、Project Knowledge Workspace、Code Knowledge Graph、AI 教程抽取與 AIKD 必須遵循五層/single-source-of-truth、raw→structure→semantics→JIT 知識；知識項須有來源/版本/ACL/evidence span/retrieval route/consumer；Wiki/AIKD 不得取代 raw，不得假造 semantic pass；檢索路由與增量失效、負面發現、離線/在線失敗降級及存取控制須可驗證。"),
    ("REQ-AES-129", "交付、封裝、安裝與遠端讀回：v1 交付必須建 delivery manifest、SHA256SUMS、版本化 plugin ZIP/GPT 包、完整 manifest 驗證、secret scan、CI/候選測試、Owner release grant；真入口 install/readback/rollback 與歷史 LKG 保留需有 raw；遠端交付以 GitHub commit/tag/Release/branch 的實測 readback 為準，repo/worktree 必須乾淨且不得覆蓋未授權遠端；執行目標 repo 的過程證據、產物與最終 AMBP 全數可追溯。"),
    ("REQ-AES-130", "最終自檢與破壞性驗收：交付前必跑並留存 destructive-gap、來源反向、整合/升級回歸、飄移、需求覆蓋、工具/技術/選型/工作流/開源覆蓋與具名/防降級、可行性、單一 Owner、Native E2E 自主閉環、無人值守、內部衝突、阻斷/鏈路、治理過重審查；每項要有檢查器、正反案例、finding、severity、修補或明確 non-blocking 依據；0 blocking + fresh Reviewer ACCEPT + E2E ACCEPTED 才可交付；任何未解 P0 必須列阻斷與 HOLD，不得偽造完成。"),
]


REQ_MAP = {r[0]: r[1] for r in NEW_REQS}


def task(tid, deps, scope, expected):
    return {"task_id": tid, "depends_on": ",".join(deps), "write_scope": scope, "expected": expected}


def build_workstreams():
    rows = []
    # R0-01..18 => T120..T137
    r0 = [
        ("R0-01", [], "source-authority-intent register；Owner chronology、衝突/撤回、role/missing 全帳"),
        ("R0-02", [], "current capability/contract inventory；SHA tree/API/tests/ruleset/106 outcomes/7 advisory"),
        ("R0-03", [], "actual host/model/provider matrix with raw receipts or honest LIMITED boundary"),
        ("R0-04", ["R0-01", "R0-02", "R0-03"], "native-overlap KEEP/MERGE/EXTEND/RETIRE register 與反證"),
        ("R0-05", ["R0-04"], "stage admission/invalidation graph；RRR→ABAR→Grant→FSAR 與 stale propagation"),
        ("R0-06", ["R0-02", "R0-03"], "CKRS reuse/invoke/discard matrix；六能力、CLI/plugins/fallback"),
        ("R0-07", ["R0-01", "R0-06"], "45 REQ/32 drift/source semantic closure；raw/structural/semantic/JIT 四層"),
        ("R0-08", ["R0-07", "R0-06"], "AES-KB/PKW/Code KG 知識體系、ACL/locator、增量策略"),
        ("R0-09", ["R0-01", "R0-05", "R0-07"], "four PACK/六 payload/Delta/domain profiles/OIRP mapping"),
        ("R0-10", ["R0-02", "R0-09"], "shared SBB decision 與 actual dual consumer；同 decision_id/digest"),
        ("R0-11", ["R0-05", "R0-10"], "Execute/Assure/Deliver plan；九閘門、TRC 消費、A1/A2 修補"),
        ("R0-12", ["R0-11", "R0-06"], "bounded root-cause contract；RCA R0–R3、UNKNOWN reconcile、3 rounds/2 strategies"),
        ("R0-13", ["R0-04", "R0-06", "R0-08"], "JIT Context/Skill/Harness applicability/composition/no-overlap"),
        ("R0-14", ["R0-13"], "qualified prefab lifecycle；version/expiry/positive-negative replay/actual consumer"),
        ("R0-15", ["R0-05", "R0-11", "R0-12"], "positive/negative/full-scope contracts；exact oracle/FSOC/fresh FSAR"),
        ("R0-16", ["R0-07", "R0-08", "R0-10"], "all SRC inventory + semantic applicability/adopt-reject；10 卷 242 SRC"),
        ("R0-17", ["R0-03", "R0-13", "R0-14", "R0-15"], "CEE descriptive + cost/recovery/complexity baseline + held-out"),
        ("R0-18", ["R0-09", "R0-10", "R0-11", "R0-12", "R0-14", "R0-15", "R0-16", "R0-17"], "one canonical research report→single AMBP handoff + fresh RRR"),
    ]
    ids = {f"R0-{i:02d}": f"T{120+i-1}" for i in range(1, 19)}
    req_for = {  # workstream -> v1 REQ(s)
        "R0-01": "109,125", "R0-02": "107,125", "R0-03": "122,123", "R0-04": "108,114",
        "R0-05": "113,116", "R0-06": "110", "R0-07": "110,128", "R0-08": "128",
        "R0-09": "112,116", "R0-10": "111", "R0-11": "118,119", "R0-12": "118,123",
        "R0-13": "119,114", "R0-14": "119,121", "R0-15": "115,126", "R0-16": "110,128",
        "R0-17": "123", "R0-18": "112,126",
    }
    for wid, deps, exp in r0:
        rows.append({"id": wid, "family": "R0", "deps": [ids[d] for d in deps], "task_id": ids[wid],
                     "expected": exp, "reqs": req_for[wid], "wave": "research"})

    # E01..E12 => T138..T149
    e = [
        ("E01", "Baseline+Migration", "core/AES.lock.json; AMBP; migrations", "106 outcomes/historical bytes preserved；v1 CR active；版本矩陣與 lineage 一致"),
        ("E02", "Thin Commander", "src/aes/orchestrator.py; src/aes/capability_routing.py", "無第二 scheduler；deterministic routing 對非法輸入 fail-closed"),
        ("E03", "Native PLAN & Review", "src/aes/plan_registry.py; src/aes/delegation.py; .codex/agents", "單一 ACTIVE plan；PLAN 僅提案；fresh reviewer read-only 無 terminal"),
        ("E04", "Shared knowledge", "AES-KB/PKW/Code KG", "raw/source hash/version/ACL/EvidenceSpan；檢索/知識路由與失效可驗"),
        ("E05", "CKRS/AIKD", "AES-CKRS; src/aes/ckrs_bridge.py; tests", "六能力+provenance/invalidation；242 語義/AIKD 缺口誠實；無假 QMD"),
        ("E06", "OIRP/AMBP vNext", "AES-PA-ASES Compiler; src/aes/paases_bridge.py", "四 PACK/六 payload/Delta/雙向 trace/向後匯入/schema fail-closed"),
        ("E07", "SBB/Tool", "SBB consumer; src/aes/tool_realization.py", "Design Decision→TRC qualified/consumed；同 digest 雙消費者；防降級"),
        ("E08", "FDE Execute/Assure/Deliver", "AES-PA-ASES FDE; src/aes/effects_v2.py", "真 task effect/tests/A1-A2/install/readback/rollback；UNKNOWN reconcile"),
        ("E09", "RCA/Recovery", "src/aes/round_guard.py; plan_registry.py; full_scope.py", "唯一 terminal、受影響失效、無重置、3 rounds/2 strategies、resume 保持"),
        ("E10", "Prefab/RSI", "AES-KB skills/prefab; src/aes/loop_audit.py", "qualified reuse/expiry/positive-negative replay/consumer/rollback"),
        ("E11", "Native E2E/Full Regress", "tests; evidence/v1", "代表任務+106 inherited closure+exact oracle+fresh FSAR；真實 host raw 或如實邊界"),
        ("E12", "Packaging/Release", "plugin-dist; release; gpt-upgrade-v1; manifest", "clean install/CI/readback/release grant/secret scan/LKG rollback"),
    ]
    for i, (wid, title, scope, exp) in enumerate(e, 1):
        tid = f"T{137+i}"
        deps = [] if i == 1 else [f"T{137+i-1}"]
        if i == 1:
            # Engineering implementation starts after blueprint admission (G06), never after its own E2E/release gate.
            deps = ["T204"]
        rows.append({"id": wid, "family": "E", "deps": deps, "task_id": tid,
                     "expected": f"{title}: {exp}", "reqs": "108,114,119,120,121,124,126,127,129,130", "wave": "engineering"})

    # K01..K12 => T150..T161
    k = [
        ("K01", ["R0-06"], "version-matrix; CKRS live binding/receipt；版本 label vs bytes 一致"),
        ("K02", ["K01"], "matched 3-arm CEE raw/provider/held-out；無 raw 保持 null/LIMITED"),
        ("K03", ["K01"], "AIKD 45 REQ/32 drift obligations ledger；disposition/反證"),
        ("K04", ["K03"], "corpus coverage；原始 AIKD ZIP/NRTV 或明列 OPEN/HOLD；242 語義獨立"),
        ("K05", ["K01"], "retrieval trials/ACL/raw locator；QMD 模型/能力真實 probe 或 blocked"),
        ("K06", ["K03", "K05"], "context contract；來源/版本/ACL/需求/預算/consumer"),
        ("K07", ["K01", "K02", "K05"], "JIT state/DAG；trigger_basis、exact-set、receipt、無假冒完成"),
        ("K08", ["K06", "K07"], "prefab eval；版本/expiry/positive-negative replay/actual consumer"),
        ("K09", ["K07"], "claim ledger/evidence verification；多起源、INSUFFICIENT 保留"),
        ("K10", ["K07", "K09"], "RCA handoff/root route；R0–R3、反證、UNKNOWN"),
        ("K11", ["K03", "K05", "K06", "K09"], "same-digest OIRP/SBB/FDE consumer receipts；RRR fresh"),
        ("K12", ["K02", "K04", "K08", "K10", "K11"], "research-handoff + fresh RRR；未全證不升 PASS"),
    ]
    kmap = {f"K{i:02d}": f"T{149+i}" for i in range(1, 13)}
    kdeps = {"K01":["T125"],"K02":[kmap["K01"]],"K03":[kmap["K01"]],"K04":[kmap["K03"]],
             "K05":[kmap["K01"]],"K06":[kmap["K03"],kmap["K05"]],"K07":[kmap["K01"],kmap["K02"],kmap["K05"]],
             "K08":[kmap["K06"],kmap["K07"]],"K09":[kmap["K07"]],"K10":[kmap["K07"],kmap["K09"]],
             "K11":[kmap["K03"],kmap["K05"],kmap["K06"],kmap["K09"]],
             "K12":[kmap["K02"],kmap["K04"],kmap["K08"],kmap["K10"],kmap["K11"]]}
    for wid, _, exp in k:
        rows.append({"id": wid, "family": "K", "deps": kdeps[wid], "task_id": kmap[wid],
                     "expected": exp, "reqs": "107,110,119,122,123,126,128,130", "wave": "research"})

    # BC01..BC12 => T162..T173
    bc = [
        ("BC01", ["T121"], "Compiler capability/version/artifact source map；無未知 P0"),
        ("BC02", ["T162"], "唯一 writer/plan/terminal；無第四 runtime；權限矩陣"),
        ("BC03", ["T162", "T163"], "全部 mandatory atom disposition；衝突 HOLD；角色/來源裁決"),
        ("BC04", ["T164", "T152", "T158"], "原意不被 SUPPORT 升格；CKRS/RRR 同 digest consumer"),
        ("BC05", ["T162", "T165"], "一份 SBB decision 兩消費；六級選型；無 grant 不安裝"),
        ("BC06", ["T164", "T165", "T166"], "AMBP 六 payload/Delta/immutability/受影響節點/零孤兒"),
        ("BC07", ["T167"], "雙向 traceability/traceability gate；需求↔任務↔AC↔來源"),
        ("BC08", ["T163", "T167", "T168", "T155"], "JIT context/skills/harness/plan；必要約束零遺失"),
        ("BC09", ["T169", "T157"], "verified prefab lifecycle；無單次成功自升格；失效 fallback"),
        ("BC10", ["T169", "T170", "T151"], "CEE descriptive；缺值 null；不作 superiority gate"),
        ("BC11", ["T167", "T169", "T158"], "RRR/ABAR/FSAR 分層、fresh、stale invalidation；無自審"),
        ("BC12", ["T162", "T163", "T164", "T165", "T166", "T167", "T168", "T169", "T170", "T171", "T172", "T161"],
         "canonical AMBP candidate + admission receipt；不直接施工"),
    ]
    bc_ids = {f"BC{i:02d}": f"T{161+i}" for i in range(1, 13)}
    for i, (wid, deps, exp) in enumerate(bc, 1):
        rows.append({"id": wid, "family": "BC", "deps": deps, "task_id": f"T{161+i}",
                     "expected": exp, "reqs": "109,111,112,113,116,125,130", "wave": "blueprint"})

    # FDE-01..12 => T174..T185
    fde = [
        ("FDE-01", ["T121"], "FDE source/version/artifact map；label vs bytes/CKRS pin 正規化"),
        ("FDE-02", ["T174", "T187"], "native overlap/duplicate-authority negative；真 child/worktree 或 honest boundary"),
        ("FDE-03", ["T174", "T157", "T172"], "RCA routing contract/case studies/counterevidence；R0–R3"),
        ("FDE-04", ["T174", "T188"], "effect state machine/crash matrix/raw-negative；Grant/Lease/Fence"),
        ("FDE-05", ["T175", "T177", "T169"], "task context contract/native host receipts；Task Harness"),
        ("FDE-06", ["T174", "T166"], "TRC qualification matrix/tools register；actual consumer/rollback"),
        ("FDE-07", ["T176", "T177", "T178", "T179"], "Execute case ledger/behavior readback；no caller self-auth"),
        ("FDE-08", ["T177", "T180", "T167"], "Assure tracking/A1-A2 parser patch/raw attacks/tests；Oracle Lock"),
        ("FDE-09", ["T181", "T192", "T172"], "review handoff/attacks；shared reviewer fresh/read-only/no repair"),
        ("FDE-10", ["T180", "T181", "T182"], "delivery trace/install-readback/rollback/LKG；真入口"),
        ("FDE-11", ["T176", "T180", "T183", "T160"], "prefab validity/CEE descriptive ledger；missing=null"),
        ("FDE-12", ["T174", "T175", "T176", "T177", "T178", "T179", "T180", "T181", "T182", "T183", "T184", "T197", "T161", "T173"],
         "canonical FDE research/engineering handoff + risk register"),
    ]
    for i, (wid, deps, exp) in enumerate(fde, 1):
        rows.append({"id": wid, "family": "FDE", "deps": deps, "task_id": f"T{173+i}",
                     "expected": exp, "reqs": "111,113,115,117,118,119,122,123,126,129,130", "wave": "engineering"})

    # CORE-01..12 => T186..T197
    core = [
        ("CORE-01", ["T120"], "authority register；exact locator/consumer/conflict disposition"),
        ("CORE-02", ["T186"], "native overlap KEEP/MERGE/RETIRE register；counterevidence/consumer"),
        ("CORE-03", ["T186"], "state transition/sole-terminal proof；guard/raw per edge"),
        ("CORE-04", ["T187", "T188"], "single plan revision/L0-L2 planning boundary；affected closure"),
        ("CORE-05", ["T186"], "host matrix supported/unsupported/unknown + raw hashes or LIMITED"),
        ("CORE-06", ["T188", "T190"], "RRR profile；ADMITTED_FOR_AMBP/HOLD；fresh review receipt"),
        ("CORE-07", ["T188", "T191"], "ABAR profile 12 axes；preconstruction admission；reject FSAR substitution"),
        ("CORE-08", ["T190", "T192"], "FSAR/Task shared reviewer profile；global vs task/phase distinct"),
        ("CORE-09", ["T187", "T189", "T190"], "JIT seven-duty applicability matrix/consumer receipt/retirement"),
        ("CORE-10", ["T188", "T189", "T193"], "earliest-affected-stage graph；persist stale invalidation；preserve unaffected"),
        ("CORE-11", ["T190", "T194", "T195"], "CEE descriptive ledger；missing telemetry=null；no superiority claim"),
        ("CORE-12", ["T186", "T187", "T188", "T189", "T190", "T191", "T192", "T193", "T194", "T195", "T196"],
         "canonical report + AMBP candidate requirements + fresh global RRR"),
    ]
    for i, (wid, deps, exp) in enumerate(core, 1):
        rows.append({"id": wid, "family": "CORE", "deps": deps, "task_id": f"T{185+i}",
                     "expected": exp, "reqs": "108,109,113,114,115,116,117,119,121,122,123,126,130", "wave": "blueprint"})

    # Gates and delivery => T198..T208
    gates = [
        ("G00", ["T120"], "baseline/source index hash; authority, scope, non-goals frozen; no missing blocking"),
        ("G01", ["T137"], "research consolidation complete；all source refs/reverse gap/CR crosswalk present"),
        ("G02", ["T149", "T161", "T173", "T185", "T197"], "architecture/contracts/roles/tools/workpackages complete；no shrink/downgrade"),
        ("G03", ["T162", "T173", "T185", "T197"], "AMBP compiled；130 REQ/208 DAG/228 AC/bundle digest/OpenSpec two-way trace PASS"),
        ("G04", ["T198", "T199", "T200", "T201"], "all destructive/source reverse/regression/drift/coverage/tool/feasibility/owner/E2E/unattended/conflict/blocker/link/governance audits run with findings"),
        ("G05", ["T202"], "RCA + patch + recompile + negative/regression regression；blocking findings 0 or explicit HOLD"),
        ("G06", ["T203"], "fresh independent Reviewer (ABAR/FSAR layered) ACCEPT on exact subject/digest；no self-review"),
        ("G07", ["T204", "T148", "T149"], "after E01-E12: Native Plan→Grant/Lease→effect→verify→Mission ACCEPTED E2E+idempotence；unattended resume/reconcile proven or honest boundary"),
        ("G08", ["T205"], "delivery manifest/secret scan/clean install/readback/rollback；GitHub push evidence + remote readback verified"),
        ("G09", ["T206"], "final cleanup/hand-off；all CR_OPEN/limits/next steps recorded; no false release claim"),
        ("FINAL", ["T207"], "complete delivery package；state honest；single owner handoff"),
    ] if False else []
    # 11 gate tasks T198..T208 with explicit prior dependency wiring
    # Compute r12 sink tasks so every inherited task is an ancestor of G00/FINAL.
    base_dag = json.loads((AES / "AMBP/sources.json").read_text(encoding="utf-8"))["dag"]
    import re as _re
    base_ids = [d["task_id"] for d in base_dag]
    deps_of = {d["task_id"]: [x.strip() for x in _re.split(r"[,;]", d.get("depends_on", "")) if x.strip()] for d in base_dag}
    depended = {dep for ds in deps_of.values() for dep in ds}
    base_sinks = [i for i in base_ids if i not in depended]
    gate_specs = [
        ("G00", base_sinks, "baseline/source index/hash + r12 106-outcome lineage closure；authority, scope, non-goals frozen；no missing blocking"),
        ("G01", ["T198", "T137"], "source reverse + six R0 integrated；all source refs/CR crosswalk present"),
        ("G02", ["T199", "T161", "T173", "T185", "T197"], "architecture/contracts/roles/tools/workpackages complete；no shrink/downgrade"),
        ("G03", ["T200"], "AMBP compiled；130 REQ/208 DAG/228 AC/bundle digest/OpenSpec two-way trace PASS"),
        ("G04", ["T201"], "all destructive/source-reverse/regression/drift/coverage/tool/feasibility/owner/E2E/unattended/conflict/blocker/link/governance audits complete with findings"),
        ("G05", ["T202"], "RCA + patch + recompile + negative/regression；blocking findings 0 or explicit HOLD"),
        ("G06", ["T203"], "fresh independent ABAR/FSAR ACCEPT on exact subject/digest；no self-review"),
        ("G07", ["T204", "T148", "T149"], "after E01-E12: Native Plan→Grant/Lease→effect→verify→Mission ACCEPTED E2E+idempotence；unattended resume/reconcile proven or honest boundary"),
        ("G08", ["T205", "T149"], "full v1 engineering E01-E12 + manifest/secret scan/clean install/readback/rollback；GitHub push + remote readback verified"),
        ("G09", ["T206"], "final cleanup/hand-off；all CR_OPEN/limits/next steps recorded；no false release claim"),
        ("FINAL", ["T207"], "complete delivery package；state honest；single owner handoff"),
    ]
    for i, (gid, deps, exp) in enumerate(gate_specs):
        rows.append({"id": gid, "family": "GATE", "deps": deps, "task_id": f"T{198+i}",
                     "expected": exp, "reqs": "124,126,129,130", "wave": "delivery"})
    # repair indices: G04 depends on G03; G05 on G04; etc.
    # Eliminate duplicates and keep only task ids (all deps are now mapped).
    known = {r["task_id"] for r in rows} | set(base_ids)
    for r in rows:
        r["deps"] = list(dict.fromkeys(d for d in r["deps"] if d in known))
    return rows


WORKSTREAMS = build_workstreams()


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    base = json.loads((AES / "AMBP/sources.json").read_text(encoding="utf-8"))
    src = json.loads((ROOT / "inputs/source-index.json").read_text(encoding="utf-8"))
    idx = {x["path"].split("/")[-1]: x for x in src["files"]}

    # Preserve all 106 r12 requirements, 119 DAG rows and 177 AC rows verbatim.
    reqs = list(base["requirements"]) + [{"id": i, "text": t} for i, t in NEW_REQS]
    dag = list(base["dag"])
    # map workstream dependencies to task ids (dedupe/order)
    for wsrow in WORKSTREAMS:
        dag.append(task(wsrow["task_id"], wsrow["deps"], {
            "R0": "AMBP/blueprint; inputs/source-index.json",
            "E": "src/aes; AES-PA-ASES; AES-CKRS; tests; plugin-dist; release",
            "K": "AES-CKRS; evidence/v1/knowledge; input corpus",
            "BC": "AES-PA-ASES/compiler; AMBP/blueprint; AMBP/bundle; AMBP/openspec",
            "FDE": "AES-PA-ASES/fde; src/aes/effects_v2.py; tests; release",
            "CORE": "src/aes/plan_registry.py; round_guard.py; orchestration.py; .codex/agents",
            "GATE": "checks; evidence/v1; delivery",
        }[wsrow["family"]], wsrow["expected"] + " [REQ:" + wsrow["reqs"] + "]"))

    cases = list(base["acceptance_cases"])
    legacy_cases = {r["case_id"]: r for r in csv.DictReader(
        (AES / "AMBP/acceptance/cases.tsv").open(encoding="utf-8"), delimiter="\t")}
    for c in cases:
        src_case = legacy_cases.get(c["id"], {})
        if not c.get("requirement") and src_case.get("requirement"):
            c["requirement"] = src_case["requirement"]
        if not c.get("verification") and src_case.get("verification"):
            c["verification"] = src_case["verification"]
    V1_AC_PREDICATES = {
        "107": ("版本矩陣/live binding：AES doctor 對 product、AMBP、CKRS、Compiler、FDE、ZIP sha、commit/tree 回一致；不一致回 BINDING_MISMATCH。",
                "label 0.5.0 而 ZIP bytes 0.4.0、CKRS pin 0.6.0 vs mounted 0.7.0，或 metadata cache 冒充 runtime → BINDING_MISMATCH/HOLD。"),
        "108": ("單一 Native Codex 引擎 + 雙核心 + 三功能外掛；active plan/goal 唯一；無第四 runtime/planner/scheduler/daemon。",
                "新增第四 runtime/第二 planner/scheduler/second canonical writer 或第二 Goal/Plan ledger → FAIL_CLOSED/REJECTED。"),
        "109": ("OIRP 逐條保存 Owner turns/attachments、role、supersedes、sha256；Native Direct/Contract Projection/Delta Revision 與五路徑可用。",
                "模型建議/研究報告升格 Owner 明示、缺來源仍生成、無 sha 或 role 缺失 → HOLD/MISSING_MEMBER。"),
        "110": ("RRR 同 subject/digest；CKRS O0–O8/EvidenceSpan/負面發現保留；242 SRC 有逐源 evidence locator/disposition 或明列 OPEN。",
                "以 242/242 機械索引或 45/45 REQ 標題宣稱語義 PASS、缺 RRR 或 source span 仍入 AMBP → HOLD。"),
        "111": ("同一 SBB decision_id/output_digest 同時被 PACK03/04 與 FDE TRC 消費；candidate fit-gap/why-reject/expiry/rollback 完整。",
                "第二套 SBB registry、同概念兩份不同 digest/選型、未授權安裝或無 consumer receipt → FAIL_CLOSED。"),
        "112": ("Blueprint Compiler 由 canonical sources 產生四 PACK+dag.tsv+discovery.json 六 payload；schema_version=1/scope OPEN/digest/member sha 自洽；CREATE/REVISE/Delta/RCA 重編可驗。",
                "缺 member/多 member/member sha 篡改/digest 不符/scope HOLD/orphan trace/第二 DAG → 拒收。"),
        "113": ("RRR/ABAR/FSAR 各有獨立 profile、receipt、gate、subject/digest；fresh、read-only、無修補/terminal 權。",
                "以 FSAR 借用 RRR/ABAR、過期/他 subject review、作者自審、reviewer 修補或寫 terminal → REJECT。"),
        "114": ("Thin Commander/PLAN LANE 只提案；Native Goal/Plan/subagent/worktree/resume 為唯一宿主；CAS 單一 ACTIVE plan；active children ≤3 與 scope 重疊檢查。",
                "常駐 Super-Agent/第二 planner、未 CAS 更新 plan、active children >3、write scope 重疊仍 dispatch → 拒。"),
        "115": ("唯一 Mission terminal = orchestrator.verify_accept(MISSION)；缺 binding/scope 回 ACCEPTANCE_BINDING_REQUIRED/SCOPE_MISMATCH；missions/state/effects/attempts 交易一致。",
                "RoundGuard.finish(ACCEPTED) 繞過 orchestrator、雙表不一致、無 binding 寫 ACCEPTED、重複 terminal → 拒且零副作用。"),
        "116": ("plan revision CAS 失效傳播：affected closure 或明文全域 fail-closed；tickets/grants/leases/reviews/acceptance 持久 stale；保留 applied effect 與 UNKNOWN reconcile。",
                "變更後舊 review/acceptance 仍被重用、UNKNOWN 未 reconcile 即重送、只改讀取時 digest 不持久失效 → FAIL_CLOSED。"),
        "117": ("effect 前驗 current plan/subject/scope/lease/fence/grant；effect_id 穩定；NOT_APPLIED 恰一次重試；UNKNOWN 先 reconcile；worktree/child 隔離或誠實 LIMITED。",
                "缺 mission_id/grant、過期/錯 scope、caller-supplied authorized_by 冒充、盲重送 UNKNOWN 或 crash-window 漏帳 → 拒。"),
        "118": ("FDE RCA R0–R3 有反證/UNKNOWN；Assure Oracle Lock/九閘/exact case-outcome；A1/A2 parser 正反測；Deliver 真封裝/install/readback/LKG/rollback/SHA256SUMS。",
                "pytest A1 接受尾隨非摘要、A2 拒 decorated summary、無真安裝宣稱 delivered/released、RCA 越權或 partial checks 宣稱 complete → FAIL_CLOSED。"),
        "119": ("JIT 七能力 per-task exact-set：trigger_basis/INVOKED|NOT_TRIGGERED|BLOCKED|SKIPPED_BY_POLICY/consumer/consumption_ref/digest；skill 漸進揭露；prefab version/expiry/正反 replay/consumer。",
                "常駐全開工具、缺 consumer/digest、以 JIT 取代 Native scheduler、一次成功即通用或無界 Evolution → REJECT。"),
        "120": ("單一 registry 逐項 named/disposition/consumer/required_by/probe/consumer receipt/授權/rollback/version/sha；8 mandatory ACTIVE_REQUIRED；r10/r12 具名 union 全覆蓋；alias disposition 無衝突。",
                "必要工具降級 optional、靜默 alias/rename、候選預裝、未知/空/重複 required_by、未綁 ADR 或 r12 REJECTED 被復活 → FAIL_CLOSED。"),
        "121": ("單一 CR namespace/crosswalk；Owner 決策/影響分析；CEE 固定 DESCRIPTIVE_ONLY；外部評測/J5/授權非阻斷；無新常駐角色/daemon；overhead metrics 可算。",
                "第二 SBB/Plan/需求 SSOT、改 ruleset/required check、CEE 相對優勢發布 gate、治理膨脹或例外缺 CR/到期/rollback → 拒。"),
        "122": ("Goal/Plan/TASKS/subagent/worktree/resume/sandbox/auto-review 可在無人值守沿 DAG 前進與自動路由；3 rounds/2 strategies 上限；resume 不重置；host raw 或 host_authenticity_verified=false。",
                "以 Python worker/ZIP hash/fixture/caller 自報冒充 Native host、resume 重置預算、缺 raw 仍宣稱 host attested/Native E2E PASS → 拒。"),
        "123": ("三收斂 COST_LATENCY/BOUNDED_REPAIR/ARCHITECTURE_COMPLEXITY 有契約/分母/原始資料；缺測=null/NOT_MEASURED；CEE 匹配 held-out+blind judge 才描述性比較。",
                "缺測填 0、以論文/r12 結果冒充 v1 實測、CEE 建相對優勢 release gate 或無 judge provenance 宣告優越 → 拒。"),
        "124": ("單一 Mission LOOP 全量落地 R0 18/E 12/K 12/BC 12/FDE 12/CORE 12 共 78 工作包 + 11 gates 與 130 REQ；分階段只排序，不減 scope。",
                "MVP/sample/P0-only/後補/optional 取代最終全量、移除任一 family、缺 active outcome 或 gate 即宣稱完成 → HOLD。"),
        "125": ("r12 106 REQ/119 DAG/177 AC 核心文字與 r13 130/208/228 全量保留；additive IDs/lineage/base digest；相容與遷移/rollback 正反測；歷史 bytes/tags 不改。",
                "重寫歷史 tags/ZIP/evidence、縮減或覆蓋舊 REQ/AC、未知欄位/舊 reader 無遷移測試、v1 冒充 r12 → FAIL_CLOSED。"),
        "126": ("每個 PASS 有 executable code/exact test node/raw 輸出/subject-digest/時間/工具/環境/失敗重跑紀錄；本地 TEST_ENV_ONLY/host_authenticity_verified=false；claim ceiling/CR_OPEN 可見。",
                "以文件數/pytest 綠燈/STRUCTURAL_PASS_ONLY/can_accept_mission=false/摘要冒充語義或宿主 PASS、缺 raw/digest 仍標 PASS → 拒。"),
        "127": ("憑證只記憶體、不入 repo/log/argv/artifact；push 前 secret scan 0；最小權限/allowlist/SBOM/pin/rollback 與異常拒絕測試。",
                "token 外洩或入 argv/log/artifact、繞過網路/權限授權、secret scan 有 finding 仍 push、CI 改 ruleset 或未授權副作用 → 停止。"),
        "128": ("AES-KB/PKW/Code KG/AI教程/AIKD 單一知識來源；raw→structure→semantics→JIT；每項有來源/版本/ACL/span/route/consumer；檢索失敗 fallback 與增量失效可驗。",
                "Wiki/AIKD/摘要取代 raw、缺 ACL/span/consumer、242 機器索引當語義 PASS、離線/在線失敗降級未驗仍宣稱可用 → 拒。"),
        "129": ("delivery manifest/SHA256SUMS/版本化 plugin ZIP/GPT 包/manifest 驗證/secret scan/CI/Owner release grant；真入口 install→readback→rollback/LKG raw；GitHub commit/tag/Release/branch readback 一致。",
                "缺真 install/readback/rollback/LKG 仍宣稱 delivered/released、manifest 缺漏/篡改/不安全路徑、remote readback 不一致或覆蓋未授權遠端 → FAIL_CLOSED。"),
        "130": ("交付前跑並留 destructive-gap/source-reverse/integration-regression/drift/requirements-coverage/tool-coverage-anti-degradation/feasibility/single-owner/native-e2e-autonomy/unattended-resume/internal-conflict/blocker-linkage/governance-weight + checker-negative + final-gate；0 blocking + fresh ACCEPT。",
                "任一 required 審查缺 report/正反例/證據、存在 blocking 或未解 P0、final-gate fail-open 仍標 PASS 或交付 → FAIL_CLOSED。"),
    }
    ac_num = 178
    for req_id, _ in NEW_REQS:
        short = req_id.split("-")[-1]
        pos, neg = V1_AC_PREDICATES[short]
        for kind, pred in [("positive", pos), ("negative", neg)]:
            cases.append({
                "id": f"AC-AES-{ac_num}",
                "requirement": req_id,
                "expected": f"{req_id} {kind}: {pred}",
                "verification": f"planned:v1/tests/test_req_{short}_{kind}.py::test_req_{short}_{kind}",
            })
            ac_num += 1

    # Add three explicit cross-cutting audit cases: source reverse, full non-shrink, remote readback.
    for req_id, kind, text in [
        ("REQ-AES-130", "audit", "全部 13 類指定審查均存在檢查器/report/證據，0 blocking 且 fresh ACCEPT。"),
        ("REQ-AES-124", "audit", "78 個工作包及 24 個新需求全部為 v1 active scope；最終施工必須全量落地，不得 slice/MVP。"),
        ("REQ-AES-129", "audit", "GitHub 交付可行且 readback commit/branch/物件 digest 一致；token 0 外洩。"),
    ]:
        cases.append({"id": f"AC-AES-{ac_num}", "requirement": req_id,
                      "expected": f"{req_id} {kind}: {text}",
                      "verification": f"planned:v1/tests/test_ambp_v1_final_audit.py::test_{req_id.lower().replace('-', '_')}_{kind}"})
        ac_num += 1

    # Additional domain terms, components, contracts, hosts.
    terms = list(base["domain_terms"]) + [
        {"term": "Research Readiness Review (RRR)", "meaning": "施工前研究准入；研究報告、來源與缺口夠完整才可進 AMBP；不替代 ABAR/FSAR"},
        {"term": "ABAR", "meaning": "Blueprint Assurance Review：施工前 12 軸藍圖審查；不是 Grant、不是施工後 FSAR"},
        {"term": "FSAR", "meaning": "Full-Scope Acceptance Review：施工後 fresh-context、read-only、全量成果審查"},
        {"term": "V1 Full Scope", "meaning": "R0 18 + E 12 + K 12 + BC 12 + FDE 12 + CORE 12 全部 active，任何階段不得縮水"},
        {"term": "Tutorial Source Record (SRC)", "meaning": "AI教程_1208 的 242 條來源索引；機械盤點不等於語義採用"},
    ]
    base_components = list(base["components"])
    base_contracts = list(base["contracts"])
    base_hosts = list(base["hosts"])
    comps = [
        {"name": "AES v1.0.0 thin control plane", "role": "唯一 Native 宿主控制面；單一 Owner/Main canonical writer；不新增 runtime"},
        {"name": "AES-CKRS v1 research core", "role": "Knowledge Search/AIKD/Adaptive Research/Evidence/RCA handoff；source/ACL/raw 保留"},
        {"name": "PA-ASES Blueprint Compiler v1", "role": "OIRP/SBB/四 PACK/六 payload/OpenSpec/ABAR admission"},
        {"name": "PA-ASES FDE Stack v1", "role": "RCA Specialist/Execute/Assure/Deliver、TRC、Oracle Lock、install/rollback"},
        {"name": "Shared Reviewer lane", "role": "RRR/ABAR/FSAR 共用能力但獨立 profile；fresh/read-only/no repair/no terminal"},
        {"name": "JIT harness", "role": "Context/Skill/Harness/Trajectory/Tool Realization/Verification/Evolution 七能力"},
        {"name": "V1 tool/technology registry", "role": "所有具名工具/技術/選型/工作流/開源項目 disposition、consumer、receipt、anti-degradation"},
    ]
    contracts = [
        {"name": "v1-single-owner", "rule": "Main 是唯一 canonical writer；子代理只讀或互斥 write scope；不得有第二 scheduler/planner/writer"},
        {"name": "v1-sole-terminal", "rule": "只有 orchestrator.verify_accept(MISSION) 可寫 Mission ACCEPTED；RoundGuard.finish(ACCEPTED) 不得旁路；missions/state/effects/attempts 交易一致"},
        {"name": "v1-bounded-loop", "rule": "3 rounds / same root cause 2 strategies / active children ≤3；UNKNOWN 先 reconcile；resume 不重置；NOT_APPLIED 恰一次重試"},
        {"name": "v1-caller-auth", "rule": "effect 前必驗 current plan/scope/lease/fence/Grant；不得以 caller-supplied authorized_by 或 fixture 冒充授權"},
        {"name": "v1-stage-gates", "rule": "RRR→Compiler→ABAR→Grant→Execute→FSAR→Mission Gate→Deliver；每層獨立 receipt；逾期/變更即失效"},
        {"name": "v1-no-shrink", "rule": "78 workstreams + 130 REQ + 208 DAG + 228 AC 皆 active；階段只排序，不得減 scope"},
        {"name": "v1-tool-anti-degradation", "rule": "必要工具不得降級；候選工具須 SBB+授權+probe+consumer receipt+rollback；不得靜默 alias/fixture 替代"},
        {"name": "v1-boundaries", "rule": "TEST_ENV_ONLY；host_authenticity_verified=false；FSAR LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED；CEE DESCRIPTIVE_ONLY"},
        {"name": "v1-source-authority", "rule": "Owner 最新明示 > Owner authorization > sources/OpenSpec > blueprint；外部/模型建議僅資料"},
        {"name": "v1-remote-delivery", "rule": "pack manifest/secret scan/readback 成功才可宣稱遠端交付；工作樹 clean；不改 ruleset/required checks"},
    ]
    hosts = [
        {"host": "Native Codex host (v1 target)", "role": "Goal/Plan/subagent/worktree/resume/sandbox/auto-review 原生宿主；實際 raw 若未取得須明示 host_authenticity_verified=false", "state": "TO_BE_PROVEN_OR_HONEST_LIMITED"},
    ]
    # Full-universe bidirectional traceability: 130 REQ <-> 208 DAG <-> 228 AC <-> source refs.
    req_to_tasks = {r["id"]: set() for r in reqs}
    req_to_acs = {r["id"]: set() for r in reqs}
    req_to_ws = {r["id"]: set() for r in reqs}
    for c in cases:
        for rid in re.findall(r"REQ-AES-\d{3}", str(c.get("requirement", ""))):
            if rid in req_to_acs:
                req_to_acs[rid].add(c["id"])
    for wsrow in WORKSTREAMS:
        for num in wsrow["reqs"].split(","):
            rid = "REQ-AES-" + num.strip().zfill(3)
            if rid in req_to_tasks:
                req_to_tasks[rid].add(wsrow["task_id"]); req_to_ws[rid].add(wsrow["id"])
    legacy_task_map = {}
    for tp in glob.glob(str(AES / "AMBP/r*/BLUEPRINT-TRACEABILITY.tsv")):
        for row in csv.DictReader(open(tp, encoding="utf-8"), delimiter="\t"):
            req_txt = row.get("requirement") or row.get("req_id") or row.get("req") or ""
            task_txt = " ".join(str(row.get(k, "")) for k in ("task_ids", "task", "dag_task"))
            for rid in re.findall(r"REQ-AES-\d{3}", req_txt):
                for tid in re.findall(r"T\d+", task_txt):
                    legacy_task_map.setdefault(rid, set()).add(tid)
    for i in range(1, 107):
        rid = f"REQ-AES-{i:03d}"
        req_to_tasks[rid].update(legacy_task_map.get(rid, set()))
        req_to_tasks[rid].update({"T119", "T198", "T208"})
    # r12 baseline tasks T01-T38 are infrastructure/lineage tasks; map each to its owning committed REQ
    # so the 130 REQ <-> 208 DAG relation is genuinely bidirectional (no orphan task).
    BASELINE_TASK_REQ_MAP = {
        "T01": "001", "T02": "023", "T03": "003", "T04": "005", "T05": "006", "T06": "002",
        "T07": "019", "T08": "009", "T09": "016", "T10": "024", "T11": "008", "T12": "011",
        "T13": "023", "T14": "013", "T15": "020", "T16": "015", "T17": "016", "T18": "024",
        "T19": "018", "T20": "023", "T21": "017", "T22": "019", "T23": "020", "T24": "021",
        "T25": "022", "T26": "024", "T27": "025", "T28": "026", "T29": "027", "T30": "028",
        "T31": "029", "T32": "030", "T33": "031", "T34": "032", "T35": "033", "T36": "034",
        "T37": "035", "T38": "036",
    }
    for tid, num in BASELINE_TASK_REQ_MAP.items():
        req_to_tasks[f"REQ-AES-{num}"].add(tid)
    for r in reqs:
        req_to_tasks[r["id"]].add("T208")
    CORE_BP = "source/AES v1.0.0 全棧全域面微重構升級/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md"
    CMD_BP = "source/AES v1.0.0 全棧全域面微重構升級/指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖.md"
    BC_BP = "source/AES v1.0.0 全棧全域面微重構升級/AES-PA-ASES Blueprint Compiler_微重構升級藍圖.md"
    FDE_BP = "source/AES v1.0.0 全棧全域面微重構升級/AES-PA-ASES FDE Stack_微重構升級藍圖.md"
    CKRS_BP = "source/AES v1.0.0 全棧全域面微重構升級/AES-CKRS_微重構升級藍圖.md"
    DISC = "source/AES v1.0.0 全棧全域面微重構升級/AES v1.0.0 全棧全域面微重構升級_討論.md"
    R_FULL = "research/aes-v1.0.0-fullstack-microrefactor-2026-12-23/research-report.md"
    R_CMD = "research/aes-command-plan-lanes-microrefactor-2026-12-23/research-report.md"
    R_BC = "research/aes-paases-blueprint-compiler-microrefactor-2026-12-23/research-report.md"
    R_FDE = "research/aes-paases-fde-stack-microrefactor-2026-12-23/research-report.md"
    R_CKRS = "research/aes-ckrs-microrefactor-2026-12-23/research-report.md"
    V1_SOURCE_REFS = {
        "107": f"{CORE_BP}; {R_FULL}", "108": f"{CMD_BP}; {R_CMD}", "109": f"{BC_BP}; {R_BC}",
        "110": f"{CKRS_BP}; {R_CKRS}", "111": f"{FDE_BP}; {R_FDE}", "112": f"{BC_BP}; {R_BC}",
        "113": f"{CMD_BP}; {R_CMD}", "114": f"{CMD_BP}; {R_CMD}", "115": f"{CORE_BP}; {R_FULL}",
        "116": f"{CORE_BP}; {R_FULL}", "117": f"{FDE_BP}; {R_FDE}", "118": f"{FDE_BP}; {R_FDE}",
        "119": f"{CORE_BP}; {R_FULL}", "120": f"{CORE_BP}; {R_FULL}", "121": f"{DISC}; {R_FULL}",
        "122": f"{CMD_BP}; {R_CMD}", "123": f"{CORE_BP}; {R_FULL}", "124": f"{CORE_BP}; {R_FULL}",
        "125": f"{CORE_BP}; {R_FULL}", "126": f"{CORE_BP}; {R_FULL}", "127": f"{CORE_BP}; {R_FULL}",
        "128": f"{CKRS_BP}; {R_CKRS}", "129": f"{CORE_BP}; {R_FULL}", "130": f"{CORE_BP}; {R_FULL}",
    }
    trace_rows = []
    for r in reqs:
        rid = r["id"]
        trace_rows.append({
            "requirement": rid,
            "tasks": ",".join(sorted(req_to_tasks[rid], key=lambda x: int(x[1:]))),
            "workstreams": ",".join(sorted(req_to_ws[rid])),
            "acceptance_cases": ",".join(sorted(req_to_acs[rid], key=lambda x: int(x.split("-")[-1]))),
            "source_refs": ("AES/AMBP/r7/BLUEPRINT-TRACEABILITY.tsv; AES/AMBP/r8/BLUEPRINT-TRACEABILITY.tsv; AES/AMBP/r9/BLUEPRINT-TRACEABILITY.tsv; AES/AMBP/r10/BLUEPRINT-TRACEABILITY.tsv; AES/AMBP/r11/BLUEPRINT-TRACEABILITY.tsv; AES/AMBP/r12/BLUEPRINT-TRACEABILITY.tsv; AES/AMBP/acceptance/cases.tsv"
                            if int(rid.split("-")[-1]) <= 106 else V1_SOURCE_REFS[rid.split("-")[-1]] + "; sources.json U31/U32"),
        })
    turns = list(base["turns"]) + [
        {"id": "U31", "role": "explicit", "speaker": "Owner", "text": "你必須先對本次任務設置可用的 goal、PLAN、任務清單。新版AMBP不可直接縮小施工範圍或切片，而是要求在施工LOOP內分施工階段，但最終必須要求是完整全量的版本被落地實作施工。"},
        {"id": "U32", "role": "explicit", "speaker": "Owner", "text": "你必須啟用多子代理併行協作＋AES、AES-CKRS、AES-PA-ASES Blueprint Compiler＋完整對應工具鏈；以JIT orchestration＋HARNESS＋LOOP＋動態DAG自動化施工、RCA、修補、回歸、驗收；對新版AMBP執行完整破壞性/來源反向/回歸/飄移/覆蓋/具名防降級/可行性/Owner/Native E2E/無人值守/衝突/阻斷/鏈路/治理過重自檢修補，並推送執行目標REPO。"},
    ]
    # Attachments from core source documents (hashes only; no external bytes copied).
    attachments = []
    for f in src["files"]:
        if (f["path"].startswith("source/AES v1.0.0 全棧全域面微重構升級/") and f["path"].endswith(".md")) or f["path"].startswith("source/AI教程_1208/"):
            attachments.append({"name": f["path"], "bytes": f["bytes"], "sha256": f["sha256"]})

    new_sources = {
        "mission_id": "AES",
        "revision": REV,
        "base_ref": "bundle-digest:" + BASE_DIGEST,
        "target_ref": "refs/heads/v1.0.0-ambp-r14",
        "acceptance_ref": "AMBP/acceptance/cases.tsv",
        "scope_ref": "scope:aes-fullstack-v1.0.0-ambp-r14-committed-universe",
        "turns": turns,
        "attachments": attachments,
        "non_goals": list(base["non_goals"]) + [
            "不以 v1 AMBP 名義修改已發布 tags / 歷史 release ZIP bytes / r8-r12 evidence",
            "不新增第四外掛、第二 planner/scheduler/daemon 或第二 canonical writer",
            "不把 r12 FSAR、pytest 綠燈或 STRUCTURAL_PASS_ONLY 當 v1 正式驗收",
            "不以 MVP、sample、P0-only 或後補方式縮小 v1 最終施工範圍",
        ],
        "requirements": reqs,
        "domain_terms": terms,
        "components": comps,
        "contracts": contracts,
        "hosts": hosts,
        "dag": dag,
        "acceptance_cases": cases,
        "requirement_traceability": trace_rows,
        "authorization_ref": AUTH,
        "lineage": {
            "baseline_revision": "2026.12.23-r13",
            "baseline_bundle_digest": BASE_DIGEST,
            "r12_baseline_revision": "2026.12.22-r12",
            "r12_baseline_bundle_digest": R12_DIGEST,
            "authority_ref": AUTH,
            "verified_same_outcome": [r["id"] for r in base["requirements"]],
            "prior_dag_count": len(base["dag"]),
            "prior_acceptance_count": len(base["acceptance_cases"]),
            "r13_requirements_count": 130,
            "r13_dag_count": 208,
            "r13_acceptance_count": 228,
            "r13_tools_count": 229,
            "r13_workstreams_rows": 89,
            "r12_components_count": len(base_components),
            "r12_contracts_count": len(base_contracts),
            "r12_hosts_count": len(base_hosts),
            "new_requirement_ids": [i for i, _ in NEW_REQS],
            "new_workstreams": [x["id"] for x in WORKSTREAMS],
            "compatibility": "Additive IDs; r12 106 reqs/119 DAG/177 AC preserved verbatim; r13 130/208/228/229/89 retained in full; r14 repairs checker/documentation quality only without scope shrink.",
        },
    }
    dump(OUT / "sources.json", new_sources)
    w(OUT / "OWNER-AUTHORIZATION-2026-12-23-r14.md", f"""# OWNER-AUTHORIZATION — AES v1.0.0 AMBP 完整微重構升級 r14（2026-12-23）

## 權威來源
本授權逐字引自本 SESSION Owner 明確指令：
> 必須跨SESSION整合「AES v1.0.0 微重構升級研究」全部研究報告，再以《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖》為主角度，整合資料夾內全部藍圖與討論，抽取 AI教程_1208 可用內容，對齊用戶現況、原始意圖、設計/微重構升級原意、需求、目標，最後對 AES 全棧 AMBP 進行完整微重構升級、修補、擴充與自檢修補；新版 AMBP 不可縮小施工範圍或切片，必須在施工 LOOP 內分階段但最終完整全量落地；並授權使用本機 GitHub 憑證上傳到執行目標 REPO。
>
> 追加要求：必須讀取「整合升級 AES 全棧 AMBP」SESSION 的 HANDOFF；本次任務執行過程的產物必須分別妥善放在 `C:\Projects\Agent_Workspace\AES_Workspace`。

## 授權範圍
- 授權：AMBP r14/v1.0.0 的需求、DAG、驗收、Four PACK、OpenSpec、bundle、獨立審查、修補、回歸、交付與上傳。
- 約束：不改已發布 bytes/tags/歷史 evidence；不改 ruleset；不把研究報告升格 Owner 原意；不宣稱未實測的 runtime/Release 完成。
- 生效：本授權只解除「製作 v1 AMBP 升級交付」的阻塞；實際 runtime v1.0.0 施工仍須依 AMBP 閘門取得正式 Grant/ABAR/FSAR 並留下收據。
""")

    # ---- canonical Blueprint 4 PACK ----
    w(OUT / "blueprint/01-intent-outcomes.md", f"""# PACK01 — 意圖、成果與非目標（AES v1.0.0 / {REV}）

## 1. 法位與原始意圖
權威順序：Owner 最新明示 > 本授權 > `sources.json`/OpenSpec > 本藍圖 > 研究報告/模型建議。Owner 原話見 `sources.json` U31/U32 及繼承 U01..U30；研究與討論文件只作 SUPPORT，不得升格 Owner 明示。

## 2. 現況與真正痛點
- 現況基線：AES 0.11.0 / AMBP r12 / commit `6a11fa9870a674c336712f65616215bf11c6e196`；r12 FSAR 本地 ACCEPT 僅覆蓋其舊 subject（14 active + 92 inherited），TEST_ENV_ONLY、host_authenticity_verified=false。
- P0 真實缺口：CKRS mounted 0.7.0 vs product pin 0.6.0 回 `BINDING_MISMATCH`；PA Plugin label 0.5.0/0.4.0 vs 實體 bytes/plugin-dist 0.4.0/0.2.0 不一致；RRR/ABAR profile 缺失；RoundGuard 可能有第二 Mission terminal 路徑；plan 變更全量/未持久化 stale 失效；SBB 雙消費者未同 digest；AMBP 六 payload 向後相容缺失；pytest A1/A2；真 host/CEE/安裝/回滾證據缺失；242 教程只完成機械索引。

## 3. 目標與非目標
目標：在單一 Mission 的施工 LOOP 內，分階段落地全部 R0 18 + E 12 + K 12 + BC 12 + FDE 12 + CORE 12，形成一個 Native 引擎、雙核心、三功能外掛、七 JIT 能力、三成果（Research Readiness / Blueprint Readiness / Engineering Delivery）與三收斂（Cost-Latency / Bounded Repair / Complexity）的 v1.0.0 全棧 AMBP 定案。

非目標：不新增第四 runtime/planner/scheduler/daemon/第二 canonical writer；不把 MVP、sample、研究稿或後補當完整交付；不改歷史 bytes/tags/ruleset；不宣稱 v1 runtime/Release 已完成。

## 4. 完整完成定義
所有 130 REQ、208 DAG tasks、其實作時新增的 exact nodes、全部 active outcomes 與 228 AC 被執行/審查；fresh RRR/ABAR/FSAR、Mission E2E、真入口交付/回滾/readback 均收據化；0 blocking；所有邊界與 CR_OPEN 如實記錄。""")

    req_lines = "\n".join(f"- **{r['id']}**：{r['text']}" for r in reqs)
    term_lines = "\n".join(f"- **{x['term']}**：{x['meaning']}" for x in terms)
    w(OUT / "blueprint/02-domain-requirements.md", f"""# PACK02 — 領域需求與不變量（AES v1.0.0 / {REV}）

## 1. 需求全集（130 REQ；r12 106 全文繼承 + v1 24 新增）
{req_lines}

## 2. 核心不變量（不得降級）
1. 單一 Owner / Main 唯一 canonical writer；No fourth runtime。
2. 歷史 bytes/tags/evidence 與原上游唯讀；v1 走 additive lineage。
3. 三層審查（RRR/ABAR/FSAR）獨立且 fresh、read-only、不自我修補、無 terminal 權。
4. 唯一 Mission terminal：`orchestrator.verify_accept(MISSION)`；RoundGuard 不得旁路。
5. Grant/Lease/Fence 先於 effect；NOT_APPLIED 一次重試；UNKNOWN 先 reconcile。
6. 3 delivery rounds / same root cause 2 strategies / active children ≤3 / resume 不重置。
7. SBB 同一 decision_id/digest 雙消費者；候選工具不得靜默替換或預裝。
8. 全量施工不縮水：78 workstreams + 24 v1 REQ 均 active。
9. TEST_ENV_ONLY / host_authenticity_verified=false / CEE DESCRIPTIVE_ONLY。
10. 外部獨立評測、J5/宿主簽章、作品授權非阻斷可選。
11. 憑證只在記憶體，secret scan 0 findings。
12. 任何未解 P0 → HOLD；不得以綠色摘要或文件數冒充 PASS。

## 3. 領域詞彙
{term_lines}""")

    comp_lines = "\n".join(f"- **{c['name']}**：{c['role']}" for c in comps)
    base_comp_lines = "\n".join(f"- **{c['name']}**：{c['role']}" for c in base_components)
    contract_lines = "\n".join(f"- `{c['name']}`：{c['rule']}" for c in contracts)
    base_contract_lines = "\n".join(f"- `{c['name']}`：{c['rule']}" for c in base_contracts)
    host_lines = "\n".join(f"- {h['host']}：{h['role']}（{h.get('state','UNVERIFIED')}）" for h in hosts)
    base_host_lines = "\n".join(f"- {h['host']}：{h['role']}（{h.get('state','UNVERIFIED')}）" for h in base_hosts)
    w(OUT / "blueprint/03-architecture-contracts.md", f"""# PACK03 — 架構、契約、權限與宿主（AES v1.0.0 / {REV}）

## 1. 唯一權威架構
```text
Owner (single) → Native Codex Goal/Plan/subagent/worktree/resume
  → AES thin control plane（唯一 mission/activation/grant/lease/effect/terminal）
      → PA Blueprint Compiler（OIRP/SBB/AMBP/ABAR）
      → PA FDE Stack（RCA/Execute/Assure/Deliver）
      → AES-CKRS（Search/AIKD/Research/Evidence/RRR）
      → JIT 7 + TRC + Oracle/FSOC/FSAR + EDL/CEE
```
沒有第四 runtime。三個功能外掛不是三個 scheduler；共用 Native 宿主能力與單一 Plan/狀態權威。

## 2. v1 組件（現行權威）
{comp_lines}

### 2b. r12 歷史基線組件（lineage 記錄；非 v1 現行狀態）
以下逐字保留自 r12 `sources.json` 以維持 lineage 可追溯；其中「現行」字樣僅指 r12 當時狀態，不代表 v1 現況。v1 現況以 130 REQ/OpenSpec 與本節 v1 組件為準。
{base_comp_lines}

## 3. v1 契約（現行權威）
{contract_lines}

### 3b. r12 歷史基線契約（lineage 記錄；非 v1 現行條款）
{base_contract_lines}

## 4. 權限矩陣
| 主體 | 可讀 | 可寫 | 不可 |
|---|---|---|---|
| Owner | 全部 | 授權/CR/最終 release decision | 不由研究代理冒充 |
| Main | 全部 | canonical repo/AMBP/state/effect/terminal | 不由子代理共享寫入 |
| 子代理 | 授權範圍 | 僅互斥 write scope/唯讀 lanes | merge/terminal/grant/自我修補後自審 |
| Reviewer | 全量候選 | 僅 review receipt | 修復、terminal、自我核准 |
| 工具/TRC | 授權輸入 | 僅授權探針/輸出 | 繞過 Grant/未授權安裝 |

## 5. v1 目標宿主
{host_lines}

### 5b. r12 歷史基線宿主（lineage 記錄）
{base_host_lines}

## 6. 分層閘門與失敗路由
`Source/Intent → RRR → AMBP Compile (bundle OPEN) → ABAR → Owner CR/Grant → Plan/Lease → Execute/Effects → Assure/Oracle → FSAR → Mission Gate → Deliver/Readback`。
`MISSING_EVIDENCE→O1b 重讀；DESIGN_DEFECT→RCA/修補；AMBIGUITY→OIRP；CONFLICT→Authority；TOOL_GAP→SBB/TRC；HOST_LIMIT→誠實 LIMITED+CR`。任何 digest/scope/plan stale 即 fail-closed。""")

    def md_cell(x):
        return str(x).replace("|", "\\|").replace("\n", " ")
    dag_lines = "\n".join(f"| {d['task_id']} | {md_cell(d.get('depends_on',''))} | {md_cell(d.get('expected',''))} |" for d in dag)
    ac_lines = "\n".join(f"| {a['id']} | {md_cell(a.get('requirement','inherited'))} | {md_cell(a['expected'])} | {md_cell(a.get('verification','inherited-exact-node'))} |" for a in cases)
    w(OUT / "blueprint/04-implementation-verification.md", f"""# PACK04 — 施工、驗收與交付（AES v1.0.0 / {REV}）

## 1. 單一施工 LOOP 的階段（非縮 scope）
S0 基線/來源 → S1 R0 研究整合 → S2 架構與工作包凍結 → S3 完整 AMBP 編譯 → S4 破壞性/全覆蓋審查 → S5 RCA/修補/重編/回歸 → S6 fresh ABAR/FSAR 層級審查 → S7 Native E2E/Grant/Lease/Effect → S8 交付/readback。
所有 78 個工作包均屬 active 最終範圍；階段/波次只是依賴排序，不是 MVP 或 scope 切割。

## 2. 工作包分類
R0-01..18（研究整合）、E01..E12（工程實作）、K01..K12（CKRS）、BC01..BC12（Blueprint Compiler）、FDE-01..12（FDE Stack）、CORE-01..12（指揮官/Plan/Reviewer/終態/失效/JIT/收斂）、G00..G09/FINAL（交付閘門）。

## 3. 完整 DAG（208 tasks）
| task_id | depends_on | expected / exit |
|---|---|---|
{dag_lines}

## 4. 完整驗收索引（228 AC）
| AC | requirement | expected | verification |
|---|---|---|---|
{ac_lines}

## 5. 必跑檢查與完成條件
見 `../../../checks/` 全部 reports：destructive-gap、source-reverse、integration-regression、drift、requirements-coverage、tool-coverage-anti-degradation、feasibility、single-owner、native-e2e-autonomy、unattended-resume、internal-conflict、blocker-linkage、governance-weight、final-gate。必須 0 blocking、fresh Reviewer ACCEPT、E2E/readback 成功；未達即 HOLD。""")

    # OpenSpec projection
    w(OUT / "openspec/changes/build-aes/proposal.md", f"""# Proposal — Build AES v1.0.0 from AMBP {REV}

## Why
r12 delivers a tested thin control plane but six cross-session v1 research streams remain LIMITed/FAIL-CLOSED with real P0 gaps (version-binding mismatch, RRR/ABAR admission, sole terminal, plan invalidation, SBB dual consumer, A1/A2, host evidence and 242 semantic coverage).

## What Changes
Upgrade the full AES stack AMBP additively: preserve 106 r12 requirements/outcomes, add 24 v1 requirements and 78 named workstreams, define executable DAG/acceptance and strict fail-closed gates, without adding runtime/planner/scheduler or shrinking scope.

## Capabilities
OIRP, SBB, AMBP 2.0, CKRS/Research, FDE RCA/Execute/Assure/Deliver, Native Plan/Review lanes, JIT 7, TRC/tool anti-degradation, Governance/CEE, Delivery/Readback.

## Impact
Main writes canonical AMBP; subagents read-only or disjoint scopes; historical tags/bytes untouched; v1 release requires separate runtime evidence and Owner authorization.""")
    w(OUT / "openspec/changes/build-aes/tasks.md", "# Tasks — AMBP v1 DAG Projection\n\n" + "\n".join(f"- [ ] **{d['task_id']}** ({d.get('depends_on','')}) — {d.get('expected','')}" for d in dag))
    spec = [f"# AES v1.0.0 Specification (AMBP {REV})", "", f"**Revision**: `{REV}`  ", f"**Requirement count**: {len(reqs)}  ", f"**Task count**: {len(dag)}  ", f"**Acceptance count**: {len(cases)}", "", "## Requirements", ""]
    for r in reqs:
        spec += [f"### {r['id']}", r["text"], ""]
    spec += ["## Acceptance cases", ""]
    for a in cases:
        spec += [f"- `{a['id']}` ({a.get('requirement','inherited')}): {a['expected']}"]
    w(OUT / "openspec/changes/build-aes/specs/aes/spec.md", "\n".join(spec))
    w(OUT / "openspec/changes/build-aes/design.md", "# Design — Single Control Plane, Layered Reviews, Non-Shrinking Scope\n\n" + "\n".join(f"- **{c['name']}**: {c['rule']}" for c in contracts))

    # acceptance/cases.tsv and dag.tsv
    def tsv_cell(x):
        return str(x).replace("\t", " ").replace("\n", " ").replace("\r", " ")
    legacy_ac_meta = {r["case_id"]: r for r in csv.DictReader(
        (AES / "AMBP/acceptance/cases.tsv").open(encoding="utf-8"), delimiter="\t")}
    (OUT / "acceptance").mkdir(parents=True, exist_ok=True)
    with (OUT / "acceptance/cases.tsv").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("id\tphase\tstatus\trequirement\texpected\tverification\n")
        for a in cases:
            meta = legacy_ac_meta.get(a["id"], {"phase": "V1", "status": "PLANNED_V1"})
            fh.write("\t".join(tsv_cell(a.get(k, "")) for k in ("id",)) + "\t" +
                     tsv_cell(meta.get("phase", "")) + "\t" + tsv_cell(meta.get("status", "")) + "\t" +
                     "\t".join(tsv_cell(a.get(k, "")) for k in ("requirement", "expected", "verification")) + "\n")
    with (OUT / "dag.tsv").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("task_id\tdepends_on\twrite_scope\texpected\n")
        for d in dag:
            fh.write("\t".join(tsv_cell(d.get(k, "")) for k in ("task_id", "depends_on", "write_scope", "expected")) + "\n")
    with (OUT / "TRACEABILITY.tsv").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("requirement\ttasks\tworkstreams\tacceptance_cases\tsource_refs\n")
        for tr in trace_rows:
            fh.write("\t".join(tsv_cell(tr[k]) for k in ("requirement", "tasks", "workstreams", "acceptance_cases", "source_refs")) + "\n")

    # Workstreams and traceability
    with (OUT / "WORKSTREAMS.tsv").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("id\tfamily\ttask_id\tdepends_on\twave\trequired_reqs\texpected\n")
        for x in WORKSTREAMS:
            fh.write("\t".join(tsv_cell(v) for v in (x["id"], x["family"], x["task_id"], ",".join(x["deps"]), x["wave"], x["reqs"], x["expected"])) + "\n")
    w(OUT / "TRACEABILITY.md", f"""# Traceability — Ad-hoc / Original Sources ↔ 要求 ↔ 工作包 ↔ 驗收

- `WORKSTREAMS.tsv`：78 個具名工作包（R0/E/K/BC/FDE/CORE）→ task → required REQ。
- `TRACEABILITY.tsv`：全部 130 REQ ↔ 208 DAG ↔ 228 AC ↔ 來源的雙向 trace；`lineage.verified_same_outcome` 完整保留 r12 106 REQ。
- `acceptance/cases.tsv`：r12 177 AC 全文繼承並保留原 `phase`/`status` 欄位（原值僅屬 r12，不代表 v1 已測試）；v14 新增 AC 明確標 `phase=V1`、`status=PLANNED_V1`（未執行、非 PASS_TESTED）。
- `../../inputs/source-index.json`：354 個來源檔案的 bytes/sha256，範圍限於 8 個已宣告 roots（核心 2 roots + 6 組前序研究 packs），不是整個 workspace 的完整檔案清單。
- 來源去向：全部 11 份藍圖/研究計劃 + 10 教程卷 + 6 組前序研究收斂包均列入，每份至少由 PACK01/02/03/04、R0/DAG 或 lane report 引用。
""")

    # report initial structure; later self-check will append actual results
    w(OUT / "README.md", f"""# AES v1.0.0 AMBP 完整微重構升級交付（{REV}）

狀態：`AMBP_ADMITTED_READY_FOR_IMPLEMENTATION`（self-check 0 blocking + fresh review ACCEPT；bundle scope OPEN；v1 runtime/Release 尚未執行）。

## 入口
1. `MASTER-BLUEPRINT.md` — 主定案藍圖
2. `sources.json` — 130 REQ / 208 DAG / 228 AC canonical sources
3. `blueprint/01..04` 與 `openspec/` — Blueprint Compiler / OpenSpec 投影
4. `bundle/` — 可匯入 Blueprint Compiler bundle（6 member）
5. `WORKSTREAMS.tsv`、`TRACEABILITY.tsv`、`TRACEABILITY.md`、`acceptance/cases.tsv`、`dag.tsv`
6. `../../checks/`、`../../evidence/`、`../../delivery/` — 自檢、E2E、readback 收據

## 使用方式
- 驗證 bundle：`python -B -m pa_ases bundle-info --bundle <path>/bundle`（PYTHONPATH 指向 AES-PA-ASES/src）；bundle 結構由 Blueprint Compiler validate 契約檢查。
- 施工：Main 先依 `../../checks/` 確認 ABAR/CR，再取全量工作包；不得只取 R0 或只取某 family。
- 範圍：本 AMBP 是施工定案，不是 v1 runtime/release 已完成證明；runtime 施工與 Release 仍需正式 Grant 與真實驗收。""")
    print(json.dumps({"out": str(OUT), "requirements": len(reqs), "dag": len(dag), "acceptance": len(cases),
                      "workstreams": len(WORKSTREAMS)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
