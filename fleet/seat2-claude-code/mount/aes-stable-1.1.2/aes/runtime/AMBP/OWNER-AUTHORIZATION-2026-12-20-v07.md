# Owner Authorization — AES v0.5.0 升格主用、發布、併入 main，以及安裝用 ZIP（2026-12-20）

| 欄位 | 內容 |
|---|---|
| 授權 | Owner 2026-12-20 本回合明確指令：進行 0.5 的升格主用、發布、併入 REPO 的 MAIN；產出 0.5 的完整 zip，供用戶在 CODEX 安裝使用，並供在 GPT 私人建立＋安裝外掛程式 |
| Product version | `0.5.0` |
| AMBP revision（規範快照） | `2026.12.20-r6`（本次另以 Owner v07／CR-AES-020 的 release promotion 指示更新發布狀態） |
| Release status | `MAIN_PRIMARY_RELEASED_V0_5_0` |
| Release tag | `v0.5.0` |
| 目的 repo | `shw097-team/AES` main |

## 授權範圍

1. 將 AES v0.5.0 由候選施工基線升格為 **主用（MAIN_PRIMARY）**，並發布 v0.5.0、併入 `shw097-team/AES` main。
2. 產出可用於 Codex 本地安裝與 GPT 私人外掛建立的 AES 0.5.0 完整 plugin zip（portable plugin manifest＋skill＋self-contained runtime＋CLI wrapper）。
3. 更新 release 文件、plugin-dist、README 安裝說明與 release manifest；推送 main 並做遠端讀回。

## 不變邊界

- `host_authenticity_verified=false`、`TEST_ENV_ONLY`；不宣稱 host attestation、無限制 Native Plan E2E、正式 qualification 或 J5。
- PA-ASES `PRODUCT_HOLD`／J5 pending；CKRS/AES license `PENDING`；CEE `DESCRIPTIVE_ONLY`；CKRS v0.5.0 唯一基線。
- 原始上游 `PA-ASES_Workspace`、`CKRS_Workspace`、`AES_Workspace/source` 未修改；上游 CKRS／PA-ASES repo 已凍結，未來更新集中 AES repo 與 AES 系列。
- R2-P8 仍 PLANNED；任何 R2-P8 工作需另案 CR。
- 本次 release 為 Owner 明示的 AES package 升格／發布，不修改 PA-ASES／CKRS 的外部 qualification、trust-root 或 license 狀態。
