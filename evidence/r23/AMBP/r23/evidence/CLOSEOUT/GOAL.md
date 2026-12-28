# GOAL — AES-P0-RCA-2026-12-27-01（round7 / loop-to-closure）

- 更新（UTC）：2026-12-28T10:05:00Z
- **Owner 收斂定案（2026-12-28）**：AES 私人自用，夠用即收斂；雙 ACCEPT 不再是結案硬門。
  完成當前一程（run2 全量、證據凍結、L2 預審 7C 一次、外審一輪 R1/R2 當證據、validate、
  AES/PA/CKRS 封存推送讀回、白話結案報告）。只有假完成級漏洞（偽造 ACCEPT、fail-open、
  身分偽造、帳本可改寫）才修復續跑；證明嚴密度類退件列殘餘 UNVERIFIED 直接收斂，
  不重凍結、不重跑全量、不追雙 ACCEPT。原文：`OWNER-CONVERGENCE-DECISION-2026-12-28.md`。
- **私人夠用標準（standing，Owner 2026-12-28）**：`PRIVATE-ENOUGH-STANDARD.md`（五條件、
  假完成/嚴密度分類、攻擊清單、殘餘四欄位、分級軸）。本程完成標籤為「私人標準收斂交付」；
  不稱工單結案／PASS；validate 真實輸出照實入帳；不外推 TEST_ENV_ONLY。
- 授權依據：Owner 最終補充指令「收斂紀律——預審梯級、缺陷帳、方法 RCA、外部提取」；
  併同 loop-to-closure 授權（不設總輪數上限，結案前不得停在 REJECT）。【superseded by Owner 收斂定案 2026-12-28＋私人夠用標準】
- 目前狀態：ACTIVE。第二支 consolidated admin 已成功（pending=0、舊 run 已補
  `AESReviewers:(OI)(CI)(RX)`）；PR8 修復後 subject `e087072e…`（1020 files）；
  release/plugin/caches 已重建；L1 mutants 10/10；全量兩跑進行中。PR8 L2 對
  `d999b96e…` 回報 B1..B5，B1/B2/B4/B5 已修源碼（追加 P0-1 pytest log 結構/對帳負測），
  B3 已由 admin 同步。待 run2→單輪重建 freeze→L2(7C)一次→外審一輪→validate/封存/結案。

## 目標

以 AES 1.1.2 / AES-CKRS 0.9.0 / PA-ASES Blueprint Compiler 0.6.1 / FDE Stack 0.5.1
工具鏈（additive r23），把工單 `AES-P0-RCA-2026-12-27-01` 修到可結案：
修復 R2 四件真阻斷（P0-3/5/6/7）與 P0-1 收尾後續輪次留下的阻斷，完成
P0-0..P0-9 全數驗收、守門員雙獨立審查 ACCEPT、`aes r23 validate --require-review`
全綠、AES additive r23 commit/tag/non-force push/readback、PA/CKRS 封存確認、
白話結案報告（十項狀態、審查簽章、封存指紋、趨勢表、KPI、殘餘 UNVERIFIED）落盤。【superseded by Owner 收斂定案 2026-12-28＋私人夠用標準】

## 停點

雙 ACCEPT ＋ `validate --require-review` 全綠 ＋ AES commit/tag/push/readback ＋
PA/CKRS 封存確認 ＋ 白話結案報告落盤後即停；下一階段（P1/P2、新票、AMBP r23 編譯）
待 Owner 授權。結案前 REJECT 一律修復續跑，不停在 REJECT。【superseded by Owner 收斂定案 2026-12-28＋私人夠用標準】

## 已完成現況（不重做、不回退）

| 項目 | 狀態 | 證據 |
|---|---|---|
| P0-1 / P0-8.4 保留修復 | DONE（待 L3 回歸） | `AES/src/aes/r23/validator.py`、`AES/tests/test_r23_p0.py`、`construction/.../staging/run1-receipt.json`、`run2-receipt.json` |
| P0-4 PA 九閘真 receipt | DONE | `AES-PA-ASES/src/pa_ases/chain_gates.py`、`chain.py`、PA commit `af2824c29b19f58156ef85e2a2ec736515c18d1d`、tag `v0.1.0-r23-20261227-p0r7`、`freeze/PA-R23-R7-FREEZE.json`、`PA-R23-R7-READBACK.json` |
| P0-5 受保護執行 worker | DONE | `AES/bootstrap/run_custody_worker.py`、`AES/src/aes/r23/custody_pipe.py`、`run_facade.py`、`p0-5/PROTECTED-RUN-POINTER.json`、`p0-5/MAIN-WRITE-PROBES.json` |
| P0-8 fail-closed gate / Appx runtime | DONE | `AES/bootstrap/gate_verify.py`、`run_review_gate.ps1`、`review_gate_guardian.ps1`、`AES/tests/test_r23_gate_v2.py`、`p0-8/guardian-provisioning/CONSOLIDATED-ADMIN-RECEIPT.json` |
| 管理員 consolidated 佈建 | DONE（pending=0） | `.../PROTECTED-COMPONENT-RECONCILIATION.json`、`.../CONSOLIDATED-ADMIN-RECEIPT.json` |
| 兩次全量 pytest | STALE（PR8 修復改變 subject，待重跑兩次） | `construction/.../staging/run1-receipt.json`、`run2-receipt.json`（d999 舊收據） |
| 預審前單輪證據凍結 | STALE（d999，待新 subject 重建） | `AES/evidence/r23/AMBP/r23/R23-FREEZE.json`（舊 d999） |
| R2–R6 缺陷趨勢帳 | IN_PROGRESS | `construction/.../DEFECT-TREND.tsv`（本輪補齊最終欄位與 R5 timeout 標記） |
| 第 7 輪 L2 預審 | IN_PROGRESS | `construction/.../round3/PREREVIEW-ROUND7.md`（第一輪 F1–F5）；`PREREVIEW-ROUND7B.md`（PR8-B1..B5 已落盤）；最終新 subject 之 L2 待 7C |

## 九項收斂紀律映射（與既有 R3 任務合併去重）

| 編號 | 任務 | 負責線 | 依賴 | 驗收方式 | 停點 |
|---|---|---|---|---|---|
| C-01 | 預審梯級 L0→L1→L2→L3 | Main + fresh-context 子代理（唯讀） | 單輪證據凍結後、外審前 | L0 schema/secret/hash/PS parse 收據；L1 真實入口＋負向 mutants 先紅後綠；L2 唯讀四軸 finding 落盤 `PREREVIEW-ROUND7.md`；L3 受保護凍結＋全量＋守門員 | 有真阻斷先修再凍結；預審無簽收權、不宣稱通過 |
| C-02 | 缺陷趨勢帳 `DEFECT-TREND.tsv` | Main | 每輪審查後 | 欄位齊（round/attempt/subject/blockers/highest_layer/AC/root_family/reopened/coverage/precheck_detected/external_escape/wall/token/marginal_benefit/measurement_status/notes）；R2–R6 回填；R5 timeout 不計產品退件；未知 null；隨證據凍結；結案報告附趨勢表 | 檔案落盤並納入最終凍結清單 |
| C-03 | 收斂 RCA 觸發與方法 RCA | Main | 連續 2 輪退件未減或最高層級加深 | 檢查是否反覆產出存在性代理、驗收對照表完整度、送審前自檢覆蓋率；落盤方法 RCA 後續跑 | 不設總輪數上限、不停等授權 |
| C-04 | 成本門與預算法位 | Main | 每輪審查後 | 追蹤自本指令起輪數與新增審查 token（累計先儲 68,177,517）；到 3 輪或新增 3,000 萬即先落盤成本報告並續跑；policy hard caps 八值 null 標 `BUDGET_CAPS_UNCALIBRATED`（校準列 P1） | 成本報告落盤後續跑，不作為停工理由 |
| C-05 | Closure 單一判定式 | Main | post-review collector / validate | `structural_ok ∧ 全 AC ∧ valid R1 ∧ valid R2 ∧ 同 subject ∧ 獨立 principal/key ∧ policy/oracle 有效 ∧ 無未解阻斷`；`REVIEW_ATTEMPTED` 不可供 closure 消費；subject 與 verdict/delivery manifest 分離 | 任一不滿足即不得宣告結案 |【superseded by Owner 收斂定案 2026-12-28＋私人夠用標準】
| C-06 | 守門員後處理修復 | Main（canonical） | 守門員實作 | PowerShell AST/parser 驗證 0 error；task exit、ledger 寫入（只 ACCEPT/ACCEPT）、重複觸發、crash/restart、無 verdict、R1/R2 REJECT 行為收據；ERROR 不得當已審；CAS/冪等防同 subject 重複提交 | 全數負／正測收據落盤 |
| C-07 | Timeout 三分 | Main | review_runner / guardian | 分開 process timeout / no-progress / mission deadline；逾時記 `TIMEOUT`/`NO_VERDICT`，保留 partial log 與已耗資源；重啟不重置 budget | runner/guardian 證據欄位落盤 |
| C-08 | KPI 入結案報告 | Main | closure | 安全逃逸 0、AC 覆蓋 100%、同根因重開 0、預審攔截率、外審逃逸、成本/accepted outcome | 結案報告含 KPI 表 |
| C-09 | 藍圖與執行依據入 repo | Main | 審查 ACCEPT、封存前 | 結案封存時 P0 工單原文、最終 RCA 報告、本補充指令、缺陷趨勢帳、雙審查判定、結案報告隨 r23 證據 commit/push/readback；manifest 逐檔列路徑＋指紋；readback 驗遠端一致；研究鑑定類文件只在報告引用路徑指紋 | 與封存同 commit 驗收；不得只留 PC 研究資料夾 |【superseded by Owner 收斂定案 2026-12-28＋私人夠用標準】

## Closure 單一判定式

【superseded by Owner 收斂定案 2026-12-28＋私人夠用標準】以下舊判定式原文保留供追溯。

`structural_ok ∧ ALL_AC_PASS ∧ VALID_R1_ACCEPT ∧ VALID_R2_ACCEPT ∧ SAME_SUBJECT ∧
INDEPENDENT_PRINCIPAL_KEY ∧ POLICY_ORACLE_VALID ∧ NO_UNRESOLVED_BLOCKERS`

- `REVIEW_ATTEMPTED`（含 `review_gate=null`、TIMEOUT、ERROR、REJECT）不得供 closure 消費。
- 最終 `R23-SELF-CHECK.json` / post-review `R23-CLOSURE-REVIEW-GATE.json` 只由 post-review
  collector 在真 signed R1/R2 雙 ACCEPT 後寫 PASS。
- subject digest 與 verdict/delivery manifest 分離，避免循環 hash。

## 不變紅線

- 不改 r14–r22 封存 bytes、tags、舊 evidence tree、舊 review archive。
- 不弱化驗收、不縮小 P0、不改 reviewer prompt/模型/判定條件、不重設 `AESReviewerR1/R2` 密碼。
- API 金鑰不落盤、不進機器環境變數、不進 reviewer 環境檔。
- 宣稱上限 `TEST_ENV_ONLY`；`host_authenticity_verified=false`、`formal_qualification=false`、
  `production_release=false`；不對外發布；不自行展開 P1/P2。
- 不另造 mission id 逃 RoundGuard；不以 SECURITY_HOLD 中途停工（整鏈保護與 signing ACL 列 P1）。
- Main 是唯一 canonical writer；子代理唯讀或各自隔離寫入範圍；Maker≠Checker 不因並行放寬。

## 八條增量修訂映射（不推翻最終版、不中斷施工；UTC 2026-12-28）

| 編號 | 修訂條款 | 負責線 | 依賴 | 驗收方式 | 停點 |
|---|---|---|---|---|---|
| A-01 | 成本門法位補述（maps C-04） | Main | 每輪審查 | hard caps 八值 null 期間無有效 cap 可超，既有 loop-to-closure 授權為邊界；soft alert 達門檻落盤成本報告並續跑；預算校準完成後超限即升級 Owner；施工者不自填、不自批 | 成本報告落盤後續跑 |
| A-02 | RCA 觸發兜底（maps C-03） | Main | 每輪審查／事件 | 連續 2 輪未減或加深、或累計再 4 輪未結案、或同根因重開／重大安全逃逸／timeout 任一發生，立即方法 RCA 落盤後續跑 | RCA 落盤即續跑 |
| A-03 | RoundGuard 當票查證 | Main + 唯讀子代理 | 結案前 | 查證 review 執行是否消耗 delivery round 並落盤證據；若消耗，當票以最小 adapter 修正事件映射（不另造 mission id），制度化列 P1 | 證據落盤始得結案 |
| A-04 | 驗收負例表入任務 | Main + 唯讀子代理 | L1 mutants | P0-0～9 逐項負例表映射進 TASKS；作為 L1 mutants 清單，逐項先紅後綠證據落盤（測試 body 改寫必紅、假 host/echo 必紅、事後搬移保管必拒、缺判定 gate exit 非 0 等） | L1 清單與收據落盤 |
| A-05 | 缺陷帳補七欄（maps C-02） | Main | 每輪審查 | `DEFECT-TREND.tsv` 增 `valid_verdict`、`severity`、`first_seen`、`closed_verified`、`coverage_executed`、`cost`、`evidence_ref`；coverage 覆蓋率以 executed／分母計入 KPI；未知 null、原始 finding 不刪改降級 | 最終凍結前更新 |
| A-06 | signing ACL 結案前證據 | Main + 唯讀子代理 | 結案前 | 落盤 signing ACL 讀回＋「主帳號不可代簽」負測收據；整鏈保護硬化仍列 P1，宣稱上限維持 TEST_ENV_ONLY | 收據落盤始得結案 |
| A-07 | KPI 非門檻明文（maps C-08） | Main | 結案報告 | KPI 僅為結案報告量測指標，不新增結案門檻；結案條件仍以工單與 closure 判定式為準 | 報告明列 |【superseded by Owner 收斂定案 2026-12-28＋私人夠用標準】
| A-08 | timeout／CAS 層級註明（maps C-07/C-06） | Main | 每輪審查 | timeout 三分先落記帳分類與統計口徑；涉及產品程式修改者逐項標明並入趨勢帳，不擴大 P0 範圍 | 記帳分類與統計口徑落盤 |
