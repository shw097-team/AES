# TASK LIST — AES-P0-RCA-2026-12-27-01（round7 / loop-to-closure）

- 更新（UTC）：2026-12-28T06:12:22Z
- 完整機讀表：`construction/AES-P0-RCA-2026-12-27-01/TASKS.tsv`
- 同一內容同步於 `round3/`；不重開已結任務，已完成項附證據路徑。

## 九項收斂紀律任務（新增，不與 R3 重複）

| ID | 任務 | 負責線 | 依賴 | 驗收方式 | 狀態 | 證據／停點 |
|---|---|---|---|---|---|---|
| C-01 | 預審梯級 L0→L1→L2→L3 | Main + Carver（fresh-context 唯讀子代理） | R3-10 | L0 schema/secret/歷史 hash/PS parse；L1 真入口+負向 mutants 先紅後綠；L2 四軸 finding 落盤；L3 凍結+全量+守門員 | IN_PROGRESS | `round3/PREREVIEW-ROUND7-PLAN.md` → `PREREVIEW-ROUND7.md`；有真阻斷先修再凍結 |
| C-02 | 缺陷趨勢帳 `DEFECT-TREND.tsv` | Main | 每輪審查 | 欄位完整、R2–R6 回填、R5 timeout 不計產品退件、未知 null、原始 finding 不刪改、隨證據凍結、報告附趨勢表 | IN_PROGRESS | `construction/.../DEFECT-TREND.tsv`；最終凍結前更新 |
| C-03 | 收斂 RCA 觸發（方法 RCA） | Main | 連續 2 輪退件未減或層級加深 | 查存在性代理/AC 對照/自檢覆蓋率，修預審清單與施工紀律，落盤後續跑 | DONE（R2–R6） | `round3/RCA-METHOD-ROUND6.md`、`round3/RCA-AES-...-ROUNDS2-5.md` |
| C-04 | 成本門與預算法位 | Main + 子代理盤點 | 每輪審查 | 逐輪量測輪數/token；3 輪或新增 3,000 萬先落盤成本報告並續跑；hard caps 八值 null 標 `BUDGET_CAPS_UNCALIBRATED` | IN_PROGRESS | `round3/COST-REPORT-ROUND7.md`（觸發門檻時落盤）；基線累計 68,177,517 tokens / 8,048.31s |
| C-05 | Closure 單一判定式 | Main + 子代理稽核 | R3-12 | `structural_ok ∧ 全 AC ∧ valid R1 ∧ valid R2 ∧ 同 subject ∧ 獨立 principal/key ∧ policy/oracle 有效 ∧ 無未解阻斷`；`REVIEW_ATTEMPTED` 不可消費；subject 與 manifest 分離 | IN_PROGRESS | `validator.py`、`build_aes_evidence.py`、post-review `R23-SELF-CHECK.json` |【superseded by Owner 收斂定案 2026-12-28＋私人夠用標準】
| C-06 | 守門員後處理修復與行為實測 | Main | guardian scripts | PowerShell AST 0 error；task exit/ledger 只 ACCEPT/ACCEPT/repeat trigger/crash/no verdict/REJECT/ERROR/CAS 冪等收據；ERROR 不當已審 | IN_PROGRESS | `p0-8/review_gate_guardian.ps1`、`C:/ProgramData/AES/gate/review_gate_guardian.ps1`、行為收據 |
| C-07 | Timeout 三分 | Main | review_runner/guardian | process timeout/no-progress/mission deadline 分開；`TIMEOUT`/`NO_VERDICT` 非產品退件；partial log 與已耗資源保留；重啟不重置 budget | IN_PROGRESS | `AES/bootstrap/review_runner.py`、`C:/ProgramData/AES/gate/review_runner.py`、`DEFECT-TREND.tsv` |
| C-08 | KPI 入結案報告 | Main | R3-14 | 安全逃逸 0、AC 覆蓋 100%、同根因重開 0、預審攔截率、外審逃逸、成本/accepted outcome | READY | `CLOSEOUT-REPORT.md` KPI 表 |
| C-09 | 藍圖與執行依據入 repo＋manifest/readback | Main | R3-13 | 結案封存同 commit 含 P0 工單原文、最終 RCA、本補充指令、DEFECT-TREND、雙審判定、結案報告；manifest 逐檔路徑+SHA-256；readback 遠端一致；研究鑑定文件只引用路徑指紋 | READY | AES r23 結案 commit；readback receipt |

## 既有 R3 任務（合併後狀態）

| ID | 任務 | 負責線 | 狀態 | 驗收／證據 |
|---|---|---|---|---|
| R3-01 | 對齊最終授權與九項紀律；更新四份文件 | Main | DONE | `GOAL.md`、`PLAN.md`、`TASKS.tsv`、`TASK-LIST.md`、`round3/*` |
| R3-02 | P0-8 gate/guardian/Appx/pipeline 修法 | Agent-Curie（唯讀） | DONE | 已整合，見 `round3/PREREVIEW-ROUND7-PLAN.md` |
| R3-03 | P0-4 PA 九閘真 receipt 修法 | Agent-Boyle（唯讀） | DONE | 已整合 |
| R3-04 | P0-5 受保護 worker 與 verifier 修法 | Agent-Mendel（唯讀） | DONE | 已整合 |
| R3-05 | 實作 P0-4（PA source/tests/evidence） | Main | DONE | `AES-PA-ASES/src/pa_ases/chain_gates.py`、`chain.py`、PA commit `af2824c2…`、tag `v0.1.0-r23-20261227-p0r7`、`freeze/PA-R23-R7-FREEZE.json`、`PA-R23-R7-READBACK.json` |
| R3-06 | 實作 P0-5 與 P0-8（AES source/bootstrap/tests/scripts） | Main | DONE | `run_facade.py`、`custody_pipe.py`、`run_custody_worker.py`、`gate_verify.py`、`run_review_gate.ps1`、`test_r23_gate_v2.py`、`p0-5/PROTECTED-RUN-POINTER.json`、`p0-5/MAIN-WRITE-PROBES.json` |
| R3-07 | 盤齊合併一支 consolidated admin script | Main | DONE | `PENDING-ADMIN-PLAN.json`、`scripts/reconcile_protected_components.py` |
| R3-08 | 執行 consolidated admin（一次 UAC） | Main+Owner UAC | DONE | `CONSOLIDATED-ADMIN-RECEIPT.json`、`PROTECTED-COMPONENT-RECONCILIATION.json`（pending=0） |
| R3-09 | 三套 plugin-dist/ZIP/installed caches 重建、delivery manifest、負測 | Main | IN_PROGRESS | 最終封存前以最新來源重建並逐檔比對；`P0-9-INSTALLED-CONSISTENCY.json`、`P0-9-INSTALLED-ONLY-E2E.json`、delivery manifest |
| R3-10 | 兩次全量 pytest + 安裝 E2E + 單輪 evidence/freeze | Main | DONE | `staging/run1-receipt.json`、`run2-receipt.json`（842 outcomes、837 passed / 5 skipped ×2）、`AES/evidence/r23/AMBP/r23/R23-FREEZE.json`（subject `e6aa76d1…`，1019 files） |
| R3-11 | Guardian 自動觸發第 7 輪 R1/R2 獨立審查 | SYSTEM guardian | READY | 待觸發；雙 signed ACCEPT 進 closure；REJECT 修復重審 |【superseded by Owner 收斂定案 2026-12-28＋私人夠用標準】
| R3-12 | Post-review collector + validate --require-review + manifest/負測 | Main | READY | post-review self-check PASS、validate exit 0、manifest/一致性/負測齊 |【superseded by Owner 收斂定案 2026-12-28＋私人夠用標準】
| R3-13 | AES additive r23 commit/tag/push/readback；PA/CKRS 封存確認 | Main | READY | 非強制推送 main + readback；PA/CKRS freeze/readback 確認 |
| R3-14 | 白話結案報告落盤 | Main | READY | 十項狀態、修復證據、雙判定+簽章、validate、指紋、趨勢表、KPI、UNVERIFIED、bootstrap/AMBP 需求 |
| R3-RCA | 每 2 輪未結案之強制方法 RCA | Main | DONE（R2–R6） | `round3/RCA-METHOD-ROUND6.md`、`round3/RCA-AES-...-ROUNDS2-5.md` |

## 原生子代理並行規則（Maker≠Checker）

- Carver（fresh context，唯讀）：L2 四軸對抗預審（行為證明／負向變異／寫入即受保護／身分鏈），
  只給原票、diff、AC、證據定位與失敗模式，不給預設 ACCEPT。
- 其餘可並行線（趨勢帳/成本/KPI、closure formula/guardian 後處理/timeout/入 repo）以唯讀子代理
  盤點事實，回報檔案路徑＋行號＋負測；Main 統籌整合與唯一 canonical 寫入判定。
- 預審不取代外審、不宣稱通過；不改 reviewer prompt/模型/判定條件。

## 八條增量修訂任務（A-01～A-08）

| ID | 修訂條款 | 負責線 | 依賴 | 驗收方式 | 停點／目前狀態 |
|---|---|---|---|---|---|
| A-01 | 成本門法位補述 | Main | 每輪審查 | hard caps 八值 null 期間無有效 cap 可超、授權為邊界；soft alert 達門檻落盤成本報告並續跑；校準後超限升級 Owner；不自填不自批 | IN_PROGRESS；`round3/COST-REPORT-ROUND7.md` |
| A-02 | RCA 觸發兜底 | Main | 每輪／事件 | 連續2輪未減或加深、累計再4輪未結案、同根因重開/重大安全逃逸/timeout 任一→方法 RCA 落盤續跑 | READY；`round3/RCA-TRIGGER-LOG.md` |
| A-03 | RoundGuard 當票查證 | Main + 唯讀子代理 | 結案前 | 查證 review 執行是否消耗 delivery round 落盤；若消耗用最小 adapter 修事件映射（不另造 mission id）；制度化列 P1 | IN_PROGRESS；`round3/ROUNDGUARD-VERIFICATION.json` |
| A-04 | 驗收負例表入 TASKS | Main + 唯讀子代理 | L1 mutants | P0-0～9 逐項負例表，作為 L1 mutants 清單，逐項先紅後綠證據 | IN_PROGRESS；`construction/.../ACCEPTANCE-NEGATIVES.tsv` |
| A-05 | 缺陷帳補七欄 | Main | 每輪審查 | 新增 valid_verdict、severity、first_seen、closed_verified、coverage_executed、cost、evidence_ref；coverage=executed/分母入KPI | IN_PROGRESS；`DEFECT-TREND.tsv` |
| A-06 | signing ACL 結案前證據 | Main + 唯讀子代理 | 結案前 | signing ACL 讀回＋主帳號不可代簽負測收據；整鏈保護硬化列 P1；宣稱 TEST_ENV_ONLY | IN_PROGRESS；`p0-8/SIGNING-ACL-READBACK.json`、`MAIN-CANNOT-SIGN-PROBE.json` |
| A-07 | KPI 非門檻明文 | Main | 結案報告 | KPI 僅量測指標，不新增結案門檻；closure 依工單＋判定式 | READY；報告明列 |
| A-08 | timeout／CAS 層級註明 | Main | 每輪審查 | timeout 三分先落記帳分類與統計口徑；產品程式修改逐項標明並入趨勢帳，不擴大 P0 | IN_PROGRESS；`round3/TIMEOUT-ACCOUNTING.md` |
