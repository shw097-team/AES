# GOAL — SWNF GENIE L1~L2 lite × Codex + Claude + AES L3 艦隊成軍

- **Goal ID**：`SWNF-GENIE-L1L2-L3-FLEET-2026-12-28`
- **Mission**：`swnf-genie-l1l2-l3-fleet-2026-12-28`
- **Plan**：`P-SWNF-GENIE-L1L2-L3-FLEET-R2`（R2 已併入 Owner 增補指令，未重開 session）
- **Owner 授權**：使用者本次直接指示（完整範圍）；同日 Owner 增補指令併入現行 goal/plan/tasks：
  1. L2 對 AES 票預設開啟、每票必過；跳層只留給非 AES 的單一明確票；L2 只拆到票級／席位級，不指揮 AES 內部 lane；Task 3 dogfood 改用真 AES 工單並記碰觸次數作手工 L2 成本證據。
  2. 新增「OMP 隔離試跑」任務：自有目錄安裝釘版 omp，只驗 headless 喚出→假契約＋薄投影→typed HANDOFF→乾淨退出；不常駐、不派三軌、不佔 Go/checker 優先序；試跑通不等於啟用。
- **證明強度**：`PRIVATE-ENOUGH-STANDARD-v3`（Owner 本次指定；檔案 SHA-256 `3f1abb48267978863c60d8bc82511255822b2cd17b4cc55744a7969e9941d05e`）；機械分級 S/M/L，unknown→S；施工方不自批降級。
- **宣稱上限**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`；`public_release=false`；`private_deliverable_accepted=false`；`owner_acceptance=PENDING_OWNER`。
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

