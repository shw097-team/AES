# SWNF GENIE L1/L2 lite

> **定位**：薄呈現＋艦隊基建，**不是 runtime、不是常駐服務、不是第二真相源**。  
> **宣稱上限**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。

本目錄只做兩件「簡易」事：

1. **L2 簡易**：AES 票專用的總管派工規則＋標籤呈現。L2 只派工、不判完成；判定回到 AES 帳本＋第二席 checker。
2. **L1 簡易**：主聊天室單一入口規則＋薄協調帳投影。投影是衍生視圖，AES 帳本／共用收據帳才是真相；衝突時帳本贏，刪投影即可由帳本重建。

## 明文不在本票（不冒充已建）

- 不是常駐 runtime、daemon、scheduler 或自動分房引擎。
- 不是記憶共享、不是呈現 UI、不是第二帳本、不是第二意圖帳本、不是 Owner 接受門／UAC。
- L2 不逐步指揮 AES 內部 lane；只拆到票級／席位級（哪席施工、哪席審查、判定回哪帳）。
- 簡單、非 AES 的單一明確票走 Muse，不進本 L2；**AES 票預設開啟、每票必過 L2**。
- 單一明確票跳層只保留給**非 AES** 的票。

## 檔案地圖

| 檔案 | 用途 |
|---|---|
| `L2-DISPATCH-RULES.md` | L2 總管派工規則、標籤欄位、粒度、禁區 |
| `L1-MAIN-ENTRY.md` | L1 主聊天單一入口規則、薄協調投影契約 |
| `L3-CHECKER-CONTRACT.md` | L3 checker 正式路／Orca 呈現路、模型硬門、雙指紋與唯讀工具面 |
| `l1l2.py` | 單次 CLI：validate-label／dispatch／project／verify-projection（無 daemon） |
| `templates/` | checker brief、判定、L2 label、工單模板 |
| `projection/` | 衍生投影（可整層刪除重建；不是真相） |
| `state/dispatch-log.jsonl` | L2 自己的 append-only 派工事件段 |
| `dogfood/` | 真 AES 工單 dogfood 與碰觸次數成本證據 |
| `tests/` | 標籤、路由、投影重建、衝突與負測 |

## 快速用法

```powershell
$py = '<bundled python 3.12>'
& $py -B l1l2.py validate-label --label templates\DISPATCH-LABEL.template.json
& $py -B l1l2.py dispatch --label <label.json> --work-order <work-order.json>
& $py -B l1l2.py project --ledger <SHARED-RECEIPT-ACCOUNT.jsonl>
& $py -B l1l2.py verify-projection
```

所有指令皆為 one-shot；不啟動 listener、不使用背景執行緒、不建立排程。

## 共用收據帳

路徑：`C:\Projects\Agent_Workspace\E12 & SUNF-VNMCE_Workspace\SWNF_Workspace\SHARED-RECEIPT-ACCOUNT.jsonl`

本目錄只 append 自己的 `segment_id=SWNF-GENIE-L1L2-L3-FLEET-2026-12-28`，不改其他軌事件。

