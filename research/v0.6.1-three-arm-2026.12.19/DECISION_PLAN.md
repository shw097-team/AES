# CKRS v0.6.1 後續決策與可執行計畫

## 裁決

**維持核心、維持 v0.6.1 為主用、薄化 full orchestration path、只做局部微重構。**

不做全棧重寫，不再以增加規則掩蓋量測或成本問題。品質勝出尚未被本次 pilot 證明（`EVAL_INVALID_CEILING`），所以不宣稱 v0.6.1 勝 Native；但 v0.6.1 的 full native orchestration 在 S2-03/S4-03 實跑成立，且 v0.6.1 是現行唯一具備此能力的正式版本，故不回滾。

## P0 — 先把品質量測做成有鑑別力的儀器

1. 將品質 gate 改為兩段：
   - 第一段：每位裁判先完成 **normative/critical checklist**（MUST/SHOULD/MAY 強度、條件、例外、引用位置、核心子題）；critical 任何一項錯，該案在該裁判標 critical。
   - 第二段：只在 checklist 通過案做 **forced pairwise preference**；8 維分數保留作診斷，不單獨驅動品質 verdict。
2. 採用 0–3 的錨定維度（最大 24），或保留 0–4 但加入必須區分的校準 anchors（1 個明顯錯、1 個部分正確、1 個完整正確）。裁判必須先在校準例上拉開分數，才可進入正式評分；`max_score` 與 ceiling 閾值隨之明列。
3. 加入至少兩個 adversarial anchors：S4-03 的 TLS MUST→SHOULD 弱化、S2-03 的 issuer/redirect URI 混用。若裁判不把 anchors 評低，停止該輪，不增加更多樣本硬算平均。
4. 新品質 gate 要明確驗收：ceiling rate <25%、每臂 mean <90% max、兩位裁判都能分辨 anchors。未達者仍判 `EVAL_INVALID_CEILING`。

## P1 — 修正入口分類/activation 缺口

目標：非-atomic 研究不得落入 `knowledge-search` atomic；atomic 只保留給「單一來源、單一 locator、無跨文件綜合/反證/設計/測試」。

1. 在 CKRS 入口增加 deterministic routing rule：
   - 多子問、跨 RFC/跨文件綜合、假前提更正、設計/控制/測試清單、需反證/缺口披露 → 一律 `research` full gate。
   - S2-03、S3-02、S4-03 類型必走 full；S1-02 這類 direct extraction 才可 atomic。
2. 把 classification 寫入一份 compact `research-mode`/receipt，Main final 前必須回報 mode；不得只在自然語言說 atomic 就免 gate。
3. 驗收：下一輪 4 題中 S2-03/S3-02/S4-03 full activation 達 3/3；S1-02 可 atomic，但需實際 CLI + 明示 mode。任何非-atomic 0 gate 即不簽 quality。

## P2 — 薄化 full orchestration 成本

觀察：wall 3.73× 尚在 4× 帶，但 main tokens 24.02×、aggregate 28.06×；成本幾乎全來自 full path（S2 main 6.98M、S4 main 7.31M、116–121 tool calls）。

1. Standard full profile 設硬上限（超限即精簡回報，不再無限追讀）：
   - 最多 2 個 read-only 子代理、1 個 wave；只有 O4 確認真 gap 才允許第二 wave，且總 lanes ≤4。
   - 最多 2 個 search-batch；每個工具輸出保留摘要 ≤4k tokens；禁止反覆輸出整份 ledger/狀態檔。
   - 最多 1 次 `evidence-verify`；無新反證或 trigger 時跳過 challenge。
   - `research-closeout --local-test-env-only` 已內含 completion transition 時，不再額外呼叫 `host-receipt-verify --phase completion`。
   - 單一 main 工具呼叫上限（初始建議 35 次）與總上下文上限；達上限先交 draft 並明列 residual gaps，不持續循環。
2. JIT 只在真 gap 加節點/回圈；對 `standard` 限制 O1b/O3b 次數為 1，避免 O4→O3b 重複驗證。
3. 成本驗收順序：先過 P0 品質 gate，再看成本；下一輪先以 main tokens ≤4× Native 為 stretch，若仍 >4× 但品質有效，只允許維持或再薄化，不以成本優勢代替品質。
4. S1-02/S3-02 atomic cost（wall 2.17–2.36×、main 3.62–4.88×）顯示薄化應聚焦 full path，不應再加全域常駐指令。

## P3 — 加入交付前 normative-strength 檢查

1. 在 canonical report 產出後、manifest 前，新增 deterministic check：將每個 claim/citation 與引用原文片段比對 modal strength（MUST/MUST NOT/SHOULD/SHOULD NOT/MAY/RECOMMENDED/NOT RECOMMENDED）與主體（client/AS/resource server）。
2. 若 claim 把 MUST 弱化為 SHOULD（如本次 S4-03 TLS 條文）或把推論寫成 RFC MUST，回傳 `NORMATIVE_STRENGTH_MISMATCH`，要求 Main 修正重驗。
3. 驗收：S4-03 adversarial anchor 必須被此檢查攔下；不得靠增加另一層長篇 LLM 自我審查，保持為薄薄一層 deterministic validator。

## P4 — 版本與下一步

1. 本輪不改 canonical product、不回滾 v0.6.1、不推送新 release。v0.6.1 保留主用；v0.5.0 保留 rollback。
2. 以 `v0.6.2` 微重構候選實作 P1–P3；變更只限 routing certificate、cost governor、normative-strength validator 與測試，不改 JIT/evidence/search core。
3. 下一輪先做 2 題 preflight（S3-02 與 S4-03）驗證 activation + norm 檢查 + 新裁判校準，再以同 4 題跑三臂；品質 gate 通過後才評估 2–4× 成本目標。
4. 若後續微重構造成 seed/version/tree/activation 或 critical error 回歸，才考慮把 v0.6.2 留在候選、v0.6.1 繼續主用；目前沒有全面回滾依據。
