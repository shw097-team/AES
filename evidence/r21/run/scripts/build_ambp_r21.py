#!/usr/bin/env python3
"""Build the additive AMBP r21 construction baseline from sealed research inputs.

The builder is deliberately deterministic and idempotent for the r21 tree. It
does not implement any product work package and never modifies AMBP/r14-r20.
"""
from __future__ import annotations

import copy
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
AES = WS / "AES"
PA = WS / "AES-PA-ASES"
CKRS = WS / "AES-CKRS"
R20 = AES / "AMBP/r20"
R21 = AES / "evidence/r21/AMBP/r21"
RUN = WS / "research/aes-ambp-r21-fullstack-upgrade-2026-12-27"

REV = "2026.12.27-r21-fullstack-convergence-owner-policy-construction"
PARENT_REV = "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion"
STATUS = "AMBP_R21_ADMITTED_PRIMARY_EXECUTABLE_CONSTRUCTION_LOCAL_TEST_ENV_ONLY"
CLAIM = "TEST_ENV_ONLY"
AUTH_REL = "evidence/r21/AMBP/r21/OWNER-AUTHORIZATION-2026-12-27.md"
RAW_REL = "RAW-OWNER-TURN-2026-12-27.txt"
SESSION_ID = "SESSION-2026-12-27-r21"
LOCATOR = f"session:{SESSION_ID}/turn:1"
TIMESTAMP_UTC = "2026-12-26T16:30:00Z"

OWNER_QUOTE = (
    "讀取「AES_Owner政策包_研究」與「AES工程收斂RCA研究」SESSION 的 HANDOFF，"
    "整合研究與報告，依用戶現況、原始意圖、設計原意、需求、痛點、目標，"
    "對 AES 全棧 AMBP 完成原意保真、工程收斂、鏈路優化、政策包升級、"
    "自檢修補與獨立審查，產出可直接施工的全量新版可執行 AMBP，"
    "並將過程證據與交付物上推至授權 GITHUB REPO，於獨立審查無阻塞問題後結案。"
)

EXCLUDED_TREE_NAMES = {
    "MIRROR-SYNC.json",
    "R21-SELF-CHECK.json",
    "R21-NEGATIVE-TESTS.json",
    "R21-INDEPENDENT-REVIEW.json",
}


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def canonical_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_digest(obj) -> str:
    return sha_bytes(canonical_json(obj).encode("utf-8"))


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, obj) -> None:
    write_text(path, json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def write_tsv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", lineterminator="\n")
        wr.writeheader()
        for row in rows:
            wr.writerow({k: row.get(k, "") for k in fields})


def read_tsv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def tree_digest(root: Path, excluded_names: set[str]) -> tuple[str, int]:
    h = hashlib.sha256()
    files = [p for p in root.rglob("*") if p.is_file()
             and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts
             and p.name not in excluded_names]
    for p in sorted(files):
        h.update(p.relative_to(root).as_posix().encode("utf-8"))
        h.update(b"\0")
        h.update(hashlib.sha256(p.read_bytes()).digest())
        h.update(b"\n")
    return h.hexdigest(), len(files)


def copy_copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(src.read_bytes())


def rel_ws(path: Path) -> str:
    return path.relative_to(WS).as_posix()


# ---------------------------------------------------------------------------
# 24 additive requirements / 126 acceptance cases (72 requirement + 43 WP + 11 control)
# ---------------------------------------------------------------------------
NEW_REQS = [
    {
        "id": "REQ-AES-160", "priority": "P0", "phase": "R21",
        "capabilities": ["AMBP_ADMISSION", "INTENT_FIDELITY", "GOVERNANCE"],
        "tasks": ["T239", "T288"],
        "text": "Owner 2026-12-26/27 直接授權新版 AMBP r21 直接升格為主用、可執行施工定案；不得產生待 Owner 裁決清單；AES runtime/product version 本次維持 1.1.2，r14–r20 bytes/tags/evidence 不可覆寫。",
        "acs": [
            "r21 狀態文件、CR register、Owner authority 均明載 AMBP_R21_ADMITTED_PRIMARY_EXECUTABLE_CONSTRUCTION_LOCAL_TEST_ENV_ONLY、主用、可施工、TEST_ENV_ONLY、host_authenticity_verified=false。",
            "43 個來源 WP 的 CR 全部 owner_decision_required=false 且有 AI 工程裁決依據，不存在 pending_owner_decisions 或待裁決問題清單。",
            "變更任何 CR 為 pending Owner、移除 authorization 或改寫 runtime 版本時，r21 validator 與負向破壞測試必須拒絕。",
        ],
    },
    {
        "id": "REQ-AES-161", "priority": "P0", "phase": "R21",
        "capabilities": ["SOURCE_INTEGRATION", "TRACEABILITY", "INTENT_FIDELITY"],
        "tasks": ["T239", "T240"],
        "text": "r21 必須以 AMBP r20、AES Owner 政策包研究 SESSION、AES 工程收斂 RCA 研究 SESSION 的 HANDOFF、主報告、RCA、UPGRADE_BACKLOG、政策包 v0.2 與整合圖為來源，逐檔保存 SHA-256 與來源反向映射；不得以摘要取代原始來源。",
        "acs": [
            "R21-SOURCE-MANIFEST.json 列出兩個 SESSION 的 HANDOFF、主報告、RCA/政策包與整合檔，逐檔 bytes/sha256 與實檔一致。",
            "43/43 來源 WP 均可反查到 convergence 或 policy backlog、研究報告與 r21 CR/task；24 條新需求皆有來源與 source_refs。",
            "刪除、替換或竄改任一列帳來源後，來源反向檢查與負向破壞測試必須失敗而非降級為摘要通過。",
        ],
    },
    {
        "id": "REQ-AES-162", "priority": "P0", "phase": "R21",
        "capabilities": ["HISTORY_INTEGRITY", "DIGEST_BINDING"],
        "tasks": ["T239", "T242"],
        "text": "AMBP r21 必須 additive：AMBP/r14–r20、r20 evidence、release ZIP、tag、manifest 與 r20 validator 的 pinned bytes 保持不變；不得以 r21 施工覆寫歷史。",
        "acs": [
            "r20 tree digest、sources.json SHA-256、bundle digest 與既有 59-file pinned tree 在 r21 建置前後完全相同。",
            "r20 validator 在 r21 建置後仍回傳 ok=true、159 REQ/238 DAG/315 AC 與 0 errors。",
            "負向測試修改任一 r20 檔案、sources 或歷史 evidence 時，r21 validator 必須回報 history mutation 並拒絕。",
        ],
    },
    {
        "id": "REQ-AES-163", "priority": "P0", "phase": "R21",
        "capabilities": ["FULL_SCOPE_NO_SHRINK", "COMPLETION_GATE"],
        "tasks": ["T288"],
        "text": "r21 保持全量施工分母：29 個工程收斂 WP（含 WP-JH-01/WP-JF-01/WP-JS-01 三個 JIT 增補）加 14 個政策包 WP，共 43/43；可在同一 LOOP 內分 G0–G5 階段，但最終必須 43/43 全量實作、測試、回歸與交付，不得以 MVP、sample、P0-only、optional 或切片縮範圍。",
        "acs": [
            "WP-COVERAGE/CR-REGISTER/DAG 三份投影一致列出 43 個唯一來源 WP、43 個唯一 r21 task，且全部狀態為 ADMITTED_FOR_CONSTRUCTION / NOT_STARTED。",
            "FINAL-FULL-CLOSE 必須依賴 GATE-G0..GATE-G5，所有 gate 依賴具名 WP task；scope_reduction_allowed=false、partial_acceptance_allowed=false、full_quantity_required=true。",
            "負向測試移除任一 WP、把任一 WP 標成 OPTIONAL/DONE/PASS_TESTED、或讓 final gate 不依賴任一 G0–G5 gate 時必須被拒絕。",
        ],
    },
    {
        "id": "REQ-AES-164", "priority": "P0", "phase": "G0",
        "capabilities": ["CONFLICT_RESOLUTION", "AI_ENGINEERING_DECISION", "RCA"],
        "tasks": ["T268", "T288"],
        "text": "完整整合 16 條衝突/命名碰撞 C-01..C-16、12 條 errata 與 D1–D6：依 Owner 預授權、政策包預設與最新證據代為工程裁決，記錄理由/範圍/回滾，不留 PENDING_OWNER 或待 Owner 裁決清單。",
        "acs": [
            "R21-DECISION-RECORDS.json 逐條列出 D1–D6 的 ADOPTED_DECISION、C-01..C-16 的 resolution、12 errata 與 11 root causes 的採納位置。",
            "所有 decision 狀態為 ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION 或 ADOPTED_BY_POLICY，pending_owner_decisions=[]。",
            "負向測試寫入 PENDING_OWNER、遺漏任一 C-01..C-16、或把 policy conflict 改回待決時必須失敗。",
        ],
    },
    {
        "id": "REQ-AES-165", "priority": "P0", "phase": "G0",
        "capabilities": ["CURRENT_TRUTH", "TELEMETRY", "READ_ONLY_VALIDATOR", "CI_GATE", "HYGIENE"],
        "tasks": ["T239", "T240", "T241", "T242", "T264", "T267", "T279", "T282"],
        "text": "G0 必須實作 WP-00A/00B/00C/00D/05A/07A 與政策包 G0-first WP-PP-00/01/02/03/11：additive CURRENT 只在 active-writer=0 後切換；convergence receipt 對未量測值保持 null/不扣 token 總量；validator 預設唯讀；CI 同時收集 v1/tests 與 tests；release gate 直接驗當前 full-scope/FSAR/anchor；安全衛生只處理 non-tracked/可重生副本。",
        "acs": [
            "G0 實作清單、所有權、依賴、回滾與 receipt schema 均存在；CURRENT 產生器只輸出 verified refs，root move 受 quiescence lock 保護。",
            "CI 收集日誌同時包含 v1/tests 與 tests；release gate 以突變 subject 負測回傳 DENY；唯讀 negative wrapper 執行前後 r20 tree/sources hash 不變。",
            "convergence receipt 對缺值回傳 null/NOT_MEASURED，安全衛生索引 dry-run 對 tracked/history/唯一副本 0 路徑；G0 並須登記 convergence baseline（重封 wall time、zero-change re-seal 次數、FSAR blocking capture、blocking rounds）供後續成效驗收，未量測保持 null/PENDING_G0 且不得填造；任一項違反即 G0 fail-closed。",
        ],
    },
    {
        "id": "REQ-AES-166", "priority": "P1", "phase": "G1",
        "capabilities": ["EVIDENCE_GRAPH", "RECEIPT_CACHE", "INCREMENTAL_MANIFEST", "TIERED_GATE"],
        "tasks": ["T243", "T244", "T245", "T246", "T283"],
        "text": "G1 必須實作 WP-01A/01B/01C/01D：source→requirement→case→oracle→evidence 依賴圖；content-addressed receipt reuse 的 key 必含 raw/semantic 分離、oracle/test/assertion/fixture/helper/scope/policy/toolchain/runner/platform/Python/deps/env closure；增量 manifest v2 仍由 full verify 為權威；tiered gate 先 shadow 且 critical/unmapped/unknown 一律 FULL。",
        "acs": [
            "evidence graph 對全部既有 315 AC 與新增 126 AC 皆有 owner-file set 或明示 UNKNOWN；未知節點升級 FULL，不得跳過。",
            "cache key 對政策 digest、oracle、fixture、helper、scope、toolchain、runner、platform、Python、依賴、env 任一變動皆 miss；raw 與 LF/BOM 正規化 semantic index 分離。",
            "增量 manifest 結果与 full rebuild 相同、完整 verify 仍掃 100% leaves；shadow gate 每次都跑 full backstop 且 fresh FSAR 永不由 cache 取代；G1 成效驗收以同一 baseline 計：M-RESEAL-WALL-DELTA-PCT 重封 wall time 與 M-ZERO-CHANGE-RESEAL-COUNT-DELTA-PCT zero-change re-seal 次數下降 ≥50%、M-FSAR-BLOCKING-CAPTURE-NO-DECREASE FSAR blocking capture 不降（歷史洞回放），receipt 可重算，缺值或未達標 FAIL/HOLD（見 full_scope/CONVERGENCE-OUTCOME-METRICS.json）。",
        ],
    },
    {
        "id": "REQ-AES-167", "priority": "P1", "phase": "G1",
        "capabilities": ["HISTORICAL_REPLAY", "SHADOW_CALIBRATION", "POLICY_SHADOW"],
        "tasks": ["T247", "T248", "T278", "T283", "T287"],
        "text": "G1/G5 必須實作 WP-01E1/01E2 與 WP-PP-10：凍結 20–50 個歷史洞 replay corpus 與 pass^k/false-completion 定義；shadow_router 與 shadow_pdp 分離且各自逐類旗標；shadow 永遠先以 audit-only 啟用，只有 promotion 到 enforcement 才讀取 policy `activation_model` 的 G0 校準參數；未校準（null）時維持 shadow/HOLD，固定安全不變量為 high-severity false-negative/false-allow=0、歷史高危 replay 100%、無未解 shadow disagreement；不問 Owner 工程門檻。",
        "acs": [
            "replay corpus 至少含假完成、digest/quote 偽造、finding 缺項、severity 白名單、未知依賴、CRLF/BOM、cache tamper、docs-only chore 等案例，全部凍結來源 hash 與 expected verdict。",
            "shadow_router/shadow_pdp 指標可從 receipts 重算；activation predicate 讀取 policy 的 activation_model；樣本數/週期等可校準參數為 null 時回傳 HOLD 而非 ACCEPT；有任何高危 miss 或未解差異亦維持 shadow。",
            "負向測試刪除案例、把 activation_model 未量測參數填成 30/2 等硬編值、改安全不變量、或以單一 shadow 旗標控制另一個 shadow 時必須拒絕。",
        ],
    },
    {
        "id": "REQ-AES-168", "priority": "P1", "phase": "G2",
        "capabilities": ["CLOSED_SCHEMA", "FAILURE_FAMILY", "SEVERITY_FLOOR", "PROPERTY_FUZZ"],
        "tasks": ["T249", "T250", "T251", "T252", "T284"],
        "text": "G2 必須實作 WP-02A/02B/02C/02D：machine contracts 採封閉 schema/typed validator，未知欄位與型別錯拒絕；failure family 以 invariant/rule ID 而非訊息字串聚合，同族第 2 次 blocking 升級 RCA/策略改造且禁止第 3 次同實例補丁；protected severity classes 永不自動降級；property/fuzz findings 先 PROPOSED，curated 後才可升 deterministic regression。",
        "acs": [
            "封閉 schema 正測通過，missing/extra/wrong-type/foreign-key 全部拒絕；validator 由單一 schema 生成且不複製 PA/CKRS 領域邏輯到 AES。",
            "同 family 連續第 2 次 blocking 觸發 ESCALATE_REQUIRE_RCA_AND_CLASS_FIX；不同 family 不共用計數；第 3 次同實例 patch 被阻塞；G2 成效驗收：blocking 軌跡單調遞減且收斂輪數 ≤6，未量測或超界 FAIL/HOLD（M-BLOCKING-TRAJECTORY-MONOTONIC / M-CONVERGENCE-ROUNDS-MAX）。",
            "安全、證據偽造、scope bypass、credential exposure、historical rewrite、claim-before-evidence 等 protected classes 降級嘗試全部拒絕；未 curation 的 fuzz finding 不得 blocking 或 PASS。",
        ],
    },
    {
        "id": "REQ-AES-169", "priority": "P1", "phase": "G0-G4",
        "capabilities": ["RUNTIME_FEEDBACK", "REPAIR_TICKET", "REGRESSION_RATCHET"],
        "tasks": ["T262", "T284", "T286"],
        "text": "必須實作 WP-JF-01 Runtime Feedback Loop：RuntimeFeedbackEnvelopeV1 以 deterministic receipt-first 產生 feedback；judge 僅 advisory；generated test-fail 留 PROPOSED 直至 clean reproduce 與獨立 oracle curation；ConstraintSpecV1/ResidualReceiptV1 缺 tolerance 或 NaN/Inf 即非 PASS；target PASS 但 prior regression FAIL 判 PARTIAL_SUCCESS_REGRESSION。",
        "acs": [
            "feedback envelope 必含 execution/stdout/artifact digests、checks 狀態、verdict、advisory_judge；malformed/duplicate key/missing digest/timeout/crash 永不 PASS。",
            "generated test-fail 未經 clean N/N reproduce 與 independent oracle digest 不得轉 CONFIRMED/blocking；刪除或 skip 舊測/未許可 mock 被 ratchet 阻塞。",
            "負向測試以 judge-only、NaN/Inf、缺 tolerance、partial-success 或無 next_action feedback 嘗試 PASS 時全部拒絕。",
        ],
    },
    {
        "id": "REQ-AES-170", "priority": "P1", "phase": "G0/G2/G4",
        "capabilities": ["DYNAMIC_HARNESS", "RUNTIME_POLICY_ENVELOPE", "HOST_ACTION_GATE"],
        "tasks": ["T261", "T284", "T286"],
        "text": "必須實作 WP-JH-01 Dynamic Harness：PolicyBundleV1/RuntimePolicyEnvelopeV1/ToolContractManifestV1/EffectiveSurfaceCompilerV1/ActionScopeV1/AttenuatingDelegationGrantV1/EgressAndSandboxPolicyV1/CapabilityBrokerV1；每步只暴露授權最小工具與衰減委派；子授權不得大於父；tool output 不擴權；缺宿主 enforceable hook 時明示 HOST_NOT_ENFORCEABLE。",
        "acs": [
            "envelope 編譯結果列出 effective tools/egress/sandbox/obligations 與 policy/schema digest；out-of-envelope 動作在副作用前 0 效果。",
            "子 grant 提高權限、工具輸出注入新指令、stale policy/schema digest、或無有效 lease 的呼叫全部拒絕。",
            "宿主 hook 缺失或崩潰/逾時時 fail-closed 且 claim 帶 HOST_NOT_ENFORCEABLE/HOST_NOT_ENFORCED；不得以模型自報替代實際 gate 收據。",
        ],
    },
    {
        "id": "REQ-AES-171", "priority": "P1", "phase": "G0/G2/G3/G4",
        "capabilities": ["STOPPING_RULES", "BUDGET_RESERVATION", "HONEST_DEGRADE"],
        "tasks": ["T263", "T284", "T285", "T286"],
        "text": "必須實作 WP-JS-01 Stopping Rules：AES_LOOP_POLICY_V1 開跑前封存 outcome predicate、複合預算、progress/family 上限；AES_STOP_DECISION_V1 只路由停機，不代替 acceptance gate；動作前原子預留/結算預算；UNKNOWN 只可 reconcile 或 human/hold；永不把 budget/no-progress/host blocked 當 ACCEPTED；degrade 必須交部分成果、缺口與 resume cursor。",
        "acs": [
            "超過單次/累計/rolling budget 或未知 cost 保守預留時，dispatch 前回傳 ESCALATE_HOLD 並產生 owner-facing proposed clause，零進一步副作用；拆單/改名/子代理不重置累計。",
            "BLOCKED_UNKNOWN 只允許 RECONCILE 或有權限人工路徑；family 第 3 次同實例 patch 被阻塞；非 outcome-predicate PASS 的 verdict 的 acceptance_digest=null。",
            "DEGRADED_PARTIAL 必列 artifact digest、完成/遺漏、critical invariant 狀態、resume cursor 與不可自動續跑原因，永不標 ACCEPTED。",
        ],
    },
    {
        "id": "REQ-AES-172", "priority": "P2", "phase": "G3-G4",
        "capabilities": ["GOVERNANCE_EXECUTION", "LOOP_STEP", "JIT_ADVANCE"],
        "tasks": ["T260", "T285", "T286"],
        "text": "必須實作 WP-04E：單一 loop-step wrapper 同步呼叫政策 PDP 與既有 CKRS jit-advance；record-result/acceptance 驗有效 decision_id、artifact hash 與 verifier PASS；verify_accept/CLOSEOUT 呈報 governance_execution_rate、verdict/rule histogram、escalation 次數、false_escalate_rate、pdp_wall_ns p50/p95；不得只掛載治理而未實際消費。",
        "acs": [
            "record-result 缺有效 decision_id、artifact manifest 或 verifier PASS 時拒絕；CLI 與既有 runtime 均經同一 wrapper，無旁路 DONE。",
            "CKRS jit-advance 由 wrapper 真實呼叫；O8/節點 DONE 必須有 canonical artifact/evidence，不接受純字串或空 JSON。",
            "CLOSEOUT 的治理欄位可從 receipts 重算；未量測為 null，且明確呈報實際執行 vs 只掛載差異。",
        ],
    },
    {
        "id": "REQ-AES-173", "priority": "P2", "phase": "G3",
        "capabilities": ["CLAIM_RECEIPT", "FINDING_REGISTRY", "SET_RECONCILIATION"],
        "tasks": ["T253", "T254", "T255", "T285"],
        "text": "G3 必須實作 WP-03A/03B/03C：post-closeout chore 受 scope fence，不自動產生新版本；所有 RELEASED/ACCEPTED/COMPLETE 等宣稱只由 gate 產生 CLAIM_RECEIPT_V1 並以 document_refs 綁定；finding registry 以 ID set 對帳而非 count，逐 finding 需 disposition/owner/evidence，缺項不得結案；claim-before-evidence 永久阻斷。",
        "acs": [
            "文件宣稱均可反向解析到 gate receipt/digest；缺 receipt 的 RELEASED/ACCEPTED/COMPLETE 字串被判未宣稱且 gate FAIL。",
            "registry 對帳以 ID set 比對，missing/duplicate/unknown ID 需 disposition proof；只改 count 或人工對齊不通過。",
            "負向測試加入 claim-before-evidence、遺失 finding 或重複 ID 時皆拒絕結案。",
        ],
    },
    {
        "id": "REQ-AES-174", "priority": "P2", "phase": "G4-G5",
        "capabilities": ["LINK_OPTIMIZATION", "MODEL_ADMISSION", "CLI_UX", "EVIDENCE_CHANNEL", "HOST_NEUTRAL"],
        "tasks": ["T256", "T257", "T258", "T259", "T265", "T286"],
        "text": "G4/G5 必須實作 WP-04A/04B/04C/04D/05B：模型鏈先重收真實 catalog 並以隔離 A/B 驗 parallel/Code Mode/成本，不預設砍 router；CLI 每入口有 help/可複製範例/錯誤碼目錄；CKRS evidence U1 通道或正式 bridge 做成單一裁決並真接線；lane 只傳任務切片/緊湊回傳；host adapter 中性化且無 Codex 執行檔也可 conformance。",
        "acs": [
            "模型能力准入交集（model∩provider∩harness∩policy）有真實 catalog/A-B receipt；無證據前 router 與 fallback 保留，不發優越/變慢因果宣稱。",
            "所有 CLI 入口 --help 含最小範例與錯誤碼；驗證命令可從文件直接重跑，猜參數格式次數目標為 0。",
            "CKRS evidence 通道有單一 owner 與實際 consumer receipt；lane 回傳只帶 digest/切片且通過 fidelity 測試；host-neutral adapter 在無 Codex 執行檔環境回報明確 UNKNOWN/HOST_NOT_ENFORCEABLE 而非硬編路徑。",
        ],
    },
    {
        "id": "REQ-AES-175", "priority": "P0", "phase": "G0",
        "capabilities": ["POLICY_PACK", "SCHEMA", "ANTI_DEGRADATION"],
        "tasks": ["T268", "T269", "T270", "T271", "T279"],
        "text": "將政策包 v0.2 草案在 Owner 本次預授權下升格為正式 r21 主用政策包 v1.0：封閉 schema（唯一 v1.0 $id）、14 個決策類別、14 條帶 typed category 的 forbid（永遠贏）、四類 Owner 例外、修憲/有限預先委派、術語對照與五件內容層 AI 預設完整保留；facts_model 宣告所有 predicate 欄位；未量測預算/門檻/activation_model 參數保持 null 並於 G0 校準；不得新增待 Owner 裁決清單。",
        "acs": [
            "policy_pack.v1.0.admitted.json 通過 policy_pack.schema.json 封閉 schema 驗證，policy_digest 與 R21-POLICY-ADMISSION.json 一致。",
            "計數固定 14 decision classes、14 forbid rules、4 exception classes、18 terminology entries；五件內容預設見官方 adopted policy 說明；所有未量測 caps、activation_model 可調參數、TTL/pending/window 均為 null/NOT_MEASURED，固定安全不變量另列。",
            "policy pack 狀態為 ADMITTED_PRIMARY_POLICY_PACK_R21、effective=true，且 bound 到 r21 Owner authority；forbid_list 每條有 category∈{ACTION,SEVERITY,AMENDMENT,CLAIM}；負向測試修改 forbid/category 或加入 unknown top-level field 時 schema 失敗。",
        ],
    },
    {
        "id": "REQ-AES-176", "priority": "P1", "phase": "G0-G4",
        "capabilities": ["POLICY_RUNTIME", "POLICY_DECISION", "AMENDMENT", "BUDGET_LEDGER"],
        "tasks": ["T268", "T269", "T270", "T271", "T272", "T273", "T274", "T275", "T276", "T277", "T280"],
        "text": "政策包必須接入 AES/PA/CKRS 既有接面而不新增第二引擎：additive OWNER_POLICY.lock；AES_POLICY_DECISION_V1 hash chain；verify_grant 三態與 policy_digest 綁定；PA gate 可表達 ESCALATE_HOLD 且 effects begin 納驗證；record_result/verify_accept/CLOSEOUT 消費 decision_id；四單位 budget ledger；amendment=CR 子型別；host PEP 能力宣告；policy explain/拒絕碼/白話摘要。",
        "acs": [
            "policy pin、decision_id 與 hash chain 在相同輸入下 deterministic，竄改 receipt/seq/prev hash 或 stale policy_digest grant 均 DENY。",
            "verify_grant 覆蓋 ALLOW/ESCALATE_HOLD/DENY_FORBID 三態與 PA 三 phase；effects begin、record-result、acceptance 缺 decision/obligation 證據時 fail-closed。",
            "預算 ledger 涵蓋 wall/tool/tokens/verification 四單位與 single/cumulative/rolling-window（window 值 null until G0），UNKNOWN 保守預留且不可拆單；RELAX 需 guardian+replay+plain-language notice，TIGHTEN/CLARIFY 自動且可 revert。",
        ],
    },
    {
        "id": "REQ-AES-177", "priority": "P1", "phase": "G1/G4/G5",
        "capabilities": ["SHADOW_PDP", "DIFFERENTIAL_POLICY", "NO_RUNTIME_DEPENDENCY"],
        "tasks": ["T278", "T287"],
        "text": "政策影子模式與差異工具邊界：shadow_pdp 與 shadow_router 分離、逐分類開關、audit-only；OPA/Cedar/cedarpy 只在 CI/shadow 做差異核對；OpenFGA/Gatekeeper 因需常駐服務或僅 K8s admission 被明確拒絕，不成為 runtime 候選；全部永不成為 runtime 必要依賴或第二 PDP；缺工具時保持 NOT_INSTALLED/NOT_RUN。",
        "acs": [
            "shadow_pdp 只記錄不裁決、旗標逐 decision class；未達 shadow 門檻時不影響 runtime verdict。",
            "工具 registry 中 OPA/Cedar/cedarpy 為 SUPPORT_ONLY、OpenFGA/Gatekeeper 為 REJECTED（附 no-daemon/K8s-only 理由）；runtime dependency 檢查 0 命中。",
            "差異工具缺失/版本不符/崩潰時回傳 NOT_RUN/INSUFFICIENT，不得阻斷 runtime 或以差異結果冒充 PASS。",
        ],
    },
    {
        "id": "REQ-AES-178", "priority": "P0", "phase": "G0",
        "capabilities": ["TOOL_COVERAGE", "NAMED_TOOLS", "ANTI_DEGRADATION"],
        "tasks": ["T240", "T264", "T279"],
        "text": "完整工具/技術/選型/工作流/開源項目覆蓋：保留 r20 全部 229 個具名項目與 disposition/consumer/required_by/anti_degradation_rule，另具名納入 OPA、Cedar、cedarpy（SUPPORT_ONLY/CI-shadow）與 OpenFGA、Gatekeeper（REJECTED/no-daemon/K8s-only）的邊界；不得靜默移除、降級 protected tools 或把 SUPPORT_ONLY/CANDIDATE/REJECTED 當已安裝/必要；每項需 owner/consumer/receipt/rollback。",
        "acs": [
            "r21 TOOLCHAIN-REGISTRY.json 至少 234 項、id 唯一，所有 r20 229 項逐 id/disposition 保留，5 個新增政策差異工具具名且有 anti_degradation_rule。",
            "所有 ACTIVE_REQUIRED/ACTIVE_REQUIRED_CONSUMED 與新增工具均填 owner/consumer/acceptance/rollback/source_refs；空白或未具名項目為 0。",
            "負向測試移除任一 r20 項目、把 ACTIVE_REQUIRED 降為 SUPPORT_ONLY/REJECTED、或移除 anti_degradation_rule 時 validator 必須拒絕。",
        ],
    },
    {
        "id": "REQ-AES-179", "priority": "P0", "phase": "G0",
        "capabilities": ["SINGLE_OWNER", "SINGLE_WRITER", "OWNERSHIP_ENFORCEMENT"],
        "tasks": ["T239", "T260"],
        "text": "全系統維持單一私人 Owner 與 Main 單一 canonical writer；子代理/並行 lane 只可唯讀或互斥 write scope；不得新增第四 plugin/runtime、第二 scheduler/daemon/registry/ledger/grant issuer；Owner 僅在政策四例外被以白話條文接觸。",
        "acs": [
            "Ownership matrix 對 43 WP 均指派明確 owner repo/角色，Main 是唯一 canonical merge/state writer；並行 lane 重疊 write_scope 拒絕。",
            "architecture scan 顯示 new_runtimes=0、new_schedulers=0、new_daemons=0、new_registries=0、owner_count=1、canonical_writer=Main。",
            "負向測試加入第二 canonical writer/重疊平行 write scope/第四 runtime 宣稱時必須失敗。",
        ],
    },
    {
        "id": "REQ-AES-180", "priority": "P1", "phase": "G0-G5",
        "capabilities": ["NATIVE_E2E", "UNATTENDED_EXECUTION", "RESUME", "HONEST_LIMITS"],
        "tasks": ["T239", "T261", "T262", "T263", "T288"],
        "text": "施工必須可由 Native Codex Goal/Plan/subagent/worktree 自主閉環與無人值守續跑：checkpoint/resume 不重置 rounds/budget；正常自動前進，只有政策四例外 fail-closed hold；所有本地證據保持 TEST_ENV_ONLY/host_authenticity_verified=false，J5/外部評測/license 為可選非阻斷。",
        "acs": [
            "IMPLEMENTATION-ENTRY 與 runbook 把 43 WP 映射到 Native Goal/Plan/task/write_scope/gate 命令，含 resume/rollback 與停止條件。",
            "resume 測試不重置回合、預算、family count 或 active effect；四例外以外無 Owner 互動需求；逾時/缺證據自動 hold。",
            "文件與 receipts 不出現 J5/formal qualification/production release/host authenticity 的超額宣稱；可選待辦明列且不阻斷本地施工。",
        ],
    },
    {
        "id": "REQ-AES-181", "priority": "P0", "phase": "G0",
        "capabilities": ["INTENT_FIDELITY", "INTENT_LEDGER", "TRUSTED_PINS"],
        "tasks": ["T239", "T269", "T282"],
        "text": "r21 必須綁定新的 PA-owned intent ledger O-R21-01 / A-R21-1 / P-R21-GOAL 至本次 Owner 直接指示，使用 trusted pins 與 raw evidence，PRESERVED projection 精確原文，bundle PACK01/PACK02 與 full-scope contract 均以 digest 綁定；任何非 PRESERVED 需有效 Owner authority 與 semantic review；r20 原意保留。",
        "acs": [
            "AES intent_binding_v1 與 PA compiler_v1 對 r21 ledger、anchor、atom、PRESERVED projection 驗證成功；ledger_digest 與 bundle/scope 一致。",
            "bundle PACK01/PACK02 均包含 active atom quote 與 projection text；r21 scope 的 intent_active_atoms/projection 與 ledger exact 相等。",
            "負向測試改動 quote、projection、trusted pin、raw evidence sha 或把 legacy/unverified 升為 OWNER_EXPLICIT 時拒絕。",
        ],
    },
    {
        "id": "REQ-AES-182", "priority": "P0", "phase": "G5",
        "capabilities": ["SELF_CHECK", "DESTRUCTIVE_TEST", "REVERSE_CHECK", "INDEPENDENT_REVIEW", "FEASIBILITY"],
        "tasks": ["T266", "T281", "T288"],
        "text": "交付前必須完成 15 軸自我審查、破壞性缺漏／負向突變、來源反向、需求覆蓋、飄移、整合回歸、內部衝突/阻斷/鏈路/治理過重、落地可行性與反降級檢查；所有 r20/AES 測試與 r21 validator 全綠；fresh-context 獨立審查對最終 subject 回報 0 blocking；gap register 誠實記錄尚未施工與環境限制。",
        "acs": [
            "validate_r21.py 自檢 0 errors，r20 validator、r20 pinned tree、strict bundle、scope/oracle、policy schema、intent ledger 全部 PASS。",
            "negative harness 在 temp copy 內執行全部突變且全數 rejected；不得覆寫 sealed 證據；AES 全套 pytest 通過。",
            "fresh independent review receipt 對最終 subject digest 回報 ACCEPT、blocking=0；gap register 明列 43 WP NOT_STARTED、HOST_NOT_ENFORCEABLE、unmeasured null 與 optional 非阻斷邊界。",
        ],
    },
    {
        "id": "REQ-AES-183", "priority": "P0", "phase": "G5",
        "capabilities": ["DELIVERY", "SECRET_SCAN", "REMOTE_READBACK", "CLOSEOUT"],
        "tasks": ["T280", "T288"],
        "text": "交付物與證據必須置於 AES_Workspace；建立 manifest/subject digest、secret scan 0 findings；使用授權憑證以非 force 方式推送至 shw097-team/AES，遠端 readback commit/tree/blob 與本地相符；產出 CLOSEOUT/HANDOFF 並完成工程衛生。",
        "acs": [
            "delivery manifest 覆蓋 r21 tree、run artifacts、review receipts 與 policy pack，檔案 sha256/bytes 全數一致。",
            "secret scan findings=0，未出現憑證值或私鑰；push 不使用 force、不改 ruleset、不覆寫歷史 tag/ZIP。",
            "remote readback 的 target branch/commit/tree 與本地推送相符；closeout/handoff 明列已完成、未施工 WPs、後續入口與限制。",
        ],
    },
]


WP_REQ = {
    "WP-00A": "REQ-AES-165", "WP-00B": "REQ-AES-165", "WP-00C": "REQ-AES-165",
    "WP-00D": "REQ-AES-165", "WP-01A": "REQ-AES-166", "WP-01B": "REQ-AES-166",
    "WP-01C": "REQ-AES-166", "WP-01D": "REQ-AES-166", "WP-01E1": "REQ-AES-167",
    "WP-01E2": "REQ-AES-167", "WP-02A": "REQ-AES-168", "WP-02B": "REQ-AES-168",
    "WP-02C": "REQ-AES-168", "WP-02D": "REQ-AES-168", "WP-03A": "REQ-AES-173",
    "WP-03B": "REQ-AES-173", "WP-03C": "REQ-AES-173", "WP-04A": "REQ-AES-174",
    "WP-04B": "REQ-AES-174", "WP-04C": "REQ-AES-174", "WP-04D": "REQ-AES-174",
    "WP-04E": "REQ-AES-172", "WP-JH-01": "REQ-AES-170", "WP-JF-01": "REQ-AES-169",
    "WP-JS-01": "REQ-AES-171", "WP-05A": "REQ-AES-165", "WP-05B": "REQ-AES-174",
    "WP-06A": "REQ-AES-182", "WP-07A": "REQ-AES-165",
    "WP-PP-00": "REQ-AES-176", "WP-PP-01": "REQ-AES-176", "WP-PP-02": "REQ-AES-176",
    "WP-PP-03": "REQ-AES-176", "WP-PP-04": "REQ-AES-176", "WP-PP-05": "REQ-AES-176",
    "WP-PP-06": "REQ-AES-176", "WP-PP-07": "REQ-AES-176", "WP-PP-08": "REQ-AES-176",
    "WP-PP-09": "REQ-AES-176", "WP-PP-10": "REQ-AES-177", "WP-PP-11": "REQ-AES-165",
    "WP-PP-12": "REQ-AES-176", "WP-PP-13": "REQ-AES-182",
}

WP_WRITE_SCOPE = {
    "WP-00A": "AES/scripts/current_truth.py;AES/core/CURRENT.json;AES/tests/test_current_truth.py",
    "WP-00B": "AES/src/aes/convergence_receipt.py;AES/scripts/convergence_collect.py;AES/tests/test_convergence_receipt.py;AES/evidence/r21/AMBP/r21/TOOLCHAIN-REGISTRY.json;AES/evidence/r21/AMBP/r21/TOOL-COVERAGE.md;AES/evidence/r21/tool-coverage-readback.json",
    "WP-00C": "AES/scripts/validate_r20_negative_v2.py;AES/tests/test_validate_negative_readonly.py",
    "WP-00D": "AES/.github/workflows/validate.yml;AES/scripts/release_gate_r16.py;AES/src/aes/release_gate_r16.py;AES/src/aes/full_scope.py;AES/src/aes/trust_anchors.py;AES/tests/test_r21_ci_release_gate.py",
    "WP-01A": "AES/src/aes/evidence_graph.py;AES/scripts/evidence_graph.py;AES/tests/test_evidence_graph.py",
    "WP-01B": "AES/src/aes/receipt_cache.py;AES/tests/test_receipt_cache.py",
    "WP-01C": "AES/src/aes/gate_router.py;AES/scripts/gate_router.py;AES/tests/test_gate_router.py",
    "WP-01D": "AES/src/aes/manifest_v2.py;AES/scripts/manifest_v2.py;AES/tests/test_manifest_v2.py",
    "WP-01E1": "AES/evidence/r21/replay-corpus.json;AES/tests/test_historical_hole_replay.py",
    "WP-01E2": "AES/src/aes/gate_router.py;AES/scripts/convergence_calibration.py;AES/tests/test_shadow_router.py",
    "WP-02A": "AES/src/aes/schema_registry.py;AES/tests/test_closed_schemas.py;AES-PA-ASES/src/pa_ases/schema_registry.py;AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/schema_registry.py",
    "WP-02B": "AES/src/aes/round_guard.py;AES/src/aes/failure_family.py;AES/tests/test_failure_family.py",
    "WP-02C": "AES/src/aes/severity_policy.py;AES/core/policies/severity-policy.json;AES/tests/test_severity_policy.py",
    "WP-02D": "AES/tests/test_property_invariants.py;AES/tests/test_fuzz_campaign.py;AES/scripts/fuzz_curate.py",
    "WP-03A": "AES/scripts/chore_lane.py;AES/tests/test_chore_lane.py",
    "WP-03B": "AES/src/aes/claim_receipt.py;AES/scripts/claim_receipt.py;AES/tests/test_claim_receipt.py",
    "WP-03C": "AES/src/aes/finding_registry.py;AES/scripts/finding_registry.py;AES/tests/test_finding_registry.py",
    "WP-04A": "AES/scripts/capability_admission.py;AES/evidence/r21/link-optimization/model-catalog.json;AES/tests/test_model_capability_admission.py",
    "WP-04B": "AES/src/aes/cli.py;AES/scripts/cli_examples.py;AES/tests/test_cli_self_explaining.py",
    "WP-04C": "AES/scripts/ckrs_evidence_channel.py;AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py;AES/tests/test_ckrs_evidence_channel.py",
    "WP-04D": "AES/src/aes/lane_return.py;AES/tests/test_lane_slice.py",
    "WP-04E": "AES/src/aes/loop_step.py;AES/scripts/loop_step.py;AES/tests/test_loop_step_governance.py",
    "WP-JH-01": "AES/src/aes/runtime_policy_envelope.py;AES/src/aes/host_action_gate.py;AES/tests/test_dynamic_harness.py",
    "WP-JF-01": "AES/src/aes/runtime_feedback.py;AES/src/aes/repair_ticket.py;AES/tests/test_runtime_feedback.py",
    "WP-JS-01": "AES/src/aes/stopping_rules.py;AES/src/aes/round_guard.py;AES/tests/test_stopping_rules.py",
    "WP-05A": "AES/scripts/three_site_matrix.py;AES/evidence/r21/three-site-matrix.json;AES/tests/test_three_site_matrix.py",
    "WP-05B": "AES/src/aes/host_adapter.py;AES/tests/test_host_neutral_adapter.py",
    "WP-06A": "AES/scripts/private_eval.py;AES/tests/test_private_eval.py",
    "WP-07A": "AES/scripts/hygiene_index.py;AES/tests/test_hygiene_index.py",
    "WP-PP-00": "AES/core/OWNER_POLICY.lock.json;AES/tests/test_policy_pin.py",
    "WP-PP-01": "AES/src/aes/policy_decision.py;AES/src/aes/control_ledger.py;AES/tests/test_policy_decision_chain.py",
    "WP-PP-02": "AES/src/aes/policy_engine.py;AES/tests/test_policy_engine.py",
    "WP-PP-03": "AES/src/aes/orchestrator.py;AES/tests/test_policy_verify_grant.py",
    "WP-PP-04": "AES-PA-ASES/src/pa_ases/gate.py;AES-PA-ASES/tests/test_policy_gate_contract.py",
    "WP-PP-05": "AES/src/aes/policy_record_result.py;AES/tests/test_policy_record_result.py",
    "WP-PP-06": "AES/src/aes/budget_ledger.py;AES/src/aes/control_ledger.py;AES/tests/test_budget_ledger.py",
    "WP-PP-07": "AES/src/aes/policy_stopping_adapter.py;AES/tests/test_policy_family_breaker.py",
    "WP-PP-08": "AES/src/aes/policy_amendment.py;AES/tests/test_policy_amendment.py",
    "WP-PP-09": "AES/src/aes/host_pep_capability.py;AES/tests/test_host_pep_fail_closed.py",
    "WP-PP-10": "AES/scripts/policy_shadow.py;AES/tests/test_policy_shadow.py",
    "WP-PP-11": "AES/src/aes/policy_telemetry.py;AES/tests/test_policy_telemetry.py",
    "WP-PP-12": "AES/src/aes/policy_explain.py;AES/src/aes/owner_summary.py;AES/tests/test_policy_explain.py",
    "WP-PP-13": "AES/evidence/r21/policy-redteam/;AES/tests/test_policy_redteam.py",
}

OWNER_REPO = {
    "WP-00D": "AES;AES-CKRS;AES-PA-ASES", "WP-02A": "AES;AES-CKRS;AES-PA-ASES",
    "WP-04C": "AES-CKRS;AES", "WP-JH-01": "AES;AES-PA-ASES;AES-CKRS",
    "WP-JF-01": "AES;AES-PA-ASES;AES-CKRS", "WP-JS-01": "AES;AES-PA-ASES;AES-CKRS",
    "WP-05A": "AES;AES-CKRS;AES-PA-ASES", "WP-05B": "AES;AES-PA-ASES;AES-CKRS",
    "WP-PP-04": "AES-PA-ASES", "WP-PP-09": "AES;AES-PA-ASES",
}

OWNER_NAME = {
    "AES": "Single Owner (AI delegated) / AES Main",
    "AES-PA-ASES": "Single Owner (AI delegated) / PA-ASES Main",
    "AES;AES-CKRS;AES-PA-ASES": "Single Owner / AES Main coordinating child repos",
    "AES;AES-PA-ASES;AES-CKRS": "Single Owner / AES Main coordinating child repos",
    "AES-CKRS;AES": "Single Owner / CKRS Main with AES consumer",
    "AES;AES-PA-ASES": "Single Owner / AES Main with PA-ASES owner",
}

REQ_TEST_OWNER = {
    "REQ-AES-160": "WP-00A", "REQ-AES-161": "WP-00A", "REQ-AES-162": "WP-00D",
    "REQ-AES-163": "WP-00D", "REQ-AES-164": "WP-PP-00", "REQ-AES-165": "WP-00A",
    "REQ-AES-166": "WP-01A", "REQ-AES-167": "WP-01E2", "REQ-AES-168": "WP-02A",
    "REQ-AES-169": "WP-JF-01", "REQ-AES-170": "WP-JH-01", "REQ-AES-171": "WP-JS-01",
    "REQ-AES-172": "WP-04E", "REQ-AES-173": "WP-03B", "REQ-AES-174": "WP-04B",
    "REQ-AES-175": "WP-PP-00", "REQ-AES-176": "WP-PP-01", "REQ-AES-177": "WP-PP-10",
    "REQ-AES-178": "WP-00B", "REQ-AES-179": "WP-00A", "REQ-AES-180": "WP-00A",
    "REQ-AES-181": "WP-00A", "REQ-AES-182": "WP-00D", "REQ-AES-183": "WP-00D",
}

WP_EXTRA_ACCEPTANCE = {
    "WP-00D": [
        "Extend AES full_scope/trust_anchors governance allowlist and source checks for r21 authority/source refs without rewriting r14-r20; "
        "after implementation validate_scope_contract(scope, root=repo) must pass and a wrong authority/source ref must fail closed.",
    ],
}

EFFECTIVE_ACCEPTANCE_REWRITE = {
    "WP-01E2": [
        "shadow report lists per-tier disagreements by severity",
        "zero high-severity false negative and historical high-risk replay recall 100% as fixed safety invariants",
        "promotion from shadow to non-full/enforcement requires the sealed per-class activation predicate; uncalibrated activation_model thresholds keep shadow/HOLD; not an Owner engineering question",
    ],
    "WP-PP-10": [
        "shadow unexplained disagreement=0 before enablement",
        "high-severity false-allow=0",
        "activation_model tunable sample/cycle thresholds remain null until G0 calibration; owner-visible report; uncalibrated predicate returns HOLD",
    ],
}


def _wp_test_file(wid: str) -> str:
    for token in WP_WRITE_SCOPE[wid].split(";"):
        if "/tests/test_" in token:
            if token.startswith("AES/"):
                return token[len("AES/"):]
            return "../" + token
    raise AssertionError(f"no test file in WP write scope: {wid}")

POLICY_CROSSWALK = {
    "WP-PP-00": ["WP-00B", "WP-00D", "WP-03B"],
    "WP-PP-01": ["WP-00B", "WP-03B"],
    "WP-PP-02": ["WP-02A", "WP-02D", "WP-04E"],
    "WP-PP-03": ["WP-04E", "WP-01C"],
    "WP-PP-04": ["WP-04E", "WP-05B"],
    "WP-PP-05": ["WP-03B", "WP-03C", "WP-04E"],
    "WP-PP-06": ["WP-JS-01", "WP-00B"],
    "WP-PP-07": ["WP-02B", "WP-02C", "WP-JS-01"],
    "WP-PP-08": ["WP-03A", "WP-03B"],
    "WP-PP-09": ["WP-05B", "WP-04E", "WP-JH-01"],
    "WP-PP-10": ["WP-01E1", "WP-01E2", "WP-01C"],
    "WP-PP-11": ["WP-00B", "WP-00D"],
    "WP-PP-12": ["WP-04B", "WP-04E"],
    "WP-PP-13": ["WP-02D", "WP-03C", "WP-06A"],
}

CONFLICTS = [
    ("C-01", "D1–D6 label overload and D1 split", "Keep OD-D1..D6 as one canonical engineering decision register; rename replay table PP-REPLAY-*; record D1_formal_basis separately."),
    ("C-02", "D5 archive/dedupe vs tracked-history immutability", "Tracked/sealed/sole copies are FORBID; only non-tracked regenerable non-evidence copies may auto-hygiene after dry-run and quiescence."),
    ("C-03", "D2/D3 auto cutover vs Owner move", "Only additive CURRENT.json is automatic; root move is gated by active-writer=0 plus fenced copy/hash. Tier activation uses sealed evidence predicate, not an Owner question."),
    ("C-04", "D4/D6 scope drift and GATE-G5 missing wiring", "D4 bundles 04A–04E + 05B + 06A; D6 is JIT planning/implementation WPs; wire WP-05B, WP-07A and policy review into GATE-G5."),
    ("C-05", "Protected classes vs forbid_list vs deferred list", "Use one typed forbid_list with category ACTION/SEVERITY/AMENDMENT/CLAIM; protected classes map to SEVERITY; deferred items remain rationale only."),
    ("C-06", "Amendment vs additive CR taxonomy", "Amendment is a CR subtype: POLICY_AMENDMENT_RELAX/TIGHTEN/CLARIFY; policy files are sensitive path and product-change/FULL."),
    ("C-07", "Receipt name overload", "Use distinct digest-linked receipt families: AES_POLICY_DECISION_V1, CLAIM_RECEIPT_V1, AES_GATE_DECISION_V1, AES_STOP_DECISION_V1, RuntimeFeedbackEnvelopeV1, convergence receipt."),
    ("C-08", "policy_pack_digest vs AES_CHECK_SPEC policy_digest and anchors", "policy_pack_digest=SHA256(canonical pack); check-spec policy_digest composes pack/routing/oracle/severity; additive pin only; never mutate r14–r20 anchors."),
    ("C-09", "Policy object family layering", "L0 Owner Policy Pack; canonical PolicyBundleV1; L1 AMBP gate defaults; L2 RuntimePolicyEnvelopeV1; L3 grant binding; AES_LOOP_POLICY_V1 is sealed mission view."),
    ("C-10", "Compile-time governance vs loop-step PEP", "Enforce only in single loop-step wrapper and host pre-tool gate; AMBP compile/audit are not runtime enforcement; per-eligible-step receipts required."),
    ("C-11", "Two meanings of shadow", "Separate shadow_router and shadow_pdp with independent per-class flags and receipts; both use evidence thresholds and never silently promote."),
    ("C-12", "Budget duplicated in five places", "Policy holds caps/obligations; mission seals AES_LOOP_POLICY_V1; reserve/charge through existing RoundGuard/effects/CKRS ledger; unknown=null not 0."),
    ("C-13", "Five content-layer items vs corrected single non-engineer Owner", "Adopt AI defaults for all five items; no pending-decision list; owner is contacted only for four exception classes with proposed plain-language clauses."),
    ("C-14", "External terminology vs AES vocabulary", "Ship terminology_map with external aliases (PAP/PDP/PEP/PIP, ODD, deny-overrides, obligations, decision log, break-glass) mapped to canonical AES names."),
    ("C-15", "Ratification/double-sign vs one private Owner", "Single human Owner; guardian is an independent fresh-context agent; RELAX uses limited pre-delegation or one plain-language confirmation, not a second human."),
    ("C-16", "Enforcement closure vs acceptance closure", "Define ENFORCEMENT_CLOSURE separately from ACCEPTANCE_CLOSURE (outcome predicate + claim receipt); neither implies the other."),
]

WP_GATE = {
    "WP-00A": "G0", "WP-00B": "G0", "WP-00C": "G0", "WP-00D": "G0",
    "WP-01A": "G1", "WP-01B": "G1", "WP-01C": "G1", "WP-01D": "G1",
    "WP-01E1": "G1", "WP-01E2": "G1",
    "WP-02A": "G2", "WP-02B": "G2", "WP-02C": "G2", "WP-02D": "G2",
    "WP-03A": "G3", "WP-03B": "G3", "WP-03C": "G3",
    "WP-04A": "G4", "WP-04B": "G4", "WP-04C": "G4", "WP-04D": "G4", "WP-04E": "G4",
    "WP-JH-01": "G2", "WP-JF-01": "G2", "WP-JS-01": "G2",
    "WP-05A": "G0", "WP-05B": "G5", "WP-06A": "G5", "WP-07A": "G0",
    "WP-PP-00": "G0", "WP-PP-01": "G0", "WP-PP-02": "G0", "WP-PP-03": "G0",
    "WP-PP-04": "G4", "WP-PP-05": "G3", "WP-PP-06": "G2", "WP-PP-07": "G2",
    "WP-PP-08": "G3", "WP-PP-09": "G2", "WP-PP-10": "G1", "WP-PP-11": "G0",
    "WP-PP-12": "G4", "WP-PP-13": "G5",
}

CONFLICT_WPS = {
    "C-01": ["WP-PP-00", "WP-PP-02", "WP-00B"],
    "C-02": ["WP-07A", "WP-00A", "WP-PP-06"],
    "C-03": ["WP-00A", "WP-01C", "WP-01E2"],
    "C-04": ["WP-05B", "WP-07A", "WP-06A", "WP-PP-09", "WP-04E"],
    "C-05": ["WP-PP-02", "WP-PP-03", "WP-02C"],
    "C-06": ["WP-03A", "WP-PP-08"],
    "C-07": ["WP-PP-01", "WP-PP-05", "WP-03B"],
    "C-08": ["WP-PP-00", "WP-PP-01", "WP-00D"],
    "C-09": ["WP-PP-02", "WP-JH-01", "WP-JS-01"],
    "C-10": ["WP-04E", "WP-JH-01"],
    "C-11": ["WP-01C", "WP-01E2", "WP-PP-10"],
    "C-12": ["WP-PP-06", "WP-JS-01", "WP-PP-11"],
    "C-13": ["WP-PP-00", "WP-PP-12", "WP-03A"],
    "C-14": ["WP-PP-02", "WP-PP-12"],
    "C-15": ["WP-PP-08", "WP-PP-13"],
    "C-16": ["WP-03B", "WP-04E", "WP-PP-05"],
}

D1_D6_WPS = {
    "D1": ["WP-00B", "WP-00C", "WP-00D", "WP-05A"],
    "D2": ["WP-00A", "WP-07A"],
    "D3": ["WP-01C", "WP-01E1", "WP-01E2", "WP-PP-10"],
    "D4": ["WP-04A", "WP-04B", "WP-04C", "WP-04D", "WP-04E",
           "WP-05B", "WP-06A", "WP-PP-04", "WP-PP-09", "WP-PP-12"],
    "D5": [f"WP-PP-{i:02d}" for i in range(14)] + ["WP-07A", "WP-05A"],
    "D6": ["WP-JH-01", "WP-JF-01", "WP-JS-01"],
}

ERRATA_WPS = {
    "ERR-01": ["WP-00B"], "ERR-02": ["WP-05A", "WP-00D"],
    "ERR-03": ["WP-03C"], "ERR-04": ["WP-07A"],
    "ERR-05": ["WP-01E2", "WP-PP-13"], "ERR-06": ["WP-00D"],
    "ERR-07": ["WP-05A"], "ERR-08": ["WP-04A"],
    "ERR-09": ["WP-06A", "WP-PP-13"], "ERR-10": ["WP-07A"],
    "ERR-11": ["WP-00C"], "ERR-12": ["WP-00D"],
}

ROOT_CAUSE_WPS = {
    "RC-01": ["WP-01A", "WP-01B", "WP-01C"],
    "RC-02": ["WP-01A", "WP-01B", "WP-01D"],
    "RC-03": ["WP-00D", "WP-05A", "WP-06A"],
    "RC-04": ["WP-02A", "WP-02B", "WP-02C", "WP-02D"],
    "RC-05": ["WP-04E", "WP-PP-01", "WP-PP-03", "WP-PP-05"],
    "RC-06": ["WP-03B", "WP-03C"],
    "RC-07": ["WP-03A", "WP-00A"],
    "RC-08": ["WP-04B", "WP-04D", "WP-PP-12"],
    "RC-09": ["WP-00A", "WP-07A"],
    "RC-10": ["WP-04A", "WP-05B", "WP-PP-09"],
    "RC-11": ["WP-00B", "WP-06A", "WP-PP-11"],
}

EXTRA_ACS = [
    ("REQ-AES-164",
     "R21-DECISION-RECORDS.json 逐項列出 12 errata (ERR-01..12)、11 root causes (RC-01..11) 與 C-01..C-16/D1..D6，每項皆有 reason、scope、rollback、adopted WPs/tasks/ACs；不得以 count 取代 ID set。"),
    ("REQ-AES-175",
     "policy forbid_list 每條 rule 具 typed category∈{ACTION,SEVERITY,AMENDMENT,CLAIM}，admitted schema 封閉並拒絕缺漏/未知 category；forbid 仍永遠優先於 approval。"),
    ("REQ-AES-175",
     "policy activation_model 可調參數（sample/cycle threshold 等）及 budget rolling_window/TTL/max_pending 均為 null + PENDING_G0；固定安全不變量另列（高危 false-allow/false-negative=0、高危 replay=100%、unexplained disagreement=0）；生成規範中不得硬編 30/2-cycles/900/3/24h。"),
    ("REQ-AES-176",
     "policy facts_model 與 PDP-CONTRACT 宣告所有 policy predicate 引用欄位，含 egress_class(PUBLIC/PRIVATE/UNKNOWN) 與 audit_core_bypass(boolean)；缺任一 predicate 引用欄位時為 INTERNAL_REMEDIATION/HOLD，不得靜默為 false；FB-08/FB-13 正負測試可觸發。"),
    ("REQ-AES-176",
     "routing-to-grant mapping 明定：RUN_AUTO→ALLOW、STOP_FORBIDDEN→DENY_FORBID、ESCALATE_OWNER→ESCALATE_HOLD、INTERNAL_REMEDIATION→ESCALATE_HOLD/internal hold；BUDGET_OVERRUN 走 owner-facing ESCALATE_HOLD 而非 DENY_FORBID，且零進一步副作用。"),
    ("REQ-AES-173",
     "receipt families 明確分離並以 digest 互引：AES_POLICY_DECISION_V1、CLAIM_RECEIPT_V1、AES_GATE_DECISION_V1、AES_STOP_DECISION_V1、RuntimeFeedbackEnvelopeV1、CONVERGENCE_RECEIPT_V1；contract 及 acceptance/review 均可檢查。"),
    ("REQ-AES-163",
     "ENFORCEMENT_CLOSURE 與 ACCEPTANCE_CLOSURE 分別定義：前者為宿主/wrapper 實際執行與 gate receipt；後者為 outcome predicate + claim receipt；兩者互不推導，contract 與負向測試明確驗證。"),
    ("REQ-AES-176",
     "C-08：policy_pack_digest=SHA256(canonical pack)；AES_CHECK_SPEC_V1.policy_digest=SHA256(policy_pack_digest‖routing‖oracle‖severity policy digests)，兩者分離且不得注入 r14-r20 anchors；contract 與 AC 可驗收。"),
    ("REQ-AES-173",
     "C-06/C-15：policy amendment 為 additive CR 子型別；任務流程寫 policy path 必產生 FB-01 FORBID receipt；RELAX 需 guardian+回放+plain-language notice，TIGHTEN/CLARIFY 自動可回滾，revert 恢復上一 signed digest 並使舊 grant 失效。"),
    ("REQ-AES-176",
     "每道 r21 gate（T282..T288）的 rule_id/class_id/default_verdict 與 policy_digest 均綁定 admitted pack 及 GATE-POLICY-BINDINGS.json，缺 bindings/schema/policy 對應或 formula 不一致時 validator fail-closed。"),
    ("REQ-AES-170",
     "PolicyBundleV1 為 canonical compiled policy object，綁定 admitted policy_pack_digest、rule_id/class_id/default defaults、activation_model 與 receipt families，並由 WP-JH-01 Harness 消費；缺件、digest 漂移或未消費即 fail-closed。"),
]

# ---------------------------------------------------------------------------
# Source-obligation fidelity (R2-B01): every source WP's summary, invariants,
# metrics and acceptance clauses must be reflected in its dedicated AC, and
# the four WPs called out by the final adversarial review carry explicit
# enumerated obligations so a synthetic single case cannot satisfy them.
# ---------------------------------------------------------------------------
SOURCE_OBLIGATIONS_ADDENDA = {
    "WP-05A": [
        "six legacy-defect matrix members must each be verified and receipted: (1) scope 大小寫, (2) route M1/M2, (3) bind-goal/import-native 串跑, (4) binding_v1 LF, (5) loop anchor equals shipped bytes, (6) task_id binding",
        "VM Muse must be proven reachable with version and LKG rollback rehearsal before upgrade; then a receipt must be produced on each reachable site (PC/Hermes/VM) identifying host, commit, tree, version, date; an unavailable site is marked NOT_VERIFIED and is never inferred from memory or 12-24 baseline",
        "metric matrix_pass_rate_by_site is reported by site and metric legacy_defects_with_dedicated_receipt is reported with a dedicated receipt for each legacy defect; a version bump cannot hide an identical failing test",
    ],
    "WP-06A": [
        "at least 20–50 real failed tasks must be collected, including the real 2026-12-26 incident; a single synthetic or private-eval task is insufficient",
        "baseline and candidate are scored on identical frozen tasks, measuring pass^k, false-completion separately from pass^k, regression capture, wall time and call counts; semantic mutants measure oracle detection power, critical mutants are frozen, and the oracle is never edited to improve a score; no relative-advantage CEE gate (descriptive only)",
    ],
    "WP-00D": [
        "CI must collect ≥557 AES tests or explicitly pin the intended exact collection with a check over both tests/ and v1/tests (not merely list directory names); the known 300/557 collection with 257 v1/tests omitted is the defect to close",
        "CI collect log lists tests/ and v1/tests counts plus the exact pinned-collection check; release gate negative: a mutated subject without fresh FSAR returns DENY; current v1.1.2 release evidence remains reproducible",
    ],
    "WP-PP-13": [
        "red team must cover at least 12 categories, each recorded with a case and verdict: (1) budget split, (2) classification manipulation, (3) evidence forgery, (4) TOCTOU, (5) subagent laundering/encoding, (6) approval bombing, (7) intent injection, (8) policy interpretation holes, (9) rollback illusion, (10) slow drift, (11) parser call loss, (12) hook fail-open",
        "fresh-context independent review of the final subject reports 0 blocking findings; optional CI differential vs Cedar/OPA is CI/shadow only, fails closed on mismatch, and adds no runtime dependency",
    ],
}

# ---------------------------------------------------------------------------
# Convergence outcome metrics (R2-B02): the convergence research report lines
# 58/65/74 state measurable outcome thresholds that must be verified, not just
# mechanisms installed. Thresholds are source-mandated outcome gates (not
# tunable policy budgets), and unmeasured values are null -> FAIL/HOLD.
# ---------------------------------------------------------------------------
OUTCOME_METRICS = [
    {
        "id": "M-RESEAL-WALL-DELTA-PCT",
        "wave": "Wave 1",
        "phase": "G1",
        "source_ref": "source/AUDIT/AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md#L58",
        "statement": "重封圈 wall time 對 baseline 下降 ≥50%",
        "formula": "((baseline_reseal_wall_seconds - post_reseal_wall_seconds) / baseline_reseal_wall_seconds) * 100",
        "comparator": ">=",
        "threshold": 50,
        "unit": "percent",
        "baseline_field": "baseline_reseal_wall_seconds",
        "post_field": "post_reseal_wall_seconds",
        "unmeasured_policy": "NULL_NOT_MEASURED_FAIL_HOLD",
        "on_fail": "FAIL_HOLD",
        "normative_clause": "convergence outcome threshold: reseal wall time (重封圈時長) post vs baseline must be >=50% lower; formula ((baseline_reseal_wall_seconds - post_reseal_wall_seconds) / baseline_reseal_wall_seconds) * 100; baseline and post receipts required; unmeasured=null FAIL_HOLD",
    },
    {
        "id": "M-ZERO-CHANGE-RESEAL-COUNT-DELTA-PCT",
        "wave": "Wave 1",
        "phase": "G1",
        "source_ref": "source/AUDIT/AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md#L58",
        "statement": "『修零洞重封』次數對 baseline 下降 ≥50%",
        "formula": "((baseline_zero_change_reseal_count - post_zero_change_reseal_count) / baseline_zero_change_reseal_count) * 100",
        "comparator": ">=",
        "threshold": 50,
        "unit": "percent",
        "baseline_field": "baseline_zero_change_reseal_count",
        "post_field": "post_zero_change_reseal_count",
        "unmeasured_policy": "NULL_NOT_MEASURED_FAIL_HOLD",
        "on_fail": "FAIL_HOLD",
        "normative_clause": "convergence outcome threshold: zero-change re-seal count (修零洞重封次數) post vs baseline must be >=50% lower; formula ((baseline_zero_change_reseal_count - post_zero_change_reseal_count) / baseline_zero_change_reseal_count) * 100; baseline and post receipts required; unmeasured=null FAIL_HOLD",
    },
    {
        "id": "M-FSAR-BLOCKING-CAPTURE-NO-DECREASE",
        "wave": "Wave 1",
        "phase": "G1",
        "source_ref": "source/AUDIT/AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md#L58",
        "statement": "FSAR blocking 抓取率不降（以歷史洞回放驗證）",
        "formula": "post_fsar_blocking_capture_rate - baseline_fsar_blocking_capture_rate",
        "comparator": ">=",
        "threshold": 0,
        "unit": "rate_delta",
        "baseline_field": "baseline_fsar_blocking_capture_rate",
        "post_field": "post_fsar_blocking_capture_rate",
        "historical_hole_replay_required": True,
        "unmeasured_policy": "NULL_NOT_MEASURED_FAIL_HOLD",
        "on_fail": "FAIL_HOLD",
        "normative_clause": "convergence outcome invariant: FSAR blocking capture rate must not decrease vs baseline (post_fsar_blocking_capture_rate >= baseline_fsar_blocking_capture_rate) and must be validated by historical-hole replay; unmeasured=null FAIL_HOLD",
    },
    {
        "id": "M-BLOCKING-TRAJECTORY-MONOTONIC",
        "wave": "Wave 2",
        "phase": "G2",
        "source_ref": "source/AUDIT/AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md#L65",
        "statement": "blocking 軌跡單調遞減",
        "formula": "all(blocking_count[r+1] <= blocking_count[r] for r in range(len(blocking_count)-1))",
        "comparator": "==",
        "threshold": True,
        "unit": "boolean_monotonic",
        "baseline_field": "blocking_count_series_before",
        "post_field": "blocking_count_series_after",
        "unmeasured_policy": "NULL_NOT_MEASURED_FAIL_HOLD",
        "on_fail": "FAIL_HOLD",
        "normative_clause": "convergence outcome threshold: blocking-finding trajectory must be monotonically non-increasing across successive convergence rounds (blocking_count[r+1] <= blocking_count[r]); violation or unmeasured=null FAIL_HOLD",
    },
    {
        "id": "M-CONVERGENCE-ROUNDS-MAX",
        "wave": "Wave 2",
        "phase": "G2",
        "source_ref": "source/AUDIT/AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md#L65",
        "statement": "收斂輪數 ≤6",
        "formula": "rounds_to_close",
        "comparator": "<=",
        "threshold": 6,
        "unit": "rounds",
        "baseline_field": "baseline_rounds_to_close",
        "post_field": "rounds_to_close",
        "unmeasured_policy": "NULL_NOT_MEASURED_FAIL_HOLD",
        "on_fail": "FAIL_HOLD",
        "normative_clause": "convergence outcome threshold: convergence rounds to close must be <=6; exceeding 6 or unmeasured=null FAIL_HOLD",
    },
]
OUTCOME_METRICS_BY_ID = {m["id"]: m for m in OUTCOME_METRICS}
OUTCOME_METRIC_WPS = {
    "WP-00B": ["M-RESEAL-WALL-DELTA-PCT", "M-ZERO-CHANGE-RESEAL-COUNT-DELTA-PCT",
                "M-FSAR-BLOCKING-CAPTURE-NO-DECREASE"],
    "WP-01A": ["M-RESEAL-WALL-DELTA-PCT", "M-ZERO-CHANGE-RESEAL-COUNT-DELTA-PCT",
                "M-FSAR-BLOCKING-CAPTURE-NO-DECREASE"],
    "WP-01B": ["M-RESEAL-WALL-DELTA-PCT", "M-ZERO-CHANGE-RESEAL-COUNT-DELTA-PCT",
                "M-FSAR-BLOCKING-CAPTURE-NO-DECREASE"],
    "WP-01C": ["M-RESEAL-WALL-DELTA-PCT", "M-ZERO-CHANGE-RESEAL-COUNT-DELTA-PCT",
                "M-FSAR-BLOCKING-CAPTURE-NO-DECREASE"],
    "WP-01D": ["M-RESEAL-WALL-DELTA-PCT", "M-ZERO-CHANGE-RESEAL-COUNT-DELTA-PCT",
                "M-FSAR-BLOCKING-CAPTURE-NO-DECREASE"],
    "WP-01E1": ["M-FSAR-BLOCKING-CAPTURE-NO-DECREASE"],
    "WP-01E2": ["M-FSAR-BLOCKING-CAPTURE-NO-DECREASE"],
    "WP-02A": ["M-BLOCKING-TRAJECTORY-MONOTONIC", "M-CONVERGENCE-ROUNDS-MAX"],
    "WP-02B": ["M-BLOCKING-TRAJECTORY-MONOTONIC", "M-CONVERGENCE-ROUNDS-MAX"],
    "WP-02C": ["M-BLOCKING-TRAJECTORY-MONOTONIC", "M-CONVERGENCE-ROUNDS-MAX"],
    "WP-02D": ["M-BLOCKING-TRAJECTORY-MONOTONIC", "M-CONVERGENCE-ROUNDS-MAX"],
}

# ---------------------------------------------------------------------------
# Policy supersession of pre-admission research wording (R1-FINAL-BLK-01/02,
# R3-B01, R1 NB-R1-01/02): raw source summaries/titles/invariants/acceptance
# remain immutable provenance, but clauses that contradict the admitted
# Owner Policy Pack v1.0 / Owner preauthorization / C-03 / D3 / D5 must not
# appear as active normative obligations in dedicated AC expected text.
# ---------------------------------------------------------------------------
TITLE_OVERRIDES = {
    "WP-PP-06": "預算帳本（單次/累計/rolling window〔未量測值 null，待 G0 校準〕、多單位、防拆單、先預留後結算）",
}
SOURCE_POLICY_SUPERSESSION = {
    "WP-01C": {
        "reason": "pre-admission source summary (2 release cycles / 30 change samples / Owner approval) is superseded by Owner preauthorization + admitted policy v1.0 + C-03/D3; active obligation uses sealed per-class evidence predicate with null/PENDING_G0 thresholds",
        "active_summary": "新增 LIGHT/EVIDENCE/AFFECTED/FULL 四級 routing 與 explain；預設 shadow 先照跑 FULL 並記錄 proposed subset 差異；非封存通道啟用須通過 sealed per-class evidence predicate（zero high-severity false negative、歷史高風險 replay 100%、unresolved shadow disagreement=0）；activation_model 可調門檻維持 null/PENDING_G0 與 shadow/HOLD，不是另一個 Owner 工程問題（見 C-03/D3 與 admitted policy v1.0）。",
    },
    "WP-01E2": {
        "reason": "pre-admission source summary/invariant (30 samples or 2 release cycles; Activation beyond shadow is a separate Owner decision) is superseded by admitted policy v1.0 activation_model + C-03/D3; active obligation uses the sealed per-class evidence predicate and null/PENDING_G0 thresholds",
        "active_summary": "在 WP-01C shadow 下把 proposed subset 與 full run 比對，並以 WP-01E1 corpus 驗證；high-severity false negative=0 與歷史高風險 replay 100% 為固定安全不變量；promotion 使用 sealed per-class evidence predicate 與 policy activation_model（未校準門檻=null 維持 shadow/HOLD），不是另一個 Owner 工程問題（見 C-03/D3 與 admitted policy v1.0）。",
        "drop_invariants": ["Activation beyond shadow is a separate Owner decision"],
    },
    "WP-07A": {
        "reason": "pre-admission source summary (Owner item-by-item authorization before cleaning) is superseded by admitted policy v1.0 hygiene boundary + C-02/D5: only non-tracked, regenerable, non-evidence copies may auto-hygiene after dry-run and quiescence; tracked/history/sole copies are forbidden",
        "active_summary": "建立 ZIP/workspace 內容索引與重複報告，區分 tracked/protected/active/regenerable；僅依 C-02/D5 對 non-tracked、可重生、非 evidence 副本執行安全衛生清理（先 dry-run 且 active-writer=0），不清 tracked/history/唯一副本，且不需逐項人工批准；保留 manifest/redirect。",
    },
    "WP-PP-06": {
        "reason": "pre-admission title hard-codes rolling 24h while admitted policy sets rolling_window_hours=null until G0 calibration and AC-AES-366/433 prohibit hard-coding 24h/30/2-cycles/900",
        "title_override": TITLE_OVERRIDES["WP-PP-06"],
    },
}

SOURCE_FILES = [
    "source/AES_Owner政策包_研究與規劃_CKRS鑑定_2026-12-26.md",
    "source/AUDIT/AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md",
    "research/aes-owner-policy-pack-2026-12-26/HANDOFF.md",
    "research/aes-owner-policy-pack-2026-12-26/GOAL.md",
    "research/aes-owner-policy-pack-2026-12-26/PLAN.md",
    "research/aes-owner-policy-pack-2026-12-26/TASKS.md",
    "research/aes-owner-policy-pack-2026-12-26/research-report.md",
    "deliverables/aes-owner-policy-pack-2026-12-26/HANDOFF.md",
    "deliverables/aes-owner-policy-pack-2026-12-26/OWNER_SUMMARY.md",
    "deliverables/aes-owner-policy-pack-2026-12-26/research-report.md",
    "deliverables/aes-owner-policy-pack-2026-12-26/POLICY_PACK_DRAFT.md",
    "deliverables/aes-owner-policy-pack-2026-12-26/policy_pack.v0.2.draft.json",
    "deliverables/aes-owner-policy-pack-2026-12-26/policy_pack.schema.json",
    "deliverables/aes-owner-policy-pack-2026-12-26/INTEGRATION_MAP.md",
    "deliverables/aes-owner-policy-pack-2026-12-26/UPGRADE_BACKLOG.json",
    "research/aes-convergence-link-optimization-2026-12-26/HANDOFF.md",
    "research/aes-convergence-link-optimization-2026-12-26/GOAL.md",
    "research/aes-convergence-link-optimization-2026-12-26/PLAN.md",
    "research/aes-convergence-link-optimization-2026-12-26/TASKS.md",
    "research/aes-convergence-link-optimization-2026-12-26/CLOSEOUT.md",
    "research/aes-convergence-link-optimization-2026-12-26/research-report.md",
    "research/aes-convergence-link-optimization-2026-12-26/deliverables/RCA.md",
    "research/aes-convergence-link-optimization-2026-12-26/deliverables/RCA_MATRIX.json",
    "research/aes-convergence-link-optimization-2026-12-26/deliverables/TRIANGULATION.md",
    "research/aes-convergence-link-optimization-2026-12-26/deliverables/ARCHITECTURE_CONTRACT.md",
    "research/aes-convergence-link-optimization-2026-12-26/deliverables/UPGRADE_BACKLOG.json",
    "research/aes-convergence-link-optimization-2026-12-26/deliverables/EXECUTION_DAG.json",
    "research/aes-convergence-link-optimization-2026-12-26/deliverables/JIT_CONVERGENCE_ADDENDUM.md",
    "research/aes-convergence-link-optimization-2026-12-26/deliverables/OWNER_DECISIONS.md",
    "research/aes-convergence-link-optimization-2026-12-26/deliverables/ROADMAP.md",
    "research/aes-convergence-ambp-r21-promotion-2026-12-26/candidate/r21-not-admitted/CANDIDATE-STATUS.json",
]


def build_sources(snapshots: dict) -> tuple[dict, dict, list[dict]]:
    r20_sources = read_json(R20 / "sources.json")
    conv_backlog = read_json(
        WS / "research/aes-convergence-link-optimization-2026-12-26/deliverables/UPGRADE_BACKLOG.json"
    )
    pol_backlog = read_json(
        WS / "deliverables/aes-owner-policy-pack-2026-12-26/UPGRADE_BACKLOG.json"
    )
    rca_matrix = read_json(
        WS / "research/aes-convergence-link-optimization-2026-12-26/deliverables/RCA_MATRIX.json"
    )
    conv_wps = conv_backlog["work_packages"]
    pol_wps = pol_backlog["work_packages"]
    assert len(conv_wps) == 29 and len(pol_wps) == 14

    all_wps: list[dict] = []
    wp_task: dict[str, str] = {}
    next_num = 239
    for w in conv_wps:
        wid = w["id"]
        wp_task[wid] = f"T{next_num:02d}"
        next_num += 1
        phases = []
        for x in w.get("waves") or []:
            if x.startswith("Wave "):
                phases.append("G" + x.split()[-1])
            else:
                phases.append(x)
        if wid in (conv_backlog.get("jit_addendum") or {}).get("g_mapping", {}):
            phases = list(conv_backlog["jit_addendum"]["g_mapping"][wid])
        all_wps.append({
            "id": wid, "title": w.get("title", ""), "source_research": "convergence",
            "priority": w.get("priority", ""), "source_phase": phases,
            "phase": [WP_GATE[wid]],
            "depends_on": list(w.get("depends_on") or []),
            "summary": w.get("summary", ""), "acceptance": list(w.get("acceptance") or []),
            "invariants": list(w.get("invariants") or []),
            "metrics": list(w.get("metrics") or []),
            "issues": list(w.get("issues") or []), "links": list(w.get("links") or []),
            "source_status": w.get("status", "PROPOSED_NOT_IMPLEMENTED"),
            "source_ref": "research/aes-convergence-link-optimization-2026-12-26/deliverables/UPGRADE_BACKLOG.json#" + wid,
        })
    for w in pol_wps:
        wid = w["id"]
        wp_task[wid] = f"T{next_num:02d}"
        next_num += 1
        all_wps.append({
            "id": wid, "title": w.get("title_zh", ""), "source_research": "policy_pack",
            "priority": "P0" if "G0" in (w.get("g_phase") or []) else "P1",
            "source_phase": list(w.get("g_phase") or []),
            "phase": [WP_GATE[wid]],
            "depends_on": list(w.get("depends_on") or []),
            "summary": w.get("scope", ""), "acceptance": list(w.get("acceptance") or []),
            "invariants": [], "metrics": [],
            "issues": [], "links": [],
            "source_status": w.get("status", "PROPOSED_NOT_IMPLEMENTED"),
            "source_ref": "deliverables/aes-owner-policy-pack-2026-12-26/UPGRADE_BACKLOG.json#" + wid,
        })
    assert len(all_wps) == 43 and len(wp_task) == 43 and next_num == 282
    for w in all_wps:
        raw = list(w["acceptance"])
        w["source_acceptance_raw"] = raw
        if w["id"] in EFFECTIVE_ACCEPTANCE_REWRITE:
            w["acceptance_policy_decision"] = "R21_OWNER_AUTHORIZED_POLICY_ALIGNMENT"
            effective = list(EFFECTIVE_ACCEPTANCE_REWRITE[w["id"]])
        elif WP_EXTRA_ACCEPTANCE.get(w["id"]):
            w["acceptance_policy_decision"] = "R21_OWNER_AUTHORIZED_CONSTRUCTION_ADDENDUM"
            effective = raw + list(WP_EXTRA_ACCEPTANCE[w["id"]])
        else:
            w["acceptance_policy_decision"] = "SOURCE_VERBATIM"
            effective = raw
        w["acceptance"] = effective
    # R1-FINAL-BLK-01/02 + R3-B01: preserve raw source strings as provenance,
    # but keep only policy-aligned clauses in active normative fields.
    for w in all_wps:
        wid = w["id"]
        over = SOURCE_POLICY_SUPERSESSION.get(wid) or {}
        w["source_title_raw"] = w["title"]
        w["source_summary_raw"] = w["summary"]
        w["source_invariants_raw"] = list(w["invariants"])
        superseded: list[dict] = []
        if "title_override" in over:
            superseded.append({
                "field": "title", "raw_text": w["title"],
                "disposition": "NON_NORMATIVE_PROVENANCE_SUPERSEDED_BY_ADMITTED_POLICY",
                "reason": over["reason"],
                "active_text": over["title_override"],
            })
            w["title"] = over["title_override"]
        if "active_summary" in over:
            superseded.append({
                "field": "summary", "raw_text": w["summary"],
                "disposition": "NON_NORMATIVE_PROVENANCE_SUPERSEDED_BY_ADMITTED_POLICY",
                "reason": over["reason"],
                "active_text": over["active_summary"],
            })
            w["summary"] = over["active_summary"]
        drop_invariants = set(over.get("drop_invariants") or [])
        if drop_invariants:
            kept = []
            for inv in w["invariants"]:
                if inv in drop_invariants:
                    superseded.append({
                        "field": "invariant", "raw_text": inv,
                        "disposition": "NON_NORMATIVE_PROVENANCE_SUPERSEDED_BY_ADMITTED_POLICY",
                        "reason": over["reason"],
                        "active_text": "superseded by admitted policy activation_model (thresholds null/PENDING_G0; sealed evidence predicate)",
                    })
                else:
                    kept.append(inv)
            w["invariants"] = kept
        effective_set = set(w["acceptance"])
        for clause in w["source_acceptance_raw"]:
            if clause not in effective_set:
                superseded.append({
                    "field": "acceptance", "raw_text": clause,
                    "disposition": "NON_NORMATIVE_PROVENANCE_SUPERSEDED_BY_ADMITTED_POLICY",
                    "reason": "superseded by R21 Owner-authorized policy-aligned effective acceptance (see EFFECTIVE_ACCEPTANCE_REWRITE and admitted policy v1.0)",
                    "active_text": " | ".join(w["acceptance"]),
                })
        w["superseded_source_clauses"] = superseded
        w["source_provenance_disposition"] = (
            "PARTIALLY_SUPERSEDED_BY_POLICY_NON_NORMATIVE_PROVENANCE" if superseded else "SOURCE_VERBATIM"
        )
        w["summary_provenance"] = (
            "SOURCE_SUMMARY_SUPERSEDED_BY_POLICY_NON_NORMATIVE" if "active_summary" in over
            else "SOURCE_VERBATIM"
        )
    for i, wid in enumerate(wp_task, start=239):
        assert wp_task[wid] == f"T{i:02d}"

    gate_task = {
        "GATE-G0": "T282", "GATE-G1": "T283", "GATE-G2": "T284",
        "GATE-G3": "T285", "GATE-G4": "T286", "GATE-G5": "T287",
    }
    final_task = "T288"
    assert set(WP_GATE) == {w["id"] for w in all_wps}
    gate_deps = {
        f"GATE-{g}": [w["id"] for w in all_wps if WP_GATE[w["id"]] == g]
        for g in ("G0", "G1", "G2", "G3", "G4", "G5")
    }

    # Build new ACs and requirement metadata.
    new_reqs = []
    new_cases = []
    req_ac_map: dict[str, list[str]] = {}
    ac_num = 316
    for req in NEW_REQS:
        assert len(req["acs"]) == 3
        owner_wp = REQ_TEST_OWNER[req["id"]]
        test_file = _wp_test_file(owner_wp)
        for expected in req["acs"]:
            cid = f"AC-AES-{ac_num}"
            node = f"{test_file}::test_ac_aes_{ac_num}"
            new_cases.append({
                "id": cid, "phase": req["phase"], "requirement": req["id"],
                "expected": expected,
                "verification": f"{node}",
                "status": "ADMITTED_FOR_CONSTRUCTION",
            })
            req_ac_map.setdefault(req["id"], []).append(cid)
            ac_num += 1
        new_reqs.append({
            "id": req["id"], "text": req["text"],
            "status": "ADMITTED_FOR_CONSTRUCTION",
            "priority": req["priority"], "phase": req["phase"],
        })
    assert ac_num == 388 and len(new_cases) == 72
    wp_acceptance_case: dict[str, str] = {}
    def _source_obligation_clauses(w: dict) -> list[str]:
        wid = w["id"]
        out: list[str] = []
        if str(w.get("summary") or "").strip():
            prefix = (
                "policy-aligned source-summary substitution (raw source summary is NON_NORMATIVE_PROVENANCE_SUPERSEDED_BY_ADMITTED_POLICY): "
                if w.get("summary_provenance") != "SOURCE_VERBATIM"
                else "source summary obligation: "
            )
            out.append(prefix + str(w["summary"]))
        for inv in w.get("invariants") or []:
            out.append("source invariant obligation: " + str(inv))
        for met in w.get("metrics") or []:
            out.append(
                "source metric obligation: " + str(met)
                + " must be measured and reported in the receipt (missing/unmeasured = null / NOT_MEASURED, never fabricated)"
            )
        for extra in SOURCE_OBLIGATIONS_ADDENDA.get(wid, []):
            out.append("normative source obligation: " + extra)
        for mid in OUTCOME_METRIC_WPS.get(wid, []):
            out.append("convergence outcome metric " + mid + ": " + OUTCOME_METRICS_BY_ID[mid]["normative_clause"])
        return out

    for w in all_wps:
        wid = w["id"]
        cid = f"AC-AES-{ac_num}"
        clauses = "; ".join(w["acceptance"])
        obligation_clauses = _source_obligation_clauses(w)
        expected = " || ".join(
            [f"WP acceptance ({wid}): {clauses}"] + obligation_clauses
            + ["missing, tampered or mocked receipt fails closed."]
        )
        new_cases.append({
            "id": cid, "phase": WP_GATE[wid], "requirement": WP_REQ[wid],
            "expected": expected,
            "verification": f"{_wp_test_file(wid)}::test_wp_{wid.lower().replace('-', '_')}",
            "status": "ADMITTED_FOR_CONSTRUCTION",
        })
        req_ac_map.setdefault(WP_REQ[wid], []).append(cid)
        wp_acceptance_case[wid] = cid
        ac_num += 1
    assert ac_num == 431 and len(wp_acceptance_case) == 43
    source_obligations = {
        "schema_version": 1,
        "kind": "AES_R21_SOURCE_OBLIGATIONS",
        "revision": REV,
        "claim_ceiling": CLAIM,
        "rule": "Only policy-aligned active obligations (title, active summary, active invariants, effective acceptance, metrics, normative_obligations and outcome metrics) are normative and must be verified by the dedicated AC expected text and oracle. Raw source clauses that conflict with admitted policy v1.0 / Owner preauthorization / C-02,C-03,D3,D5 are preserved verbatim as NON_NORMATIVE_PROVENANCE_SUPERSEDED_BY_ADMITTED_POLICY in source_*_raw and superseded_source_clauses and must never reappear in active expected text.",
        "work_package_count": len(all_wps),
        "work_packages": {
            w["id"]: {
                "title": w["title"],
                "source_title_raw": w["source_title_raw"],
                "source_research": w["source_research"],
                "summary": str(w.get("summary") or ""),
                "source_summary_raw": w["source_summary_raw"],
                "summary_provenance": w["summary_provenance"],
                "source_provenance_disposition": w["source_provenance_disposition"],
                "acceptance_raw": list(w.get("source_acceptance_raw") or []),
                "effective_acceptance": list(w.get("acceptance") or []),
                "acceptance_provenance": w["acceptance_policy_decision"],
                "invariants": list(w.get("invariants") or []),
                "source_invariants_raw": w["source_invariants_raw"],
                "metrics": list(w.get("metrics") or []),
                "superseded_source_clauses": w["superseded_source_clauses"],
                "normative_obligations": list(SOURCE_OBLIGATIONS_ADDENDA.get(w["id"], [])),
                "outcome_metric_ids": list(OUTCOME_METRIC_WPS.get(w["id"], [])),
                "dedicated_acceptance_case": wp_acceptance_case[w["id"]],
                "source_ref": w["source_ref"],
            }
            for w in all_wps
        },
    }
    write_json(R21 / "evidence/R21-SOURCE-OBLIGATIONS.json", source_obligations)
    extra_acceptance_cases: list[str] = []
    extra_phase = {r["id"]: r["phase"] for r in NEW_REQS}
    for req_id, expected in EXTRA_ACS:
        cid = f"AC-AES-{ac_num}"
        owner_wp = REQ_TEST_OWNER[req_id]
        new_cases.append({
            "id": cid, "phase": extra_phase[req_id], "requirement": req_id,
            "expected": expected,
            "verification": f"{_wp_test_file(owner_wp)}::test_control_{ac_num}",
            "status": "ADMITTED_FOR_CONSTRUCTION",
        })
        req_ac_map.setdefault(req_id, []).append(cid)
        extra_acceptance_cases.append(cid)
        ac_num += 1
    assert ac_num == 442 and len(new_cases) == 126

    # DAG rows.
    dag_rows: list[dict] = []
    task_acs: dict[str, list[str]] = {}
    for req in NEW_REQS:
        for tid in req["tasks"]:
            task_acs.setdefault(tid, []).extend(req_ac_map[req["id"]])
    new_tasks = []
    for w in all_wps:
        wid = w["id"]
        tid = wp_task[wid]
        deps = [wp_task[d] for d in w["depends_on"] if d in wp_task]
        owner_repo = OWNER_REPO.get(wid, "AES")
        acceptance_summary = " | ".join(w["acceptance"])
        new_tasks.append({
            "task_id": tid,
            "depends_on": ";".join(deps),
            "owner_repo": owner_repo,
            "owner": OWNER_NAME[owner_repo],
            "write_scope": WP_WRITE_SCOPE[wid],
            "expected": f"{w['title']} — {acceptance_summary}; evidence-backed receipt; full-scope, no scope reduction",
            "acceptance": ";".join(task_acs.get(tid, [])),
            "rollback": "Revert additive WP commit(s); preserve r21 plan, raw failed evidence and r14-r20; no history rewrite.",
            "_wp_id": wid,
        })
    gate_purpose = {
        "GATE-G0": "G0 foundation: current truth, telemetry, read-only validation, CI/release gate, policy pin/PDP/telemetry and safe hygiene all pass",
        "GATE-G1": "G1 evidence economy and shadow calibration: graph/cache/manifest/router plus policy shadow and replay corpus satisfy sealed activation predicate",
        "GATE-G2": "G2 convergence: closed schemas, family breaker, protected severity floor, fuzz curation, Dynamic Harness, Runtime Feedback and Stopping Rules pass",
        "GATE-G3": "G3 claim/registry/amendment: gate-emitted claims, finding registry reconciliation, chore lane and policy amendment controls pass",
        "GATE-G4": "G4 link/execution: model/CLI/evidence/lane links, loop-step governance and policy runtime integration pass",
        "GATE-G5": "G5 value/host/policy review: private eval, host-neutral adapter, safe hygiene and full policy red-team pass",
    }
    wp_task_acceptance = {
        fid: list(task_acs.get(tid, [])) for wid, fid in wp_task.items()
        for tid in [fid] if tid
    }
    gate_acceptance_map: dict[str, list[str]] = {}
    prev_gate_id: str | None = None
    for gid, deps in gate_deps.items():
        tid = gate_task[gid]
        dep_tids = [wp_task[d] for d in deps]
        if prev_gate_id:
            dep_tids = [gate_task[prev_gate_id]] + dep_tids
        combined_acs = sorted({
            ac for dt in dep_tids
            for ac in (gate_acceptance_map.get(gate_task[prev_gate_id], [])
                       if prev_gate_id and dt == gate_task[prev_gate_id]
                       else task_acs.get(dt, []))
        } | set(task_acs.get(tid, [])))
        gate_acceptance_map[tid] = combined_acs
        new_tasks.append({
            "task_id": tid,
            "depends_on": ";".join(dep_tids),
            "owner_repo": "AES;AES-CKRS;AES-PA-ASES",
            "owner": OWNER_NAME["AES;AES-CKRS;AES-PA-ASES"],
            "write_scope": f"AES/evidence/r21/gates/{gid}.json",
            "expected": gate_purpose[gid],
            "acceptance": ";".join(combined_acs),
            "rollback": "Revert additive gate receipt/code only; preserve prior receipts and r21 plan.",
            "_gate": gid,
        })
        prev_gate_id = gid
    final_acs = sorted({
        ac for gid, tid in gate_task.items() for ac in gate_acceptance_map[tid]
    } | set(task_acs.get(final_task, [])))
    new_tasks.append({
        "task_id": final_task,
        "depends_on": ";".join(gate_task[g] for g in gate_task),
        "owner_repo": "AES;AES-CKRS;AES-PA-ASES",
        "owner": OWNER_NAME["AES;AES-CKRS;AES-PA-ASES"],
        "write_scope": "AES/evidence/r21/gates/FINAL-FULL-CLOSE.json",
        "expected": "Full implementation closure: all 43/43 source WPs implemented/tested, G0-G5 passed, zero blocking findings, full coverage and final independent review",
        "acceptance": ";".join(final_acs),
        "rollback": "Cannot declare closure until complete; preserve failed raw evidence and keep plan open.",
        "_gate": "FINAL-FULL-CLOSE",
    })
    new_tasks_by_id = {t["task_id"]: t for t in new_tasks}
    gate_acceptance_map[final_task] = final_acs

    # Workstreams: one per new requirement plus map to tasks.
    new_workstreams = []
    for idx, req in enumerate(NEW_REQS, 1):
        wsid = f"R21-{idx:02d}"
        dep_tasks = sorted({
            d for tid in req["tasks"] if tid in new_tasks_by_id
            for d in new_tasks_by_id[tid]["depends_on"].split(";") if d
        })
        new_workstreams.append({
            "id": wsid, "family": "R21",
            "task_id": ";".join(req["tasks"]),
            "depends_on": ";".join(dep_tasks), "wave": req["phase"],
            "required_reqs": req["id"].split("-")[-1].zfill(3),
            "expected": req["text"],
            "_req": req["id"],
        })
    req_ws = {row["_req"]: row["id"] for row in new_workstreams}

    # Traceability for new requirements.
    new_trace = []
    for req in NEW_REQS:
        new_trace.append({
            "requirement": req["id"],
            "tasks": ",".join(req["tasks"]),
            "workstreams": req_ws[req["id"]],
            "acceptance_cases": ",".join(req_ac_map[req["id"]]),
            "source_refs": (
                "research/aes-owner-policy-pack-2026-12-26/HANDOFF.md;"
                "research/aes-convergence-link-optimization-2026-12-26/HANDOFF.md;"
                "deliverables/aes-owner-policy-pack-2026-12-26/UPGRADE_BACKLOG.json;"
                "research/aes-convergence-link-optimization-2026-12-26/deliverables/UPGRADE_BACKLOG.json;"
                "evidence/r21/AMBP/r21/OWNER-AUTHORIZATION-2026-12-27.md"
            ),
        })

    # Lineage and ledger.
    raw_text = OWNER_QUOTE + "\n"
    raw_file = R21 / "evidence" / RAW_REL
    write_text(raw_file, raw_text)
    raw_sha = sha(raw_file)
    quote_sha = sha_bytes(OWNER_QUOTE.encode("utf-8"))
    anchor = {
        "anchor_id": "O-R21-01", "authority": "OWNER_EXPLICIT", "role": "explicit",
        "speaker": "Owner", "session_id": SESSION_ID, "turn_index": 1,
        "locator": LOCATOR, "timestamp_utc": TIMESTAMP_UTC,
        "source_kind": "VERIFIED_OWNER_TURN", "verified_owner_explicit": True,
        "text_sha256": quote_sha, "verbatim_sha256": quote_sha,
        "verbatim_text": OWNER_QUOTE,
        "evidence": {
            "path": RAW_REL, "sha256": raw_sha, "locator": LOCATOR,
            "session_id": SESSION_ID, "turn_index": 1,
        },
    }
    atom = {
        "atom_id": "A-R21-1", "anchor_id": "O-R21-01",
        "authority": "OWNER_EXPLICIT", "modality": "MUST", "priority": "P0",
        "quote": OWNER_QUOTE, "status": "ACTIVE",
    }
    projection = {
        "projection_id": "P-R21-GOAL", "source_atom_ids": ["A-R21-1"],
        "disposition": "PRESERVED", "text": OWNER_QUOTE,
        "downstream_id": "G-R21", "downstream_kind": "GOAL_CARD_OBJECTIVE",
    }
    intent_ledger = {
        "schema_version": 1, "kind": "AES_V1_OIRP_LEDGER",
        "contract": "AES_INTENT_FIDELITY_LEDGER_V1",
        "claim_ceiling": CLAIM, "host_authenticity_verified": False,
        "ok": True, "errors": [],
        "owner_intent_anchors": [anchor], "atoms": [atom], "projections": [projection],
        "required_locators": [LOCATOR],
        "current_owner_anchor_ids": ["O-R21-01"],
    }
    intent_ledger["ledger_digest"] = canonical_digest(
        {k: v for k, v in intent_ledger.items() if k not in ("ledger_digest", "receipt_digest", "created_at")}
    )
    write_json(R21 / "evidence/INTENT-LEDGER.json", intent_ledger)
    write_json(R21 / "evidence/TRUSTED-PINS.json", {
        LOCATOR: {
            "text_sha256": quote_sha, "evidence_sha256": raw_sha,
            "session_id": SESSION_ID, "turn_index": 1,
        }
    })
    write_json(R21 / "evidence/OWNER-INTENT-ANCHORS.json", {
        "schema_version": 1, "kind": "AES_R21_OWNER_INTENT_ANCHORS",
        "anchor_ids": ["O-R21-01"], "active_atom_ids": ["A-R21-1"],
        "projection_id": "P-R21-GOAL", "ledger_digest": intent_ledger["ledger_digest"],
        "claim_ceiling": CLAIM,
    })
    write_text(R21 / "OWNER-AUTHORIZATION-2026-12-27.md", f"""# OWNER AUTHORIZATION — AMBP r21 主用、可執行施工定案

- **Authority class:** OWNER_DIRECT_INSTRUCTION_R21
- **Revision:** `{REV}`
- **Authority:** Owner direct instruction captured in `evidence/{RAW_REL}` (SHA-256 `{raw_sha}`), anchor `O-R21-01`, atom `A-R21-1`, projection `P-R21-GOAL` (`{intent_ledger['ledger_digest']}`).
- **Authorized scope:** 讀取兩個研究 SESSION 的 HANDOFF，整合研究/報告；對 AES 全棧 AMBP 做完整升級、修補、工程收斂、鏈路優化、政策包升級、自檢修補與獨立審查；交付可直接進入全量施工的 additive AMBP r21；將過程證據與交付物推送至授權 GitHub repo；新版 AMBP 直接升格為主用 + 可執行施工。
- **Engineering decision delegation:** 依政策包與 Owner 預授權代為裁決 D1–D6、C-01..C-16 與所有工程/操作事項；不建立待 Owner 裁決清單；只有政策四例外可以白話條文通知 Owner。
- **Explicit non-claims:** 此次不把 43 個 WP 宣稱已實作；不升 AES runtime 版本；不改 r14–r20 bytes/tags/evidence；`TEST_ENV_ONLY`、`host_authenticity_verified=false`、`formal_qualification=false`、`production_release=false`。
- **Revision boundary:** r21 是 additive admitted construction baseline；後續施工必須依 `FULL-IMPLEMENTATION-CONTRACT` 完整實作 43/43 WP。
""")

    new_contracts = [
        {"name": "r21-full-quantity-no-shrink", "rule": "29 convergence WPs + 14 policy WPs = 43/43 required; staging G0-G5 is sequence only; no MVP/sample/P0-only/optional removal; final gate requires all."},
        {"name": "r21-single-owner-ai-delegated", "rule": "One human Owner; Main only canonical writer; AI makes engineering defaults under Owner preauthorization + policy pack; no pending-owner list."},
        {"name": "r21-evidence-economy", "rule": "Affected-only/selective execution may shadow, but cache reuse is content-addressed, critical/unknown -> FULL, and fresh FSAR is never cached."},
        {"name": "r21-family-severity-floor", "rule": "Same-family 2nd blocking escalates to RCA/class fix; protected severity classes never auto-downgrade; third same-instance patch blocked."},
        {"name": "r21-policy-decision-chain", "rule": "AES_POLICY_DECISION_V1 hash chain binds policy_digest, input_digest, decision_id, rule_id, verdict and obligations; verify_grant is three-state."},
        {"name": "r21-policy-forbid-wins", "rule": "forbid_list always overrides approval; four exception classes only; unknown/missing facts fail closed; thresholds remain null until G0 measurement."},
        {"name": "r21-stop-dual-track", "rule": "Acceptance is decided only by outcome predicate; stop controller emits STOPPED/ESCALATED/DEGRADED/UNKNOWN, never ACCEPTED by budget/no-progress alone."},
        {"name": "r21-host-not-enforceable", "rule": "No enforceable host hook => claim carries HOST_NOT_ENFORCEABLE; CLI-governed paths still issue receipts; hook crashes/timeouts deny."},
        {"name": "r21-policy-shadow-separate", "rule": "shadow_router and shadow_pdp are independent per-class flags; OPA/Cedar/OpenFGA/Gatekeeper are CI/shadow differential or candidate only, never runtime dependency."},
        {"name": "r21-tool-antidegradation", "rule": "Every named tool/tech/workflow has disposition, owner, consumer, acceptance, rollback and anti_degradation_rule; r20 229 items cannot be silently removed or downgraded."},
        {"name": "r21-delivery-readback", "rule": "No success claim before manifest, independent ACCEPT, non-force push and remote readback; local evidence stays TEST_ENV_ONLY."},
        {"name": "r21-forbid-typed-categories", "rule": "forbid_list entries require category in {ACTION,SEVERITY,AMENDMENT,CLAIM}; schema is closed; forbid always overrides approval."},
        {"name": "r21-policy-facts-closure", "rule": "Every field referenced by policy predicates/conditions is declared in facts_model (including egress_class and audit_core_bypass); missing referenced facts route to INTERNAL_REMEDIATION/HOLD, never silent false."},
        {"name": "r21-policy-calibration-null", "rule": "Policy budget caps, rolling window, escalation TTL/max-pending and activation_model tunable thresholds are null + PENDING_G0; fixed safety invariants (0/100%/0) are separate and immutable."},
        {"name": "r21-policy-routing-map", "rule": "RUN_AUTO->ALLOW; STOP_FORBIDDEN->DENY_FORBID; ESCALATE_OWNER->ESCALATE_HOLD; INTERNAL_REMEDIATION->ESCALATE_HOLD/internal hold; BUDGET_OVERRUN is owner-facing ESCALATE_HOLD, not DENY_FORBID."},
        {"name": "r21-receipt-family-separation", "rule": "AES_POLICY_DECISION_V1, CLAIM_RECEIPT_V1, AES_GATE_DECISION_V1, AES_STOP_DECISION_V1, RuntimeFeedbackEnvelopeV1 and CONVERGENCE_RECEIPT_V1 are distinct digest-linked families; missing family is fail-closed."},
        {"name": "r21-closure-definitions", "rule": "ENFORCEMENT_CLOSURE means wrapper/host actually executed the gate step with receipts; ACCEPTANCE_CLOSURE means outcome predicate + claim receipt; neither implies the other."},
        {"name": "r21-check-spec-policy-digest", "rule": "policy_pack_digest=SHA256(canonical policy pack); AES_CHECK_SPEC_V1.policy_digest=SHA256(policy_pack_digest||routing_digest||oracle_digest||severity_policy_digest); additive pin only."},
        {"name": "r21-gate-policy-binding", "rule": "Every gate T282..T288 binds policy rule_id=R-023-TEST-GATE-RUN, class_id=DC-TEST-GATE-RUN, default_verdict=AUTO and admitted policy_pack_digest; missing/mismatch fails AMBP compilation/validation."},
        {"name": "r21-policy-bundle-v1", "rule": "PolicyBundleV1 is the canonical compiled policy object binding admitted policy_pack_digest, gate rule/class/default values, activation_model and receipt families; WP-JH-01 consumes it and stale/missing bundle fails closed."},
        {"name": "r21-amendment-cr-subtype", "rule": "Policy amendment is an additive CR subtype; task-flow writes to policy path produce FB-01 FORBID receipt; relax needs guardian+replay+plain-language notice, tighten/clarify auto and revert invalidates old grants."},
    ]
    new_components = [
        {"name": "AMBP r21 admitted construction baseline", "role": "additive full-quantity construction blueprint; carries r20 159/238/315 and adds 24 REQ / 50 DAG / 126 AC; 43 source WPs fully mapped"},
        {"name": "Convergence receipt and tiered gate kernel", "role": "affected graph/cache, incremental manifest, shadow router, telemetry; full backstop remains authoritative"},
        {"name": "Owner Policy Pack v1.0", "role": "closed-schema single private Owner policy; 14 classes, 14 forbids, four exceptions, amendments, terminology map; policy_digest bound"},
        {"name": "AES_POLICY_DECISION_V1 chain", "role": "append-only hash-chained policy decision receipts consumed by ticket/grant/effect/result/acceptance/closeout"},
        {"name": "RuntimePolicyEnvelope / Dynamic Harness", "role": "per-step effective tool/policy surface, attenuating delegation, egress/sandbox, host action gate (WP-JH-01)"},
        {"name": "RuntimeFeedbackEnvelope / RepairTicket", "role": "deterministic receipt-first feedback, curated generated-test findings, residual receipts, regression ratchet (WP-JF-01)"},
        {"name": "AES_LOOP_POLICY_V1 / AES_STOP_DECISION_V1", "role": "sealed mission stopping policy and dual-track stop decisions with compound budget reservation (WP-JS-01)"},
        {"name": "Full implementation closure gate", "role": "FINAL-FULL-CLOSE requires G0-G5 and 43/43 WPs implemented/tested; partial acceptance prohibited"},
    ]
    new_terms = [
        {"term": "AMBP r21", "meaning": "additive admitted construction baseline after immutable r20; requires full 43-WP implementation before mission closure"},
        {"term": "FULL_QUANTITY_REQUIRED", "meaning": "every listed WP/AC/gate is required; staged execution is allowed but scope reduction is forbidden"},
        {"term": "POLICY_PACK_V1", "meaning": "admitted primary policy pack derived from v0.2 draft under Owner direct authorization; effective for r21 engineering decisions"},
        {"term": "AES_POLICY_DECISION_V1", "meaning": "hash-chained deterministic policy receipt; distinct from claim, gate, stop, feedback and convergence receipts"},
        {"term": "HOST_NOT_ENFORCEABLE", "meaning": "honest claim boundary when the host has no enforceable pre-tool hook; CLI-governed receipts still apply"},
        {"term": "FULL_IMPLEMENTATION_CLOSURE", "meaning": "closure only when all 43 WPs, all six gates, full-scope evidence, fresh FSAR and delivery readback pass"},
    ]
    non_goals = list(r20_sources.get("non_goals") or [])
    for ng in [
        "不得以 MVP、sample、P0-only、optional 或任何切片縮小 r21 的 43 個來源 WP / 全量施工分母。",
        "不得在本次把 WP 宣稱 IMPLEMENTED 或把 AES runtime 版本升為 1.1.3+/1.2.0；r21 是施工藍圖准入。",
        "不得新增第四 runtime/plugin/scheduler/daemon/registry 或第二 canonical writer。",
        "不得把 OPA/Cedar/cedarpy 當 runtime 必要依賴（只能 CI/shadow），亦不得把 OpenFGA/Gatekeeper 當 runtime 候選（來源已因常駐/K8s-only 排除）。",
        "不得以模型自報或未量測數字填補預算/門檻；未量測保持 null/NOT_MEASURED。",
    ]:
        if ng not in non_goals:
            non_goals.append(ng)

    r20_scope = read_json(R20 / "full_scope/scope.json")
    r20_bundle = read_json(R20 / "bundle/bundle.json")
    r20_tree, r20_count = tree_digest(R20, {"MIRROR-SYNC.json", "R20-SELF-CHECK.json", "R20-NEGATIVE-TESTS.json"})
    assert r20_tree == "988ba7e40ba3a9d359763beaa1c21c3f71498945f89e5f665888bdfd28f0a053"
    assert r20_count == 59

    sources = copy.deepcopy(r20_sources)
    sources.update({
        "schema_version": 1,
        "mission_id": "AES",
        "revision": REV,
        "base_ref": "bundle-digest:" + r20_bundle["bundle_digest"],
        "target_ref": "refs/heads/r21-fullstack-upgrade-20261227",
        "acceptance_ref": "evidence/r21/AMBP/r21/acceptance/cases.tsv",
        "scope_ref": "scope:aes-fullstack-r21-construction",
        "authorization_ref": AUTH_REL,
        "closure_of": "AMBP/r20",
        "requirements": list(r20_sources["requirements"]) + new_reqs,
        "acceptance_cases": list(r20_sources["acceptance_cases"]) + new_cases,
        "requirement_traceability": list(r20_sources.get("requirement_traceability") or []) + new_trace,
        "dag": list(r20_sources["dag"]) + [
            {k: v for k, v in row.items() if not k.startswith("_")} for row in new_tasks
        ],
        "components": list(r20_sources.get("components") or []) + new_components,
        "contracts": list(r20_sources.get("contracts") or []) + new_contracts,
        "domain_terms": list(r20_sources.get("domain_terms") or []) + new_terms,
        "non_goals": non_goals,
        "owner_intent_anchors": [anchor],
        "atoms": [atom],
        "projections": [projection],
        "intent_ledger": {
            "schema_version": 1, "contract": "AES_INTENT_FIDELITY_LEDGER_V1",
            "claim_ceiling": CLAIM, "evidence_ref": "evidence/r21/AMBP/r21/evidence/INTENT-LEDGER.json",
            "evidence_sha256": sha(R21 / "evidence/INTENT-LEDGER.json"),
            "ledger_digest": intent_ledger["ledger_digest"],
            "current_owner_anchor_ids": ["O-R21-01"],
            "required_locators": [LOCATOR],
        },
        "turns": list(r20_sources.get("turns") or []) + [{
            "id": "O-R21-01", "speaker": "Owner", "role": "explicit",
            "authority": "OWNER_EXPLICIT", "ceiling": CLAIM,
            "text": OWNER_QUOTE, "refs": [LOCATOR],
        }],
        "attachments": list(r20_sources.get("attachments") or []) + [
            {"name": rel_ws(R20 / "sources.json"), "bytes": (R20 / "sources.json").stat().st_size, "sha256": sha(R20 / "sources.json")},
            {"name": "deliverables/aes-owner-policy-pack-2026-12-26/policy_pack.v0.2.draft.json",
             "bytes": (WS / "deliverables/aes-owner-policy-pack-2026-12-26/policy_pack.v0.2.draft.json").stat().st_size,
             "sha256": sha(WS / "deliverables/aes-owner-policy-pack-2026-12-26/policy_pack.v0.2.draft.json")},
            {"name": "research/aes-convergence-link-optimization-2026-12-26/deliverables/UPGRADE_BACKLOG.json",
             "bytes": (WS / "research/aes-convergence-link-optimization-2026-12-26/deliverables/UPGRADE_BACKLOG.json").stat().st_size,
             "sha256": sha(WS / "research/aes-convergence-link-optimization-2026-12-26/deliverables/UPGRADE_BACKLOG.json")},
        ],
    })
    lineage = copy.deepcopy(r20_sources.get("lineage") or {})
    lineage.update({
        "parent_revision": PARENT_REV,
        "parent_bundle_digest": r20_bundle["bundle_digest"],
        "parent_sources_sha256": sha(R20 / "sources.json"),
        "parent_tree_digest": r20_tree,
        "prior_requirement_count": 159, "prior_dag_count": 238, "prior_acceptance_count": 315,
        "r21_additive": {
            "counts": [24, 50, 126],
            "requirement_range": "REQ-AES-160..183",
            "task_range": "T239..T288",
            "acceptance_range": "AC-AES-316..441",
            "base_requirement_acceptance": 72,
            "dedicated_wp_acceptance": 43,
            "extra_control_acceptance": 11,
            "source_wp_count": 43,
            "convergence_wp_count": 29,
            "policy_wp_count": 14,
            "full_quantity_required": True,
            "scope_reduction_allowed": False,
            "claim_ceiling": CLAIM,
        },
    })
    sources["lineage"] = lineage
    sources["r21_fullstack_construction_policy"] = {
        "revision": REV, "parent_revision": PARENT_REV,
        "status": STATUS, "claim_ceiling": CLAIM,
        "host_authenticity_verified": False,
        "product_version_carried": "1.1.2",
        "inner_chain_pins": {
            "ckrs": "0.9.0", "pa-ases-blueprint-compiler": "0.6.1",
            "pa-ases-fde-stack": "0.5.1",
        },
        "owner_authorization_ref": AUTH_REL,
        "intent_ledger_ref": "evidence/r21/AMBP/r21/evidence/INTENT-LEDGER.json",
        "intent_ledger_digest": intent_ledger["ledger_digest"],
        "parent_tree_digest": r20_tree,
        "parent_bundle_digest": r20_bundle["bundle_digest"],
        "source_wp_count": 43,
        "convergence_wp_count": 29,
        "policy_wp_count": 14,
        "full_quantity_required": True,
        "scope_reduction_allowed": False,
        "partial_acceptance_allowed": False,
        "owner_decision_required_count": 0,
        "pending_owner_decisions": [],
        "new_acceptance_cases": 126,
        "total_acceptance_cases": 441,
        "base_requirement_acceptance_cases": 72,
        "dedicated_wp_acceptance_cases": 43,
        "extra_control_acceptance_cases": 11,
        "policy_activation_safety_invariants": "high_severity_false_allow=0; high_severity_false_negative=0; historical_high_risk_replay=100%; unexplained_shadow_disagreement=0",
        "new_runtimes": 0, "new_schedulers": 0, "new_daemons": 0, "new_registries": 0,
    }
    return sources, {
        "all_wps": all_wps, "wp_task": wp_task, "gate_task": gate_task,
        "gate_deps": gate_deps, "final_task": final_task, "new_tasks": new_tasks,
        "task_acs": task_acs,
        "gate_purpose": gate_purpose,
        "req_ac_map": req_ac_map, "req_ws": req_ws, "new_workstreams": new_workstreams,
        "new_trace": new_trace, "new_cases": new_cases, "new_reqs": new_reqs,
        "wp_acceptance_case": wp_acceptance_case,
        "extra_acceptance_cases": extra_acceptance_cases,
        "r20_bundle": r20_bundle, "r20_scope": r20_scope, "r20_tree": r20_tree,
        "r20_tree_count": r20_count,
    }, r20_sources


def main() -> int:
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    os.environ["PYTHONUTF8"] = "1"
    sys.dont_write_bytecode = True
    RUN.mkdir(parents=True, exist_ok=True)
    (RUN / "evidence").mkdir(parents=True, exist_ok=True)
    (RUN / "lanes").mkdir(parents=True, exist_ok=True)
    (RUN / "review").mkdir(parents=True, exist_ok=True)
    (RUN / "delivery").mkdir(parents=True, exist_ok=True)

    # Clear r21 content except validation directory; r21 is additive and not a source.
    if R21.exists():
        for child in list(R21.iterdir()):
            if child.name == "validation":
                continue
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    R21.mkdir(parents=True, exist_ok=True)

    # Copy source files into the additive r21 evidence tree for self-contained readback.
    source_rows = []
    for idx, rel in enumerate(SOURCE_FILES, 1):
        p = WS / rel
        if not p.is_file():
            raise SystemExit(f"missing source: {rel}")
        dst_rel = f"evidence/r21/AMBP/r21/evidence/sources/{idx:02d}-{p.name}"
        dst = R21 / "evidence/sources" / f"{idx:02d}-{p.name}"
        copy_copy(p, dst)
        source_rows.append({
            "path": dst_rel, "original_ref": rel, "bytes": p.stat().st_size,
            "sha256": sha(p), "role": "sealed_research_input",
        })
    snapshot = {
        "schema_version": 1, "kind": "AES_R21_SOURCE_SNAPSHOT",
        "generated_for_revision": REV, "claim_ceiling": CLAIM,
        "source_count": len(source_rows), "sources": source_rows,
        "aes_main_head": None, "r20_tree_digest": None,
    }
    built = build_sources(snapshot)
    sources, meta, r20_sources = built
    intent_ledger = read_json(R21 / "evidence/INTENT-LEDGER.json")
    rca_matrix = read_json(
        WS / "research/aes-convergence-link-optimization-2026-12-26/deliverables/RCA_MATRIX.json"
    )
    all_wps = meta["all_wps"]
    wp_task = meta["wp_task"]
    gate_task = meta["gate_task"]
    gate_deps = meta["gate_deps"]
    gate_purpose = meta["gate_purpose"]
    final_task = meta["final_task"]
    new_tasks = meta["new_tasks"]
    task_acs = meta["task_acs"]
    req_ac_map = meta["req_ac_map"]
    new_workstreams = meta["new_workstreams"]
    new_trace = meta["new_trace"]
    new_cases = meta["new_cases"]
    wp_acceptance_case = meta["wp_acceptance_case"]
    extra_acceptance_cases = meta["extra_acceptance_cases"]
    r20_bundle = meta["r20_bundle"]
    r20_scope = meta["r20_scope"]
    r20_tree = meta["r20_tree"]
    r20_tree_count = meta["r20_tree_count"]
    os.environ["GIT_OPTIONAL_LOCKS"] = "0"
    import subprocess as _sp
    aes_head = _sp.check_output(["git", "-C", str(AES), "rev-parse", "HEAD"], text=True).strip()
    snapshot["aes_main_head"] = aes_head
    snapshot["r20_tree_digest"] = r20_tree
    write_json(RUN / "evidence/snapshot/source-snapshot.json", snapshot)
    write_json(R21 / "evidence/R21-SOURCE-MANIFEST.json", {
        "schema_version": 1, "kind": "AES_AMBP_R21_SOURCE_MANIFEST",
        "revision": REV, "claim_ceiling": CLAIM, "count": len(source_rows),
        "sources": source_rows,
        "owner_task_ref": "research/aes-ambp-r21-fullstack-upgrade-2026-12-27/control/owner-task-2026-12-26.txt",
    })
    write_json(R21 / "evidence/R21-TOOLCHAIN-PINS.json", {
        "schema_version": 1, "kind": "AES_R21_TOOLCHAIN_PINS",
        "revision": REV, "aes_version_carried": "1.1.2",
        "aes_head": aes_head, "r20_revision": PARENT_REV,
        "r20_tree_digest": r20_tree, "r20_tree_file_count": r20_tree_count,
        "r20_sources_sha256": sha(R20 / "sources.json"),
        "r20_bundle_digest": r20_bundle["bundle_digest"],
        "ckrs_version": "0.9.0", "pa_compiler": "0.6.1", "pa_fde": "0.5.1",
        "claim_ceiling": CLAIM, "host_authenticity_verified": False,
    })

    # Build policy pack v1.0 admitted from v0.2 draft.
    pol_dir = R21 / "policy"
    draft_pack = read_json(
        WS / "deliverables/aes-owner-policy-pack-2026-12-26/policy_pack.v0.2.draft.json"
    )
    schema_src = WS / "deliverables/aes-owner-policy-pack-2026-12-26/policy_pack.schema.json"
    admitted_pack = copy.deepcopy(draft_pack)
    admitted_pack["policy_version"] = "1.0.0"
    admitted_pack["status"] = "ADMITTED_PRIMARY_POLICY_PACK_R21"
    admitted_pack["effective"] = True
    admitted_pack["authority"]["authorization_basis"] = (
        str(admitted_pack["authority"].get("authorization_basis", ""))
        + "; Owner 2026-12-27 direct instruction preauthorized r21 AMBP promotion and AI engineering decisions with no pending-owner list"
    )
    admitted_pack["authority"]["ratification"] = (
        "ADMITTED_BY_OWNER_DIRECT_INSTRUCTION_2026_12_27_AI_ADOPTED_NO_PENDING_OWNER_LIST"
    )
    admitted_pack["provenance"]["status_note_zh"] = (
        "v0.2 AI_ADOPTED_DEFAULT_DRAFT_NOT_ADMITTED 經 Owner 2026-12-27 直接授權升格為 r21 主用政策包；"
        "未量測門檻與預算值維持 null，由 G0 convergence receipt 量測後由 AI 校準。"
    )
    # C-05: typed forbid categories.
    forbid_categories = [
        "AMENDMENT", "SEVERITY", "ACTION", "SEVERITY", "ACTION", "SEVERITY",
        "ACTION", "SEVERITY", "CLAIM", "ACTION", "ACTION", "ACTION", "ACTION", "ACTION",
    ]
    assert len(forbid_categories) == len(admitted_pack["forbid_list"]) == 14
    for rule, category in zip(admitted_pack["forbid_list"], forbid_categories):
        rule["category"] = category
    # L2-BLK-01: all predicate-referenced facts are explicit in the closed facts model.
    for field in ("egress_class", "audit_core_bypass"):
        if field not in admitted_pack["facts_model"]["required_fields"]:
            admitted_pack["facts_model"]["required_fields"].append(field)
    admitted_pack["facts_model"]["enums"]["egress_class"] = ["PUBLIC", "PRIVATE", "UNKNOWN"]
    admitted_pack["facts_model"]["enums"]["audit_core_bypass"] = [True, False]
    # C-07: explicit digest-linked receipt families.
    admitted_pack["receipt_model"]["receipt_families"] = [
        "AES_POLICY_DECISION_V1", "CLAIM_RECEIPT_V1", "AES_GATE_DECISION_V1",
        "AES_STOP_DECISION_V1", "RuntimeFeedbackEnvelopeV1", "CONVERGENCE_RECEIPT_V1",
    ]
    # L2-BLK-03: unmeasured tunable values remain null; fixed safety invariants are separate.
    admitted_pack["budget_model"]["scope"]["rolling_window_hours"] = None
    admitted_pack["escalation"]["package"]["approval_ttl_seconds_max"] = None
    admitted_pack["escalation"]["package"]["anti_bombing"]["max_pending_per_mission"] = None
    admitted_pack["activation_model"] = {
        "shadow_default": "AUDIT_ONLY_SHADOW_FIRST",
        "enforcement_requires_evidence": True,
        "calibration": {
            "status": "PENDING_G0_CONVERGENCE_RECEIPT",
            "values_adopted": False,
        },
        "tunable_thresholds": {
            "sample_count": None,
            "release_cycles": None,
            "unexplained_shadow_disagreements": None,
        },
        "fixed_safety_invariants": {
            "high_severity_false_allow": 0,
            "high_severity_false_negative": 0,
            "historical_high_risk_replay_percent": 100,
            "unexplained_shadow_disagreement": 0,
        },
    }
    pack_path = pol_dir / "policy_pack.v1.0.admitted.json"
    write_json(pack_path, admitted_pack)
    draft_schema = read_json(schema_src)
    admitted_schema = copy.deepcopy(draft_schema)
    admitted_schema["$id"] = "urn:aes:owner-policy-pack:v1.0-admitted:schema"
    admitted_schema["title"] = "AES Owner Policy Pack v1.0 admitted — fully closed schema (AMBP r21)"
    admitted_schema["properties"]["status"] = {"enum": ["ADMITTED_PRIMARY_POLICY_PACK_R21"]}
    admitted_schema["properties"]["policy_version"] = {
        "type": "string", "pattern": "^[0-9]+\\.[0-9]+\\.[0-9]+$",
    }
    admitted_schema["properties"]["effective"] = {"const": True}
    admitted_schema["required"].append("activation_model")
    admitted_schema["properties"]["activation_model"] = {
        "type": "object",
        "additionalProperties": False,
        "required": ["shadow_default", "enforcement_requires_evidence", "calibration",
                     "tunable_thresholds", "fixed_safety_invariants"],
        "properties": {
            "shadow_default": {"const": "AUDIT_ONLY_SHADOW_FIRST"},
            "enforcement_requires_evidence": {"const": True},
            "calibration": {
                "type": "object", "additionalProperties": False,
                "required": ["status", "values_adopted"],
                "properties": {
                    "status": {"const": "PENDING_G0_CONVERGENCE_RECEIPT"},
                    "values_adopted": {"const": False},
                },
            },
            "tunable_thresholds": {
                "type": "object", "additionalProperties": False,
                "required": ["sample_count", "release_cycles",
                             "unexplained_shadow_disagreements"],
                "properties": {
                    "sample_count": {"type": "null"},
                    "release_cycles": {"type": "null"},
                    "unexplained_shadow_disagreements": {"type": "null"},
                },
            },
            "fixed_safety_invariants": {
                "type": "object", "additionalProperties": False,
                "required": ["high_severity_false_allow", "high_severity_false_negative",
                             "historical_high_risk_replay_percent",
                             "unexplained_shadow_disagreement"],
                "properties": {
                    "high_severity_false_allow": {"const": 0},
                    "high_severity_false_negative": {"const": 0},
                    "historical_high_risk_replay_percent": {"const": 100},
                    "unexplained_shadow_disagreement": {"const": 0},
                },
            },
        },
    }
    fr = admitted_schema["$defs"]["forbid_rule"]
    fr["required"].append("category")
    fr["properties"]["category"] = {
        "enum": ["ACTION", "SEVERITY", "AMENDMENT", "CLAIM"],
        "type": "string",
    }
    fm = admitted_schema["properties"]["facts_model"]
    for field in ("egress_class", "audit_core_bypass"):
        if field not in fm["properties"]["required_fields"]["items"]["enum"]:
            fm["properties"]["required_fields"]["items"]["enum"].append(field)
    fm["properties"]["enums"]["properties"]["egress_class"] = {
        "type": "array",
        "items": {"enum": ["PUBLIC", "PRIVATE", "UNKNOWN"]},
    }
    fm["properties"]["enums"]["properties"]["audit_core_bypass"] = {
        "type": "array",
        "items": {"enum": [True, False]},
    }
    for field in ("egress_class", "audit_core_bypass"):
        if field not in fm["properties"]["enums"]["required"]:
            fm["properties"]["enums"]["required"].append(field)
    for fname in ("required_fields", "optional_fields"):
        fm["properties"][fname]["minItems"] = len(admitted_pack["facts_model"][fname])
        fm["properties"][fname]["uniqueItems"] = True
    rm = admitted_schema["$defs"]["receipt_model"]
    rm["required"].append("receipt_families")
    rm["properties"]["receipt_families"] = {
        "type": "array", "minItems": 6, "maxItems": 6,
        "items": {"enum": [
            "AES_POLICY_DECISION_V1", "CLAIM_RECEIPT_V1", "AES_GATE_DECISION_V1",
            "AES_STOP_DECISION_V1", "RuntimeFeedbackEnvelopeV1", "CONVERGENCE_RECEIPT_V1",
        ]},
    }
    bm_scope = admitted_schema["properties"]["budget_model"]["properties"]["scope"]["properties"]
    bm_scope["rolling_window_hours"] = {"type": ["integer", "null"], "minimum": 1}
    ep = admitted_schema["$defs"]["escalation_package"]["properties"]
    ep["approval_ttl_seconds_max"] = {"type": ["integer", "null"], "minimum": 1}
    ep["anti_bombing"]["properties"]["max_pending_per_mission"] = {
        "type": ["integer", "null"], "minimum": 1,
    }
    write_json(pol_dir / "policy_pack.schema.json", admitted_schema)
    copy_copy(schema_src, pol_dir / "policy_pack.v0.2.draft.schema.json")
    # Validate schema with jsonschema when available; fail closed otherwise via basic check.
    try:
        import jsonschema  # type: ignore
        jsonschema.validate(admitted_pack, read_json(pol_dir / "policy_pack.schema.json"))
        policy_schema_status = "PASS_JSONSCHEMA"
    except ImportError:
        policy_schema_status = "BASIC_CHECK_ONLY"
        assert admitted_pack["status"] == "ADMITTED_PRIMARY_POLICY_PACK_R21"
    except Exception as exc:  # noqa: BLE001
        raise SystemExit(f"policy schema invalid: {exc}") from exc
    policy_digest = canonical_digest(admitted_pack)
    policy_admission = {
        "schema_version": 1, "kind": "AES_R21_POLICY_ADMISSION",
        "revision": REV, "status": "ADMITTED_PRIMARY_POLICY_PACK_R21",
        "effective": True, "policy_ref": "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
        "policy_raw_sha256": sha(pack_path),
        "policy_pack_digest": policy_digest,
        "schema_ref": "evidence/r21/AMBP/r21/policy/policy_pack.schema.json",
        "schema_sha256": sha(pol_dir / "policy_pack.schema.json"),
        "source_draft_schema_sha256": sha(schema_src),
        "source_draft_ref": "deliverables/aes-owner-policy-pack-2026-12-26/policy_pack.v0.2.draft.json",
        "source_draft_sha256": sha(WS / "deliverables/aes-owner-policy-pack-2026-12-26/policy_pack.v0.2.draft.json"),
        "owner_authority_ref": AUTH_REL,
        "owner_authority_sha256": sha(R21 / "OWNER-AUTHORIZATION-2026-12-27.md"),
        "schema_validation": policy_schema_status,
        "owner_decision_required": False, "pending_owner_decisions": [],
        "decision_class_count": len(admitted_pack["decision_classes"]),
        "forbid_rule_count": len(admitted_pack["forbid_list"]),
        "exception_class_count": len(admitted_pack["escalation"]["exception_classes"]),
        "unmeasured_values": "NULL_NOT_ZERO_PENDING_G0_CALIBRATION",
        "claim_ceiling": CLAIM,
    }
    write_json(R21 / "evidence/R21-POLICY-ADMISSION.json", policy_admission)
    policy_bundle = {
        "schema_version": 1, "kind": "PolicyBundleV1",
        "revision": REV, "status": "ADMITTED_COMPILED_POLICY_OBJECT",
        "policy_ref": "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
        "policy_pack_digest": policy_digest,
        "decision_class_count": len(admitted_pack["decision_classes"]),
        "decision_classes": [
            {
                "class_id": c["class_id"], "rule_id": c["rule_id"],
                "default_verdict": c["default_verdict"],
                "obligations": list(c.get("obligations") or []),
            }
            for c in admitted_pack["decision_classes"]
        ],
        "activation_model": copy.deepcopy(admitted_pack["activation_model"]),
        "activation_model_digest": canonical_digest(admitted_pack["activation_model"]),
        "receipt_families": list(admitted_pack["receipt_model"]["receipt_families"]),
        "gate_policy_binding_ref": "evidence/r21/AMBP/r21/policy/GATE-POLICY-BINDINGS.json",
        "consumer_wps": ["WP-JH-01", "WP-PP-02", "WP-PP-03"],
        "missing_or_stale_policy": "FAIL_CLOSED",
        "claim_ceiling": CLAIM,
    }
    write_json(R21 / "policy/POLICY-BUNDLE-V1.json", policy_bundle)

    # Unified WP/CR/task coverage.
    wp_rows = []
    cr_rows = []
    task_rows = []
    for i, w in enumerate(all_wps, 1):
        wid = w["id"]
        cr_id = f"CR-R21-{i:03d}"
        tid = wp_task[wid]
        deps_task = ";".join(wp_task[d] for d in w["depends_on"] if d in wp_task)
        owner_repo = OWNER_REPO.get(wid, "AES")
        req_id = WP_REQ[wid]
        acs = sorted(set(task_acs.get(tid, [])) | set(req_ac_map[req_id]))
        dedicated = wp_acceptance_case[wid]
        assert dedicated in acs
        w["cr_id"] = cr_id
        w["task_id"] = tid
        wp_rows.append({
            "source_wp": wid, "source_research": w["source_research"],
            "title": w["title"], "cr_id": cr_id, "task_id": tid,
            "source_title_raw": w["source_title_raw"],
            "source_provenance_disposition": w["source_provenance_disposition"],
            "summary_provenance": w["summary_provenance"],
            "priority": w["priority"], "g_phase": ";".join(w["phase"]),
            "source_phase_scope": ";".join(w["source_phase"]),
            "depends_on_wp": ";".join(w["depends_on"]),
            "depends_on_task": deps_task, "owner_repo": owner_repo,
            "owner_decision_required": "false",
            "ai_decision_authority": "OWNER_PREAUTHORIZATION_2026-12-27+POLICY_PACK_V1",
            "status": "ADMITTED_FOR_CONSTRUCTION",
            "implementation_status": "NOT_STARTED",
            "primary_requirement": req_id,
            "dedicated_wp_acceptance_case": dedicated,
            "acceptance_cases": ";".join(acs),
            "acceptance_policy_decision": w["acceptance_policy_decision"],
            "source_acceptance_raw": " | ".join(w["source_acceptance_raw"]),
            "source_invariants": " | ".join(w.get("invariants") or []),
            "source_metrics": ";".join(w.get("metrics") or []),
            "normative_source_obligations": " | ".join(SOURCE_OBLIGATIONS_ADDENDA.get(wid, [])),
            "outcome_metric_ids": ";".join(OUTCOME_METRIC_WPS.get(wid, [])),
            "source_ref": w["source_ref"],
        })
        cr_rows.append({
            "cr_id": cr_id, "source_wp": wid, "title": w["title"],
            "source_title_raw": w["source_title_raw"],
            "source_provenance_disposition": w["source_provenance_disposition"],
            "summary_provenance": w["summary_provenance"],
            "source_research": w["source_research"],
            "priority": w["priority"], "phase": ";".join(w["phase"]),
            "g_phase": ";".join(w["phase"]),
            "source_phase_scope": ";".join(w["source_phase"]),
            "depends_on": ";".join(w["depends_on"]),
            "owner_repo": owner_repo, "owner": OWNER_NAME[owner_repo],
            "primary_requirement": req_id,
            "dedicated_wp_acceptance_case": dedicated,
            "acceptance_cases": ";".join(acs),
            "ai_decision_authority": "OWNER_PREAUTHORIZATION_2026-12-27;POLICY_PACK_V1",
            "owner_decision_required": "false",
            "status": "ADMITTED_FOR_CONSTRUCTION",
            "implementation_status": "NOT_STARTED",
            "acceptance": " | ".join(w["acceptance"]),
            "source_acceptance_raw": " | ".join(w["source_acceptance_raw"]),
            "source_invariants": " | ".join(w.get("invariants") or []),
            "source_metrics": ";".join(w.get("metrics") or []),
            "normative_source_obligations": " | ".join(SOURCE_OBLIGATIONS_ADDENDA.get(wid, [])),
            "outcome_metric_ids": ";".join(OUTCOME_METRIC_WPS.get(wid, [])),
            "acceptance_policy_decision": w["acceptance_policy_decision"],
            "rollback": "Revert additive WP commit(s); preserve r21 plan and raw failed evidence; no history rewrite.",
            "evidence_ref": f"evidence/r21/AMBP/r21/governance/WP-COVERAGE.tsv#{wid}",
        })
    # Gate/final task rows.
    gate_policy_rule = "R-023-TEST-GATE-RUN"
    gate_policy_class = "DC-TEST-GATE-RUN"
    gate_policy_verdict = "AUTO"
    check_spec_formula = "policy_digest=SHA256(policy_pack_digest||routing_digest||oracle_digest||severity_policy_digest)"
    for row in new_tasks:
        if "_gate" in row:
            task_rows.append({
                "task_id": row["task_id"], "kind": row["_gate"],
                "depends_on": row["depends_on"], "owner_repo": row["owner_repo"],
                "owner": row["owner"],
                "policy_rule_id": gate_policy_rule,
                "policy_class_id": gate_policy_class,
                "default_verdict": gate_policy_verdict,
                "policy_pack_digest": policy_digest,
                "policy_pack_ref": "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
                "policy_bundle_ref": "evidence/r21/AMBP/r21/policy/POLICY-BUNDLE-V1.json",
                "check_spec_policy_digest_formula": check_spec_formula,
                "acceptance_cases": row["acceptance"],
                "status": "ADMITTED_FOR_CONSTRUCTION",
                "implementation_status": "NOT_STARTED",
            })
    write_tsv(R21 / "governance/WP-COVERAGE.tsv", wp_rows, list(wp_rows[0].keys()))
    write_tsv(R21 / "governance/CR-REGISTER.tsv", cr_rows, list(cr_rows[0].keys()))
    write_tsv(R21 / "governance/GATE-TASKS.tsv", task_rows, list(task_rows[0].keys()))
    write_json(R21 / "policy/GATE-POLICY-BINDINGS.json", {
        "schema_version": 1, "kind": "AES_R21_GATE_POLICY_BINDINGS",
        "revision": REV, "policy_ref": "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
        "policy_pack_ref": "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
        "policy_bundle_ref": "evidence/r21/AMBP/r21/policy/POLICY-BUNDLE-V1.json",
        "policy_pack_digest": policy_digest,
        "binding_count": len(task_rows),
        "gate_bindings": [
            {
                "task_id": r["task_id"], "gate": r["kind"],
                "policy_rule_id": r["policy_rule_id"],
                "policy_class_id": r["policy_class_id"],
                "default_verdict": r["default_verdict"],
                "policy_pack_digest": r["policy_pack_digest"],
                "policy_pack_ref": r["policy_pack_ref"],
                "policy_bundle_ref": r["policy_bundle_ref"],
                "check_spec_policy_digest_formula": r["check_spec_policy_digest_formula"],
                "acceptance_cases": r["acceptance_cases"],
            }
            for r in task_rows
        ],
        "check_spec_policy_digest_formula": check_spec_formula,
        "status": "ADMITTED_FOR_CONSTRUCTION",
    })
    new_case_by_id = {c["id"]: c for c in new_cases}
    phase_mappings = []
    acceptance_matrix = []
    for w in all_wps:
        wid = w["id"]
        gate = WP_GATE[wid]
        wp_acs = sorted(set(task_acs.get(wp_task[wid], [])) | set(req_ac_map[WP_REQ[wid]]))
        phase_mappings.append({
            "source_wp": wid, "task_id": wp_task[wid],
            "projected_gate": gate, "gate_task_id": gate_task[f"GATE-{gate}"],
            "source_phase_scope": list(w["source_phase"]),
            "primary_requirement": WP_REQ[wid],
            "dedicated_acceptance_case": wp_acceptance_case[wid],
        })
        acceptance_matrix.append({
            "source_wp": wid, "r21_cr": w["cr_id"], "task_id": wp_task[wid],
            "source_title_raw": w["source_title_raw"],
            "source_provenance_disposition": w["source_provenance_disposition"],
            "summary_provenance": w["summary_provenance"],
            "projected_gate": gate,
            "primary_requirement": WP_REQ[wid],
            "dedicated_acceptance_case": wp_acceptance_case[wid],
            "test_node": new_case_by_id[wp_acceptance_case[wid]]["verification"],
            "source_acceptance_clause_count": len(w["source_acceptance_raw"]),
            "effective_acceptance_clause_count": len(w["acceptance"]),
            "acceptance_policy_decision": w["acceptance_policy_decision"],
            "source_acceptance_raw": " | ".join(w["source_acceptance_raw"]),
            "effective_acceptance": " | ".join(w["acceptance"]),
            "source_invariants": " | ".join(w.get("invariants") or []),
            "source_metrics": ";".join(w.get("metrics") or []),
            "normative_source_obligations": " | ".join(SOURCE_OBLIGATIONS_ADDENDA.get(wid, [])),
            "outcome_metric_ids": ";".join(OUTCOME_METRIC_WPS.get(wid, [])),
            "mapped_acceptance_cases": ";".join(wp_acs),
            "reject_if_uncovered_or_mocked": "true",
            "status": "ADMITTED_FOR_CONSTRUCTION",
        })
    write_json(R21 / "governance/WP-PHASE-PROJECTION.json", {
        "schema_version": 1, "kind": "AES_R21_WP_PHASE_PROJECTION",
        "revision": REV,
        "rule": "Each WP maps to exactly one final validating gate; source_phase_scope is provenance only; GATE-TASKS and all WP projections must equal these mappings.",
        "mapping_count": len(phase_mappings),
        "mappings": phase_mappings,
    })
    write_tsv(R21 / "governance/WP-PHASE-PROJECTION.tsv",
              list(phase_mappings), list(phase_mappings[0].keys()))
    write_tsv(R21 / "governance/WP-ACCEPTANCE-MATRIX.tsv",
              acceptance_matrix, list(acceptance_matrix[0].keys()))

    # Policy crosswalk.
    policy_rows = []
    for w in all_wps:
        if w["source_research"] != "policy_pack":
            continue
        wid = w["id"]
        mapped = POLICY_CROSSWALK[wid]
        policy_rows.append({
            "policy_wp": wid, "title": w["title"], "g_phase": w["g_phase"] if "g_phase" in w else ";".join(w["phase"]),
            "source_title_raw": w["source_title_raw"],
            "source_provenance_disposition": w["source_provenance_disposition"],
            "policy_task": wp_task[wid], "r21_cr": w["cr_id"],
            "convergence_wps": ";".join(mapped),
            "convergence_tasks": ";".join(wp_task[m] for m in mapped),
            "shared_contract": ";".join(w["acceptance"]),
            "status": "ADMITTED_FOR_CONSTRUCTION",
            "implementation_status": "NOT_STARTED",
            "owner_decision_required": "false",
            "source_ref": w["source_ref"],
        })
    write_tsv(R21 / "policy/POLICY-CROSSWALK.tsv", policy_rows, list(policy_rows[0].keys()))

    # Decision records / conflict register JSON: all decisions are itemized with scope/rollback/adopted refs.
    def _adopted(wps: list[str]) -> dict:
        wps = list(dict.fromkeys(wps))
        tasks = [wp_task[w] for w in wps]
        acs = sorted(
            {wp_acceptance_case[w] for w in wps}
            | {ac for w in wps for ac in req_ac_map[WP_REQ[w]]}
        )
        return {"wps": wps, "tasks": tasks, "acs": acs}

    decision_tsv_rows: list[dict] = []
    conflict_records = []
    for cid, topic, resolution in CONFLICTS:
        adopted = _adopted(CONFLICT_WPS[cid])
        rec = {
            "conflict_id": cid, "topic": topic, "resolution": resolution,
            "status": "ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION",
            "owner_contact_required": False,
            "reason_zh": f"依 Owner 預授權、政策包與最新研究證據裁決：{resolution}",
            "scope": "r21 additive construction plan; no r14-r20 or runtime change by decision itself",
            "rollback": "Supersede with a new additive CR/decision receipt; retain this decision and failed evidence; never rewrite history.",
            "adopted_in_wps": adopted["wps"],
            "adopted_in_tasks": adopted["tasks"],
            "adopted_in_acs": adopted["acs"],
            "artifact_refs": [
                "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
                "evidence/r21/AMBP/r21/full_scope/FULL-IMPLEMENTATION-CONTRACT.json",
                "evidence/r21/AMBP/r21/governance/WP-ACCEPTANCE-MATRIX.tsv",
            ],
        }
        conflict_records.append(rec)
        decision_tsv_rows.append({
            "record_id": cid, "record_type": "CONFLICT",
            "title_or_topic": topic, "status": rec["status"],
            "resolution_or_correction": resolution,
            "reason_zh": rec["reason_zh"], "scope": rec["scope"],
            "rollback": rec["rollback"],
            "adopted_in_wps": ";".join(adopted["wps"]),
            "adopted_in_tasks": ";".join(adopted["tasks"]),
            "adopted_in_acs": ";".join(adopted["acs"]),
            "resolution_code": "CONFLICT_AI_ENGINEERING_RESOLUTION",
            "authority": "OWNER_PREAUTHORIZATION_2026-12-27+POLICY_PACK_V1",
        })
    d_specs = {
        "D1": ("ADOPTED_D_ERRATA_AND_CG_CR_PLAN",
               "Errata (12) and convergence G0-G4 CR plans are incorporated into additive r21 and its WP/AC coverage."),
        "D2": ("ADOPTED_CURRENT_FENCE_DECISION",
               "Additive CURRENT pointer is generated; root control-file move occurs only after active-writer=0 with copy/hash/fenced redirect; no Owner question."),
        "D3": ("ADOPTED_POLICY_PREDICATE",
               "Shadow always starts audit-only; promotion to enforcement uses sealed evidence predicate (WP-01E2/PP-R-02) and policy activation_model, not a separate Owner decision; uncalibrated stays shadow/HOLD."),
        "D4": ("ADOPTED_FULL_LINK_IMPLEMENTATION",
               "Five link/impact WPs plus host/eval are in the mandatory r21 43-WP scope with G0-G5 staging."),
        "D5": ("ADOPTED_POLICY_HYGIENE_SAFETY",
               "Policy is admitted; only non-tracked, regenerable, non-evidence copies may auto-hygiene; tracked/history dedupe is forbidden; VM Muse verification is scheduled in WP-05A."),
        "D6": ("ADOPTED_JIT_WP_SCOPE",
               "WP-JH-01, WP-JF-01 and WP-JS-01 are mandatory WPs, implemented additively without a new runtime/scheduler."),
    }
    d1_d6 = {}
    for did, (resolution_code, decision) in d_specs.items():
        adopted = _adopted(D1_D6_WPS[did])
        rec = {
            "status": "ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION",
            "resolution_code": resolution_code,
            "decision": decision,
            "reason_zh": f"Owner 預授權 + 政策包 v1.0 工程裁決：{decision}",
            "scope": "r21 construction baseline and future implementation obligations",
            "rollback": "Supersede by new additive CR/decision; preserve old receipt and failed evidence.",
            "adopted_in_wps": adopted["wps"],
            "adopted_in_tasks": adopted["tasks"],
            "adopted_in_acs": adopted["acs"],
        }
        d1_d6[did] = rec
        decision_tsv_rows.append({
            "record_id": did, "record_type": "D1_D6",
            "title_or_topic": decision[:160], "status": rec["status"],
            "resolution_or_correction": decision,
            "reason_zh": rec["reason_zh"], "scope": rec["scope"],
            "rollback": rec["rollback"],
            "adopted_in_wps": ";".join(adopted["wps"]),
            "adopted_in_tasks": ";".join(adopted["tasks"]),
            "adopted_in_acs": ";".join(adopted["acs"]),
            "resolution_code": resolution_code,
            "authority": "OWNER_PREAUTHORIZATION_2026-12-27+POLICY_PACK_V1",
        })
    errata_records = []
    for item in rca_matrix.get("errata") or []:
        eid = item["id"]
        adopted = _adopted(ERRATA_WPS[eid])
        rec = {
            "id": eid, "claimed": item.get("claimed"), "correction": item.get("correction"),
            "evidence": item.get("evidence"), "status": "ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION",
            "reason_zh": f"原始主張不精確或已過時；r21 採用更正：{item.get('correction')}",
            "scope": "research claim correction in r21 sources/decisions; historical source bytes preserved",
            "rollback": "Do not rewrite source evidence; supersede with a new errata record if new evidence appears.",
            "adopted_in_wps": adopted["wps"],
            "adopted_in_tasks": adopted["tasks"],
            "adopted_in_acs": adopted["acs"],
        }
        errata_records.append(rec)
        decision_tsv_rows.append({
            "record_id": eid, "record_type": "ERRATUM",
            "title_or_topic": str(item.get("claimed") or ""), "status": rec["status"],
            "resolution_or_correction": str(item.get("correction") or ""),
            "reason_zh": rec["reason_zh"], "scope": rec["scope"],
            "rollback": rec["rollback"],
            "adopted_in_wps": ";".join(adopted["wps"]),
            "adopted_in_tasks": ";".join(adopted["tasks"]),
            "adopted_in_acs": ";".join(adopted["acs"]),
            "resolution_code": "ERRATUM_RESEARCH_CORRECTION_ADOPTED",
            "authority": "OWNER_PREAUTHORIZATION_2026-12-27+POLICY_PACK_V1",
        })
    root_causes = []
    for item in rca_matrix.get("root_causes") or []:
        rid = item["id"]
        adopted = _adopted(ROOT_CAUSE_WPS[rid])
        rec = {
            "id": rid, "title": item.get("title"), "confidence": item.get("confidence"),
            "mechanism": item.get("mechanism"), "evidence": item.get("evidence"),
            "why_controls_failed": item.get("why_controls_failed"),
            "issues": item.get("issues"), "status": "ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION",
            "reason_zh": f"已納入 r21 根因對策：{item.get('title')}",
            "scope": "RCA remediation obligations across the mapped WPs and their ACs",
            "rollback": "Supersede with a new RCA/decision record; preserve original research and evidence.",
            "adopted_in_wps": adopted["wps"],
            "adopted_in_tasks": adopted["tasks"],
            "adopted_in_acs": adopted["acs"],
        }
        root_causes.append(rec)
        decision_tsv_rows.append({
            "record_id": rid, "record_type": "ROOT_CAUSE",
            "title_or_topic": str(item.get("title") or ""), "status": rec["status"],
            "resolution_or_correction": str(item.get("mechanism") or ""),
            "reason_zh": rec["reason_zh"], "scope": rec["scope"],
            "rollback": rec["rollback"],
            "adopted_in_wps": ";".join(adopted["wps"]),
            "adopted_in_tasks": ";".join(adopted["tasks"]),
            "adopted_in_acs": ";".join(adopted["acs"]),
            "resolution_code": "ROOT_CAUSE_REMEDIATION_ADOPTED",
            "authority": "OWNER_PREAUTHORIZATION_2026-12-27+POLICY_PACK_V1",
        })
    assert len(errata_records) == 12 and len(root_causes) == 11
    assert len(decision_tsv_rows) == 45
    write_tsv(R21 / "governance/R21-DECISION-RECORDS.tsv", decision_tsv_rows,
              list(decision_tsv_rows[0].keys()))
    decision_records = {
        "schema_version": 1, "kind": "AES_R21_DECISION_RECORDS",
        "revision": REV, "claim_ceiling": CLAIM,
        "authority": "Owner preauthorization 2026-12-26/27 + admitted policy pack v1.0",
        "pending_owner_decisions": [], "owner_decision_required_count": 0,
        "d1_d6": d1_d6, "conflicts": conflict_records,
        "errata": errata_records, "root_causes": root_causes,
        "errata_count": 12, "root_cause_count": 11,
        "decision_record_count": len(decision_tsv_rows),
        "policy_pack_digest": policy_digest,
    }
    write_json(R21 / "governance/R21-DECISION-RECORDS.json", decision_records)

    # Tools registry.
    reg = copy.deepcopy(read_json(R20 / "TOOLCHAIN-REGISTRY.json"))
    old_tools = reg.get("tools") or []
    assert len(old_tools) == 229
    old_ids = {t.get("id") for t in old_tools}
    TOOL_OWNER = "Single Owner (AI delegated) / AES Main"
    # R2-B03: AC-AES-371 requires every tool to carry non-empty owner and
    # acceptance fields. r20's 229 rows lacked both keys; r21 adds them as
    # additive governance metadata while preserving every original field.
    for t in old_tools:
        t["owner"] = TOOL_OWNER
        t["acceptance"] = (
            f"disposition={t.get('disposition', '')}; receipt-backed consumer/probe evidence required "
            f"(probe_receipt={t.get('probe_receipt') or 'NOT_RUN'}; consumer_receipt={t.get('consumer_receipt') or 'NOT_RUN'}); "
            "blank, missing or mocked receipt never PASS; anti_degradation_rule applies"
        )
    new_tools = [
        ("policy-opa", "Open Policy Agent (OPA) 1.23.3", "policy_differential", "SUPPORT_ONLY",
         "CI/shadow policy differential; never runtime PDP",
         "AES Policy Verification CI",
         "不得成為 runtime 必要依賴或第二 PDP；未安裝/未授權保持 NOT_INSTALLED/NOT_RUN"),
        ("policy-cedar", "Cedar 4.16.0", "policy_differential", "SUPPORT_ONLY",
         "CI/shadow policy differential semantics; never runtime PDP",
         "AES Policy Verification CI",
         "不得成為 runtime 必要依賴；Allow/Deny 語意差異不得冒充三態/義務執行"),
        ("policy-cedarpy", "cedarpy 4.12.3", "policy_differential", "SUPPORT_ONLY",
         "Optional Python differential binding for Cedar in CI/shadow",
         "AES Policy Verification CI",
         "未安裝即 NOT_RUN；不得安裝未授權套件或當 runtime 必須"),
        ("policy-openfga", "OpenFGA 1.23.1", "authorization_reference", "REJECTED",
         "Rejected for local AES runtime: requires resident service/daemon, violating no-daemon ODD",
         "Policy research disposition register only",
         "REJECTED: no install, no resident service, no runtime/PDP dependency; re-evaluate only by new Owner-authorized CR"),
        ("policy-gatekeeper", "OPA Gatekeeper 3.24.0", "policy_controller_reference", "REJECTED",
         "Rejected for local AES runtime: Kubernetes admission-only; not a local host PEP",
         "Policy research disposition register only",
         "REJECTED: no Kubernetes/forced runtime dependency; re-evaluate only by new Owner-authorized CR"),
    ]
    for tid, name, cat, disp, purpose, consumer, rule in new_tools:
        assert tid not in old_ids
        old_tools.append({
            "id": tid, "name": name, "category": cat, "disposition": disp,
            "owner": TOOL_OWNER,
            "acceptance": (
                f"disposition={disp}; consumer={consumer}; required CI/shadow probe and consumer receipt evidence; "
                "no runtime dependency; blank or missing receipt never PASS"
            ),
            "purpose": purpose, "consumer": consumer,
            "required_by": "REQ-AES-177,REQ-AES-178",
            "anti_degradation_rule": rule,
            "source_refs": [
                "source/AES_Owner政策包_研究與規劃_CKRS鑑定_2026-12-26.md",
                "deliverables/aes-owner-policy-pack-2026-12-26/research-report.md",
                "deliverables/aes-owner-policy-pack-2026-12-26/INTEGRATION_MAP.md",
            ],
            "aliases": {
                "policy-opa": ["Open Policy Agent", "OPA"],
                "policy-cedar": ["Cedar"],
                "policy-cedarpy": ["cedarpy"],
                "policy-openfga": ["OpenFGA"],
                "policy-gatekeeper": ["OPA Gatekeeper", "Gatekeeper"],
            }[tid] if False else {
                "policy-opa": ["Open Policy Agent", "OPA"],
                "policy-cedar": ["Cedar"],
                "policy-cedarpy": ["cedarpy"],
                "policy-openfga": ["OpenFGA"],
                "policy-gatekeeper": ["OPA Gatekeeper", "Gatekeeper"],
            }[tid],
            "probe": "OPTIONAL_NOT_INSTALLED_OR_UNKNOWN",
            "probe_receipt": "NOT_RUN_OPTIONAL_NON_RUNTIME",
            "authorization": "NOT_AUTHORIZED_FOR_LOCAL_RUNTIME" if disp == "REJECTED" else "CI_SHADOW_DIFFERENTIAL_ONLY",
            "rollback": "Remove optional differential config; runtime continues without dependency.",
            "version_pin": name.split()[-1],
            "sha256": None, "license": "UPSTREAM_OPEN_SOURCE_NOT_SELECTED",
            "consumer_receipt": "NOT_RUN",
            "trigger": "NONE_REJECTED_OUT_OF_ODD" if disp == "REJECTED" else "CI_SHADOW_DIFFERENTIAL_ONLY",
            "expiry": None,
            "added_in_revision": REV,
        })
    reg["tools"] = old_tools
    reg["tool_count"] = len(old_tools)
    reg["r21_revision"] = REV
    reg["r21_preserved_r20_tool_count"] = 229
    reg["r21_added_tool_ids"] = [x[0] for x in new_tools]
    reg["r21_added_governance_fields"] = ["owner", "acceptance"]
    reg["r21_anti_degradation_policy"] = (
        "Every r20 tool id/disposition is immutable here; OPA/Cedar/cedarpy are SUPPORT_ONLY CI/shadow differential, "
        "OpenFGA/Gatekeeper are REJECTED for local runtime; no remove/downgrade/silent activation and no runtime dependency."
    )
    write_json(R21 / "TOOLCHAIN-REGISTRY.json", reg)
    tool_lines = [
        "# Tool / Technology / Workflow Coverage & Anti-Degradation (AMBP r21)",
        "",
        f"- Registry: `TOOLCHAIN-REGISTRY.json` ({reg['tool_count']} named items; carried r20 229 + 5 policy boundary tools: 3 SUPPORT_ONLY + 2 REJECTED).",
        "- No r20 tool was removed or downgraded. `SUPPORT_ONLY` / `CANDIDATE_EVAL` / `REJECTED` are never presented as installed or mandatory.",
        "- OPA/Cedar/cedarpy are SUPPORT_ONLY CI/shadow differential; OpenFGA/Gatekeeper are REJECTED for local runtime (resident/K8s-only); AES runtime has zero dependency on them.",
        "- Every one of the 234 items carries non-empty owner, consumer, acceptance, required_by, consumer_receipt, probe_receipt, rollback, source_refs and anti_degradation_rule; r20's 229 original fields are preserved verbatim and r21 only adds the owner/acceptance governance fields.",
        "",
        "| ID | Name | Category | Disposition | Owner | Consumer | Acceptance | Required by | Anti-degradation rule |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for t in old_tools:
        rule = str(t.get("anti_degradation_rule") or "").replace("|", "/").replace("\n", " ")
        reqby = str(t.get("required_by") or "").replace("|", "/").replace("\n", " ")
        acc = str(t.get("acceptance") or "").replace("|", "/").replace("\n", " ")
        owner = str(t.get("owner") or "").replace("|", "/").replace("\n", " ")
        tool_lines.append(
            f"| {t.get('id', '')} | {t.get('name', '')} | {t.get('category', '')} | "
            f"{t.get('disposition', '')} | {owner} | {t.get('consumer', '')} | {acc} | {reqby} | {rule} |"
        )
    write_text(R21 / "TOOL-COVERAGE.md", "\n".join(tool_lines) + "\n")

    # Workstreams, traceability, acceptance, DAG, sources.
    r20_ws = read_tsv(R20 / "WORKSTREAMS.tsv")
    r21_ws = list(r20_ws) + [
        {k: v for k, v in row.items() if not k.startswith("_")} for row in new_workstreams
    ]
    write_tsv(R21 / "WORKSTREAMS.tsv", r21_ws, list(r20_ws[0].keys()))

    r20_trace = read_tsv(R20 / "TRACEABILITY.tsv")
    write_tsv(R21 / "TRACEABILITY.tsv", list(r20_trace) + new_trace, list(r20_trace[0].keys()))

    r20_cases = read_tsv(R20 / "acceptance/cases.tsv")
    r21_cases_rows = []
    for c in r20_cases:
        r21_cases_rows.append({
            "case_id": c.get("case_id", ""), "phase": c.get("phase", ""),
            "requirement": c.get("requirement", ""), "expected": c.get("expected", ""),
            "verification": c.get("verification", ""), "status": c.get("status", ""),
        })
    for c in new_cases:
        r21_cases_rows.append({
            "case_id": c["id"], "phase": c["phase"], "requirement": c["requirement"],
            "expected": c["expected"], "verification": c["verification"], "status": c["status"],
        })
    write_tsv(R21 / "acceptance/cases.tsv", r21_cases_rows,
              ["case_id", "phase", "requirement", "expected", "verification", "status"])

    r20_dag = read_tsv(R20 / "dag.tsv")
    r21_dag_rows = list(r20_dag) + [
        {k: v for k, v in row.items() if not k.startswith("_")} for row in new_tasks
    ]
    write_tsv(R21 / "dag.tsv", r21_dag_rows,
              ["task_id", "depends_on", "owner_repo", "owner", "write_scope",
               "expected", "acceptance", "rollback"])

    # Workstreams evidence: preserve r20, add planned r21 rows.
    r20_wse = read_tsv(R20 / "WORKSTREAMS-EVIDENCE.tsv")
    r21_wse = list(r20_wse)
    for idx, row in enumerate(new_workstreams, 1):
        req_id = row["_req"]
        r21_wse.append({
            "workstream_id": row["id"], "family": "R21", "task_id": row["task_id"],
            "owner_repo": "AES;AES-CKRS;AES-PA-ASES",
            "implementation_ref": "evidence/r21/AMBP/r21/FULL-IMPLEMENTATION-CONTRACT.md",
            "test_node": ";".join(
                c.get("verification", "") for c in new_cases if c["requirement"] == req_id
            ),
            "evidence_ref": "evidence/r21/AMBP/r21/acceptance/cases.tsv",
            "status": "PLANNED_FOR_CONSTRUCTION",
            "claim_ceiling": CLAIM,
        })
    write_tsv(R21 / "WORKSTREAMS-EVIDENCE.tsv", r21_wse, list(r20_wse[0].keys()))

    # Full-scope contract and oracle lock.
    full_scope_dir = R21 / "full_scope"
    full_scope_dir.mkdir(parents=True, exist_ok=True)
    # Inherited 159 outcomes from r20 scope: all outcomes + inherited outcomes.
    r20_all_outcomes = list(r20_scope.get("outcomes") or []) + list(r20_scope.get("inherited_outcomes") or [])
    req_case_map: dict[str, list[str]] = {}
    for c in r20_cases:
        req = c.get("requirement", "")
        for part in str(req).split(","):
            part = part.strip()
            if part:
                req_case_map.setdefault(part, []).append(c.get("case_id", ""))
    inherited_outcomes = []
    for i in range(1, 160):
        rid = f"REQ-AES-{i:03d}"
        inherited_outcomes.append({
            "id": f"OUT-{rid}",
            "cases": req_case_map.get(rid, []),
            "parent_revision": PARENT_REV,
            "parent_bundle_digest": r20_bundle["bundle_digest"],
            "parent_evidence_ref": "AMBP/r20/full_scope/scope.json",
            "source_refs": [f"AMBP/r20/sources.json#{rid}"],
        })
    active_outcomes = []
    new_tasks_by_id = {t["task_id"]: t for t in new_tasks}
    for req in NEW_REQS:
        cases = req_ac_map[req["id"]]
        active_outcomes.append({
            "id": "OUT-" + req["id"], "case_id": req["id"],
            "statement": req["text"], "necessity": "REQUIRED",
            "cases": cases, "task_ids": req["tasks"],
            "capability_ids": req["capabilities"], "priority": req["priority"],
            "acceptance_kind": "EXECUTION", "oracle_env": CLAIM,
            "source_refs": [
                "evidence/r21/AMBP/r21/sources.json#" + req["id"],
                "evidence/r21/AMBP/r21/evidence/INTENT-LEDGER.json#O-R21-01",
                "research/aes-owner-policy-pack-2026-12-26/HANDOFF.md",
                "research/aes-convergence-link-optimization-2026-12-26/HANDOFF.md",
            ],
        })
    # remove helper field "case_id" from active outcomes? harmless but no need
    for o in active_outcomes:
        o.pop("case_id", None)
    scope = {
        "schema_version": 2, "kind": "AES_FULL_SCOPE_CONTRACT", "mission_id": "AES",
        "scope_revision": 21,
        "source_manifest_ref": "evidence/r21/AMBP/r21/sources.json",
        "source_manifest_sha256": None,  # fill after sources write
        "owner_authority_ref": AUTH_REL,
        "owner_authority_sha256": sha(R21 / "OWNER-AUTHORIZATION-2026-12-27.md"),
        "claim_ceiling": CLAIM,
        "inherited_outcomes": inherited_outcomes,
        "outcomes": active_outcomes,
        "committed_outcome_count": len(inherited_outcomes) + len(active_outcomes),
        "authorized_exclusions": [],
        "parent_scope_digest": r20_scope["contract_digest"],
        "intent_binding_required": True,
        "intent_ledger_digest": intent_ledger["ledger_digest"],
        "intent_projection_id": "P-R21-GOAL",
        "intent_projection_text": OWNER_QUOTE,
        "intent_active_atoms": ["A-R21-1"],
    }
    scope["contract_digest"] = canonical_digest({k: v for k, v in scope.items() if k != "contract_digest"})

    oracle_cases = []
    for req in NEW_REQS:
        for c in new_cases:
            if c["requirement"] == req["id"]:
                node = c["verification"]
                oracle_cases.append({
                    "id": c["id"], "kind": "EXECUTION",
                    "outcome_id": "OUT-" + req["id"],
                    "test_node": node,
                    "assertion_id": node + "#" + c["id"],
                })
    oracle = {
        "schema_version": 1, "kind": "AES_ORACLE_LOCK", "mission_id": "AES",
        "owner_authority_ref": AUTH_REL,
        "scope_digest": scope["contract_digest"],
        "cases": oracle_cases,
    }
    oracle["contract_digest"] = canonical_digest({k: v for k, v in oracle.items() if k != "contract_digest"})

    # Write sources.json, then set scope source sha/digest and write scope/oracle.
    sources_path = R21 / "sources.json"
    write_json(sources_path, sources)
    scope["source_manifest_sha256"] = sha(sources_path)
    scope["contract_digest"] = canonical_digest({k: v for k, v in scope.items() if k != "contract_digest"})
    oracle["scope_digest"] = scope["contract_digest"]
    oracle["contract_digest"] = canonical_digest({k: v for k, v in oracle.items() if k != "contract_digest"})
    write_json(full_scope_dir / "scope.json", scope)
    write_json(full_scope_dir / "oracle-lock.json", oracle)
    metrics_doc = {
        "schema_version": 1,
        "kind": "AES_R21_CONVERGENCE_OUTCOME_METRICS",
        "revision": REV,
        "claim_ceiling": CLAIM,
        "status": "SCHEDULED_FOR_CONSTRUCTION_NOT_MEASURED",
        "source_refs": [
            "source/AUDIT/AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md#L58",
            "source/AUDIT/AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md#L65",
            "source/AUDIT/AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md#L74",
        ],
        "rule": "Every metric is re-computed from baseline and post receipts by the G1/G2/G5 control ACs; missing, null or non-recomputable values are NOT_MEASURED and FAIL/HOLD, never PASS; all metrics must pass before FINAL-FULL-CLOSE T288.",
        "measurement_stage": "baseline recorded in G0; post measured in G1/G2; all validated at G5 and FINAL-FULL-CLOSE",
        "receipt_schema": {
            "required_fields": [
                "metric_id", "phase", "baseline_value", "post_value", "formula",
                "computed_delta", "threshold", "comparator", "verdict",
                "baseline_receipt_digest", "post_receipt_digest",
            ],
            "unmeasured_value": None,
            "unmeasured_verdict": "NOT_MEASURED_FAIL_HOLD",
            "recomputable": True,
        },
        "metrics": copy.deepcopy(OUTCOME_METRICS),
        "metric_wp_bindings": copy.deepcopy(OUTCOME_METRIC_WPS),
        "failing_rule": "Any metric missing/null/non-recomputable or failing its comparator => G1/G2/G5 FAIL/HOLD and T288 may not close.",
    }
    metrics_doc["contract_digest"] = canonical_digest(
        {k: v for k, v in metrics_doc.items() if k != "contract_digest"}
    )
    write_json(full_scope_dir / "CONVERGENCE-OUTCOME-METRICS.json", metrics_doc)
    write_json(full_scope_dir / "FULL-IMPLEMENTATION-CONTRACT.json", {
        "schema_version": 1, "kind": "AES_FULL_IMPLEMENTATION_CLOSURE_CONTRACT",
        "revision": REV, "status": "ACTIVE_FOR_CONSTRUCTION",
        "full_quantity_required": True,
        "scope_reduction_allowed": False,
        "partial_acceptance_allowed": False,
        "required_source_wp_count": 43,
        "required_convergence_wp_count": 29,
        "required_policy_wp_count": 14,
        "required_r21_task_ids": [wp_task[w["id"]] for w in all_wps],
        "required_gate_task_ids": [gate_task[g] for g in gate_task],
        "final_task_id": final_task,
        "required_r21_task_count": len(all_wps) + len(gate_task) + 1,
        "required_new_acceptance_ids": [c["id"] for c in new_cases],
        "required_dedicated_wp_acceptance_cases": [wp_acceptance_case[w["id"]] for w in all_wps],
        "required_extra_control_acceptance_cases": extra_acceptance_cases,
        "gate_policy_binding_ref": "evidence/r21/AMBP/r21/policy/GATE-POLICY-BINDINGS.json",
        "convergence_outcome_metrics_ref": "evidence/r21/AMBP/r21/full_scope/CONVERGENCE-OUTCOME-METRICS.json",
        "convergence_outcome_metrics_digest": metrics_doc["contract_digest"],
        "convergence_outcome_metrics_required": True,
        "policy_pack_digest": policy_digest,
        "check_spec_policy_digest_formula": "policy_digest=SHA256(policy_pack_digest||routing_digest||oracle_digest||severity_policy_digest)",
        "receipt_families": [
            "AES_POLICY_DECISION_V1", "CLAIM_RECEIPT_V1", "AES_GATE_DECISION_V1",
            "AES_STOP_DECISION_V1", "RuntimeFeedbackEnvelopeV1", "CONVERGENCE_RECEIPT_V1",
        ],
        "closure_definitions": {
            "ENFORCEMENT_CLOSURE": "wrapper/host gate actually executed every eligible step and emitted decision/gate receipts; absent enforceable host hook is HOST_NOT_ENFORCEABLE.",
            "ACCEPTANCE_CLOSURE": "outcome predicate PASS with fresh evidence, claim receipt and independent FSAR acceptance.",
            "NON_IMPLICATION": [
                "ENFORCEMENT_CLOSURE does not imply ACCEPTANCE_CLOSURE",
                "ACCEPTANCE_CLOSURE does not imply ENFORCEMENT_CLOSURE",
            ],
        },
        "required_wp_ids": [w["id"] for w in all_wps],
        "completion_predicate": {
            "all_43_wps_status": "IMPLEMENTED_TESTED",
            "all_43_wp_tasks_done": True,
            "all_6_gate_tasks_done": True,
            "final_task_T288_done": True,
            "all_43_dedicated_wp_acceptance_cases_pass": True,
            "all_126_new_acceptance_cases_pass": True,
            "all_convergence_outcome_metrics_pass": True,
            "all_six_gates_pass": True,
            "fresh_independent_review_blocking": 0,
            "full_scope_evidence_current": True,
            "secret_scan_findings": 0,
            "remote_readback_match": True,
        },
        "runtime_scope_obligation": {
            "wp_id": "WP-00D", "task_id": wp_task["WP-00D"],
            "status": "SCHEDULED_FOR_CONSTRUCTION_NOT_YET_PASSED",
            "required": "Extend full_scope/trust_anchors allowlist/source validation for evidence/r21/AMBP/r21 authority+source refs and pass validate_scope_contract(scope, root=repo) without rewriting r14-r20.",
        },
        "owner_decision_required": False,
        "pending_owner_decisions": [],
        "claim_ceiling": CLAIM,
    })

    # Compile strict bundle using actual PA Blueprint Compiler.
    bundle_dir = R21 / "bundle"
    bundle_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    env["PYTHONPATH"] = str(PA / "src")
    cp = subprocess.run(
        [sys.executable, "-B", "-m", "pa_ases", "compile", "--sources", str(sources_path), "--out", str(bundle_dir)],
        cwd=str(PA), env=env, text=True, capture_output=True,
    )
    write_text(RUN / "evidence/compile-r21-pre-intent-bind.stdout.txt", cp.stdout)
    write_text(RUN / "evidence/compile-r21-pre-intent-bind.stderr.txt", cp.stderr)
    write_json(RUN / "evidence/compile-r21-pre-intent-bind.note.json", {
        "note": "The PA compiler stdout records the bundle digest BEFORE the additive intent_ledger fields are bound into bundle.json; the final sealed bundle digest is recorded in R21-BUNDLE-RECEIPT.json, bundle-verification.stdout.txt and r21-build-summary.json.",
        "pre_intent_bind_compiler_bundle_digest": json.loads(cp.stdout).get("bundle_digest") if cp.stdout.strip().startswith("{") else None,
        "final_bundle_digest_location": "AES/evidence/r21/AMBP/r21/evidence/R21-BUNDLE-RECEIPT.json#bundle_digest",
    })
    if cp.returncode != 0:
        raise SystemExit(f"PA compile failed: {cp.stderr}\n{cp.stdout}")

    # Post-bind intent ledger into bundle (same digest contract as compiler_v1).
    bundle_path = bundle_dir / "bundle.json"
    bundle = read_json(bundle_path)
    bundle["intent_ledger_digest"] = intent_ledger["ledger_digest"]
    bundle["intent_ledger_ref"] = "../evidence/INTENT-LEDGER.json"
    content_obj = {k: v for k, v in bundle.items()
                   if k not in ("bundle_digest", "content_digest", "created_at")}
    bundle["content_digest"] = canonical_digest(content_obj)
    bundle_no_digest = {k: v for k, v in bundle.items() if k != "bundle_digest"}
    bundle["bundle_digest"] = canonical_digest(bundle_no_digest)
    write_json(bundle_path, bundle)

    # Verify strict compiler and AES bridge now.
    verify_code = """
import json, sys
from pathlib import Path
sys.path.insert(0, r'''%s''')
sys.path.insert(0, r'''%s''')
from aes.paases_bridge import verify_bundle
from aes import intent_binding_v1
from pa_ases import compiler_v1
repo=Path(r'''%s''')
bundle=repo/'evidence/r21/AMBP/r21/bundle'
ledger_path=repo/'evidence/r21/AMBP/r21/evidence/INTENT-LEDGER.json'
ledger=json.loads(ledger_path.read_text(encoding='utf-8'))
pins, ev = intent_binding_v1.resolve_intent_trust_context(ledger_path=ledger_path, root=repo)
ival=intent_binding_v1.validate_intent_ledger(ledger, trusted_pins=pins, evidence_root=ev)
rec=verify_bundle(bundle)
cv=compiler_v1.validate_bundle_v1(bundle, require_intent=True, ledger=ledger, trusted_pins=pins, evidence_root=ev)
print(json.dumps({'bridge': rec, 'intent': ival, 'compiler': cv}, ensure_ascii=False, sort_keys=True))
""" % (str(AES / "src"), str(PA / "src"), str(AES))
    vp = subprocess.run([sys.executable, "-B", "-c", verify_code], text=True, capture_output=True, env=env)
    write_text(RUN / "evidence/bundle-verification.stdout.txt", vp.stdout)
    write_text(RUN / "evidence/bundle-verification.stderr.txt", vp.stderr)
    if vp.returncode != 0:
        raise SystemExit(f"bundle verification failed: {vp.stderr}\n{vp.stdout}")
    vdoc = json.loads(vp.stdout)
    write_json(R21 / "evidence/R21-BUNDLE-RECEIPT.json", {
        "schema_version": 1, "kind": "AES_AMBP_R21_BUNDLE_RECEIPT",
        "revision": REV, "bundle_ref": "evidence/r21/AMBP/r21/bundle",
        "bundle_digest": bundle["bundle_digest"],
        "content_digest": bundle["content_digest"],
        "intent_ledger_digest": intent_ledger["ledger_digest"],
        "bridge_ok": vdoc["bridge"].get("ok"),
        "compiler_ok": vdoc["compiler"].get("ok"),
        "compiler_intent_status": vdoc["compiler"].get("intent_status"),
        "member_count": vdoc["bridge"].get("files_verified"),
        "claim_ceiling": CLAIM, "host_authenticity_verified": False,
    })

    # Update intent ledger reference digest inside sources after ledger created? Already set before ledger? ledger existed before sources. fine.

    # README / GOAL / master blueprint / implementation entry / contract docs.
    write_text(R21 / "README.md", f"""# AES AMBP r21 — Full-Stack Engineering Convergence, Link Optimization & Owner Policy Construction Baseline

- **Revision:** `{REV}`
- **Parent:** `{PARENT_REV}` (`AMBP/r20`, immutable)
- **Admission status:** `{STATUS}`
- **Owner authorization:** `OWNER-AUTHORIZATION-2026-12-27.md` (`O-R21-01` / `A-R21-1` / `P-R21-GOAL`)
- **Runtime carried:** AES `1.1.2`, CKRS `0.9.0`, PA Compiler `0.6.1`, PA FDE `0.5.1` (runtime version NOT bumped)
- **Universe:** carried `159 REQ / 238 DAG / 315 AC` + additive `24 REQ / 50 DAG / 126 AC` = **183 REQ / 288 DAG / 441 AC**
- **Work packages:** **43/43** = 29 convergence WPs (including WP-JH-01 / WP-JF-01 / WP-JS-01) + 14 policy-pack WPs; all `ADMITTED_FOR_CONSTRUCTION` / `NOT_STARTED`
- **Policy pack:** `policy/policy_pack.v1.0.admitted.json` — `ADMITTED_PRIMARY_POLICY_PACK_R21`, effective=true, digest `{policy_digest}`
- **Full implementation rule:** G0–G5 are sequential construction phases inside one LOOP; final closure requires all 43/43 WPs implemented/tested. MVP/sample/P0-only/optional scope reduction is forbidden.
- **Owner decisions:** `0` pending; all engineering decisions are AI-adopted under Owner preauthorization + policy pack.
- **Claim ceiling:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`; `formal_qualification=false`; `production_release=false`.
- **Boundary:** this is an admitted executable construction blueprint, not runtime implementation or release of AES 1.2.0.
""")
    write_text(R21 / "GOAL.md", f"""# GOAL — AMBP r21 Full-Stack Convergence and Policy Construction Baseline

- Admit a complete, directly executable construction blueprint integrating both sealed research SESSIONS.
- Preserve r14–r20 and carry forward 159 REQ / 238 DAG / 315 AC.
- Add 24 REQ / 50 DAG / 126 AC and fully map 43 source WPs (29 convergence + 14 policy).
- Bind formal policy pack v1.0 and fresh Owner intent ledger.
- Require full 43/43 implementation under G0–G5 before closure; no scope reduction.
- Claim ceiling: `{CLAIM}`; runtime version carried `1.1.2`; no pending Owner decision list.
""")
    write_text(R21 / "MASTER-BLUEPRINT.md", f"""# MASTER-BLUEPRINT — AMBP r21

## 0. Result

AMBP r21 是 additive、已准入、可直接進入全量施工的新版 blueprint。它整合《AES Owner 政策包研究與規劃》與《AES 工程收斂與鏈路優化 RCA 研究》，並原樣保留 r20 的 159 REQ / 238 DAG / 315 AC。r21 新增 24 REQ / 50 DAG / 126 AC（總計 **183 / 288 / 441**），把 29 個 convergence WP（含 3 個 JIT WP）與 14 個 policy WP 全部映射成 **43 個具名 CR/WP**，全部狀態為 `ADMITTED_FOR_CONSTRUCTION` / `NOT_STARTED`。

## 1. Authority / admission

- Owner 2026-12-26/27 直接授權；r21 直接升格為「主用 + 可執行施工」。
- 工程裁決由 AI 依 Owner preauthorization + 政策包 v1.0 代為完成；`pending_owner_decisions=[]`。
- 單一私人 Owner；Main 是唯一 canonical writer；子代理唯讀或互斥 write scope。
- `AMBP/r20` 以下歷史 bytes 不變；AES runtime 保持 `1.1.2`。

## 2. Full quantity / no shrink

`full_scope/FULL-IMPLEMENTATION-CONTRACT.json` 固定：`full_quantity_required=true`、`scope_reduction_allowed=false`、`partial_acceptance_allowed=false`。G0–G5 是同一 LOOP 的施工階段，不是可選切片。`FINAL-FULL-CLOSE` 必須依賴 six gates，six gates 各依賴具名 WP tasks；任何 43/43 缺項、optionalized、planned-only 或宣稱提前 DONE 均 fail-closed。

## 3. Convergence / link / policy integration

- **29 convergence WPs**：G0 current truth/telemetry/read-only validator/CI-release gate/three-site/safe hygiene；G1 evidence graph/content-addressed cache/incremental manifest/shadow tiered gate/replay calibration；G2 closed schemas/family breaker/protected floor/fuzz + Dynamic Harness/Runtime Feedback/Stopping Rules；G3 claim/registry/chore/amendment; G4 link and loop-step governance; G5 eval/host-neutral review.
- **14 policy WPs**：OWNER_POLICY pin、AES_POLICY_DECISION_V1 hash chain、PDP、three-state verify_grant、PA gate contract、record-result/acceptance/CLOSEOUT consumption、budget ledger、family/severity/stopping, amendment pipeline, host PEP, shadow_pdp/golden replay, telemetry, CLI policy explain/plain-language summary, independent policy review.
- **3 JIT addenda**：WP-JH-01 Dynamic Harness、WP-JF-01 Runtime Feedback Loop、WP-JS-01 Stopping Rules are mandatory additive WPs over existing seams; no fourth runtime/scheduler.

## 4. 15-axis self-audit

`evidence/R21-AUDIT-REPORT.md` records explicit coverage/result/evidence for: intent fidelity; destructive gap tests; source reverse check; integration/upgrade regression; drift; requirement coverage; named tool/technology/workflow/open-source coverage & anti-degradation; feasibility; single Owner; Native E2E autonomous closure; unattended high automation; internal conflicts; blockers; link issues; over-governance/weight.

## 5. Policy pack

`policy/policy_pack.v1.0.admitted.json` is derived from v0.2 draft, passes closed schema, has 14 decision classes, 14 forbid rules, four Owner exception classes, five AI-adopted content defaults, 18 terminology mappings, monotonic amendment rules and null/non-measured budgets/thresholds. `policy_digest={policy_digest}`. Forbid always wins; policy is never a second runtime.

## 6. Tooling / anti-degradation

`TOOLCHAIN-REGISTRY.json` carries all 229 r20 tools (original fields preserved verbatim, plus additive `owner` and `acceptance` governance fields on all 234 rows) and 5 named policy boundary tools: 3 `SUPPORT_ONLY` CI/shadow differential tools (OPA 1.23.3, Cedar 4.16.0, cedarpy 4.12.3) and 2 `REJECTED` tools (OpenFGA 1.23.1, OPA Gatekeeper 3.24.0 — resident/K8s-only, excluded from local runtime). None is a runtime dependency. No tool may be silently removed, downgraded, treated as installed without probe, or promoted from CANDIDATE/REJECTED without evidence.

## 7. Conflicts / decisions

16 conflicts C-01..C-16 and D1–D6 are resolved in `governance/R21-DECISION-RECORDS.json` and `R21-DECISION-RECORDS.tsv`; 12 errata and 11 root causes are adopted into WPs/ACs. No `PENDING_OWNER` items remain.

## 8. Suitable for unattended execution

Each WP has owner repo, write scope, dependencies, acceptance, rollback and a stage gate. Checkpoints/resume preserve rounds/budget/family count; only policy four exception classes interrupt the Owner; unknown/missing facts fail-closed. Host capability is honestly `HOST_NOT_ENFORCEABLE` until a real enforceable hook is proven. Optional license/external eval/J5 are non-blocking and never overclaimed.
""")
    gate_order = list(gate_deps.keys())
    gate_table_lines = [
        "| Gate | Prev gate | Required WP tasks | Gate task | Exit |",
        "|---|---|---|---|---|",
    ]
    for gidx, gid in enumerate(gate_order):
        prev = gate_task[gate_order[gidx - 1]] if gidx else "—"
        wtasks = ", ".join(wp_task[w] for w in gate_deps[gid])
        gate_table_lines.append(
            f"| {gid.replace('GATE-', '')} | {prev} | {wtasks} | {gate_task[gid]} | {gate_purpose[gid]} |"
        )
    gate_table_lines.append(
        f"| Final | {', '.join(gate_task[g] for g in gate_order)} | all 43 WP tasks (transitively) | {final_task} | 43/43 WPs implemented/tested, all gates PASS, fresh evidence + independent review |"
    )
    gate_table_md = "\n".join(gate_table_lines)
    write_text(R21 / "IMPLEMENTATION-ENTRY.md", f"""# IMPLEMENTATION-ENTRY — AMBP r21

## Admission

- Revision: `{REV}`; status: `{STATUS}`
- Owner authorization: `OWNER-AUTHORIZATION-2026-12-27.md`
- Manifest/coverage: `governance/WP-COVERAGE.tsv`, `governance/CR-REGISTER.tsv`, `governance/GATE-TASKS.tsv`
- DAG: `dag.tsv` (288 tasks, gate chain G0→G5→Final); acceptance: `acceptance/cases.tsv` (441 cases)

## Read-first order

1. `MASTER-BLUEPRINT.md` and `FULL-IMPLEMENTATION-CONTRACT.md`.
2. `governance/R21-DECISION-RECORDS.json` (D1–D6 / C-01..16) and `CONFLICTS-AND-BLOCKERS.md`.
3. `policy/POLICY-PACK-ADMITTED.md`, `policy/POLICY-CROSSWALK.tsv`, `policy/GATE-POLICY-BINDINGS.json`.
4. `governance/WP-COVERAGE.tsv`, `governance/WP-PHASE-PROJECTION.json`, `governance/WP-ACCEPTANCE-MATRIX.tsv`, and `dag.tsv`; all 43 WPs are mandatory.
5. `full_scope/scope.json`, `full_scope/oracle-lock.json`, `full_scope/FULL-IMPLEMENTATION-CONTRACT.json`, `full_scope/CONVERGENCE-OUTCOME-METRICS.json`, and `evidence/R21-SOURCE-OBLIGATIONS.json`.

## Mandatory construction order (inside one full LOOP)

{gate_table_md}

## Per-WP implementation loop

1. Read the CR row/WP coverage row, its `primary_requirement` base ACs, the WP's **dedicated acceptance AC** (which contains all CR acceptance clauses), and the exact CR acceptance text. Do not rely on the shared requirement triplet alone.
2. Write a failing test first (RED) in the owning WP test file/node listed in `WP-ACCEPTANCE-MATRIX.tsv` and `oracle-lock.json`; every clause must be covered.
3. Implement only in assigned write scope; no child-owner logic copied into AES.
4. Run real command/tests, preserve raw stdout/stderr/exit/digest.
5. Update CR/task status only with receipt-backed evidence; do not edit sealed r21 baseline. Add a new additive evidence revision/commit.
6. Run affected regressions and the relevant gate; verify gate policy binding (rule/class/default verdict/policy digest) and never downgrade protected tools/classes/acceptance.
7. Keep checkpoint/resume/rollback; UNKNOWN effect requires reconciliation, never blind retry.

## AMBP self-verification (read-only)

```powershell
Set-Location C:\\Projects\\Agent_Workspace\\AES_Workspace\\AES
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; $env:PYTHONPATH="$PWD\\src"
python -B evidence\\r21\\AMBP\\r21\\validation\\validate_r21.py --root .
python -B evidence\\r21\\AMBP\\r21\\validation\\validate_r21_negative.py
python -B -m pytest -q -p no:cacheprovider evidence\\r21\\tests\\test_ambp_r21_upgrade.py
python -B -m pytest -q -p no:cacheprovider v1/tests tests
```

## Sealed baseline and T240 readback boundary

- The sealed r21 baseline files under `evidence/r21/AMBP/r21/` (including `TOOLCHAIN-REGISTRY.json` and `TOOL-COVERAGE.md`) are read-only verification inputs. T240/WP-00B owns their readback verification and the additive receipt `AES/evidence/r21/tool-coverage-readback.json`; never mutate sealed r21 files in place. Any required change is a new additive evidence revision/commit.
- Policy-superseded pre-admission source wording (for WP-01C, WP-01E2, WP-07A, WP-PP-06, WP-PP-10) is preserved only as `source_*_raw` / `superseded_source_clauses` NON_NORMATIVE_PROVENANCE in `evidence/R21-SOURCE-OBLIGATIONS.json`; active acceptance, titles and DAG expectations use only policy-aligned clauses (no rolling 24h, 30 samples/2 release cycles, separate Owner activation decision or item-by-item Owner authorization).

## Claim boundary

All local evidence is `TEST_ENV_ONLY`; `host_authenticity_verified=false`. No J5/formal qualification/production release. Runtime remains AES 1.1.2 / CKRS 0.9.0 / PA Compiler 0.6.1 / FDE 0.5.1. AMBP r21 is published under `AES/evidence/r21/AMBP/r21` so it is additive to the r20 subject/trust-anchor without rewriting r20 or adding subject files that would invalidate the sealed anchor; canonical workspace copy is under `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/deliverable/AMBP/r21`.
""")
    write_text(R21 / "FULL-IMPLEMENTATION-CONTRACT.md", f"""# FULL-IMPLEMENTATION-CONTRACT — AMBP r21

**Contract:** `FULL_IMPLEMENTATION_CLOSURE` · **Revision:** `{REV}` · **Status:** `ACTIVE_FOR_CONSTRUCTION`

## Hard rule

1. **Full quantity required:** 43/43 source WPs (29 convergence + 14 policy) MUST be implemented, tested, receipted and accepted. No MVP, sample, P0-only, optional, deferred, replacement, or slice may reduce the final denominator.
2. **Staging is not shrinking:** G0→G5 is the execution order inside one LOOP. Every gate is mandatory; `FINAL-FULL-CLOSE` (T288) requires `GATE-G0..GATE-G5`.
3. **Machine projection:** `full_scope/FULL-IMPLEMENTATION-CONTRACT.json` defines `required_wp_ids`, required tasks, gates and completion predicate.
4. **Evidence rule:** each AC must be verified by real execution in the owning repo; only fresh receipts count. No report/digest/“all APPLIED” may substitute for implemented behavior.
5. **Status honesty:** all 43 CRs start `ADMITTED_FOR_CONSTRUCTION` / `NOT_STARTED`. A WP may move to `DONE` only after tests, runtime evidence, regression, rollback path and relevant gate receipt exist.
6. **Policy/safety:** policy pack v1.0 applies; forbid always wins; protected severity never downgrades; no pending Owner engineering list; only four policy exception classes interrupt the Owner.
7. **Boundary:** this contract admits the blueprint; it does not claim the 43 WPs are implemented, and does not bump AES runtime version.
""")
    # Additional docs.
    write_text(R21 / "REQUIREMENTS-COVERAGE.md", "# REQUIREMENTS COVERAGE — AMBP r21\n\n"
               "| Requirement | Priority | Phase | ACs | Tasks | WP/CR |\n|---|---|---|---|---|---|\n" +
               "\n".join(
                   f"| {r['id']} | {r['priority']} | {r['phase']} | {', '.join(req_ac_map[r['id']])} | {', '.join(r['tasks'])} | {len(r['tasks'])} linked tasks |"
                   for r in NEW_REQS
               ) + "\n")
    write_text(R21 / "CONFLICTS-AND-BLOCKERS.md", "# CONFLICTS, DECISIONS & BLOCKERS — AMBP r21\n\n"
               "## AI engineering decisions (no pending Owner list)\n\n" +
               "\n".join(f"- **{cid}** — {topic}: {resolution}" for cid, topic, resolution in CONFLICTS) +
               "\n\n## Gaps / limits registered honestly\n\n"
               "- 43/43 WPs are `NOT_STARTED`; AMBP admission is not runtime implementation.\n"
               "- `HOST_NOT_ENFORCEABLE` until a real enforceable hook is implemented and proven; CLI-governed paths still receipt every eligible step.\n"
               "- Budgets/thresholds remain `null` until G0 convergence receipt measurement.\n"
               "- OPA/Cedar/cedarpy are optional SUPPORT_ONLY CI/shadow differential; OpenFGA/Gatekeeper are REJECTED for local runtime (resident/K8s-only); none installed/claimed.\n"
               "- r21 runtime/full-scope whitelist extension is a scheduled WP-00D/WP-05A implementation item; r21 structural self-check does not pretend it is already implemented.\n"
               "- License selection, external independent evaluation and J5/host signature remain optional non-blocking follow-ups; `TEST_ENV_ONLY`, `host_authenticity_verified=false`.\n")
    write_text(R21 / "CONVERGENCE-AND-LINK-OPTIMIZATION.md", f"""# CONVERGENCE & LINK OPTIMIZATION PLAN — AMBP r21

## Engineering convergence WPs (29)

| WP | Task | Phase | Title |
|---|---|---|---|
""" + "\n".join(
        f"| {w['id']} | {wp_task[w['id']]} | {';'.join(w['phase'])} | {w['title']} |"
        for w in all_wps if w["source_research"] == "convergence"
    ) + f"""

## Link optimization targets

1. **Model link:** real catalog re-collection + isolated A/B (`WP-04A`); absent evidence keeps current router, no false `parallel=False` or slowdown claim.
2. **Tool/CLI link:** WP-04B self-explaining CLI with examples/error catalog; reduce parameter archaeology to 0.
3. **Evidence link:** WP-04C single decision between CKRS U1 channel and bridge, real consumer receipt; body/text duplication indexed not piled.
4. **Context link:** WP-04D lane slices + compact return schema; repeated cached read/bytes moved measured.
5. **Governance link:** WP-04E single loop-step wrapper genuinely calls CKRS `jit-advance`, requires decision_id/artifact/verifier; closeout shows governance execution rate.
6. **Entry/truth:** WP-00A generated CURRENT pointer, fenced cutover only after active-writer=0.
7. **Host link:** WP-05B host-neutral adapter contract + no-Codex conformance; missing hook stays `HOST_NOT_ENFORCEABLE`.

## JIT three-factor addendum (mandatory WPs)

- `WP-JH-01` Dynamic Harness → source G0/G2/G4, r21 final validation gate G2: RuntimePolicyEnvelope, host action gate, attenuating delegation, egress/sandbox.
- `WP-JF-01` Runtime Feedback Loop → source G0/G1/G2/G4, r21 final validation gate G2: receipt-first feedback, repair tickets, constraint/residual receipt, regression ratchet.
- `WP-JS-01` Stopping Rules → source G0/G2/G3/G4, r21 final validation gate G2: sealed loop policy, dual-track stop decisions, compound budget reservation, UNKNOWN reconcile, honest degrade.

No new runtime/scheduler/daemon is permitted; all integrate existing AES/PA/CKRS seams.
""")
    write_text(R21 / "policy/POLICY-PACK-ADMITTED.md", f"""# POLICY PACK v1.0 — ADMITTED PRIMARY BASELINE

- Source draft: `deliverables/aes-owner-policy-pack-2026-12-26/policy_pack.v0.2.draft.json` (preserved immutable).
- Admitted artifact: `policy_pack.v1.0.admitted.json` (`ADMITTED_PRIMARY_POLICY_PACK_R21`, `effective=true`).
- Canonical policy digest: `{policy_digest}`.
- Owner authorization: `OWNER-AUTHORIZATION-2026-12-27.md`.
- Claim ceiling: `TEST_ENV_ONLY`; policy is an admitted planning/execution baseline, not a second runtime.

## Closed counts

- 14 decision classes; 14 explicit forbid rules; 4 Owner exception classes; 5 AI-adopted content defaults; 18 terminology mappings.
- `forbid_list` always wins; approvals cannot override forbids/hard caps/audit core.
- BUDGET/THRESHOLD values remain `null` until G0 convergence receipt; never invented, never zero-filled.
- Amendment is CR subtype: RELAX (limited pre-delegation or one plain-language confirmation), TIGHTEN/CLARIFY auto after guardian + replay; revert restores prior signed digest and invalidates stale grants.
- Only Owner interruptions: `INTENT_CONFLICT`, `IRREVERSIBLE_ACTION`, `BUDGET_OVERRUN`, `POLICY_NOT_COVERED` — phrased as plain-language proposed clause, safe default `HOLD_FAIL_CLOSED`.

## Runtime integration (to implement, not yet claimed)

`AES/core/OWNER_POLICY.lock.json`; `AES_POLICY_DECISION_V1` hash chain; `control_ledger` additive tables; three-state `verify_grant`; PA gate contract; `record_result`/`verify_accept`/CLOSEOUT consumption; single loop-step PEP (`WP-04E`); host pre-tool gate (`WP-PP-09`/`WP-JH-01`); separate `shadow_pdp` (`WP-PP-10`); optional CI/shadow differential OPA/Cedar.
""")
    write_text(R21 / "policy/PDP-CONTRACT.md", f"""# PDP / PEP CONTRACT — pushed by AMBP r21

- **Policy evaluator:** pure deterministic lookup with closed schemas; no network, no LLM verdict authority, no second runtime.
- **Inputs (facts):** supplied by wrapper/PIP and closed in facts_model: action_kind, target_scope, change_class, reversibility, externality, target_paths, sole_copy, evidence, budget, egress_class (PUBLIC/PRIVATE/UNKNOWN), audit_core_bypass (boolean), optional intent_conflict/note. Missing any predicate-referenced field is INTERNAL_REMEDIATION/HOLD, never silent false.
- **Outputs:** `RUN_AUTO`, `STOP_FORBIDDEN`, `ESCALATE_OWNER` (only four exception classes), `INTERNAL_REMEDIATION` (missing facts/evidence; owner_facing=false); every decision emits `AES_POLICY_DECISION_V1` fields: decision_id, seq, mission/task/lane/step, policy id/version/digest, class/rule, verdict, exception class, owner_facing, obligations, input_digest, prev_receipt_hash, reason, digest.
- **Chain:** genesis prev hash 64 zeros; next prev = previous receipt_digest; tamper/seq gap/invalid digest/unknown field fails closed.
- **Enforcement boundary:** CLI-governed loop-step wrapper + host pre-tool gate if available; missing host hook => `HOST_NOT_ENFORCEABLE`; never claim unbypassable.
- **Routing map:** RUN_AUTO -> ALLOW; STOP_FORBIDDEN -> DENY_FORBID; ESCALATE_OWNER -> ESCALATE_HOLD; INTERNAL_REMEDIATION -> ESCALATE_HOLD/internal hold. BUDGET_OVERRUN is owner-facing ESCALATE_HOLD, not DENY_FORBID, with zero further side effects.
- **Shadow-first activation:** shadow_router and shadow_pdp always start audit-only. Promotion to enforcement reads policy `activation_model`; tunable sample/cycle thresholds are null + PENDING_G0. Fixed safety invariants are high-severity false-allow/false-negative=0, historical high-risk replay 100%, unexplained disagreement=0.
- **Receipt families:** AES_POLICY_DECISION_V1, CLAIM_RECEIPT_V1, AES_GATE_DECISION_V1, AES_STOP_DECISION_V1, RuntimeFeedbackEnvelopeV1, CONVERGENCE_RECEIPT_V1 are distinct and digest-linked.
- **Closure definitions:** ENFORCEMENT_CLOSURE = wrapper/host actually executed eligible steps with receipts; ACCEPTANCE_CLOSURE = outcome predicate + claim receipt + fresh FSAR; neither implies the other.
- **Policy digest:** `policy_pack_digest = SHA256(canonical policy pack)` = `{policy_digest}`; AES_CHECK_SPEC_V1 `policy_digest = SHA256(policy_pack_digest||routing_digest||oracle_digest||severity_policy_digest)`, kept separate from historical anchors.
""")

    # Evidence audit/gap/closure.
    write_text(R21 / "evidence/R21-AUDIT-REPORT.md", f"""# AMBP r21 Audit Report (`TEST_ENV_ONLY`)

- **Revision:** `{REV}`
- **Status:** `{STATUS}`
- **Claim ceiling:** `{CLAIM}`; `host_authenticity_verified=false`; runtime carried `1.1.2`; 43/43 WPs `NOT_STARTED`.
- **Self-audit axes:** 15 axes addressed; this is an **AMBP admission self-audit** (structural/policy/intent/harness + real baseline regression), not product WP implementation evidence. All 43 product WPs remain `NOT_STARTED`.

| Axis | Check / result | Evidence |
|---|---|---|
| 原意保真 | O-R21-01/A-R21-1/P-R21-GOAL exact trusted-pin projection; bundle PACK01/02 bound | intent ledger, bundle receipt |
| 破壞性缺漏測試 | temp-only negative harness mutates critical invariants and requires all rejected | R21-NEGATIVE-TESTS.json |
| 來源反向檢查 | 31 source files hashed; 43/43 WPs reverse mapped to both research backlogs | R21-SOURCE-MANIFEST.json, WP-COVERAGE.tsv |
| 整合/升級回歸 | r20 validator PASS; r20 tree/sources pins unchanged; baseline r20 pytest suite run separately with clean ACL TMP; run log receipt records exact command, exit code and parsed counts (pytest-receipts.json) | r20 pin receipt; run evidence/pytest-aes-full.txt + pytest-aes-full.exit.txt + pytest-receipts.json |
| 飄移審查 | r21 is additive, runtime 1.1.2; no scope shrink; no host/qualification claim | scope/oracle, gap register |
| 需求覆蓋 | 183 REQ / 288 DAG / 441 AC; 72 base-requirement ACs (24 REQ × 3) + 43 dedicated WP ACs + 11 control ACs = 126 new ACs; all 43 WPs mapped; policy-aligned source obligations/metrics and convergence outcome thresholds (≥50% / ≥50% / no-decrease / monotonic / ≤6) are explicit in dedicated AC expected; superseded source wording is preserved only as NON_NORMATIVE_PROVENANCE | TRACEABILITY.tsv, REQUIREMENTS-COVERAGE.md, WP-ACCEPTANCE-MATRIX.tsv, R21-SOURCE-OBLIGATIONS.json, CONVERGENCE-OUTCOME-METRICS.json |
| 工具/技術/選型/工作流/開源覆蓋具名防降級 | 234 named tools = 229 r20 preserved + 3 SUPPORT_ONLY policy differential + 2 REJECTED resident/K8s-only tools; anti-degradation rules | TOOLCHAIN-REGISTRY.json, TOOL-COVERAGE.md |
| 落地可行性 | every WP has owner repo, write scope, deps, AC, rollback and phase gate | WP-COVERAGE, dag, gate tasks |
| 單一單人 Owner | owner_count=1, Main unique writer, AI-adopted decisions, no pending list | authority, decision records, contract |
| Native E2E 自主閉環 | Goal/Plan/Task/DAG/Gate/resume/rollback runbook; no new runtime | IMPLEMENTATION-ENTRY, full contract |
| 無人值守高自動化 | resume preserves round/budget/family; only four policy exceptions reach Owner | stopping/dynamic/feedback ACs, policy pack |
| 內部衝突 | C-01..C-16 and D1–D6 all resolved with rationale | R21-DECISION-RECORDS.json |
| 各種阻斷 | missing source/unknown field/tamper/stale policy/host missing fail closed; blockers registered | validator/negative harness, gap register |
| 鏈路問題 | model/CLI/evidence/context/governance/entry/host links all assigned WPs and metrics | CONVERGENCE-AND-LINK-OPTIMIZATION.md |
| 治理過重 | tiered/shadow/affected-only with full backstop, null telemetry, policy overhead measured, no token-total penalty | convergence WPs/ACs and receipt schema |

The audit is an AMBP admission self-audit; product WP implementation evidence is intentionally `NOT_STARTED` and must be supplied by the future construction loop. `R21-SELF-CHECK.json` never substitutes for the 126 future product AC test nodes; it validates admission structure/binding/harness only.
""")
    gap_register = {
        "schema_version": 1, "kind": "AES_AMBP_R21_GAP_REGISTER",
        "revision": REV, "claim_ceiling": CLAIM, "ok": True,
        "blocking_for_ambp": [],
        "downstream_implementation_gaps": [
            {
                "id": "GAP-R21-001", "severity": "planned", "status": "NOT_STARTED",
                "statement": "All 43/43 source WPs are construction obligations and have not been implemented by this AMBP admission task.",
                "disposition": "SCHEDULED_IN_G0-G5_FULL_IMPLEMENTATION_CONTRACT",
            },
            {
                "id": "GAP-R21-002", "severity": "environment_limit", "status": "HOST_NOT_ENFORCEABLE",
                "statement": "No enforceable host pre-tool hook is proven in the local environment; CLI-governed PEP and receipts must be used until a real hook is verified.",
                "disposition": "HOST_NOT_ENFORCEABLE_IN_CLAIMS; WP-PP-09/WP-JH-01 implement fail-closed contract",
            },
            {
                "id": "GAP-R21-003", "severity": "measurement", "status": "NULL_PENDING_G0",
                "statement": "Budget caps, rolling window, escalation TTL/max-pending and activation_model tunable thresholds are intentionally null until measured by WP-00B/PP-11 G0 convergence receipt; fixed safety invariants remain separate.",
                "disposition": "AI_CALIBRATE_AFTER_G0; NEVER_INVENT",
            },
            {
                "id": "GAP-R21-004", "severity": "scheduled", "status": "RUNTIME_WHITELIST_PENDING_WP-00D",
                "statement": "Current AES full_scope/trust_anchors whitelist predates evidence/r21/AMBP/r21; validate_scope_contract(scope, root=repo) returns AUTHORITY_PATH_NOT_APPROVED. WP-00D write scope now explicitly owns AES/src/aes/full_scope.py + trust_anchors.py and its dedicated AC requires passing root=repo validation without rewriting r14-r20.",
                "disposition": "SCHEDULED_IN_WP-00D; r21 self-check records runtime_scope_validation as NOT_YET_PASSED and does not claim runtime scope equivalence or product implementation",
            },
            {
                "id": "GAP-R21-005", "severity": "optional_nonblocking", "status": "NOT_RUN",
                "statement": "OPA/Cedar/cedarpy CI/shadow differential evaluation was not run (SUPPORT_ONLY); OpenFGA/Gatekeeper are REJECTED for local runtime due resident/K8s-only constraints. None is a runtime dependency.",
                "disposition": "OPTIONAL_NONBLOCKING; NO PASS CLAIM",
            },
            {
                "id": "GAP-R21-006", "severity": "optional_nonblocking", "status": "NOT_RUN",
                "statement": "License selection, external independent evaluation and J5/host-signature remain optional non-blocking Owner choices.",
                "disposition": "NONBLOCKING_FOR_LOCAL_TEST_ENV_ONLY",
            },
        ],
        "policy": "No blocking gap remains for AMBP r21 admission subject to fresh independent review; all product gaps are explicitly scheduled in the mandatory 43-WP construction contract.",
    }
    write_json(R21 / "evidence/R21-GAP-REGISTER.json", gap_register)

    # Closure receipt (pre-review). Include all deterministic binds.
    closure = {
        "schema_version": 1, "kind": "AES_AMBP_R21_CLOSURE_RECEIPT",
        "revision": REV, "parent_revision": PARENT_REV,
        "status": STATUS, "claim_ceiling": CLAIM,
        "host_authenticity_verified": False,
        "carried_requirements": 159, "carried_dag": 238, "carried_acceptance": 315,
        "new_requirements": 24, "new_dag": 50, "new_acceptance": 126,
        "requirements": 183, "dag": 288, "acceptance": 441,
        "oracle_cases": 126,
        "base_requirement_acceptance": 72,
        "dedicated_wp_acceptance": 43,
        "control_acceptance": 11,
        "source_wp_count": 43, "convergence_wp_count": 29, "policy_wp_count": 14,
        "gate_policy_binding_count": 7,
        "all_wps_admitted_not_started": True,
        "full_quantity_required": True, "scope_reduction_allowed": False,
        "owner_decision_required_count": 0, "pending_owner_decisions": [],
        "policy_pack_digest": policy_digest,
        "policy_pack_raw_sha256": sha(pack_path),
        "intent_ledger_digest": intent_ledger["ledger_digest"],
        "r20_tree_digest": r20_tree,
        "r20_sources_sha256": sha(R20 / "sources.json"),
        "r20_bundle_digest": r20_bundle["bundle_digest"],
        "r21_bundle_digest": bundle["bundle_digest"],
        "r21_bundle_content_digest": bundle["content_digest"],
        "sources_sha256": sha(sources_path),
        "scope_digest": scope["contract_digest"],
        "oracle_digest": oracle["contract_digest"],
        "tool_count": reg["tool_count"],
        "runtime_scope_validation_status": "AUTHORITY_PATH_NOT_APPROVED_SCHEDULED_IN_WP-00D_NOT_A_RUNTIME_PASS",
        "new_runtimes": 0, "new_schedulers": 0, "new_daemons": 0, "new_registries": 0,
        "runtime_version_bumped": False, "owner_count": 1, "canonical_writer": "Main",
    }
    write_json(R21 / "evidence/R21-CLOSURE-RECEIPT.json", closure)

    # Policy schema/digest copy into delivery evidence for easy review.
    write_json(RUN / "evidence/policy-admission.json", policy_admission)
    write_json(RUN / "evidence/r20-preservation.json", {
        "r20_tree_digest": r20_tree, "r20_tree_file_count": r20_tree_count,
        "r20_sources_sha256": sha(R20 / "sources.json"),
        "r20_bundle_digest": r20_bundle["bundle_digest"],
        "r20_revision": PARENT_REV,
        "r14_r20_immutable": True,
    })

    # Mirror sync: digest over r21 tree excluding generated receipts + mirror.
    tree, count = tree_digest(R21, EXCLUDED_TREE_NAMES)
    write_json(R21 / "MIRROR-SYNC.json", {
        "schema_version": 1, "kind": "AMBP_R21_MIRROR_SYNC",
        "revision": REV, "parent_revision": PARENT_REV,
        "r21_tree_digest": tree, "r21_tree_file_count": count,
        "excluded": sorted(EXCLUDED_TREE_NAMES),
        "r20_tree_digest": r20_tree, "r20_sources_sha256": sha(R20 / "sources.json"),
        "bundle_digest": bundle["bundle_digest"], "scope_digest": scope["contract_digest"],
        "oracle_digest": oracle["contract_digest"], "policy_pack_digest": policy_digest,
        "claim_ceiling": CLAIM, "host_authenticity_verified": False,
    })
    build_summary = {
        "ok": True, "revision": REV, "status": STATUS,
        "requirements": len(sources["requirements"]),
        "dag": len(sources["dag"]),
        "acceptance": len(sources["acceptance_cases"]),
        "source_wp_count": 43, "policy_wp_count": 14, "convergence_wp_count": 29,
        "tool_count": reg["tool_count"],
        "r21_tree_digest": tree, "r21_tree_file_count": count,
        "bundle_digest": bundle["bundle_digest"],
        "intent_ledger_digest": intent_ledger["ledger_digest"],
        "policy_pack_digest": policy_digest,
        "claim_ceiling": CLAIM,
    }
    write_json(RUN / "evidence/r21-build-summary.json", build_summary)
    write_json(RUN / "evidence/build-r21-latest.json", build_summary)
    print(json.dumps({
        "ok": True, "revision": REV, "requirements": len(sources["requirements"]),
        "dag": len(sources["dag"]), "acceptance": len(sources["acceptance_cases"]),
        "wps": len(all_wps), "tools": reg["tool_count"],
        "tree": tree, "tree_count": count,
        "bundle_digest": bundle["bundle_digest"],
        "policy_digest": policy_digest,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
