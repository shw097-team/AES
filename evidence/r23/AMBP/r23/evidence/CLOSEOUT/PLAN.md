# PLAN — AES-P0-RCA-2026-12-27-01（round7 / loop-to-closure）

- 更新（UTC）：2026-12-28T10:05:00Z
- **Owner 收斂定案（2026-12-28）覆寫停點條款**：雙 ACCEPT 不再是結案硬門；本輪完成
  run2 全量→凍結→L2 7C 一次→外審一輪（R1/R2 當證據）→validate→AES/PA/CKRS 封存推送讀回
  →白話結案報告。只有假完成級漏洞（偽造 ACCEPT、fail-open、身分偽造、帳本可改寫）才修復
  續跑；證明嚴密度類退件列殘餘 UNVERIFIED 直接收斂，不重凍結/不重跑全量/不追雙 ACCEPT。
  原文：`OWNER-CONVERGENCE-DECISION-2026-12-28.md`。
- **私人夠用標準（standing）**：`PRIVATE-ENOUGH-STANDARD.md`（Owner 2026-12-28）；本程
  完成標籤「私人標準收斂交付」，殘餘一律四欄位，validate 輸出與外審判定原文不動。
- 依據：Owner 最終補充指令（預審梯級、缺陷帳、方法 RCA、外部提取）＋ loop-to-closure 授權。
- 現況：第二支 consolidated admin 已成功（`pending_count=0`、舊 rollout run 已補
  `AESReviewers:(OI)(CI)(RX)`）；PR8 修復後新 subject `e087072e…`（1020 files）；
  release/plugin/caches 已重建、L1 mutants 10/10；run1 全量進行中（前一次缺
  `R23-SUBJECT-PIN.json` 的環境失敗已由 pin-only 修正，非產品回歸）。
  待 run2→單輪重建 freeze→L2(7C)一次→SYSTEM guardian 外審一輪→validate/封存/結案。

## 執行原則

1. **Main 唯一 canonical writer**；可並行線以原生子代理唯讀／隔離寫入執行，
   回報必含檔案路徑、行號、schema、負測；Main 統籌整合與唯一寫入判定。
2. **預審梯級**（每次證據凍結前）：
   - **L0 靜態**：schema / registry / secret / 歷史 hash / PowerShell parser（AST 0 error）。
   - **L1 行為**：目標測試、負向 mutants 先紅後綠、真入口執行、安裝 smoke；
     行為證明跑真實路徑，不以收據或檔案存在為據。
   - **L2 fresh-context 唯讀對抗預審**：只給原票／diff／AC／證據定位／失敗模式，
     不給預設 ACCEPT；照 R2 四軸（行為證明、負向變異、寫入即受保護、身分鏈）；
     輸出 finding_id/AC/repro/severity/root_family，落盤 `round3/PREREVIEW-ROUND7.md`。
   - **L3 受保護凍結**：全量 pytest 真跑兩次、安裝 E2E、證據彙整一輪、凍結 subject、
     由 SYSTEM guardian 觸發 R1/R2 雙審。
   預審抓到真阻斷先修再凍結；預審無簽收權、不取代外審、不宣稱通過。
3. **單輪重建**：一次最終證據只重建一輪；凍結後到審查完成前禁止重建證據，指紋漂移即停呈報。
   解除凍結時點：審查判定落盤後自動解除；新一輪只重建一輪。
4. **每 2 輪未收斂**：強制方法 RCA（找為何反覆產出存在性代理、修預審清單與施工紀律），
   落盤後續跑；不設總輪數上限、不停在 REJECT。
5. **成本門**：自本指令起再 3 輪未結案或審查 token 再累 3,000 萬，先到者先落盤成本報告再續跑；
   hard caps 八值 null → `BUDGET_CAPS_UNCALIBRATED`（校準列 P1）。
6. **管理員需求**：先完成全部受保護組件版本對帳與管線乾跑驗證，合併成一支 consolidated
   admin script 一次執行；不得逐格跳 UAC。本輪已確認 pending=0，不重跳。
7. **reviewer 邊界**：不重設 `AESReviewerR1/R2` 密碼、不改 reviewer prompt/模型/判定條件；
   API 金鑰只經 named pipe 記憶體傳遞，不落盤、不進機器環境變數或 reviewer 環境檔。

## 目前已完成（證據路徑）

- P0-4：`AES-PA-ASES/src/pa_ases/chain_gates.py`、`chain.py`；PA commit
  `af2824c29b19f58156ef85e2a2ec736515c18d1d`、tag `v0.1.0-r23-20261227-p0r7`；
  `construction/.../freeze/PA-R23-R7-FREEZE.json`、`PA-R23-R7-READBACK.json`；
  `AES-PA-ASES/evidence/r23/PA-R23-EVIDENCE.json`。
- P0-5：`AES/bootstrap/run_custody_worker.py`、`AES/src/aes/r23/custody_pipe.py`、
  `AES/src/aes/r23/run_facade.py`；`construction/.../p0-5/PROTECTED-RUN-POINTER.json`、
  `MAIN-WRITE-PROBES.json`；受保護 run `run-20261228T051527Z-9f396e7f`。
- P0-8：`AES/bootstrap/gate_verify.py`、`run_review_gate.ps1`、
  `review_gate_guardian.ps1`、`review_gate_trigger.ps1`；`AES/src/aes/r23/review_gate.py`、
  `AES/tests/test_r23_gate_v2.py`、`bootstrap/*`、`bootstrap-config.json`（Appx codex.exe，
  SHA-256 `354298e06c4272b6e5413bfd0554bc8f35e7862bc0dabe432909948964751beb`）。
- 管理員 consolidated（第一支）：`construction/.../p0-8/guardian-provisioning/CONSOLIDATED-ADMIN-RECEIPT.json`、
  `PROTECTED-COMPONENT-RECONCILIATION.json`（PR8 修復後重新盤點 pending>0，待第二支合併 UAC）。
- P0-1／P0-8.4：`AES/src/aes/r23/validator.py`、`AES/tests/test_r23_p0.py`；
  兩次全量 pytest `construction/.../staging/run1-receipt.json`、`run2-receipt.json`
  （842 outcomes、837 passed / 5 skipped，兩跑一致）；raw log
  `AES/evidence/r23-run1.log`、`AES/evidence/r23-run2.log`。
- 預審前凍結：`AES/evidence/r23/AMBP/r23/R23-FREEZE.json`（d999，PR8 後 **STALE**；
  需重建至新 subject）。`PREREVIEW-ROUND7B.md` 已記錄 PR8-B1..B5 與處置。

## 進行中與後續（自動 loop 到結案）

1. **PR8 修復收尾與新候選重建**（subject 將於最後 code 變更後重算）
   - L0：schema/secret/歷史 hash/PowerShell parse 掃描收據。
   - L1：新 subject 之目標測試、負向 mutants、安裝 E2E 收據對帳。
   - L2：fresh-context 唯讀子代理四軸對抗預審 → `round3/PREREVIEW-ROUND7C.md`。
   - 有 finding：修復→定向測→重跑兩次全量→單輪重建凍結→再預審；
     無 finding：落盤後送 guardian。
2. **補齊 C-02 趨勢帳**：回填 R2–R6、R5 timeout 分開標記、R7 列（送審後更新）；
   新增 C-04 成本/預算欄與 C-07 timeout 分類。
3. **送 SYSTEM guardian 外審**：以最新 freeze 執行
   `C:\ProgramData\AES\gate\review_gate_trigger.ps1`（Main 以 schtasks /Run 觸發；
   若沙盒擋 RPC 才單次提權，不算新管理員修補）。守門員執行前驗證：凍結收據存在、
   subject 與凍結收據一致、該指紋未審查過（每指紋只跑一次）、輸出寫入受保護目錄；
   驗證不過拒絕並留 log。等待 R1/R2 signed verdicts；`ACCEPT/ACCEPT` 才進 closure。
   REJECT → 修阻斷 → 兩次全量 → 重建凍結 → 再送，直到雙 ACCEPT。【superseded by Owner 收斂定案 2026-12-28＋私人夠用標準】
4. **Guardian 後處理／timeout 驗收（C-06/C-07）**：AST 0 error、task exit、ledger
   只收 ACCEPT/ACCEPT、重複觸發、crash/restart、無 verdict、REJECT、ERROR 不當已審、
   CAS/冪等防重複；process timeout / no-progress / mission deadline 三分與
   `TIMEOUT`/`NO_VERDICT` 記錄。
5. **Post-review closure**：
   - `collect_p0_8_evidence.py --phase post-review --run-id r23-p0-<subject12>`
   - post-review `R23-SELF-CHECK.json` + `R23-CLOSURE-REVIEW-GATE.json` 為 PASS。【superseded by Owner 收斂定案 2026-12-28＋私人夠用標準】
   - `aes r23 validate --require-review` 全綠（exit 0）。【superseded by Owner 收斂定案 2026-12-28＋私人夠用標準】
   - delivery manifest 驗證；三套 plugin-dist/ZIP/installed caches 一致性與負測。
   - 封存：AES additive r23 commit/tag/non-force push main/readback；PA/CKRS 新封存讀回；
     若無新改動則確認既有 local/remote tag/readback。
   - C-09：把 P0 工單原文、最終 RCA、本補充指令、`DEFECT-TREND.tsv`、雙審判定、
     結案報告納入 r23 結案封存 commit/push/readback（不進 r14–r22 歷史；
     manifest 逐檔路徑＋SHA-256，readback 驗遠端本地一致）。
   - 白話結案報告落盤（十項狀態、阻斷根因/修復證據、雙判定+簽章、validate、新 subject、
     封存/推送/讀回指紋、趨勢表、KPI、成本、殘餘 UNVERIFIED 與到期日、bootstrap 入安裝包證據、
     AMBP r23 必列 bootstrap 需求、`TEST_ENV_ONLY`）。
6. **停點**：結案報告落盤即停；不展開 P1/P2、不開新票、不編譯 AMBP r23。

## 並行線（本輪）

- Lane A（fresh-context 唯讀子代理）：L2 四軸對抗預審（Carver，已 spawn）。
- Lane B（唯讀子代理）：C-02/C-04/C-08 趨勢帳、成本、KPI 事實盤點。
- Lane C（唯讀子代理）：C-05/C-06/C-07/C-09 closure formula、guardian 後處理、
  timeout 三分、外部提取/入 repo 對照稽核。
- Main：唯一 writer，整合子代理結果、落盤文件/修復/收據，執行審查與結案。

## 八條增量修訂執行註記（不推翻最終版、不中斷施工）

1. **A-01 成本門法位**：policy hard caps 八值 null → `BUDGET_CAPS_UNCALIBRATED`；此期間無有效
   cap 可超，loop-to-closure 授權為邊界；soft alert 達門檻只落盤成本報告並續跑；待預算校準
   完成後恢復站立規則（超限升級 Owner）；施工者不自填 cap、不自批提高。
2. **A-02 RCA 兜底**：除「連續兩輪未減/加深」外，累計再 4 輪未結案、同根因重開、重大安全
   逃逸、timeout 任一發生 → 立即方法 RCA 落盤後續跑。
3. **A-03 RoundGuard**：結案前查證 review 執行是否消耗 delivery round 並落盤；若消耗，於
   當票以最小 adapter 修正事件映射（不另造 mission id），制度化留 P1。
4. **A-04 驗收負例表**：P0-0～P0-9 逐項負例映射進 TASKS，作為 L1 mutants 清單，逐項先紅
   後綠收據落盤。
5. **A-05 缺陷帳七欄**：`valid_verdict`、`severity`、`first_seen`、`closed_verified`、
   `coverage_executed`、`cost`、`evidence_ref`；coverage 覆蓋率＝executed／分母入 KPI。
6. **A-06 signing ACL**：結案前落盤 signing ACL 讀回＋主帳號不可代簽負測；整鏈保護硬化列 P1。
7. **A-07 KPI 非門檻**：KPI 只做量測，不新增結案門檻；closure 仍依工單＋判定式。【superseded by Owner 收斂定案 2026-12-28＋私人夠用標準】
8. **A-08 timeout／CAS 層級**：timeout 三分先落記帳分類與統計口徑；涉及產品程式修改者逐項
   標明並入趨勢帳，不擴大 P0 範圍。
