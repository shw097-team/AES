# AES Reuse-First / Minimal Self-Build Decisions（historical v0.5.0 record）

> **Historical record.** This document records the v0.5.0/r7 reuse decisions.
> Current release truth for AES 1.1.2 / AMBP r20 is in `README.md`,
> `AGENTS.md`, `core/AES.lock.json`, `core/profiles/aes-joint.json` and
> `AMBP/r20/`.

> 原則：最大化重用既有工具鏈、原生宿主能力、研究、證據與 runtime；只做必要的最小貼合式自建。任何新自建須先證明既有工具無法滿足且不能由薄 adapter／CLI 解決。
>
> **狀態邊界：** AMBP v0.5.0/r7 是主用可施工規範；v0.4 baseline 回歸保留，R2-P0..R2-P7 已於 v0.5.0/r7 實作並本地測試（TEST_ENV_ONLY），R2-P7-PG 已 released；R2-P8 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime PLANNED）。CKRS `v0.5.0` 是唯一基線，`v0.6.1`／`v0.6.2` 只作失敗反例。

| 需求 | 重用的既有資產（不重作） | 最小自建（只做貼合 glue） | 不採用（避免第二權威／自造輪子） |
|---|---|---|---|
| AMBP 四 PACK／bundle／dag／digest | **PA-ASES Blueprint Compiler 0.3.4** `python -m pa_ases compile`（離線唯讀） | 餵入 AES `sources.json`；`paases_bridge.py` 只讀重驗，不 import PA-ASES、不改其 repo | 不自寫第二 compiler／bundle 格式／digest 規則 |
| 研究／證據 gate | **CKRS v0.5.0** OutcomeContract/JIT/search/report-audit/evidence/manifest CLI | `ckrs_v050_bridge.py` 只讀 v0.5 run 做 hash-bound structural receipt；`ckrs_bridge.py` 僅 legacy 0.6.1 稽核；R2-P6 research handoff 已實作並本地測試 | 不在 AES 重作研究引擎／web fetcher／第二 gate；不回升 0.6.x |
| Native Goal/Plan／子代理／worktree | **Codex 原生** Goal／Plan／Plan mode／subagent／worktree／resume；Git worktree | 現行薄 GoalCard/ExecPlan/LaneMatrix validators；R2-P2 host_adapter（本機 raw parser/NativeBindingReceipt）、R2-P4 delegation/worktree receipt 已實作並本地測試 | 不建第二 scheduler／Goal tracker／agent runtime／第二 canonical writer；不以 Python thread／caller JSON 冒充原生能力 |
| 執行／驗收／RCA／交付 | PA-ASES `fde-execute`／`fde-assure`／`fde-deliver` 方法、CKRS `technical-investigation` | AES 保留狀態機／validators／bridges；R2-P3 ExecutionGrant/LaneLease/PA strict execute gate、R2-P7 PA assure-deliver 接線已實作並本地測試 | 不重造 PA-ASES executor/assure/deliver，不改原始 PA-ASES workspace |
| 三輪／兩策略／effect 狀態 | 標準庫 **SQLite**（交易、`BEGIN IMMEDIATE`、busy_timeout）；現行 RoundGuard | `round_guard.py`：missions/rounds/strategies/effects/goal_bindings/activations；R2-P1 vNext tables 已實作並本地測試 | 不引入 LangGraph/Temporal/Redis/daemon 或第二 state DB；本機鎖不冒充安全邊界 |
| 活 Plan／CAS | 標準庫 SQLite；現行靜態 ExecPlan validator | R2-P2 `plan_registry.py` append-only revision／CAS／invalidation 已實作並本地測試 | 不建第二可編輯 Goal/Plan；Native Plan 只是執行視圖 |
| CEE 描述性 harness | 既有 preregister/holdout/trial/provenance 概念；stdlib JSON/random/hashlib | `cee.py` 描述性 paired arms N/P/C/J evaluator；固定 `DESCRIPTIVE_ONLY` | 不建模型評分服務或相對優勢 claim／產品門檻；synthetic demo 不當研究證據 |
| Evidence／manifest／rollback | 既有相對 POSIX、SHA-256、bytes 概念；GitHub repo／Git | `evidence.py` manifest；R2-P7 `paases_evidence.py`／統一跨核 manifest 已實作並本地測試 | 不引入外部 attestation SaaS；不把 heuristic／結構 PASS 當正式認證 |
| CLI／JSON／測試 | 標準庫 argparse/sqlite3/hashlib/json/subprocess；pytest | `cli.py` JSON CLI；版本化測試與 evidence | 不引入第三方 runtime 依賴；runtime 0 第三方 |
| CI／repo／憑證 | GitHub `shw097-team/AES`；既有 workflow 經驗；本機憑證 helper | `.github/workflows/validate.yml` 僅 candidate、不設 required check；`scripts/secret_scan.py --out ...` | 不自建 runner/secret manager；token 不入 repo/argv/log；不宣 trust-root/J5 |

## 最小自建邊界（v0.4 baseline＋v0.5.0/r7 R2 runtime）

1. `src/aes/round_guard.py` — 單一 SQLite round/strategy/effect/goal_key/activation 狀態機。
2. `src/aes/orchestration.py` — profile、GoalCard、ExecPlan、LaneMatrix、scope、host probe、activation 薄 validator。
3. `src/aes/ckrs_v050_bridge.py`（現行）、`ckrs_bridge.py`（legacy only）、`paases_bridge.py` — 唯讀 receipt／bundle bridges。
4. `src/aes/cee.py` — 描述性 CEE harness。
5. `src/aes/evidence.py`、`cli.py` — manifest 與 JSON CLI。
6. `core/` profile/schema/policies、`AMBP/` 文件、`tests/`、`scripts/`。
7. `src/aes/control_ledger.py`、`host_adapter.py`、`plan_registry.py`、`orchestrator.py`、`delegation.py`、`effects_v2.py`、`research_adapter.py`、`paases_evidence.py` — v0.5.0/r7 R2 thin runtime（TEST_ENV_ONLY）。

其餘（研究 gate、藍圖編譯、原生 Goal/Plan/subagent、GitHub、pytest、SQLite/JSON/argparse、前版研究證據）重用既有資產或標準庫。

## R2 vNext 實作與重用邊界（v0.5.0/r7；TEST_ENV_ONLY）

- **R2-P2 Native adapter**：重用 Codex 原生 Goal/Plan/Plan mode；AES 只新增 raw source adapter、`NativeBindingReceipt`／plan registry CAS。固定 fixture 的 `plan_available=false` 只描述該 fixture，**不得推論宿主永久無 Native Plan**。
- **R2-P3 execution gate**：重用 PA-ASES execute；AES 只做唯一 grant/lease/verify-grant 決策權威。PA strict execute 每次 task/effect 前取新 ALLOW；否決／錯誤／不可讀 exit 2 零效果。
- **R2-P4 native parallelism**：重用原生 subagent/worktree/merge；AES 只驗 HostEvent raw + DelegationReceipt／lease／scope。Python threads、順序腳本、同 cwd、共享 scope 不算真並行。
- **R2-P6 CKRS handoff**：重用 CKRS v0.5 研究核心；AES 只讀 collect/handoff，不改 v0.5 core、不要求 CKRS runtime 依賴 PA-ASES。
- **R2-P7／P7-PG**：重用 PA assure/deliver/LKG；AES 補收據鏈／統一 manifest／fresh ReviewerReceipt；R2-P7 已實作並本地測試，Promotion Gate 需 Owner 明示（P7-PG 仍 OPEN_OWNER_DECISION／PLANNED），P7 不自動 promote。
- **R2-P8**：OIRP/AIKD/SBB/RCA/CEE/CI 各自 CR、可選、不阻塞核心；不新增第五 plugin／獨立 runtime／第二研究引擎／required check。

## 不可變邊界

- CKRS `v0.5.0` 唯一基線；`v0.6.1`／`v0.6.2` 只作失敗反例；`runtime_dependency_on_pa_ases=false`。
- PA-ASES `PRODUCT_HOLD`／J5 pending、291/226 分母與 trust-root 不由 AES 改；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`。
- 原始 `PA-ASES_Workspace`、`CKRS_Workspace`、`source` 唯讀；`AES-PA-ASES`／`AES-CKRS` 保留 baseline commit/tree/tag/inventory，只可另開 candidate branch/version 升級，不公開散布。
- `TEST_ENV_ONLY`、`host_authenticity_verified=false`；結構 receipt 非 host attestation；CEE 固定 `DESCRIPTIVE_ONLY`。
- 3 plugins＋1 active profile family＋1 CLI；不新增第四 plugin／runtime／scheduler／第二 canonical writer。
