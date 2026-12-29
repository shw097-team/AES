# ACTION REQUIRED · trust-root 受控升格（B6）

> 需要：真正隔離且具 Administration 權限的管理面（或 Owner 本人）。
> 本 session 未執行，因無隔離管理面。

## 前置
- 現行 trust-root：`e15c28432887607878e10ef1fea9e37f8f758422`
- 升格目標：`cb52d44553dd2abf8a7265494cde63cadd129100`（fast-forward）
- 驗收候選：flat 分支 head（`session-2026-12-07-flat-*`；以下以 `<CAND>` 表示）
- Ruleset：`28907936`

## 步驟
1. 讀回 ruleset 狀態，確認為 `active`。
2. 暫時設為 `disabled`，並讀回確認。
3. 以管理憑證推送：`git push origin cb52d44…:trust-root`（僅 fast-forward）。
4. 立即恢復 ruleset 為 `active`，讀回確認。
5. 以 `ls-remote` 讀回 `refs/heads/trust-root`，確認等於 `cb52d44…`。
6. `repository_dispatch`（event `ambp-qualify`）：
   `candidate_sha=<CAND>`, `scope=product-thin`。
7. 等 run 完成，下載 `candidate-result` / `product-subject` / `attested-result`。
8. 驗證 `RESULT-MANIFEST.json`：verdict=PASS、product_subject.checks 共 **194**（identity+trusted_harness+192）全 true、required_checks 六項全 true。
9. 若任何一步失敗：將 trust-root 回復 `e15c284…`，恢復 ruleset，保留證據並回報。

## 失敗保護
- 推送前先確認本機 commit 物件存在且父提交等於現行 trust-root。
- Ruleset 恢復放在 `finally` 區塊；中斷後重新執行前先讀回實際狀態。
