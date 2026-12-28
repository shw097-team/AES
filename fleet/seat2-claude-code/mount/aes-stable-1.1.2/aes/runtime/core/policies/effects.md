# AES 效果、輪次與恢復契約（v0.5.0）

1. **三輪上限**：一次 logical goal 最多 3 個 L3 delivery rounds；穩定 64-hex `goal_key` 必填；新 mission/binding alias 重用同 key 被拒；ACCEPTED early stop 且需 digest/evidence（vNext 需完整 `AcceptanceReceipt`）；第 3 輪 FAILED → `EXHAUSTED` terminal；resume/rename/replan 不得重置。
2. **穩定 effect identity**：現行 `effect_id` 綁穩定邏輯操作與語意輸入、不含易變 plan/lane/attempt；`attempt_id` 分離。R2-P5 公式：`effect_id=sha256(scope|goal_digest|logical_operation|target|semantic_input_digest)`、`attempt_id=sha256(plan_revision|round|lane|nonce)`，已於 v0.5.0/r6 實作並本地測試。
3. **狀態**：`NEW/IN_FLIGHT → APPLIED | UNKNOWN | NOT_APPLIED`；APPLIED 冪等；UNKNOWN 阻塞並要求 reconcile（非空 evidence）；`NOT_APPLIED` 最多一次真正重試，第二次 `RETRY_EXHAUSTED`。
4. **Grant／lease（R2-P3 已實作並本地測試）**：AES 是唯一決策權威；PA strict execute 每次啟動/task/effect 前 `verify-grant`；DENY／過期／撤銷／錯 scope／state 不可讀 → exit 2、零效果、零 checkpoint；PA 不自發 lease/retry/reconcile；effect 後 commit 前崩潰 → UNKNOWN 封鎖，只明確 NOT_APPLIED 一次新 attempt；兩 store 不一致 HOLD。
5. **每根因最多兩策略**：同 mission/root cause 最多兩個 distinct strategies；第三個拒。
6. **狀態權威**：AES 單一 SQLite state db（現行 missions/goal_bindings/rounds/strategies/effects/activations）；R2-P1 migration 的 plans/grants/leases/delegations/events 等已於 v0.5.0/r6 實作並本地測試（additive tables、legacy route 保留）；本機鎖不是安全邊界，production receiver fencing/時鐘待外部。
7. **預算與 no-progress**：缺 host telemetry 為 `UNKNOWN`/null，不補 0；只有真 host source 才可標 enforced；no-progress 檢查 artifact delta／重複 tool+args，達上限停並保留 partial（R2-P5 已實作並本地測試）。
8. **禁止**：改 expected/Oracle、偽造 telemetry/host raw/child ID/worktree、把 APPLIED 當業務成品、把 Python thread／順序腳本當 native 並行、把缺失計費當 0。
