# TASKS｜AES AMBP r21 全量升級與交付

| ID | 任務 | 狀態 | 證據 |
|---|---|---|---|
| M01 | Goal/PLAN/TASKS、Owner authority、JIT DAG | DONE | `GOAL.md`, `PLAN.md`, `TASKS.md`, `control/` |
| M02 | 工具鏈掛載、version/doctor、輸入快照 | DONE | `evidence/`, `AMBP r21 evidence` |
| M03 | 三 lane 並行來源／工程收斂／政策可行性分析 | DONE | `lanes/L1..L3/` |
| M04 | Additive AMBP r21 全量建置（43 WP / 183 REQ / 288 DAG / 441 AC） | DONE | `deliverable/AMBP/r21/` |
| M05 | 正式政策包 v1.0、policy digest、43-WP crosswalk、gate policy bindings | DONE | `deliverable/AMBP/r21/policy/` |
| M06 | Strict six bundle、intent ledger、scope/oracle | DONE | `deliverable/AMBP/r21/bundle/`, `full_scope/` |
| M07 | 自檢、113 類負向破壞（113/113 rejected）、r20 baseline 554 passed/3 skipped（raw verbose）、來源反查、工具反降級 | DONE | `evidence/pytest-*.txt`, `R21-SELF-CHECK.json`, `R21-NEGATIVE-TESTS.json` |
| M08 | 初輪與第二輪 fresh review R1/R2 REJECT findings 的 RCA、修補與回歸（round0/round1 rejected 證據保留） | DONE | `review/round0-rejected/`, `review/round1-rejected/`, `evidence/` |
| M09 | 最終 fresh review R1（結構）與 R2（對抗）皆 ACCEPT、0 blocking | DONE | `review/R1-final-structural/`, `review/R2-final-adversarial/` |
| M10 | Secret scan（0 findings）、manifest、non-force push、remote readback（head_match=true） | DONE | `delivery/`, `delivery/remote-readback.json` |
| M11 | Canonical deliverable、closeout、handoff、hygiene | DONE | `CLOSEOUT.md`, `HANDOFF.md`, `deliverable/` |
