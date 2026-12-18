# CKRS v0.4.1/v0.5 Exec Plan（輕薄版）

## 原則
- 原生 Goal 管結果與停止條件；Exec Plan 只管可執行依賴、寫入範圍與驗證接縫，避免重複內容。
- 單一 canonical writer：主代理。子代理唯讀候選，不寫同一檔。
- JIT + 動態 DAG：只建立必要節點；以結果、缺口與預算觸發補讀／驗證，不預造固定證據包。
- 先 RED 後 GREEN；每階段以真實入口與 raw 證據驗證。

## 任務清單（初始 DAG）
| ID | 任務 | 依賴 | 主要寫入 | 驗證 |
|---|---|---|---|---|
| T01 | 基線盤點：v0.4.0 worktree、既有 RCA、產品入口、測試與 AMBP 規範 | — | 本目錄 | 真實版本／git／測試基線 |
| T02 | 用 CKRS + Blueprint Compiler 編譯 v0.4.1 AMBP 四 PACK + dag.tsv，自檢 digest | T01 | ambp/ | bundle 驗證器／手動 digest 重算 |
| T03 | v0.4.1 P0：adaptive 預設、OutcomeContract、單一主報告、觸發式 challenge／四軸證據、lazy ledger、單一真相源 | T02 | 隔離 worktree 候選 | 新增失敗測試→修正→全量回歸 |
| T04 | v0.4.2：Outcome-Driven JIT 動態 DAG O0–O8、預算守門、coverage gap 再讀、subagent fanout | T03 | 同候選 worktree | 單元／整合／fixture 實跑 |
| T05 | 獨立子代理審查與 RCA 循環：代碼、契約、失敗案例、UX 成本 | T03,T04 | 唯讀報告→主代理修補 | 問題關閉或登錄未解 |
| T06 | A/B 準備：固定 prompts、隔離 cwd/plugin mount、盲評 rubric、baseline/candidate 包 | T04,T05 | eval/ | 執行前 protocol digest 凍結 |
| T07 | 實跑 Native vs v0.4.0 heavy vs 新候選（先 dev；達標後正式矩陣） | T06 | eval/ | 實際 telemetry、blind judge、成本比值 |
| T08 | 未達標則 RCA→修補→回歸；達標或完成必要迭代 | T07 | 候選／報告 | 同 Oracle 回歸 |
| T09 | 文件、證據、分支推送 GitHub；誠實註明候選／未證範圍 | T08 | CKRS repo branch | git push/readback、憑證不洩漏 |

## 停止條件
- 達成目標且驗收全綠；或
- 經完整 RCA 與可重現證據證明無法在授權／預算內達標，保留最佳可回退候選與未解清單，絕不偽造成功。
