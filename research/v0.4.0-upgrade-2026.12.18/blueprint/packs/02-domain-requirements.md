# PACK02 · 領域與需求索引（CKRS-V040-UPGRADE）

本檔只索引唯一 OpenSpec delta；不另立行為規格。

- REQ-01 — 大型授權資料夾在 Windows 長路徑下可用精確搜尋，無 WinError 206，結果等價且保留來源定位。
- REQ-02 — QueryLedger 明確區分操作狀態、檢索模式與 scope 限制；支援 summary-first 與完整 findings artifact，兼顧 legacy 相容。
- REQ-03 — brief 支援 quick/standard/exhaustive 模式、deliverable manifest、嚴格 budget key 與 advisory/enforced 標示，不顯示誤導的 used=0 強制假象。
- REQ-04 — research skill 移除單獨 least-friction 錨定；簡單長篇研究 prompt 在 exhaustive 模式可得到必要證據包與 reverse audit，不只輸出薄報告。
- REQ-05 — 保留 source-as-data、U1、file boundary、native subagent、單一 writer、citation、no-self-sign 與 v2 frozen evidence 邊界。
- REQ-06 — 產品完整測試、針對長路徑/budget/mode/ledger 的回歸、真入口實跑與 fresh-context review 完成；失敗走 RCA/修補/回歸。
- REQ-07 — 在不改 v0.3.0 tag/v2 evidence 下建立候選 v0.4.0 分支，完成隔離打包/安裝/讀回/LKG rollback 證據。
- REQ-08 — 去敏、secret/path scan 後推送分支、commit 與證據至授權 repo，使用憑證但不入庫、不輸出 secrets。

## 領域概念

- **ResearchMode**：quick/standard/exhaustive 三種由 brief 決定的研究深度與交付契約。
- **DeliverableManifest**：由模式決定必須產出的研究檔/章節/證據/審計項目。
- **BudgetProjection**：brief 的規劃預算顯示，不等於已強制的持久化 ledger。
- **BudgetEnforcement**：ADVISORY 或 HOST_ENFORCED，讓使用者知道上限是否真的會被拒絕。
- **OperationStatus**：SUCCESS/PARTIAL/ERROR，與檢索模式及 scope 限制分離。
- **SummaryFirst**：預設回傳有界摘要/參照，完整 findings 寫至 artifact，避免 context 膨脹。
