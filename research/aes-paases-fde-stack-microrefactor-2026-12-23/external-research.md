# AES-PA-ASES FDE Stack 微重構 — 2026-11-01 至 2026-12-23 外部研究（增量）

> 承接前 3 回合 external-research 與本輪主計劃 §3（WEB-F01–F14）。本檔只整理原生 `web_search` 所 surfacing 的近期來源與附件 cited sources，屬 `SEARCH_SURFACED + ATTACHMENT_CITED`；未直接 U1 GET 全文/bytes hash、未做本地復現。所有品質/成本數字是他組實驗，不是 AES/Flash/FDE 實測。

## 1. 近期研究（2026-11-01 後）

| 日期 | 來源 | 摘要事實 | 對 FDE Stack 的裁決 |
|---|---|---|---|
| 2026-12 | **When Does Feedback Help?** — https://arxiv.org/abs/2612.02313 | 測試時 feedback 對較小 CV 任務有幫助，但較難 CyberGym/SWE 任務中 feedback 常只改動嘗試、較少超過最佳獨立樣本；研究強調 weak verifiers 與預算配置 | **SUPPORT** bounded feedback、early stop、同 Oracle 重跑、有效 verifier；**REJECT** 無限 retry／多輪必勝假設 |
| 2026-12-01 (v4) | **From Verification Failures to Reusable Guidance** — https://arxiv.org/abs/2609.39022v4 | 將驗證失敗轉為可重用 pre-task guidance 的程式合成流程；初版於 2026-09，v4 更新於時間窗 | **SUPPORT** 有界修復經驗與 fail-to-guidance；**LIMITED** proof-assistant 設定，非通用 FDE/AES 實證 |
| 2026-12 | **When Passing Checks Do Not Establish Completion** — https://arxiv.org/abs/2611.22835v2 | 即使觀察正確，也不能單因部分 check 就推導 task completion；需檢查範圍、適用性、授權與所要求操作是否真的完成 | **SUPPORT** Deliver 真入口、received/exact case、AES Grant scope、abnormal/trap；**REJECT** passing pytest/部分 checks = 完成 |
| 2026-11 | **BOBA** — https://arxiv.org/abs/2611.02207v1 | GUI agent 的後訓練；把 general UI knowledge 與 device-specific interaction 解耦；作者報告 compact model 可大幅縮小 | **背景**：不外推到 FDE/Assure；UI E2E 只因 domain/consumer 缺口才候選 |
| 2026-12 | **Rethinking Mutation Testing for the LLM Era** — https://arxiv.org/abs/2612.16085 | search 摘要指向以規格文字 mutation 測 generated tests 是否抓到違反 spec 的變異 | **SUPPORT** Assure negative/spec-derived oracle；**LIMITED** 尚未本地驗 / 全文未讀 |
| 2026-11 / 12 | **Thoughtworks Technology Radar Vol.35** — https://www.thoughtworks.com/technology-radar/2026/11/ | AI-assisted coding、trust gap、verification/guardrails 之企業觀察；具體報告版本以原文為準 | **SUPPORT** 審核、需求驗證與治理的重要；非 AES benchmark |
| 2026-11-04 | OpenSpec Radar Trial — https://www.thoughtworks.com/en-de/radar/tools/openspec | OpenSpec 升至 Trial，支持既有 codebase 的行為規格與 delta | **KEEP** OpenSpec 2.4.1；不新增第二 SSOT |
| 2026-12-08 | AWS SpecLens production case — https://aws.amazon.com/blogs/migration-and-modernization/agentic-validation-for-specification-driven-development-with-a-production-case-study/ | 以規格衍生 verification、注入缺陷與 validator 評測 | **SUPPORT** 精確 Oracle/negative；**REJECT** 單案例當 FDE 成效證明 |

## 2. 背景（時間窗外，不列 11-01 後新證據）
- **HarnessTax** arXiv 2612.05657（前回合；2026-12-03 在窗內，已在先前回合）支持 thin harness；**SpecEngineeringBench** arXiv 2611.32973 與 **LLM Wiki vs Raw** arXiv 2612.35420 支持 raw oracle/negative、不可全量上下文。
- **背景方向**：前回合持續追蹤 recoverable sandbox／checkpoint-rollback／acknowledgment ordering（如 Crab arXiv 2604.28138 等，依前回合搜尋摘要；未在本輪重抓全文）。此類工作多早於 2026-11-01 或只為摘要級資料，只作設計參考，不引作時間窗內新證。
- **TestSuiteBench** 2610.13065（2026-10）、**The Testing Gap** 2601.02454（2026-01）：LLM-generated regression tests 的缺陷覆蓋是難題；FDE 不依賴單一模型自評，需 independent Oracle。
- 既有 **OpenSpec/Spec Kit**、GitHub Secure Use、OpenSSF Scorecard、SLSA provenance、Playwright/Hypothesis/Schemathesis 等：只在必要 domain/consumer 與授權下 JIT；不因熱度強制安裝。

## 3. 反證與禁止外推
1. **Feedback loop 非免費**：When Does Feedback Help? 顯示難題上 repeated feedback 不常超過 best independent sample；FDE 的三輪／同根因兩策略必須保持，不能改多輪「再試一次」或忽略 weak verifier。
2. **Passing checks ≠ completion**：When Passing Checks Do Not Establish Completion 直接反對以局部 pytest/summary/微少 check 宣稱整棧完成；FDE 的 FSAR/A9/TRUE entry readback 必須存在。
3. **Verification failures → guidance 不能取代 raw**：Reusable guidance 只是一種 Prefab 候選；無跨域負例、version/expiry、real consumer、rollback 不得升 qualified。
4. **SDD/安全分數不是品質證明**：SpecLens/OpenSpec/Scorecard/Actions pin 只能支持可驗證性、delta、least privilege 方向；不能說 FDE 或專案已通過、不可自動改 required check。
5. **所有近期論文沒有 AES/Flash/FDE 的 E0–E3 配對、真 host、同 task/model/budget/held-out**；所有效能/成本改善為 `NOT_MEASURED`，CEE 只能 `DESCRIPTIVE_ONLY`、缺測 `null`。

## 4. 綜合建議
- **ADOPT**：thin harness、bounded repair、independent verifier、real entrypoint/completion check、spec-derived negative/mutation tests、同 Oracle 的 RED→GREEN、stage admission 綁 subject/scope。
- **HOLD**：把 feedback/guidance 自動升 Skills、以少數 checks 宣稱任務完成、以專業 agent 量表/評測拿來當 FDE 產品比較、以 security score 當語義證明。
- **證據邊界**：全部 `SUPPORT` 或背景，不是 `DIRECT_U1/VERIFIED`；FDE 工程 gate/CR 仍以本地 raw、同 subject、真 consumer、獨立 review 為準。
