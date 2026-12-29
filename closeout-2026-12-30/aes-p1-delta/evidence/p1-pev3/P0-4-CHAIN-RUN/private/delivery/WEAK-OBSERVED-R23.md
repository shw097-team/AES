# Observed 語義補強（R23）

r2 §5 指出 AC10/AC14–17、T-E2E、P0-50 的既有 observed 偏薄。下列為**本地補充證據**；不改變受保護 run 或正式 verdict。

| case | 現有 observed | 弱點 | 本地補充 | 仍缺 |
|---|---|---|---|---|
| CTRL01:AC10 | HOLD / ORACLE_WRITABLE_BY_SUBJECT | 只是 layout 檢查 | `AC10-REAL-DENIAL.json`：候選樹不含 oracle/runner/receipt；trust-root 受 ruleset 保護；歷史 tamper push GH013 | 受保護 run 的真拒絕 |
| CTRL01:AC14 | revise/execute/v1_stable | 無 vN+1 獨立資格 | `SELFHOST-R20.json`（revise+assurance PASS_LOCAL） | 受保護 vN+1 qualification |
| CTRL01:AC15 | build/install/run 版本 | 非空 workspace | `CLEAN-REBUILD-R23.json`：空目錄、tree digest 不變、pytest、chain COMPLETE | 受保護 run |
| CTRL01:AC16 | home/upload | 未綁 qualified digest | `DELIVER-R22-LOCAL.json` install/readback | 同 digest 正式交付 |
| CTRL01:AC17 | guide 字串＋CLI | 無 Owner 無碼見證 | `GUIDE-CHECK.json` 6/6、UI 中文上傳 | Owner 見證 |
| SRC04:P0-50 | build/install/rollback | 無指南/備份還原 | `DELIVER-R22-LOCAL.json`（backup/restore/rollback 8/8） | 受保護 run |
| SRC06:T-E2E | exit/bundle/install | 薄旗標 | `CLEAN-REBUILD-R23.json`、`SELFHOST-R20.json` | 受保護 verifier/handoff |

結構化資料：`WEAK-OBSERVED-R23.json`。正式 consumer 仍需以受保護 run 重判；本包只補語義與本地可重跑證據。
