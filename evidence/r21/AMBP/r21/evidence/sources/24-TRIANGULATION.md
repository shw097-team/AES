# TRIANGULATION｜原意／現況／鑑定／外部實務交叉表

| 主題 | 原意與設計升級原意 | 2026-12-26 現況（有 locator） | 原鑑定裁決 | 本研究修正後裁決 | 2026-12 外部證據 |
|---|---|---|---|---|---|
| 分級驗證成本 | REQ-116/121：最早受影響階段、治理不得壓過交付、overhead 可算 | task-level invalidation 已有；file→oracle cache/tier 無；overhead 只算結構比率 | Wave 1 可做，信心高 | 方向對，但先補 graph、key、shadow、full backstop；不能用 96% 當 AES 預期 | S01：歷史選測可漏 55%；S03/S04：input/file-trace hash cache；S06：adaptive review 有上限與可見 tier |
| 全量重跑稅 | AGENTS/HANDOFF 要保真 | 政策明令全量；非自動硬 gate；CI 少收 257 項 | 41 分重封；改一行全重跑 | 政策成本成立；精確 41 分缺原始 ledger；enforcement 缺口反而先補 | S01/S02/S03/S04 支持減重複工作，不保證安全 |
| 打地鼠 | bounded repair／convergence | 無 family breaker/severity floor/fuzz campaign；validate_fsar_findings 未接線 | 黑名單、無熔斷；輪數 ≤6 目標 | 機制缺口成立；造成比例不單獨證；AMBP 可達 ≥20 輪；目標改 family 第2次升級 | S18 重試相關錯誤；S17 generated test-fail 不可盲信；S14–16 property/fuzz 有價值但需 curation |
| 宣稱/登記冊 | 防假完成核心不可砍 | FULL_SCOPE_ACCEPTED gate-generated；RELEASED 人工；register 無 gate 對帳 | Wave 3 gate 產生宣稱、登記冊對帳 | 改成獨立 claim receipt + document refs；register 用 ID set，不用 count | S12 outcome predicate decides closure；S19/S22 scope/intent drift |
| 治理執行 | orchestrate/grant/jit 應真跑 | AES 不呼叫 jit-advance；16 命令需手動 state；record-result 可純 JSON | CMITP 未跑、節點先 DONE | 直接量 execution rate；單一 step wrapper；DONE 綁 hash+verifier PASS | S24/DAG invalidation；S27 silent failure；S09 具體指示 |
| 模型鏈 | 能力准入交集、fallback | catalog 宣告矛盾；無 A/B；router 因果未證 | parallel=False/text-only | 兩個宣告均不收；先重收 catalog、隔離 A/B，router 保留 | S06 動態路由/信用上限；S07/S08 模型退役/政策准入 |
| 工具/上下文/證據 | stable prefix、slice、CKRS owner store | CLI help 3/288；knowledge CLI 未由 AES runtime 消費；cached ~53 萬/呼叫 | 五鏈＋U1 真接通或 bridge | CLI examples+tests；U1 vs bridge 單一裁決；slice 搭 return schema 且測 fidelity | S05 JSON/exit code；S13 prefix cache 可丟；S23/S25 slice/compaction；S26 勿壓掉工具契約 |
| 入口/三地/宿主 | 單一真相、host-neutral | root r17 vs AES r20；active writer；host 硬探 codex | 立即搬 root、VM Muse 1.1.2 | additive CURRENT；cutover 等 quiescence；host adapter + 無 codex conformance；Muse 先驗可連線 | 入口/宿主無直接窗口內來源；S05/S11 只支持 machine interface/明確 adapter |
| 衛生/ZIP | 歷史不可變；清理只清可重生 | 372 ZIP；66 tracked；top-level live 103→90 | P3 內容定址去重 | 拒絕 tracked/history 去重；只索引/清非 tracked regenerable | 無直接外部證據 |
| 價值量測 | CEE DESCRIPTIVE_ONLY、治理 overhead 可算 | EDL 可 ok 而 cost/tokens NOT_MEASURED；無 eval | 20–50 fail tasks、pass^k | 保留；加入 convergence receipt，不用 CEE 作優越 gate | 外部只給 metric 設計，不證明 AES 價值 |

## 對原鑑定「明確不做」的保留與強化

- 保留：不砍 FSAR/digest/register；不在 AMBP session 順手升 AES；不重建自製 router；不推 CKRS 公開 remote；不以 token 總量扣分。
- 強化：不覆寫 r20；不把 372 ZIP 當可去重家務；不在 active writer 時搬 root；不用「無量測」直接證「收斂未發生」；不把 2018–2021 舊錨點當 2026-12 新證據。

