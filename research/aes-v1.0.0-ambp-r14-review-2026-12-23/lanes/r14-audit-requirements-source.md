# r14 並行唯讀子代理 A — 需求／來源反向／編譯一致性審查（r13 baseline）

- 審查對象：`research/aes-v1.0.0-ambp-microrefactor-2026-12-23/deliverable/AMBP`；唯讀，無修改。
- 結論：0 P0，遺留 2 P1 blocking（A-F1 DAG 語意倒置、A-F2 38/208 DAG 無需求反向 trace）；P2×3、P3×3。
- 已確認：130/208/228/130 unique；bundle 6 member SHA/digest/content_digest/validate PASS；354 files 8 roots hash 全符；教程 242 僅機械索引、明列語義未完成；r12 106 REQ/119 DAG/177 AC 核心文字精確（phase/status 被丟）；工具 229/683 canonical、TOOL-COVERAGE 同步；OpenSpec 208 tasks/130 REQ/228 AC 同步。
- Findings：
  - **A-F1 P1**：`WORKSTREAMS.tsv` E01(T138) depends T205(G07 E2E/Mission ACCEPTED gate)，令 E01–E12 工程實作排在自身驗收閘門之後；G08 又依 T205,T149；拓樸合法但語意倒置。
  - **A-F2 P1**：`requirement_traceability` 只覆蓋 170/208 DAG tasks；T01–T38 未出現在任何 trace row；`build_ambp.py` 對舊 REQ 無差別加 T119/T198/T208；宣稱雙向零孤兒不符合。
  - **A-F3 P2**：r12 AC `phase/status` 未攜帶、`case_id→id` 改 schema；verbatim 文案過度。
  - **A-F4 P2**：106 舊 REQ 共用 7 個 refs；24 新 REQ 共用 3 個泛用 refs；333 前序研究檔只 hash、無逐檔反向映射；source-reverse 僅全文子字串可自證。
  - **A-F5 P2**：builder 分多步、`created_at=now()` 使 bundle_digest 非時間穩定、README/ENTRY 無重生腳本、CRLF/LF 混用。
  - **A-F6 P3**：README/MASTER/TRACEABILITY/PACK04 相對路徑 base 不一致。
  - **A-F7 P3**：final-gate 只檢 review 五欄；未驗 content_digest/roots/trace exact-set；destructive 三標籤 synthetic。
  - **A-F8 P3**：checker-negative receipt 早於 script bytes 且無 generator。
- r14 修補：A-F1 DAG 改接（E01←G06/T204；G07←G06+E11+E12；G08←G07+E12）並加語意負例；A-F2 T01–T38 建 REQ owner map + trace tasks == DAG 208；A-F3 AC TSV 保留 phase/status + v1 PLANNED_V1；A-F4 v1 source_refs 改核心來源+前序報告並驗路徑存在；A-F5 新增 build_all.py、finalize_r14.py 並記錄 created_at 邊界；A-F6 修相對路徑；A-F7/F8 加嚴 final-gate 與 negative generator。
