# Change: build-aes（v0.5.0 / AMBP 2026.12.21-r7）

## Why

Owner 2026-12-20 指示依 r2 全域整合方案，對 AES 現行 AMBP 做完整升級、自檢與修補，並預授權將修補後新版 AMBP 直接升格為「主用＋可執行施工」定案。v0.4.0 的需求撤回、CKRS v0.5.0 唯一基線、P-1 快照與所有 HOLD/license/LIMITED 邊界保留；v0.5.0/r7 進一步完成 R2-P0..R2-P7 runtime 實作並本地測試（TEST_ENV_ONLY）；R2-P7-PG 與 R2-P8 仍另案／PLANNED，不宣稱 host attestation 或正式 qualification。

## What Changes

- 版本為 v0.5.0／r7；AMBP 治理狀態 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`，runtime 狀態 `V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED`；R2-P0..R2-P7 已實作並本地測試；R2-P7-PG 已 released；R2-P8 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime PLANNED）。
- 新增 REQ-AES-026..036（36 REQ）、DAG T28..T38（38 DAG）、AC-AES-37..47 文件契約 `DOC_CONTRACT_TESTED`、AC-AES-48..56 本地 `PASS_TESTED`（TEST_ENV_ONLY）與 AC-AES-57..58 `PLANNED`（58 AC），turn U13（17 turns）。
- 自足內嵌 r2 意圖／設計／R1–R14／vNext 契約／狀態權威／命令／enforcement matrix／R2-P0..R2-P8＋P7-PG／Open Owner Decisions／防降級驗收；外部研究只作 provenance。
- 修訂舊條文：fixture 不證明宿主無 Native Plan；AES-PA-ASES／AES-CKRS 副本可 candidate branch/version 升級但 baseline 不動；thin 必須是可執行 control plane 而非 passive validator；PA strict execute 需 verify-grant；plan 需 append-only revision/CAS；CKRS 需 handoff；lanes 需真 worktree/native 並行。
- 保留 CKRS v0.5.0 baseline、P-1 freeze/import、v0.5 bridge、goal_key、acceptance binding、activation gate、manifest/bundle 硬化、CEE `DESCRIPTIVE_ONLY` 與退役 claim key 拒絕。

## Impact

- Affected specs: `specs/aes/spec.md`（REQ-AES-001..047）
- Affected code: `src/aes/control_ledger.py`、`host_adapter.py`、`plan_registry.py`、`orchestrator.py`、`delegation.py`、`effects_v2.py`、`research_adapter.py`、`paases_evidence.py`、`cli.py`、`orchestration.py`、`__init__.py`；`core/profiles/aes-joint.json`、`core/contracts/aes-vnext.schema.json`、`scripts/e2e_demo.py`；候選 `AES-PA-ASES`／`AES-CKRS` candidate branches
- Affected contract/data: `AMBP/sources.json`、`AMBP/bundle/**`、`AMBP/acceptance/cases.tsv`、`core/AES.lock.json`
- Affected docs/evidence: README、AGENTS、AMBP blueprint、OpenSpec、governance、Owner v05／v06、v0.5.0/r7 vNext evidence（v0.3/v0.4/v0.5 歷史不改寫）
- No change to upstream `PA-ASES_Workspace`、`CKRS_Workspace`、`AES_Workspace/source`

## Out of Scope

- 不新增第四 plugin、runtime、scheduler 或第二 canonical writer；R2-P7-PG Promotion Gate 與 R2-P8 不在本輪必要實作範圍。
- 不重作原生 Goal／Plan／子代理能力；AES 只新增 R2-P2 本機 raw adapter／receipts，仍 TEST_ENV_ONLY。
- 不改原始 PA-ASES_Workspace／CKRS_Workspace／source、plugin identity、baseline tags、trust-root 或正式裁決；副本升級只在另開 candidate branch，baseline tags 不動。
- 不做正式 release、不解除 J5／PRODUCT_HOLD、不選定 license。
- 不重新引入 Owner 已撤回的相對優勢比較要求。

## Acceptance

- AC-AES-01..36 在 v0.5 baseline 重跑通過並保留 v0.4 歷史；AC-37..47 文件契約測試 `DOC_CONTRACT_TESTED`；AC-48..56 本地 PASS_TESTED（TEST_ENV_ONLY）；AC-57..58 `PLANNED` 不得 PASS_TESTED。
- r6 bundle digest 與 lock 一致；退役 claim key 被拒；CEE 固定 `DESCRIPTIVE_ONLY`。
- pytest 全綠、vNext E2E、fresh review 0 P0/P1、secret scan 0、manifest 0 mismatch、push readback 與 clean clone 一致；R2-P0..R2-P7 已實作並本地測試，P7-PG released／P8 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime PLANNED）。

## AMBP r7 升級（2026.12.21-r7，CR-AES-022）

- 依三藍圖與本 SESSION 研究，新增 REQ-AES-037..047、DAG T39–T50、AC-AES-59..76；AMBP 主用＋可執行施工（`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`）；R2-P8 `AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`（runtime 仍 PLANNED）。
- 保留 v0.5.0 package release/tag、既有 AC-01..58、v0.3/v0.4/v0.5/r6 歷史證據；不新增第四功能 plugin/runtime/scheduler；CEE DESCRIPTIVE_ONLY；PA HOLD/J5 pending、license PENDING 不變。
- 自檢：`AMBP/r7/`、`evidence/r7/`、`tests/test_ambp_r7_upgrade.py`。
