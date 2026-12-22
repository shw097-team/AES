# Fresh-Context Independent Review（T09，2026-12-21）

審查者：fresh-context 唯讀子代理（未修改檔案、未 commit／push、未讀取憑證）。

## Findings

| ID | 嚴重度 | 問題 | 處置 |
|---|---|---|---|
| P1-1 | P1 | 中間狀態下 `DELIVERY-MANIFEST.json` 與還原後的 `evidence/security/secret-scan.json` hash 不一致，`verify-manifest` 得 337/336 verified、hash_mismatch。 | 修正流程：所有受管檔案凍結後，執行最終 secret scan（寫入現行 `evidence/security/secret-scan.json`），再重建 `DELIVERY-MANIFEST.json`，最後立即驗證；其後不再修改任何受管檔。 |
| P2-1 | P2 | PA `test_cli_exit_codes` 在已斷言 `verdict == PASS` 後仍只檢查 `rc in (0, 1)`，未鎖定 PASS 必回 0。 | 改為 `assert rc == 0`，並重跑測試檔（38 passed）與 PA 全量回歸。 |

## 已核對通過

- CEE 退役 claim 寫入邊界硬化：`synergy` 與非法 `claim_scope` 在 preregistration／trial 各層被拒；mirror 檔一致；`tests/test_cee.py` 33 passed。
- CKRS `VERSION.json` 僅修正 `toolchain.blueprint_compiler` 0.3.4 → 0.3.5；plugin tree 未變，doctor 仍 `VERIFIED_READBACK`。
- 既有 main／tags／release ZIP 未被改寫；owner 裁定（全部非阻斷）已記錄；無 rules／branch protection 變更。
- 無 P0 發現。

## 限制

- CEE 只硬化 `preregister`／`record_trial` 寫入邊界，未重新驗證已存在／手改舊 state；不得宣稱 AC-AES-63 或整體 R2-P8 完成，AMBP 狀態維持 `PLANNED`。
- Reviewer 未讀取本機憑證；exact-local-token 掃描由 Main 執行 `secret_scan.py` 並凍結結果。
- 推送與遠端 readback 在審查修正完成後執行，結果另存 `remote-readback.json`。

