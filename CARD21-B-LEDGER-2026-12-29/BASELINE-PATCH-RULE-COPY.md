# 基線 patch 規則（卡21 副本）

權威文件：`AES/AMBP/governance/BASELINE-PATCH-RULE.md`。

- 機械 gate：`AES/src/aes/r23/baseline_patch_gate.py`，CLI `aes r23 baseline-patch-gate --input … --root … --out …`。
- 只允許 `FAKE_COMPLETION` patch 凍結基線 `v1.1.2-p2-20261229`；能力擴張走 MAKER。
- 必須有 Owner 授權檔、delta 重驗（綁現行 subject、negative matrix 綠、mutation red）、無受保護歷史路徑變更。
- 卡30/31 目錄目前不存在（開工/結束唯讀指紋一致）；policy_runtime 邊界與卡30 delta 通知以共用收據帳摘要為準。
