# GOAL — CKRS v0.4.0 Evidence-Governed Adaptive Research

## 目標

在現版 CKRS v0.3.0 的正確基礎上，讓「簡單研究 Prompt」也能穩定產出比原生 Codex 更完整、更可回查、成本受控的研究成果：

- Windows 長路徑／大型授權資料夾搜尋不再因命令列長度失敗；
- `brief`、QueryLedger 與研究 skill 不再產生誤導性預算／`LIMITED`／最小摩擦訊號；
- 新增 `quick / standard / exhaustive` 模式及相應交付 manifest，讓簡單 Prompt 可自動得到足夠深、可審計的研究包；
- 保持既有 citation／locator／evidence／source-as-data／native subagent／no-self-sign 邊界；
- 以真實測試、A/B 驗證、fresh-context review、RCA 與回歸後，把升級分支和證據推上 GitHub；
- 不改 v0.3.0 tag、不重寫 v2 凍結證據、不自簽正式 release；正式升格由 Owner 決定。

## 成功判準

1. 全量產品測試通過，且新增回歸涵蓋長路徑、budget schema、QueryLedger schema、模式 manifest。
2. 一個簡單研究 Prompt 在受測任務中產生 `exhaustive` 必要證據包，不全堆成單一薄報告。
3. 已知 `[WinError 206]` 重現轉為 PASS。
4. 無破壞性副作用、無憑證入庫、無凍結證據被改。
5. 工作分支／commit／證據已推送到使用者授權的 GitHub repo。

## 邊界

本 Goal 只定義成果與完成條件；任務次序、寫域、驗收命令在 Exec Plan 管理，不重複治理內容。
