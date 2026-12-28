# L2 簡易總管派工規則（Owner R2 定案）

## 1. 入口與預設

- **AES 票**：L2 **預設開啟、每票必過**。不得用「單一明確票」名義跳過 L2。
- **非 AES 的單一明確票**：才可跳層直達 L3／Muse；若不明確或含多票，仍由 L2 只做票級拆派。
- 簡單任務走 Muse；本目錄不接管 Muse，也不把 Muse 工作塞進 AES。

## 2. 拆工粒度（硬邊界）

L2 只拆到 **票級／席位級**：

- `who.executor_seat`：哪一席施工。
- `who.reviewer_seat`：哪一席審查（checker）。
- `decision_return`：判定回哪個帳本／checker。

L2 **不**指揮 AES 內部 lane、不建立子房、不重複 AES DAG 排程、不派逐步指令。

## 3. 標籤（誰／哪軌／什麼票／判定回哪）

必要欄位（machine-checked）：

- `ticket_id`、`ticket_kind`（`AES` 或 `NON_AES`）、`single_clear_ticket`
- `who.executor_seat`、`who.reviewer_seat`
- `track`
- `ticket.summary`、`ticket.work_order_path`
- `decision_return.authority`（AES 票固定 `AES_LEDGER_PLUS_SEAT2`）、`decision_return.ledger_ref`、`decision_return.checker_seat`
- `l2_authority = "DISPATCH_ONLY"`、`l2_judges_completion = false`

路由規則：

- `ticket_kind == AES` → `L2_GM_DISPATCH`（即使 `single_clear_ticket=true` 也不例外）。
- `ticket_kind == NON_AES` 且 `single_clear_ticket == true` → `DIRECT_L3_NON_AES`。
- 其餘 → `L2_GM_DISPATCH`。

## 4. 權限與判定

- L2 **只派工、不判完成**；`l2_judges_completion` 必須為 `false`。
- 判定回到 **AES 帳本＋第二席 checker**；L2 的 dispatch receipt 只是派工證據，不是完成判定。
- **不新增 Owner 接受門／UAC**；至多併入既有接受點。AES 票的 `decision_return.authority` 不得寫成新的 L2/UAC 權威。
- L2 不覆寫三軌檔案、不寫答案卷、不代替 P1/AES 帳本。

## 5. 真工單 dogfood 與成本

- Task 3 dogfood 必須用**真 AES 工單**（非玩具 hello-world）。
- 碰觸次數＝ Owner 一次派工後，人工／Main 介入 L2 派工流程的實際觸碰數（CLI 呼叫、檔案手改、補填標籤、重送）＋耗時，入 `L2-COST-EVIDENCE.json`。
- 只記成本，不用「碰觸少」當完成判定。

## 6. 檔本衝突

- 若 `state/dispatch-log.jsonl`、投影或 L2 摘要與共用收據帳衝突：**共用收據帳（AES 帳本側）為準**；L2 衍生檔重算，不反向改帳。

