# Change: build-aes（v0.4.0 / AMBP 2026.12.20-r4）

## Why

Owner 2026-12-20 追加授權：撤回前版相對優勢比較需求與原意。AES 需把此變更落實到 profile、CEE、AMBP、acceptance、現行文件與交付證據，同時保留 CKRS v0.5.0 唯一基線、P-1 快照、單一 Owner／Main、LOOP 上限與所有 HOLD／license／LIMITED 邊界。

## What Changes

- 版本由 v0.3.0／r3 升至 v0.4.0／r4。
- Owner 撤回前版相對優勢比較需求與原意；不再列入需求、設計目標、驗收、profile claim 或現行限制。
- profile `claim_status` 只允許 `native_plan_e2e` 與 `formal_release`；退役 key 回 `PROFILE_INVALID`。
- CEE evaluate 固定 `claim_scope="DESCRIPTIVE_ONLY"`；移除退役結果欄位；保留 preregistration、holdout、trial cap、provenance 與描述性統計。
- AMBP r4：15 turns、25 REQ、27 DAG、36 AC；OpenSpec、四 PACK、acceptance、CR-AES-018、Owner 授權同步。
- 保留 CKRS v0.5.0 baseline、P-1 freeze/import、v0.5 bridge、goal_key、acceptance binding、activation gate、manifest/bundle 硬化。

## Impact

- Affected specs: `specs/aes/spec.md`（REQ-AES-001..025）
- Affected code: `src/aes/cee.py`、`src/aes/orchestration.py`、`core/profiles/aes-joint.json`、`src/aes/__init__.py`
- Affected contract/data: `AMBP/sources.json`、`AMBP/bundle/**`、`AMBP/acceptance/cases.tsv`、`core/AES.lock.json`
- Affected docs/evidence: README、AGENTS、AMBP blueprint、OpenSpec、governance、v0.4 evidence
- No change to upstream `PA-ASES_Workspace`、`CKRS_Workspace`、`AES_Workspace/source`

## Out of Scope

- 不新增第四 plugin、runtime、scheduler 或第二 canonical writer。
- 不重作原生 Goal／Plan／子代理能力。
- 不改 PA-ASES／CKRS 原 repo、plugin identity、tags、trust-root 或正式裁決。
- 不做正式 release、不解除 J5／PRODUCT_HOLD、不選定 license。
- 不重新引入 Owner 已撤回的相對優勢比較要求。

## Acceptance

- AC-AES-01..36 全數有對應測試／證據；r4 bundle digest 與 lock 一致。
- 退役 claim key 被 profile validation 拒絕；CEE 所有結果 `DESCRIPTIVE_ONLY`。
- pytest 全綠、E2E、fresh review 0 P0/P1、secret scan 0、manifest 0 mismatch、push readback 與 clean clone 一致。
