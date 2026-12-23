# Reverse Audit — AI教程_1208 全冊可用內容抽取 R0

1. **242/242 機械條目是否等於 242 段語義驗收？** 否。`tutorial-inventory.csv` 是機械索引；本輪只全卷關鍵詞掃描＋高訊號定向閱讀；strict audit 只驗 locator/coverage，不驗閱讀深度或真值。
2. **重錄/跨卷同課是否可作多源？** 否。vol01–03 85 records 約 65 唯一正文；vol04–06 亦有近重複；同課重錄與同作者內容不得算獨立 origin/雙源。
3. **官方 repo 存在是否等於 AES 可採用？** 否。OpenSpec/Spec Kit/Superpowers official存在只證軟體存在；命令 ASR 失真、版本/許可/ABI/安全/consumer未驗；直接裝可能第二 runtime/planner。
4. **教程有 Evals/Verify/7維評測是否等於正式 Oracle/FSAR？** 否。依賴人工自評，無可重現題庫/raw/獨立 reviewer/同 digest；只可作 negative seed/checklist。
5. **GraphRAG/LLM Wiki/LlamaIndex 是否必然更準更省？** 否。教程成本說法互相矛盾、無 baseline；外部 LLM Wiki vs Raw 反證；只可 baseline-first/可選通道/ablation。
6. **thread_id/cache/memory/HITL/trace 是否等於安全隔離？** 否。thread_id 非 ACL、in-memory 重啟即失、cache 在 config 變更後回舊值、STDIO/skill 可執行本地程式；無 Grant/lease/fence/signature/TTL/防重放。
7. **79,528 tokens/3×/95%/70% 是否可做 SLO/CEE？** 否。無 baseline/分母/held-out/matched host/model/task；CEE DESCRIPTIVE_ONLY、缺測 null。
8. **框架是否可直接成 AES 全自動平台？** 否。No Fourth Runtime、唯一 Main/ACTIVE Plan/terminal、Native-first；只能借 schema/pattern 經既有接縫或 DEFER SBB/TRC。
9. **教程是否可作 Owner 原意/正式 AMBP？** 否。全部 secondary ASR 教材，只 SUPPORT/CANDIDATE；Owner 意圖/權威只可由現行授權與 OIRP/CR 決定。
10. **外部 web search 是否已驗證官方效能/工具？** 否。只搜尋表面，無 U1 全文/bytes hash/本地重跑；全部 SUPPORT，無 VERIFIED。
11. **58 條是否等於全部可用內容？** 否。58 是 curated seed；242 records 其餘仍待逐源語義分診；不可用 58 代表全冊 quality 或關閉 R0-16。
12. **前五回合 P0 是否已修好？** 否。RRR/ABAR 未實作、RoundGuard 第二 ACCEPTED、plan revise 全量撤銷、review invalidation 缺、host raw 缺、CKRS/PA 版本錯位、dirty compiler 原樣保留。
13. **是否已改 repo/安裝工具/發正式 Gate？** 否。只寫 run dir，未改 AES/PA/CKRS/source、不安裝、不授權施工/Release。
14. **教程的「憲法鎖死」「自動衝突覆蓋」「code反寫spec」是否可照搬？** 否。違反版本化 amendment、raw immutable、Owner/Compiler authority、ABAR；全部 REJECT 自動化，僅抽受控 schema/procedure。
