# GOAL — SWNF GENIE L1~L2 lite × Codex + Claude + AES L3 艦隊成軍

- **Goal ID**：`SWNF-GENIE-L1L2-L3-FLEET-2026-12-28`
- **Mission**：`swnf-genie-l1l2-l3-fleet-2026-12-28`
- **Plan**：`P-SWNF-GENIE-L1L2-L3-FLEET-R3`（R2/R3 已併入 Owner 增補指令，未重開 session）
- **Owner 授權**：使用者本次直接指示（完整範圍）；同日 Owner 增補指令併入現行 goal/plan/tasks：
  1. L2 對 AES 票預設開啟、每票必過；跳層只留給非 AES 的單一明確票；L2 只拆到票級／席位級，不指揮 AES 內部 lane；Task 3 dogfood 改用真 AES 工單並記碰觸次數作手工 L2 成本證據。
  2. 新增「OMP 隔離試跑」任務：自有目錄安裝釘版 omp，只驗 headless 喚出→假契約＋薄投影→typed HANDOFF→乾淨退出；不常駐、不派三軌、不佔 Go/checker 優先序；試跑通不等於啟用。
- **證明強度**：`PRIVATE-ENOUGH-STANDARD-v3`（Owner 本次指定；檔案 SHA-256 `3f1abb48267978863c60d8bc82511255822b2cd17b4cc55744a7969e9941d05e`）；機械分級 S/M/L，unknown→S；施工方不自批降級。
- **宣稱上限**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`；`public_release=false`；`private_deliverable_accepted=false`；`owner_acceptance=ACCEPTED_BY_OWNER_2026-12-29`。
- **Owner 2026-12-29 結案接受**：Owner 接受本票（簡易搭起 L1~L3）結案，併入現行 goal/plan/TASKS，不重開、不重做；T00–T11 完成、公開 repo `shw097-team/SWNF-GENIE` 已上推讀回、殘餘六筆照帳到期、宣稱上限 `TEST_ENV_ONLY` 不變。接受紀錄：`control/OWNER-ACCEPTANCE-2026-12-29.json`；封存增補摘要：`seal/OWNER-ACCEPTANCE-ADDENDUM.json`。
- **AES 釘版**：穩定版 AES 1.1.2／AMBP `2026.12.26-r20-ckrs-0.9.0-fullstack-promotion`；四組 tree 指紋以 `fleet/seat2-claude-code/mount/aes-stable-1.1.2` 封存掛載為準（aes 766／ckrs 58／blueprint-compiler 60／fde-stack 62 檔）。P1 封存前不寫 `fleet/seat2-claude-code` 與 AES 本體；P1 封存後做一次 delta 重驗，舊判定失效、數據分段。

## 意圖錨點（不可漂移）

1. **「簡易」是硬邊界**：本票只交付**薄呈現＋艦隊基建**；明文不是 runtime、不是常駐服務、不是第二真相源。
2. **形狀**：L3 先成軍 → L2 簡易（總管派工＋標籤呈現）→ L1 簡易（主聊天室單一入口＋薄協調帳投影）。
3. **L1/L2 本體不在本票**：記憶共享、自動分房、呈現 UI、帳本權威均不冒充已建；AES 帳本仍是唯一完成權威。
4. **不做**：不建常駐 runtime／自動分房引擎／記憶真相／第二帳本；不擴張 GENIE 完整艦隊；不判三軌工單完成；不改三軌與 P1 檔案和排程；同模型天花板（fresh context＋異 harness，非異家族）每份判定明文標 `SAME_MODEL_BOUNDED`。

## 寫入所有權（防三軌衝突）

- 只寫：`fleet/l1l2-lite/**`、`fleet/seat3-opencode/**`、`construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/**`，以及共用收據帳 `SWNF_Workspace/SHARED-RECEIPT-ACCOUNT.jsonl` 的本票自有事件段（append-only）。
- 三軌檔案（軌一量測／shadow 帳、軌二 AMBP/E12、軌三基線／源礦）、`source/` 正本、答案卷一律唯讀。
- `fleet/seat2-claude-code` 與 AES 本體在 P1 封存交接前不寫；P1 封存後若需補做第二席首演增補封存或全域殘餘帳入帳，才依既有接受點處理並留下 delta 重驗收據。
- 共用資源：Go 用量與第二席 checker 排佇列最末（答案卷出題封存＞checker 校準＞分類抽查＞RCA 互援之後）；429 熔斷不切份額；第三席平時不派工、僅故障接手。
- L2 只派工不判完成；判定回 AES 帳本＋第二席；不新增 Owner 接受門／UAC，至多併入既有接受點。

## 六件任務與停點

- T00 現況讀回（Seat2 HANDOFF／六項試跑／首演 countersign＋四項實測；必要時 P1 後增補首演封存）
- T01 第三席成軍（OpenCode 釘版＋T6 真接手＋待命規則）
- T02 checker 定版（CLI 正式路 vs Orca 呈現派工台；雙指紋＋模板＋唯讀工具面）
- T03 L2 簡易（AES 票每票必過 L2；真 AES 工單 dogfood；碰觸次數入帳）
- T04 L1 簡易（單一入口＋append-only 薄協調投影；刪除重建零真相損失）
- T05 OMP 隔離試跑（釘版安裝、headless 假契約＋薄投影→typed HANDOFF→乾淨退出）
- T06 收尾（全域殘餘帳四欄位、封存＋上推＋遠端讀回＋還原演練、HANDOFF、白話 closeout）

**停點**：六件任務收據（T00–T05）落盤＋T06 封存讀回＋白話 closeout 完成即停；下一階段待 Owner 授權。
卡在 Owner 門（UAC／核准）立即明文回報停等，不自行繞道；其餘阻斷自主 RCA 解。

## Owner 2026-12-29 續跑＋授權增補（已核准，覆蓋舊停點）

- **舊停點失效**：`STOP_POINT_REACHED_WITH_UNVERIFIED_RESIDUALS` 不接受為終點；`UNVERIFIED`／`HOLD` 不是合法出口；LOOP 到結案為止。
- **公開上推授權**：授權使用本機憑證檔，在 `shw097-team` 建立全新公開 repo **`SWNF-GENIE`**（無空格，以連字號形為準；GitHub repo 名稱不含空格），上推本票 construction 全量、`fleet/l1l2-lite`、`fleet/seat3-opencode`、README 與證據；供外部 AI／工程團隊參照。
- **憑證紀律**：憑證只在本機讀取使用，不印出、不寫入任何檔案／日誌／收據／commit、不上推，用畢不留副本；公開上推前做全量 secret scan（憑證、token、API key、個資路徑），命中即停該批、RCA 清除後重掃，receipt 入帳；vendor `node_modules` 與本機絕對路徑不入 repo，釘版與 lockfile 指紋保留。
- **新增／重開任務**：T06 改為 `IN_PROGRESS`；新增 T07 第二席獨立複核、T08 殘餘補送包、T09 P1 唯讀重查迴圈、T10 公開 repo `SWNF-GENIE` 打包上推讀回、T11 結案封存與 closeout。
- **結案條件（全數達成）**：
  1. 第二席獨立唯讀複核六件收據與封存（brief 綁標準版本＋指紋、判定直落盤），finding 逐條修＋負測＋再複核至 blocking=0；
  2. 六筆四欄位殘餘可執行 append 包（腳本＋預檢＋冪等）就緒；P1 一乾淨交接即執行補送＋delta 重驗＋數據分段＋收據入帳；
  3. P1 封存／交接狀態唯讀重查迴圈持續；未交接不是停工理由；
  4. 公開 repo `SWNF-GENIE` 已建、secret scan 通過、內容上推、fresh clone 讀回＋測試＋收據入帳、URL 回報；
  5. 最終封存＋非 force 上推＋遠端讀回＋還原演練；`HANDOFF.md`／`CLOSEOUT.md` 結案版；宣稱上限 `TEST_ENV_ONLY`，不標 PASS／CLOSED、不代簽 Owner 驗收。
- **邊界不變**：不寫三軌／P1／Seat2 檔案；不建常駐 runtime／自動分房／第二帳本；OMP 試跑通 ≠ 啟用。唯一可停例外：Owner 權限門（UAC／核准）、真金錢支出（本次公開 repo 創建與上推已授權）。

## Owner 2026-12-29 定案更正：不設額度

- 本票**不設 token、時間或工作單位額度**；任何控制檔若有預算／額度／上限欄位一律清除，成本只記帳回報，不因成本縮小範圍、切片或停工。
- 控制檔掃描：GOAL/PLAN/TASKS/TASK-LIST/control JSON 無 token/time/work-unit budget 欄位；`GOAL-CARD.json` 內「Go quota」字樣改為「Go usage」並明示非額度。
- Codex 原生 goal 的 `tokenBudget` 欄位：Owner 已清除有額度的 goal 並在同一 thread 以無 `tokenBudget` 欄位重建（`remainingTokens=null`）；結案前再次讀回目前 goal：`status=active`、`remainingTokens=null`、無 tokenBudget 欄位（`control/OWNER-CORRECTION-2026-12-29-BUDGET.json`、`control/GOAL-BUDGET-CLEARANCE-RECHECK.json`）。成本只記帳，不因成本縮減範圍。

