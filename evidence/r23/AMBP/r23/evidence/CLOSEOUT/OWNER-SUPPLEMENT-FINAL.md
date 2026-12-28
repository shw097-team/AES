# Owner 補充指令最終版與八條增量修訂（併同 2026-12-28 收斂定案）

> 本檔為 AES-P0-RCA-2026-12-27-01 續行時 Owner 下達之最終合併指令紀錄，
> 與原票、RCA、DEFECT-TREND、雙審判定與結案報告一併入 repo 封存。
> 宣稱上限維持 `TEST_ENV_ONLY`；`host_authenticity_verified=false`。

## 一、最終版：收斂紀律——預審梯級、缺陷帳、方法 RCA、外部提取

1. **預審梯級（每次證據凍結前）**：L0 靜態（schema/registry/secret/歷史 hash/
   PowerShell parse）→ L1 行為（目標測試、負向 mutants 先紅後綠、真入口、安裝 smoke；
   行為證明跑真實路徑）→ L2 fresh-context 唯讀對抗預審（照 R2 四軸：行為證明、
   負向變異、寫入即受保護、身分鏈；輸出 finding_id/AC/repro/severity/root_family）
   → L3 受保護凍結＋全量＋守門員雙審。預審抓到先修、修完才凍結；預審無簽收權、
   不取代外審、不宣稱通過、不改 reviewer prompt/模型/判定條件。
2. **缺陷趨勢帳**：`construction/.../DEFECT-TREND.tsv` 回填 R2–R6、每輪更新、
   隨證據包凍結；欄位含 round/attempt/subject/退件項數/最高層級/AC/root_family/
   reopened/coverage/ precheck_detected/external_escape/wall/token/邊際收益/
   measurement_status；原始 finding 不得刪改降級。
3. **收斂 RCA**：連續兩輪退件未減或最高層級加深，強制方法 RCA，查施工方法為何反覆
   產出存在性代理、修預審清單與施工紀律，落盤後續跑；不設總輪數上限、不停等授權。
4. **成本門與預算法位**：自指令起再 3 輪未結案或審查 token 累計再達 3,000 萬，
   先到者先落盤成本報告（累計牆鐘/token/趨勢）並繼續跑；policy hard caps 八值 null
   標 `BUDGET_CAPS_UNCALIBRATED`；校準列 P1；僅意圖矛盾、不可逆、對外發布花費、
   只有 Owner 能按的權限門升級 Owner。
5. **Closure 單一判定式**：`structural_ok ∧ 全 AC ∧ valid R1 ∧ valid R2 ∧ 同 subject
   ∧ 獨立 principal/key ∧ policy/oracle 有效 ∧ 無未解阻斷`；REVIEW_ATTEMPTED 不得
   供 closure 消費；subject 與 verdict/delivery manifest 分離防循環 hash。
   （2026-12-28 Owner 收斂定案之後，私人自用結案判定依該定案調整，見第三節。）
6. **守門員後處理修復**：PowerShell parser 定位 AST 最小修復；驗 task exit、ledger、
   重複觸發、crash/restart、無 verdict、R1/R2 REJECT；ERROR 不得當已審；
   CAS/冪等防同 subject 重複提交。
7. **Timeout 三分**：process timeout / no-progress / mission deadline 分開；
   逾時記 TIMEOUT/NO_VERDICT 非產品缺陷，保留 partial log 與已耗資源，重啟不重置 budget。
8. **KPI 入結案報告**：安全逃逸、AC 覆蓋、同根因重開、預審攔截率、外審逃逸、
   成本/accepted outcome。
9. **藍圖與執行依據入 repo**：結案封存時 P0 工單原文、最終 RCA 報告、本補充指令、
   缺陷趨勢帳、雙審查判定、結案報告隨 r23 證據一併 commit/push/readback；
   manifest 逐檔列路徑＋指紋；readback 驗遠端本地一致。

## 二、八條增量修訂

1. **成本門法位補述**：hard caps 八值 null 期間無有效 cap 可超，loop-to-closure
   授權為邊界；soft alert 達門檻落盤成本報告並續跑；校準後超限才升級 Owner；
   施工者不自填、不自批。
2. **RCA 觸發兜底**：連續兩輪未減或加深、或累計再 4 輪未結案、或同根因重開／
   重大安全逃逸／timeout 任一發生，立即方法 RCA 落盤後續跑。
3. **RoundGuard 當票查證**：結案前查證 review 是否消耗 delivery round，證據落盤；
   若消耗，以最小 adapter 修正事件映射（不另造 mission id），制度化留 P1。
4. **驗收負例表入任務**：P0-0～P0-9 逐項負例映射 TASKS 並作為 L1 mutants 清單，
   逐項先紅後綠證據落盤。
5. **缺陷帳補七欄**：valid_verdict、severity、first_seen、closed_verified、
   coverage_executed、cost、evidence_ref；coverage 以 executed／分母入 KPI。
6. **signing ACL 結案前證據**：signing ACL 讀回＋「主帳號不可代簽」負測收據；
   整鏈保護硬化仍列 P1；宣稱上限 TEST_ENV_ONLY。
7. **KPI 非門檻明文**：KPI 為結案報告量測指標，不新增結案門檻；結案條件以工單與
   closure 判定式為準（再依 2026-12-28 收斂定案）。
8. **timeout／CAS 層級註明**：timeout 三分先落記帳分類與統計口徑；涉及產品程式
   修改者逐項標明並入趨勢帳，不擴大 P0 範圍。

## 三、2026-12-28 Owner 收斂定案（覆寫雙 ACCEPT 硬門）

> AES 私人自用，夠用即收斂，雙 ACCEPT 不再是結案硬門。

- 做：跑完當前一程——run2 全量、證據凍結、L2 預審 7C 一次、外審一輪（R1/R2 當證據）、
  validate、AES/PA/CKRS 封存推送讀回、白話結案報告（含缺陷趨勢表、KPI、殘餘
  UNVERIFIED 清單）。
- 判定：外審或預審再挖到假完成級漏洞（偽造 ACCEPT、fail-open、身分偽造、
  帳本可改寫）才修復續跑；證明嚴密度類退件列殘餘 UNVERIFIED 直接收斂，
  不再開新一輪全量重跑。宣稱上限維持 `TEST_ENV_ONLY`。
- 不做：不追雙 ACCEPT、不因小項重凍結重跑、不擴大範圍。
- 完成後即停，下一階段待 Owner 授權。

原文另見 `OWNER-CONVERGENCE-DECISION-2026-12-28.md`。
