# PACK02 · 領域與需求索引（CKRS-V041-OUTCOME-JIT）

本檔只索引唯一 OpenSpec delta；不另立行為規格。

- REQ-01 — brief 預設改為 adaptive OutcomeContract：明示 requested dimensions、minimum depth、evidence policy、budget profile、canonical report 與 lazy artifact policy；quick/standard/exhaustive 保留相容，exhaustive 僅顯式 opt-in。
- REQ-02 — 新增可實執行的 O0–O8 動態研究 DAG 狀態機：支援 parallel retrieval、覆蓋缺口觸發 JIT 再讀、trigger-based review、單一 canonical report、lazy audit 與預算狀態；不把靜態六檔清單冒充 DAG。
- REQ-03 — 預算配置以 Native 1.5× wall、2.0× total tokens 為上限；建議核心閱讀/推理/主報告 ≥60%，治理與 artifacts 低；不足時明確降級/停止，不偽造完成。
- REQ-04 — challenge 改觸發式：無 trigger 回 NOT_TRIGGERED；RESISTED 必須有實際反例候選；sentinel 或同一查詢濫用標 VACUOUS_CHALLENGE，永不冒充 RESISTED。
- REQ-05 — 證據輸出拆成 provenance、independence、semantic_alignment、challenge 四軸；未做語意檢查回 NOT_PERFORMED；來源分母正確區分 records/locators/files/origins 與 same-origin collapse。
- REQ-06 — search 採 summary-first：--summary-only 不落 findings-full.json；需 drilldown 才持久化完整 findings；ledger summary 由全部 ledger 重算；--out 嚴格限制 stdout 重複 JSON。
- REQ-07 — 新增交付 manifest 自動產生與驗證：相對路徑、SHA-256、必要/未列/漂移偵測、禁止 .. 與舊絕對路徑；支援搬移後自檢；主報告唯一 canonical。
- REQ-08 — 精簡 research/knowledge-search Skill 常駐文本，保留 source-as-data、U1 邊界、native 單一 writer、標準條文完整性的 reference 指標；CLI --out 回短 receipt；plugin identity 以版本與 tree digest 綁定，不依賴 cache 路徑。
- REQ-09 — 保留既有 fail-closed、authorization、path/reparse boundary、QMD/fallback 誠實標示、budget fail-closed 與 v0.3.0 凍結證據；不得引入 PA-ASES runtime 依賴。
- REQ-10 — 完成 T1–T10 與 T11（Outcome-JIT 動態 DAG、gap loop、trigger skip、budget fail-closed）回歸及全量測試；以真正隔離環境實跑公平 A/B；兩臂 Prompt 僅差指定掛載前綴；以盲評與 telemetry 判定是否勝出。
- REQ-11 — 完成 AMBP compile/import/assure/deliver 候選證據、去敏 branch/commit/GitHub 推送與 readback；不改 tag，不輸出憑證。

## 領域概念

- **OutcomeContract**：由 brief 輸出的結果導向契約：研究目標、必須覆蓋維度、最低深度、證據政策、預算與 lazy artifact 政策。
- **AdaptiveMode**：預設研究模式；依問題複雜度與缺口動態展開，不預先強制 exhaustive 六檔清單。
- **DynamicResearchDAG**：以 O0–O8 節點與實際資料依賴構成的研究工作流；可因 coverage gap 或 contradiction 新增 JIT 節點。
- **JITLoop**：只用目前缺口與觸發條件決定下一個動作，不在開始時產生所有 audit/ledger artifacts。
- **TriggerBasedChallenge**：僅在矛盾、低支持、高風險或決策可翻轉時 challenge；無 trigger 明示 NOT_TRIGGERED。
- **FourAxisEvidence**：provenance、independence、semantic_alignment、challenge 分開陳述，不以定位存在冒充語意支撐。
- **LazyArtifact**：完整 findings、audit、矩陣等僅在明確 drilldown/要求時落盤；摘要先存。
- **CanonicalReport**：單一自足主報告；不另複製 root/院外副本，附件按需引用。
- **BudgetProfile**：相對於 Native 的成本預算：wall≤1.5×、total tokens≤2.0×，並配置核心/治理比例。
- **PluginIdentity**：版本＋內容 tree SHA-256；不收 stale cache 絕對路徑作識別。
- **FairAB**：兩臂 Prompt 只差指定掛載前綴與同一研究任務；分離 cwd/CODEX_HOME/plugin mount；盲評解封。
