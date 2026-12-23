# HANDOFF — AES v1.0.0 全棧 AMBP r14（給下一 SESSION）

## 1. 現況
- **狀態**：`AMBP_AUTHORIZED_FOR_CONSTRUCTION`（Owner 已明確授權依本 r14 AMBP 進行全量施工（授權見 `OWNER-AUTHORIZATION-2026-12-23-r14-construction.md`）；本包已通過 self-check、checker negative tests 與 fresh independent review ACCEPT；runtime v1.0.0 與 Release 尚未實作，施工前仍依 ABAR/Grant/Lease/FSAR 分層與 P0 CR gates 取得正式收據，不得宣稱 runtime/Release 已完成。）
- **Canonical 成品**：`deliverable/AMBP/`（README、IMPLEMENTATION-ENTRY、MASTER-BLUEPRINT、sources.json、blueprint/01..04、openspec/、bundle/、WORKSTREAMS.tsv、TRACEABILITY.tsv、dag.tsv、acceptance/cases.tsv、TOOLCHAIN-REGISTRY.json、TOOL-COVERAGE.md、governance/CR-REGISTER.tsv）
- **Digest**：bundle `3bfb9bf05124b225904afa37799c16b7329733fbdec2563c053c5d0099d4dde4`；content `911fe03d0b23c23d9cd2c82988c2a55271b7d5ebfa61f7045c88b5c665407b39`；sources `4c43ee634f0f9babfef81de5518892c8ca9f230bc42274365c6e3a7a5c328b96`
- **Review**：ACCEPT（0 blocking；sha256 `d2fb53965e4148fe7f390f336fa1c59bcc6de8985838b3df875b69baee76fdf7`；bundle `3bfb9bf05124b225904afa37799c16b7329733fbdec2563c053c5d0099d4dde4`；content `911fe03d0b23c23d9cd2c82988c2a55271b7d5ebfa61f7045c88b5c665407b39`；sources `4c43ee634f0f9babfef81de5518892c8ca9f230bc42274365c6e3a7a5c328b96`）
- **Owner 施工授權**：`OWNER_AUTHORIZED` → `AMBP_AUTHORIZED_FOR_CONSTRUCTION`（授權檔 `OWNER-AUTHORIZATION-2026-12-23-r14-construction.md`；sha256 `776df0416bef4f51b6631d61d416db4259cccc64d44bd4772fb4e3d2b70469e8`）。
- **交付**：交付分支 `research/aes-v1.0.0-ambp-r14-2026-12-23`；最終 commit/remote readback 以 `delivery/remote-readback.json`、`delivery/readback-verification.json` 動態 receipts 為準。
- **套件根**：`C:\Projects\Agent_Workspace\AES_Workspace\research\aes-v1.0.0-ambp-r14-review-2026-12-23\`

## 2. 本輪進度
- 3 並行唯讀子代理 + 主執行緒獨立審查；r13 套件唯讀保留。
- r14/fresh review ACCEPT（sha256 `d2fb53965e4148fe7f390f336fa1c59bcc6de8985838b3df875b69baee76fdf7`）；final-gate PASS（18/18）；destructive negatives 19、checker negative 4×2；CLEANUP-MANIFEST。
- 交付：GitHub r14 branch push、remote readback、verify_delivery 已完成。

## 3. 下一 SESSION 真正要做的事（不在本 AMBP 交付範圍）
1. 讀 `deliverable/AMBP/IMPLEMENTATION-ENTRY.md`、`MASTER-BLUEPRINT.md`、`WORKSTREAMS.tsv`、`governance/CR-REGISTER.tsv`。
2. 取得 Owner CR/ABAR/Grant；在候選 worktree 實作 v1.0.0，不得 MVP/切片；G00–G06 後依序 E01–E12，E11/E12 完成後才進 G07 Native E2E，再 G08 release/readback。
3. 關閉 20 條 CR（17 P0 + 3 P1）：版本/live binding、RRR/ABAR、唯一 terminal、plan invalidation/UNKNOWN/resume、真 host raw、SBB 雙消費、六 payload/legacy、A1/A2、242 語義、AIKD raw/NRTV、QMD/ACL、CEE、prefab、install/readback/rollback、tool anti-degradation、release grant。
4. 真 Native E2E 與真入口 install/rollback/readback 完成後才可宣稱 runtime/Release；否則保持 `TEST_ENV_ONLY`/`host_authenticity_verified=false`/`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`。

## 4. 可重跑驗證
```powershell
cd C:\Projects\Agent_Workspace\AES_Workspace
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
$r='research\aes-v1.0.0-ambp-r14-review-2026-12-23'
python -B "$r\scripts\run_checks.py"
python -B "$r\scripts\run_checker_negative_tests.py"
python -B "$r\scripts\verify_delivery.py"
$env:PYTHONPATH='C:\Projects\Agent_Workspace\AES_Workspace\AES-PA-ASES\src'
python -B -m pa_ases bundle-info --bundle "$r\deliverable\AMBP\bundle"
```
注意：`scripts/build_all.py` 重建 sources/PACK/bundle/postprocess/docs；compiler created_at 會令 bundle_digest 改變；任何 in-subject 修改後必須重跑 checks/negative/fresh review/delivery。`finalize_r14.py --phase pre|final` 依實際 receipts 重建狀態文件；admitted 只在 final-gate PASS + fresh review ACCEPT + negative receipt OK 時寫入。

## 5. 關鍵檔案
- AMBP：`deliverable/AMBP/README.md`、`IMPLEMENTATION-ENTRY.md`、`MASTER-BLUEPRINT.md`、`sources.json`、`bundle/bundle.json`、`WORKSTREAMS.tsv`、`TRACEABILITY.tsv`、`acceptance/cases.tsv`、`TOOLCHAIN-REGISTRY.json`
- 自檢：`checks/SELF-CHECK-REPORT.md`、`checks/summary.json`、`checks/final-gate.json`、`checks/independent-review.json`、`checks/checker-negative-tests.json`、`checks/remediation-log.md`、`checks/task-ledger.json`
- 交付：`scripts/`、`delivery/`（manifest、SHA256SUMS、secret-scan、remote-readback、readback-verification）
- 證據：`lanes/r14-*.md`、`lanes/r14-INTEGRATION.md`、`inputs/source-index.json`、`evidence/`

## 6. 禁止事項
- 不把 `AMBP_ADMITTED_READY_FOR_IMPLEMENTATION` 說成 runtime v1.0.0/Release 完成或 host attestation。
- 不把 242 教程機械索引說成語義 PASS；不把 planned AC 說成已執行 PASS。
- 不新增第四 runtime/planner/scheduler/daemon/第二 canonical writer；不改歷史 tags/ZIP/evidence/ruleset。
- in-subject 變更後不得重用舊 digest/舊 `checks/independent-review.json`，必須 fresh review。
