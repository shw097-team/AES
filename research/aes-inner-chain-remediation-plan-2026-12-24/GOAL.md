# GOAL — AES 全棧內鏈完整可執行修復方案

## 主目標

把前兩輪 RCA、19 份歷史意圖文檔、全部 AES AMBP session 與最新 AES/CKRS/Compiler/FDE 實況，轉成**新 SESSION 可直接施工的完整 executable remediation solution**，覆蓋目前剩餘全部 P0/P1/P2 缺口並建立長期防再發閘門。

## 唯一基線

- 前兩輪研究：`research/aes-ckrs-loop-rca-2026-12-24/`、`research/aes-inner-chain-deep-rca-2026-12-24/`。
- 最新 committed 基線（本方案採用）：AES `6d38d96`/tag `v1.0.0`；CKRS `7104d26`/v0.7.0；PA `6333584`/0.5.0/0.4.0。
- AMBP canonical：`AES@6d38d96:AMBP/`（r14）。
- Workspace 在任務開始時已有其他 active session 的未提交變更；本方案**只能**把 committed 基線當作已證實基線，未提交 WIP 只可列 potential overlap / preflight conflict，不得當作完成。
- 本方案是研究交付，不修改產品 repo、AMBP canonical、Oracle、tag 或 history。

## 必要交付

1. Additive AMBP r15 remediation candidate：
   - exact 新增 REQ-AES-131..（不刪不改既有 r14 130 REQ）；
   - 對應 DAG tasks、write_scope、acceptance cases、traceability；
   - CR-REMEDIATION 與 Owner authorization draft；
   - 四 PACK + dag + discovery，並以 Blueprint Compiler 實際編譯成 valid 6-member bundle。
2. File-level implementation blueprint：
   - PA packaging／runtime resolution；
   - CKRS/PA CLI canonical consumption；
   - binding_v1/doctor/cache；
   - AMBP scope/CR/mirror/audit;
   - docs/tests/remote release；
   - rollback steps。
3. Machine-readable remediation plan/tasks/Oracle：
   - 每 gap→REQ→task→write_scope→AC→oracle→rollback；
   - P0/P1/P2 優先與 dependency；
   - no unsolved residue.
4. Reproducible validation harness：
   - preflight；
   - post-implementation acceptance runner；
   - clarity exact-set/Oracle consumption；
   - negative controls (stale cache / missing PA runtime / wrong scope / mirror mismatch / metadata-only tag / remote non-readback).
5. New SESSION runbook & copy-paste prompt。
6. Fresh adversarial review ACCEPT；JSON/secret/manifest；GitHub push + remote readback。

## 完成判準

- 每一已發現 gap 均有唯一 REQ/task/AC，不存在 orphan 或只文件 claim。
- Candidate bundle 經 `pa_ases compile` 或 compiler-v1 驗證成功，六 members/digests 有效。
- Oracle exact set 覆蓋全部 P0/P1 requirement，negative cases 完整。
- 新 SESSION 可按 RUNBOOK 由 clean committed base 直接開始施工，無需重做研究。
- 本地收據 `TEST_ENV_ONLY`；`host_authenticity_verified=false`。
