# Evidence Ledger — AES-PA-ASES FDE Stack R0

> 所有本地收據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；外部資料 `SEARCH_SURFACED + ATTACHMENT_CITED`，非 DIRECT_U1。`research_status=LIMITED`，`claim_ceiling=PLAN_ONLY`。

| ID | 主張 | 證據／定位 | 類型 | 狀態／上限 |
|---|---|---|---|---|
| E01 | 主計畫 `plan.1` 2347 行；格式 PASS，研究／施工／Release FAIL-CLOSED；PLAN_ONLY | 《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:3-15,2342-2347 | 文件＋JSON | 非研究／施工准入 |
| E02 | AES main `6a11fa98…`；0.11.0/r12；manifest 903 verified；loop STRUCTURAL_PASS_ONLY | `aes-main-version.json`、`aes-manifest-verify.json`、`aes-loop-status.json` | LOCAL_COMMAND | 舊 subject，非 v1 |
| E03 | PA-ASES HEAD `cca5fbe…`；PA CLI 0.1.0；plugin-dist FDE 0.2.0、ZIP SHA `8df9acbd…` | `paases-head.txt`、`paases-cli-version.txt`、`plugin-dist/pa-ases-fde-stack/plugin.json:4` | LOCAL_COMMAND | 可驗 local bytes |
| E04 | AES profile:13／lock:55／AGENTS:14 宣告 FDE 0.4.0；lock:59 ZIP pin 等於 local 0.2.0 ZIP | `AES/core/profiles/aes-joint.json:13`、`AES/core/AES.lock.json:55,59` | LOCAL_SOURCE | **P0 label vs bytes 不一致** |
| E05 | mounted FDE 0.4.0 cache 只含 metadata＋5 skills＋4 refs；與 local 同 skills/refs；無 src/scripts/tests；displayName 仍 -0.2.0 | `fde-plugin-version-matrix.json:1-80` | LOCAL_INVENTORY | **METADATA_ONLY**，非 runtime 升級 |
| E06 | `compiler.py` pre-existing dirty +6 行；worktree SHA `a17f…` vs HEAD blob `4302…`；未提交、無 digest/consumer/tests | `paases-preexisting-dirty-diff.txt`、`paases-dirty-compiler-sha256.txt`、`paases-repo-status.txt` | LOCAL_COMMAND | 非 canonical；未改動 |
| E07 | CKRS mounted 0.7.0 tree `5419…` vs product pin 0.6.0 tree `6ec1…`；doctor `BINDING_MISMATCH` | `aes-doctor.json`、`ckrs-version.json` | LOCAL_COMMAND | 跨核心 BLOCKED |
| E08 | 78 檔本地 inventory；11 附件、10 教程、19 PA repo、5 plugin、7 PA tests、14 AES、12 prior R0 | `source-inventory.json`、`source-manifest.json` | LOCAL_INVENTORY | 機械來源地圖，非逐句語義 |
| E09 | 3 個原生唯讀子代理（主計畫／藍圖與前案／repo+runtime）；2 exact search ledger 27/1488 hits | `native-plan/native-plan.json`、`searches/*/query-ledger.json` | HOST_SUBAGENT_LANE＋LOCAL_SEARCH | 子代理只是候選；需 Main 整合 |
| E10 | r12 FSAR 舊 subject、ACCEPT、host false、14 active＋92 inherited、7 advisory；A1/A2 為 P0 問題 | 前回合 fullstack fsar-review.json；《研究計劃》:90-93,901-899 | PRIOR_LOCAL | 不得借給 v1 |
| E11 | evidence-verify 2 claims、8 records→1 independent origin、2/2 INSUFFICIENT | `evidence-case.json`、`evidence/evidence-result.json` | LOCAL_COMMAND | `LIMITED`，無 VERIFIED |
| E12 | challenge query `"status": "PASS"` 對 4 個 candidates 實跑；0 match → RESISTED | `challenge-case.json`、`challenges/o6/challenge-result.json` | LOCAL_COMMAND | 本地掃描，非全網／語義 |
| E13 | 報告 strict audit：0 missing dimensions、48 locators、source coverage 1.0、errors [] | `report-audit.json` | LOCAL_COMMAND | 確定性 heuristic，非真偽證明 |
| E14 | 外部 2026-11-01 後論文／網站只 SUPPORT；無 local matched telemetry | `external-research.md`、`source-manifest.json.external_support` | WEB_SEARCH_SURFACED | 無 DIRECT_U1、不升 VERIFIED |
| E15 | 40 FJ、18 engineering gates、54 tests、12 packages、12 research gates、CR 27 P0/13 P1/1 nonblocking | `plan-machine-summary.json`、`fde-plan-dag.json` | PARSED_JSON | 全 NOT_RUN／未決，非 PASS |
| E16 | PLAN/TASKS/DAG/current-state gaps 24 項/coverage 80 項/source manifest 78 entries | `PLAN.md`、`TASKS.md`、`fde-plan-dag.json`、`tasks.json`、`current-state-gap-matrix.csv`、`coverage-matrix.csv`、`source-manifest.json` | LOCAL_ARTIFACT | 研究交付物，非認證 |
| E17 | 四個核心 gaps 經 O1b/O3b 定向重讀仍 OPEN；無 host 真 raw／CEE telemetry／fresh FSAR | `gap-closure.md`、`research-report.md` | LOCAL_SYNTHESIS | 不可假 COMPLETE |
| E18 | delivery manifest 只保證相對路徑、bytes、SHA 一致；不代表研究真偽或授權 | `delivery-manifest.json`、`manifest-verify` receipt | LOCAL_TOOL | 結構完整≠語義驗收 |
