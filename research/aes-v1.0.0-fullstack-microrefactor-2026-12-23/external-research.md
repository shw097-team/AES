# 2026-11-01 至 2026-12-23 外部研究與反證

> 檢索方式：本輪使用原生 `web_search` 查詢 2026-11-01 後之 arXiv／官方工程文件／產業雷達／開發者部落格／教學與影片；並與附件既有引用逐項交叉比對。以下標記 `SEARCH_SURFACED + ATTACHMENT_CITED`：表示搜尋結果可見且附件亦引用同一原始 URL；本輪**沒有**把平台搜尋摘要冒充 CKRS 直接 U1 fetch，亦未執行新 benchmark。

## 1. 核心結論
1. **採納 Native-first、薄控制面、按需 JIT，而非固定全量重型 harness**：HarnessTax 顯示 harness 成本可達較輕方案 2.1×而成功率未見統計顯著改善；More Agents... 亦提醒多代理不是免費增益；但 Parallel Subagents 研究顯示困難、可模組化任務可由獨立檢查／新上下文獲益。故 AES 需「有觸發條件的多代理＋量測」，不是全面 fan-out。
2. **規格不是文件而是可執行契約**：SpecEngineeringBench 指出測試有效性與覆蓋率不能直接等同缺陷揭露；Coding Agents (Don't) Adhere to Process Requirements 指出 771 項流程要求下遵守率僅約 38.4%–52.5%。支持 AES 把 REQ→Task→Oracle→Grant/Receipt 做成 runtime gate，而不是只寫 AGENTS.md。
3. **重用應是驗證過的 Prefab，不是快取答案**：SkillRSI、S-Code 支持把成功且可重播的流程／修理程序版本化，但需 scope、版本、負例、到期與實際 consumer；不採納自主改寫 Oracle 或規範。
4. **AIKD／Wiki 不是天然更省**：LLM Wiki vs Raw 的結果不能被抹成普遍成本優勢；AES 應保留 raw+AIKD+JIT query，三個分母分開，未達 replacement 條件不得升級。
5. **治理要保全獨立 Oracle 與真交付證據**：Thoughtworks Radar Vol.35 將 OpenSpec 由 Assess 升至 Trial，亦提醒大量生成 Markdown 仍需維護紀律；AWS SpecLens 與 Spec-First 研究支持規格→驗證，但不能取代 FSAR、真安裝與 readback。
6. **AES 1.0.0 的門檻是相容性／可交付性而非功能口號**：LLM4S 1.0.0 以凍結七模組介面＋CI 相容性承諾為核心；Pia ADR-0118 把功能里程碑與 1.0 工程資格分離。兩者均支持：AES v1.0.0 必須先有新 FSOC/Oracle/fresh FSAR/真 host evidence，不是只因新增功能就宣稱正式版。

## 2. 論文與研究（arXiv／Hugging Face）
|日期|來源|主要事實／數字|對 AES v1.0.0 裁決|限制|
|---|---|---|---|---|
|2026-12-03|HarnessTax: How Much Does the Harness Matter for Coding Agents? — https://arxiv.org/abs/2612.05657 ；https://huggingface.co/papers/2612.05657|較重 harness 成本可達較輕方案 2.1×，成功率未見統計顯著差異（該研究設定）|ADOPT 薄控制面＋依量測啟用；REJECT 無差別增加 agent/治理層|不能推論所有 harness 都無價值；非 AES 實測|
|2026-11-11|Termination Lag: Coding Agents Solve Early but Stop Late — https://borowiecki.dev/pdf/2611.14960|正確修補出現時間與停止時間不同|ADOPT 以驗收證據/停止規則結束 LOOP；REJECT 只看模型自認完成|實驗不等於 AES/flash|
|2026-11-13|More Agents, More Samples, or More Thinking? — https://borowiecki.dev/pdf/2611.17610|516 種多代理配置、比較顯示多代理未普遍優於匹配預算的其他策略|KEEP 多代理為條件式；加入成本/收益 gate|不是「多代理無效」|
|2026-11-25|When Are Parallel Subagents Effective for Coding? An Empirical Study on Repository Construction — https://arxiv.org/abs/2611.33893|困難任務因獨立檢查、新上下文、模組化施工受益|ADOPT 2–3 唯讀 lane 並行；REJECT 無差別 fan-out|需真 host child 證據|
|2026-11-24|SpecEngineeringBench: Evaluating Coding Agents as Autonomous Specification Engineers — https://arxiv.org/abs/2611.32973|78 repos、100 cases、7 agents；高測試覆蓋不等於缺陷揭露能力|ADOPT 規格導向 Counterexample/Oracle；REJECT 僅以 pytest 綠＋REQ 數當正式版證據|不同指標不可合成單一分數|
|2026-12-08|Coding Agents (Don't) Adhere to Process Requirements — https://arxiv.org/abs/2612.12229|771 流程要求、4 模型、100 SWE-bench Pro；遵守約 38.4%–52.5%|ADOPT runtime gate；REJECT 只靠 prompt/AGENTS.md／Skill 文本|不能外推特定模型/版本|
|2026-12-04|SkillRSI — https://arxiv.org/abs/2612.07398 ；S-Code — https://arxiv.org/abs/2612.07455|重複成功軌跡與修復經驗可編譯為可重用知識|ADOPT Verified Prefab 候選；REJECT 一次成功即通用|跨模型增益未證|
|2026-12-04|HarnessFlow — https://arxiv.org/abs/2612.03569|有限度 harness 改善流程有研究價值|ADOPT 有界改善；REJECT 無界自主改寫 Oracle/Skill|不得自動發布|
|2026-12-21|LLM Wiki vs Raw — https://arxiv.org/abs/2612.35420|wiki 編譯與 raw 檢索有成本/品質差異|KEEP Raw+AIKD+JIT query 三層；REJECT wiki 必然省 token 宣稱|屬反證／限制|
|2026-12-06|DAGent: Evaluate-then-Grow Planning for Deep Research Agents — https://arxiv.org/abs/2609.39154|按中間證據逐步擴充研究 DAG|ADOPT 與 CKRS O0–O8/O1b/O3b/O6 同向；不新增 runtime|非 AES 實測|
|2026-12-18|Paper2ALE — https://arxiv.org/abs/2612.31191|長程 agent 有流程違反、上游錯誤傳播、推理/執行不一致|ADOPT 真實工具結果＋獨立審查＋可恢復 grant；REJECT 單靠提高 thinking|摘要級閱讀，未做完整復現|
|2026-11-01|Modern Software Engineering with Verification Agents: A Spec-First Architecture — https://arxiv.org/abs/2611.02285|規格作為主要工程審查工件，自動化檢查控制交付|SUPPORT AMBP 2.0/Oracle/Gate|概念架構，非直接產品驗證|
|2026-12-08|Preserving Developer Intent in AI-Assisted Software Engineering — https://arxiv.org/abs/2612.14807|Owner 意圖應成為版本化、可驗證的正式工件|SUPPORT OIRP/ABAR；REJECT 由模型自行升格 Owner 意圖|roadmap/vision 性質|
|2026-11-10|Do They Do as They Are Told? Investigating Coding Agents' Adherence to Explicit Instructions in Context Files — https://arxiv.org/abs/2611.13709|Context file 遵循因類別而異；部分要求需額外執行約束|SUPPORT 指令文件必要但非充分；需 runtime gate|觀察性研究|

## 3. 官方文件、 GitHub、產業雷達與方法
- **Thoughtworks Technology Radar Vol.35（2026-11）**：OpenSpec 由 Assess 至 Trial；肯定既有程式碼庫的規格維護與 delta change，提醒大量 Markdown 需要維護紀律。`https://www.thoughtworks.com/content/dam/thoughtworks/documents/radar/2026/11/tr_technology_radar_vol_35_en.pdf#page=43`。裁決：KEEP OpenSpec 單一持續規格源；REJECT 第二套 SSOT。
- **OpenAI／Codex Skills 與原生能力官方文件**：Skills progressive disclosure、Goal/Plan/Subagents/Runtime 能力應由 host 提供，AES 不重建 scheduler/planner；`https://learn.chatgpt.com/docs/customization/overview`、`https://developers.openai.com/blog/production-monitoring-with-codex`（2026-11）。裁決：NATIVE_PROVIDED／薄 adapter，效能必須以真 host/model/provider 量測。
- **OpenSpec / GitHub Spec Kit**：`https://github.com/Fission-AI/OpenSpec/blob/main/docs/workflows.md`、`https://github.github.com/spec-kit/workflows/overview.html`。裁決：OpenSpec KEEP；Spec Kit 方法 METHOD_ONLY／參考，不引入第二規劃 runtime。
- **AWS SpecLens / Spec Validator（2026-12-08）**：`https://aws.amazon.com/blogs/migration-and-modernization/agentic-validation-for-specification-driven-development-with-a-production-case-study/`。裁決：spec-derived oracle、negative cases、mutation 方向 SUPPORT；單一產業案例不當通用 benchmark。
- **AWS Strands Harness / InfoQ（2026-11-19／2026-12-22）**：`https://aws.amazon.com/blogs/machine-learning/amazon-bedrock-agentcore-harness-adds-strands-harness-defaults-built-in-tools-and-lifecycle-hooks/`、`https://www.infoq.com/news/2026/12/strands-harness-optimizer/`。裁決：harness 調參需 held-out；不新增相對優勢 Gate，不導入外 runtime。
- **GitHub Secure Use／OpenSSF Scorecard**：`https://docs.github.com/en/actions/reference/security/secure-use`、`https://github.com/ossf/scorecard/blob/main/docs/checks.md`。裁決：KEEP 現有 SHA pin/least privilege；私有 repo scorecard 有條件，不自動 publish/加 token。
- **SLSA Tooling Next Chapter（2026-11）**：`https://slsa.dev/blog/2026/11/slsa-tooling-next-chapter`。裁決：沿用既有供應鏈證據，不自造 attestation framework。
- **LLM4S 1.0.0（2026-11-25）**：`https://llm4s.org/news/2026/11/25/llm4s-1.0.0/`；七模組介面凍結＋相容 CI。裁決：AES v1.0.0 需凍結公開契約/相容回歸，不導入 LLM4S。
- **Pia ADR-0118（2026-12-06）**：`https://pia-lang.dev/adr/0118-versioning-and-a-roadmap-without-version-numbers/`；功能里程碑不等於 1.0 工程資格。裁決：Release READINESS 由實際 gate 決定，不靠版本口號。

## 4. 教學、專欄、部落格、影片及方法文章
- Frontend Meetup Freiburg / Specs First, Code Second（2026-11-26）：OpenSpec＋Glossary/Decision Tables/MC/DC；`https://speakerdeck.com/spoltorak/specs-first-code-second-better`。
- Codalio「Spec-Driven Development in the Age of AI」（2026-12）；`https://codalio.com/blog/spec-driven-development-in-the-age/`。
- Nacho Brito「Spec-Driven Development in practice」（2026-11）；`https://www.nachobrito.es/software-engineering/sdd-in-practice/`。
- Stephan Michard「From Vibe Coding to Spec-Driven Development」（2026-11）；`https://www.stephan.michard.io/2026/from-vibe-coding-to-spec-driven-development/`。
- AI with Lena Hall（2026-12-01）「I Built an AI Agent That Writes & Tests Code from PM Specs」；`https://www.youtube.com/watch?v=eboK7ZFFsyM`。
- IEEE Computer Society「Specifications for Agentic Software Engineering」：Planner-Executor-Reviewer 與可驗證性；`https://www.computer.org/publications/tech-news/research/specification-driven-agentic-software`。
- 附件十卷 AI 教程（`source/AI教程_1208/AI教程_1208_vol-01.md` 至 `vol-10.md`）共 4,683,839 bytes、137,106 行、242 個 SRC index rows；本輪僅做機械清點與來源對照，未完成 242 條逐項語義採用裁決（CR-R0-02 OPEN）。

## 5. 反證與不可採納
1. **反證**：HarnessTax/More Agents 表明增加 agent/治理不一定提升品質，可能只是增加成本 → REJECT 常駐 Commander/Planner/Reviewer 與固定 all-on 全循環。
2. **反證**：LLM Wiki vs Raw 不支持「編譯後 Wiki 必然便宜」→ REJECT 以 AIKD 摘要取代 raw 或 universal replacement claim。
3. **反證**：SpecEngineeringBench 顯示綠燈/覆蓋率不是缺陷揭露充分條件 → REJECT 以 pytest 綠、REQ 數或 manifest 檔數直接宣稱 1.0.0 正式版完成。
4. **反證**：SkillRSI/HarnessFlow 支持有限重用/有限改善，不支持無界自主演化 → REJECT self-evolving spec/Oracle/skills without CR。
5. **歷史反證**：CKRS v0.5 public-RFC pilot `COST_FAIL`（wall 1.7285×、tokens >3×）與 0.6.1/0.6.2 deprecation 不可被刪除或重新包裝為成功；v0.7.0 安裝不等於 v1.0.0 release。

## 6. 外部證據等級與限制
- `SEARCH_SURFACED + ATTACHMENT_CITED`：可得 URL、日期、標題及摘要；**未**在本次 run 做逐頁 HTTP 原始 bytes hash／全文下載，因此不升格為 CKRS U1 DIRECT 或 `VERIFIED` 外部 claim。
- 所有學術百分比均是原作者實驗設定，不是 AES 實測；本輪未執行新的 A/B/held-out/telemetry 實驗，故 AES 的成本、成功率、修復收斂改善全部是 `NOT_MEASURED`。
- 社群熱度：本輪未建立 GitHub Stars/Issue/PR 的 2026-11-01 對 2026-12-23 時間序列快照，不能宣稱任何工具為「近兩月最熱」；只採成熟度與來源適用性候選。
