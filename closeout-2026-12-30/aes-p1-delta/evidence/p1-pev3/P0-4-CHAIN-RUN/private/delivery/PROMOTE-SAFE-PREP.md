# Promote-Safe 部署準備（A05）

## 目的

取代歷史 `promote.py` 的停保護路徑。此工具只做 **fail-closed 驗證與安全計畫**，不連網、不讀憑證、不停 ruleset、不寫 protected ref。

## 工具

- `delivery/tools/promote_safe.py`
- `delivery/tools/tests/test_promote_safe.py`（9/9 PASS）

## 必要輸入

由真正隔離且有權的管理面提供：

- exact candidate SHA、run id/attempt
- qualification verdict、scope、product_subject required/ok/required_checks_ok
- artifact digests
- 實際 ruleset enforcement／bypass actors
- 實際 main current SHA／ancestor／default branch
- 平台 `pa-ase/qualified` 的 exact subject/source/conclusion
- method（僅允許 `protected-workflow-pr-merge` 或 `approved-fast-forward`）
- freshness

## 拒絕條件

`THIN_SCOPE`、`PRODUCT_SUBJECT_NOT_OK`、`RUN_ID_MISMATCH`、`CANDIDATE_MISMATCH`、`RULESET_NOT_ACTIVE`、`BYPASS_ACTORS_PRESENT`、`CANDIDATE_NOT_ANCESTOR`、`REQUIRED_CHECK_*`、`UNSAFE_METHOD`、`STALE_OR_UNKNOWN_FRESHNESS`。

## 明確禁止

- 停用／降級 ruleset
- force push 或覆寫 protected ref
- 以 Maker 自核 hash、latest run、CI SUCCESS 代替 exact subject
- 執行歷史 `promote.py` 停保護路徑

## 現況

本工具是部署準備，不是升格授權。實際 GO 仍須由隔離有權管理面以真實資料執行並讀回；Maker 不自行 GO。
