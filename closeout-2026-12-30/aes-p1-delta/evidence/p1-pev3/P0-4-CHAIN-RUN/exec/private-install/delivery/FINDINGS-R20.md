# R20–R22 Findings

每個 finding 都有可重跑證據；drift 數字由 `status_consistency` v2 實際輸出。

| ID | 嚴重度 | 狀態 | 摘要 |
|---|---|---|---|
| F-R20-01 | HIGH | FIXED | R19 status checker 三個漏判：跳過「證據：」行、漏掃 HANDOFF/SESSION-REPORT/CLOSEOUT、未核對逐案分類。修正前 24 findings。 |
| F-R20-02 | HIGH | FIXED | CLOSED-CHECKLIST 把 11 個已執行案例仍列為待辦（T27/T28/T08/AC09/T21/T29/G0/T13/T16/PB-G06/PB-G08）；G10 分類錯置。 |
| F-R20-03 | MEDIUM | FIXED | JQ-5D snapshot 221/70、JQ-5D.md 剩餘 70、ACCEPTANCE-REPORT 214 案/77/88、REMAINING-COVERAGE 91 案，全部過期。 |
| F-R20-04 | HIGH | FIXED | 4 案證據宣稱「trust-root unchanged at c44da83」（T20/T17/T-CI/T-WRITER，兩份文件 8 處）；現行為 fb7c1a6。 |
| F-R20-05 | MEDIUM | FIXED | R23 以 Maker 認證下載三個 artifact，SHA256 與控制包表完全相符；BINDINGS-R22 32/32 PASS（artifact digest 與 API 一致）。 |
| F-R20-06 | MEDIUM | FIXED | 指定 Maker 檔存在於 `API KEY\PA-ASES Maker (restricted).txt`（與 R 根 `_API.txt` 同 token）；身份 shw097。注意該 token 仍具 repo admin:true，F1 未解。 |
| F-R20-07 | HIGH | OPEN | main@4652d8d tasks.md 勾 9/12；R20 稽核 0/12 具退出證據；工作副本 0/12。 |
| F-R20-08 | HIGH | OPEN | 升格 blocked：ruleset 無 bypass，Maker 不得停用；需 Owner 獨立管理面。 |
| F-R20-09 | LOW | FIXED | PROMOTION.md 硬編「195 案數」。 |
| F-R20-10 | MEDIUM | FIXED | 交付工具不完整/脆弱：product 缺 status_consistency；guard 需 admin token（已加 guard_public）；bindings 以 checks-2 推論 exact set（已改 case_details＋run/attempt/head/name/path）。 |
| F-R20-11 | MEDIUM | FIXED | R23 以加法式 `content_digest`（排除時間）解決穩定身分，保留舊 digest 相容；移除 `discovery.discovered_at`。compile/build 兩次 content 相同，226/226 PASS，無需改 harness。見 `CONTENT-IDENTITY-R23.json`。 |
| F-R22-01 | HIGH | FIXED | build_dist 只打包 core/src/delivery，但 START-HERE 要使用者跑 scripts\start-poc0.ps1；安裝版無啟動器，私人入口不可用。已打包 scripts/*.ps1、加測試與 guide_check。 |
| F-R22-02 | HIGH | FIXED | d-report 把 Chat/Work 的 metadata-only trigger 當 PROVEN；已要求 functional_evidence=true，D01/D02/D05 降為 PARTIAL，D 矩陣重算 11/3/4。 |
| F-R22-03 | MEDIUM | FIXED | FINDINGS-R20.md 內含控制字元（\x08/\x0b/\x0c/\x0d）造成字串缺字；已整檔重寫並掃描為 0。 |

| F-R23-02 | HIGH | FIXED | `scripts/*.ps1` 以 UTF-8 無 BOM 儲存；Windows PowerShell 5.1 以 ANSI/Big5 解讀，`restore-poc0.ps1` 全角括號尾 byte 與結尾引號被併成雙位元字元，parse error，安裝版無法還原。已加 BOM；安裝版 start/UI/中文上傳/資料持久/backup/restore PASS。 |

## 可重跑證據

- `STATUS-DRIFT-R20.json`（24）→ `STATUS-DRIFT-R20-POST.json`（0）
- `GUARD-R20.json`（13/13）、`BINDINGS-R20.json`（30/31 PARTIAL）
- `CALIBRATION-R20-LOCAL.json`、`CALIBRATION-R22-LOCAL.json`（226/226 PASS，TEST_ENV_ONLY）
- `SLICE-EXIT-AUDIT.json`（0/12）、`ADJUDICATION-DOSSIER.json`（65 案、0 gaps）
- `DOSSIER-CHECK.json`（10/10）、`JQ-PACKET-CHECK.json`（17/17）
- `PROVENANCE-R22.json`（7/7）、`GUIDE-CHECK.json`（6/6）、`DELIVER-R22-LOCAL.json`（8/8）
- `CODEX-HOST-INSTALL.json`（兩個 plugin byte-identical）、`D01-D18-R22.json`（11/3/4）
- `SELFHOST-R20.json`、`DETERMINISM-R21-EXPERIMENT.json`
- 測試：product 65 collected（64 pass / 1 skip）；delivery tools 40 pass

## 未解 finding 的處理

- F-R20-05：Owner 授權下載 artifact 或公開上傳 zip。
- F-R20-06：Owner 更新薄 PROMPT 的憑證路徑。
- F-R20-07：下一次合法投影時把 main tasks.md 同步為 0/12，或補真退出證據。
- F-R20-08：見 `ACTION-REQUIRED-promotion.md`。
- F-R20-11：見 `CHANGE-REQUEST-determinism-r21.md`，需 authority 同步改 harness＋產品。
