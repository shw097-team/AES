# AES — Agentic Engineering Stack（v0.4.0）

**AES = PA-ASES × CKRS 的組合與路由契約**：三個既有 Plugin（PA-ASES Blueprint Compiler 0.3.4、PA-ASES FDE Stack 0.1.0、**CKRS 0.5.0**）＋ 一個薄 `aes-joint` profile（資料檔）＋ `aes` 編排 CLI。AES 不新增第四個 Plugin、不建 scheduler、不重作原生 Goal/Plan/多子代理研究能力。

> **狀態：** **v0.4.0 全域整合升級候選**（AMBP `2026.12.20-r4`）。Owner 2026-12-20 決策：**CKRS v0.5.0 為唯一整合基線；v0.6.1／v0.6.2 僅是失敗反例**。Owner 同日撤回前版相對優勢比較需求與原意；CEE 僅保留描述性比較，所有 evaluate 輸出固定 `claim_scope="DESCRIPTIVE_ONLY"`。本地證據為 `TEST_ENV_ONLY`；PA-ASES 維持 `PRODUCT_HOLD`／J5 pending，CKRS/AES license 仍 `PENDING`，正式 release 仍 `NOT_AUTHORIZED`。

## 這個 repo 是什麼

| 路徑 | 內容 |
|---|---|
| [`AMBP/`](AMBP/README.md) | **Agent-Ready Master Blueprint Package**：GOAL、四份 Blueprint、PA-ASES Blueprint Compiler 產生的 `bundle/`（`bundle.json`／`packs/`／`dag.tsv`／`discovery.json`）、OpenSpec `build-aes`、acceptance cases、CR register、Owner 授權記錄 |
| [`core/`](core/) | `profiles/aes-joint.json`（三輪、early stop、lane caps、M0–M4、claim 狀態）、`contracts/`（JSON Schemas）、`policies/`（authority／effects／qualification） |
| [`src/aes/`](src/aes/) | 可用 CLI 與模組：`orchestration`、`round_guard`、`cee`、`ckrs_v050_bridge`、`ckrs_bridge`（legacy only）、`paases_bridge`、`evidence`、`cli` |
| [`tests/`](tests/) | pytest 測試（無網路；契約與負測） |
| [`evidence/`](evidence/) | LOOP 日誌、真 CLI E2E 輸出、測試 raw、fresh review、交付證據 |
| [`scripts/`](scripts/) | `e2e_demo.py`、`secret_scan.py`、`build_ambp.sh` |
| [`docs/`](docs/) | 證據地圖、LOOP 報告、重用決策、前輪歷史研究 |

## 快速開始（Python 3.11+，runtime 僅標準庫）

```powershell
cd <repo-root>
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONPATH = "$PWD\src"
python -B -m aes version
python -B -m aes doctor
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B scripts\e2e_demo.py
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

可選安裝：`python -m pip install -e .` 後直接使用 `aes ...`。

### CLI 一覽（JSON 契約）

```text
python -m aes version
python -m aes doctor [--root PATH] [--ckrs-root PATH]
python -m aes profile show
python -m aes host-probe --tools-json '["goals__get_goal","multi_agent_v1__spawn_agent", ...]'
python -m aes plan validate --plan FILE [--goal-card FILE] [--lenient]
python -m aes round init|begin|finish|status ...
python -m aes strategy record ...
python -m aes effect begin|complete|unknown|reconcile|status ...
python -m aes bind-ckrs --run-dir DIR ...              # legacy evidence only
python -m aes bind-ckrs-v050 --run-dir DIR ...
python -m aes cee preregister|status|seal-holdout|open-holdout|record-trial|evaluate --study DIR ...
python -m aes manifest-build --run-dir DIR --out FILE
python -m aes verify-manifest --manifest FILE --run-dir DIR
```

## 一次典型 AES 啟用

1. **GoalCard**：`goal_id`、objective、constraints、verification、stop_conditions、source。
2. **ExecPlan**：append-only `plan_id/plan_version/goal_id/status/tasks`；以 `aes plan validate` 驗證拓樸、依賴與 write-scope 互斥。
3. **LaneMatrix**：CKRS full 宣告 2–4 條 read-only lanes；共享 active children ≤3，超出以分波 spawn；`canonical_writer=false`。
4. **host-probe**：caller 工具清單 → `HostCapabilityReceipt`；缺 native plan 時用 portable ExecPlan fallback 並標 `LIMITED`。
5. **RoundGuard**：`round init`（stable `goal_key`、binding、deadline）→ `begin` → `finish`；`ACCEPTED` 早停，第 3 輪 `FAILED` → `EXHAUSTED`，`UNKNOWN` → `BLOCKED_UNKNOWN`。
6. **Effect**：穩定 `effect_id` 與獨立 `attempt_id`；`APPLIED` 冪等；`UNKNOWN` 先 reconcile；`NOT_APPLIED` 僅一次重試。
7. **CKRS v0.5.0 研究（如需）**：`brief` → `jit-init/advance` → `search` → `report-audit` → `manifest-build`；以原生 read-only 子代理執行研究，再用 `aes bind-ckrs-v050` 驗證並產生 `AES_CKRS_V050_BINDING_RECEIPT`（`LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`）。
8. **CEE（描述性）**：`preregister` → `seal-holdout` → `record-trial` → `open-holdout` → `evaluate`；完整配對輸出描述性統計與 legacy 觀測欄位，`claim_scope` 固定 `DESCRIPTIVE_ONLY`。

## 設計紅線

- **PA-ASES / CKRS 原始 Workspace 只讀**：`src/aes` 不 import `pa_ases` 或 `ckrs`；隔離測試覆蓋。
- **不捏造證據**：host probe 與 CKRS v0.5 binding 是 caller-supplied／結構性 receipt；`TEST_ENV_ONLY` 不等於正式資格，`host_authenticity_verified=false`。
- **三輪 / 兩策略 / early stop**：`max_delivery_rounds=3`、`max_same_root_cause_strategies=2`；resume 不得重置。
- **CEE 僅描述性**：不再有相對優勢 claim；profile 不接受退役 claim key；CEE 輸出不作產品承諾。
- **無秘密**：憑證只由本機 helper 或環境使用，不入 repo、log、文件、receipt 或 argv。

## AMBP 與交付

- 入口：[AMBP/README.md](AMBP/README.md)、[AMBP/MASTER-BLUEPRINT.md](AMBP/MASTER-BLUEPRINT.md)、[AMBP/GOAL.md](AMBP/GOAL.md)
- 四 PACK：`AMBP/blueprint/01-intent-outcomes.md` … `04-implementation-verification.md`；編譯產物在 `AMBP/bundle/`
- 驗收：[AMBP/acceptance/cases.tsv](AMBP/acceptance/cases.tsv)、[docs/EVIDENCE-MAP.md](docs/EVIDENCE-MAP.md)
- 本輪 LOOP：[evidence/loop/LOOP-LOG-v0.4.0.md](evidence/loop/LOOP-LOG-v0.4.0.md)、[docs/LOOP-REPORT.md](docs/LOOP-REPORT.md)
- 交付 manifest：`DELIVERY-MANIFEST.json`

## 已知限制

- 本機沒有 native `Plan/update_plan` 工具：`plan_available=false`；AES 使用 portable ExecPlan 並標 `LIMITED`，不宣稱 native Plan E2E。
- CKRS v0.5.0 binding 是檔案／雜湊結構 receipt：`LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`；正式 host attestation 未取得。
- 遠端 CI 為 candidate workflow，不設 required check；狀態以真實 run 讀回為準。
- CEE 只有合成 demo（明標 synthetic）；無真實效果研究，且輸出僅描述性。
- AES v0.4.0 是私人候選，不是正式 OSS／formal release；LICENSE 待 Owner 選定（目前 all rights reserved）。
- PA-ASES `PRODUCT_HOLD`／J5 pending、CKRS/AES license `PENDING` 均未改變。

## v0.4.0 變更（2026.12.20-r4）

- 版本升至 `0.4.0`、AMBP `2026.12.20-r4`。
- 移除退休比較需求與原意；profile `claim_status` 僅保留 `native_plan_e2e`、`formal_release`，其他 claim key 回 `PROFILE_INVALID`。
- CEE 保留 preregistration／holdout／provenance 完整性，evaluate 固定 `claim_scope="DESCRIPTIVE_ONLY"`；移除退役結果欄位。
- AMBP r4：15 turns、25 REQ、27 DAG、36 acceptance cases；bundle 由 PA-ASES Blueprint Compiler 重編。
- 保留 v0.5.0 baseline、P-1 snapshot、單一 Owner／Main、LOOP 上限、HOLD／license／LIMITED 邊界。

## v0.3.0 歷史摘要

v0.3.0 建立 P-1 凍結快照、CKRS v0.5.0 rebaseline、v0.5 read-only bridge、live doctor、stable `goal_key`、acceptance evidence binding、`--ckrs-full` binding consumption 與 provenance gate；完整過程見 git 歷史與 `upgrade-2026.12.20-v03/`。
