# Owner Authorization — AES v0.3.0 全域整合升級（2026-12-20）

## Authority

直接 Owner 指令（本 session，2026-12-20）；優先於 2026-12-19 Candidate 藍圖與 AES v0.2.0 的舊 CKRS 0.6.1 pin。

## Authorized scope

1. CKRS 以 **v0.5.0** 為唯一整合基線；v0.6.1／v0.6.2 僅為失敗版本反例，不作主用、升級基線或部署候選。
2. 凍結目前 PA-ASES、CKRS，另複製至 `AES_Workspace/AES-PA-ASES`、`AES_Workspace/AES-CKRS`；`AES-PA-ASES`／`AES-CKRS` 為目錄／顯示別名，不改 upstream plugin ID、版本、tag、ZIP 或 license。
3. 掛載 AES、CKRS、PA-ASES FDE Stack、PA-ASES Blueprint Compiler；以 CKRS 研究、Blueprint Compiler 編制／修訂 AMBP，再以 FDE 方法與原生能力落實新版 AES。
4. 原生多子代理並行、Goal、PLAN／任務清單；以 JIT orchestration + HARNESS + LOOP + 動態 DAG 執行施工／升級→審查／檢查／測試→研究→RCA→修補→回歸→驗收。
5. 全棧工程 LOOP 最多 5 iterations，成功即停；AES runtime L3 delivery rounds 最多 3，兩者分層計數。
6. 過程、證據、產物與交付置於 `C:\Projects\Agent_Workspace\AES_Workspace`。
7. 使用本地授權憑證，把 AES 過程證據、產物與交付推送至 `shw097-team/AES`；憑證不得進 repo、log、argv 或報告。

## Preserved boundaries

- 不修改 `PA-ASES_Workspace`、`CKRS_Workspace`、`AES_Workspace/source` 的原 bytes；不修改上游 trust-root、tag、ZIP、release receipt、formal acceptance denominator。
- PA-ASES `PRODUCT_HOLD`／J5 pending、CKRS/AES license `PENDING`、`host_authenticity_verified=false`、`TEST_ENV_ONLY` 保持。
- 無真 telemetry／盲評不得宣硬預算、品質／成本優勢或 `1+1>2`；正式 release／OSS 仍 `NOT_AUTHORIZED`。
- 不新增第四 plugin、scheduler、第二 runtime、第二 canonical writer；Main 唯一 canonical writer，Maker／fresh reviewer／protected verifier 分離。

## Evidence

- `AES_Workspace/upgrade-2026.12.20-v03/PLAN.md`、`TASKS.md`、`DAG.md`、`LOOP-LOG.md`
- `AES_Workspace/freeze-manifests/BASELINE-FREEZE.json` 及兩份 SHA-256 inventory
- `AES_Workspace/upgrade-2026.12.20-v03/evidence/**`、`review/**`、`delivery/**`
