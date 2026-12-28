# PLAN — SWNF GENIE L1~L2 lite × Codex + Claude + AES L3 艦隊成軍

**Goal**：`SWNF-GENIE-L1L2-L3-FLEET-2026-12-28`｜**Plan**：`P-SWNF-GENIE-L1L2-L3-FLEET-R2`  
**模式**：JIT orchestration × HARNESS × LOOP × 動態 DAG；無 LOOP 輪次上限，每 5 輪未收斂先自我 RCA。

## R2 Owner 增補（併入，不重開 session）

1. L2 對 **AES 票預設開啟、每票必過**；跳層只允許「非 AES 的單一明確票」。L2 拆工僅到**票級／席位級**（哪席施工、哪席審查、判定回哪帳），不逐步指揮 AES 內部 lane，避免雙重調度。T03 dogfood 改用**真 AES 工單**並記錄碰觸次數，作手工 L2 成本證據。
2. 新增 **T05 OMP 隔離試跑**：自有目錄安裝釘版 `omp`（Oh My Pi）；只驗 Windows headless 程式化喚出、載入假契約＋薄投影、跑完寫回 typed HANDOFF、程序乾淨退出。設定小改限喚出模板、關 yolo、壓低 task 並發、工具面僅投影／HANDOFF（不可自己施工）。不常駐、不派三軌工、不寫三軌檔、不佔 Go/checker 優先序。試跑通≠啟用。
3. 停點計數更新：**六件任務收據（T00–T05）落盤**＋T06 封存讀回＋closeout。

## 控制面與唯一 writer

- **唯一 canonical writer**：本票 Main（Codex）。平行子代理只讀分析／獨立驗證，不寫 canonical。
- **HARNESS**：`harness/*.py`；每次真執行落 argv、cwd、exit、stdout/stderr sha256、subject digest。
- **LOOP**：`control/LOOP-LOG.jsonl`；每輪執行→審查→研究（必要）→RCA→修補→回歸→驗收。
- **JIT / DAG**：`control/jit-state.json`、`control/DAG.json`；可 JIT 增節點，不減驗收。
- **共用收據帳**：`C:\Projects\Agent_Workspace\E12 & SUNF-VNMCE_Workspace\SWNF_Workspace\SHARED-RECEIPT-ACCOUNT.jsonl`，只寫 `segment_id=SWNF-GENIE-L1L2-L3-FLEET-2026-12-28` 自有事件段，append-only；自帶 segment seq／prev digest。
- **AES 控制**：穩定版 1.1.2 掛載 CLI（`fleet/seat2-claude-code/mount/aes-stable-1.1.2/aes`）做 version／doctor 與 plan 檢核；不修改掛載版與 AES 本體。

## 動態 DAG（初版；JIT 可加節點）

| ID | 任務 | 等級 | 依賴 | 產物／證據 |
|---|---|---|---|---|
| T00 | 現況讀回：Seat2 HANDOFF、六項 trial、countersign＋四項實測；釘 AIS 1.1.2／P1 基線；必要時 P1 後補首演封存 | S | — | `evidence/T00/**`、`control/P1-BASELINE.json` |
| T01 | 第三席 `seat3-opencode` 成軍：OpenCode 釘版、Go 模型釘版、模型硬門、待命規則、T6 真接手 | S | T00 | `fleet/seat3-opencode/**`、`evidence/T01/**` |
| T02 | checker 定版：Seat2 CLI vs Orca 雙路同 brief/subject；diff 入帳；模板＋標準/主體雙指紋；CLI 正式、Orca 降呈現派工台 | S | T00 | `fleet/l1l2-lite/templates/**`、`evidence/T02/**` |
| T03 | L2 簡易：AES 票必過 L2；票級/席位級派工標籤；真 AES 工單 dogfood；碰觸次數成本證據 | M | T01,T02 | `fleet/l1l2-lite/**`、`evidence/T03/**` |
| T04 | L1 簡易：主聊天單一入口；append-only 薄協調投影；AES 帳本衝突優先；刪投影重建一致 | M | T03 | `fleet/l1l2-lite/**`、`evidence/T04/**` |
| T05 | OMP 隔離試跑：釘版安裝、假契約＋薄投影、headless、typed HANDOFF、乾淨退出、r收據 | M | T04 | `fleet/l1l2-lite/omp-isolated-trial/**`、`evidence/T05/**` |
| T06 | 收尾：六件任務收據核對、四欄位殘餘入全域殘餘帳、封存＋非 force 上推＋遠端讀回＋還原演練、HANDOFF、白話 closeout | S | T00–T05 | `evidence/T06/**`、`seal/**`、`HANDOFF.md`、`CLOSEOUT.md` |

## 佇列與優先序

1. 軌一答案卷出題／封存、checker 校準、分類抽查、RCA 互援先排。
2. 本票 Go 用量與第二席 checker 呼叫排最末；呼叫前讀取共用帳／軌一狀態；遇 429 熔斷，不切份額、不改判定、不重試風暴。
3. 第三席平時不派工；T6 試跑只作一次故障接手實測，不作常態派工。
4. OMP 試跑走自有／本地、不佔 Go/checker 佇列；若需模型呼叫則先驗可用非共用路線，否則照實降級且不假完成。

## 邊界

- 不寫三軌檔案、`source/` 正本、答案卷、P1 檔案；P1 封存前不寫 `fleet/seat2-claude-code` 與 AES 本體。
- 不建常駐 runtime／daemon／scheduler／自動分房／第二帳本／第二意圖帳本。
- 所有宣稱 `TEST_ENV_ONLY`；`SAME_MODEL_BOUNDED` 必標；不假完成，UNVERIFIED 留殘餘。

