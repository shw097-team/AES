# AES Master Blueprint（v0.5.0／AMBP 2026.12.21-r7）

**狀態：** Owner 2026-12-20 核准：`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（r7 主用＋可執行施工；v0.5.0 package 仍 `MAIN_PRIMARY_RELEASED_V0_5_0`）；`MAIN_PRIMARY_RELEASED_V0_5_0`、release tag `v0.5.0`；runtime `V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED`；R2-P0..R2-P7 已實作並本地測試（TEST_ENV_ONLY）；R2-P7-PG 已核准 promotion；R2-P8 為 `AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`（runtime 仍 PLANNED）。CKRS `v0.5.0` 唯一基線；`v0.6.1`／`v0.6.2` 失敗反例；CEE 固定 `DESCRIPTIVE_ONLY`。`TEST_ENV_ONLY`、`host_authenticity_verified=false`；PA/CKRS J5／license 邊界不變。

## 1. 身分與憲法

- **Product**：AES（Agentic Engineering Stack），PA-ASES × CKRS 的 thin execution control plane。
- **Single Owner**：Owner 決定目標、權限、預算、Promotion 與界線；無人值守不等於放棄核准。
- **Main canonical writer**：Main 是唯一合併／canonical 狀態寫入者；所有子代理 `canonical_writer=false`；researcher/reviewer/verifier 唯讀，Maker 只在 Main 授權的專屬 disjoint worktree/write_scope 寫入。
- **Native-first**：重用 Codex 原生 Goal/Plan/Plan mode/subagent/worktree、PA-ASES Compiler/FDE Stack、CKRS v0.5；AES 只補契約、協調、gate 與 receipts；thin ≠ passive validator。
- **No fourth runtime**：3 plugins＋1 個 active `aes-joint` profile family＋1 CLI；不新增 scheduler、daemon、第三 agent loop、第二 Goal/Plan 或第二 canonical writer。
- **原始上游唯讀、副本可候選升級**：`PA-ASES_Workspace`、`CKRS_Workspace`、`source` 不改；`AES-PA-ASES`／`AES-CKRS` baseline/tag/inventory 不動，未來只在 candidate branch/version 升級。

## 2. 版本與資產

| 項目 | 現行值 |
|---|---|
| AES | `0.5.0`；AMBP `2026.12.21-r7`；v0.4 baseline 回歸＋R2-P0..R2-P7 runtime 已實作並本地測試 |
| AMBP | 20 turns／47 REQ（001..047）／50 DAG（T01..T50）／76 AC（36 歷史＋11 DOC＋9 runtime PASS_TESTED＋2 PLANNED＋r7：6 DOC＋12 PLANNED） |
| Plugins | blueprint-compiler `0.3.4`、fde-stack `0.1.0`、CKRS `0.5.0` |
| CKRS plugin tree | `6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f` |
| AES-PA-ASES | PA main `8a9493e`；tree `54b886d…`；PRODUCT_HOLD／J5 pending；baseline tag 不動 |
| AES-CKRS | CKRS main `2ec7090`；tree `b48c570…`；v0.5.0；license PENDING；baseline tag 不動 |
| License / release | AES／CKRS `PENDING`；PA private use；formal release `NOT_AUTHORIZED` |

## 3. 核心模組

### 現行可執行（v0.4 baseline 回歸＋v0.5.0/r7 R2 runtime；TEST_ENV_ONLY）

| 模組 | 責任 |
|---|---|
| `core/profiles/aes-joint.json` | 版本、plugin bindings、三輪、early stop、lane caps、M0–M4、activation、claim 白名單 |
| `src/aes/orchestration.py` | profile/GoalCard/ExecPlan DAG/LaneMatrix/scope/probe/activation validators |
| `src/aes/round_guard.py` | SQLite missions/rounds/strategies/effects/goal_bindings/activations |
| `src/aes/cee.py` | 描述性 CEE：preregister/holdout/trial/provenance/evaluate |
| `src/aes/ckrs_v050_bridge.py` | CKRS v0.5 read-only structural binding；`ckrs_bridge.py` 僅 legacy |
| `src/aes/paases_bridge.py` | AMBP bundle 唯讀驗證 |
| `src/aes/evidence.py` | 相對路徑 SHA-256/bytes manifest build/verify |
| `src/aes/cli.py` | `python -m aes` JSON CLI |

### R2 runtime 模組（v0.5.0/r7 已實作並本地測試；TEST_ENV_ONLY）

`control_ledger.py`、`host_adapter.py`、`plan_registry.py`、`orchestrator.py`、`delegation.py`、`effects_v2.py`、`research_adapter.py`、`paases_evidence.py`；PA-ASES candidate strict execute gate；CKRS candidate read-only `aes-handoff`；RoundGuard vNext tables（共用既有 SQLite，legacy route 保留）。R2-P7-PG 已 released；R2-P8 為 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime 仍 PLANNED）。

## 4. v0.5.0 變更（CR-AES-019／CR-AES-020）

1. AMBP 主用可施工授權與 runtime 狀態分離（r6：R2-P0..R2-P7 本地實作測試；P7-PG released／P8 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime PLANNED））。
2. 自足內嵌 r2 R1–R14：vNext 契約、狀態權威、命令介面、enforcement matrix、R2-P0..P8／P7-PG、T-C0..C11、DoR、Open Owner Decisions、防降級清單。
3. 修正舊誤讀：fixture ≠ 宿主永久無 Native Plan；副本可 candidate branch/version 升級；thin 是 control plane；PA strict execute 要 verify-grant；Plan 要 append-only CAS；CKRS 要 handoff；lanes 要 true worktree。
4. 47 REQ／50 DAG／76 AC；OpenSpec 47 requirements；AMBP 重建 bundle、lock digest。
5. 保留 v0.4 需求撤回、CEE 描述性、CKRS v0.5 baseline、P-1 freeze、三輪/effect、單一 Owner/Main、HOLD/license/release 邊界。
6. r6／CR-AES-020：完成 R2-P0..R2-P7 runtime 實作並本地測試；AES-PA-ASES/AES-CKRS 僅 candidate branch additive 接縫，baseline tag 與原始上游不動；R2-P7-PG 已 released；R2-P8 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime PLANNED）。

## 5. 責任與狀態權威

| 資料 | 唯一權威 |
|---|---|
| 需求／規格／驗收意圖 | AMBP／OpenSpec＋accepted AC |
| 當前 Native Goal/Plan 執行視圖 | Codex Native Goal/Plan/Plan mode |
| append-only plan revision | AES `plan_registry` |
| mission/activation/round/grant/lease/effect/acceptance | AES `RoundGuard` SQLite |
| PA per-task checkpoint | 從屬 receipt，key 含 grant_id/lease_id/attempt_id |
| CKRS run brief/JIT/evidence/manifest | CKRS run dir；AES 只讀 handoff |
| formal qualification/J5/release | 外部原權面；AES 不能自簽 |

## 6. vNext 契約與命令

契約（詳見 REQ-027..036）：`GoalBinding`、`TaskSpec`、`PlanRevision`、`NativeBindingReceipt`、`ActivationReceipt`、`DispatchTicket`、`HostEventEnvelope`、`HostEventVerificationReceipt`、`DelegationReceipt`、`ExecutionGrant`、`GrantVerificationReceipt`、`LaneLease`、`EffectAttempt`、`AcceptanceReceipt`、`ReviewerReceipt`、`CKRSResearchRequest/Handoff`、`AESIntegrationEvidenceManifest`。

- v0.5.0/r7 可用 CLI：`version`、`doctor`、`profile show`、`host-probe`、`plan validate`、`plan bind-goal/import-native/revise/activate/supersede/list/current`、`host bind-native`、`lanes validate`、`activation validate`、`orchestrate activate|next|record-event|grant|verify-grant|record-result|record-delegation|merge|verify-accept|stop`、`orchestrate effect-begin/effect-complete/effect-unknown/effect-reconcile/effect-status`、`round`、`strategy`、`effect`、`research request/collect`、`evidence-v2 verify-assure/verify-install/manifest-build/manifest-verify`、`bind-ckrs-v050`、`cee`、`manifest-build`、`verify-manifest`（全部 TEST_ENV_ONLY）。
- 候選接縫（candidate branch；baseline tag 不動）：PA `execute --aes-root --grant` strict gate、CKRS read-only `aes-handoff`。
- AES 是 grant/lease/effect/acceptance 唯一決策權威；PA strict execute 在啟動、每 task、每 effect 前取得新鮮 `GrantVerificationReceipt=ALLOW`；DENY/過期/撤銷/不可讀/錯 scope → exit 2、零 checkpoint/effect。
- 跨 store 崩潰：先持久化 AUTHORIZED intent；effect 後 commit 前崩潰 → `UNKNOWN` 封鎖，readback reconcile；只明確 `NOT_APPLIED` 才一次新 attempt。

## 7. 施工階段（R2-P0..R2-P7 已實作並本地測試；R2-P7-PG released／R2-P8 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime PLANNED））

- `R2-P0`：治理、baseline、candidate branch 規劃、文件更正。
- `R2-P1`：contracts/profile/migration/legacy route。
- `R2-P2`：Native Goal/Plan adapter、Plan registry/CAS。
- `R2-P3`：execution gate、grant/lease、PA 接線。
- `R2-P4`：native subagent/worktree/DelegationReceipt/AC08。
- `R2-P5`：bounded L3/effect/recovery/budget/no-progress。
- `R2-P6`：CKRS v0.5 research handoff。
- `R2-P7`：PA assure/deliver、fresh review、統一 manifest、完整 E2E。
- `R2-P7-PG`：Owner 明示 Promotion Gate；P7 不自動 promote。
- `R2-P8`：OIRP/AIKD/SBB/RCA/CEE/CI 各自 CR、可選、不阻塞核心。
- 實作狀態：R2-P0..R2-P7 已於 v0.5.0/r7 實作並本地測試（TEST_ENV_ONLY）；R2-P7-PG 已 released；R2-P8 為 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime 仍 PLANNED）。

## 8. 有界狀態與 CEE

- 三輪、early stop、resume/rename/replan 不重置、同根因最多 2 策略。
- `goal_key` 64-hex 防 alias；ACCEPTED 需 `AcceptanceReceipt`（vNext）／digest+evidence（現行）；缺拒。
- 穩定 effect_id、attempt_id 分離；APPLIED 冪等、UNKNOWN reconcile、NOT_APPLIED 一次重試。
- Host telemetry 缺值 `UNKNOWN`/null 不補 0；no-progress 停。
- CEE 只作描述性統計與 provenance gate；所有 evaluate 固定 `DESCRIPTIVE_ONLY`；不產生任何相對優勢主張。

## 9. 驗證與交付

- r6 pytest／vNext E2E（`evidence/vnext/e2e`）／doctor live／CKRS v0.5 binding／manifest／secret scan；v0.4 與 v0.5 歷史路徑不改寫。
- Fresh-context review：獨立 context 唯讀審查，0 P0/P1；maker 自審不算。
- `evidence/loop/LOOP-LOG-v0.5.0-r6.md` 工程 LOOP ≤5（本輪上限 3）；log 對齊版本、bundle digest、狀態分離與限制。
- 交付 self-check：bundle 自足、AC 狀態紀律、退役 claim 不出現、fixture 推論禁令、上游/P-1 baseline 未改。
- `TEST_ENV_ONLY`；formal release/HOLD/license 不變；本 AMBP 不宣稱 host attestation、正式 qualification 或 P7-PG/P8 完成。

## 10. 不宣稱與防降級

- 不宣稱正式 release、PRODUCT_QUALIFIED、DELIVERED、CLOSED、J5 通過、host authenticity 或 Native Plan E2E。
- 不把 AMBP 主用、bundle compile、文件測試或 local TEST_ENV_ONLY 當 host attestation／正式 qualification 完成。
- 不恢復退休相對優勢需求／claim；不改寫 v0.4 歷史證據。
- 不新增第四 plugin/runtime/scheduler/第二 canonical writer；不繞過 Owner Promotion Gate。

## AMBP r7 升級註記（2026.12.21-r7；主用＋可執行施工）

- Owner 2026-12-21 預授權（`AMBP/OWNER-AUTHORIZATION-2026-12-21-r7.md`、`CR-AES-022`）：AMBP 由 `2026.12.21-r7` 升級為 `2026.12.21-r7`，governance 為 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（主用＋可執行施工）；既有 `v0.5.0` package release／tag `v0.5.0` 不變。
- R2-P8 狀態：`AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`；OIRP／AIKD／完整 CEE（comparative-evaluation）／SBB（fde-sbb）／RCA Specialist（fde-rca）／strict-gate 加嚴等 runtime 尚未實作前仍 `PLANNED`，不得標 `PASS_TESTED`。
- 新需求 `REQ-AES-037..047`、新 DAG `T39–T50`、新驗收 `AC-AES-59..76`（DOC_CONTRACT_TESTED 與 PLANNED 分列）；sources 為 20 turns／47 REQ／50 DAG／76 AC；bundle 由 PA-ASES Blueprint Compiler 0.3.4 重建，lock/profile/plugin-dist runtime 同步。
- 保留邊界：`TEST_ENV_ONLY`、`host_authenticity_verified=false`、PA `PRODUCT_HOLD`／J5 pending、CKRS/AES license `PENDING`、CEE `DESCRIPTIVE_ONLY`、formal qualification 不變；撤回之相對優勢比較不再恢復；原始上游唯讀。
- 自檢與工具覆蓋見 `AMBP/r7/SELF-CHECK-REPORT.md`、`AMBP/r7/DRIFT-AND-COVERAGE-AUDIT.md`、`AMBP/r7/TOOLCHAIN-COVERAGE.tsv`、`AMBP/r7/BLUEPRINT-TRACEABILITY.tsv`、`AMBP/r7/DESTRUCTIVE-GAP-TESTS.json`、`evidence/r7/`。
