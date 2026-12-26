# PLAN｜AES Owner 政策包研究與升級規劃

**Goal**：`G-AES-OWNER-POLICY-PACK-20261226`｜**Plan**：`P-AES-PP-20261226-R1`｜**Loop**：JIT orchestration × HARNESS × LOOP × dynamic DAG

> 每一階段都是同一個全量 LOOP 的波次，不得把任一階段當最終分母。依賴由 `control/dag.json` 表達，狀態由 `evidence/jit-orchestration-state.json` 記錄。

| 階段 | 任務 | 依賴 | 退出／證據 |
|---|---|---|---|
| O0 | Goal/PLAN/TASKS、授權範圍、工具鏈掛載（AES doctor/version、CKRS version） | 無 | `GOAL.md`, `PLAN.md`, `TASKS.md`, `evidence/toolchain/` |
| O1 | 快照：AES/CKRS/r21 candidate/收斂研究 HANDOFF 之 digest；確認 active writer 與 main HEAD | O0 | `evidence/snapshot/` |
| O2 | 多子代理並行四 lane：程式碼政策接面、收斂研究整合、窗口內外部研究、Owner 決策卡 | O1 | `lanes/L1..L4/` |
| O3 | 主代理交叉比對、鑑定分級、修正研究裁決；整合收斂研究（G0–G4 / JIT 三要素 / WPs） | O2 | `evidence/verification/claims.json` |
| O4 | 政策包 v0.2 草案：封閉 schema + 決策類別 + 五件內容層建議預設 + amendment/receipts | O3 | `deliverables/.../policy_pack.v0.2.draft.json`, `POLICY_PACK_DRAFT.md` |
| O5 | 參考 PDP 原型、schema 驗證、測試向量與 Mutation/negative 測試 | O4 | `prototype/`, `evidence/prototype/` |
| O6 | 整合藍圖：AES 接面 map、r21+ 介面需求、WP 對映、衝突清單、ROADMAP | O3–O5 | `INTEGRATION_MAP.md`, `UPGRADE_BACKLOG.json` |
| O7 | 主報告、Owner 白話摘要、來源分級、限制 | O4–O6 | `research-report.md`, `OWNER_SUMMARY.md`, `SOURCES.json` |
| O8 | Fresh 子代理獨立審查（唯讀、fresh context），blocking 修補至 0 | O7 | `evidence/review/` |
| O9 | Manifest、secret scan、遠端推送、remote readback、CLOSEOUT/HANDOFF | O8 | `MANIFEST.json`, `SECRET-SCAN.json`, `REMOTE-READBACK.json`, `CLOSEOUT.md`, `HANDOFF.md` |

## Stop / degrade 規則（JIT Stopping）

- 任何子代理回報 `BLOCKED`／證據不足 → 標 `INSUFFICIENT` 或 `NO_MATCH_AFTER_CUTOFF`，不以推測補洞。
- 外部搜尋額度耗盡 → 以已保存的實際結果為限，其餘標未查，不述成已核實。
- 任一產物含憑證值或絕對憑證路徑 → 立即停止推送、移除並重掃。
- 審查有 blocking → 修正後重跑受影響 oracle；family 第 2 次重現 → RCA＋改策略，不逐例補。
- 任何改動碰到 AES/CKRS/PA tracked bytes → 停止並還原（本研究禁止）。
