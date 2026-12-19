# Proposal: build-aes（AES v0.3.0 全域整合升級候選）

| 欄位 | 內容 |
|---|---|
| Change ID | `build-aes`（唯一 active change） |
| 日期 | 2026-12-20（Asia/Taipei；原提案 v0.1.0 2026-12-19） |
| Revision | `2026.12.20-r3` 現行（v0.1 r1／v0.2 r2 為歷史） |
| 狀態 | v0.3.0 全域整合升級候選；`TEST_ENV_ONLY`、非正式釋出（`formal_release=NOT_AUTHORIZED`） |
| 套件 | `src/aes/`、`aes-stack` `0.3.0`（`VERSION="0.3.0"`、`AMBP_REVISION="2026.12.20-r3"`） |
| Canonical writer | Main |

## Why

PA-ASES 與 CKRS 各有明確主權，但既有整合缺可執行薄接縫：Goal/Plan 與多 lane 上限只停留文件；CKRS 0.6.1 full gate 的 2–4 唯讀 lanes 與同時 active 上限需交集規則；round、strategy、effect 與 CEE 證據需在同一個可驗證契約下呈現，且不得變成第四個 plugin／runtime／第二 canonical writer（`藍圖 L139-168,206-232`；`研究報告 L90-117`）。

本 change 建立 **first usable AES 候選**：標準庫 Python 套件、薄 profile、JSON Schema、單一 SQLite 狀態、唯讀 bridges、CEE Study、AMBP bundle 與真實驗證證據。缺 native Plan 時誠實標 `portable_execplan_fallback`（LIMITED）；CKRS local-test gate 只標 `STRUCTURAL_ONLY_LOCAL_TEST`／`host_authenticity_verified=false`；`1+1>2` 與 native-plan E2E 維持 `NOT_PROVEN`。

## What Changes

1. **新增 Python 套件 `src/aes/`（Python 3.11+、runtime stdlib only）**：`__init__.py`、`__main__.py`、`cli.py`、`orchestration.py`、`round_guard.py`、`cee.py`、`ckrs_bridge.py`、`paases_bridge.py`、`evidence.py`。`pyproject.toml` 提供 `aes = aes.cli:main` 與 `dependencies=[]`。
2. **新增 CLI `python -m aes`**：`version`、`doctor [--root]`、`profile show [--root]`、`host-probe --tools-file|--tools-json [--out]`、`plan validate --plan FILE [--goal-card FILE] [--lenient]`、`round init|begin|finish|status`、`strategy record`、`effect begin|complete|unknown|reconcile|status`、`bind-ckrs`、`cee preregister|status|seal-holdout|open-holdout|record-trial|evaluate --study DIR ...`（`Study(study_dir)` lazy 初始化承載 `cee init` 語意）、`manifest-build`、`verify-manifest`。
3. **單一薄 profile `core/profiles/aes-joint.json`**（`AES_JOINT_PROFILE`）：`max_delivery_rounds=3`、`early_stop_on_acceptance=true`、`reset_rounds_on_resume=false`、`max_same_root_cause_strategies=2`、lanes `3/2/4`、multi-lane disjoint write scope + worktree isolation、`python_threads_never_count_as_lanes=true`、M2–M4 GoalCard 等 activation 規則、portable ExecPlan fallback、M0–M4、tokens `NOT_MEASURED_UNLESS_HOST_RECEIPT`、`unknown_effect_policy="BLOCK_RECONCILE"`、`claim_status` 保留 `NOT_PROVEN`／`NOT_AUTHORIZED`。
4. **新增 `core/contracts/aes-orchestration.schema.json`**：定義 `GoalCard`、`ExecPlan`、`LaneMatrix`、`HostCapabilityReceipt`、`ActivationReceipt`、`DelegationReceipt`、`CKRSBindingReceipt`、`OrchestrationState`、`CEEStudy`；另有 additive `task.v2.schema.json`。
5. **單一 SQLite 狀態庫**：`round_guard.py` 管理 `missions`、`rounds`、`strategies`、`effects` 四表；`effect_id` 穩定、`attempt_id` 逐次不同；同 mission／root cause 最多 2 個 distinct strategies；第 3 輪 FAILED → `EXHAUSTED`；UNKNOWN 需非空 evidence reconcile；`NOT_APPLIED` 最多一次 retry。
6. **Bridges 與 CEE**：`ckrs_bridge.py` 唯讀檢驗 CKRS `research-gate.json` ACTIVE／COMPLETED、`run_binding.files` 全部 SHA、`host-activation`（COMPLETED 另含 `host-completion`）hash；`paases_bridge.py` 唯讀驗證 `AMBP/bundle` 成員／digest；`cee.py` 提供 `Study` 預登記、holdout 單次、trial cap、G0→G1→G2 誠實評估。
7. **測試與證據**：`tests/` 八個 pytest 模組（無網路）覆蓋 profile/schema、plan validation/toposort/disjoint scope、host probe fallback、round guard、strategy cap、effect reconcile/retry、CEE、CKRS binding fixture gate、manifest verify、AMBP bundle validation 與隔離；`scripts/e2e_demo.py` 產生 `evidence/e2e/` 真 CLI receipts；工程 LOOP 最多 5 次，紀錄 `evidence/loop/LOOP-LOG.md`，fresh reviewer 報告在 `evidence/review/`，pytest raw 在 `evidence/tests/`。
8. **AMBP / OpenSpec / 治理**：`AMBP/sources.json`（Main 撰寫，含 REQ-AES-001..012、DAG T01..T12、acceptance AC-AES-01..18）經 PA-ASES compiler 編譯至 `AMBP/bundle`（`bundle.json`、`packs/*`、`dag.tsv`、`discovery.json`）；本 change 為唯一 active OpenSpec change；`CR-REGISTER.md` 登記 CR-AES-001..005。

## Capabilities（REQ-AES-001..012）

| Requirement | Capability |
|---|---|
| `REQ-AES-001` | Profile 與主權邊界：3 plugin + 單一 `aes-joint` profile + CLI；Main 單一 writer；CKRS 獨立；無第 4 runtime |
| `REQ-AES-002` | Host probe 與 portable ExecPlan fallback：必要 `goal/spawn/send/wait/close`；`plan` 可選；缺必要群組回 `BLOCKED_HOST_CAPABILITY` |
| `REQ-AES-003` | ExecPlan／DAG 驗證：唯一 task id、依賴存在、拒 cycle、拓樸排序、lane 指派、無依賴序的跨 lane scope 重疊拒 |
| `REQ-AES-004` | 單一 Goal/Plan 綁定與 CKRS 子 run 綁定：parent digests + gate ACTIVE/COMPLETED + run_binding/activation/completion hash |
| `REQ-AES-005` | 三輪有界 LOOP：max 3 delivery rounds、early stop、第 3 輪 FAILED→EXHAUSTED、resume/rename 不重置、UNKNOWN→BLOCKED_UNKNOWN、第 4 次拒絕 |
| `REQ-AES-006` | Effect identity/reconcile 與策略上限：穩定 `effect_id`、分離 `attempt_id`、APPLIED 冪等、UNKNOWN 阻塞、NOT_APPLIED 一次重試、第三策略拒 |
| `REQ-AES-007` | Lane cap 與隔離：CKRS full 2–4 read-only lanes、shared active ≤3（分波）、scope 互斥、canonical_writer=false、Python threads 不算 lanes |
| `REQ-AES-008` | 證據軸與誠實 receipt：四軸分離、結構 receipt `TEST_ENV_ONLY`／`STRUCTURAL_ONLY_LOCAL_TEST`、`host_authenticity_verified=false`、缺值保留不捏造 |
| `REQ-AES-009` | CEE 預登記與 gates：arms 至少 N/P/C/J、preregister／holdout 一次、trial cap、interaction `I=QJ-QP-QC+QN`、G0→G1→G2、未達條件不宣 `1+1>2` |
| `REQ-AES-010` | 讀取式組合：不改 PA-ASES/CKRS workspace；只以 CLI/檔案 receipts；AES runtime 不 import `pa_ases`／`ckrs` |
| `REQ-AES-011` | 交付、讀回與回滾：SHA-256 manifest 驗證、version/AMBP digest 一致、revert／前 tag／flag-off；不宣正式 release/J5 |
| `REQ-AES-012` | 安全與無人值守衛生：secret 不入 repo/log/argv、本機 helper 讀取憑證、背景安全、least privilege、push 前 secret scan、違規即 HOLD |

## Impact

### 影響範圍（僅 AES staging 候選）

- 新增／修改：`src/aes/**`、`core/profiles/aes-joint.json`、`core/contracts/*.schema.json`、`core/policies/*`、`tests/**`、`AMBP/**`、`evidence/**`、`scripts/**`、`README.md`、`AGENTS.md`、`.github/workflows/validate.yml`（candidate only）、`DELIVERY-MANIFEST.json`（由 Main 依實證建立）。
- **唯讀輸入、不得修改**：`PA-ASES_Workspace`、`CKRS_Workspace`、既有 trust-root、products、tags、release assets、`PRODUCT_HOLD`／J5（`研究報告 L26-35,216-225`；`lane-3 L571-624`）。
- 不新增第四個 plugin、不新增 scheduler／daemon／平行 canonical writer、不 merge 正式產品、不推送正式 release、不安裝或修改 PA-ASES／CKRS plugin。

### Governance

- **CR-AES-001**：AES profile / portable ExecPlan fallback / lane caps / parent-child binding；狀態 `ACCEPTED_BY_OWNER_TASK_2026-12-19`（僅 AES scope；「authorized by user task 2026-12-19」，不虛構簽章）。
- **CR-AES-002**：CKRS CI drift（`validate.yml` 0.6.0 vs `plugin.json` 0.6.1）＋JIT O8 lifecycle fix；`PROPOSED_TO_CKRS_OWNER`，未套用於原 CKRS_Workspace。
- **CR-AES-003**：PA-ASES AMBP integration；`PROPOSED_READ_ONLY`。
- **CR-AES-004**：CEE pre-registration；`READY_PROPOSED`。
- **CR-AES-005**：CI candidate workflow/lock；僅 AES repo candidate-only（實際 `.github/workflows/validate.yml` 為 candidate，不設 required check、不影響原 Repo）。

## Non-Goals

- 不宣告 `PRODUCT_QUALIFIED`、`DELIVERED`、`CLOSED`、J5 PASS 或正式 release。
- 不證明 `1+1>2`、native-plan E2E、效率優勢或治理稅下降；repo 內 CEE demo 只為 `synthetic`。
- 不修補或重寫 CKRS 原 v0.6.1 bytes、PA-ASES 原 AMBP，也不改其 frozen cases／oracle／trust-root。
- 不建立雙狀態權威、常駐 scheduler、遠端服務或網路呼叫；CLI 背景安全。

## Acceptance & Evidence

- Acceptance cases：`AMBP/acceptance/cases.tsv`（`AC-AES-01`..`AC-AES-18`，初始狀態 `PLANNED`，由 Main 依真實證據更新）。
- 驗證計畫與 pytest 節點矩陣：`AMBP/blueprint/04-implementation-verification.md`。
- 命令：`python -B -m pytest -q -p no:cacheprovider`；`python scripts\e2e_demo.py`；`python -m pa_ases compile --sources AMBP/sources.json --out AMBP/bundle`；`python -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .`。
- 最終狀態只在 Main 取得真 run receipts、fresh reviewer 報告與 manifest 驗證後更新；缺任一即 `PARTIAL`／`HOLD`。

## 保留之限制（不可移除）

1. CKRS gate 在 `--local-test-env-only` 下僅 `STRUCTURAL_ONLY_LOCAL_TEST`（receipt `acceptance_scope=LOCAL_TEST_ENV_ONLY_STRUCTURAL`）、`host_authenticity_verified=false`。
2. 本環境 host probe：goal/spawn/send/wait/close 可用、無 native plan → `portable_execplan_fallback`（LIMITED）；native-plan E2E `NOT_PROVEN`。
3. CKRS v0.6.1 full gate 要求 2–4 條唯讀 lanes，shared active cap 3 以 wave `[3,1]` 執行。
4. PA-ASES `PRODUCT_HOLD`／J5 pending；CKRS license `PENDING`；AES `0.1.0` 僅 `FIRST_USABLE_CANDIDATE`，`formal_release=NOT_AUTHORIZED`。

## v0.2.0 升級（Owner 任務 2026-12-19）

將 v0.1.0 first-usable candidate 升級為 v0.2.0 候選：activation 強制閘門＋單一 active Goal/Plan registry＋effect mission 隔離＋CEE/manifest/bundle/bridge/CLI/profile 契約硬化；以 CKRS 0.6.1 gate 研究、PA-ASES Blueprint Compiler 重編 AMBP r2、PA-ASES FDE Stack 方法實作與驗收。維持所有 NOT_PROVEN/HOLD 邊界。

## v0.3.0 全域整合升級（Owner 2026-12-20）

- **Why**：Owner 已裁決 CKRS v0.5.0 為唯一基線、0.6.1／0.6.2 僅失敗反例；現行 AES v0.2.0 的 CKRS 0.6.1 profile/bridge 對現行 v0.5.0 已實測 `CKRS_BINDING_INVALID`，不得直接部署。
- **What changes**：P-1 凍結／複製 `AES-PA-ASES`、`AES-CKRS`；AES v0.3.0 profile/doctor/v0.5 bridge；`goal_key` 反重置；ACCEPTED 證據綁定；`--ckrs-full` 真消費與 M1 justification；CEE provenance gate；AMBP sources r3 重編。
- **Outcome**：可測試、可推送的 AES v0.3.0 candidate；保留所有 0.6.x 歷史 bytes 為反例，不新增第四 plugin/runtime/scheduler，不改上游 repo/license/HOLD。
