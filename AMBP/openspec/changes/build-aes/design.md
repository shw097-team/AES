# Design: build-aes — Native-first Thin Joint Orchestration（AES v0.1.0）

| 欄位 | 內容 |
|---|---|
| Change | `build-aes`（唯一 active change） |
| 日期 | 2026-12-19（Asia/Taipei） |
| Revision | `2026.12.19-r1` |
| 狀態 | `FIRST_USABLE_CANDIDATE`；非正式釋出 |
| Canonical writer | Main |

## 1. Context 與設計邊界

本設計把 PA-ASES 的工程／驗收主權與 CKRS 的獨立知識研究主權以薄契約接合；不新增第四個 plugin、常駐 service、scheduler 或第三個 runtime（`source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L139-168`；`lanes/lane-3-design.md L35-55`）。

必須同時滿足：

- 單一 mission 的持久任務權威仍是既有 OpenSpec／AMBP 工作流；Native Codex 是執行面；無 native Plan 時允許 portable ExecPlan fallback，但必須明示且不得冒充 native Plan（`研究報告 L90-117`；`lane-3 L263-277`）。
- Delivery 最多 3 輪、成功即 early stop、resume／rename 不重置；每 root cause 最多 2 個 distinct strategies（`藍圖 L206-232`；`lane-3 L135-203`）。
- `effect_id` 跨 replan／resume 穩定，`attempt_id` 每次不同；UNKNOWN 先 reconcile；已知 NOT_APPLIED 最多一次 retry（`藍圖 L262-356`；`lane-3 L204-217`）。
- CKRS 0.6.1 full gate 需要 2–4 條唯讀 lanes，與 AES 同時 active cap 3 交集後以 wave 執行；local-test gate 僅 `STRUCTURAL_ONLY_LOCAL_TEST`／`TEST_ENV_ONLY`、`host_authenticity_verified=false`（`研究報告 L56-79`；`lane-3 L239-277`）。
- `1+1>2` 與 native-plan E2E 皆 `NOT_PROVEN`；PA-ASES 仍 `PRODUCT_HOLD`／J5 pending；CKRS license `PENDING`；AES v0.1.0 只為 first usable candidate（`研究報告 L216-225`；`藍圖 L461-485`）。

## 2. Goals / Non-Goals

### Goals

1. 提供可離線執行的 `src/aes/` 套件（Python 3.11+、stdlib only）與 `python -m aes` CLI。
2. 將 profile、九個 orchestration contracts、SQLite 狀態權威、CKRS binding、CEE Study 與 evidence manifest 落成可測契約。
3. 以 AMBP `sources.json`（REQ-AES-001..012、T01..T12、AC-AES-01..18）、OpenSpec 唯一 active change 與 `cases.tsv` 保持完整追溯。
4. 所有 PASS／FAIL 由真實命令與 digest 支撐；缺證即 `PLANNED`／`NOT_PROVEN`／`HOLD`。

### Non-Goals

- 不重寫 PA-ASES、不改 CKRS 原版本 bytes、不 merge 正式產品、不建 required check、不發佈正式 release。
- 不建立新 scheduler、daemon 或第二 canonical writer。
- 不宣稱正式 qualification、J5、1+1>2、speed/token 優勢或 native-plan E2E。

## 3. Architecture Decisions

### D1. 三個既有 Plugin + 一個薄 Profile + 薄 CLI

| 元件 | 決策 | 理由 |
|---|---|---|
| `pa-ases-blueprint-compiler 0.3.4` | 外部唯讀 CLI 編譯 `AMBP/sources.json` → `AMBP/bundle`；`paases_bridge.py` 唯讀驗證 bundle | 沿用既有 AMBP 能力，不重建編譯器（`藍圖 L139-168`） |
| `pa-ases-fde-stack 0.1.0` | 以 GoalCard／ExecPlan／LaneMatrix／activation 契約承接 execution／review／assure 邊界 | 保留單一 Writer 與正式驗收邊界（`lane-3 L35-55`） |
| `ckrs 0.6.1` | 透過 `ckrs_bridge.py` 唯讀讀取 CKRS run receipts；不 import CKRS | 維持 `runtime_dependency_on_pa_ases=false` |
| `aes-joint`（資料檔） | `core/profiles/aes-joint.json`，含 M0–M4、lane caps、fallback、claim status | 薄 profile 降低治理稅與漂移風險 |
| `src/aes/` | `python -m aes` 薄 CLI／驗證器／state guard | 不是新 plugin，不重作 native 研究能力 |

### D2. 單一 SQLite 狀態庫，不建第二 Ledger

`round_guard.py` 的 `RoundGuard` 以單一 SQLite DB 管理四表 `missions`、`rounds`、`strategies`、`effects`。所有 mutation 在 `BEGIN IMMEDIATE` transaction 內完成；state 路徑由 CLI `--state` 指定，不寫 PA-ASES／CKRS 原 workspace。此 DB 是持久化計數與身分 primitive，不是授權／安全邊界；caller 仍負責 scope、oracle、activation 與 budget 驗證（`藍圖 L262-356`；`lane-3 L135-203`）。

### D3. 三輪 Loop、Early Stop 與五輪工程 LOOP

- `READY --begin--> IN_FLIGHT(n)`，每次成功 `begin` 才遞增 `rounds_used`，上限 3（CLI max_rounds 1–3，profile `max_delivery_rounds=3`）。
- `finish(ACCEPTED)` 立即 terminal，不得再 begin；`finish(FAILED)` 在 n<max_rounds 回 `READY`，n=max_rounds 進 `EXHAUSTED`；`finish(UNKNOWN)` 進 `BLOCKED_UNKNOWN` 且不得自動重開。
- 不提供 reset／decrement／force-clear API；resume、rename、重開 session、replan、新 worktree 均不得清零；相同 mission 重送 `round init` 讀回既有狀態；第 4 次 begin 以 `TERMINAL_STATE`（或 `ROUNDS_EXHAUSTED`）非零拒絕。
- 工程 full-stack LOOP 另受最多 **5 次** iterations 限制（`evidence/loop/LOOP-LOG.md`），與 runtime 3 delivery rounds 分層治理，不得互相重置。

### D4. Strategy Cap

- 同 mission／同 `root_cause` 最多 2 個 distinct strategies；相同 strategy 冪等；第三個以 `STRATEGY_CAP` 拒絕。
- `strategies` 表以 `(mission_id, root_cause, strategy)` 為 PK；不同 root cause／mission 不共享名額。

### D5. Effect Identity 與 Unknown Reconcile

- 契約要求 `effect_id` 為穩定邏輯效果識別，由 mission、logical operation、target、semantic input 等穩定欄位導出，**不得**含 round、plan_revision、lane 或 attempt；`attempt_id` 為逐次嘗試識別。v0.1.0 由 caller 傳入穩定 `--effect-id` 與逐次 `--attempt-id`，DB 分開存兩者（`藍圖 L262-356`；`lane-3 L204-217`）。
- `effects.state`：`IN_FLIGHT` → `APPLIED`／`NOT_APPLIED`／`UNKNOWN`。`APPLIED` 為 terminal 且冪等重用、不再 attempt；`UNKNOWN` 阻擋新 begin（`UNKNOWN_BLOCKS_RECONCILE`）；reconcile 只接受 `UNKNOWN`（否則 `NOT_RECONCILABLE`）且需非空 evidence（否則 `EVIDENCE_REQUIRED`）。
- `NOT_APPLIED` 經 reconcile 後最多解鎖一次 retry；第二次 `NOT_APPLIED` 後再次 begin 以 `RETRY_EXHAUSTED` 拒絕；stale attempt 以 `STALE_ATTEMPT` 拒絕；不新增 round。

### D6. Plan Validation、Topological Order 與 Lane Isolation

`orchestration.py` 與 `plan validate`：

1. 驗證 ExecPlan 必要欄位（`plan_id`、`plan_version>=1`、`goal_id`、`status`、`change_reason`、`tasks`）；有 `--goal-card` 時驗證 GoalCard 並檢查 `goal_id` 一致（`GOAL_PLAN_MISMATCH`）。
2. 預設 strict 驗證（等同規格所述 `--strict`）；`--lenient` 可放寬缺 lane（預設 `main`）／空 scope／缺 expected 並記 warnings。
3. 拒絕重複 task id（`PLAN_DUPLICATE_TASK`）、未知依賴（`PLAN_UNKNOWN_DEP`）、self-dependency／cycle（`PLAN_CYCLE`）；以 Kahn 演算法與輸入序作 deterministic tie-break 產生 `topological_order`。
4. 正規化 `write_scope`；不同 lane、彼此無依賴可達關係且 scope 重疊 → `WRITE_SCOPE_OVERLAP`；有依賴先後關係或同 lane 的共享契約可由 Main 序列化。

### D7. Host Probe 與 Portable Fallback

- `host-probe` 從 `--tools-file` 或 `--tools-json` 推導 `HostCapabilityReceipt`；必要群組 `goal`、`spawn`、`send`、`wait`、`close`；`plan` 可選。
- 本機 2026-12-19：goal／spawn／send／wait／close 可用、無 native plan → `status=AVAILABLE`、`plan_available=false`、`plan_mode=portable_execplan_fallback`、`portable_plan_fallback=PORTABLE_EXECPLAN_FALLBACK_REQUIRED`、`strict_native_plan_claim=BLOCKED_LIMITED_PORTABLE_FALLBACK`、`host_authenticity_verified=false`（`研究報告 L56-79`）。
- 缺必要群組 → `ok=false`、`status=BLOCKED_HOST_CAPABILITY`、列 `missing`。Probe 是 caller 提供工具清單分類，不是 host attestation；不得宣稱 native Plan E2E。

### D8. CKRS Bridge 的結構性分類

- `bind-ckrs` 唯讀讀取 run-dir：`brief.json`、`goal-card.json`、`execplan.json`、`research-gate.json`、`host-activation.json`；`COMPLETED` 另需 `host-completion.json`。
- 驗證 gate kind/status ACTIVE 或 COMPLETED、`run_binding.files` 全部 SHA-256、`host-activation`／`host-completion` 的 kind/phase/structural_ok/receipt hash；任何不符、缺檔、路徑不安全或 digest 非 64 hex → `CKRS_BINDING_INVALID`。
- 產出 `AES_CKRS_BINDING_RECEIPT`：parent caller digests、child run hashes、`gate_status`、`checks`、`host_authenticity_verified=false`、`acceptance_scope="LOCAL_TEST_ENV_ONLY_STRUCTURAL"`（術語 `STRUCTURAL_ONLY_LOCAL_TEST`／`TEST_ENV_ONLY`）。Parent digest 僅 caller 宣告識別，不證明語意對齊或 host authenticity。
- 不 import CKRS、不連網、不寫 CKRS workspace（`lane-3 L263-277`；`研究報告 L56-79`）。

### D9. PA-ASES Bridge 與 AMBP Bundle

- `paases_bridge.verify_bundle` 唯讀驗證 `AMBP/bundle/bundle.json`、`packs/01-intent-outcomes.md`..`04-implementation-verification.md`、`dag.tsv`、`discovery.json`：
  - `bundle.json` 必要欄位與 `schema_version=1`、`scope_state` OPEN/HOLD、至少 5 個成員、相對安全路徑、成員 SHA-256、`bundle_digest`／optional `content_digest` 重算；
  - 成員缺失 `BUNDLE_MEMBER_MISSING`、digest/sha 不符 `BUNDLE_DIGEST_MISMATCH`、未申報檔案 `BUNDLE_UNEXPECTED_MEMBER`、schema/欄位錯 `BUNDLE_INVALID`。
- 編譯由外部既有工具執行：`python -m pa_ases compile --sources AMBP/sources.json --out AMBP/bundle`（或 `scripts/build_ambp.sh` 需 `PA_ASES_WORKTREE`）；不 import `pa_ases`，不改 PA-ASES repo。

### D10. CEE Study 與 Gates

- `cee.Study(study_dir)` 以單一 atomically replaced JSON `<study>/cee-study.json` 保存 state；CLI 子命令 `preregister`、`status`、`seal-holdout`、`open-holdout`、`record-trial`、`evaluate`（`Study` 建構子 lazy 初始化即 `cee init` 語意）。
- Preregister 只一次；必填 `name`、`arms`（含 N,P,C,J）、`threshold_delta`、`noninferiority_epsilon`、`alpha`、`confidence`、`trial_cap`、`method="paired"`、`seed`、`decision_rule`、`stopping_rule`、`benchmark`、`dataset_digest`（64 hex）；可選 `cost_ratio_target`。重複 preregister 拒絕；`digest` 固定。
- `seal-holdout`／`open-holdout` 各一次；open 前必須 seal。`record-trial` 綁 `registration_digest`，同 `(pair_id, arm)` 不得重複，不得超 `trial_cap`；`metrics.quality` 必填有限數值；G0 metrics（`critical_errors`、`fake_pass`、`evidence_valid`）與 cost 若有值必須合法型別／有限值。
- `evaluate` 只取完整 N/P/C/J 配對；完整配對 <3 不得 PASS；G0 缺值不當 0/true → `FAIL_G0`；G1 檢 mean J-N >= threshold_delta、J>P、J>C 與 interaction bootstrap CI 下界 >0；G2 只在 G1 後評估，缺 cost → `COST_UNKNOWN`，成本高於 `mean_cost_N * cost_ratio_target` 或品質非劣失敗 → `COST_FAIL`；全部通過才 `PASS`／`claim_scope="1+1>2"`，否則非 PASS 且 `claim_scope="NOT_PROVEN"`。合成 demo 標示 `synthetic=true`（`藍圖 L401-408`；`lane-3 L670-728`）。

### D11. Evidence、Doctor、Manifest 與 Rollback

- `evidence.py`：`build_manifest` 建立 `AES_DELIVERY_MANIFEST`（`schema_version`、`created_at`、`file_count`、`total_bytes`、`files[{path,sha256,bytes}]`）；`verify_manifest` 拒絕 missing／unlisted／hash mismatch／bytes mismatch／unsafe paths；CLI `manifest-build`／`verify-manifest`。
- `doctor` 唯讀檢查 profile 與 `AMBP/bundle`（透過 `paases_bridge`），輸出 checks 與 limitations；不寫 root，不假造 qualification。
- `evidence/e2e/` 存放真 CLI receipts；`evidence/external/` 只放唯讀輸入副本；`evidence/tests/` 存 pytest raw；`evidence/loop/LOOP-LOG.md` 記錄最多 5 次七階段 LOOP；`evidence/review/` 放 fresh reviewer 報告；`DELIVERY-MANIFEST.json` 最終由 Main 建立並驗證。
- 回滾：`git revert`／回到前 tag／先前的 AES commit／停用 `aes-joint` profile；保留失敗 raw；不碰 PA-ASES／CKRS 原 Repo、trust-root、tag、release asset。

## 4. Component Interaction

```
Main (canonical writer)
  ├─ python -m aes version / profile show / doctor
  ├─ host-probe ──► HostCapabilityReceipt (portable fallback if no native plan)
  ├─ plan validate ──► orchestration.py (schema, toposort, write scope, lanes)
  ├─ round / strategy / effect ──► round_guard.py ──► single SQLite (4 tables)
  ├─ bind-ckrs ──► ckrs_bridge.py ──read-only──► CKRS run-dir ──► binding receipt
  ├─ cee ──► cee.Study ──► prereg / holdout / trials / evaluate
  ├─ paases_bridge.py ──read-only──► AMBP/sources.json + AMBP/bundle
  ├─ evidence.py ──► manifest-build / verify-manifest
  └─ scripts/e2e_demo.py ──► evidence/e2e + evidence/external copies
```

所有箭頭均為檔案／CLI／SQLite 邊界；沒有跨核心 Python import，也沒有網路呼叫。Main 是唯一 canonical writer；PA-ASES／CKRS 原 workspace 僅唯讀輸入（`研究報告 L26-35`）。

## 5. Failure Modes 與 Degraded Behavior

| Trigger | 實際行為 | 禁止 |
|---|---|---|
| 無 native Plan | `plan_available=false`、`plan_mode=portable_execplan_fallback`、`strict_native_plan_claim=BLOCKED_LIMITED_PORTABLE_FALLBACK`（LIMITED） | 假稱 native Plan E2E |
| 缺必要工具群組 | `ok=false`、`status=BLOCKED_HOST_CAPABILITY`、列 `missing` | 冒稱 AVAILABLE |
| 第 3 輪失敗後再次 begin | `TERMINAL_STATE`（或達 max 時 `ROUNDS_EXHAUSTED`）非零 | 重置計數／rename 繞過 |
| 第 3 個 distinct strategy | `STRATEGY_CAP` 非零 | 改名策略重送 |
| Effect UNKNOWN | begin 拒絕 `UNKNOWN_BLOCKS_RECONCILE`；reconcile 需非空 evidence | 無證 retry／標 APPLIED |
| 已知 NOT_APPLIED 已 retry 一次 | `RETRY_EXHAUSTED` 非零 | 無限重試 |
| CKRS local／fixture gate | receipt `host_authenticity_verified=false`、`acceptance_scope=LOCAL_TEST_ENV_ONLY_STRUCTURAL`（`STRUCTURAL_ONLY_LOCAL_TEST`） | 宣 QUALIFIED／正式 gate |
| 缺 G0／cost telemetry | `FAIL_G0`／`COST_UNKNOWN`；`claim_scope=NOT_PROVEN` | 當 0 或 PASS |
| Manifest 缺檔／tamper／逃逸 | `ok=false` 非零，列 missing／unlisted／hash／bytes／unsafe | 假 PASS／覆寫歷史 |
| 工程 LOOP 第 6 次 | 停止，回 partial／HOLD | 再開新迭代 |

## 6. Migration / Compatibility

- 全部 AES 新檔為 additive；既有 PA-ASES／CKRS 原 workspace、版本、tag、release、cases／oracle 保持不變（`lane-3 L571-624`）。
- 舊 PA-ASES contract 不覆寫；新增 `core/contracts/task.v2.schema.json` additive。回退 AES 候選時 revert 候選變更並保留 evidence raw，不影響 PA-ASES `PRODUCT_HOLD`／J5 pending 與 CKRS 原 v0.6.1。
- CR-AES-002（CKRS CI drift＋JIT O8）與 CR-AES-003（PA-ASES integration）僅為 proposal，未經外部 Owner 同意不得套用。

## 7. Risks & Limits（保留）

1. CKRS local-test PASS 只是結構 `STRUCTURAL_ONLY_LOCAL_TEST`，`host_authenticity_verified=false`。
2. CKRS 0.6.1 full gate 要求 2–4 唯讀 lanes，AES shared cap 3 以 wave `[3,1]` 執行；不可 4 條同時開啟。
3. `1+1>2` 與 native-plan E2E 為 `NOT_PROVEN`；repo 內 CEE demo 為 `synthetic`。
4. PA-ASES 正式資格維持 `PRODUCT_HOLD`、J5 pending；CKRS license `PENDING`。
5. AES `0.1.0` 僅 `FIRST_USABLE_CANDIDATE`，`formal_release=NOT_AUTHORIZED`，無 `PRODUCT_QUALIFIED`／`DELIVERED`／`CLOSED`。
6. SQLite state 是本機單寫入計數 primitive，不是端到端授權或 receiver fencing；正式無人值守與受保護效果仍需原權面與獨立驗證。
7. 所有 acceptance 初始為 `PLANNED`，以 Main 保存的真實 receipts 更新為準。

## 8. Source Locators

- 架構邊界與三 plugin + profile：`藍圖 L139-168`；`lane-3 L35-55`。
- Native-first、rounds、lanes、degradation：`藍圖 L206-261`；`lane-3 L135-277`。
- 狀態、effect identity、schema：`藍圖 L262-356`；`lane-3 L204-237,278-570`。
- CKRS CI drift 與殘餘限制：`藍圖 L409-416,464-485`；`研究報告 L56-79,216-225`。
- CEE 與 gates：`藍圖 L401-408`；`lane-3 L670-728`。
- 實作計畫與 rollback：`藍圖 L417-463`；`lane-3 L571-769`。

## v0.2.0 設計增量（2026.12.19-r2）

- `validate_activation(profile, mode, ..., lanes=...)`：M1–M4 需要 LaneMatrix；M2–M4 需要 GoalCard/HostReceipt/CKRS full 2–4 read-only lanes；Plan 必須 ACTIVE；HostCapabilityReceipt 全欄位；CKRS binding parent digest 對齊。輸出 receipt 含 `lane_matrix_digest`/`status=LOCAL_TEST_ENV_ONLY`/`ok=true`。
- `RoundGuard`：`activations`（mission_id PK、receipt_digest、activation_id、mode、goal/plan/lane digests）；`register_activation` 冪等或 `ACTIVATION_CONFLICT`；`begin`/`effect_begin` 需已登記；全部 effect API mission_id 必填。
- `Study`：exclusive lock 包住 load-validate-save；`_load_state` 驗 prereg/trial digest；holdout sealed→record→open(重雜湊)→evaluate(opened+重雜湊)；confidence==1-alpha；pair strip；非負成本；synthetic claim_scope=NOT_PROVEN。
- `evidence.build_manifest/verify_manifest`：`excluded` 記錄、out/manifest 精確排除、結構檢查、symlink/reparse 不跟隨。
- `paases_bridge.verify_bundle`：`_REQUIRED_MEMBERS` + unique + role + safe path + digest；`ckrs_bridge`：dict/containment；`cli`：`_JsonArgumentParser`、`activation validate`、`lanes validate`、effect `--mission` required。

## v0.3.0 設計增量（2026.12.20-r3）

- **CKRS baseline rebase**：profile `plugin_bindings.ckrs=0.5.0`、pin tree `6fbabda…`；activation 只接受 `AES_CKRS_V050_BINDING_RECEIPT`，舊 0.6.1 receipt → `DEPRECATED_CKRS_BINDING`。
- **v0.5 bridge**：`ckrs_v050_bridge.verify_and_bind` 讀 `brief.json`、`jit-state.json`、`query-summary.json`、`report-audit.json`、`delivery-manifest.json`，驗 manifest 任一成員 bytes/SHA、canonical report hash、JIT required nodes、triggered O6；偵測 legacy 0.6.x artifact 拒。Receipt 固定 `LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`。
- **doctor**：`--ckrs-root` 以子程序唯讀跑 `ckrs.py version`；比較 JSON object、name=`ckrs`、version `0.5.0`、plugin tree `6fbabda…`、`runtime_dependency_on_pa_ases=false`；單一 predicate 同時決定 `ok`/`status=VERIFIED_READBACK`，不符 `ok=false`，未提供則 `NOT_PROVIDED` 不冒充已查。
- **RoundGuard**：`goal_bindings(goal_key PK, mission_id UNIQUE)`；`init(..., goal_key)` 必須提供非空 64-hex（建議 GoalCard canonical_digest），缺或非 64-hex → `GOAL_KEY_REQUIRED`；同 goal_key 新 mission → `GOAL_KEY_CONFLICT`。`finish(ACCEPTED, acceptance_digest, evidence_ref)` 必填；缺 → `ACCEPTANCE_EVIDENCE_REQUIRED` 並保持 IN_FLIGHT；round row 保存兩值。
- **Activation**：`validate_activation(..., ckrs_full=False)`；M2–M4 `--ckrs-full` 缺 binding → `CKRS_BINDING_REQUIRED`；M1 single lane 必填 `single_lane_reason`；receipt 只在 caller 綁定後含 `ckrs_binding_digest`。
- **CEE provenance**：`telemetry_verified=true`、trial `raw_ref`、`judge_provenance`（judge_id/independent_of_maker=true/raw_ref）皆為非 synthetic G0 前置；缺則 `EVIDENCE_UNVERIFIED` 且 claim NOT_PROVEN；record_trial 先驗型別。
- **AMBP**：`sources.json` r3＝14 turns、24 REQ、26 DAG rows、35 AC；PA-ASES compile 產生 6 member bundle＋discovery；Bundle digest 記於 `docs/UPSTREAM-MAP.json`/交付 manifest。
