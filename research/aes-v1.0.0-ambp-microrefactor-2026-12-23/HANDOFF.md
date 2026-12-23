# HANDOFF — AES v1.0.0 AMBP 2026.12.23-r13（給全新 SESSION）

## 1. 一眼看懂的現況
- **狀態**：`AMBP_ADMITTED_READY_FOR_IMPLEMENTATION`（本回合 fresh review ACCEPT、0 blocking；18/18 self-check PASS）。
- **Canonical 成品位置**：`deliverable/AMBP/`（不是候選、不是 archive、不是可棄層）。
- **必須先讀**：
  1. `deliverable/AMBP/IMPLEMENTATION-ENTRY.md`
  2. `deliverable/AMBP/MASTER-BLUEPRINT.md`
  3. `deliverable/AMBP/sources.json` / `WORKSTREAMS.tsv` / `dag.tsv` / `TRACEABILITY.tsv`
  4. `checks/SELF-CHECK-REPORT.md`、`checks/summary.json`、`checks/independent-review.json`、`checks/checker-negative-tests.json`
  5. `deliverable/AMBP/governance/CR-REGISTER.tsv`
- Build digest：`dc3d83e0bed291fe93b405e235cb722d661ab7967e57b780e88aa87518dfed69`；最終 review sha256：`73a44e7950092136aec0b38c91da50f9df914ad9fbe066883f7feb9897dac84e`（reviewer_context=FRESH_INDEPENDENT，verdict=ACCEPT，blocking=0）。
- 本地套件根：`C:\Projects\Agent_Workspace\AES_Workspace\research\aes-v1.0.0-ambp-microrefactor-2026-12-23`
- 遠端分支：`research/aes-v1.0.0-ambp-r13-2026-12-23`（repo `shw097-team/AES`；[交付目錄](https://github.com/shw097-team/AES/tree/research/aes-v1.0.0-ambp-r13-2026-12-23/research/aes-v1.0.0-ambp-microrefactor-2026-12-23)）。`delivery/remote-readback.json` 是 branch head / commit 的最終 readback 權威（readback follow-up commit）。

## 2. 已完成（不要重做）
- 跨 SESSION 整合：5 份藍圖／研究計劃＋討論＋10 卷 AI 教程＋6 組前序 R0 研究收斂包；來源索引 354 檔（核心 21 + 前序研究 333）。
- AMBP：130 REQ（r12 106 全文保留 + v1 24）；208 DAG（全部 208 co-reach FINAL、acyclic）；228 AC；78 active workstreams（R0 18、E/K/BC/FDE/CORE 各 12）+ 11 gates；130/130 traceability rows，742 個相對來源引用全部可解析。
- 工具：229 named entries；229/229 `required_by` canonical `REQ-AES-NNN`（683 tokens，0 裸數字/空/重複/未知）；TOOL-COVERAGE 229 rows 全欄同步；8 mandatory `ACTIVE_REQUIRED`；30 ADR 定義；11 structured TRC fields；10 not-covered 明列。
- 自檢與修補：18/18 PASS（destructive/source-reverse/drift/coverage/anti-degradation/feasibility/single-owner/Native-E2E blueprint/unattended/conflict/blocker/governance/final-gate）；4 個 checker 負例全部 fail-closed；round1–5 所有 blocking 已修補並封存，round6 ACCEPT。
- 工程衛生：`CLEANUP-MANIFEST.json`、`checks/reviews/` 封存、空目錄清理、AES main clean。
- 上傳：branch 已推送；先前 tool-canonical 修復 package commit `404c725863ad1e037c42847344ba48ce8218e67b`（readback `c35e525b4039931ed91b4bdbac39be2281b240b8`）；本次最終修正、CLOSEOUT/HANDOFF 與最新 readback commit 以 `delivery/remote-readback.json` 為準。**舊 commits cd96eb6/99e8329 是錯誤版本，禁止採用。**

## 3. 尚未完成（下一 SESSION 的真正工作）
本交付是 **AMBP 定案**，不是 runtime v1.0.0。下一 SESSION 應以 `WORKSTREAMS.tsv` 全量施工，禁止只做 MVP／切片／P0-only；階段只排序、最終全量落地：
1. 先核對 Owner 授權、20 條 CR、`IMPLEMENTATION-ENTRY.md`；依 AMBP 取得正式 CR/ABAR/Grant 後才可在候選 worktree 修改 AES/PA/CKRS runtime；不動 main 直到授權。
2. 按 `MASTER-BLUEPRINT.md` §7 / `dag.tsv` 執行 R0→K/BC/FDE/CORE→E→Gates：
   - P0 先關：CR-V1-01/02 版本與 live binding；03 RRR/ABAR；04 RoundGuard 唯一 terminal；05 plan invalidation/UNKNOWN/resume；06 真 host raw；07 SBB 同 digest 雙消費；08 六 payload/legacy；09 A1/A2 pytest；10/11/12 242 語義/AIKD/QMD；13 CEE；14 prefab；15 install/readback/rollback；19 tool anti-degradation；20 release readback。
   - `CORE-01..12`、`BC01..12`、`FDE-01..12`、`K01..K12`、`R0-01..18`、`E01..E12` 全屬 active；不得移除任何 family 或把必要義務降 optional。
3. 施工要有一套真正 Native E2E 收據（Goal/Plan/subagent/worktree/resume/Grant/Lease/Effect→orchestrator.verify_accept(MISSION)），否則保持 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；真入口 install/readback/rollback 和 fresh FSAR 皆不可省。
4. 完成後才談 v1.0.0 Release；Release 缺口未關即 HOLD，保留 `CR_OPEN` 與誠實邊界。

## 4. 立即可以跑的唯讀檢查
```powershell
cd C:\Projects\Agent_Workspace\AES_Workspace
Get-Content -Raw research\aes-v1.0.0-ambp-microrefactor-2026-12-23\deliverable\AMBP\IMPLEMENTATION-ENTRY.md
Get-Content -Raw research\aes-v1.0.0-ambp-microrefactor-2026-12-23\deliverable\AMBP\WORKSTREAMS.tsv
Get-Content -Raw research\aes-v1.0.0-ambp-microrefactor-2026-12-23\deliverable\AMBP\governance\CR-REGISTER.tsv
$env:PYTHONPATH='C:\Projects\Agent_Workspace\AES_Workspace\AES-PA-ASES\src'
python -B -m pa_ases bundle-info --bundle research\aes-v1.0.0-ambp-microrefactor-2026-12-23\deliverable\AMBP\bundle
git -C AES status --short --branch
```
注意：`scripts/run_checks.py` 會重寫 `checks/*.json` 與時戳；重新交付前必須重跑並更新 manifest/readback；不要把它當無副作用 read-only 指令。`scripts/build_ambp.py` 會重寫 `deliverable/AMBP` 並重編 bundle（目前 canonical bundle digest 已被本輪 fresh review 對應；若改內容需重新 fresh review）。如要重新驗證 checker 負例，先讀 `checks/checker-negative-tests.json` 與 `scripts/run_checks.py` 的 tool-coverage 段；勿只改摘要。

## 5. 關鍵檔案／證據索引
- AMBP：`deliverable/AMBP/MASTER-BLUEPRINT.md`、`README.md`、`IMPLEMENTATION-ENTRY.md`、`blueprint/`、`openspec/`、`bundle/`、`acceptance/cases.tsv`、`dag.tsv`、`WORKSTREAMS.tsv`、`TRACEABILITY.tsv`、`TOOLCHAIN-REGISTRY.json`、`TOOL-COVERAGE.md`
- 自檢：`checks/SELF-CHECK-REPORT.md`、`checks/summary.json`、`checks/final-gate.json`、`checks/checker-negative-tests.json`、`checks/remediation-log.md`、`checks/reviews/round1..5-*`
- 最終獨立審查：`checks/independent-review.json`（ACCEPT）、`checks/independent-review-raw.md`
- 本次 late closure plan/tasks：`PLAN-LATE-REVIEW-CLOSURE.md`、`TASKS-LATE-REVIEW-CLOSURE.md`
- 研究證據：`lanes/lane-requirements.*`、`lanes/lane-tools-workstreams.*`、`lanes/lane-reverse-tutorial-audit.*`、`lanes/INTEGRATION.md`
- 命令基線收據：`evidence/aes-version.json`、`evidence/aes-doctor.json`、`evidence/aes-loop-status.json`、`evidence/aes-manifest-verify.json`、`evidence/late-review-toolchain-mount.json`
- 衛生：`CLEANUP-MANIFEST.json`
- 交付：`delivery/delivery-manifest.json`、`delivery/SHA256SUMS.txt`、`delivery/secret-scan.json`、`delivery/remote-readback.json`
- 歷史 CLOSEOUT：`CLOSEOUT.md`

## 6. 禁止事項 / 常見陷阱
- 不要把 `AMBP_ADMITTED_READY_FOR_IMPLEMENTATION` 說成 v1 runtime 已完成或已 Release；不要把論文數字、r12 pytest、loop `STRUCTURAL_PASS_ONLY` 當 v1 實證。
- 不要把 242 教程機械索引說成語義 PASS；不要把 58 curated 說成全冊 quality。
- 不要重用舊 branch commits `cd96eb6…`／`99e8329…`；目前 branch head 與最終 readback 以 `delivery/remote-readback.json` 為準。
- 不要新增第四 runtime/planner/scheduler/daemon/第二 writer；不要改歷史 tags/ZIP/evidence 或 GitHub ruleset。
- 不要把 `deliverable/AMBP/` 搬進 archive 或當候選；它已是 admitted 成品，但 runtime 施工另有 Grant/FSAR gate。
- 任何 in-subject 修改完都要重跑 self-check、fresh review、manifest、remote readback，不得只手改摘要。
