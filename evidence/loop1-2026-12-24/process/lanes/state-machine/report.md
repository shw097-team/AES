# L5 狀態機審查報告（依賴／lease／scope）

## 審查範圍與方法

- 本報告**僅為靜態程式碼追蹤**，未執行測試、未啟動服務、未寫入任何狀態 DB；除本檔外未修改 repo。
- 唯讀檢查檔案：
  - `AES/src/aes/orchestrator.py`
  - `AES/src/aes/plan_registry.py`
  - `AES/src/aes/orchestration.py`
  - `AES/src/aes/effects_v2.py`
  - `AES/src/aes/round_guard.py`
  - `AES-PA-ASES/src/pa_ases/execution.py`
- 分數定義：`P0/P1` 均計入 blocking；本輪 **0 個 P0、8 個 P1，blocking 數 = 8**。另有 4 個 advisory。

## 確認缺點（P0/P1）

### B1. `RESULT_RECORDED` 票在到期後形成永久 waiting（P1）

- **分類**：1) 依賴／過期 ticket／result 未 merge 死鎖
- **位置**：
  - `AES/src/aes/orchestrator.py:329-349`（`_reap_expired`）
  - `AES/src/aes/orchestrator.py:382-405`（`issue_ticket`）
  - `AES/src/aes/orchestrator.py:866-878`（`record_result`）
  - `AES/src/aes/orchestrator.py:316-325, 929-935`（`merge` 要求有效 grant/lease）
  - `AES/src/aes/orchestrator.py:475-478`（`issue_grant` 只接受 `ISSUED`）
- **Observed**：
  - `record_result` 將 ticket 與 `task_results.status` 設為 `RESULT_RECORDED`，但仍保留 grant/lease 供 `merge` 使用。
  - grant/lease 到期後，`_require_active_grant_for_ticket` 使 `merge` 永久回 `ACTIVE_GRANT_REQUIRED`；`merge` 自己不呼叫 `_reap_expired`，也沒有續期 API。
  - 下一次 `issue_ticket` 的 `_reap_expired` 只把 `ISSUED/GRANTED` ticket 轉 `EXPIRED`，不處理 `RESULT_RECORDED`；它會釋放 lease、把 grant 轉 `EXPIRED`，但 ticket 仍是 `RESULT_RECORDED`。
  - `issue_ticket` 的 `terminal` 集合不含 `RESULT_RECORDED`，但 `active_tickets` 又跳過 `RESULT_RECORDED`（396），因此該 task 既不完成也不重發；所有 task 都如此時回 `waiting=True, ticket=None`，之後每次呼叫皆重複同一狀態。
- **Expected**：已記錄結果在到期後仍須有明確可完成路徑（例如允許合併到期前已記錄的結果），或明確轉成可重發／待 reconcile 狀態；不得無限 waiting。
- **最小重現（靜態推導）**：
  1. `issue_ticket` → `issue_grant`。
  2. 到期前 `record_result` → ticket/result = `RESULT_RECORDED`。
  3. 將時間推進到 grant/lease `expires_at` 之後。
  4. `merge` → `ACTIVE_GRANT_REQUIRED`；反覆 `issue_ticket` → 第一次 reap 後持續 `waiting=True`。
- **修補建議**：
  - 在 `merge` 對 `task_results.ticket_id`/digest 已驗證且 `recorded_at <= grant.expires_at` 時，允許消費已到期 grant 並執行 merge；或在 `_reap_expired` 將 `RESULT_RECORDED` 轉入明確的 `RECONCILE_REQUIRED` 並提供一次性重發／續辦 API。
  - 同時把 `RESULT_RECORDED` 納入 expiry 狀態機的明確出口，避免 ticket 卡在中間態。

### B2. `CARRIED_FORWARD` 未被視為 terminal，plan revise 後重跑已完成任務（P1）

- **分類**：1) 依賴等待／result 已完成但狀態機不承認
- **位置**：
  - `AES/src/aes/plan_registry.py:371-396`
  - `AES/src/aes/orchestrator.py:386-400`
- **Observed**：
  - `revise_plan` 將所有 unaffected 的舊結果（不論原狀態）插入新 revision，且狀態一律寫成 `CARRIED_FORWARD`。
  - `issue_ticket` 只看 `{"APPLIED","MERGED","ACCEPTED"}`，不把 `CARRIED_FORWARD` 視為完成。於是已完成且未被修訂影響的 task 會在新 revision 被重新發票；依賴它的 task 也會在等待集合中把它視為未完成。
- **Expected**：真正已 terminal 的 unaffected 結果應在新 revision 直接算完成；未 merge／失敗／已失效的結果不應被當成已完成。
- **最小重現（靜態推導）**：
  1. 計畫 `A -> B`，完成 `A`（MERGED）。
  2. `revise_plan` 只修改 `B`；`A` 不受影響，新 revision 的 `task_results[A]` 為 `CARRIED_FORWARD`。
  3. `issue_ticket` 認為 `A` 未完成而重發 `A`；`B` 在 `A` 重跑完成前不會前進。
- **修補建議**：
  - `carried` 只搬運原狀態確實 terminal 的列，保留 terminal 狀態或以獨立欄位記錄 lineage；不要用單一 `CARRIED_FORWARD` 混同 MERGED、RESULT_RECORDED、FAILED、REVISION_INVALIDATED。
  - 若維持 `CARRIED_FORWARD`，`issue_ticket` 僅可將其視為完成當且僅當原狀態為 terminal，並將非 terminal 結果留在可重做狀態。

### B3. DAG 驗證通過但執行順序不拓撲，合法 DAG 會因檔案列序回 `DEPENDENCY_UNMET`（P1）

- **分類**：1) 依賴無法前進
- **位置**：
  - `AES-PA-ASES/src/pa_ases/execution.py:53-66`（只做 cycle DFS，原列序返回）
  - `AES-PA-ASES/src/pa_ases/execution.py:201-213`（strict 依 `dag` 列序逐項檢查）
  - `AES-PA-ASES/src/pa_ases/execution.py:264-266`（non-strict 同樣檢查）
- **Observed**：`read_dag` 的 DFS 僅偵測環及未知依賴，不建立 topological order，最後 `return rows` 保留輸入列序；`Executor.run` 則線性走訪並要求每個 dependency 已在本次 `results` 中為 `APPLIED`。因此合法無環 DAG 若依賴列在前，必然在第一列即失敗。
- **Expected**：合法 DAG 應依拓撲順序執行，或由 scheduler 選取所有 ready 任務後再執行。
- **最小重現（靜態推導）**：DAG 檔列序為 `B(depends_on=A)`、`A`；`read_dag` 通過；`Executor(...).run(dag, ...)` 在 `B` 當下因 `results` 無 `A` 回 `DEPENDENCY_UNMET`。
- **修補建議**：讓 `read_dag` 回傳 DFS postorder 反轉／Kahn topological order，或在 `Executor.run` 以 ready queue 排程；保留 cycle／unknown dependency 驗證。

### B4. `revise_plan` 在 `invalidated=[]` 時不更新 ticket/grant，卻釋放 lease，造成 ACTIVE grant orphan（P1）

- **分類**：2) revise_plan 的 grant/lease 釋放不完整
- **位置**：`AES/src/aes/plan_registry.py:397-431`
- **Observed**：
  - `unaffected_active_tickets`、`untouched_active_grants` 的更新都在 `if affected_list:` 內；`else` 只把回傳計數設 0。
  - 但 `UPDATE lane_leases ... RELEASED` 在分支外執行。
  - 當修訂只改 `change_reason`／任務順序，或所有 task 欄位正規化後不變，`invalidated` 為空：lease 全數 `RELEASED`，舊 grant 仍 `ACTIVE`、舊 ticket 仍 `GRANTED/RESULT_RECORDED`，回傳 `revoked_grants=0, reissue_required_grants=0`。
- **Expected**：任何新 revision 都應把舊 revision 的 ACTIVE ticket/grant 轉入明確非 ACTIVE 狀態，且 grant 與 lease 狀態不得分叉。
- **最小重現（靜態推導）**：既有 GRANTED ticket + ACTIVE grant/lease；以相同 task spec、不同 `change_reason` 呼叫 `revise_plan`；完成後 lease=`RELEASED`、grant 仍=`ACTIVE`、ticket 未進 `REISSUE_REQUIRED`。
- **修補建議**：移除 `if affected_list` 對舊 ticket/grant 清理的門控；以 `plan_revision < new_rev_no` 更新所有舊 ACTIVE grant（`REISSUE_REQUIRED` 或 `REVOKED`）及 ticket，再統一釋放 lease；空 `affected_list` 可用不含 `IN (...)` 的 SQL。

### B5. MISSION scope `verify_accept` 進入 terminal ACCEPTED 時不釋放 active grants/leases（P1）

- **分類**：2) accept 路徑的 lease/grant 洩漏
- **位置**：`AES/src/aes/orchestrator.py:1225-1248`；另見 `307-325, 372-378, 471-491`
- **Observed**：
  - `verify_accept` 在 `scope == "MISSION"` 時只把 `mission_states`/`missions` 設為 `ACCEPTED`，未更新 `execution_grants`、`lane_leases`、`dispatch_tickets`，也沒有先檢查不得有 active grant/lease。
  - terminal 後，`issue_ticket`、`issue_grant` 先被 `_require_mission_open` 阻擋，永遠到不了 `_reap_expired`；因此若有 active grant/lease，其 DB 狀態可長期保持 ACTIVE。
  - `issue_grant` 的 lane 衝突查詢（492-496）不篩 mission；lease 尚未到期的 orphan 亦可暫時阻擋同 lane 的新 mission。
- **Expected**：MISSION acceptance 應拒絕仍有 active execution，或在同一交易內 consume/revoke grants、release leases、終止相關 tickets。
- **最小重現（靜態推導）**：mission 有 active ticket/grant/lease 時，用合法 MISSION `acceptance` 呼叫 `verify_accept`；回傳 accepted/terminal，但三張表仍 ACTIVE；後續 `issue_ticket` 只回 `MISSION_ACCEPTED` 而不 reap。
- **修補建議**：在 `verify_accept` 的 MISSION terminal transaction 加入：若存在 ACTIVE grant/lease 則拒絕，或原子更新 grants 為 `REVOKED/CONSUMED`、leases 為 `RELEASED`、tickets 為適當 terminal，並 bump revision。

### B6. `begin_effect` 接受 caller 的 `scope` 但完全未驗證；可繞過 effect idempotency 產生重複 effect（P1）

- **分類**：3) scope 比對不一致／effect 身分可被 caller 操控
- **位置**：
  - `AES/src/aes/effects_v2.py:48-73`（`_validate_grant_lease`；參數 `scope` 未使用）
  - `AES/src/aes/effects_v2.py:96-114`（`begin_effect` 把 caller `scope` 傳入 identity 與 validator）
- **Observed**：`effect_id_for` 把 caller 提供的 normalized `scope` 納入 hash（25-28），但 `_validate_grant_lease` 只檢查 `target` 是否落在 grant 的 `write_scope`，不檢查 `scope` 是否存在、是否包含 target、是否等於 task/grant scope。相同 grant/lease 與相同 target/op/input，只要換一個仍在 grant 下的 `scope` 字串，就得到不同 `effect_id`；若 `scope` 只是可任意標記的 namespace，同一實際操作可並行建立多個 `IN_FLIGHT` attempt。
- **Expected**：`scope` 應正規化後受 grant/task 約束，或直接由 grant/task 推導；同一 grant 下相同 target/op/input 不得因 caller 換 scope 而改變 effect 身分。
- **最小重現（靜態推導）**：
  1. 取得合法 grant，`write_scope=["src"]`, lease active。
  2. `begin_effect(scope="src", target="src/a", ...)` → `effect_id=E1`。
  3. 立即以相同參數但 `scope="src/sub"`（或 `scope="other"`）呼叫 → `target` 仍在 grant 內、validator 不讀 `scope`，`effect_id=E2`，成功插入第二個 `IN_FLIGHT`。
- **修補建議**：驗證 `_normalize_scope(scope)` 與 grant/task canonical scope 的歸屬（至少要求 `scope` 覆蓋 target 且落在 grant scope）；更佳是不讓 caller 自選 identity scope，直接由受驗證的 grant/task scope 推導。

### B7. `issue_grant` 與 `attempt_id_for` 的 round 綁定不一致，且未驗證 attempt 屬於該 grant（P1）

- **分類**：3) `attempt_id_for`／grant 綁定不一致
- **位置**：
  - `AES/src/aes/orchestrator.py:509-510`（issue_grant 硬編碼 round=`1`）
  - `AES/src/aes/effects_v2.py:31-39`（`attempt_id_for` 接受 `round_no=1..3`）
  - `AES/src/aes/effects_v2.py:104-114`（begin_effect 使用 caller `round_no`，validator 不比對 `attempt_id`）
- **Observed**：grant 建立時的 `attempt_id = sha256("{plan_revision}|1|{lane_id}|{nonce}")`；但 `begin_effect` 可用 `round_no=2/3` 產生不同 `attempt_id`，且 `_validate_grant_lease` 只比較 mission/goal/plan/lane/lease，不比較 attempt。same grant 可用於未由 grant 綁定的 attempt id。
- **Expected**：單一 grant 的 attempt 必須等於 grant 所綁定的 attempt_id；若第 2/3 round 合法，必須先有對應的新 grant 或明確定義 round 授權，而不是讓 caller 任意改。
- **最小重現（靜態推導）**：對 round=1 發出的 grant 呼叫 `begin_effect(..., round_no=2)`；產生 `attempt_id_for(...,2,...)`，通過 validator，與 `grant.attempt_id` 不同。
- **修補建議**：`begin_effect` 計算 `attempt_id` 後檢查 `attempt_id == grow["attempt_id"]`；若需多 round，於 `issue_grant` 明確帶入並驗證 round，不可硬編碼 `1`。

### B8. Plan task scope 正規化未排序／去重，等價 scope 會被誤判為 task 變更並撤銷工作（P1）

- **分類**：3) scope 正規化不一致
- **位置**：
  - `AES/src/aes/plan_registry.py:27-40`（只 normalize，未 sort/set）
  - `AES/src/aes/plan_registry.py:294-305`（以 list 值比較判定 changed）
  - 對照 `AES/src/aes/orchestrator.py:59-76`（ticket/grant 路徑會 `sorted(set(out))`）
- **Observed**：`_normalize_scope_list` 保留順序與重複；`_changed_task_fields` 用 `old.get(k) != new.get(k)`。因此 `["src","tests"]` 與 `["TESTS\\","./src"]` normalize 後集合相同但 list 不同，`_invalidated_tasks` 會把 task 與下游全部視為 changed，導致 result invalidated、ticket/grant revoked、lease released；重複成員亦然。
- **Expected**：write_scope 是集合語意，大小寫／斜線／`.`／順序／重複不應造成 invalidation。
- **最小重現（靜態推導）**：舊 task `write_scope=["src","tests"]`；修訂提供 `write_scope=["TESTS\\","./src"]`；兩者 canonical set 相同，但 `_changed_task_fields` 為 True，整條下游被 invalidated。
- **修補建議**：`_normalize_scope_list` 回傳 `sorted(set(normalized))`，所有 scope 集合比較統一用此 canonical form。

## Advisory

### A1. `execution.py` 的 `effect_key` 未使用同一路徑正規化（Advisory）

- **位置**：`AES-PA-ASES/src/pa_ases/execution.py:364-365`；對照 `AES/src/aes/effects_v2.py:23-28`
- **Observed**：`effect_key(scope, task_id, input_digest)` 直接串 raw `scope`；`"SRC\\A"` 與 `"src/a"` 在 `effect_id_for`／grant 端等價，但在此產生不同 key。
- **影響**：目前 `Executor.run` 的 checkpoint 重用主要看 `input_digest`/status，未直接拿 key 比對，因此屬跨元件識別不一致風險；若未來以 key 去重或對帳，會把同一 effect 當成不同。
- **建議**：套用共用 `_normalize_scope`，或明定此 `scope` 是純 namespace 並改名為 `namespace`。

### A2. 到期清理是 lazy，且 accept/stop 前的呼叫順序會讓 terminal mission 內的 expired rows 永不清（Advisory／部分已由 B5 覆蓋）

- **位置**：`AES/src/aes/orchestrator.py:329-349, 372-378, 471-491`
- **Observed**：`_reap_expired` 僅由 `issue_ticket`、`issue_grant` 呼叫；`record_result`、`record_event`、`verify_grant` 只做時間比較或直接報錯，不落狀態。
- **影響**：非 terminal mission 最晚下一次 issue 會清掉；但 MISSION ACCEPTED 後入口先被 `_require_mission_open` 攔截，reaper 永不執行（與 B5 同源）。
- **建議**：把 expiry reaper 提升為獨立 maintenance/transaction 入口，terminal transition 先清理或直接在同交易釋放。

### A3. `revise_plan` 會把 unaffected 的舊 `MERGED`／`EXPIRED`／`STOPPED` ticket 改寫成 `REISSUE_REQUIRED`

- **位置**：`AES/src/aes/plan_registry.py:412-416`
- **Observed**：條件是 `state NOT IN ('DONE','REJECTED','REVOKED','REISSUE_REQUIRED')`，未排除 `MERGED`、`EXPIRED`、`STOPPED`，故會覆寫非 ACTIVE 的歷史狀態。
- **影響**：不直接阻塞新 revision，但破壞 ticket 審計狀態及冪等歷史。
- **建議**：只更新真正的在途狀態（如 `ISSUED/GRANTED/RESULT_RECORDED`），不要重寫 terminal ticket。

### A4. `read_dag` 的 `depends_on` 未 trim（Advisory）

- **位置**：`AES-PA-ASES/src/pa_ases/execution.py:37, 46-49`
- **Observed**：`, ` 分隔後未 strip；`"A, B"` 會把 `" B"` 當未知 task id。
- **建議**：split 後逐項 `strip()` 並忽略空值，與其他 plan 路徑一致。

## 已檢查但未確認之項目

- **Cycle／未知依賴**：`orchestration.py:553-575` 對 self-dependency、未知 dep、Kahn cycle 有阻擋；`plan_registry.py:70-110` 的 import/revise 及 `execution.py:46-65` 的 DAG reader 都經過驗證。正常入口無法把 cycle 寫入 plan；B3 是合法拓撲 DAG 的執行順序問題，不是 cycle 漏檢。
- **大小寫／路徑基本正規化**：`orchestration.py:450-469` 的 `_normalize_scope` 已做 trim、反斜線轉正斜線、`casefold()`、移除空段／`.`、拒絕 `..`／絕對路徑；`_scope_covers`（`orchestrator.py:79-83`）與 `effect_id_for`／grant target coverage（`effects_v2.py:25-27,68-73`）在這幾種基本輸入上規則一致。確認缺口是 B6（scope 未受驗證）、B8（未 set-canonical）及 A1（effect_key 未 normalize）。
- **正常 merge／stop 路徑**：`merge`（`orchestrator.py:948-959`）會將 ticket 轉 MERGED、grant 轉 CONSUMED、release leases；`stop`（`orchestrator.py:1254-1275`）會 revoke active grants 並 release active leases。`record_result` 保留 lease 是為了後續 merge 所需，本身不是洩漏；問題在 B1 到期後無出口。
- **RoundGuard effect 狀態**：`round_guard.py:447-522` 的 complete/unknown/reconcile/retry 只管理 `effects` 表，不持有 lane lease，無直接 lease 洩漏；same effect 的 UNKNOWN 會阻擋重送，reconcile 後才可續行。跨元件身分問題見 B6/B7。
