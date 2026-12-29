# PLAN — SWNF GENIE L1~L2 lite × Codex + Claude + AES L3 艦隊成軍

**Goal**：`SWNF-GENIE-L1L2-L3-FLEET-2026-12-28`｜**Plan**：`P-SWNF-GENIE-L1L2-L3-FLEET-R3`  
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

## 2026-12-29 續跑計畫（Owner 核准；不重開 session、不重做 T00–T05）

### 新增 DAG 節點

| ID | 任務 | 等級 | 依賴 | 驗收／證據 |
|---|---|---|---|---|
| T07 | 第二席獨立唯讀複核六收據＋封存；finding 修補＋負測＋再複核至 blocking=0 | S | T00–T05 | `evidence/T07/**`；Seat2 decision/envelope |
| T08 | 六筆四欄位殘餘可執行 append 包（腳本＋預檢＋冪等＋負測）；P1 乾淨交接即執行補送／delta／分段／入帳 | S | T06 | `evidence/T08/**`；append package + tests |
| T09 | P1 封存／交接狀態唯讀重查迴圈（不寫 P1／AES） | S | — | `evidence/T09/**`；recheck log |
| T10 | 公開 repo `SWNF-GENIE`：去識別打包＋secret scan＋建 repo＋非 force 上推＋fresh clone 讀回／測試／收據 | S | T07,T08 | `evidence/T10/**`；`publish/SWNF-GENIE/**` |
| T11 | 結案封存：最終非 force 上推＋遠端讀回＋還原演練＋HANDOFF／CLOSEOUT 結案版＋五條件核對 | S | T07,T08,T09,T10 | `evidence/T11/**`；`seal-final/**`；結案文件 |

### 執行順序（JIT／併行）

1. 先啟動 T09 的 P1 唯讀重查基線；之後在 T07/T08/T10 執行期間做事件式重查（不是空轉重跑同一檢查）。
2. T07（Seat2 獨立複核）與 T08（殘餘 append 包）併行；T07 finding 修補後回歸再送複核，blocking 未歸零不得進結案。
3. T08 以 public-package 可移植寫法產出，P1 乾淨交接才對 AES 全域殘餘帳執行；P1 未交接時保留預檢／冪等／負測收據。
4. T10 製作公開發佈樹（去除本機絕對路徑／憑證／vendor node_modules），secret scan 與負測通過，才建立 `shw097-team/SWNF-GENIE` 公開 repo 並上推；
5. T11 最終封存與讀回；`UNVERIFIED`／`HOLD` 不得作結案出口；施工方不代簽 Owner 驗收（Owner 已於 2026-12-29 接受結案，見下節）。

### Owner 2026-12-29 結案接受（併入現行 plan／tasks，不重開不重做）

- 接受事實：T00–T11 完成、公開 repo `shw097-team/SWNF-GENIE` 已上推讀回、殘餘六筆照帳到期、宣稱上限 `TEST_ENV_ONLY` 不變。
- 狀態更新：`owner_acceptance` 由 `PENDING_OWNER` → `ACCEPTED_BY_OWNER_2026-12-29`（Owner 接受日期 2026-12-29）；紀錄見 `control/OWNER-ACCEPTANCE-2026-12-29.json`。
- 動作（完成即停）：同步 `HANDOFF.md`／`CLOSEOUT.md`／公開 repo README 狀態行；封存增補＋非 force 上推讀回；不重開、不重做已完成項。

### 憑證與公開衛生

- 憑證只注入 child env；不進命令列、檔案、log、receipt、commit；用畢不做副本。
- 公開 repo 只放可攜內容；禁止本機使用者目錄、專案絕對路徑、token、API key、個資路徑；`vendor node_modules` 排除、lockfile 與版本保留。
- Secret scan 為 hard gate：任何命中即停止該批、RCA、清除後重掃，掃描收據進共用收據帳自有段。

### Owner 2026-12-29 額度更正

- **不設 token／時間／工作單位額度**；成本只記帳回報，不因成本縮小範圍、切片或停工。控制檔無預算／額度／上限欄位；更正紀錄見 `control/OWNER-CORRECTION-2026-12-29-BUDGET.json`。

