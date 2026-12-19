# AES 效果、輪次與恢復契約

1. **三輪上限**：一次 logical goal 最多 3 個 L3 delivery rounds；穩定 64-hex `goal_key` 必填，新 mission/binding alias 重用同 key 被拒；ACCEPTED 必附 acceptance_digest/evidence_ref 並 early stop；第 3 輪 FAILED → `EXHAUSTED` terminal；resume/rename/重開 session 不得重置。
2. **穩定 effect identity**：`effect_id` 綁穩定邏輯操作與語意輸入（不含易變 plan/lane/attempt）；`attempt_id` 才含 round/plan_revision/lane/nonce。
3. **狀態**：`NEW/IN_FLIGHT → APPLIED | UNKNOWN | NOT_APPLIED`；APPLIED 冪等重用；UNKNOWN 阻塞並要求 reconcile（需非空 evidence）；`NOT_APPLIED` 最多允許一次真正重試，第二次仍 NOT_APPLIED → `RETRY_EXHAUSTED`。
4. **每根因最多兩策略**：同 mission 同 root_cause 最多兩個 distinct strategies；第三個拒。
5. **狀態權威**：AES v0.4.0 用單一 SQLite state db（missions/goal_bindings/rounds/strategies/effects/activations）原子交易；本機鎖不是安全邊界，production receiver fencing/受信時鐘仍待外部。
6. **禁止**：改 expected/Oracle、偽造 telemetry、把 `APPLIED` 當業務成品、把 Python thread 當原生子代理、把缺失計費當 0。
