# v0.2.0 交付讀回與 clean-clone 驗證（receipt 位置說明）

v0.2.0 主用版本（MAIN_PRIMARY）的最終 remote readback 與 clean-clone 驗證必須針對 push 後的 final commit 產生，該 receipt 不能包含在它自己驗證的同一個 commit 內（固定點限制，歷史 v0.1.0 亦同）。因此：

- **receipt 實際位置**：`C:\Projects\Agent_Workspace\AES_Workspace\upgrade-2026.12.19-r2\delivery\readback-v02.json`（git ls-remote + GitHub API/remote 讀回的 branch/commit/tree 與本地一致性）、`clean-clone-verify-v02.json`（新 clone 該 commit，執行 `aes doctor`、`verify-manifest`、pytest 摘要與 SHA-256 驗證）、`final-report.md`（本輪交付報告）。
- **repo 內證據**：`evidence/loop/LOOP-LOG.md`（Iteration 1–3）、`docs/LOOP-REPORT.md`、`evidence/review/fresh-review-4.md`、`evidence/tests/pytest-receipt.json`（107 tests）、`evidence/e2e/e2e-summary.json`、`evidence/research/ckrs-v02-upgrade/*`、`AMBP/acceptance/cases.tsv`（AC-AES-01..26；AC-26 於 push/readback 完成後標 PASS_TESTED）、`DELIVERY-MANIFEST.json`（重建後 verify PASS）。
- **v0.1.0 歷史收據**：`evidence/delivery/readback-C.json`、`readback-D.json`、`clean-clone-verify-C.json`、`clean-clone-verify-D.json` 保留不動，屬於 v0.1.0 歷史，不得當作 v0.2.0 證據。

備註：`AC-AES-18`（v0.1.0 的遠端 readback 案例）在 v0.2.0 由 `AC-AES-26` 承接；所有 receipt 均為 local/candidate 證據（`TEST_ENV_ONLY`），不構成正式 release、J5、遠端 required check 或 host authenticity。
