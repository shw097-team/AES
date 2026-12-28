# HANDOFF — SWNF GENIE L1~L2 lite × L3 艦隊成軍

- **Ticket**：`SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01`
- **Goal / Plan**：`SWNF-GENIE-L1L2-L3-FLEET-2026-12-28` / `P-SWNF-GENIE-L1L2-L3-FLEET-R2`
- **宣稱上限**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`
- **狀態**：`STOP_POINT_REACHED_WITH_UNVERIFIED_RESIDUALS`；**不標 PASS／CLOSED，Owner acceptance 仍 PENDING**。
- **停點**：T00–T05 六件任務收據已落盤；T06 封存／非 force 上推／遠端讀回／還原演練與白話 closeout 依本目錄 `seal/` 輸出為準；下一階段待 Owner 授權。

## 交付摘要

| 任務 | 等級 | 結果 | 主要證據 |
|---|---|---|---|
| T00 現況讀回 | S | 24/24 對帳一致；首演封存缺口由上游並行增補後完成讀回 | `evidence/T00/READBACK.json`、`evidence/T00/T00-TASK-RECEIPT.json` |
| T01 第三席成軍 | S | OpenCode `1.19.6`；T6 受控故障接手 VALID（`PASS_BOUNDED_T6_TAKEOVER`，42.805s）；第三席預設待命 | `fleet/seat3-opencode/`、`evidence/T01/T01-TASK-RECEIPT.json` |
| T02 checker 定版 | S | 直跑 CLI 正式路 VALID；Orca 同任務對跑 VALID；diff 入帳；Orca 降為呈現／派工台；同模型瓶頸明標 | `fleet/l1l2-lite/L3-CHECKER-CONTRACT.md`、`evidence/T02/T02-TASK-RECEIPT.json` |
| T03 L2 簡易 | M | AES 票每票必過 L2；票級／席位級標籤；真 AES 工單 dogfood 10/10；手動碰觸 5 次、L2 CLI 約 0.223s | `fleet/l1l2-lite/L2-DISPATCH-RULES.md`、`evidence/T03/T03-TASK-RECEIPT.json` |
| T04 L1 簡易 | M | 單一入口規則＋append-only 薄投影；刪除重建核心 digest 相同；AES 帳本衝突優先 | `fleet/l1l2-lite/L1-MAIN-ENTRY.md`、`evidence/T04/T04-TASK-RECEIPT.json` |
| T05 OMP 隔離試跑 | M | 釘版 `@oh-my-pi/pi-coding-agent@19.8.15`＋`bun@1.5.0`；headless 假契約＋投影→typed HANDOFF→乾淨退出，1.723s；**試跑通≠啟用** | `fleet/l1l2-lite/omp-isolated-trial/`、`evidence/T05/T05-TASK-RECEIPT.json` |

> 註：T04 收據內的 `PASS_DELETE_REBUILD_ZERO_TRUTH_LOSS` 是局部「刪除／重建一致」測試標籤，不是本票整體 PASS；本票整體維持 `TEST_ENV_ONLY` 且保留 UNVERIFIED 殘餘。

## T06 封存與讀回

封存器為 `harness/seal_remote.py`；本地與遠端結果以執行後產生的下列檔案為準（`seal/` 不納入遠端 manifest，避免自引用）：

- `seal/SEAL-BUILD-RESULT.json`：secret scan、archive、非 force 上推、readback 的總結果
- `seal/RESTORE-DRILL.json`：解壓還原後逐檔 sha256 比對，以及還原樹內 L1/L2 與 checker 測試
- `seal/REMOTE-READBACK.json`：fresh shallow clone 回讀、commit/tree、manifest 與 `main` 未變檢查
- `seal/CONTENT-SEAL.json`：manifest sha256、archive sha256 與 vendor 釘版指紋（node_modules 不入 git）

## 邊界與衝突防護

- 只寫：`fleet/l1l2-lite/**`、`fleet/seat3-opencode/**`、本 construction 目錄、共用收據帳本票自有 segment（append-only）。
- 三軌檔案、`source/`、答案卷、`fleet/seat2-claude-code`、AES 本體均未由本票修改。
- P1 封存交接狀態：最新 `evidence/T06/P1-DELTA.json`（17:35:41Z）顯示 P1 closure 與 observed AES subject 已對齊（`20176581…`，1092 檔，`delta_ok=true`），但 `p1_clean_delta_basis_confirmed=false`：P1 仍為 `HOLD_PARTIAL_CONVERGENCE_DELIVERY`、R5 外審 REJECT、AMBP Gate A 未過。因此 T06 的全域殘餘帳 append 依邊界 fail-closed，狀態 `BLOCKED_P1_SEAL_OR_DELTA_NOT_CONFIRMED`。
- 本票不建常駐 runtime／daemon／scheduler／第二帳本；L2 只派工不判完成；第三席平時不派工；OMP `formal_l2_use_enabled=false`。

## 證據修正與揭露

- **T00 收據 R1**：第一次讀回（segment seq 1）是 21/24、首演未入第二席 manifest；上游並行增補封存後，seq 2 為 24/24。原 T00 收據的 `transient_unsealed_gap_observed=false` 與此歷史不符，已保留 v1 原檔於 `evidence/T00/revisions/`，以 R1 收據更正為 `true` 並 append `T00_TASK_RECEIPT_REVISION` 事件；最終讀回仍為 24/24。
- **T01 收據 R1**：T01 完成後重跑 `validate_seat3_config.py`（設定未改、仍 27/27）造成驗證檔 hash 漂移；已保留 v1，將 T01 收據的 `evidence.config_validation` 重新綁到現行驗證檔並 append `T01_TASK_RECEIPT_REVISION`。T6 接手的 C2 因外部目錄權限為 `UNVERIFIED`、整體判定為 `FINDINGS_PRESENT`（C1/C3 `SUPPORTED`）；T6 是接手流程實測，不是全主體驗收。
- **T02**：Orca 第一次對跑是 `error_max_turns`（max_turns=8），失敗原檔與 RCA 保留在 `evidence/T02/seat2-orca-attempt1-invalid/` 與 `RCA-ORCA-ATTEMPT1.json`；max_turns=20 重跑後才 VALID，T02 收據綁的是最終 VALID envelope。
- **T03**：共用帳本 seq 14、16 曾記為 `UNVERIFIED_OR_FAILED`，seq 18 才是最終 `DOGFOOD_FLOW_COMPLETED`；重跑歷史未刪。
- **T04/T05 字面 `PASS_*`**：是局部測試謂詞（刪除重建一致、OMP 接線），**不是整票 PASS／CLOSED**；T05 還保留較早 151925Z 試跑，正式收據綁 160029Z，仍 `formal_l2_use_enabled=false`。
- 完整揭露見 `evidence/T06/EVIDENCE-RIGOR-NOTES.json`。

## 接續方式（Owner 授權後）

1. 取得 P1 乾淨封存交接或完成 P1 delta 重驗，重新計算 subject 分段，再將 `control/RESIDUALS-PROPOSED.json` 的 R-FLEET-01..06 提案送入 AES 全域殘餘帳；接受仍需獨立 acceptor（V3-04），施工方不自批。
2. 任何共用帳新事件後，重建薄投影並驗證：
   `python -B fleet\l1l2-lite\l1l2.py project --ledger "C:\Projects\Agent_Workspace\E12 & SUNF-VNMCE_Workspace\SWNF_Workspace\SHARED-RECEIPT-ACCOUNT.jsonl"`
   再跑 `verify-projection`。
3. OMP 正式頂 L2 調度、擴張艦隊或啟用第三席常態派工，皆需另行取得 Owner 授權。

**停點已到；不再自行往下擴張。**
