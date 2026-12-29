# R1 原始對照核銷初稿 — 卡48 熔斷查核點真接線

- **Ticket**：`AES-CB01-2026-12-29`（Owner 1號看板 卡48／票48）
- **Lane**：`R1-SOURCE-AUDIT`（唯讀原始對照）
- **captured_at_utc**：`2026-12-29T14:22:43.220790Z`
- **宣稱上限**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`public_release=false`；`published=false`
- **完整機器可讀原件**：`construction/AES-CB01-2026-12-29/evidence/lanes/R1-SOURCE-AUDIT.json`

## 1. 九維簡表（9/9 齊）

| 維度 | 現況摘要 | 主要原件錨點 |
|---|---|---|
| `user_status` | Owner 2026-12-29 已授權卡48，明定 threshold `>=3` 取代 `>=2`；基線只有 legacy helper/自測，尚未真接工單。看板與 Muse 本體未檢得。 | `construction/AES-CB01-2026-12-29/OWNER-TICKET-CARD48.md:1-10`；`GOAL.md:3-7,9-17`；`AES/evidence/p2/P1-DISPOSITION-AUDIT.json:5,13-16` |
| `original_intent` | Wave 2 打地鼠四件套：封閉生成、同族熔斷、嚴重度地板、fuzz；同一機制重複不得無限制逐實例 patch。原契約 `>=2`，Owner 卡48 已改同號 `>=3`。 | `source/AUDIT/AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md:60-65,99`；`AES/evidence/r21/AMBP/r21/evidence/sources/25-ARCHITECTURE_CONTRACT.md:119-124`；`P1-P2-CLASSIFICATION.tsv:3` |
| `design_intent` | 做真強制點：harness 修補入口、工單目錄持久雙鍵、結構指紋、fail-closed、trip 事件、副手→總管→施工房→第二席與 half-open 解鎖；沿用 state 不加 daemon。 | `GOAL.md:11-14`；`OWNER-TICKET-CARD48.md:9-10`；`25-ARCHITECTURE_CONTRACT.md:122` |
| `pain_need` | 卡20 ATTEMPT-05..10 連續六輪同 B-05 REJECT，多為詞表/同義詞/homoglyph/leet/變體擴張仍 fail-open；Owner 明定同 blocking id `>=3` 要機制級修補、禁 wordlist expansion。 | `C:/Projects/Agent_Workspace/E12 & SUNF-VNMCE_Workspace/AES_CKRS_LOOP_E12_CRE_KAF_BLUEPRINT_2026-12-25/track2-dual-promotion-amendment-2026-12-29/review/B05-BLOCKING-TRAJECTORY.json:7-21`；`ATTEMPT-05..10`；`RCA-FIX-LOG-ROUND5..10` |
| `tech_selection` | 基線有三套 legacy breaker（controls `FailureFamilyRegistry`、policy_runtime `FamilyBreaker`、runtime_loops methods），均 `FAMILY_LIMIT=2` 且未接現行工單入口；無 canonical structural fingerprint。 | `AES/src/aes/r21/controls.py:1249-1285,1288-1380`；`policy_runtime.py:2151-2195`；`runtime_loops.py:1899-1942` |
| `goal` | 真接線（計數＋擋＋trip 事件）；通過驗收(a)-(g)、卡20回放、前四輪不誤跳、變異必紅、真工單 trip、delta/rollback/封存/第二席；不雙寫卡21、不施工其餘三件。 | `GOAL.md:9-17`；`OWNER-TICKET-CARD48.md:5-10`；`CARD21-B-LEDGER-2026-12-29/CLOSEOUT-REPORT.md:98-107` |
| `requirements` | `>=3`；工單持久雙鍵（blocking_id＋結構指紋）；三個 trip 條件；故障 fail-closed；trip 事件固定欄位＋證據 digest；唯一入口無第二路徑；解鎖與逾時規則；對帳/回放。 | `GOAL.md:7,11-17`；`OWNER-TICKET-CARD48.md:9-10`；`25-ARCHITECTURE_CONTRACT.md:121-124` |
| `functions` | 現有 legacy：observe/request_patch/clear_family/save/load、wave2_review_gate、closed_schema_gate、CLI 自測；缺真正修補前 admission、持久工單狀態、trip event、fail-closed、half-open unlock。 | `controls.py:1313-1529`；`p1_wiring.py:321-391 (HEAD)`；`p2_cli.py:413-430 (HEAD)` |
| `capabilities` | 有 legacy 元件可重用，但真工單能力不在基線：call graph 無 production caller；無持久計數/真拒絕/trip事件/解鎖；MAKER 67 列只是登記載體。 | call graph；`controls.py:1250,1356`；`p2_cli.py:289-290,318-430`；`CARD21.../MAKER-INPUT-QUEUE.tsv:1-68` |

## 2. 呼叫面實測（基線 HEAD `55567798311b5acc7dff3af5e009232a58eb5456`）

| 呼叫者 | AES/src、AES/scripts | 測試 | 判定 |
|---|---|---|---|
| `request_patch(` | 僅 `AES/src/aes/r21/controls.py:1356` 定義；**0 production caller**；`AES/scripts` 0 | 9 處 (`test_closed_schemas.py:284,285,286,292`；`test_failure_family.py:134,135,136,263,264`) | 只有單元測試自測，未真接線 |
| `wave2_review_gate(` | `AES/src/aes/p2/p1_wiring.py:333` 定義；`AES/src/aes/p2/p2_cli.py:414` 於 `_p1_gate` 合成自測；`AES/scripts` 0 | 4 處 (`test_p2_p1_wiring.py:177,181,183,187`) | 非真工單路徑；只在 CLI 自測與測試 |
| `_p1_gate(` | `p2_cli.py:290` 命令分派、`:318` 定義；無 production caller；`AES/scripts` 0 | 0 直接呼叫 | 只是 `aes p2 p1-gate` 自測入口 |

**假完成級判定**：P2 `SCOPE-RECONCILIATION` 稱 AE-P1-02 已 wired，但實際基線 `request_patch` 無 production caller、`wave2_review_gate` 只在 `_p1_gate` 的 temp repo/temp state/硬編碼 `ADV-1` 合成自測出現；`_p1_gate` 無真實工單 findings/action 輸入。故在 Card48 範圍，P2 的「wired」不是真工單接線，屬已證實的 fake-completion-class gap。

**工作樹併發觀察**：審計期間觀察到其他 lane 對工作樹新增/修改 `circuit_breaker.py`、`repair_harness.py`、`scripts/work_order_repair_harness.py`、`p1_wiring.py`、`p2_cli.py`；它們不在 HEAD、未封存/未審查，**不得當原件或完成證據**。詳見 JSON `call_graph.working_tree_observation`。

## 3. 原始對照核銷重點

- **Threshold supersede**：舊 `>=2`（`25-ARCHITECTURE_CONTRACT.md:122`；`controls.py:1250,1324`；`policy_runtime.py:2152-2154,2187`）與 Owner 2026-12-29 `>=3`（`GOAL.md:7,13`；`OWNER-TICKET-CARD48.md:10`）衝突；Owner 直令 supersede，基線仍為 2 → BLOCKING gap。
- **P2 wired 宣稱**：`SCOPE-RECONCILIATION.tsv:3`、`P1-DISPOSITION-AUDIT.json:13-16` 被 call graph 直接反證 → `CONFLICT`；不是真工單路徑。
- **卡20 ATTEMPT-05..10 換詞不換族**：六輪全 `REJECT`、`blocking_count=1`、同一 B-05；round5-10 RCA logs 顯示主要動作是 synonym/Unicode/homoglyph/leet/CJK/root 擴張；Owner supplement `same blocking id >=3` 禁 wordlist expansion，round11 才改為 mechanism-level default-deny→structural whitelist。詳見 JSON R-009..R-015。
- **前四輪真結構修補**：round1 修 7 個 initial blockers；round2 邊界/子句切分；round3 失敗封閉句子驗證器；round4 全 claim whitelist（`RCA-FIX-LOG.json:15-69`、`ROUND2:14-34`、`ROUND3:11-15`、`ROUND4:11-15`、`ATTEMPT-05:46`）。**相對真結構修補成立，但不等於已收斂**（attempt 4/5 仍 B-05）；卡48回放不可誤跳。
- **卡21 PATCH_BASE 4 列現況**：`HCS-S6-012`、`HCS-S6-040`、`HCS-S6-046`、`HCS-S8-012` 均在 `211-ROW-MAP.tsv:90,118,186,210` 為 `PATCH_BASE`；卡21已完成修補/負測/mutation/封存（`CLOSEOUT-REPORT.md:29-33,98-107`），本票只引用、不雙寫、不改卡21 B 帳本（`GOAL.md:17`；`WRITE-SET-DECLARATION.json:2-34,47-56`）。本票若修改 AES，subject 會再變，需 delta 重驗與新 rollback，不沿用舊 subject 封存。
- **相關原件（不是 Muse 報告本體）**：`C:/Projects/Agent_Workspace/E12 & SUNF-VNMCE_Workspace/SWNF_Workspace/GENIE-MAKER-EXPANSION-2026-12-29` 的 baseline/delta 確有九維 9/9、MAKER 查核門、`艦隊副手外部 RCA`（`baseline/NINE-DIM-BASELINE-v1.md:77`；`delta/AMBP-DELTA-v0.1.md:119`）與卡46/48 subject rebind（delta:84-88）；但該案自述另一個 Muse 初步報告 UNLOCATED（`baseline/MUSE-APPENDIX-RECONCILIATION.md:3-4,13`），不能冒充本案 Muse 報告。

## 4. 三個設計問題（建議，非已實作）

1. **唯一強制點**：建議落在 **harness 修補入口**，不是 review gate 單獨承擔。review gate 只產生/記錄結果；真正執行 patch action 的唯一函式必須先同步查 breaker，`allowed=true` 才呼叫 action；例外或逾時、空回傳、狀態損毀一律 fail-closed；其他 caller 不得取得/直接執行 action；以 call-surface 掃描＋mutation test（拿掉 admission 必紅）驗收。誠實邊界：純 library 檢查點不能阻止有 OS 原始寫權的 actor，宿主層 no-bypass 需 sandbox/權限/派工政策配套。
2. **family_fingerprint**：納入 canonical contract/invariant predicate digest、control_point、defect_class、failure_mode/violation_shape、protected_boundary、規範化 contract surface；排除 title/message/summary、例句、blocking_id（另作 >=3 同號計數維度）、instance/round/ticket/work_order、reviewer/時間/severity、caller 自由填的 rule_id 字串、檔名/行號/commit/artifact digest、wordlist/範例。以 append-only alias 將改名解析回同一 canonical family；解析不到 fail-closed 隔離，不可自動開新族。card20 attempts 05-10 的詞變體應歸同一結構族；前四輪真結構改造不應被誤計為同族第 3 次。
3. **trip 後執行者與解鎖**：trip 在 harness admission 同步觸發，拒絕 action、持久寫 trip event（工單、blocking_id、family_fingerprint、計數軌跡、觸發原因、證據包路徑+digest、allowed=false、總管凍結同族/派副手指令；AES 不內嵌 RCA 模板）。後續執行者：副手診+裁 → 總管轉 → 施工房換機制/策略類別 → 第二席驗 → half-open 先過量測探針批；副手裁決回交＋換機制經一輪審查且探針過才解鎖並寫 unlock receipt；探針失敗回 trip；逾時維持擋、總管呈報，不推 Owner；熔斷是強制換策略類別後續跑，不是停等授權，不設輪次上限。

## 5. UNVERIFIED 清單（`UNVERIFIED_NOT_LOCATED`）

- 1號看板 卡48/46/47 卡面
- Muse CKRS 報告：打地鼠復發鑑定
- Muse CKRS 報告：補充版形狀與 MAKER 對帳（另有 GENIE-MAKER expansion baseline/delta 相關原件，但非報告本體）
- Muse CKRS 報告：假完成級幫我選
- Muse CKRS 報告：艦隊副手外部 RCA 機制（related `AMBP-DELTA:119` 存在，但非 Muse 報告本體）

## 6. Blocking / Gaps / 限制

- **BLOCKING**：P2 wired 宣稱與 call graph 衝突（無生產呼叫路徑）；基線 `FAMILY_LIMIT=2` 與 Owner `>=3` 衝突；無唯一 harness 強制點；無工單持久雙鍵狀態；無結構 `family_fingerprint`；無 fail-closed/trip event/unlock/half-open 流程。
- **EVIDENCE GAP**：五項衍生原件 `UNVERIFIED_NOT_LOCATED`，不得引用為原件；相關 GENIE-MAKER 原件只作旁證/不同案。
- **CONSTRAINT**：卡21 PATCH_BASE 4 列與 ledger 已結案，不雙寫；本票若改 AES subject 需 delta/rebind；另三件只登 MAKER 不施工。
- **EVIDENCE RISK**：審計期間工作樹有未封存 WIP；不得當作完成證據。
- **LIMITATION**：程式內強制點不覆蓋 OS 直接寫檔繞過，需另行宿主/sandbox 約束。

## 7. 唯讀聲明

R1 僅寫兩個檔：`construction/AES-CB01-2026-12-29/evidence/lanes/R1-SOURCE-AUDIT.json`、`R1-SOURCE-AUDIT.md`；未改任何原件/程式、未跑 repo 測試或生成器、未寫 bytecode。審計期間其他 lane 的工作樹變更非 R1 所為；基線對照釘在 HEAD `55567798311b5acc7dff3af5e009232a58eb5456`（及初始唯讀讀回）。卡21 PATCH_BASE 4 列保持原樣，本票不雙寫。
