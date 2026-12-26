# PLAN｜AES AMBP r21 全棧工程收斂、鏈路優化、政策包升級與獨立驗收

**Goal**：`G-AES-AMBP-R21-FULLSTACK-UPGRADE-20261227`  
**Plan**：`P-AES-AMBP-R21-20261227-R1`  
**Loop**：JIT orchestration × HARNESS × LOOP × dynamic DAG

> 所有階段屬同一全量 LOOP；分階段只是施工次序，不是可選切片。最終分母固定為 43/43 來源 WP、G0–G5 全 gate、183 REQ / 288 DAG / 441 AC。

| 階段 | 任務 | 依賴 | 退出／證據 |
|---|---|---|---|
| P00 | Goal/PLAN/TASKS、Owner authority、JIT/HARNESS/DAG、工具鏈 version/doctor | 無 | `GOAL.md`、`PLAN.md`、`TASKS.md`、`control/`、`evidence/toolchain/` |
| P01 | 快照兩個來源 SESSION、r20 baseline、版本與 tree pins | P00 | `evidence/snapshot/` |
| P02 | 多子代理並行三 lane：來源/覆蓋、工程收斂/鏈路、政策/治理/可行性 | P01 | `lanes/`、finding leads |
| P03 | 合併 43 個來源 WP、裁決 16 衝突/D1–D6、形成 183/288/441 全量範圍 | P02 | `scripts/build_ambp_r21.py`、`AES/evidence/r21/AMBP/r21/` |
| P04 | 編譯六成員 strict bundle、intent ledger、scope/oracle、正式政策包、來源義務與成效 metric contract | P03 | `bundle/`、`full_scope/`、`policy/`、`governance/`、`evidence/R21-SOURCE-OBLIGATIONS.json` |
| P05 | 自檢／109 負向破壞／原意保真／來源反查／工具反降級／policy schema／r20 全量回歸 | P04 | `AMBP/r21/evidence/R21-*`、pytest receipts (554 passed / 3 skipped raw verbose) |
| P06 | 初輪 fresh-context 獨立審查（R1/R2）REJECT findings 的 RCA/修補/回歸 | P05 | `review/round0-rejected/`（歷史保留）、修補後 109/109 mutants |
| P07 | 最終 fresh 獨立審查（新 R1/R2）對最終 subject digest；0 blocking 才可推送 | P06 | `review/R1-final-structural/`、`review/R2-final-adversarial/` |
| P08 | Secret scan、manifest、非 force push、remote readback | P07 | `delivery/`、`evidence/remote/` |
| P09 | 本地 canonical deliverable、closeout/handoff、hygiene | P08 | `deliverables/`、`CLOSEOUT.md`、`HANDOFF.md` |

## Stop / Degrade

- 任一 blocking finding：先 RCA，再修補，重跑受影響 oracle；同族重現第 2 次即改策略，不逐例硬補。
- 缺授權、憑證值外洩、歷史 bytes 被改、bundle/intent/policy digest 不符：立即停止推送並 fail-closed。
- 來源或環境限制：保留 `INSUFFICIENT` / `NOT_RUN` / `NO_MATCH`，不編造。
- 最多 3 輪獨立審查／修補；仍阻塞則停止並回報具體 blocker，不假結案。
