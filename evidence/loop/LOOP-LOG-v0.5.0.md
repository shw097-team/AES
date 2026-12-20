# AES v0.5.0 Engineering LOOP Log（AMBP 2026.12.20-r5）

> 工程全棧 LOOP ≤5 iterations；產品 L3 delivery rounds ≤3，兩者分層。所有結果為 `TEST_ENV_ONLY`；`host_authenticity_verified=false`；R2 runtime 保持 PLANNED。v0.1–v0.4 歷史 log 保留，不改寫。

## Iteration 1 — Baseline / research / AMBP v0.5 draft

- **execute**：固定 baseline AES v0.4.0（`009bf89…`），跑 pytest 得 121 passed／1 named skip；建立 `upgrade-2026.12.20-v05` GOAL／PLAN／TASKS 與 CKRS JIT research 工作目錄。
- **research**：三條並行唯讀子代理完成 Lane A（r2→AMBP REQ/DAG/AC 映射與舊條文修訂）、Lane B（版本／測試／編譯器影響）、Lane C（紅隊防降級與狀態分離）；Main 交叉比對後決定 36 REQ／38 DAG／58 AC（36 歷史回歸＋11 DOC＋11 runtime PLANNED）。
- **execute**：更新 sources r5、Owner v05、CR-019、四份 Blueprint、GOAL／Master／README／AGENTS／policies／EVIDENCE-MAP；版本／profile／lock 欄位與 claim 邊界更新；初次以 PA-ASES Blueprint Compiler 重編 bundle 成功。
- **test**：首次完整 pytest 124 passed／4 failed／1 skipped。失敗為：缺 v0.5 LOOP log、bundle pack 未含 `DOC_CONTRACT_TESTED` 狀態字、現行 B01 仍含退役字串、缺 `pytest-v05` raw 檔（尚未產生）。
- **review**：核對失敗均為本輪新需求同步／證據尚未建立，不是 v0.4 功能 regression。
- **rca**：根因為 AMBP sources acceptance expected 未帶狀態分類、文件防降級句保留字面舊詞、以及新證據尚未落盤；不是產品行為錯誤。
- **repair**：加入 acceptance sources 狀態前綴、修正現行 B01 防降級措辭、更新 spec 狀態紀律、初次以 PA-ASES Blueprint Compiler 重編 r5 bundle（中間 digest `37b13298…`）並同步 lock；保留 v0.4 歷史證據路徑。
- **regression**：待下一輪完整 pytest／E2E／doctor／manifest／secret scan 重跑。
- **acceptance**：尚未最終驗收；R2 runtime AC-48..58 保持 PLANNED；等待 fresh review 與交付證據。

## Iteration 2 — Rebuild / repair / regression verification

- **execute**：重跑 v0.5 E2E（產物在 `evidence/v05/e2e/`，version `0.5.0`／`2026.12.20-r5`）；執行 doctor live CKRS v0.5 readback，`ambp_bundle` 6 成員驗證通過。
- **review**：檢查文件契約、bundle 自足、狀態分離、退役 claim 與 fixture 推論禁令；預期以 fresh-context reviewer 正式審查。
- **test**：重跑完整 pytest 得 129 passed／1 named skip、exit 0；raw 存 `evidence/tests/pytest-v05.txt`，receipt 存 `evidence/tests/pytest-v05-receipt.json`。
- **research**：保留 r2 方案作為 provenance；所有 normative 內容已內嵌 AMBP，不由外部連結單獨承載。
- **rca**：若重跑仍有失敗，依 fail-closed／狀態分離／version drift／evidence missing 四類定位；不修改 expected 或 Oracle 以取巧。
- **repair**：只修補本輪 AMBP／文件／測試同步缺口；不改歷史 v0.4 證據。
- **regression**：舊 v0.4 CLI 功能、CKRS v0.5 binding、CEE、manifest 與 bundle negative tests 全保留。
- **acceptance**：已完成 full pytest、E2E、doctor live、secret scan 0、wheel/install/restore drill；fresh review、manifest、remote readback／clean clone 尚待完成，未達前不宣完成。

## Iteration 3 — Fresh review / repair / regression

- **review**：兩個 fresh-context 唯讀 reviewer 完成：docs lane `HOLD 0 P0/4 P1/3 P2`，code/evidence lane `HOLD 0 P0/3 P1/5 P2`；未發現新 runtime AC 假 PASS，但指出 acceptance 計數漂移、E2E 舊 bundle digest、manifest 未重建、交付證據缺失、追溯矩陣未實體化與腳本 fail-open。
- **research**：CKRS JIT O0–O8 已完成；`report-audit` 0 missing、0 invalid、56 locators、17 distinct、coverage 0.6296、`ok=true`；research report 與 manifest verify 通過。
- **test**：review findings 逐項建立 regression：新增 sources↔cases exact expected/count sync、E2E↔bundle↔lock digest 一致、實質契約 token、trace matrix 等 assert；重跑 pytest 129 passed／1 named skip。
- **rca**：根因是 r5 升級後部分舊 acceptance 文字未同步、bundle 重編與 E2E 執行順序造成 digest 暫態，以及交付階段證據尚未落地；不是 v0.4 runtime 功能 regression。
- **repair**：修正 AC-33 計數、sources acceptance expected 同步 cases、加 R1–R14／T-C0–C11 追溯矩陣、以最終 bundle `e57d28c0…` 重跑 E2E、e2e/secret-scan 改 fail-closed、補 pytest receipt 命令／skip note、更新 LOOP report、加入 Round-1 review evidence 與 disposition。
- **regression**：修補後重跑完整 pytest、E2E、doctor、secret scan；manifest 將於最終寫入前重建並驗證。
- **acceptance**：Round 1 為 HOLD；待最終交付後進行 fresh-context re-review，0 P0/P1 才進完成態；R2 runtime AC-48..58 仍 PLANNED。

## Iteration 4 — Delivery / final re-review repair

- **execute**：commit `e94b0ad3094fe0b8a1171a5649bec79917bedade`（tree `7d7328d1661debb7954a6e1d6087e2252216c5c0`）push `shw097-team/AES` main；remote readback 一致；獨立 clean clone 實跑 129 passed／1 named skip、doctor true、manifest 194／194。
- **review**：fresh-context Round 2 re-review 回 `HOLD 0 P0/2 P1`：其一為 Round 1 review 檔案仍標 HOLD 而 docs/acceptance 已宣 0 P0/P1；其二為 delivery drill 仍記錄中間 bundle digest `37b13298…`。另列 P2：receipt 命令字串引號、trace matrix 抽查、E2E content_digest 未驗。
- **rca**：屬交付帳務與最終重建順序問題，不是功能、版本或安全 regression；drill 在最終 bundle 重編前執行，review/LOOP 尚未記錄最終輪。
- **repair**：以最終 bundle `e57d28c0…` 重跑 wheel／install-restore drill；補 `content_digest` 一致性測試；將 R1–R14/T-C0–C11 矩陣加入 spec；修正 pytest receipt 命令字串並重跑；更新 review disposition、LOOP report、workspace REPORT／PLAN／TASKS。
- **regression**：重跑 129 passed／1 skip、E2E v05、secret scan 0、manifest verify 194/194、0 mismatch；workspace `install-a-doctor.json`／`restored-doctor.json` 已以最終 bundle `e57d28c0…` 重新捕獲，與 `build-install-rollback.json` 一致。
- **acceptance**：fresh-context Round 3 final confirmation 回 `ACCEPT 0 P0/P1`；R2-P0..P8／P7-PG 全部 PLANNED；正式 release/HOLD/license 邊界不變。最終 bookkeeping commit／push／readback／clean clone 記錄於 `FINAL-REMOTE-READBACK.json` 與 workspace delivery。
