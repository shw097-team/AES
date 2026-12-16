# CONSTRUCTION GATE — READY（公開投影）

> **Historical only (read-only).** This is the retained AMBP r2 construction
> gate (C01–C10 historical APPLIED). It is not the current product runbook or
> current acceptance state; see `STATUS.md` and `plugin-dist/ckrs/`.

公開 Bundle digest：`71e293e821c5b1a0`；正式 formal root 只在私有 AMBP，不在此 Repo。

| 欄位 | 值 |
|---|---|
| status | **READY** |
| bundle revision | `2026.12.14-ckrs-2-public` |
| bundle_digest | `71e293e821c5b1a09d7d0362bbf673f7f98f1e5746ffa852472f6ccb9a7f9a6c` |
| subject_sha256 | `57490ce5e750dd6eb9e4ffd95ec6cc9db0894f5d22ee8c790fd2d8d79a65d5df` |
| formal root | 私有；`formal=true`、`scope OPEN` |
| product checkout | 私有 `product/c01` |
| ready task | **C01** |
| product acceptance | **NOT_RUN** |
| G05–G08 | **NOT_RUN** |

Owner 本輪明示（逐字）：「用戶授權，把修補新版升格為主用+授權可執行施工。」
授權摘要：`approvals/OWNER-CONSTRUCTION-AUTHORIZATION-2026.12.14.json`；範圍 C01–C10。

## 三層

1. 施工就緒：READY。
2. 切片就緒：C01 READY（私有 formal root 檢查通過）。
3. 產品驗收／發布：NOT_RUN／NOT_APPLICABLE。

## 公開邊界

- 公開 Bundle 與私有 Bundle 同 subject，但 PACK01 已去敏，digest 不同；不得互換。
- 公開 Repo 不持有正式 formal root，不能在此宣 formal activation。
- 直接 native `execute/import` 不是合法入口；私有 wrapper 才檢查 gate／formal／subject。
- C01–C10 尚未執行；不得把 READY 寫成產品 PASS。
