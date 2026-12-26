# TASKS｜AES Owner 政策包研究與升級規劃

> 狀態只依實際檔證更新；`DONE` 必須有可重跑命令或 digest 支撐。

| ID | 任務 | 狀態 | 證據 |
|---|---|---|---|
| T00 | Goal/PLAN/TASKS、授權範圍、動態 DAG | DONE | `GOAL.md`, `PLAN.md`, `TASKS.md`, `control/` |
| T01 | 掛載並實跑 AES 1.1.2 / CKRS 0.9.0 工具鏈（version/doctor/ckrs version） | DONE | `evidence/toolchain/` |
| T02 | 輸入快照 digest（政策包文件、收斂研究 HANDOFF/報告、AES/CKRS HEAD、r21 candidate 狀態） | DONE | `evidence/snapshot/` |
| T03 | L1 AES 現版政策接面唯讀地圖 | DONE | `lanes/L1-codebase/{REPORT.md,affordances.json}` |
| T04 | L2 工程收斂研究整合與衝突分析 | DONE | `lanes/L2-convergence/{REPORT.md,mapping.json}` |
| T05 | L3 2026-12-01 後外部研究與來源核實 | DONE | `lanes/L3-external/{REPORT.md,sources.json}`（62 來源） |
| T06 | L4 Owner 非工程背景內容層 AI 預設 | DONE | `lanes/L4-owner-policy/{REPORT.md,decision_classes.draft.json}` |
| T07 | 主代理交叉比對、分級、修正裁決 | DONE | `deliverables/.../evidence/verification/claims.json`, `SOURCES.json` |
| T08 | 政策包 v0.2 草案（JSON + 人讀 + schema） | DONE | `policy_pack.v0.2.draft.json`, `policy_pack.schema.json`, `POLICY_PACK_DRAFT.md` |
| T09 | 參考 PDP 原型 + 測試向量 + negative tests | DONE | `prototype/`, `evidence/prototype-unittest.log` (38 OK), `evidence/prototype-receipt.json` |
| T10 | 整合藍圖（接面、r21+ 介面需求、WP 對映） | DONE | `INTEGRATION_MAP.md`, `UPGRADE_BACKLOG.json` |
| T11 | 主報告、Owner 白話摘要、來源分級、限制 | DONE | `research-report.md`, `OWNER_SUMMARY.md`, `SOURCES.json` |
| T12 | Fresh 獨立審查 + blocking 修補 | DONE | rounds 1–4 收據；round-4-final `ACCEPT`、0 blocking、1 advisory（subject `de9e9af1…7483`）；交付物鏡像 `deliverables/.../evidence/review/` |
| T13 | Manifest / secret scan / push / readback / closeout / handoff | DONE | `MANIFEST.json`, `SECRET-SCAN.json`, `REMOTE-READBACK.json`, `FINAL-REMOTE-READBACK-2026-12-26.json`；分支 `research/aes-owner-policy-pack-20261226` |
