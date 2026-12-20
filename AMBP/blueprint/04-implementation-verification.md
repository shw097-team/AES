# 04 — Implementation & Verification（AES v0.5.0／AMBP 2026.12.20-r5）

## 1. 本輪 AMBP 已執行

1. **Baseline/治理**：AES 0.4.0（`009bf89…`）→ AMBP r5／套件版本 0.5.0；Owner v05、CR-019、狀態分離；原始上游與 P-1 baseline 不改。
2. **需求內嵌**：sources r5 新增 REQ-026..036、DAG T28..T38、AC-37..58；四 PACK、GOAL、Master Blueprint、OpenSpec、README/AGENTS/policies 同步。
3. **代碼邊界更新**：版本字串、profile `product_version/ambp_revision`、`claim_status.native_plan_e2e=LIMITED_NATIVE_BINDING_NOT_IMPLEMENTED`、e2e 版本化輸出。
4. **測試**：既有 121 passed/1 named skip regression 全綠；新增 r5 traceability、bundle 自足、state separation、PLANNED vs DOC 狀態、退役 claim/fixture 禁令、上游 freeze 未變測試。
5. **驗證/交付**：PA-ASES Blueprint Compiler 重編；pytest v05 raw；E2E v05；doctor；manifest；secret scan；fresh review；commit/push/readback/clean clone；v0.5 LOOP/evidence、workspace REPORT。

## 2. R2 runtime 尚未施工（全部 PLANNED）

下表是未來施工的檔案落點與退出條件；目前沒有人宣稱它存在或通過。所有新 CLI／模組皆 `PLANNED_NOT_IMPLEMENTED`。

| Phase / Task | 檔案落點（PLANNED） | 退出 Gate（實作後才可驗） |
|---|---|---|
| R2-P0 / T28 | AMBP、core、docs、baseline inventory、candidate branches | tag/inventory 未動、上游 zero diff、文件 errata、舊測試不倒退 |
| R2-P1 / T29 | `core/contracts/*vnext*`、profile、`round_guard.py` migration、tests | schema 負測 fail-closed、舊 SQLite migration 成功、legacy 全綠 |
| R2-P2 / T30 | `src/aes/host_adapter.py`、`tests/test_host_adapter.py` | 真 raw NativeBindingReceipt；fixture/caller 不 strict；無介面才 LIMITED/BLOCKED |
| R2-P2 / T31 | `src/aes/plan_registry.py`、`orchestration.py`、tests | CAS success/stale拒、單 ACTIVE、SUPERSEDED、下游 invalidated |
| R2-P3 / T32 | `src/aes/orchestrator.py`、`round_guard.py`、AES-PA-ASES candidate、tests | 合法 grant→PA ALLOW→execute；DENY/過期/撤銷/錯 scope exit2零效果；UNKNOWN不重送 |
| R2-P4 / T33 | `src/aes/delegation.py`、`orchestrator.py`、tests | ≥2 native child IDs、time overlap>0、2 disjoint worktrees、Main merge、regression；反例拒 |
| R2-P5 / T34 | `round_guard.py`、tests | 第4輪/alias/UNKNOWN/二次retry/tamper 拒；AcceptanceReceipt 完整；telemetry UNKNOWN；no-progress停 |
| R2-P6 / T35 | `src/aes/research_adapter.py`、`ckrs_v050_bridge.py`、AES-CKRS candidate、tests | 真實小 v0.5 run handoff digest 對齊、task input_digest 引用、0.6.x 拒 |
| R2-P7 / T36 | `src/aes/paases_evidence.py`、`evidence.py`、AES-PA-ASES candidate、tests | PA assure/deliver/install/rollback 收據同 digest；fresh ReviewerReceipt；完整 E2E/rollback |
| R2-P7-PG / T37 | AMBP、profile、lock、docs、delivery evidence | 只有 Owner 明示才可 promote；未過不改 pin/tag/identity、不宣正式版本 |
| R2-P8 / T38 | 方法/CI candidate CR | 各自 CR 可選不阻塞核心；不改 HOLD/license/release |

## 3. 完整 E2E 最低門檻（PLANNED）

至少 1 個授權任務：真實 Native Goal/Plan raw receipt → strict activation → 2 個 disjoint worktrees＋真實 native subagent 真重疊 → Main merge → fresh review → 受影響回歸 → private candidate delivery/rollback。若做到只能 `LIMITED`/`BLOCKED_HOST_CAPABILITY`/`HOLD`，不得補文件 PASS。現行 v0.5 E2E 只是既有 v0.4 CLI 功能回歸與 AMBP bundle 驗證，不是 R2 完整 E2E。

## 4. 驗收對照

| Cases | 主題 | 證據狀態 |
|---|---|---|
| AC-01..36 | v0.4 可執行契約在 v0.5 baseline 重跑 | `PASS_TESTED`（新 raw：pytest-v05／E2E v05／doctor／manifest） |
| AC-37..47 | r5 AMBP 文件契約：狀態分離、self-contained REQ/contracts/phases/commands/enforcement/Open Decisions | `DOC_CONTRACT_TESTED`（`tests/test_r5_ambp_upgrade.py`） |
| AC-48..58 | R2-P0..P8 runtime 行為、真實 adapter/grant/worktree/handoff/assure/promotion/P8 | `PLANNED`（無 test node/raw，不得 PASS_TESTED） |

完整 58 案見 `AMBP/acceptance/cases.tsv`。舊 v0.4 歷史證據仍保留原路徑或 git 歷史。

## 4.1 R1–R14 與 T-C0–T-C11 自足追溯矩陣

| r2 需求 | AMBP 對應 |
|---|---|
| R1 單一 Owner/Main、角色分離 | REQ-001、010、026、034 |
| R2 3 plugins＋薄 profile、無第四 runtime | REQ-001、027、035 |
| R3 原始上游唯讀、副本 candidate 升級 | REQ-018、026、035 |
| R4 CKRS v0.5.0 唯一基線 | REQ-017、019、033 |
| R5 Native Plan 真 adapter／fixture 禁令 | REQ-002、028 |
| R6 AES strict gate／PA 執行前 ALLOW | REQ-013、029、030 |
| R7 真 native subagents/worktrees/Main merge | REQ-007、031 |
| R8 有界 LOOP／L3／effect/UNKNOWN | REQ-005、006、023、032 |
| R9 append-only PlanRevision／CAS／invalidation | REQ-003、020、029 |
| R10 CKRS research handoff | REQ-019、021、033 |
| R11 統一證據鏈／fresh ReviewerReceipt | REQ-008、011、034 |
| R12 CEE 固定描述性／退役 claim | REQ-009、015、022、025、035 |
| R13 HOLD/license/release 不變 | REQ-024、035 |
| R14 strict profile／single-lane reason | REQ-030 |

| r2 驗收軸 | AMBP acceptance 對應 |
|---|---|
| T-C0 baseline/upstream/文件 | AC-37 DOC＋AC-48 PLANNED；AC-14/26/27 回歸 |
| T-C1 vNext schema/CAS | AC-38/49/51 DOC＋PLANNED |
| T-C2 真 Native raw vs fixture | AC-39/50 DOC＋PLANNED |
| T-C3 grant/ALLOW/deny gate | AC-41/52 DOC＋PLANNED |
| T-C4 真並行／worktree／merge | AC-42/53 DOC＋PLANNED |
| T-C5 三輪／effect／retry | AC-43/54 DOC＋PLANNED；AC-05..08 回歸 |
| T-C6 CKRS handoff | AC-44/55 DOC＋PLANNED |
| T-C7 統一 manifest／PA deliver／review | AC-45/56 DOC＋PLANNED |
| T-C8 CEE descriptive/provenance | AC-09/21/32/36＋AC-46 DOC |
| T-C9 legacy regression/traceability | AC-14/33/34/35、`test_r5_ambp_upgrade.py` |
| T-C10 cross-store crash/lease/grant | AC-41/52/57 DOC＋PLANNED |
| T-C11 Promotion Gate | AC-46/57 DOC＋PLANNED |

`AC-48..58` 為 runtime PLANNED；在實作、test node、raw 與 evidence class 齊全前不得改 `PASS_TESTED`。`AC-37..47` 只證明文件／契約基線，並非 runtime 驗收。

## 5. 指令

現行（本輪實際驗證）：

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONPATH = "$PWD\src"
python -B -m aes version
python -B -m aes doctor
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B scripts\e2e_demo.py
python -B scripts\secret_scan.py
python -B -m aes manifest-build --run-dir . --out DELIVERY-MANIFEST.json
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

Blueprint 重建：`PA_ASES_WORKTREE=<readonly PA-ASES src parent> scripts/build_ambp.sh`（先編到臨時目錄，驗證後替換，再更新 `core/AES.lock.json` digest；不要手改 bundle）。

PLANNED（R2 實作前不可用）：`aes orchestrate *`、`aes plan import-native/revise/activate/supersede`、`aes research request/collect`、PA `execute --aes-root --grant`、CKRS `aes-handoff`。

## 6. 測試要求

- pytest 真跑、exit 0、0 failed/error；host symlink 權限不支援時 named skip。
- Negative tests：退役 claim key、缺/錯 claim_scope、缺 provenance、tamper、holdout 順序、scope 重疊、activation 缺件、manifest unsafe/duplicate、bundle missing/unexpected、fixture 推論宿主無 Native Plan、PLANNED AC 誤標 PASS、原始上游/P-1 baseline 變動。
- 不得 mock 取代未執行 live readback；未執行記 UNKNOWN/NOT_RUN。
- 新 runtime 正測只能以真實 raw/test node/exit/commit 綁定；文件測試不得冒充 runtime 驗收。

## 7. 工程 LOOP 與證據

- 工程 LOOP ≤5 iterations；成功即停；達 terminal/HOLD/無進展即停；不得開第 6 次。
- 每輪 log 必須涵蓋：execute/review/test/research/RCA/repair/regression/acceptance；產品 L3 delivery rounds 仍 ≤3 並分層。
- v0.5 新路徑：`evidence/tests/pytest-v05.txt`＋receipt、`evidence/v05/e2e/`、`evidence/loop/LOOP-LOG-v0.5.0.md`、`evidence/security/secret-scan-v05.json`、`evidence/review/fresh-review-v05-*.md`、版本化 delivery/readback evidence、`upgrade-2026.12.20-v05/`。
- v0.4 及更早 evidence 保留原樣，不作本次新結果，也不改寫。

## 8. 回滾

- 程式／文件：revert v0.5 AMBP commit 回 v0.4 baseline `009bf89…`。
- 安裝：版本化 delivery drill 以 LKG 還原；wheel 私 candidate，不改正式 release。
- 狀態：保留 SQLite/CEE/PA/CKRS raw；不手改 DB；UNKNOWN 依 reconcile；不回退 CKRS 0.6.x。
- 副本：只回 candidate branch commit；baseline tags 不動。

## 9. 保留限制與 Open Owner Decisions

- `TEST_ENV_ONLY`；`host_authenticity_verified=false`；native Plan E2E `LIMITED`（因 R2 adapter 尚未實作，非因宿主被證無能力）。
- PA `PRODUCT_HOLD`／J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`；CEE 只描述性。
- r2 §8 Open Owner Decisions：runtime 施工啟動／branch／預算；native direct hook；Promotion Gate；P8 範圍；真 E2E 任務與成本。全部尚未代決。
- 結構完整性、bundle digest、manifest、文件測試均不等於 runtime 實作、語義品質、host authenticity 或正式資格。
