# 04 — Implementation & Verification（AES v0.5.0／AMBP 2026.12.21-r7）

## 1. r5/r6 AMBP 與 runtime 已執行

1. **Baseline/治理**：v0.4 可執行契約保留；AMBP r5/r6、Owner v05/v06、CR-019/020；原始上游與 P-1 baseline tags 不改。
2. **需求內嵌**：sources r7 含 REQ-026..036、DAG T28..T38、AC-37..58；四 PACK、GOAL、Master Blueprint、OpenSpec、README/AGENTS/policies 同步。
3. **代碼實作**：v0.5.0/r7 新增 vNext contracts/profile/migration、host_adapter、plan_registry、orchestrator、delegation、effects_v2、research_adapter、paases_evidence 與 VNext CLI；PA/CKRS candidate additive 接縫。
4. **狀態**：profile `ambp_revision=2026.12.21-r7`、`claim_status.native_plan_e2e=LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION`；R2-P0..R2-P7 已實作並本地測試；R2-P7-PG 已 released；R2-P8 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime PLANNED）。
5. **驗證/交付**：pytest、vNext E2E、doctor live、manifest、secret scan、fresh review、commit/push/readback/clean clone；r6 LOOP/evidence 與 workspace REPORT。

## 2. R2 runtime 實作狀態與退出 Gate（v0.5.0/r7）

R2-P0..R2-P7 已於 v0.5.0/r7 實作並本地測試（TEST_ENV_ONLY；`host_authenticity_verified=false`）；R2-P7-PG 已 released；R2-P8 為 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime 仍 PLANNED）。以下列實作落點與本地退出 Gate；所有結果不得冒充正式 qualification 或 host attestation。

| Phase / Task | 實作落點與檔案（v0.5.0/r7） | 退出 Gate（本地已跑；仍 TEST_ENV_ONLY） |
|---|---|---|
| R2-P0 / T28 | AMBP、core、docs、baseline inventory、candidate branches | tag/inventory 未動、上游 zero diff、文件 errata、舊測試不倒退 |
| R2-P1 / T29 | `core/contracts/*vnext*`、profile、`round_guard.py` migration、tests | schema 負測 fail-closed、舊 SQLite migration 成功、legacy 全綠 |
| R2-P2 / T30 | `src/aes/host_adapter.py`、`tests/test_vnext_runtime.py` | 真 raw NativeBindingReceipt；fixture/caller 不 strict；無介面才 LIMITED/BLOCKED |
| R2-P2 / T31 | `src/aes/plan_registry.py`、`orchestration.py`、`tests/test_vnext_runtime.py` | CAS success/stale拒、單 ACTIVE、SUPERSEDED、下游 invalidated |
| R2-P3 / T32 | `src/aes/orchestrator.py`、`round_guard.py`、AES-PA-ASES candidate、`tests/test_vnext_runtime.py`／`test_vnext_pa_integration.py`／`test_vnext_cli.py` | 合法 grant→PA ALLOW→execute；DENY/過期/撤銷/錯 scope exit2零效果；UNKNOWN不重送 |
| R2-P4 / T33 | `src/aes/delegation.py`、`orchestrator.py`、`tests/test_vnext_parallel.py`、`test_vnext_runtime.py` | ≥2 native child IDs、time overlap>0、2 disjoint worktrees、Main merge、regression；反例拒 |
| R2-P5 / T34 | `round_guard.py`、`effects_v2.py`、`tests/test_vnext_runtime.py` | 第4輪/alias/UNKNOWN/二次retry/tamper 拒；AcceptanceReceipt 完整；telemetry UNKNOWN；no-progress停 |
| R2-P6 / T35 | `src/aes/research_adapter.py`、`ckrs_v050_bridge.py`、AES-CKRS candidate、`tests/test_vnext_research_evidence.py`、`test_vnext_ckrs_candidate.py` | 真實小 v0.5 run handoff digest 對齊、task input_digest 引用、0.6.x 拒 |
| R2-P7 / T36 | `src/aes/paases_evidence.py`、`evidence.py`、AES-PA-ASES candidate、`tests/test_vnext_research_evidence.py`、`test_vnext_runtime.py` | PA assure/deliver/install/rollback 收據同 digest；fresh ReviewerReceipt；完整 E2E/rollback |
| R2-P7-PG / T37 | AMBP、profile、lock、docs、delivery evidence | 只有 Owner 明示才可 promote；未過不改 pin/tag/identity、不宣正式版本 |
| R2-P8 / T38 | 方法/CI candidate CR | 各自 CR 可選不阻塞核心；不改 HOLD/license/release |

## 3. 完整 E2E 最低門檻（本地結構驗證；host-attested E2E 未完成）

至少 1 個授權任務：本機 raw Native Goal/Plan receipt → strict activation → 2 個 disjoint worktrees＋真實 native child/重疊 → Main merge → fresh review → 受影響回歸 → private candidate delivery/rollback。本輪以 local `TEST_ENV_ONLY` 證據驗收，仍 `LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION`；若無法 host-attested，只可 LIMITED/BLOCKED/HOLD，不得補文件 PASS。

## 4. 驗收對照

| Cases | 主題 | 證據狀態 |
|---|---|---|
| AC-01..36 | v0.4 可執行契約在 v0.5 baseline 重跑 | `PASS_TESTED`（新 raw：pytest-v05／E2E v05／doctor／manifest） |
| AC-37..47 | r5 AMBP 文件契約：狀態分離、self-contained REQ/contracts/phases/commands/enforcement/Open Decisions | `DOC_CONTRACT_TESTED`（`tests/test_r5_ambp_upgrade.py`） |
| AC-48..56 | R2-P0..R2-P7 runtime 行為、本機 raw adapter/grant/worktree/handoff/assure | 本地 `PASS_TESTED`（TEST_ENV_ONLY；exact nodes＋raw） |
| AC-57..58 | R2-P7-PG Owner Promotion Gate／R2-P8 可選方法與 CI | `PLANNED`（另案 CR／Owner gate；不得 PASS_TESTED） |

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
| T-C0 baseline/upstream/文件 | AC-37 DOC＋AC-48 本地 PASS_TESTED；AC-14/26/27 回歸 |
| T-C1 vNext schema/CAS | AC-38/49/51 DOC＋本地 PASS_TESTED |
| T-C2 本機 raw vs fixture | AC-39/50 DOC＋本地 PASS_TESTED（結構） |
| T-C3 grant/ALLOW/deny gate | AC-41/52 DOC＋本地 PASS_TESTED |
| T-C4 worktree／並行結構 | AC-42/53 DOC＋本地 PASS_TESTED（fixture） |
| T-C5 三輪／effect／retry | AC-43/54 DOC＋本地 PASS_TESTED；AC-05..08 回歸 |
| T-C6 CKRS handoff | AC-44/55 DOC＋本地 PASS_TESTED（結構） |
| T-C7 統一 manifest／PA receipt／review | AC-45/56 DOC＋本地 PASS_TESTED（fixture） |
| T-C8 CEE descriptive/provenance | AC-09/21/32/36＋AC-46 DOC |
| T-C9 legacy regression/traceability | AC-14/33/34/35、`test_r5_ambp_upgrade.py` |
| T-C10 cross-store crash/lease/grant | AC-41/52 DOC＋本地 PASS_TESTED＋AC-57 PLANNED |
| T-C11 Promotion Gate | AC-46 DOC＋AC-57 PLANNED |

`AC-48..56` 為本地 TEST_ENV_ONLY `PASS_TESTED`（code＋exact test node＋raw）；`AC-57..58` 仍 PLANNED，未完成另案 CR／Owner gate 前不得改 PASS。`AC-37..47` 只證明文件／契約基線，並非 runtime 驗收。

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

v0.5.0/r7 已實作（TEST_ENV_ONLY）：`aes host bind-native`、`aes plan bind-goal|import-native|revise|activate|supersede|list|current`、`aes orchestrate activate|next|record-event|grant|verify-grant|record-result|record-delegation|merge|verify-accept|stop`、`aes orchestrate effect-*`、`aes research request|collect`、`aes evidence-v2 verify-assure|verify-install|manifest-build|manifest-verify`；PA `execute --aes-root --grant`／CKRS `aes-handoff` 在 candidate branches 可測。

## 6. 測試要求

- pytest 真跑、exit 0、0 failed/error；host symlink 權限不支援時 named skip。
- Negative tests：退役 claim key、缺/錯 claim_scope、缺 provenance、tamper、holdout 順序、scope 重疊、activation 缺件、manifest unsafe/duplicate、bundle missing/unexpected、fixture 推論宿主無 Native Plan、PLANNED AC 誤標 PASS、原始上游/P-1 baseline 變動。
- 不得 mock 取代未執行 live readback；未執行記 UNKNOWN/NOT_RUN。
- 新 runtime 正測只能以真實 raw/test node/exit/commit 綁定；文件測試不得冒充 runtime 驗收。

## 7. 工程 LOOP 與證據

- 工程 LOOP ≤5 iterations；成功即停；達 terminal/HOLD/無進展即停；不得開第 6 次。
- 每輪 log 必須涵蓋：execute/review/test/research/RCA/repair/regression/acceptance；產品 L3 delivery rounds 仍 ≤3 並分層。
- r6 新路徑：`evidence/tests/pytest-v06.txt`＋receipt、`evidence/vnext/e2e/`、`evidence/loop/LOOP-LOG-v0.5.0-r6.md`、`evidence/security/secret-scan-v06.json`、`evidence/review/fresh-review-v06-*.md`、版本化 delivery/readback evidence、`upgrade-2026.12.20-runtime-v05/`。
- v0.4 與 v0.5 歷史 evidence 保留原樣，不作本次新結果，也不改寫。

## 8. 回滾

- 程式／文件：revert v0.5 AMBP commit 回 v0.4 baseline `009bf89…`。
- 安裝：版本化 delivery drill 以 LKG 還原；wheel 私 candidate，不改正式 release。
- 狀態：保留 SQLite/CEE/PA/CKRS raw；不手改 DB；UNKNOWN 依 reconcile；不回退 CKRS 0.6.x。
- 副本：只回 candidate branch commit；baseline tags 不動。

## 9. 保留限制與 Open Owner Decisions

- `TEST_ENV_ONLY`；`host_authenticity_verified=false`；native Plan E2E `LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION`（本機 raw adapter 已實作，非 host attestation）。
- PA `PRODUCT_HOLD`／J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`；CEE 只描述性。
- Open Owner Decisions：R2-P7-PG Promotion Gate；R2-P8 範圍；native direct hook；host-attested E2E 任務與成本。全部仍 OPEN／PLANNED。
- 結構完整性、bundle digest、manifest、文件測試均不等於 runtime 實作、語義品質、host authenticity 或正式資格。

## r7 驗證與自檢（2026.12.21-r7）

- **施工序列**：T39–T50 對應全域 I00–I11／PA P0–P9／CKRS C00–C10；U00–U09 見 `AMBP/r7/BLUEPRINT-TRACEABILITY.tsv`。
- **驗收**：AC-AES-59..76：DOC_CONTRACT_TESTED（59、69、70、71、73、76）與 PLANNED（60–68、72、74、75）分列；runtime 新能力未實作前不得 PASS_TESTED。
- **必要自檢**（全部見 `AMBP/r7/SELF-CHECK-REPORT.md`、`AMBP/r7/DESTRUCTIVE-GAP-TESTS.json`、`evidence/r7/`）：
  1. 破壞性缺漏測試（缺件、digest tamper、空/重複/路徑逃逸、狀態誤標、舊 0.6 gate 濫用、退役 claim）；
  2. 來源反向檢查（REQ→DAG→AC→spec→bundle→cases.tsv 反向與正向閉合；sources 20/47/50/76）；
  3. 整合／升級回歸審查（AES pytest、doctor、bundle verify、e2e、manifest、plugin-dist runtime 同步）；
  4. 飄移審查（revision/version/digest/status 字串一致；remote/local CKRS tree pin 差異登錄）；
  5. 需求覆蓋審查（REQ-AES-037..047 全部在 spec/blueprint/bundle/acceptance）；
  6. 工具／技術／選型／工作流／開源項目覆蓋度、具名與防降級審查（`AMBP/r7/TOOLCHAIN-COVERAGE.tsv`）；
  7. 落地可行性檢查（每 REQ 有 task/AC/owner/rollback；未把候選當已驗收）；
  8. 單一 Owner／Main canonical writer、Native E2E 邊界、無人值守高自動化邊界；
  9. 內部衝突、阻斷、鏈路、治理過重檢查（CR-U 清單、HOLD 條件、WIP/審查負擔上限）。
- **狀態分離**：AMBP `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`；package release 維持 `MAIN_PRIMARY_RELEASED_V0_5_0`；runtime `V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED`；R2-P8 `AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`；P8 runtime 仍 PLANNED。
