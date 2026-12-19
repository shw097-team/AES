# 03 — Architecture & Contracts（AES v0.4.0／AMBP 2026.12.20-r4）

## 1. 系統邊界

```text
Owner
  └─ Codex native Goal / subagents / worktree / files / commands
       └─ AES thin CLI + aes-joint profile + SQLite RoundGuard
            ├─ PA-ASES Blueprint Compiler（唯讀編譯 AMBP）
            ├─ PA-ASES FDE Stack（方法／驗證契約）
            └─ CKRS v0.5.0（read-only research + structural binding）
```

AES 不建立第四 plugin、scheduler、daemon、第二 Goal／Plan 或第二 canonical writer。Main 負責合併與狀態寫入；子代理 read-only。

## 2. Profile 契約

- `kind="AES_JOINT_PROFILE"`、`profile="aes-joint"`、`status="ACTIVE"`。
- `product_version="0.4.0"`、`ambp_revision="2026.12.20-r4"`。
- plugins：blueprint-compiler `0.3.4`、fde-stack `0.1.0`、CKRS `0.5.0`。
- delivery：`max_delivery_rounds=3`、early stop、resume 不重置、每根因最多 2 策略。
- lanes：shared max 3、CKRS full 2–4、scope 互斥、multi-lane worktree 隔離、Python threads 不算 lanes。
- activation：M2–M4 需 GoalCard；M1–M4 需 ExecPlan／LaneMatrix；M2–M4 需 host receipt；`--ckrs-full` 需 v0.5 binding；M1 需 single_lane_reason。
- budget：tokens 未經 host receipt 為 `NOT_MEASURED_UNLESS_HOST_RECEIPT`；未知 cost 不當 0。
- `claim_status` **只允許** `native_plan_e2e`（LIMITED）與 `formal_release`（NOT_AUTHORIZED）。其他 key 一律 `PROFILE_INVALID`。

## 3. Core contracts

`core/contracts/aes-orchestration.schema.json` 定義：

`GoalCard`、`ExecPlan`、`LaneMatrix`、`HostCapabilityReceipt`、`ActivationReceipt`、`DelegationReceipt`、`CKRSBindingReceipt`、`CKRSV050BindingReceipt`、`OrchestrationState`、`CEEStudy`。

`task.v2.schema.json` 保留 `IN_FLIGHT`、`goal_id`、`effect_id` 等欄位。

## 4. RoundGuard 狀態

- `missions`／`rounds`：mission binding（mission、goal_key、deadline、max_rounds）固定；rounds 單調遞增；terminal 不可重開。
- `goal_bindings`：`goal_key` primary key、`mission_id` unique；換 alias 重用回 `GOAL_KEY_CONFLICT`。
- `strategies`：以 mission／root cause 計數，重複冪等，第三個 distinct 回 `STRATEGY_CAP`。
- `effects`：穩定 effect_id；attempt_id 逐次；APPLIED idempotent；UNKNOWN 封鎖；NOT_APPLIED 一次重試。
- `activations`：mission primary key；同一 receipt 冪等；不同 receipt 回 `ACTIVATION_CONFLICT`。
- ACCEPTED 必須寫入 acceptance_digest、evidence_ref，缺則 `ACCEPTANCE_EVIDENCE_REQUIRED`。

## 5. ExecPlan／LaneMatrix

- Scope 正規化拒絕絕對路徑、drive、UNC、`..`；`.`、重複斜線、大小寫正規化後比較。
- 同 lane 或具依賴關係的共享契約可重疊；無依賴關係的跨 lane 重疊回 `WRITE_SCOPE_OVERLAP`。
- Lane roles 限 researcher／implementer／reviewer／verifier_readonly；canonical_writer 必須 false。
- 4 lanes 分波 `[3,1]`；多 lane 必須 distinct worktree 與合法 base_commit。

## 6. Host probe 與 activation

HostCapabilityReceipt 是 caller 提供的結構分類：required groups `goal/spawn/send/wait/close`；optional `plan`。缺 plan → portable fallback，`host_authenticity_verified=false`。Activation validate 消費 GoalCard、ACTIVE ExecPlan、LaneMatrix、Host receipt 與選用 CKRS binding，並回傳 receipt。

## 7. CKRS v0.5.0 與 PA-ASES bridges

- `ckrs_v050_bridge.py`：唯讀驗證 brief↔JIT、必要 JIT 節點、triggered O6、query-summary、report-audit、delivery-manifest、canonical report；輸出結構 receipt；不接受 legacy 0.6.x artifact。
- `ckrs_bridge.py`：只供歷史反例遷移稽核；activation 不接受。
- `paases_bridge.py`：驗 AMBP bundle 成員、SHA、bundle/content digest、必要 5 成員與無 unexpected。
- doctor `--ckrs-root`：唯讀執行 CKRS version readback，比對 name／version／plugin tree／runtime dependency。

## 8. CEE 描述性契約

1. Preregister 一次，保存規則欄位與 digest。
2. Holdout seal 一次、open 一次；record 必須在 sealed 後、open 前；evaluate 必須 opened 且重驗內容 hash。
3. non-synthetic trial 需 telemetry_verified、raw_ref、judge_provenance；缺或錯型回 `EVIDENCE_UNVERIFIED`。
4. evaluate 只納完整 N／P／C／J 配對；輸出描述性 stats、interaction、bootstrap CI、均值與 legacy 觀測欄位（G0–G2、reason、verdict）。
5. **每個 evaluate 結果固定 `claim_scope="DESCRIPTIVE_ONLY"`，不輸出退役結果欄位，也不作任何相對優勢宣稱。**
6. synthetic demo 明標 synthetic，不是真實研究證據。

## 9. Manifest 與安全

- manifest 使用相對 POSIX 路徑與 SHA-256／bytes；exclude 僅相對路徑；output 自身排除；拒 duplicate、unsafe path、symlink/reparse traversal；驗 file_count／total_bytes。
- secrets 不入 repo／log／receipt／artifact／argv；secret scan 0 才可推送。
- CLI 錯誤一律 JSON；argparse 錯誤 exit 2；背景安全、非互動。

## 10. AMBP 編譯

`AMBP/sources.json` → PA-ASES Blueprint Compiler → `bundle.json`、四 PACK、`dag.tsv`、`discovery.json`。任何 sources 修改後必須重編並同步 `core/AES.lock.json` bundle digest。
