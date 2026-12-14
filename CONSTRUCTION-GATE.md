# CONSTRUCTION GATE — READY（公開投影）

本檔是公開投影的施工閘門閱讀版；機器判定以 `construction-gate.json` 為準。
公開 Bundle digest 前綴：`71e293e821c5b1a0`。正式 formal root 與 approval 只在私有 AMBP，不隨本 Repo 發布。

| 欄位 | 值 |
|---|---|
| status | **READY** |
| bundle revision | `2026.12.14-ckrs-2-public` |
| bundle_digest | `71e293e821c5b1a09d7d0362bbf673f7f98f1e5746ffa852472f6ccb9a7f9a6c` |
| subject_sha256 | `57490ce5e750dd6eb9e4ffd95ec6cc9db0894f5d22ee8c790fd2d8d79a65d5df` |
| formal root | 私有；`formal=true`、`scope OPEN`（不在此 Repo） |
| ready task | **C01** |
| product acceptance | **NOT_RUN** |
| G05–G08 | **NOT_RUN** |

## 三層

1. 施工就緒：READY（唯一 OpenSpec、DAG、Bundle、subject、工具路徑、Owner 採納）。
2. 切片就緒：C01 READY（私有 formal root 檢查通過）。
3. 產品驗收／發布：NOT_RUN／NOT_APPLICABLE。

## 公開邊界

- 公開 Bundle 與私有 Bundle 同 subject，但 PACK01 已去敏，digest 不同；不得互換或冒用。
- 公開 Repo 不持有正式 formal root，不能在此宣 formal activation。
- 直接 `pa_ases execute/import` 不是合法入口；私有 AMBP 的 wrapper 才檢查 gate／formal／subject。
- C01–C10 尚未執行；不得把 READY 寫成產品 PASS。
