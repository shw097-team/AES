# 決策與原意追溯

| 決策 | 來源 | 裁決 | 效力 |
|---|---|---|---|
| DEC01 | N2 | Greenfield reimplementation；只繼承意圖、痛點與需求。 | NORMATIVE |
| DEC02 | N2/N3 | CKRS 是獨立通用研究產品，PA-ASES 是使用者與建造工具。 | NORMATIVE |
| DEC03 | N2/N3 | Native-first、Reuse-first、完整能力優先、Composable Stack。 | NORMATIVE／CANDIDATE |
| DEC04 | N3 | 同一工作單元不重複主流程；共用上游一份主用來源。 | NORMATIVE |
| DEC05 | U1 | 三類來源主動檢索；SKIPPED 不是 PASS。 | NORMATIVE |
| DEC06 | U1/N3 | 公開 web 與私人授權 Connector 分離；GET-only／無憑證／30s／256KB 保留；r3 Tier 分層（Tier-1 預准／Tier-2 JIT 單次授權／Tier-3 拒絕，Tier-1/2 為資料傳輸事前核准例外）；CR05 core 保留、auth/POST/write 仍關。 | NORMATIVE |
| DEC07 | U2 | 預設多子代理、簡單單線、候選寫域、無多數決。 | NORMATIVE／宿主映射 CANDIDATE |
| DEC08 | F0c/F0d | 保留 RLM、長程、背景、動態代理與自我精煉意圖。 | 原意保留；CR08/09 |
| DEC09 | D1–D3 | 三個自有入口＋共用方法，按責任而非數量。 | CANDIDATE |
| DEC10 | N4 | CKRS 取代 FAR 名稱；品牌與英文全名候選。 | 名稱採用；全名 CANDIDATE |
| DEC11 | N1/N3 | AMBP→CKRS 開發 Dogfood；PA-ASES 自改另案。 | NORMATIVE／CANDIDATE |
| DEC12 | D4/D5 | OpenSpec 唯一行為與 Tasks；PACK/DAG 為投影。 | CANDIDATE |
| DEC13 | Owner 2026-12-16 r3 指示 | 治理 JIT 微重構：統一 L0–L3 觸發矩陣、複合快取鍵、三層收據、軟／硬預算狀態機、Tier 網域分層、DEFERRED 僅深驗軸 | NORMATIVE（r3/r4） |
| DEC14 | Owner 2026-12-16 r4 指示 | 完整檢查修補（12 類審查）；單一自然人 Owner 為最終授權主體、Codex Main 僅 delegated operator；預授權修補版升格「主用＋可執行施工」；憑證上推 | NORMATIVE（r4） |
| DEC15 | Owner 2026-12-17 r5 指示＋fresh V2／Web-Muse JIT+ 鑑定 | 最小原位修補五條需求（10/11/14/24/29）：納入 empirical baseline→target→candidate 評測與標準／高容許成本軌；operator-fed intake 與未驗來源品質宣告，不得升格 DIRECT／VERIFIED；同組織／mirror 不合計獨立來源；telemetry 自報與無錨點 ledger 降格揭露；JIT+ 絕對數字僅 profile 參考、不建第二 Runtime／ledger／authority、核心不可 waive。維持 32 REQ／64 scenario／64 case／C01–C10；r5 不實作 CKRS 產品。 | NORMATIVE（r5） |
| DEC16 | N12/N13 | r6 修正：Owner 仍為唯一最終權威；fresh reviewer receipt 是可由 host-native fresh_subagent 自動化編排的獨立證據閘門，不是 Owner 手工簽收或第二 Owner；Maker 不代寫 reviewer 證據；exact-set 本地產生；live-scope 收據條件化；C01–C09 施工就緒與 C10 驗收 HOLD 分層。 | NORMATIVE（r6） |
| DEC17 | A6/r6 RCA | live-scope receipt 缺失不得摧毀 C10 基本 contract 結案；有 receipt 嚴格驗真，無 receipt 真跑本地 contract 並明示 EXPLICIT_CAPABILITY_SCOPE_LIMITED，不得宣能力或 G05–G08；維持分母。 | NORMATIVE／CANDIDATE（r7） |
