# 效果、授權與失敗

1. **單一 Writer**：同時間只有一個可寫 executor；`current.json` 指向唯一 active bundle。
2. **Effect key**：`sha256(scope|task|input_digest)`；同 key 同 payload 只做一次。
3. **三態**：明確未發生 → `NOT_APPLIED`；讀回成功 → `APPLIED`；timeout/未知 → `UNKNOWN`，停止該效果並 reconcile。
4. **重試**：同根因最多兩種策略；第二次仍失敗 → 保存 raw 與 checkpoint，HOLD。
5. **資源**：額外費用 0；任務數/秒數上限由 Budget 強制；耗盡即停，不重置。
6. **禁區**：真外寫、公開、付費、憑證輪替、信任根變更一律預設拒絕。
