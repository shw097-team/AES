# J4 — AES 全棧全內鏈 Dynamic Harness / Feedback Loop / Stopping Rules 盤點

## 0. 範圍、基線與方法

- **AES 受審基線**：`C:\Projects\Agent_Workspace\AES_Workspace\AES`，HEAD `037a561499bea62a4024773ab6c2d337cf3d64bd`，工作樹乾淨。
- **Installed runtime 基線**：`codex-local-plugins/fullstack-v112-20261226`（下稱 `RT`）。已以 SHA-256 核對 `RT/aes/runtime` 與 AES repo 的關鍵檔、`RT/ckrs` 與 `AES-CKRS/plugin-dist/ckrs`、`RT/pa-ases-fde-stack` / `pa-ases-blueprint-compiler` 與 `AES-PA-ASES/plugin-dist` 的關鍵檔皆同位元組。
- **方法**：唯讀源碼、schema、policy、tests 靜態盤點；未修改 AES/CKRS/PA；未重跑 pytest。狀態語義：`EXISTS`＝已有可執行實作；`PARTIAL`＝有機制但有明確未接線/覆蓋缺口；`ABSENT`＝无第一級機制。
- 逐 claim 對照與建議接入面見同目錄 `gap_map.json`；下列 `檔:行` 均對應上述基線（AES 行號對 HEAD 037a561；RT 為 installed runtime）。

## 1. 執行摘要

| 主題 | 已存在 | 主要缺口 | 總體判定 |
|---|---|---|---|
| Dynamic Harness | `probe_host`、profile 驗證、M0–M4 `route_mode`、14 能力 routing、7 duty `jit_v1`、purpose routing、單一 activation/grant/lease、CKRS 0.9/PA 綁定 | route/matrix/routing/purpose 多為純函式或離線稽核，未進 `activate`/`issue_grant`/`verify_grant`；無真正 runtime tool/skill allowlist；無 harness/policy schema；PA strict 流程未同步 AES effect ledger | **PARTIAL** |
| Runtime Feedback Loop | `record_result`/`verify_accept` receipts、RoundGuard 狀態、CKRS O4 gap→O1b/O3b、PA retry brake、`r5_contracts` evidence axes、prefab qualification | `record_result` 不驗 `expected_output_schema`/證據；無 post-tool hook/事件；`verify_accept` 失敗不落 feedback；TASK/PHASE acceptance 不綁 task/ticket、不更新 task_results；CKRS `jit-advance` 不驗 `--evidence-ref`、不要求 O8 report-audit；跨層 feedback-to-next-iteration 需人工 | **PARTIAL** |
| Stopping Rules | RoundGuard max_rounds 1..3、每 root_cause 2 策略、UNKNOWN 阻塞/reconcile、授權 TTL/lease、PA task/seconds budget、CKRS BudgetLedger、CKRS O6 trigger 保留 | AES profile `tasks_max`/`wall_seconds_max` 未被執行；無 first-class stopping families、step/token/cost 統一帳本；`verify_accept` 不檢查 UNKNOWN effect；無自動 human escalation 狀態/receipt；CKRS gap loop 無上限、O6 依賴 caller `--triggered`；loop_audit/EDL/CEE 只描述/結構投影 | **PARTIAL** |

## 2. 主題一：Dynamic Harness

### 2.1 現況表

| Claim | 現況與精確證據 | 判定 |
|---|---|---|
| Host probe 以 caller tool 群組＋本地 PATH 實探 | `AES/src/aes/orchestration.py:171-236` `probe_host`；`_probe_command` `:78-101`、`_probe_git_worktree` `:104-139`、`_observe_local_processes` `:142-168`。要求 goal/spawn/send/wait/close；本地 git/codex/worktree 缺失即 BLOCKED；`host_authenticity_verified=false`（`:231`）。 | EXISTS |
| Per-capability honest matrix | `AES/src/aes/host_v1.py:85-112` `build_host_matrix` 只把每個 capability 統一標 `OBSERVED_LOCAL_NOT_HOST_ATTESTED` 或 `UNKNOWN`（`:95-100`），未由 observations/receipt 推導 supported/unsupported；`verify_host_raw_observation` `:41-82` 只驗 raw root/hash。 | PARTIAL |
| Profile schema / activation 必要欄位 | `AES/src/aes/orchestration.py:243-435` `load_profile` 嚴格驗 profile、plugin pins、rounds=3、策略=2、lane 上限、activation 分模式要求、budget sentinel；`AES/core/profiles/aes-joint.json:1-242`。 | EXISTS |
| Mode routing | `AES/src/aes/orchestration.py:943-993` `route_mode` 由 risk/atomic/full_research/multi_slice/evaluation/host_receipt 導出 M0–M4，回傳 strict_blocked/degraded；`AES/src/aes/cli.py:913-919` 只暴露為 `orchestrate route`。 | EXISTS（純決策） |
| Route 未進 activation | `AES/src/aes/orchestrator.py:111-271` `activate` 直接接受 caller `mode`；只驗 lane/plan/host/ckrs，不呼叫 `route_mode`，activation/ticket/grant 不綁 route digest。 | PARTIAL（整合缺口） |
| Capability routing（14 能力） | `AES/src/aes/capability_routing.py:19-64` 14 capability/feature triggers、`:88-109` task routing、`:134-263` exact-set、invoked 需 raw+consumer receipt 且驗 artifact hash；`AES/src/aes/loop_audit.py:182-210` 只讀決策檔稽核。 | EXISTS（離線/稽核）；未接 orchestrator |
| JIT seven-duty（Context/Skill/Harness/Trajectory/ToolRealization/Verification/Evolution） | `AES/src/aes/jit_v1.py:30-61,527-844` exact-set、trigger 由 features 推導、Harness/Trajectory 必須 `NATIVE_CODEX`、Verification/Evolution/prefab 驗證。搜尋僅見其被測試與 `governance_v1.py:842` 列為 shared capability，CLI/orchestrator 未叫用。 | EXISTS（模組）；ABSENT（runtime wiring） |
| Purpose / governance routing | `AES/src/aes/purpose.py:14-42` `governance_route` 區分 ADVISORY、BLOCK_AFFECTED_SCOPE、REPAIR_INTERNAL、DEGRADE_SCOPED_LIMITED、OWNER_DECISION_IF_SCOPE_CHANGES；`:45-59` `owner_decisions`；只在 CLI (`cli.py:1072-1073`)、closure、loop_audit 使用，orchestrator 不查。 | EXISTS（純函式）；PARTIAL |
| Orchestration activation / grant / lease | `orchestrator.py:111-271` `activate` 單一 ACTIVE activation、依 PlanRevision stale 取代並撤舊 grants/leases；`:367-466` `issue_ticket`；`:481-594` `issue_grant` 建立 grant+lease、active children≤3（`:512-520`）；`:597-708` `verify_grant` 新鮮檢查 scope/task/lane/lease/expiry。 | EXISTS |
| Policy / contract schema | `AES/core/contracts/aes-orchestration.schema.json:1-661`、`aes-vnext.schema.json:1-417`、`task.v2.schema.json:1-21` 定義核心 receipts；`AES/core/policies/*.md` 為散文政策。無 harness policy、tool/skill allowlist、feedback、budget ledger、stop/escalation receipt schema。 | PARTIAL |
| Tool/skill allowlist | 僅有 host URL allowlist `AES/src/aes/security_v1.py:129-138`、raw source_interface allowlist `host_adapter.py:19-30`；`probe_host` 只比對 token 群組名稱；`jit_v1.py:365-391` `validate_skill_disclosure` 只驗 metadata→instructions→reference 順序，不列允許 skill ID；ticket/grant 無 allowed_tools/skills。 | ABSENT（runtime allowlist） |
| CKRS / PA 邊界 | AES 以 CLI/receipt 呼叫 CKRS：`research_adapter.py:77-...` request、`ckrs_v050_bridge.py:291-581` verify_and_bind（pin CKRS 0.9.0 tree，驗 brief/JIT 必要節點/O6 triggered、query-summary、report-audit、manifest、evidence-result material claims）；`orchestration.py:785-837` 驗 binding。PA strict gate `RT/pa-ases-fde-stack/src/pa_ases/gate.py:241-473` 以 approved AES root/DB 呼叫 `orchestrate verify-grant`（startup/task/effect）；`RT/pa-ases-fde-stack/src/pa_ases/recovery.py:28-34` strict 禁止 PA 自 reconcile。`AES/src/aes/child_runtime.py:313-467` 只從 pinned owner runtime 載入 v1 模組。 | EXISTS（grant/binding 邊界）；PARTIAL（effect 狀態未同步） |

### 2.2 缺口

1. `host_v1.build_host_matrix` 不是「由證據推導 per-capability 狀態」；`route_mode` 與 `activate` 分離，caller 可直接要求任意 mode。
2. 14 能力 routing 與 7 duty `jit_v1` 都是 offline verifier；沒有任何決策 digest 被 ticket/grant 消費，能力/技能被呼叫與否不影響 grant。
3. 無 tool/skill allowlist；`expected_output_schema` 也未被執行（見 §3）。
4. `purpose` 與 failure route 只有標籤，orchestrator 不依 affected scope 限流或選下一步。
5. PA strict 流程只呼叫 `verify-grant`，不呼叫 AES `orchestrate effect-begin/complete/unknown`；PA 寫 `strict/.../task-*.json`，AES `effect_attempts` 可維持空，兩帳分離。

### 2.3 可 additive 接入設計（不改既有 receipts 必要欄位）

- **DH-A（host/route binding）**：新增 `AES/src/aes/harness_v1.py`（或擴充 `host_v1.py`）`build_harness_binding(profile, host_receipt, route_request, observations)`，重用 `probe_host`/`build_host_matrix`/`route_mode`/`route_failure`，產出 `AES_HARNESS_ROUTE_RECEIPT`；於 `orchestrator.activate`（`orchestrator.py:111-271`）以 optional `harness_binding` 參數接收，存新 table `harness_bindings(activation_id, route_digest, ...)`（`control_ledger.py:50-314` 新增 `CREATE TABLE IF NOT EXISTS`），不變更既有 v1/v2 receipt digest。
- **DH-B（policy/allowlist schema）**：新增 `core/contracts/harness-policy.schema.json` 與 optional profile block `harness_policy`（保留 `load_profile` 既有 required/固定值）；schema 定義 `allowed_tools`、`allowed_skills`、mode/lane role 對應、unknown 時 fail-closed；在 `issue_grant`/`verify_grant`（`orchestrator.py:481-708`）核對 ticket 新 optional `harness_policy_digest`，無者用 profile digest。Host 真攔截仍需 Owner CR（`core/policies/authority.md:11`：新增 host hook 需 CR；native direct 為 UNENFORCED_NATIVE_DIRECT），先以 `COOPERATIVE_ENFORCED` 標示。
- **DH-C（capability/purpose into grant）**：於 `issue_grant` 前呼叫 `capability_routing.evaluate_task_routing`/`jit_v1.evaluate_task_routing` 與 `purpose.governance_route`，將 `routing_digest`/`blocked_scopes` 寫入 grant sidecar table `capability_decisions`，只對 affected scope 加 `BLOCKED`（`purpose.py:28-34` 保留語義）；`verify_grant` 回傳額外 `harness_checks`，不改原 required 欄位。
- **DH-D（CKRS/PA effect sync）**：在 `RT/pa-ases-fde-stack/src/pa_ases/gate.py:464-473` `verify_effect` 後新增 optional `effect_begin` bridge（呼叫 AES CLI `orchestrate effect-begin`），在 `execution.py:155-215` strict task 成功/失敗/Unknown 寫入對應 AES `effect-complete/effect-unknown` receipt；AES `ckrs_v050_bridge.py:291-581` 追加 optional budget/O4/O6/nonempty evidence 檢查（由新 contract version gate，不破壞既有接收）。

## 3. 主題二：Runtime Feedback Loop

### 3.1 現況表

| Claim | 現況與精確證據 | 判定 |
|---|---|---|
| `record-result` 結果落帳 | `AES/src/aes/orchestrator.py:831-911` `record_result`：讀檔→計算 digest→要求 active grant/lease→`task_results` status `RESULT_RECORDED`、ticket `RESULT_RECORDED`。只驗 raw 為非空 object（`:849-850`）；不檢查 ticket 已宣告的 `expected_output_schema="AES_TASK_RESULT_V1"`（`:443`）、不驗產物、不產生 validation/feedback receipt。 | PARTIAL |
| Post-tool immediate validation | `orchestrator.py:33-36` `ALLOWED_EVENT_TYPES` 無 TOOL_CALL/POST_TOOL/VALIDATION_FAILED；`record_event` `:735-828` 只驗 envelope/raw payload 一致與 optional `output_digest` hex（`:730-731`），不比對實際 artifact；plugin manifests 無 hook 設定。 | ABSENT |
| `verify-accept` 驗收 | `orchestrator.py:1048-1308` `verify_accept`：驗 fresh reviewer/read-only/no_repair、maker≠reviewer、exact_cases 在 frozen registry（TASK/PHASE）、MISSION 走 `full_scope.evaluate_execution` + trusted runner registration（`:1120-1190`）；MISSION 會撤 grants/leases/tickets 並設 ACCEPTED（`:1265-1298`）。失敗一律 raise，不落可消費 feedback。TASK/PHASE 只 `missions_states ... DO NOTHING`（`:1300-1304`），不更新 `task_results`；AcceptanceReceipt schema `aes-vnext.schema.json:310-331` 無 task_id/ticket_id/acceptance_scope。 | PARTIAL |
| 三輪/策略/UNKNOWN 的 feedback | `RoundGuard.finish` `round_guard.py:339-420` 輸出 state={READY,EXHAUSTED,BLOCKED_UNKNOWN,ACCEPTED}，不產生下一步 strategy/route；`record_strategy` `:422-436` 需呼叫端手動；`host_v1.route_failure` `:115-125` 未被 orchestrator 使用。 | PARTIAL（無自動 feedback） |
| CKRS `jit-advance` 產物/證據 | `RT/ckrs/scripts/ckrs_runtime/jit.py:306-473` `cmd_jit_advance`：O4 DONE 有 gaps 會加 O1b/O3b、O4=`WAITING_GAP_CLOSURE`、gap_rounds+1（`:366-380`）；O3b DONE 把 O4 設回 READY（`:381-385`）；`--artifact` 驗相對路徑/reparse/存在/hash（`:394-415`）。但 `--evidence-ref` 只 append 字串（`:391-393`），不驗存在/kind/digest；無節點要求必要 evidence；`O8 DONE` 只驗 required base 與 budget 有任一 used>0（`:448-453`），不驗 report 存在、report-audit ok 或 manifest。 | PARTIAL |
| CKRS evidence/r5 axes | `RT/ckrs/scripts/ckrs_runtime/r5_contracts.py:884-1058` `verify_claim` 有 provenance/independence/semantic/challenge 四軸、`:1061-1166` `verify_evidence_case` gate；但 `jit-advance` 不呼叫它。`r5_contracts.py:551-558` `_claim_triggered` 在 claim 明寫 `jit_triggered:false` 時直接回 false，凌駕 numeric/normative/high_risk/risk_level/gate 欄位。 | EXISTS（驗證器）；PARTIAL（未接 O5/O6） |
| Prefab / verification guidance | `AES/src/aes/prefab_v1.py:415-509` `qualify_prefab` 以 replays/rollback/fallback/consumer receipt 重算 QUALIFIED，`jit_v1.py:694-731` 只在 routing audit 使用；`RT/aes/skills/aes-workflow/SKILL.md:66-86` 寫明 deny/UNKNOWN/策略/停止條件；`RT/ckrs/skills/research/SKILL.md:69-85` 要求 report-audit 失敗要回 O4 gap→O1b/O3b→重跑 audit 才可 O8 DONE──但只是文字指導，runtime `jit.py` 未強制。 | PARTIAL（guidance only） |
| Feedback-to-next-iteration | `orchestrator.issue_ticket` `:394-420` 只依 task_results/deps 選下一個 ready task；`RESULT_RECORDED` 被視為 active 而 skip，無 pre/post-result validation 結果可消費；要重跑只能手動 `plan_registry.revise_plan` `:342-500`（更新 plan revision、invalidates/reissue）。`effects_v2.no_progress_guard` `effects_v2.py:299-312` 僅純函式，未被 orchestrator/round_guard 呼叫。RoundGuard 與 orchestrator 為兩套可各自推進的狀態機，只在 ACCEPTED 以 acceptance_bindings 相接（`round_guard.py:366-402`）。 | ABSENT（跨層自動 feedback-to-next-iteration） |

### 3.2 缺口

1. 沒有同步 post-tool/post-result 驗證；`record_result` 收到任何非空 dict 即記 `RESULT_RECORDED`，不驗 schema、expected digest、artifact、evidence，亦不產生 error code 導向下一步。
2. `verify_accept` 對 TASK/PHASE 未綁 task/ticket，且失敗例外不落帳；無法從失敗形成可追蹤的下一輪 ticket/plan revision。
3. CKRS `jit-advance` 的 evidence 是「宣告字串」而非可驗證 artifact；skills 指導的 report-audit→O4 回圈在程式上未強制；O8 可在無報告/無 audit 下 COMPLETE。
4. `r5_contracts` 高品質 evidence gate 與 `jit.py` DAG 脫節，且 caller 可 `jit_triggered:false` 繞過 O6 觸發條件。
5. `prefab_v1` 與 `jit_v1` Verification/Evolution 能力未接進執行票/驗收記錄，無 runtime 使用紀錄可閉環。

### 3.3 可 additive 接入設計

- **FL-A（post-result gate）**：新增 `AES/src/aes/feedback_v1.py` `validate_task_result(ticket, result_obj, task_spec, receipts)`，重用 `evidence_v1.reject_structure_only_pass`、`jit_v1.validate_verification`；在 `orchestrator.record_result`（`:831-911`）交易內呼叫，新增 table `task_validations(validation_id,ticket_id,result_digest,status,codes,next_action,digest)`。預設 `OBSERVE`（只落 receipt，相容舊測）＋ `ENFORCE` 才把 status 改成 `VALIDATION_FAILED`；不變更既有 RESULT receipt 欄位。可選 `expected_output_schema` 由 ticket `:443` 啟用。
- **FL-B（feedback receipt / next iteration）**：新增 `feedback_events` table 與 `feedback_v1.build_feedback(source_kind, source_id, errors, next_action)`；在 `record_result`、`verify_accept`（失敗捕獲處，`:1048-1308` 外層新 wrapper）寫 `FEEDBACK_RECEIPT`，`issue_ticket`（`:367-420`）在選 task 前檢查 current plan/activation 的未消費 feedback：`REPAIR_SAME_TASK`→建立新 ticket 時附 `feedback_ref`；`REVISE_PLAN_REQUIRED`/`ESCALATE_OWNER`→回 blocked 而非靜默 waiting。`AcceptanceReceipt` additive optional `task_id`/`ticket_id`，TASK acceptance 才更新對應 `task_results.status='ACCEPTED'`（`issue_ticket` 既有 terminal 集合 `:401` 已含 ACCEPTED）。
- **FL-C（CKRS JIT evidence/trigger/report gate）**：在 `RT/ckrs/scripts/ckrs_runtime/jit.py:306-473` 新增 helper `_validate_node_evidence(run_dir,node,evidence_refs,artifacts)`：重用 `_safe_relative_ref` `:83-89`、reparse 檢查、SHA；要求 O1/O3/O4/O5/O8 非空且可解析（型別分節點），O6 DONE 需 triggered 且 challenge evidence；O8 DONE 前要求 `canonical_report` 存在且 `report-audit.json` ok（缺則回 `FEEDBACK` next=`O4`/`O1b`/`O3b`）。`r5_contracts._claim_triggered` `:551-558` 移除 caller false 覆寫或加 `trigger_override` 需帶 evidence+policy digest；`jit-advance` 在 O5 DONE 可呼叫 `verify_evidence_case`（新增 optional `--evidence-case`）。
- **FL-D（prefab integration）**：`jit_v1.evaluate_routing` 已會驗 Evolution prefab；在 `orchestrator.verify_accept` MISSION/Evolution optional 欄位加入 `prefab_qualification_digest` 檢查，不更動既有必要欄位；`feedback_v1` 記錄 `EVOLUTION_PREFAB_REJECTED`→next=`REVISE_PLAN`。

## 4. 主題三：Stopping Rules

### 4.1 現況表

| Claim | 現況與精確證據 | 判定 |
|---|---|---|
| `round_guard.max_rounds` | `AES/src/aes/round_guard.py:213-256` `init` 強制 `max_rounds` 1..3、綁 goal_key、deadline 未來；`:314-337` `begin` 拒 terminal/in-flight/rounds_used≥max；`:339-420` `finish` FAILED 第3輪→EXHAUSTED，UNKNOWN→BLOCKED_UNKNOWN，ACCEPTED 需 same-digest acceptance binding；resume/init 不重置（`:230-244`）。profile `max_delivery_rounds=3`（`aes-joint.json:18`）與式驗證 `orchestration.py:297-304`。 | EXISTS（RoundGuard）；PARTIAL（或 orchestrator） |
| Orchestrator 自身 round 上限 | `orchestrator.py:1048-1308` 只在 AcceptanceReceipt 驗 `round_no` 1..3（`:1082-1084`），`record_result`/`issue_ticket` 不記 round，`plan_registry.revise_plan`（`:342-500`）可無限次 issue 新 revision；RoundGuard 與 orchestrator 不互相呼叫。 | PARTIAL / ABSENT（orchestrator 強制上限） |
| Families | `round_guard.py:139-145` strategies schema 只有 `(mission_id, root_cause, strategy)`，無 family；`scope_v1.py:22-24` 的 `FAMILIES` 是 AMBP workstream 統計，非 stopping 類別。 | ABSENT |
| Strategies 上限 2 | `round_guard.py:422-436` `record_strategy` 同 mission/root_cause 最多 2 distinct，第三 `STRATEGY_CAP`；`host_v1.py:128-159` `resume_budget` 合併舊/新策略且 >2 拒、rounds>3 拒、保留 unknown。 | EXISTS（手動記錄） |
| Effects UNKNOWN reconcile | `round_guard.py:447-529` effect_begin/complete/unknown/reconcile：UNKNOWN 擋重送、reconcile 僅接受 APPLIED/NOT_APPLIED+非空 evidence string、NOT_APPLIED 一次 retry；`effects_v2.py:125-278` 同語義（attempt 多筆、grant/lease 驗證 `:48-122`、`round_no` 只能 1 `:84-86`）。PA：`RT/.../execution.py:270-285` crashed/in-flight→UNKNOWN 阻塞；`:324-353` retry/same-cause（非 strict）；`recovery.py:28-79` 顯式 reconcile，strict 禁止。 | EXISTS；PARTIAL（證據未 hash/路徑驗、雙帳、與 ACCEPTED 未扣連） |
| Budget ledger — AES | `AES/core/profiles/aes-joint.json:68-74`：`tasks_max=12`、`wall_seconds_max=3600`、`tokens=NOT_MEASURED_UNLESS_HOST_RECEIPT`、`missing_telemetry_value=null`、`ckrs_hard_caps_scope=CLI_CALL_COUNTERS_ONLY`；`orchestration.py:341-353` 只驗證型別，無 orchestrator 讀取/扣款；`effects_v2.py:281-297` `normalize_telemetry` 只回傳 null/UNKNOWN，不持久化、不執行；測試只單測 helper。 | PARTIAL（欄位/helper）；ABSENT（AES runtime ledger） |
| Budget ledger — CKRS | `RT/ckrs/scripts/ckrs_runtime/core.py:52-71` 六類 wall/token/cost/retry/subagent/experiment；`:210-520` `BudgetLedger` 持久軟硬限、禁止擴張、charge 逾期硬限、soft pause 需 Owner provenance/TTL extension（`:325-419`）、cost>0 直接拒 `PAID_EFFECT_NOT_AUTHORIZED`（`:431-435`）；`jit.py:170-189` snapshot、`:416-455` 只在 advance 時 sync/charge，`BUDGET_BLOCKED` 擋；`brief.py:312-324,423-436` brief budget 明示 `ADVISORY`/`is_enforced=false`；charge 需 caller 顯式 `--charge-*`。 | EXISTS（檔案帳本）；PARTIAL（無自動計量/不跨層） |
| Budget ledger — PA | `RT/.../execution.py:12-25` `Budget(max_tasks,max_seconds)`；`:123-136` 持久 `budget.json`；`:236-244,289-297` 邊界檢查耗盡停；`:246-247,360-361` only applied tasks 增加 used；`:224-230` STOP 檔；`cli.py:65-67,263-266` 預設 max_tasks=12/max_seconds=3600。無 token/cost/step；strict gate 不允許 PA RetryPolicy（`:115-118`）。 | EXISTS（task/second）；PARTIAL（無跨層/其他維度） |
| Timeout / wall / token / step / cost | Wall：RoundGuard deadline 只在 `begin` `:322` 檢查；orchestrator ticket/grant TTL 在操作入口/reaper（`orchestrator.py:316-364,492-493,628-629,656-662`），無背景守衛；PA 在 task 邊界；CKRS 只軟 target/帳本 charge。Step：AES 無 step/tool-call cap；CKRS 六類無 step/tool_calls；PA max_tasks 只算 applied tasks。Token/cost：AES sentinel 不量測；CKRS token/cost 可 charge 但非自動，成本>0 直接拒；無 host receipt 即 null/UNKNOWN。 | PARTIAL（各層局部）；ABSENT（統一） |
| Human escalation | `orchestrator.py:1311-1333` `stop` 手動 STOPPED 並撤 grant/lease/activation/ticket；`purpose.py:45-59` 過濾只有 OWNER_DECISION_IF_SCOPE_CHANGES；`host_v1.py:15-22,115-125` 失敗路由含 OWNER_AUTHORITY_CONFLICT/OWNER_CR_AUTHORITY 但無呼叫端；CKRS soft-limit pause（`core.py:477-493`）＋Owner approval extension（`:325-419`）。無自動 escalation 狀態、table、receipt 或通知。 | PARTIAL（手動/標籤） |
| loop_audit / EDL / CEE | `AES/src/aes/loop_audit.py:62-331` 只做 DOP/RCC/TRC/JIT/EDL/FSOC 靜態整合稽核，輸出 `authority=STRUCTURAL_ONLY`、`can_accept_mission=false`（`:324`）；`AES/scripts/edl_dogfood.py:51-100` 实證 before fail→after pass same oracle→IMPROVED；`cee_v1.py:71-135,426-499` 描述性 COST_LATENCY/BOUNDED_REPAIR caps（max_rounds=3, strategies=2），`:714-...` 固定無 superiority gate；`cee.py:132-218` prereg 只要求 `stopping_rule` 非空字串，非 runtime stop。 | EXISTS（離線稽核/描述）；PARTIAL（未接 runtime） |
| ACCEPTED 與 UNKNOWN 不變量 | `orchestrator.verify_accept` `:1143-1304` 無查 `effect_attempts` 的 UNKNOWN/IN_FLIGHT，也無查 RoundGuard `effects` UNKNOWN；`RoundGuard.finish` ACCEPTED `:371-402` 只驗 acceptance binding，不查 effects 表。 | ABSENT（驗收前全域 UNKNOWN 禁止） |
| End-boundary 期限 | `round_guard.finish` `:339-420` 不重驗 mission deadline；`effects_v2.begin_effect` `:125-195` 不檢查 mission deadline；orchestrator ticket/grant 有 expiry 但 TTL 只在操作入口檢查。 | PARTIAL |

### 4.2 缺口

1. **停止規則碎片化**：RoundGuard、orchestrator、PA Budget、CKRS BudgetLedger 各自計數，沒有單一 mission/activation budget ledger；AES profile 的 `tasks_max`/`wall_seconds_max` 是「有欄位、無執行」。
2. **Families 缺失**：只有 root_cause 字串，無 family 分類、family 上限、family 跨 mission 統計；策略上限只在手動 `record_strategy` 生效，不與 round failure/strategy 使用自動扣連。
3. **期限只在入口**：deadline 只在 `begin`；in-flight 期間無重驗、無 preemption；無 step/tool-call cap；token/cost 只能 UNKNOWN 或手動 charge。
4. **UNKNOWN 與驗收未閉環**：UNKNOWN effect 可與 MISSION ACCEPTED 並存；reconcile 只收非空字串，無 artifact/path/hash；AES `effects` 與 `effect_attempts` 兩張帳可分歧；PA strict 禁止 PA 自行 reconcile，但 AES 未同步 PA checkpoint。
5. **Human escalation 非狀態機**：EXHAUSTED/BLOCKED_UNKNOWN/soft pause 不產生 owner queue/receipt；只有手動 `stop` 與文件路由。

### 4.3 可 additive 接入設計

- **SR-A（統一停止/預算 schema + ledger）**：新增 `core/contracts/stop-budget.schema.json`（版本 1，optional 啟用）；在 `control_ledger.py:50-314` 新增 `mission_budgets` / `budget_charges` tables（不改既有 tables）；新增 `AES/src/aes/stop_policy.py`：
  - `evaluate_pre_action(mission, action_kind, family, cost_hint)`：供 `orchestrator.issue_ticket`、`issue_grant`、`verify_grant`、`effects_v2.begin_effect` 呼叫；檢查 wall/task/step/round/family/strategy 上限。
  - `record_usage(mission, category, amount, provenance, ref)`：`wall` 可由本地時鐘（LOCAL_CLOCK）；`token/cost` 僅接受 `HOST_TELEMETRY` receipt，缺值寫 null/UNKNOWN，不補 0；`step` 由 ticket/effect transition 計數。重用 `effects_v2.normalize_telemetry` 並持久化。
  - `owner_extension` 比照 CKRS `BudgetLedger.approve_extension`（`core.py:325-419`）：需 `OWNER_APPROVAL`、scope、TTL、檔案 SHA，僅可放寬 soft limit，hard limit 與 profile 固定上限不可擴張；所有 charge/deny 寫 append-only receipt。
  - 在 `orchestrator.verify_accept` 前呼叫 `assert_no_open_effects(mission)`：有 UNKNOWN/IN_FLIGHT `effect_attempts` 或 RoundGuard UNKNOWN effect 即拒 ACCEPT。
- **SR-B（families / strategies）**：擴充 `strategies` 新 optional column `root_family`（`_ensure_columns` 模式，`control_ledger.py:317-345`），預設由 `fde_v1.RCA_CLASSES` 同構的本地枚舉映射（SPEC/CODE/TOOL/INTENT/DATA/HOST/UNKNOWN）；`record_strategy` 同時檢查 `max_same_root_cause_strategies=2` 與新增 `max_family_strategies`、`max_family_rounds`；`round_guard.begin/finish` 記錄 `round_family` 與耗用。
- **SR-C（CKRS stop/gap/O6/budget）**：`jit.py` 新增 state `gap_rounds_max`（建議 default 3，可由 brief optional 覆寫）、每節點 `max_attempts`；`cmd_jit_advance` 在 gap_rounds 超限回 `STOP_GAP_BUDGET` 並保留 `partial` 狀態；O6 triggered 需由 evidence/r5 `_claim_triggered` 導出或提供審批 override；`--charge-*` 缺省時若 ledger 已配置，回 `BUDGET_TELEMETRY_UNKNOWN`（不補 0）並可降級為 `BLOCKED`/advisory 區分；`BudgetLedger.charge` 已擋 hard limit，補測與 receipt 化。
- **SR-D（human escalation）**：新增 table `owner_escalations(escalation_id,mission_id,activation_id,kind,codes,affected_scope,evidence_refs,status,created_at)` 與 `AES_HUMAN_ESCALATION_RECEIPT`；在 `RoundGuard.finish` 進 EXHAUSTED/BLOCKED_UNKNOWN、`orchestrator.verify_accept` 失敗、`effects_v2.begin_effect` 遇 UNKNOWN、CKRS soft-limit pause、profile/host blocked 時寫入；只做標記/阻擋 affected scope，不代決 Owner；可由 `purpose.governance_route` 消費以分清 nonblocking advisory vs blocking。
- **SR-E（loop_audit/EDL/CEE 投影）**：`loop_audit.audit_loop` `:317-331` 新增 optional `runtime_ledger` 區塊（read-only 讀 mission_budgets/owner_escalations/feedback_events，仍 `can_accept_mission=false`）；CEE 新增 additive raw record 匯出（bounded repair 以實際 runtime receipts 為 raw，仍 `DESCRIPTIVE_ONLY`，不當 release gate）。

## 5. 現行測試覆蓋與缺少的負向測試

### 5.1 已覆蓋（實檔定位）

- RoundGuard：`AES/tests/test_round_guard.py:52-75` init/binding/max_rounds、`:76-162` activation/forged receipt、`:163-214` 三輪/early stop/UNKNOWN terminal/resume no reset、`:215-254` deadline/stale/strategy cap、`:255-374` effect/unknown/retry/status/cross mission、`:378-425` goal key/acceptance binding。
- Orchestrator vNext：`AES/tests/test_vnext_runtime.py:205-327` grant ALLOW/DENY、event raw/tamper、result→delegation→merge、verify_accept、self-review 拒、stop revokes；`:330-374` effects unknown/reconcile/once retry、telemetry UNKNOWN、no-progress helper。
- 控制面/activation：`AES/tests/test_vnext_control_seams.py:36-126` same DB RoundGuard↔orchestrator 單一 activation、route_mode 分支；`AES/tests/test_orchestration.py:76-126,284-410` probe/profile/activation/lanes；`AES/v1/tests/test_req_122_positive.py:7-22` / `negative.py:9-25` host matrix/raw/resume budget。
- 能力 routing/purpose/JIT/prefab：`AES/tests/test_ambp_r10_upgrade.py:250-346` loop audit/JIT decisions/fail closed；`test_ambp_r11_upgrade.py:385-416` strict missing refs/kind/trigger mismatch；`test_ambp_r12_upgrade.py:544-597` artifact digest/task_id/ref null；`AES/v1/tests/test_req_119_positive.py`/`negative.py` JIT v1 7-duty＋prefab replays/rollback/qualification；`test_req_121_*` CEE/purpose/nonblocking。
- CKRS JIT/manifest：`AES-CKRS/tests/integration/test_v041_outcome_jit_manifest.py:118-210` manifest drift/unlisted/missing/unsafe/duplicate；`:213-395` O0→O8、O4 gap loop once、O6 trigger/skip、budget soft pause 且 state 不改、budget 已配置零使用不能 O8。
- PA execution/recovery：`AES-PA-ASES/tests/test_execution_recovery.py:27-81` UNKNOWN block/same-cause brake/retry exhausted；`test_effect_intent.py:14-53` durable intent；`test_reconcile.py:24-117` APPLIED/NOT_APPLIED/refuse non-unknown/missing evidence/traversal；`test_core.py:335-363` stop/resume/falsy postcondition；`test_r2_p8_strict_gate_assure_deliver.py:128-158` gate calls verify-grant per phase/binding rejects。

### 5.2 缺少的負向測試（建議納入 WPs）

| WP | 缺失負向測試 |
|---|---|
| WP-DH1 | `build_host_matrix` 對單一 capability 無證據不得 supported；route_mode 與 activate mode 不一致（higher mode 無 host receipt / portable plan on M3）必須阻擋或回降；per-capability caller boolean 不得變 supported。 |
| WP-DH2 | 未在 allowlist 的 tool/skill 在 issue_grant/verify_grant 被拒；triggered+authorized 能力未 INVOKED 必須拒 grant；purpose 只阻 affected scope、不阻 unrelated scope；tamper/缺 harness policy schema 必 fail-closed。 |
| WP-DH3 | PA strict task 在 AES grant 已 revoke/lease 過期/存在 UNKNOWN effect 時不得執行；PA strict 完成/失敗後必須有對應 AES effect receipt；catalog/digest 不符需拒。 |
| WP-FL1 | `record_result` 對缺/錯 `task_id`、`ticket_id`、`input_digest`、`expected_output_schema`、空/偽 artifact digest、unknown status 全部拒；expired grant 後 `RESULT`/`FINISHED` 行為明確且不留可繞過狀態。 |
| WP-FL2 | TASK acceptance 缺 `task_id`/ticket 綁定、與 task_results digest 不符、actor 自審、stale reviewer 必須拒；MISSION accept 時存在 UNKNOWN/IN_FLIGHT effect 必須拒；失敗產生 feedback receipt 且下一次 `issue_ticket` 消費/不得無聲 waiting。 |
| WP-FL3 | CKRS `jit-advance --evidence-ref` 指向缺失/越界/symlink/錯誤 kind 都拒；O1/O3/O4/O5/O8 無 evidence 不得 DONE；O8 無 canonical report 或 report-audit missing_dimensions/errors 不得 DONE；`r5_contracts._claim_triggered` 對 numeric/high_risk/gate 明寫 false 必須拒或要求帶證據 override；O4 gap_rounds 超上限停並保留 partial。 |
| WP-SR1 | AES profile tasks_max=0/超額 issue、wall_seconds_max 超限的 finish/effect/verify_accept、deadline 在 round in-flight 期間過期、token/cost 無 host receipt 只能 UNKNOWN 不得當 0、hard limit 不得由 owner extension 繞過。 |
| WP-SR2 | 第三策略同 family 超限、root cause→family 未映射、resume 後 family/rounds 不重置；UNKNOWN effect reconcile 缺檔/hash 不符拒絕；PA strict 傳 RetryPolicy 被拒、strict reconcile 被拒、Budget max_tasks/max_seconds 耗盡與 STOP 檔停；CKRS `BudgetLedger` hard limit/extension 過期/無效 provenance 拒。 |
| WP-SR3 | EXHAUSTED/BLOCKED_UNKNOWN/soft pause/host blocked 必產生 owner escalation receipt（且不自動代決）；loop_audit 不因有 runtime ledger 就宣稱 mission acceptance；CEE raw record 缺 telemetry 保持 null 不得補 0。 |

## 6. 建議工作包（依賴與可交付）

1. **WP-DH1 Host matrix＋route binding**：`harness_v1.py` additive receipt；`orchestrator.activate` optional `harness_binding`；新增 `harness_bindings` table；不改 darwin/digest 必要欄位。驗收：§5.2 WP-DH1 全數；rollback：table/receipt optional off 即回復現行。
2. **WP-DH2 Harness policy schema＋allowlist/purpose**：`core/contracts/harness-policy.schema.json` + optional profile block；`issue_grant`/`verify_grant` 核對；標 `COOPERATIVE_ENFORCED`（真 host hook 另開 Owner CR）。依賴 WP-DH1。
3. **WP-DH3 CKRS/PA effect bridge**：PA `gate.py:464-473`/`execution.py:155-215` additive effect begin/complete/unknown + AES bridge optional checks；不新增第四 runtime/daemon。依賴 WP-FL1 ledger table。
4. **WP-FL1 Post-result validation＋feedback receipts**：`feedback_v1.py` + `task_validations`/`feedback_events` tables；`record_result`/`verify_accept`/`issue_ticket` 接線；`OBSERVE`/`ENFORCE` 可切換。依賴 WP-DH2 policy schema。
5. **WP-FL2 CKRS JIT evidence/trigger/report gate**：`jit.py` node evidence 驗證、O8 report-audit gate、gap/attempt cap、`_claim_triggered` 修正；`jit-advance` 維持單一 state writer、失敗不改 state。依賴 WP-FL1 feedback codes。
6. **WP-SR1 Unified stop/budget ledger**：`stop-budget.schema.json`、`stop_policy.py`、`mission_budgets`/`budget_charges`；接 `issue_ticket`/`issue_grant`/`verify_grant`/`effects_v2`/`verify_accept`；重用 `effects_v2.normalize_telemetry`，缺 host receipt 保持 null/UNKNOWN。依賴 WP-FL1 tables seam。
7. **WP-SR2 Families＋escalation＋audit projection**：`root_family` additive column、`owner_escalations` table/receipt、`loop_audit` optional runtime 投影、CEE raw export（仍 descriptive）。依賴 WP-SR1。

## 7. 工程邊界與限制

- 本報告只提出 design/接線建議，**未**修改 AES/CKRS/PA、未產生 canonical spec、未自動安裝或改 skill。任何 host hook、allowlist 強制或新義務需依 `AES/core/policies/authority.md:9-11` 走 Owner CR；native direct/shell 目前屬 `UNENFORCED_NATIVE_DIRECT`，不可宣稱已攔截。
- 所有 receipts/claims 維持 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；CKRS/PA 證據最多 `HOST_RAW_VERIFIED_LOCAL`，不升格為 host attestation 或語義真實。
- 行號以 HEAD 037a561 與上述 RT 版本為準；逐 claim 可追溯明細見 `gap_map.json`。

