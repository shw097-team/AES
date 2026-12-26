# PLAN｜JIT × HARNESS × LOOP × 動態 DAG

**Goal**：`G-AES-CONVERGENCE-LINK-OPT-20261226`  
**Plan ID**：`P-AES-CL-20261226-R1`  
**Mode**：研究與規劃；分支／lane 唯讀，主代理唯一寫者；新事實可追加 DAG 節點或修訂優先序，但不刪除已驗證證據。

| 階段 | 節點 | 內容 | 依賴 | Gate／產物 |
|---|---|---|---|---|
| P0 | N00 | Goal/PLAN/TASKS、插件掛載、AES doctor/版本、subject 快照與範圍鎖定 | — | `control/`、`evidence/toolchain/` |
| P1 | N01 | 並行啟動 L1 SESSION 實況、L2 源碼鏈路、L3 鑑定逐項反查、L4 外部新鮮資料 | N00 | `lanes/L*/`、39 分鐘內回收或標 INSUFFICIENT |
| P1 | N02 | 主代理獨立核對關鍵數字、source hashes、活躍並行 writer 邊界 | N00 | `evidence/verification/` |
| P2 | N03 | 12 問題／12 建議的因果 RCA、5 Whys、證據分級、反證與不確定性 | N01,N02 | `deliverables/RCA_MATRIX.json`、`RCA.md` |
| P2 | N04 | 外部實務↔本地架構↔原意/痛點三方交叉比對與可移植性判斷 | N01 | `deliverables/TRIANGULATION.md`、`SOURCES.json` |
| P3 | N05 | 收斂工作包與契約：WP-00..WP-10、REQ/AC、資料模型、失效傳播演算法、gate policy | N03,N04 | `deliverables/UPGRADE_BACKLOG.json`、`ARCHITECTURE_CONTRACT.md` |
| P3 | N06 | 可執行 DAG、成本／效益、風險、rollout、停止與回復、Owner 決策 | N05 | `deliverables/EXECUTION_DAG.json`、`ROADMAP.md` |
| P4 | N07 | 本機可驗證原型：manifest/gate 模擬、歷史洞回放設計、validator 唯讀檢查、契約一致性測試 | N05 | `scripts/`、`evidence/harness/` |
| P4 | N08 | Fresh-context 獨立審查草案與證據；所有 blocking 修正後再封存 | N03–N07 | `deliverables/INDEPENDENT_REVIEW.md`、`evidence/review/` |
| P5 | N09 | 整合報告、manifest、secret scan、remote push/readback、closeout/handoff | N08 | 最終交付與遠端收據 |

## JIT / LOOP / HARNESS 規則

- **JIT**：每個節點只帶任務必要上下文；lane 回傳結構化摘要、命令、行號、digest，不搬整份 rollout。
- **LOOP**：每輪先讀 gate 結果再選下一個 READY 節點；同一 finding 家族連續 2 輪未收斂即強制 RCA／策略升級，不無界重試。
- **HARNESS**：固定收集 toolchain 收據、檔案 hash、測試／驗證 exit code、證據等級、時間、以及「未跑／不可驗」清單。
- **動態 DAG**：`control/dag.json` 是機器可讀排程；發現新問題時 append-only 新節點或修訂邊，並保留 revision 記錄。
- **唯一寫者**：主代理寫 `research/aes-convergence-link-optimization-2026-12-26/`；子代理只回傳／寫自己 lane。並行施工中的 `AES/` 不寫。

