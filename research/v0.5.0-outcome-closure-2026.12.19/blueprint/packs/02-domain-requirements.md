# PACK02 · 領域與需求索引（CKRS-V050-OUTCOME-CLOSURE）

本檔只索引唯一 OpenSpec delta；不另立行為規格。

- REQ-01 — 新增 report-audit CLI：讀 brief OutcomeContract 與 canonical report，檢查 requested_dimensions 覆蓋、locator 計數、來源文件 inventory 覆蓋，並可驗證顯式 file:line 定位。
- REQ-02 — brief OutcomeContract 增加 coverage_obligations 與 audit_thresholds，支援長文/多來源任務的維度、後續版本與反證覆蓋要求。
- REQ-03 — report-audit 提供 strict-coverage 模式；缺失維度、locator 不足、來源覆蓋不足回傳明確 errors/warnings，供 JIT O4/O8 觸發 gap 或阻止 COMPLETE。
- REQ-04 — 更新 research Skill 為精簡可執行流程：最終前跑 report-audit，以 warnings/gaps 觸發再讀；主報告避免工具流程敘述，方法/帳本移至附件。
- REQ-05 — 保留 v0.4.1 adaptive/OutcomeContract/JIT/evidence/search/manifest 全部行為；既有 101 tests 全綠，新功能新增可重現測試。
- REQ-06 — 更新 plugin version 為 0.5.0、OpenSpec delta、README 與候選狀態；plugin tree digest / aggregate 契約一致。
- REQ-07 — 完成 AMBP compile/self-check/import、獨立 review、打包安裝/LKG rollback 與 GitHub branch push，不改 v0.3.0/v0.4.1 凍結證據。
- REQ-08 — v0.5 模型 A/B 若需 HQMCF 資料外送，保留授權邊界；未經確認不得把 v0.4.1 A/B 結果當成 v0.5 結果。

## 領域概念

- **ReportAudit**：對 canonical report 的維度、定位與來源覆蓋做確定性審計，不是語意真值裁判。
- **CoverageObligation**：brief 要求報告覆蓋的維度、來源 inventory 與後續/反證檢查項目。
- **SourceCoverage**：報告文字引用到的授權來源檔數 / 來源 inventory 檔數，用於提示漏讀而非自動證明正確。
- **StrictCoverage**：明確 opt-in 的 report-audit 模式，來源覆蓋或 locator 未達門檻即 fail-closed。
