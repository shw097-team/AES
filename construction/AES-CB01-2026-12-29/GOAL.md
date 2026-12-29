# GOAL｜卡48 熔斷查核點真接線（計數＋擋＋trip 事件）

- **Ticket**：`AES-CB01-2026-12-29`（Owner 1 號看板卡48／票48）
- **Goal ID**：native goal `01a2c216-af30-7a90-b9a8-120d5426211f`
- **Plan**：`P-AES-CB01-R1`（JIT orchestration × HARNESS × LOOP × dynamic DAG）
- **Claim ceiling**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`public_release=false`；`published=false`
- **Owner authority**：本次卡48授權四段；Owner 2026-12-29 明定 threshold `>=3` 取代原 `>=2`，trip 後流程為副手診＋裁、總管轉、施工房修、第二席驗；不推 Owner 裁決。

## 成功條件

1. 熔斷唯一強制點落在 harness 修補入口，逐實例修補前真查；同一工作樹內無第二條未查核的修補執行路徑。
2. 持久計數寫入工單目錄，雙鍵＝`blocking_id`＋結構化缺陷族 `family_fingerprint`；換名、換敘事、換例句不重置；跨 session 持久、跨房可讀。
3. 三個 trip 條件任一成立即拒絕逐實例修補：同號 blocking ≥3 輪／審查已命名機制根因後同族再重演 1 次／連 2 輪實例修補 blocking 不降。
4. 判定器故障（逾時／空回傳／狀態檔損毀）fail-closed；trip 事件含工單、blocking 編號、缺陷族、計數軌跡、證據包路徑＋digest，並指示總管凍結同族實例修補及派副手；AES 不內嵌 RCA 模板。
5. 驗收 (a)–(g) 全過，含卡20 attempt05–10 換詞回放、前四輪真結構修補不誤跳、變異拿掉查核點必紅、真工單跑出 trip 紀錄。
6. 基線 patch 有 delta 重驗、可回滾 LKG、封存 ZIP 讀回；第二席 fresh-context review blocking 0；結案附原始對照核銷表。
7. 其餘三件套只登記 MAKER 佇列並附同一套故障注入判準，不施工；不雙寫卡21 B 帳本、不碰在跑房 subject、不宣稱超過 `TEST_ENV_ONLY`。

## 停點

驗收 (a)–(g) 全過＋第二席審查 blocking 0＋封存讀回＋結案報告交付即停；下一階段待 Owner 授權。
