# SESSION ADDENDUM · R23（W0 接管）

- 採用控制包 r2 與薄 PROMPT r2；Goal 恢復 active。
- 原始 Artifact（run `47958454241` attempt 1）已下載並驗證：attested `73aed58b…`、candidate `be9d580f…`、product-subject `ec237468…`（皆與控制包表相符）；zip CRC OK；`RESULT-MANIFEST.json` SHA256 `733a7c02…`。
- `BINDINGS-R22.json`：**32/32 PASS**，artifact digest 與 GitHub API 一致。F-R20-05 關閉。
- Maker 認證：指定的 `PA-ASES Maker (restricted).txt` 存在於 `API KEY` 目錄（與 R 根 `_API.txt` 同 token），identity `shw097`；**token 仍具 repo admin:true**，F1 未解，不可用於正式升格。
- 交付分支 fast-forward `04cb5f5 → 47e8e6e`；PR #8 head 已更新；遠端讀回報告 bytes 相符。
- 文件更新：JQ 簽署包 32/32、CLOSED-CHECKLIST/ACCEPTANCE、FINDINGS 05/06、OWNER-ACTIONS。
- 下一步：W1 管理面候選/Required Check；W2 dossier/AC 補強；W4 B 軌 OVE；W5 隔離自舉。

## Content identity
- 新增 `content_digest`（bundle 與 dist）：排除時間與 digest 欄位，legacy digest 不變。
- 移除 `discovery.json` 的 `discovered_at`。
- 同輸入 compile/build 兩次：bundle `0eab4c52…`、dist `e332894a…` 相同；legacy 仍不同。
- 受保護 harness 226/226 PASS；舊 determinism CR superseded。

## W1 Required Check（R23 準備）
- qualified_check.py：producer payload 與 consumer 驗證（app.id=15368、exact SHA、external manifest），10 個負測。
- 實際 ruleset 判定：CONTEXT_NOT_REQUIRED / NO_QUALIFIED_CHECK / RULESET_MISSING_REQUIRED_CHECK。
- 交付：W1-REQUIRED-CHECK-R23.md、W1-ruleset-main.json、W1-qualified-check-job.yml；待 Owner 套用 workflow 與 main ruleset。

## 單一驗收 gate
- `verify_all.py`：status、JQ packet、dossier、provenance、guide 一次執行；實跑 PASS 5/5。required check 未成立時顯示 SKIP/FAIL，不假裝 PASS。

## 安裝版繁中入口實測
- 直接執行安裝後的 `scripts/start-poc0.ps1`：UI 啟動、中文上傳成功、停止後資料仍在。
- `backup-poc0.ps1` 與 `restore-poc0.ps1` 均成功；restore 後 DB 有 1 筆文件。
- 修正：三個 .ps1 加 UTF-8 BOM（PS5.1 Big5 解碼會吞掉結尾引號）。證據：`evidence/DOC-EXEC-R23.json`（本地）。

## O2D/OVE 試驗器
- `o2d_trial.py`：凍結協議（A/B-core/B-qualified、每組 3 次、12 指標、硬 gate），拒絕缺案/重複/fixture 不符。
- 協議 digest `7e695970…`；目前 0 trials，報告 **NOT_MEASURED**（不假造 PASS）。

## BX 矩陣消費（R23）
- x-check.py 改為讀取 SELFHOST-R20-RUN 與 CLEAN-REBUILD-R23：BX02/BX04 由 NOT_PROVEN → PROVEN_LOCAL；BX06 使用空白重建證據。
- 現況：BX01/03/09 PROVEN；BX02/04/05/06/08/10 PROVEN_LOCAL；BX07 PARTIAL（Chat/Work）。

## D 矩陣重算（R23）
- D10 依 D10-SCOPE-DECISION.json 改為 PROVEN（synthetic IN_SCOPE、live OUT_OF_SCOPE；Q/S 與 P0 已正式）。
- 現況：12 PROVEN / 3 PROVEN_LOCAL / 3 PARTIAL（D01/D02/D05 待 Chat/Work 真功能）。

## Raw 重比對
- 原始 `product-subject-47958454241.zip` 的 226 份 raw 與本機重判逐案比對：`exit/expected/observed/detail` 全一致（0 mismatch）。

## verify_all 含 raw 重比對
- `verify_all.py --raw-dir ...` 現會執行 `raw_recompare.py`；實跑 PASS 6/6（status/JQ/dossier/provenance/guide/raw）。

## O2D 首批結果
- A 3/3、B-core 3/3 完成，每 run 8/8 測試、12 指標、phase2 恢復成功；B-qualified 0/3。
- 整體 OVE 仍 NOT_MEASURED；詳見 `O2D-SUMMARY-R23.md`。

## O2D 九次完成
- A 3/3、B-core 3/3、B-qualified 3/3；12 指標全量、硬 gate 全真；report MEASURED。
- OVE 由 NOT_MEASURED 轉為資料已量測；JQ 仍需獨立裁決。

## vN→vN+1 同鏈證據
- vN `79850e1`（run 47958454241）與 vN+1 `78f34ea`（run 47987479003）皆為受保護 226/226 PASS；D11/BX03 已消費此同鏈證據。

## v34b 同 digest 重建與交付實測（PASS）
- 來源：`git archive 78f34ea` → 197 檔；tree digest 前後均為 `8befdeca…`（重建不變）。
- pytest 71 passed / 2 skipped（0 fail、0 error）；`pa_ases chain` COMPLETE（assurance PASS、installed 0.1.0）。
- `install-verify.py` 8/8 PASS（dist digest `29309114…`）。
- 安裝版繁中啟動器實測全真：install、BOM、UI、中文上傳、停止後資料、backup、restore、1 筆還原；dist digest `7d63a022…`。
- 證據：`evidence/REBUILD-V34B.json`、`evidence/DOC-EXEC-V34B.json`（本地）。

## BX10 隱藏 workspace 與 pins（PASS_LOCAL）
- 出貨程式掃描（`src/pa_ases`）：個人絕對路徑、workspace 名稱、seed prompt、互動輸入、外部 URL 皆 0 命中。
- 工具腳本僅 2 類已解釋命中：`bx-check.py` 自身偵測字面值、`build-plugins.py` 的 JSON `$schema` 識別碼。
- 隔離真跑：在含空白與中文的外部目錄、只給 `PYTHONPATH=src` 執行 `python -m pa_ases chain` → COMPLETE，bundle `c09f1adb…`；樹 digest 前後不變。
- pins：Python 3.11、stdlib only、tree `8befdeca…`、core manifest 與兩個 dist digest；`evidence/PINS-V34B.json`。
- 證據：`evidence/BX10-EVIDENCE.json`。

## Chat／Work 同件功能測試前置（READY_PENDING_OWNER）
- 固定 fixture `delivery/chat-work-fixture.md`（`cw-fixture/1`，atoms A1–A3）：Chat 與 Work 必須用同一份輸入。
- Runbook `delivery/CHAT-WORK-FUNCTIONAL-TEST.md`：Chat 產出四 PACK zip → 主控以 `pa_ases import` 驗；Work 執行並回 state → 主控以 `pa_ases status` 驗。
- runbook 自測：對既有 bundle `c09f1adb…` 實跑 `import` + `status`，10 切片、10 tasks，PASS。
- 證據：`evidence/CHAT-WORK-FUNCTIONAL-PREP.json`；真功能仍待 Owner 登入操作（不得以唯讀觸發記 PROVEN）。

## PREQUAL（升格前 GO／NO-GO）
- 新增 `delivery/tools/prequal.py`：只讀既有證據聚合成單一判定，不重跑資格、不把缺檔當 PASS。
- 十項全真：qualification（run/226/七 required）、vN 與 vN+1 raw 226/226、同 digest 重建、status CONSISTENT、verify_all PASS、JQ 17/17、BX10 PASS_LOCAL、Required Check 接線校準、promotion dry-run OK。
- 判定 **GO_PENDING_OWNER**；擋住的三件事仍是：Owner 隔離管理升格、Chat/Work 真功能、JQ 五維獨立裁決。
- 證據：`evidence/PREQUAL-V34B.json`；工具測試 70 passed。

## 剩餘案件補證（提案，不改裁決）
- `PB-G01`：11 MD＋manifest 審計完成（sha256/LF、bytes、lines、heading；skills/contracts/profiles 相符；LICENSE/NOTICE 存在）→ 提案 EVIDENCE_AVAILABLE，仍需獨立覆核。
- `SRC04:T07`：O2D 九次實測 `human_interventions=0` → 提案 EVIDENCE_AVAILABLE（caveat：量測於凍結 fixture）。
- `PB-G05`：provenance＋pins 已足 → 提案 EVIDENCE_AVAILABLE，license 簽核仍屬覆核。
- `T-PIN`／`PB-G03` 維持 HUMAN_REQUIRED：前者缺 provider/rights 與 Chat/Work parity，後者缺權威 EP/D/ADR/CR 清單。
- 證據：`evidence/PB-G01-AUDIT.json`、`evidence/REMAINING-EVIDENCE-ADDENDUM-R24.json`。
- 換行正規化：manifest 雜湊以 LF（git blob）為準；CRLF 工作樹的 raw hash 不同，跨平台比較需先正規化。

## 65 案裁決綁定（獨立裁定輸入）
- 新增 `evidence/ADJUDICATION-BINDINGS-R24.json`：逐案重算三類綁定（referenced file sha256、covering case raw sha256、run id）。
- 結果：65 案中 39 案有綁定、26 案目前無任何綁定；檔案與 raw 皆 0 漂移、0 缺件。
- 重要：raw sha256 是 **run-scoped**（同一案的 raw 在 r20/r21/r22/r23 各不相同），裁決時必須固定同一 run，否則會誤判漂移。
- 26 個無綁定案即獨立審查者的優先清單（多為 OWNER/HOST/WAIT/DOMAIN）。

## Slice 退出稽核修正（R24）
- 舊稽核把 `SRC04:T01/T02/T03` 的後兩項誤判 UNMAPPED，使「0/12」被誤讀為退出未執行。
- 修正後（前綴繼承、AC 簡寫、BX 範圍、全形冒號）：退出觀測 **9/12 已達**，未映射 0。
- 但 **EXIT_READY 仍 0/12**：每個切片都還有未裁定的適用案例；規則不允許以退出觀測代替逐案資格。
- 結論：main 的 9/12 勾選仍不成立，但理由改為「適用案例未裁定」。
