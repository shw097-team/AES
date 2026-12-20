# Change: build-aes（v0.5.0 / AMBP 2026.12.20-r5）

## Why

Owner 2026-12-20 指示依 r2 全域整合方案，對 AES 現行 AMBP 做完整升級、自檢與修補，並預授權將修補後新版 AMBP 直接升格為「主用＋可執行施工」定案。v0.4.0 的需求撤回、CKRS v0.5.0 唯一基線、P-1 快照與所有 HOLD/license/LIMITED 邊界保留；本輪只升格 AMBP 治理基線，不宣稱 R2 runtime 已實作。

## What Changes

- 版本由 v0.4.0／r4 升至 v0.5.0／r5；AMBP 治理狀態 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`，runtime 狀態 `V040_RUNTIME_BASELINE_R2_TARGET_PLANNED`。
- 新增 REQ-AES-026..036（36 REQ）、DAG T28..T38（38 DAG）、AC-AES-37..47 文件契約 `DOC_CONTRACT_TESTED` 與 AC-AES-48..58 runtime `PLANNED`（58 AC），turn U12（16 turns）。
- 自足內嵌 r2 意圖／設計／R1–R14／vNext 契約／狀態權威／命令／enforcement matrix／R2-P0..R2-P8＋P7-PG／Open Owner Decisions／防降級驗收；外部研究只作 provenance。
- 修訂舊條文：fixture 不證明宿主無 Native Plan；AES-PA-ASES／AES-CKRS 副本可 candidate branch/version 升級但 baseline 不動；thin 必須是可執行 control plane 而非 passive validator；PA strict execute 需 verify-grant；plan 需 append-only revision/CAS；CKRS 需 handoff；lanes 需真 worktree/native 並行。
- 保留 CKRS v0.5.0 baseline、P-1 freeze/import、v0.5 bridge、goal_key、acceptance binding、activation gate、manifest/bundle 硬化、CEE `DESCRIPTIVE_ONLY` 與退役 claim key 拒絕。

## Impact

- Affected specs: `specs/aes/spec.md`（REQ-AES-001..036）
- Affected code: `src/aes/__init__.py`、`src/aes/orchestration.py`、`core/profiles/aes-joint.json`、`pyproject.toml`、`scripts/e2e_demo.py`
- Affected contract/data: `AMBP/sources.json`、`AMBP/bundle/**`、`AMBP/acceptance/cases.tsv`、`core/AES.lock.json`
- Affected docs/evidence: README、AGENTS、AMBP blueprint、OpenSpec、governance、Owner v05、v0.5 evidence（v0.3/v0.4 歷史不改寫）
- No change to upstream `PA-ASES_Workspace`、`CKRS_Workspace`、`AES_Workspace/source`

## Out of Scope

- 不新增第四 plugin、runtime、scheduler 或第二 canonical writer；R2-P0..P8 runtime 本輪未施工。
- 不重作原生 Goal／Plan／子代理能力；原生 adapter 為未來 R2-P2 契約。
- 不改原始 PA-ASES_Workspace／CKRS_Workspace／source、plugin identity、baseline tags、trust-root 或正式裁決；副本只可未來另開 candidate branch。
- 不做正式 release、不解除 J5／PRODUCT_HOLD、不選定 license。
- 不重新引入 Owner 已撤回的相對優勢比較要求。

## Acceptance

- AC-AES-01..36 在 v0.5 baseline 重跑通過並保留 v0.4 歷史；AC-37..47 文件契約測試 `DOC_CONTRACT_TESTED`；AC-48..58 runtime `PLANNED`，未實作不得 PASS_TESTED。
- r5 bundle digest 與 lock 一致；退役 claim key 被拒；CEE 固定 `DESCRIPTIVE_ONLY`。
- pytest 全綠、E2E、fresh review 0 P0/P1、secret scan 0、manifest 0 mismatch、push readback 與 clean clone 一致；R2-P0..P8 狀態仍 PLANNED。
