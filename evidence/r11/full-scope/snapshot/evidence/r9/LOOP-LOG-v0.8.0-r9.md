# AES 全棧 LOOP LOG — v0.8.0 / AMBP r9（2026-12-21）

工程 LOOP 迭代 1..3（≤5），產品 delivery 三輪上限未被使用或重置。

## Iteration 1 — research / analyse / extract
- research：讀取 HANDOFF、CLOSEOUT、Blueprints 01–04、r8 sources/acceptance、藍圖與討論；交叉比對外部方案（Native Codex、OpenSpec 2.4.1、mise、REA 7.2.0、zizmor、外部評測 suites、重複控制面框架）。
- review：gate G0–G2 規劃；決定新增 12 REQ、18 DAG、20 AC；不改歷史 r8/tags/bytes。
- test：建立 baseline 184 passed / 2 skipped；選定 AMBP r9 版本基線 0.8.0。

## Iteration 2 — execute / test / rca / repair
- execute：實作 closure.py、tool_realization.py、capability_routing.py、purpose.py、closure_preflight.py、edl_dogfood.py；profile purpose/nonblocking；CLI closure/tools/capability/purpose；CI pinned CKRS sibling/workflow/lock；contract process probe fixture。
- test：第一次全量 184→200 passed 但 12 failed（docs PLANNED 字樣、closure baseline orphan、CLI --out、native pin、workflow pytest 命令、RELEASE-v0.8.0.md 缺失、e2e 未重生）。
- rca：逐項分類文件漂移 / 測試夾具 / CLI 缺欄 / 版本 artifact；repair：修正 validate_contract cohort 條件、補 --out、修 test fixture、重生 e2e vNext 證據、docs 改寫、workflow 指令統一。
- regression：第二輪 200 passed / 2 skipped，唯一失敗為 evidence/r9 尚未生成。

## Iteration 3 — evidence / acceptance / deliver
- test：PA 750 passed / 1 skipped；CKRS plugin-dist 45 passed；EDL Tier B IMPROVED；closure preflight 正負測；secret scan 0 findings；isolated install probe tree match + LKG v0.7.0。
- acceptance：AC-AES-78..97 全 PASS_TESTED（AC-93 DOC_CONTRACT_TESTED）；AMBP r9 bundle compile + verify；DELIVERY-MANIFEST rebuild + verify；final AES pytest 201 passed / 2 skipped。
- deliver：commit + push main + tag v0.8.0 + remote readback；歷史 tags/bytes/r8 evidence 保留；無第四 runtime/scheduler；claim ceiling TEST_ENV_ONLY。
