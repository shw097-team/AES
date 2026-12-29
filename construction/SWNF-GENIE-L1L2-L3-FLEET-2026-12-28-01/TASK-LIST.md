# TASK LIST — SWNF GENIE L1~L2 lite × L3 艦隊成軍

狀態：`[ ]` READY、`[~]` IN_PROGRESS、`[R]` REVIEW、`[x]` DONE、`[!]` BLOCKED/UNVERIFIED（附原因）。
主清單同步 `TASKS.tsv`；Owner R2 增補已併入。

- [x] **T00** 現況讀回：Seat2 HANDOFF、六項試跑、首演 countersign＋四項實測；AES 1.1.2/P1 基線；必要時 P1 後補首演封存 — `DONE`
- [x] **T01** 第三席 seat3-opencode 成軍：OpenCode 釘版＋Go 模型釘版＋T6 真接手＋待命規則 — `DONE`
- [x] **T02** checker 定版：Seat2 直跑 CLI 與 Orca 同任務雙路對跑；diff 入帳；模板加標準/指紋欄；CLI 正式、Orca 降呈現 — `DONE`
- [x] **T03** L2 簡易：AES 票必過 L2、票級/席位級派工標籤、真 AES 工單 dogfood、碰觸次數成本證據 — `DONE`
- [x] **T04** L1 簡易：主聊天單一入口規則＋append-only 薄協調投影；衝突 AES 帳本贏；刪投影重建一致 — `DONE`
- [x] **T05** OMP 隔離試跑：釘版 omp、假契約＋薄投影、headless、typed HANDOFF、程序乾淨退出、限制入帳 — `DONE`
- [x] **T06** 收尾：六件收據核對、殘餘四欄位入全域殘餘帳、封存＋非 force 上推＋遠端讀回＋還原演練、HANDOFF、白話 closeout — `DONE`
- [x] **T07** 第二席獨立複核六收據＋封存（唯讀、brief 綁標準/指紋、直落盤）；finding 修補＋負測＋再複核至 blocking=0 — `DONE`
- [x] **T08** T06 殘餘補送包：六筆四欄位可執行 append（腳本＋預檢＋冪等＋負測）；P1 乾淨交接即執行 delta/分段/入帳 — `DONE`
- [x] **T09** P1 封存/交接狀態唯讀重查迴圈（不寫 P1/AES 本體） — `DONE`
- [x] **T10** 公開 repo SWNF-GENIE：去識別打包＋全量 secret scan＋建公開 repo＋上推＋fresh clone 讀回/測試/收據 — `DONE`
- [x] **T11** 結案封存：最終非 force 上推＋遠端讀回＋還原演練＋HANDOFF/CLOSEOUT 結案版＋五條件機械核對 — `DONE`

**結案停點（Owner 2026-12-29 增補）**：下列五條件全數達成才停；`UNVERIFIED`／`HOLD` 不是合法出口。

1. 第二席獨立唯讀複核六件收據與封存，finding 修＋負測＋再複核至 blocking=0。
2. 六筆四欄位殘餘 append 包（腳本＋預檢＋冪等）就緒；P1 乾淨交接即補送＋delta＋分段＋入帳。
3. P1 封存／交接狀態唯讀重查迴圈持續（不寫 P1／AES 本體）。
4. 公開 repo `shw097-team/SWNF-GENIE` 去識別、secret-scan 後上推，fresh clone 讀回＋測試＋收據入帳。
5. 最終封存＋非 force 上推＋遠端讀回＋還原演練；`HANDOFF.md`／`CLOSEOUT.md` 結案版；不代簽 Owner 驗收。

**Owner 2026-12-29 結案接受**：Owner 接受本票（簡易搭起 L1~L3）結案，併入現行 goal/plan/TASKS，不重開不重做；`owner_acceptance=ACCEPTED_BY_OWNER_2026-12-29`；T00–T11 完成、公開 repo `shw097-team/SWNF-GENIE` 已上推讀回、殘餘六筆照帳到期、宣稱上限 `TEST_ENV_ONLY` 不變。接受紀錄：`control/OWNER-ACCEPTANCE-2026-12-29.json`。
