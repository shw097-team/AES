# CLOSEOUT（白話）— SWNF GENIE L1~L2 lite × L3 艦隊成軍

**狀態**：`STOP_POINT_REACHED_WITH_UNVERIFIED_RESIDUALS`。這是 `TEST_ENV_ONLY` 的施工收尾，**不是 PASS、不是 CLOSED、不是 Owner 驗收**。

## 做了什麼

1. **T00 現況讀回**：把第二席 HANDOFF、六項試跑、首演 countersign 與四項實測逐項讀回對帳；第一次讀回是 21/24（首演尚未進第二席 manifest），上游並行增補後第二次讀回為 24/24 一致，本票沒有改寫第二席檔案。原 T00 收據的 transient-gap 欄位與歷史不符，已用 R1 更正並保留 v1 原檔。
2. **T01 第三席成軍**：建好 `fleet/seat3-opencode`，OpenCode 釘 `1.19.6`；用受控故障注入做一次 T6 真接手，第三席以 OpenCode Go 模型跑出並落盤 VALID 判定（42.805 秒）；其中 T6 的 C2 為 `UNVERIFIED`、整體判定 `FINDINGS_PRESENT`（不是全主體驗收）。第三席規則是平時不派工、只故障接手；這次是故障注入，不是自然故障。T01 後重跑設定驗證造成證據 hash 漂移，已以 R1 收據重新綁定現行 27/27 驗證檔並保留 v1。
3. **T02 checker 定版**：第二席同一份 brief、同一 subject 做雙路對跑：直跑 CLI 定為正式路，Orca 降為呈現／派工台；Orca 第一次 `error_max_turns` 失敗與 RCA 保留，`max_turns=20` 重跑後兩路都 VALID、claim verdicts 相同，diff 已入帳。模板加入標準版本與指紋欄，並告知「已有先行分類存在、內容不給」。模型硬門與唯讀工具面照舊；兩路同模型，明標 `SAME_MODEL_BOUNDED`。
4. **T03 L2 簡易**：做成可執行的派工規則與模板；AES 票預設且每票必過 L2，只拆票級／席位級，不指揮 AES 內部 lane；L2 只派工不判完成。用真 AES 工單 `WO-AES-L3-CHECK-001` 跑 dogfood（共用帳 seq 14、16 的較早失敗嘗試保留，seq 18 才是完成），手動碰觸 5 次，L2 CLI 約 0.223 秒。
5. **T04 L1 簡易**：落盤主聊天單一入口規則與 append-only 薄協調投影。刪掉整個投影再從共用收據帳重建，核心 digest 完全相同；投影不是真相，衝突時以 AES 帳本為準。
6. **T05 OMP 隔離試跑**：在自有目錄釘版安裝 OMP `19.8.15`（Bun `1.5.0`），只用 localhost mock 跑 headless：載入假契約＋薄投影、寫回 typed HANDOFF、程序乾淨退出（1.723 秒）。工具面限縮、無常駐、沒佔 Go/checker 佇列。**這只證明接線，OMP 沒有啟用。**
7. **T06 收尾**：六件收據核對、四欄位殘餘提案、封存／非 force 上推／遠端讀回／還原演練、HANDOFF 與本 closeout。

> **用語校正**：T01/T04/T05 子收據或局部檢核中的 `PASS_*` 字串是局部測試謂詞（接手流程、刪除重建一致、OMP 接線），不是整票 PASS／CLOSED；本票收尾維持 `STOP_POINT_REACHED_WITH_UNVERIFIED_RESIDUALS`。完整揭露見 `evidence/T06/EVIDENCE-RIGOR-NOTES.json`。

## 證據在哪

- 六件任務收據：`evidence/T00/T00-TASK-RECEIPT.json` ～ `evidence/T05/T05-TASK-RECEIPT.json`
- 六件收據獨立核對：`evidence/T06/SIX-RECEIPTS-AUDIT.json`
- 證據修正與重跑史揭露：`evidence/T06/EVIDENCE-RIGOR-NOTES.json`
- P1 delta 重驗：`evidence/T06/P1-DELTA.json`
- 四欄位殘餘：`evidence/T06/RESIDUALS-FOUR-COLUMNS.md`、`control/RESIDUALS-PROPOSED.json`
- 全域殘餘帳 append 結果：`evidence/T06/GLOBAL-RESIDUAL-APPEND.json`
- 封存／還原／遠端讀回：`seal/SEAL-BUILD-RESULT.json`、`seal/RESTORE-DRILL.json`、`seal/REMOTE-READBACK.json`、`seal/CONTENT-SEAL.json`
- L1 投影重建／驗證：`evidence/T06/L1-PROJECTION-VERIFY.json`

## 殘餘（四欄位）

| ID | 等級 | 影響 | 到期／觸發 | 負責工單 | 補償 |
|---|---|---|---|---|---|
| R-FLEET-01 | S | 本票證據可能被拿舊 P1 AES subject 基礎評估 | 2027-01-15／P1 封存交接可用或 AES subject 再變 | `AES-P1-UPGRADE-2026-12-28-01`／後續 AES 帳本整合 | `evidence/T06/P1-DELTA.json` |
| R-FLEET-02 | M | 期待 production PAVE 帳本條目的人會找不到，只能讀本票 segment／envelopes | 2027-01-31／對外宣稱跨票或 production 帳本權威前 | 後續 AES PAVE 整合工單 | `control/AES-IMPORT-NATIVE.json` |
| R-FLEET-03 | M | 離線／氣隙機無法直接跑第三席或 OMP，需重新取得釘版 npm 套件 | 2027-01-31／離線還原或 registry 不可用時 | 後續 fleet 離線還原工單 | `seal/CONTENT-SEAL.json#vendor_pins` |
| R-FLEET-04 | M | 同模型家族盲點可能同時躲過直跑與 Orca 兩路 | 2027-01-31／宣稱跨家族獨立驗證前 | 後續跨家族 checker 工單 | `evidence/T02/DUAL-RUN-DIFF.json` |
| R-FLEET-05 | M | 自然故障的接手行為可能與注入故障不同 | 2027-01-31／把第三席接手用於正式生產前 | 後續第三席待命／接手驗證工單 | `evidence/T01/t6-takeover/fault-injection/FAULT-INJECTION-RECEIPT.json` |
| R-FLEET-06 | M | OMP 目前不能用來真正調度 L2 | 2027-01-31／拿 OMP 派真實工單前 | 後續 OMP L2 調度啟用工單 | `evidence/T05/OMP-ISOLATED-TRIAL-RECEIPT.json` |

**全域狀態**：`BLOCKED_P1_SEAL_OR_DELTA_NOT_CONFIRMED`。最新 `evidence/T06/P1-DELTA.json`（17:35:41Z）顯示 P1 closure 與 observed AES subject 已對齊（`20176581…`，1092 檔，`delta_ok=true`），但 `p1_clean_delta_basis_confirmed=false`：P1 仍為 `HOLD_PARTIAL_CONVERGENCE_DELIVERY`、R5 外審 REJECT、AMBP Gate A 未過。依「P1 封存交接前不寫 AES 本體」的硬邊界，本票**沒有**把六筆提案 append 進 AES 全域殘餘帳；提案完整保留在自有目錄，待 P1 乾淨交接後重驗再送。六筆皆不是已接受殘餘。

## 這次放掉的東西，最壞會怎樣

- **放掉「立刻寫入 AES 全域殘餘帳」**：最壞是下游只看全域帳時看不到本票六筆殘餘，形成稽核缺口；不會造成 runtime 或金錢損失，但可能讓後人誤用舊 P1 subject 基礎。補償是本地提案與 P1-DELTA 收據都在，事件驅動重驗後可補送。
- **放掉「P1 封存後 delta 重驗成功」**：最壞是本票 `TEST_ENV_ONLY` 證據被評估在錯誤的 AES 版本基礎上，需要重算與重新分段；本票沒有改 AES 本體，所以沒有污染 P1 正本的風險。
- **放掉「跨家族獨立模型」**：最壞是同家族兩個 harness 一起看漏同一個盲點；因此只能宣稱 `SAME_MODEL_BOUNDED`，不能當高保證獨立驗證。
- **放掉「第三席自然故障接手」**：最壞是真正故障時接手路徑和注入測試不同；第三席仍維持待命，可用人工接手，沒有常駐服務可被誤依賴。
- **放掉「OMP 正式啟用」**：最壞是目前沒有 OMP 自動調度，L2 仍是手工薄 CLI；這正是本票「簡易」邊界，不影響已交付的規則／模板。
- **放掉「vendor node_modules 入 git」**：最壞是氣隙還原時需重新抓釘版套件；版本與 lockfile 指紋已留，網路可用時可重裝。
- **沒有建常駐 runtime／自動分房／第二帳本**：最壞是沒有背景自動化與 UI，需要人手動觸發；這是明文不做，不是隱藏缺口。L1/L2 本體（記憶共享、自動分房、呈現 UI、帳本權威）仍不在本票。

## 不宣稱

**不宣稱 PASS／CLOSED、不宣稱 Owner 已驗收、不宣稱正式資格或production release、不宣稱 L1/L2 本體已建、不宣稱 OMP 已啟用、不宣稱三軌完成。** 宣稱上限就是 `TEST_ENV_ONLY`。
