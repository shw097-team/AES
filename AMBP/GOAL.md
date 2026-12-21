# AES v0.5.0 Goal（AMBP 2026.12.21-r7）

| 欄位 | 內容 |
|---|---|
| Mission | 依 r2 全域整合方案完成 AES AMBP 升級、自檢、修補，形成可直接施工的主用定案 |
| Product version | `0.5.0` |
| AMBP revision | `2026.12.21-r7` |
| 授權 | `AMBP/OWNER-AUTHORIZATION-2026-12-20-v05.md`／`v06`／`v07`、`CR-AES-019`／`020`／`021`；r7：`OWNER-AUTHORIZATION-2026-12-21-r7.md`、`CR-AES-022` |
| Governance / AMBP status | `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（r7 主用＋可執行施工；v0.5.0 package 仍 `MAIN_PRIMARY_RELEASED_V0_5_0`） |
| Runtime implementation status | `V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED` |
| Qualification scope | `TEST_ENV_ONLY`；`host_authenticity_verified=false` |
| Formal release | `RELEASED_MAIN_PRIMARY_V0_5_0`（release tag `v0.5.0`；Owner v07／CR-AES-021） |

## 1. 目標

1. 依 `research/aes-global-integration-2026.12.20-r2/research-report.md` 的原始意圖、設計原意、需求、痛點與目標，將 r2 的 thin execution control plane 施工方案**完整內嵌**為 AES AMBP v0.5.0/r7，並完成 R2-P0..R2-P7 runtime 實作與本地測試，不以外部報告作唯一規範。
2. 新增 REQ-AES-026..036，涵蓋：狀態分離與副本治理、vNext 契約與 SQLite migration、Native Goal/Plan adapter、append-only PlanRevision CAS、ExecutionGrant/LaneLease/PA execute gate、native subagent/worktree/DelegationReceipt、bounded L3/effect/recovery、CKRS v0.5 research handoff、PA assure/deliver/統一 manifest/fresh review、Promotion Gate/enforcement matrix、P8 與防降級。
3. 升級 `AMBP/sources.json`、四份 Blueprint、OpenSpec、acceptance、Owner 授權、CR register 與現行文件，版本一致為 `0.5.0`／`2026.12.21-r7`；以 PA-ASES Blueprint Compiler 重編 bundle 並同步 lock digest。
4. 保留 v0.4 可執行 runtime 與全部既有 regression：三輪 bounded loop、early stop、不重置、單一 active activation、`goal_key`、effect identity/UNKNOWN reconcile、CKRS v0.5 bridge、CEE 描述性 harness、manifest/bundle 硬化。
5. 撤回／更正舊誤讀：固定 fixture 不證明宿主沒有 Native Plan；`AES-PA-ASES`／`AES-CKRS` 是可依候選 branch/version 升級的副本，不是永久不可升級；AES 目標不是 passive validator。
6. 保留 v0.3/v0.4 歷史 commits/evidence；新增版本化 v0.5 pytest/E2E/LOOP/review/security/delivery 證據；fresh review 0 P0/P1；secret scan 0；manifest 0 mismatch；push readback／clean clone 一致。

## 2. 原始意圖與設計原意

單一 Owner 以自然語言目標、權限與預算驅動有界自主工程；Main 為唯一 canonical writer；Native Codex 執行原生 Goal/Plan/Plan mode/subagent/worktree/工具迴圈；AES 只做貼合式 thin execution control plane（責任綁定、狀態協調、grant/lease、machine gates、receipts、交付拼合）。不新增第四 plugin、runtime、常駐 scheduler、第三套 agent loop、第二 Goal/Plan 或第二 canonical writer。

能力具備不等於每次全開：strict profile 下 AES 管理任務須有 GoalCard＋PlanRevision＋Activation；可分離寫入 lane ≥2 必須真並行；只有單 slice 才可 `SINGLE_LANE_JUSTIFIED`。PA-ASES 與 CKRS 保持主權分離，不互簽正式資格。

## 3. 非目標

- 不新增第四 plugin、runtime、scheduler、daemon、第二 canonical writer 或第二可編輯 Goal/Plan。
- 不修改原始 `PA-ASES_Workspace`、`CKRS_Workspace`、`AES_Workspace/source`；`AES-PA-ASES`／`AES-CKRS` 保留 baseline tag/commit/tree/inventory，只在未來 candidate branch 升級。
- 不重作 Codex 原生 Goal/Plan/subagent/worktree 能力；不把 Python threads、順序腳本或 caller JSON 當真 native 並行／host attestation。
- 不宣稱 host attestation、無限制 Native Plan E2E 已通過、正式 qualification、release 或解除 HOLD/license；R2-P7-PG 已 released；R2-P8 為 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime 仍 PLANNED），不以文件冒充實作。
- 不恢復已撤回的相對優勢比較需求／claim；CEE 固定 `DESCRIPTIVE_ONLY`。
- 不捏造 telemetry、raw event、agent ID、worktree、簽章或測試 PASS。

## 4. 成功條件

1. **AMBP 完整且自足**：sources r7 為 20 turns／47 REQ／50 DAG／76 AC；四 PACK、OpenSpec、acceptance、CR、Owner v05／v06 與現行文件一致；r2 契約／phase／enforcement／DoR 全部可由 clean clone 讀到。
2. **狀態誠實**：AMBP=`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（r7）；runtime=`V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED`；R2-P0..R2-P7 已實作並本地測試；R2-P7-PG 已 released；R2-P8=`AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`（runtime PLANNED）；AC-37..47=`DOC_CONTRACT_TESTED`；AC-48..56 本地 `PASS_TESTED`（TEST_ENV_ONLY）；AC-57..58=`PLANNED`；不得有未實作卻 PASS_TESTED 的 runtime AC。
3. **版本與 bundle**：`aes version` 回 `0.5.0`／`2026.12.21-r7`；profile／pyproject／lock／sources／bundle／OpenSpec 一致；PA-ASES Blueprint Compiler compile 成功，bundle/content digest 與 members 驗證通過。
4. **舊功能不倒退**：既有 pytest 全綠（含 named skip）；E2E、doctor live、CKRS v0.5 binding、activation、round/effect、CEE provenance、manifest/bundle 負測全通過。
5. **新測試**：驗證版本、狀態分離、47 REQ／50 DAG／76 AC 追溯、bundle 自足、退役 claim 不出現、fixture 不推論宿主無 Native Plan、PLANNED vs TESTED 紀律、原始上游／P-1 baseline 未改。
6. **交付**：fresh review 0 P0/P1；secret scan 0；manifest verify 0 mismatch；push `shw097-team/AES` main、remote readback、clean clone 同 digest；`upgrade-2026.12.20-runtime-v05/REPORT.md` 完整。

## 5. 不變邊界

- `TEST_ENV_ONLY`；`host_authenticity_verified=false`；結構 receipt 固定 `LOCAL_TEST_ENV_ONLY_STRUCTURAL`／`TEST_ENV_ONLY_NOT_ATTESTATION`。
- CKRS `v0.5.0` 唯一基線；`v0.6.1`／`v0.6.2` 僅失敗反例。
- PA-ASES `PRODUCT_HOLD`／J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`。
- 工程全棧 LOOP ≤5；AES runtime L3 delivery rounds ≤3；兩者分層不混計。
- Open Owner Decisions（R2-P7-PG Promotion Gate、R2-P8 範圍、native direct hook、host-attested E2E 任務與預算）保持 OPEN，本授權不代決。

## 6. 停止條件

成功即停；達 terminal、HOLD、無新進展或工程 LOOP 達上限即停並提交報告。未完成項目（如 R2-P7-PG／R2-P8 或其他 residual）必須保留 `PLANNED`／OPEN，不得宣稱完成或假造證據。

## AMBP r7 升級註記（2026.12.21-r7；主用＋可執行施工）

- Owner 2026-12-21 預授權（`AMBP/OWNER-AUTHORIZATION-2026-12-21-r7.md`、`CR-AES-022`）：AMBP 由 `2026.12.21-r7` 升級為 `2026.12.21-r7`，governance 為 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（主用＋可執行施工）；既有 `v0.5.0` package release／tag `v0.5.0` 不變。
- R2-P8 狀態：`AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`；OIRP／AIKD／完整 CEE（comparative-evaluation）／SBB（fde-sbb）／RCA Specialist（fde-rca）／strict-gate 加嚴等 runtime 尚未實作前仍 `PLANNED`，不得標 `PASS_TESTED`。
- 新需求 `REQ-AES-037..047`、新 DAG `T39–T50`、新驗收 `AC-AES-59..76`（DOC_CONTRACT_TESTED 與 PLANNED 分列）；sources 為 20 turns／47 REQ／50 DAG／76 AC；bundle 由 PA-ASES Blueprint Compiler 0.3.4 重建，lock/profile/plugin-dist runtime 同步。
- 保留邊界：`TEST_ENV_ONLY`、`host_authenticity_verified=false`、PA `PRODUCT_HOLD`／J5 pending、CKRS/AES license `PENDING`、CEE `DESCRIPTIVE_ONLY`、formal qualification 不變；撤回之相對優勢比較不再恢復；原始上游唯讀。
- 自檢與工具覆蓋見 `AMBP/r7/SELF-CHECK-REPORT.md`、`AMBP/r7/DRIFT-AND-COVERAGE-AUDIT.md`、`AMBP/r7/TOOLCHAIN-COVERAGE.tsv`、`AMBP/r7/BLUEPRINT-TRACEABILITY.tsv`、`AMBP/r7/DESTRUCTIVE-GAP-TESTS.json`、`evidence/r7/`。
