# 03 Architecture & Contracts — AES v0.3.0 候選（歷史：v0.2.0 MAIN_PRIMARY、v0.1.0）

> 版本註記：v0.1.0／v0.2.0 段落為歷史；**現行 v0.3.0 以文末「v0.3.0 契約增量」、`sources.json` r3、`core/profiles/aes-joint.json`、`core/AES.lock.json` 為準**。


| 欄位 | 內容 |
|---|---|
| 日期 | 2026-12-19（Asia/Taipei） |
| Blueprint revision | `2026.12.20-r3`（v0.3.0；v0.2.0 r2／v0.1.0 r1 歷史） |
| 套件 | `aes` `0.3.0`（`__version__ = "0.3.0"`、`AMBP_REVISION = "2026.12.20-r3"`） |
| Profile | `aes-joint`（`core/profiles/aes-joint.json`；schema kind `AES_JOINT_PROFILE`） |
| 狀態 | v0.3.0 全域整合升級候選；**非正式 OSS 釋出**（`formal_release = NOT_AUTHORIZED`） |
| Canonical writer | Main（唯一 canonical writer／merge writer） |
| Runtime | Python 3.11+、**stdlib only**、測試無網路 |

> 本文件對齊 staging repo 的實際候選實作與契約。來源定位：`source/AES_PA-ASES × CKRS 全域整合升級藍圖.md`（`藍圖`）、`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md`（`研究報告`）、`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/lanes/lane-3-design.md`（`lane-3`）。本文只引用實際讀回的內容；`PLANNED` 表示尚未由 Main 以真實執行證據更新。

## 1. 架構裁決與不可變邊界

### 1.1 三個既有 Plugin + 一個薄 Profile + 薄 CLI，沒有第四個 Runtime

AES 是 PA-ASES × CKRS 的組合／路由契約，不是第四個 plugin、常駐 daemon、scheduler 或第三個 runtime（`藍圖 L139-168`；`lane-3 L35-55`）。實作由 `core/profiles/aes-joint.json`（資料檔）、`core/contracts/*.schema.json`（契約）與 `src/aes/`（薄 CLI／驗證器／狀態守衛）組成：

| 資產 | 角色 | 本 repo 的邊界 | 不擁有 |
|---|---|---|---|
| `pa-ases-blueprint-compiler` `0.3.4` | Blueprint / OIRP / CEE reference | 以外部唯讀 CLI 編譯 `AMBP/sources.json` → `AMBP/bundle`；`paases_bridge.py` 只讀驗證 bundle | 不簽正式 verdict、不自建 scheduler |
| `pa-ases-fde-stack` `0.1.0` | 工程施工／驗收／交付方法 | 以契約與 evidence 對應 execution / review / RCA / rollback 邊界 | 不改 Oracle、不自簽 J5 |
| `ckrs` `0.6.1` | 授權知識研究／證據／RCA provider | 以 `ckrs_bridge.py` 唯讀綁定 CKRS run artifacts；不 import CKRS | 不改 PA-ASES、不簽工程 verdict、不依賴 PA-ASES runtime |
| `aes-joint` profile | 單一薄 profile（資料檔） | `core/profiles/aes-joint.json`；路由、上限、activation 規則、claim 狀態 | 無狀態機副本、無第二 Goal/Plan、無第二 canonical writer |
| `src/aes/` | 薄編排 CLI／驗證器／state guard | `python -m aes` 與測試可呼叫模組；stdlib only | 不是新 plugin/runtime，不重作原生研究能力 |

### 1.2 主權、唯讀輸入與保留狀態

- **Main 是唯一 canonical writer**：canonical 文件、合約、狀態與合併由 Main 串行寫入；子代理在互斥 scope 工作（`藍圖 L233-261`；`研究報告 L26-35`）。
- **PA-ASES 與 CKRS 原 workspace 是唯讀輸入**：`C:\Projects\Agent_Workspace\PA-ASES_Workspace` 與 `C:\Projects\Agent_Workspace\CKRS_Workspace` 全程不得被 AES runtime 修改或 import；`src/aes` 不得有 `pa_ases`／`ckrs` import（`研究報告 L26-35,216-225`；`測試 test_runtime_has_no_pa_ases_or_ckrs_imports`）。
- **PA-ASES 不變**：`PRODUCT_HOLD`、J5 pending、既有 `0.1.0`／`core/2026.12.07-r1`、trust-root 與凍結分母不動（`藍圖 L464-485`）。
- **CKRS 不變**：version `0.6.1`、已發佈 bytes/tag/release 與 license `PENDING` 不動；`runtime_dependency_on_pa_ases=false` 不得破壞（`研究報告 L64-79,216-225`）。
- **AES 不宣告正式資格**：`v0.1.0` 是 `FIRST_USABLE_CANDIDATE`；`1+1>2` 與 native-plan E2E 均 `NOT_PROVEN`（`藍圖 L461-485`；`研究報告 L216-225`）。

## 2. Runtime Package 與 CLI 契約

套件位於 `src/aes/`，`pyproject.toml`：`name="aes-stack"`、`version="0.1.0"`、`requires-python=">=3.11"`、`dependencies=[]`、script `aes = "aes.cli:main"`。

| 模組 | 責任 | 主要資料 |
|---|---|---|
| `__init__.py` | 套件身分 | `__version__="0.1.0"`、`VERSION`、`AMBP_REVISION="2026.12.19-r1"`、`PROFILE_NAME="aes-joint"`、`PRODUCT_NAME="AES"` |
| `__main__.py` | `python -m aes` entry | 呼叫 `aes.cli:main` |
| `cli.py` | argparse 子命令、JSON stdout、`--out` 寫檔 | 全部 CLI 子命令；錯誤 JSON `{ok:false,error:{code,message}}` |
| `orchestration.py` | profile 載入、`canonical_json`／`canonical_digest`、`probe_host`、`validate_goal_card`、`validate_plan`、`validate_lanes` | `AES_JOINT_PROFILE`、`GoalCard`、`ExecPlan`、`LaneMatrix`、`HostCapabilityReceipt` |
| `round_guard.py` | 單一 SQLite DB；`RoundGuard`：missions／rounds／strategies／effects 交易 | `OrchestrationState`、round／strategy／effect records |
| `cee.py` | `Study`：preregister、holdout、trial、evaluate、status；atomic replace `<study>/cee-study.json` | `CEEStudy`、registration／trials／holdout |
| `ckrs_bridge.py` | 唯讀驗證 CKRS run-dir receipts 並輸出 binding receipt | `AES_CKRS_BINDING_RECEIPT`／`CKRSBindingReceipt` |
| `paases_bridge.py` | 唯讀驗證 `AMBP/bundle` 的 `bundle.json`、成員 SHA、digest、unexpected member | AMBP bundle verification result |
| `evidence.py` | `build_manifest`／`verify_manifest`：相對路徑、SHA-256、bytes、missing／unlisted／unsafe paths | `AES_DELIVERY_MANIFEST`／`DELIVERY-MANIFEST.json` |

### 2.1 CLI 子命令（實際介面）

入口：`python -m aes`（未安裝時 `$env:PYTHONPATH="src"`；安裝後可用 `aes`）。所有正常結果輸出 JSON；拒絕路徑輸出 `ok:false` 並回非零。

| 子命令 | 必要／可選參數 | 行為 |
|---|---|---|
| `version` | 無 | 輸出 product、version、`ambp_revision`、profile、Python 版本 |
| `profile show [--root PATH]` | `--root` 可選 | 載入並驗證 `core/profiles/aes-joint.json`，輸出 profile JSON |
| `doctor [--root PATH]` | `--root` 可選 | **唯讀**檢查 profile 與 `AMBP/bundle`（`paases_bridge.verify_bundle`）；輸出 checks 與 limitations；不修改 root |
| `host-probe --tools-file FILE` 或 `--tools-json JSON` | 兩者互斥必填；`[--out FILE]` | 由 caller 提供工具清單產生 `HostCapabilityReceipt`；`host_authenticity_verified=false` |
| `plan validate --plan FILE [--goal-card FILE] [--lenient] [--root PATH]` | `--plan` 必填 | 預設為 strict 驗證；`--lenient` 只放寬缺 lane／scope／expected，並在 warnings 記錄；驗證 DAG、toposort、write scope、GoalCard 對應 |
| `round init\|begin\|finish\|status` | `round` 操作共用 `--state`、`--mission`；`init` 需 `--binding`、`--deadline`、可選 `--max-rounds`（1–3，預設 3）；`begin` 需 `--binding`；`finish` 需 `--binding`、`--round`、`--candidate`、`--outcome ACCEPTED\|FAILED\|UNKNOWN` | 單一 SQLite 狀態機；init idempotent；三輪上限、early stop、UNKNOWN terminal；第 4 次 begin 拒絕 |
| `strategy record` | `--state`、`--mission`、`--root-cause`、`--strategy`、可選 `--round` | 同 mission／root cause 最多 2 個 distinct strategies；重複相同 strategy idempotent；第三個 `STRATEGY_CAP` |
| `effect begin\|complete\|unknown\|reconcile\|status` | `--state`、`--effect-id`；`begin` 需 `--mission`、`--attempt-id`；`complete` 可選 `--attempt-id`；`unknown` 需 `--attempt-id`、可選 `--reason`；`reconcile` 需 `--outcome APPLIED\|NOT_APPLIED`、`--evidence` | 穩定 caller 提供的 `effect_id` 與逐次 `attempt_id`；`IN_FLIGHT`／`APPLIED`／`UNKNOWN`／`NOT_APPLIED`；UNKNOWN 阻擋至 reconcile；NOT_APPLIED 恰一次 retry |
| `bind-ckrs --run-dir DIR --mission-id ID --goal-digest SHA --plan-digest SHA [--out FILE]` | 全部必填（`--out` 可選） | 唯讀驗證 CKRS run-dir 的 `brief.json`、`goal-card.json`、`execplan.json`、`research-gate.json`、`host-activation.json`（COMPLETED 另需 `host-completion.json`）；輸出 `AES_CKRS_BINDING_RECEIPT` |
| `cee preregister\|status\|seal-holdout\|open-holdout\|record-trial\|evaluate --study DIR ...` | `preregister`／`record-trial` 需 `--record-file`；`seal-holdout` 需 `--path` | 由 `cee.Study(study_dir)` 初始化（lazy state `<study>/cee-study.json`）；對應 `init` 語意即建立／載入 study 狀態；所有 gate 與 holdout 規則見 §8 |
| `manifest-build --run-dir DIR --out FILE [--exclude PATH ...]` | `--run-dir`、`--out` 必填 | 掃描 run-dir 建立 `AES_DELIVERY_MANIFEST`（排除 manifest 自身、`__pycache__`、`.pytest_cache` 與指定 exclude） |
| `verify-manifest --manifest FILE --run-dir DIR` | 兩者必填 | 唯讀驗證 manifest：存在、bytes、SHA-256、unlisted、unsafe path |

共同規則：

1. CLI 接受 JSON 輸入檔以 UTF-8／UTF-8-SIG 讀取；輸出 JSON 使用 UTF-8。
2. CLI 例外（`AESError`、`GuardError`）輸出錯誤 JSON 並回 exit `2`；`doctor`／`verify-manifest` 等人員可讀檢查若 `ok:false` 回 exit `1`；argparse 錯誤回 `2`。
3. 所有正常路徑不等待 stdin、不彈 GUI、不連網；憑證不得進入 argv、log、receipt 或 repo。

## 3. Profile 契約：`core/profiles/aes-joint.json`

實際檔案值如下（`status:"ACTIVE"` 指本候選 repo 的 profile 已啟用；不代表正式產品 release；`claim_status.formal_release="NOT_AUTHORIZED"`）：

```json
{
  "schema_version": 1,
  "kind": "AES_JOINT_PROFILE",
  "profile": "aes-joint",
  "status": "ACTIVE",
  "product_version": "0.1.0",
  "ambp_revision": "2026.12.19-r1",
  "runtime": "native-codex",
  "canonical_task_source": "existing-openspec-working-change",
  "canonical_writer": "main",
  "plugin_bindings": {
    "pa-ases-blueprint-compiler": "0.3.4",
    "pa-ases-fde-stack": "0.1.0",
    "ckrs": "0.6.1"
  },
  "max_delivery_rounds": 3,
  "early_stop_on_acceptance": true,
  "reset_rounds_on_resume": false,
  "max_same_root_cause_strategies": 2,
  "lanes": {
    "shared_max_active_children": 3,
    "ckrs_full_min_readonly_lanes": 2,
    "ckrs_full_max_readonly_lanes": 4,
    "require_disjoint_write_scope": true,
    "require_worktree_isolation_for_multi_lane": true,
    "python_threads_never_count_as_lanes": true,
    "allowed_roles": ["researcher", "implementer", "reviewer", "verifier_readonly"]
  },
  "activation": {
    "require_goal_card_for_modes": ["M2", "M3", "M4"],
    "require_execplan_for_modes": ["M1", "M2", "M3", "M4"],
    "require_host_receipt_for_modes": ["M2", "M3", "M4"],
    "require_ckrs_gate_when_ckrs_full": true,
    "allow_portable_execplan_fallback": true,
    "portable_fallback_blocks_mode": ["M3_strict_native_claim"],
    "missing_subagent_or_isolation": "BLOCKED_HOST_CAPABILITY",
    "missing_native_plan": "PORTABLE_EXECPLAN_FALLBACK_LIMITED"
  },
  "budget": {
    "tasks_max": 12,
    "wall_seconds_max": 3600,
    "tokens": "NOT_MEASURED_UNLESS_HOST_RECEIPT",
    "missing_telemetry_value": null,
    "ckrs_hard_caps_scope": "CLI_CALL_COUNTERS_ONLY"
  },
  "release_separate": true,
  "allow_unapproved_effects": false,
  "unknown_effect_policy": "BLOCK_RECONCILE",
  "modes": {
    "M0": {"description": "native direct / atomic (no PA-ASES required)", "pa_ases_required": false, "ckrs_full_allowed": false},
    "M1": {"description": "thin single-lane posthoc", "pa_ases_required": true, "ckrs_full_allowed": false},
    "M2": {"description": "adaptive cross-core disjoint slices", "pa_ases_required": true, "ckrs_full_allowed": true},
    "M3": {"description": "assured strict high-risk / cross-file / full", "pa_ases_required": true, "ckrs_full_allowed": true},
    "M4": {"description": "isolated CEE evaluation", "pa_ases_required": false, "ckrs_full_allowed": true}
  },
  "claim_status": {
    "quality_superiority": "NOT_PROVEN",
    "synergy_1plus1_gt_2": "NOT_PROVEN",
    "native_plan_e2e": "LIMITED_PORTABLE_FALLBACK_ON_HOST_WITHOUT_NATIVE_PLAN",
    "formal_release": "NOT_AUTHORIZED"
  }
}
```

### 3.1 Mode 與 Activation 規則

| Mode | 適用 | 必備條件 | 禁止宣稱 |
|---|---|---|---|
| `M0` | 原子、低風險、native direct | 不需 PA-ASES activation；不需 CKRS | 不稱 PA-ASES／CKRS 已啟用 |
| `M1` | 單 lane thin post-hoc | PA-ASES required、ExecPlan；CKRS full 不允許 | 不稱真並行／multi-agent |
| `M2` | adaptive cross-core、可切分 slices | 需 GoalCard、ExecPlan、host receipt（可 portable fallback）；CKRS full 需 gate | 缺保護證據不稱 qualification |
| `M3` | assured strict、高風險／跨檔案 | M2 全部；strict；缺 native plan 只能 portable fallback 並標 LIMITED；缺 isolation 不得稱真並行 | 不稱 native-plan E2E／AC08 已證 |
| `M4` | CEE 隔離評測 | 隔離 harness、預註冊、blind judge、holdout sealed | 不作產品 qualification，不用平均分抵 G0 |

共用上限：`shared_max_active_children=3`；CKRS full 宣告 `2–4` 條唯讀 lanes，但同時 active 子代理不得超過 3；第 4 條以分波（wave）等待前批關閉後啟動。`python_threads_never_count_as_lanes=true`；多 lane 必須 disjoint write scope 與 worktree isolation（`lane-3 L239-252`；`藍圖 L206-232`）。

## 4. JSON Schema 契約：`core/contracts/aes-orchestration.schema.json`

Schema 為 JSON Schema draft 2020-12，含輔助定義 `sha256`、`nonEmpty`、`stringList`、`PlanTask`、`Lane`，以及九個核心契約（`lane-3 L278-570`；`研究報告 L139-150`）：

| Definition | Required 核心欄位 | 備註 |
|---|---|---|
| `GoalCard` | `goal_id`、`mission_id`、`objective`、`constraints`、`verification`、`stop_conditions`、`acceptance_ref`、`scope_ref`、`source` | 可選 `authority_ref`、`canonical_digest`；`source` ∈ `HOST_NATIVE_GOAL`／`PORTABLE_GOAL`；`validate_goal_card` 計算 `canonical_digest` |
| `ExecPlan` | `plan_id`、`plan_version`、`goal_id`、`status`、`change_reason`、`tasks` | `plan_version >= 1`；`status` ∈ `DRAFT`／`ACTIVE`／`SUPERSEDED`；可選 `base_digest` |
| `PlanTask` | `id`、`depends_on`、`lane`、`write_scope`、`expected` | 可選 `rollback`、`acceptance_ref` |
| `LaneMatrix` | `matrix_id`、`lanes`（1–4） | 每項為 `Lane` |
| `Lane` | `lane_id`、`role`、`write_scope`、`read_only`、`canonical_writer` | `role` ∈ `researcher`／`implementer`／`reviewer`／`verifier_readonly`；可選 `worktree`、`base_commit`、`agent_id`、`budget`；`canonical_writer` 在驗證器必須為 false |
| `HostCapabilityReceipt` | `schema_version`、`kind`、`ok`、`status`、`requirements`、`plan_available`、`plan_mode`、`host_authenticity_verified` | 實作輸出另含 `tools`、`goal_available`、`spawn/send/wait/close_available`、`required_tool_groups`、`missing`、`portable_plan_fallback`、`strict_native_plan_claim`、`limitations`；`kind="AES_HOST_CAPABILITY_RECEIPT"`；`status` ∈ `AVAILABLE`／`BLOCKED_HOST_CAPABILITY`；`host_authenticity_verified` 固定 false |
| `ActivationReceipt` | `schema_version`、`kind`、`activation_id`、`mission_id`、`goal_digest`、`plan_digest`、`profile`、`mode`、`created_at` | `kind="AES_ACTIVATION_RECEIPT"`；`profile="aes-joint"`；`mode` ∈ `M0`..`M4`；可選 `host_capability_digest`、`ckrs_binding_digest` |
| `DelegationReceipt` | `schema_version`、`kind`、`delegation_id`、`lane_id`、`agent_id`、`read_only`、`canonical_writer`、`status`、`started_at`、`ended_at` | `kind="AES_DELEGATION_RECEIPT"`；`read_only` const true、`canonical_writer` const false；`status` ∈ `completed`／`failed`／`cancelled`；可選 `parent_agent_id`、`output_digest`、`worktree`、`merged_commit` |
| `CKRSBindingReceipt` | `schema_version`、`kind`、`ok`、`mission_id`、`parent`、`child_ckrs_run`、`checks`、`host_authenticity_verified`、`acceptance_scope` | `kind="AES_CKRS_BINDING_RECEIPT"`；`ok` const true；`parent` 需 `goal_digest`、`plan_digest`；`host_authenticity_verified` 固定 false；`acceptance_scope="LOCAL_TEST_ENV_ONLY_STRUCTURAL"`（結構分類術語：`STRUCTURAL_ONLY_LOCAL_TEST`） |
| `OrchestrationState` | `mission_id`、`binding`、`deadline`、`max_rounds`、`rounds_used`、`state` | `max_rounds` 1–3；`rounds_used` 0–3；`state` ∈ `READY`／`IN_FLIGHT`／`ACCEPTED`／`EXHAUSTED`／`BLOCKED_UNKNOWN`／`BLOCKED` |
| `CEEStudy` | `registration`、`trials`、`holdout` | 對應 `<study>/cee-study.json` 的 prereg／holdout／trials 狀態 |

另有 additive `core/contracts/task.v2.schema.json`：不覆寫既有 PA-ASES task schema，補 `IN_FLIGHT` 狀態與 `goal_id`、`plan_id`、`plan_revision`、`lane_id`、`effect_id`、`attempt_id`、`host_receipt_ref` 等 optional 欄位（`lane-3 L571-607`）。

### 4.1 Canonical Digest

`orchestration.canonical_json(obj)` 使用 `json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))`；`canonical_digest(obj)` 為其 UTF-8 bytes 的 SHA-256 小寫 hex。`GoalCard` 的 `canonical_digest` 排除自身後計算；CEE registration digest 使用同類 canonical bytes；AMBP bundle 另有 `bundle_digest`（排除自身）與 `content_digest`（排除 `bundle_digest`、`content_digest`、`created_at`）；檔案 manifest 使用檔案原始 bytes 的 SHA-256。

## 5. 單一狀態權威與生命週期（`round_guard.py`）

### 5.1 單一 SQLite 狀態庫

Rounds、strategies、effects 只存在同一個 SQLite state DB（CLI `--state` 指定；`RoundGuard` 建立 parent 目錄），所有 mutation 使用 `BEGIN IMMEDIATE` 交易。它是單機持久化計數／身分 primitive，**不是**安全或授權邊界；正式 receiver fencing／受信時鐘仍待外部（`藍圖 L262-356`；`lane-3 L135-203`）。

實際四表：

| Table | 實際欄位 | 約束／用途 |
|---|---|---|
| `missions` | `mission_id` PK、`binding`、`deadline`、`max_rounds`、`rounds_used`、`state`、`candidate`、`updated_at` | `init` idempotent；已存在 mission 的 binding／deadline／max_rounds 不同 → `MISSION_BINDING_CHANGED`；deadline 必須為未來 epoch 秒；max_rounds 1–3 |
| `rounds` | `mission_id`、`round_no`、`state`、`started_at`、`finished_at`、`candidate`、`outcome` | PK `(mission_id, round_no)`；記錄每輪 reservation 與結果 |
| `strategies` | `mission_id`、`root_cause`、`strategy`、`round_no`、`recorded_at` | PK `(mission_id, root_cause, strategy)`；策略名額以此表與交易計數 |
| `effects` | `effect_id` PK、`mission_id`、`attempt_id`、`state`、`retry_count`、`evidence`、`reason`、`updated_at` | 狀態 `IN_FLIGHT`／`APPLIED`／`UNKNOWN`／`NOT_APPLIED`；`retry_count` 上限 1 |

### 5.2 Delivery Round 狀態機

```
READY --begin--> IN_FLIGHT(round=n, n<=max_rounds<=3)
IN_FLIGHT --finish(ACCEPTED)--> ACCEPTED（terminal；early stop）
IN_FLIGHT --finish(FAILED)--> READY（n<max_rounds）或 EXHAUSTED（n>=max_rounds，terminal）
IN_FLIGHT --finish(UNKNOWN)--> BLOCKED_UNKNOWN（terminal-blocking；無自動重開）
```

- Profile `max_delivery_rounds=3`、`early_stop_on_acceptance=true`、`reset_rounds_on_resume=false`；round 1／2 `ACCEPTED` 立即停止，不跑滿三輪。
- 第 4 次 `begin` 在 `EXHAUSTED`／`ACCEPTED`／`BLOCKED_UNKNOWN` 等 terminal 回 `TERMINAL_STATE`；若狀態為 `READY` 但已達 max 則回 `ROUNDS_EXHAUSTED`。不得 reset、decrement、force-clear；rename／resume／re-init／新 session 都不清除。
- `resume` 時重送相同 mission 的 `round init`（相同 binding/deadline/max_rounds）只讀回既有狀態，`rounds_used` 不變；deadline 已過 → `SCOPE_EXPIRED`。
- 同一 mission 已有 `IN_FLIGHT` 時再 `begin` → `IN_FLIGHT`；`finish` 需符合目前 round，否則 `STALE_ROUND`；candidate 非空、outcome 合法，否則 `INVALID_CANDIDATE`／`INVALID_OUTCOME`。

### 5.3 Strategy Cap

- `max_same_root_cause_strategies=2`：同一 mission／`root_cause` 最多 2 個 distinct strategies；重複相同 strategy 為 idempotent、不增計數；第三個 distinct strategy 以 `STRATEGY_CAP` 非零拒絕。
- 不同 root cause 或 mission 不共享該名額；策略上限是 runtime 策略治理，不是 CEE 實驗 arms 上限。

### 5.4 Effect Identity、Unknown Reconcile 與單次 Retry

契約要求：`effect_id` 必須代表穩定邏輯效果（由 mission、logical operation、target、semantic input 等穩定欄位導出，**不得**含 round、plan_revision、lane 或 attempt）；`attempt_id` 代表單次嘗試。AES v0.1.0 的 CLI 由 caller 傳入穩定的 `--effect-id` 與逐次不同的 `--attempt-id`；DB 只以 `effect_id` 為 PK、另存 `attempt_id`，不保存 plan／lane／round（`藍圖 L262-356`；`lane-3 L204-217`）。

狀態與拒絕碼：

1. `effect begin`：新 effect → `IN_FLIGHT`、`retry_count=0`。若已 `APPLIED` → 冪等回傳 `reused:true`，不新增 attempt；若 `IN_FLIGHT` → `EFFECT_IN_FLIGHT`；若 `UNKNOWN` → `UNKNOWN_BLOCKS_RECONCILE`；若 `NOT_APPLIED` 且 `retry_count<1` → 新 `IN_FLIGHT`、`retry_count+=1`、`retried:true`；`retry_count>=1` → `RETRY_EXHAUSTED`。
2. `effect complete`：只從 `IN_FLIGHT` → `APPLIED`（terminal）；指定 `attempt_id` 不符 → `STALE_ATTEMPT`；已 `APPLIED` 再次 complete 為冪等重用。
3. `effect unknown`：需符合目前 `attempt_id` 且為 `IN_FLIGHT` → `UNKNOWN`；不得在非 `IN_FLIGHT` 標 UNKNOWN。
4. `effect reconcile`：只允許 `UNKNOWN`，否則 `NOT_RECONCILABLE`；`--evidence` 必須非空，空白／缺值 → `EVIDENCE_REQUIRED`；outcome `APPLIED` → terminal，outcome `NOT_APPLIED` → 解鎖至多一次 retry。無證據不得重送。
5. `effect status`：唯讀回傳 effect row。

## 6. Plan 驗證、拓樸排序與 Lane 上限

### 6.1 `plan validate`

`validate_plan()`／`plan validate` 實際規則：

1. 驗證 `plan_id`、`goal_id`、`change_reason` 非空，`plan_version` 為 >=1 整數，`status` ∈ `DRAFT`／`ACTIVE`／`SUPERSEDED`，`tasks` 非空；`goal-card` 有提供時驗證 GoalCard 且 `goal_id` 一致（不符 `GOAL_PLAN_MISMATCH`）。
2. 每 task 驗證 `id`、`lane`、`write_scope`、`expected`（預設 strict；`--lenient` 允許缺 lane 預設 `main`、空 scope、缺 expected 並記 warnings）；重複 `id` → `PLAN_DUPLICATE_TASK`；缺 lane → `PLAN_LANE_MISSING`；缺 scope → `PLAN_SCOPE_MISSING`。
3. 未知 dependency → `PLAN_UNKNOWN_DEP`；self-dependency／cycle → `PLAN_CYCLE`；合法 DAG 以 Kahn 演算法、同層依輸入順序作 deterministic tie-break，回傳 `topological_order`、`independent_slices`、`leaf_slices`、`lane_count`、`warnings`。
4. `write_scope` 會正規化大小寫與 `\`→`/`；不同 lane、彼此無 dependency 順序（不可由任一 task 到達另一方）且 scope 重疊 → `WRITE_SCOPE_OVERLAP`。有 dependency 先後關係或同 lane 的共享契約重疊允許由 Main 序列化；`*`／根路徑與任何 scope 重疊。
5. `validate_lanes()`（LaneMatrix）：CKRS full 需 2–4 條、一般 1–4 條；`lane_id` 唯讀唯一（`LANES_DUPLICATE`）；role 限 `researcher`／`implementer`／`reviewer`／`verifier_readonly`（`LANES_ROLE`）；`canonical_writer=true` → `LANES_CANONICAL_WRITER`；write_scope 空 → `LANES_SCOPE`；lane scope 重疊 → `LANE_SCOPE_OVERLAP`；超過上限 → `LANE_COUNT`。以 `shared_max_active_children=3` 計算 waves（如 4 lane → `[3,1]`）。Python threads 不被視為 lane；worktree／AC08 原生並行證據另行由 Main／PA-ASES 產生，不得以 CKRS receipt 冒充（`lane-3 L239-252`）。

### 6.2 Host Probe

- `host-probe` 接受工具名稱陣列或 `{tools:[...]}`（可用字串或 `{name:...}` 物件）；必要 tool groups 為 `goal`、`spawn`、`send`、`wait`、`close`；`plan` 為 optional。
- 本機 2026-12-19 觀測：`goal/spawn/send/wait/close` 可用、無 native plan；實際輸出（`evidence/e2e/host-probe.json`）為 `ok=true`、`status="AVAILABLE"`、`plan_available=false`、`plan_mode="portable_execplan_fallback"`、`portable_plan_fallback="PORTABLE_EXECPLAN_FALLBACK_REQUIRED"`、`strict_native_plan_claim="BLOCKED_LIMITED_PORTABLE_FALLBACK"`、`missing=[]`、`host_authenticity_verified=false`。
- 缺任一必要 group → `ok=false`、`status="BLOCKED_HOST_CAPABILITY"`，`missing` 列出缺項。
- Probe 是 caller 提供工具清單的結構分類，不是 host attestation；`plan_available=false` 時 portable fallback 只可標 `LIMITED`，不得宣稱 native Plan E2E（`研究報告 L56-79`；`lane-3 L263-277`）。

## 7. Bridges 與 AMBP Bundle

### 7.1 CKRS Bridge（`ckrs_bridge.py`／`bind-ckrs`）

- 唯讀讀取 `--run-dir`，必要檔：`brief.json`、`goal-card.json`、`execplan.json`、`research-gate.json`、`host-activation.json`；gate 為 `COMPLETED` 時另需 `host-completion.json`。缺檔／JSON 無效／digest 非 64 hex → `CKRS_BINDING_INVALID`。
- 驗證：
  1. gate `kind="ResearchGate"`、`status` ∈ `ACTIVE`／`COMPLETED`、`run_binding.files` 非空；
  2. `brief.json`、`goal-card.json`、`execplan.json` 及 `run_binding.files` 所有檔案的 SHA-256 與 gate 記錄一致；檔名不得含路徑分隔或 `..`；
  3. `host-activation.json` `kind="HostActivation"`、`phase="activation"`、`structural_ok=true`、`receipt_sha256` 等於 gate `activation_receipt_sha256`；
  4. `COMPLETED` 時 `host-completion.json` `kind="HostCompletion"`、`phase="completion"`、`structural_ok=true`、`receipt_sha256` 等於 gate `completion_receipt_sha256`；
  5. `--goal-digest`／`--plan-digest` 只驗格式（64 hex）並作為 caller 宣告之 parent mission Goal/Plan identifier 寫入 receipt；receipt 明文限制：此綁定不證明語意對齊或 host authenticity。
- 輸出 receipt：`kind="AES_CKRS_BINDING_RECEIPT"`、`parent{goal_digest,plan_digest}`、`child_ckrs_run{run_ref,brief_sha256,goal_card_sha256,execplan_sha256,brief_sha_matches_card,execplan_sha_matches_card,gate_status,completion_present}`、`checks{gate_active_or_completed,run_binding_verified,activation_receipt_bound,completion_receipt_bound}`、`host_authenticity_verified=false`、`acceptance_scope="LOCAL_TEST_ENV_ONLY_STRUCTURAL"`、`limitations[]`。
- 結構性 PASS 的術語為 `STRUCTURAL_ONLY_LOCAL_TEST`／`TEST_ENV_ONLY`；不得寫成 `QUALIFIED` 或正式 CKRS / PA-ASES gate；不 import CKRS、不寫 CKRS workspace、不連網。

### 7.2 PA-ASES Bridge 與 AMBP Bundle

- `AMBP/sources.json` 由 Main 撰寫：mission `AES`、revision `2026.12.19-r1`、REQ-AES-001..012、T01–T12 DAG、acceptance_cases `AC-AES-01..18`。
- 編譯命令（既有 PA-ASES compiler 為外部唯讀工具；輸出只寫本 AES repo）：
  `python -m pa_ases compile --sources AMBP/sources.json --out AMBP/bundle`
  （可重建包裝：`PA_ASES_WORKTREE=<readonly-pa-ases-checkout> scripts/build_ambp.sh`）。
- Bundle 實際內容：`AMBP/bundle/bundle.json`、`AMBP/bundle/packs/01-intent-outcomes.md`..`04-implementation-verification.md`、`AMBP/bundle/dag.tsv`、`AMBP/bundle/discovery.json`。
- `paases_bridge.verify_bundle(bundle_dir)` 唯讀驗證：
  - `bundle.json` 必填 `schema_version`（=1）、`mission_id`、`revision`、`base_ref`、`target_ref`、`acceptance_ref`、`scope_ref`、`scope_state`（OPEN/HOLD）、`files`（至少 5 項）、`bundle_digest`；
  - 每個成員路徑不得 absolute／含 `\\`／`..`，檔案存在且 SHA-256 相符；
  - bundle 目錄不得有未申報檔案（`BUNDLE_UNEXPECTED_MEMBER`）；
  - 重算 `bundle_digest`（排除自身）與 optional `content_digest`（排除 `bundle_digest`、`content_digest`、`created_at`）；錯誤碼 `BUNDLE_INVALID`／`BUNDLE_MEMBER_MISSING`／`BUNDLE_DIGEST_MISMATCH`。
- 不 import `pa_ases`；compiler 不可用時回報 `NOT_AVAILABLE`／HOLD，不得手造 bundle。

## 8. CEE Study（`cee.py`）

`Study(study_dir)` 以單一原子替換 JSON `<study_dir>/cee-study.json` 保存 `prereg`、`holdout`、`trials`。CLI 操作為 `preregister`、`status`、`seal-holdout`、`open-holdout`、`record-trial`、`evaluate`；`init` 的語意由 `Study(study_dir)` lazy 初始化承載，尚無獨立 `cee init` 子命令。

- **Preregister（一次）**：必填 `name`、`arms`（至少含 `N`、`P`、`C`、`J`，無重複）、`threshold_delta>0`、`noninferiority_epsilon>=0`、`0<alpha<=0.05`、`0.9<=confidence<1`、`trial_cap>0` 整數、`method="paired"`、`seed` 整數、`decision_rule`、`stopping_rule`、`benchmark`、`dataset_digest`（64 hex）；可選 `cost_ratio_target>=0`（預設 1.0）。`registered_at` 與 `digest` 由系統寫入；重複 preregister 拒絕；無法事後覆寫。
- **Holdout**：`seal-holdout` 只能一次，記錄路徑、SHA-256、bytes、`opened=0`；`open-holdout` 只能在 seal 後且只能一次（`opened` 0→1；重複拒絕）；未 seal 不能 open。
- **Record trial**：需已 preregister、未達 `trial_cap`；`pair_id` 非空、`arm` 為已登記 arm、`metrics.quality` 有限數值；`critical_errors`、`fake_pass`、`cost`、`tokens`、`wall_seconds` 若有值必須有限數值；`evidence_valid` 若有值必須 bool；同一 `(pair_id, arm)` 重複拒絕；紀錄附 `registration_digest`。
- **Evaluate**：僅完整 `N/P/C/J` 配對納入統計，少於 3 個完整配對不得 `PASS`（不足回 `INCONCLUSIVE`）；不完整配對記 warnings。G0：所有 trial 具 `critical_errors==0`、`fake_pass==0`、`evidence_valid is True`（缺值不當 0/true），否則 `FAIL_G0`；G1：完整配對 mean `J-N >= threshold_delta`、`J>P`、`J>C`，且 paired bootstrap interaction `I=Q_J-Q_P-Q_C+Q_N` 的 CI 下界 >0（2000 resamples、seed 固定）；G2 僅在 G1 後評估：所有完整配對 trial 需有有限 `cost`（缺則 `COST_UNKNOWN`），mean cost `J <= mean cost N * cost_ratio_target` 且品質非劣；否則 `COST_FAIL`／`INCONCLUSIVE`／`QUALITY_NOT_PROVEN`。只有全 gates 通過才 `verdict="PASS"`、`claim_scope="1+1>2"`，其餘 `claim_scope="NOT_PROVEN"`。
- 合成 demo（`evidence/e2e/cee-synthetic-demo.json`）只證明 CLI/harness 可跑，**不是**真實 effectiveness 證據，不得宣稱 `1+1>2`（`藍圖 L401-408`；`lane-3 L670-728`）。

## 9. Evidence、Doctor、Manifest 與 LOOP

### 9.1 路徑契約

| 路徑 | 內容 |
|---|---|
| `evidence/e2e/` | 真 CLI E2E receipts（`host-probe.json`、`plan-validate.json`、`round-effect-demo.json`、`ckrs-binding-receipt.json`、`cee-synthetic-demo.json`、`ambp-bundle-verify.json`、`e2e-summary.json`） |
| `evidence/external/` | 外部唯讀輸入副本（host tools inventory、CKRS 0.6.1 run copy） |
| `evidence/tests/` | pytest raw output（Main 執行後落地） |
| `evidence/loop/LOOP-LOG.md` | 最多 5 次 full-stack iterations 的七階段紀錄 |
| `evidence/review/` | fresh-context reviewer 子代理報告 |
| `DELIVERY-MANIFEST.json` | 最終候選交付 manifest（相對 POSIX 路徑、SHA-256、bytes） |

### 9.2 Manifest 與 Doctor

- `manifest-build --run-dir DIR --out FILE` 建立 `kind="AES_DELIVERY_MANIFEST"`、`schema_version=1`、`created_at`、`file_count`、`total_bytes`、`files[{path,sha256,bytes}]`；排除 `delivery-manifest.json`、`DELIVERY-MANIFEST.json`、`__pycache__`、`.pytest_cache` 與指定 excludes。
- `verify-manifest --manifest FILE --run-dir DIR` 驗證：manifest 存在且 JSON 有效、kind 正確；相對路徑無 `\\`、absolute、`..`、`:`；檔案存在、bytes 與 SHA-256 相符；列出 missing／unlisted／hash_mismatch／bytes_mismatch／unsafe_paths／errors；任一非空即 `ok=false` 並回非零。
- `doctor` 唯讀驗證 profile 與 `AMBP/bundle`，輸出 `checks.profile`、`checks.ambp_bundle`、`checks.version` 與 limitation 文字；不寫入 root，不假造正式 qualification。

### 9.3 工程 LOOP 上限

工程 full-stack LOOP 最多 **5 iterations**；每次於 `evidence/loop/LOOP-LOG.md` 記錄七階段：Execution → Review/Test → Research → RCA → Repair → Regression → Acceptance。`evidence/review/` 放 fresh reviewer 子代理（新 context）報告，`evidence/e2e/` 放真實 run receipts；第 5 次仍未 acceptance 即 HOLD／PARTIAL，不得開第 6 次。此 5 次上限與產品 runtime 的 3 delivery rounds 分層治理，不得互相重置。

## 10. 不變量與限制（Fail-Closed）

1. **不造假**：缺 receipt、缺 capability、缺 telemetry、缺 evidence、tamper、skip、neutral、stale digest 一律不得標為 PASS／APPLIED／QUALIFIED／DELIVERED；UNKNOWN 先 reconcile。
2. **唯讀輸入**：PA-ASES／CKRS 原 workspace 不得修改或 import；AES runtime stdlib only；`aes` 不新增第 4 plugin／scheduler／第二 canonical writer。
3. **保留狀態**：PA-ASES `PRODUCT_HOLD`／J5 pending；CKRS license `PENDING`、v0.6.1 既定 release 身分不變；AES `v0.1.0` 只為 `FIRST_USABLE_CANDIDATE`，無正式 release claim。
4. **未證**：`1+1>2`、品質／成本優勢、native-plan E2E 均 `NOT_PROVEN`；本機 host probe 無 native plan → `portable_execplan_fallback`（LIMITED）；CKRS `--local-test-env-only` 為 `STRUCTURAL_ONLY_LOCAL_TEST`、`host_authenticity_verified=false`（`研究報告 L56-79,216-225`）。
5. **限額**：delivery rounds ≤3、同 root cause strategies ≤2、shared active children ≤3、CKRS full lanes 2–4（waves）、工程 LOOP ≤5、effect retry after NOT_APPLIED ≤1。
6. **無未核准效果**：`allow_unapproved_effects=false`；`unknown_effect_policy="BLOCK_RECONCILE"`；`release_separate=true`。

## 11. 來源定位摘要

- 架構與責任邊界：`source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L139-168`；`lanes/lane-3-design.md L35-55`。
- Native-first、三輪、event matrix、lane caps、modes：`藍圖 L206-261`；`lane-3 L135-277`。
- 狀態、effect identity、schema：`藍圖 L262-356`；`lane-3 L204-237,278-570`。
- CEE 與 honest gates：`藍圖 L401-408`；`lane-3 L670-728`。
- 實作／驗證／rollback 與限制：`藍圖 L417-485`；`研究報告 L131-225`；`lane-3 L571-776`。

## v0.2.0 契約增量（2026.12.19-r2）

- **orchestration.py**：`_normalize_scope` 嚴格 POSIX 正規化（拒 `:`, 絕對, `..`）；`_tool_tokens` token 化 probe 匹配；`load_profile` 完整 profile contract；`validate_lanes` multi-lane worktree/base_commit 驗證（同 base_commit 多 worktree 允許）；`validate_activation` 新增 `lanes` 參數、plan ACTIVE 要求、full host receipt、CKRS binding 驗證、`lane_matrix_digest`；`ActivationReceipt` 新增 `ok`、`status=LOCAL_TEST_ENV_ONLY`、`lane_matrix_digest`。
- **round_guard.py**：新增 `activations` 表（`mission_id` PK、`activation_id`、`receipt_digest`、`mode`、`goal_digest`、`plan_digest`、`lane_matrix_digest`、`created_at`）；`register_activation`、`activation_status`、`_require_activation`；`begin(..., activation_receipt=None)`、`effect_begin` 消費 activation；所有 effect 操作 mission_id 必填；`status` 回傳 activations。
- **cee.py**：`_state_lock`（`cee-study.lock` O_CREAT|O_EXCL）、`_holdout_checked`（重雜湊＋size）；`record_trial` 要求 sealed、`evaluate` 要求 opened；`_load_state` 驗 prereg/trial digest；`confidence==1-alpha`；pair strip；非負成本；synthetic claim_scope。
- **evidence.py**：`_walk`（跳過 `.git`/`__pycache__`/`.pytest_cache`，不跟隨 symlink/reparse）、`_normalize_excludes`、manifest `excluded`/`issues`/`ok`、verify 驗證 schema_version/kind/file_count/total_bytes/duplicates/sha/bytes、精確排除 manifest 自身。
- **paases_bridge.py**：必要成員常數 `_REQUIRED_MEMBERS`（4 PACK + dag.tsv）、unique/role/sha/安全路徑/必要成員/未申報/ symlink 拒絕、content/bundle digest。
- **ckrs_bridge.py**：`_load` 必須 dict；`_safe_child` 拒 `/`、`\`、`:`、`..`、絕對/越界/symlink；receipt_ref/run_binding 全部 containment；拒 `host_authenticity_verified=true`。
- **cli.py**：`_JsonArgumentParser.error` 輸出 JSON exit 2；`activation validate`（可選 `--state` 登記、`--out` 寫 receipt）、`lanes validate`；`round begin --activation`；effect 全部 `--mission` required。
- **profile**：`product_version 0.2.0`、`ambp_revision 2026.12.19-r2`、`activation.require_lane_matrix_for_modes=["M1","M2","M3","M4"]`。

## v0.3.0 契約增量（AMBP 2026.12.20-r3）

- **profile**：`product_version 0.3.0`、`ambp_revision 2026.12.20-r3`、`plugin_bindings.ckrs=0.5.0`、`ckrs_plugin_tree_sha256=6fbabda…`、`activation.require_single_lane_reason=true`。
- **`ckrs_v050_bridge.py`**：純 stdlib 唯讀驗證；必要檔 `brief.json`、`jit-state.json`、`query-summary.json`、`report-audit.json`、`delivery-manifest.json`＋manifest 列出的 canonical report；舊 0.6.x 檔名存在即拒；輸出 `AES_CKRS_V050_BINDING_RECEIPT`。`ckrs_bridge.py` 保留作 legacy 0.6.1 歷史 reader，不供新 activation。
- **`cli.py`**：新增 `bind-ckrs-v050`；`activation validate --ckrs-full`；`round init --goal-key`；`round finish --acceptance-digest --evidence-ref`；`doctor --ckrs-root` 唯讀執行 CKRS version 並比較版本／tree。
- **`round_guard.py`**：新增 `goal_bindings(goal_key PK, mission_id UNIQUE)`；同一 goal_key 新 mission id → `GOAL_KEY_CONFLICT`；ACCEPTED 證據寫入 rounds 的 `acceptance_digest`、`evidence_ref`。
- **`cee.py`**：非 synthetic 需要 `_trial_provenance_ok`；`telemetry_verified`、`raw_ref`、`judge_provenance{judge_id,independent_of_maker,raw_ref}` 缺/錯型即 `EVIDENCE_UNVERIFIED`；只有真 PASS 且 provenance 成立才允許效果宣稱；synthetic 仍 `NOT_PROVEN`。
- **凍結快照**：`AES_Workspace/AES-PA-ASES`、`AES_Workspace/AES-CKRS` 為不變 baseline；整合代碼留 AES layer，不污染上游快照。
