# AES — Agentic Engineering Stack（v0.5.0）

**AES = PA-ASES × CKRS 的 thin execution control plane 契約**：三個既有 Plugin（PA-ASES Blueprint Compiler 0.3.4、PA-ASES FDE Stack 0.1.0、**CKRS 0.5.0**）＋一個 active `aes-joint` profile family＋ `aes` CLI。AES 不新增第四個 Plugin、不建 scheduler、不重作原生 Goal/Plan/子代理研究能力。

> **狀態分離：** AMBP `2026.12.20-r5`／套件識別 `0.5.0` 已由 Owner 預授權為 **`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（主用可施工文件定案）**；現行可執行 runtime 仍為 v0.4 baseline 行為，R2-P0..R2-P8／P7-PG 全部 **`PLANNED`**，尚未實作、未完成 Native Plan E2E、未取得正式資格。`TEST_ENV_ONLY`；`host_authenticity_verified=false`；PA-ASES `PRODUCT_HOLD`／J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`。Owner 已撤回前版相對優勢比較需求與原意；CEE 僅描述性，`claim_scope` 固定 `DESCRIPTIVE_ONLY`。

## 這個 repo 是什麼

| 路徑 | 內容 |
|---|---|
| [`AMBP/`](AMBP/README.md) | **Agent-Ready Master Blueprint Package v0.5.0/r5**：GOAL、四份 Blueprint、Owner v05、OpenSpec `build-aes`（REQ-001..036）、`sources.json`、PA-ASES Blueprint Compiler bundle、58 acceptance、CR register、r2 完整施工契約與 R2-P0..P8 計畫 |
| [`core/`](core/) | 現行 `profiles/aes-joint.json`、`contracts/` schemas、`policies/`（authority／effects／qualification） |
| [`src/aes/`](src/aes/) | 現行可執行 v0.4 baseline 模組：`orchestration`、`round_guard`、`cee`、`ckrs_v050_bridge`、`ckrs_bridge`（legacy only）、`paases_bridge`、`evidence`、`cli`；R2 新模組為 PLANNED，不存在於本版 |
| [`tests/`](tests/) | pytest：v0.4 回歸＋r5 AMBP 文件契約／bundle／狀態／防降級測試 |
| [`evidence/`](evidence/) | v0.1–v0.4 歷史證據保留；v0.5 新證據在版本化路徑（`evidence/v05/e2e`、`evidence/tests/*v05*`、`evidence/loop/LOOP-LOG-v0.5.0.md` 等） |
| [`scripts/`](scripts/) | `e2e_demo.py`、`secret_scan.py`、`build_ambp.sh` |
| [`docs/`](docs/) | EVIDENCE-MAP、LOOP-REPORT、REUSE-DECISIONS、歷史研究 |

## 快速開始（Python 3.11+，runtime 僅標準庫；以下只列現行可用 CLI）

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

### 現行可用 CLI（JSON 契約）

```text
python -m aes version
python -m aes doctor [--root PATH] [--ckrs-root PATH]
python -m aes profile show
python -m aes host-probe --tools-json '["goals__get_goal","multi_agent_v1__spawn_agent", ...]'
python -m aes plan validate --plan FILE [--goal-card FILE] [--lenient]
python -m aes lanes validate --lanes FILE [--ckrs-full]
python -m aes activation validate ...
python -m aes round init|begin|finish|status ...
python -m aes strategy record ...
python -m aes effect begin|complete|unknown|reconcile|status ...
python -m aes bind-ckrs-v050 --run-dir DIR ...
python -m aes cee preregister|status|seal-holdout|open-holdout|record-trial|evaluate --study DIR ...
python -m aes manifest-build --run-dir DIR --out FILE
python -m aes verify-manifest --manifest FILE --run-dir DIR
```

### R2-PLANNED 命令（尚未存在，不可當現行 CLI）

`aes orchestrate activate|next|record-event|grant|verify-grant|record-result|merge|verify-accept|stop`；
`aes plan import-native|revise|activate|supersede`；`aes research request|collect`；
PA-ASES candidate `execute --aes-root --grant`；AES-CKRS candidate `aes-handoff`。

## 一次典型 AES 啟用（現行 v0.4 baseline；R2 目標見 AMBP）

1. **GoalCard**：`goal_id`、objective、constraints、verification、stop_conditions、source。
2. **ExecPlan（現行靜態）**：`plan_id/plan_version/goal_id/status/tasks`；`aes plan validate` 驗拓樸、依賴、write-scope。R2-P2 目標 append-only PlanRevision/CAS、Native adapter，為 PLANNED。
3. **LaneMatrix**：CKRS full 宣告 2–4 條 read-only lanes；共享 active children ≤3；`canonical_writer=false`；明確聲明工作樹，實際 worktree/merge 證據屬 R2-P4 PLANNED。
4. **host-probe**：只分類 caller/fixture 工具清單；缺 plan token 時目前路徑用 portable ExecPlan fallback 並標 `LIMITED`。**這不代表宿主永久沒有 Native Plan**；真 Native adapter 與 raw receipt 為 R2-P2 PLANNED。
5. **RoundGuard**：`round init`（stable `goal_key`、binding、deadline）→ `begin` → `finish`；`ACCEPTED` 早停，第 3 輪 `FAILED` → `EXHAUSTED`，`UNKNOWN` → `BLOCKED_UNKNOWN`。
6. **Effect**：穩定 `effect_id` 與獨立 `attempt_id`；`APPLIED` 冪等；`UNKNOWN` 先 reconcile；`NOT_APPLIED` 僅一次重試。
7. **CKRS v0.5.0 研究（如需）**：`brief` → `jit-init/advance` → `search` → `report-audit` → `manifest-build`；以原生 read-only 子代理執行研究，再用 `aes bind-ckrs-v050` 驗證並產生 `AES_CKRS_V050_BINDING_RECEIPT`（`LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`）。R2-P6 request/handoff 接合為 PLANNED。
8. **CEE（描述性）**：`preregister` → `seal-holdout` → `record-trial` → `open-holdout` → `evaluate`；完整配對輸出描述性統計與 legacy 觀測欄位，`claim_scope` 固定 `DESCRIPTIVE_ONLY`。

## 設計紅線

- **原始上游唯讀、副本可候選升級**：`PA-ASES_Workspace`／`CKRS_Workspace`／`source` 不改；`AES-PA-ASES`／`AES-CKRS` 保留 P-1 baseline commit/tree/tag，只可另開 candidate branch/version 升級；`src/aes` 不 import `pa_ases`／`ckrs`。
- **不捏造證據**：caller probe 與 CKRS v0.5 binding 是結構 receipt；`TEST_ENV_ONLY` 不等於正式資格；`host_authenticity_verified=false`；缺 telemetry 不當 0。
- **Status separation**：AMBP 主用／runtime PLANNED／qualification／release 分欄；不得把文件測試當 runtime 驗收。
- **三輪 / 兩策略 / early stop**：`max_delivery_rounds=3`、`max_same_root_cause_strategies=2`；resume 不重置。
- **唯一活計畫**：AMBP/OpenSpec 是需求權威；Native Plan 是視圖；AES plan_registry 是 append-only CAS 控制記錄（R2-P2 PLANNED）；PA/CKRS 只從屬 receipts。
- **Enforcement 誠實**：AES/PA CLI 管理路徑才是 machine-enforced；Main native tool calls cooperative；native direct 是 `UNENFORCED_NATIVE_DIRECT`，不計 strict pass。
- **CEE 僅描述性**：不再有相對優勢 claim；profile 不接受退役 claim key；CEE 輸出不作產品承諾。
- **無秘密**：憑證只由本機 helper 或環境使用，不入 repo、log、文件、receipt 或 argv。

## AMBP 與交付

- 入口：[AMBP/README.md](AMBP/README.md)、[AMBP/MASTER-BLUEPRINT.md](AMBP/MASTER-BLUEPRINT.md)、[AMBP/GOAL.md](AMBP/GOAL.md)
- 四 PACK：`AMBP/blueprint/01-intent-outcomes.md` … `04-implementation-verification.md`；編譯產物在 `AMBP/bundle/`
- 驗收：[AMBP/acceptance/cases.tsv](AMBP/acceptance/cases.tsv)（58 案：1–36 v0.5 重跑、37–47 DOC_CONTRACT_TESTED、48–58 runtime PLANNED）
- 本輪 LOOP：[evidence/loop/LOOP-LOG-v0.5.0.md](evidence/loop/LOOP-LOG-v0.5.0.md)、[docs/LOOP-REPORT.md](docs/LOOP-REPORT.md)
- 交付 manifest：`DELIVERY-MANIFEST.json`

## 已知限制

- **R2 runtime 尚未施工**：host adapter、plan_registry、orchestrator/grant/lease、delegation/worktree、research handoff、paases evidence、PA/CKRS candidate branch 接線全部 PLANNED；本 AMBP 只提供可施工規範、契約與階段閘門。
- Native Plan E2E `LIMITED_NATIVE_BINDING_NOT_IMPLEMENTED`：不是由舊 fixture 推論宿主無能力；真能力需 R2-P2 raw adapter 驗證。
- CKRS v0.5.0 binding 是檔案／雜湊結構 receipt：`LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`；正式 host attestation 未取得。
- 遠端 CI 為 candidate workflow，不設 required check；R2-P8 hash-pinned CI 為可選另案 CR。
- CEE 只有合成 demo（明標 synthetic）；無真實效果研究，且輸出僅描述性。
- AES v0.5.0 是 AMBP 主用可施工定案，不是正式 OSS／formal release、QUALIFIED 或 J5；LICENSE 仍 PENDING。
- PA-ASES `PRODUCT_HOLD`／J5 pending、CKRS/AES license `PENDING`、formal release `NOT_AUTHORIZED` 均未改變。

## v0.5.0 變更（2026.12.20-r5）

- AMBP 依 r2 完整升級：REQ-AES-026..036、DAG T28..T38、AC-AES-37..58；狀態分離與 Open Owner Decisions。
- 完整內嵌 thin control plane 的契約、責任權威、命令介面、enforcement matrix、R2-P0..P8／P7-PG、DoR 與防降級。
- 修正舊誤讀：fixture 不判宿主無 Native Plan；副本可 candidate branch/version 升級；thin ≠ passive validator；PA execute gate、Plan CAS、CKRS handoff、真實 worktree 納入規格。
- 版本／profile／lock 升至 `0.5.0`／`2026.12.20-r5`；claim `native_plan_e2e=LIMITED_NATIVE_BINDING_NOT_IMPLEMENTED`、`formal_release=NOT_AUTHORIZED`；保留退役 claim 拒絕與 CEE 描述性。
- 保留 v0.4 可執行功能與歷史證據；新增版本化 v0.5 測試／E2E／review／delivery 證據。

## v0.4.0 歷史摘要

v0.4.0 撤回前版相對優勢比較需求，CEE 固定 `DESCRIPTIVE_ONLY`、profile 退役 claim key 拒絕、AMBP r4。完整內容見 git 歷史與 `upgrade-2026.12.20-v04/`。
