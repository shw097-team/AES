# Traceability — Ad-hoc / Original Sources ↔ 要求 ↔ 工作包 ↔ 驗收

- `WORKSTREAMS.tsv`：78 個具名工作包（R0/E/K/BC/FDE/CORE）→ task → required REQ。
- `TRACEABILITY.tsv`：全部 130 REQ ↔ 208 DAG ↔ 228 AC ↔ 來源的雙向 trace；`lineage.verified_same_outcome` 完整保留 r12 106 REQ。
- `acceptance/cases.tsv`：r12 177 AC 全文繼承並保留原 `phase`/`status` 欄位（歷史 inherited 欄位不代表 v1 新驗收）；v14/V1 新增 51 條 AC 為 `phase=V1`、`status=PASS_TESTED`，對應 exact pytest nodes、`evidence/r14/full-scope/raw/` receipts 與 fresh review 收據。
- `../../inputs/source-index.json`：354 個來源檔案的 bytes/sha256，範圍限於 8 個已宣告 roots（核心 2 roots + 6 組前序研究 packs），不是整個 workspace 的完整檔案清單。
- 來源去向：全部 11 份藍圖/研究計劃 + 10 教程卷 + 6 組前序研究收斂包均列入，每份至少由 PACK01/02/03/04、R0/DAG 或 lane report 引用。
