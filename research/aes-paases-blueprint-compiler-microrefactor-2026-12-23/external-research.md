# AES-PA-ASES Blueprint Compiler 微重構 — 2026-11-01 至 2026-12-23 外部研究（增量）

> 本檔承接前兩回合 `research/aes-v1.0.0-fullstack-microrefactor-2026-12-23/external-research.md` 與 `research/aes-ckrs-microrefactor-2026-12-23/external-research.md`。本輪 `web_search` 聚焦 spec-driven development、specification compiler、workflow/prefab、context engineering、SLSA/supply-chain；部分查詢工具未回傳可讀結果，因此僅以實際 surfacing 的條目與附件 cited sources 做 SUPPORT，未做 DIRECT_U1 全文擷取與 hash；不是 AES 實測。

## 1. 在時間窗內可見的實務與來源

| 日期 | 來源／類型 | 可摘要之事實 | 對 Blueprint Compiler 的裁決 |
|---|---|---|---|
| 2026-11-04 | Thoughtworks Technology Radar Vol.35 — https://www.thoughtworks.com/en-de/radar/tools/openspec | OpenSpec 由 Assess 升至 Trial；肯定既有程式碼庫的 delta / validate / archive 工作流，同時提醒 Markdown 規格需維護紀律 | **KEEP OpenSpec 2.4.1 待 pin 重驗**；不新增第二 SSOT；支援 BC06 差量/失效與 BC12 最小差量 |
| 2026-12-08 | AWS SpecLens / Specification-Driven Development production case study — https://aws.amazon.com/blogs/migration-and-modernization/agentic-validation-for-specification-driven-development-with-a-production-case-study/ | 以 production case 評估 spec-derived 驗證、negative/bug 注入與 validator；作者報告有助缺陷捕捉（具體指標以原文為準、本輪未直接 GET 全文） | **SUPPORT** BC06/BC11 正負例、Oracle 可辨錯；**REJECT** 單一案例當 AMBP 通用效益證明 |
| 2026-12-20 | OpenSpec / SDD frameworks comparison — https://oshy.tech/en/blog/sdd-frameworks-spec-kit-openspec-kiro-bmad/ | 比較五種 SDD 框架；描述 Specify→Plan→Tasks→Implement→Validate→Archive 流程，並提醒「spec-driven」與只是先寫 spec 的差別 | **SUPPORT** 保留 OpenSpec、借工作流檢查；**REJECT** 將多框架流程同時變成 AES Runtime 或第二 task SSOT |
| 2026-12-14 | OST: Open-source SDD with agentic coding tools — https://arxiv.org/abs/2612.12469（search surfaced） | 將 agentic tool 整合進 SDD 流程，討論規格／任務／驗證與實務效率；不等於形式化驗證或通用品質優勢 | **SUPPORT** spec→plan→task→verify 工程紀律；**REJECT** 以效率自報替代本機 Oracle/held-out/telemetry |
| 2026-11 前後背景 | arXiv 2609.00252、Dagstuhl ESEM 2026 `LIPIcs.ESEM.2026.84`（主計畫 W03） | 概念性契約論與實證反例並存；實證工作主要量 issue/ticket 而非特定 SDD 工具輸出 | **保留反證**：不可把 SDD 當免費品質保證；也不能把非 SDD 瓣因外推成 SDD 全無效 |
| 2026-11-26 | Specs First, Code Second — https://speakerdeck.com/spoltorak/specs-first-code-second-better（W02；主計畫引用） | OpenSpec + glossary / decision table 與實務審查；不是 large-scale controlled trial | **SUPPORT** 決策表／分域契約／negative test；**LIMITED** 單一實務分享 |
| 2026-12 | State of AI QA Newsletter（W02；主計畫引用） | 小型植入缺陷案例，支持獨立規格/驗證思維但不能外推 | **SUPPORT** 需 ABAR 與失效負例；不可當產品驗證 |
| 2026-2026官方 | GitHub Secure Use、OpenSSF Scorecard、zizmor（W04；主計畫/現行 CI） | 最小權限、釘選 dependency/action、security scan；方法互有引用，不是雙獨立實驗 | **KEEP** 現有 CI pins/zizmor、不改 required checks；工具安全分數不等於規格正確 |
| 2026-12前 | AWS Strands Harness/InfoQ harness optimizer（前回合） | harness 需 held-out、成本與收益分開；不可無測定調參 | **SUPPORT** BC08/BC10 有界 JIT context/evaluation；**REJECT** 常駐多代理與盲目 all-on harness |
| 2026-12前 | HarnessTax arXiv 2612.05657、Process Requirements 2612.12229、SpecEngineeringBench 2611.32973、LLM Wiki vs Raw 2612.35420（前回合） | 重 harness 成本可高、流程遵守率不足、高測試覆蓋不等於揭露缺陷、編譯 Wiki 不穩定較優 | 直接支持本計畫：OIRP authority、SBB 雙消費、AMBP 六 payload、ABAR/A1A2、CEE descriptive、raw+JIT；所有數字屬原研究非 AES 實測 |

## 2. 時間窗外／搜尋 surfacing 的背景論文（明確不列 11-01 後新證據）
- **S3**（arXiv 2608.07169，2026-08）：可報醒分階段 speculation 與 verification；不是 Blueprint Compiler/SDD 實驗。
- **TraceCompiler**（arXiv 2608.19922，2026-08）：以 tracing compiler 改善 coding agent token／時間／成功率；非 AMBP/Blueprint 實測。
- **MCP-AgentBench**（arXiv 2609.11056，2026-09）：MCP 工具使用評測；與 Compiler 選型只有工具介面側面相關，未當本地門檻。
- **SkCC**（arXiv 2605.30051，2026-09 修訂）：code-context 增強有結構化效益；非本文 SPEC/Wiki。
- **SpecBench / Spec2Repo**（arXiv 2603.25747 等，2026）：spec→code 評測只有特定任務；僅支持評測設計。
- **FAIR-PO-V2 / SpecForge 等**（搜尋表面、出版日未核）：不作採納依據。

## 3. 反證與不可宣稱
1. **不可宣稱 SDD/AMBP 自動提升正確性**：W03 的實證反例與 SpecEngineeringBench 提醒「規格＋高測試通過/覆蓋」不是缺陷揭露充分條件；必須有獨立 Oracle、負例、A1/A2、fresh ABAR。
2. **不可把 OpenSpec Trial 當作本地增益**：Radar 是產業成熟度指標，不是同 task 同模型同預算比較。
3. **不可用新增 runtime/工具武裝治理**：OpenSpec/Spec Kit/Kiro/BMAD/GraphRAG/Scorecard 等全部是候選；每項需 SBB fit-gap、license、security、版本與實際 consumer；不因熱度預設安裝。
4. **不可用成本自報替代真 telemetry**：SpecLens／HarnessFlow／SkillRSI／TraceCompiler 的結果各在特定領域；AMBP/SDD 編譯成本與收益需同 task/model/budget/baseline/holdout 實驗，否則 `NOT_MEASURED`。
5. **不可外推舊局域成果**：AES r12 為現行已批准基線，不代表 v1.0.0 或新 PA 0.5.0/0.4.0 已實作/驗收；PA 本地 v0.4.0/0.2.0、mounted metadata 0.5.0/0.4.0、AES profile labels 三者必須分欄。
6. **不可將外部 SUPPORT 升格為雙源/獨立驗證**：同論文摘要/鏡像/平台轉述不計雙源；本輪無 DIRECT_U1 全文 bytes。

## 4. 外部研究裁決
- **ADOPT**：OpenSpec 持續規格權威＋delta change；手動 Native-first 優先；一份 SBB decision 兩個消費者；AMBP 編譯四 PACK＋六 payload＋雙向 traceability；ABAR 前置；CEE 只描述性。
- **HOLD**：Spec Kit / Kiro / BMAD 整包導入；GraphRAG/Code KG 預設；AGENTS.md 當唯一流程執行器；Pydantic/JSON Schema 全專案強制；任何未取得 SBB/TRC/授權的工具安裝。
- **LIMITED｜SUPPORT_ONLY**：外部 %、效率數字、工具熱度、CVE/license 現況、demo/testimonial；需 live official release/commit/pin、7–90天 issue/PR、Windows install/uninstall、實際 consumer 與本地負例，才可從候選升 Qualified。
