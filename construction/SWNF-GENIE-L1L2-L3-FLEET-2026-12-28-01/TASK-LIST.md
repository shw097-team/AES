# TASK LIST — SWNF GENIE L1~L2 lite × L3 艦隊成軍

狀態：`[ ]` READY、`[~]` IN_PROGRESS、`[R]` REVIEW、`[x]` DONE、`[!]` BLOCKED/UNVERIFIED（附原因）。
主清單同步 `TASKS.tsv`；Owner R2 增補已併入。

- [x] **T00** 現況讀回：Seat2 HANDOFF、六項試跑、首演 countersign＋四項實測；AES 1.1.2/P1 基線；必要時 P1 後補首演封存 — `DONE`
- [x] **T01** 第三席 seat3-opencode 成軍：OpenCode 釘版＋Go 模型釘版＋T6 真接手＋待命規則 — `DONE`
- [x] **T02** checker 定版：Seat2 直跑 CLI 與 Orca 同任務雙路對跑；diff 入帳；模板加標準/指紋欄；CLI 正式、Orca 降呈現 — `DONE`
- [x] **T03** L2 簡易：AES 票必過 L2、票級/席位級派工標籤、真 AES 工單 dogfood、碰觸次數成本證據 — `DONE`
- [x] **T04** L1 簡易：主聊天單一入口規則＋append-only 薄協調投影；衝突 AES 帳本贏；刪投影重建一致 — `DONE`
- [x] **T05** OMP 隔離試跑：釘版 omp、假契約＋薄投影、headless、typed HANDOFF、程序乾淨退出、限制入帳 — `DONE`
- [!] **T06** 收尾：六件收據核對、殘餘四欄位入全域殘餘帳、封存＋非 force 上推＋遠端讀回＋還原演練、HANDOFF、白話 closeout — `UNVERIFIED`

**停點**：六件任務收據（T00–T05）落盤＋T06 封存讀回＋closeout 完成即停。

**T06 UNVERIFIED 原因**：P1 closure subject（`e5d4e75c…`）≠ 現時 AES subject（`cc44c42d…`，1085 檔），P1 clean delta 未確認（`evidence/T06/P1-DELTA.json`）；依寫入邊界，AES 全域殘餘帳 append 為 `BLOCKED_P1_SEAL_OR_DELTA_NOT_CONFIRMED`（R-FLEET-01）。六件 T00–T05 收據、L1/L2/checker/OMP 證據與封存讀回結果另見 `evidence/T06/**`、`seal/**`；不作 PASS／CLOSED 宣稱。
