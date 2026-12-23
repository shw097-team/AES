# Traceability — Ad-hoc / Original Sources ↔ 要求 ↔ 工作包 ↔ 驗收

- `WORKSTREAMS.tsv`：78 個具名工作包（R0/E/K/BC/FDE/CORE）→ task → required REQ。
- `TRACEABILITY.tsv`：全部 130 REQ ↔ 208 DAG ↔ 228 AC ↔ 來源的雙向 trace；`lineage.verified_same_outcome` 完整保留 r12 106 REQ。
- `acceptance/cases.tsv`：所有新增 REQ 至少 1 正例 + 1 負例；歷史 177 AC 全文繼承。
- `inputs/source-index.json`：354 個來源檔案的 bytes/sha256。
- 來源去向：全部 11 份藍圖/研究計劃 + 10 教程卷 + 6 組前序研究收斂包均列入，每份至少由 PACK01/02/03/04、R0/DAG 或 lane report 引用。
