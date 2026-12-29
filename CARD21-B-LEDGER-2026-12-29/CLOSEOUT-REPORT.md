# CLOSEOUT REPORT — 【卡21】AES P0~P2 完整結案入帳收尾

- **卡號／工單**：`CARD21-B-LEDGER-2026-12-29`
- **日期**：2026-12-29
- **結案性質**：驗收／入帳收尾，不是重做普查、不是 MAKER 擴編施工
- **宣稱上限**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`；`public_release=false`；`published=false`
- **結論**：**完整結案成立（限於 `TEST_ENV_ONLY`、same-model bounded 第二席複核之範圍）**。卡21 已把普查 211 列全部承接入帳、修補假完成級基線缺陷、建立三佇列與簽收、完成 watcher 綁定與真排程 tick 證據、清舊登記、建立基線 patch 機械 gate，並完成全量回歸、封存讀回與還原演練。下一階段未啟動，待 Owner 授權。

> 五條件複核由第二席 fresh-context 判定，不由執行房自判；same-model bounded。複核收據：`verification/SECOND-SEAT-REVIEW-RESULT.json`、獨立 211 exact compare：`verification/SECOND-SEAT-211-EXACT-COMPARE.json`、獨立帳本查詢：`verification/SECOND-SEAT-LEDGER-QUERY.json`。

## 1. 白話結論

1. 普查的 211 列沒有被丟掉，也沒有被改成對自己有利：原始 ID 集合、每列 before→after、9 列遷移及規則編號都逐列可核；第二席從原件獨立重跑 exact compare，diff 為零。
2. 原本會造成假完成的 4 列 `PATCH_BASE`（含 2 列條件升級）已修好：public remote 不會被政策核心誤判 AUTO；自簽 guardian receipt 被拒；偽造 provider／capability 收據被拒。負測矩陣 48 列全過，3 個 mutation 都「關掉修補即轉紅、還原即轉綠」。
3. 三佇列已建立現存載體並經消費者讀回簽收：RESIDUAL 61 列、OWNER_TRUE_GATE 7 列、MAKER 輸入 67 列；另有 fleet handoff 3 列與疑義 2 列外計。這是「登記與承接」，不是宣稱 MAKER 施工或殘餘已清空。
4. 舊登記已改正：R-P1-02 依 Orca V5 不做定案、MODEL-CHAIN-DECISION 接受狀態回寫但 active routing 未切、P1 舊快照加 superseded 指標。
5. T11/T12 watcher 以 Windows Task Scheduler 一次性真排程 tick 留痕，未手動 `/Run`；心跳中斷、到期、subject 變更都 fail-closed。因本票修補令 AES subject 改變，原常設授權依規則自動失效且不得沿用，未執行任何推送或 UAC。
6. 全量回歸 `989 passed, 5 skipped, 0 failed`（exit 0）；15 個基線 F 全部轉綠；封存 ZIP 解出指紋一致，rollback snapshot 可還原。

## 2. 凍結、寫入邊界與冪等

| 項目 | 結果 |
|---|---|
| 輸入凍結 | `INPUT-FREEZE.json`／`INPUT-FREEZE-ROWS.tsv` |
| CENSUS TSV SHA-256 | `8d0a9dc63e8d83f773a8b8d9eff10eb7fc9dd6cd412e477d3339bacebdd37d15` |
| CENSUS JSONL SHA-256 | `ecb9cb05ad84f4bbe0831a779d8caf1e7e6544b7e199b1f4b51b3072826c585c` |
| 211 row ID 集合 SHA-256 | `6a980a52b31346381713716d8143e9221918cc2528e3ad59f26a08d6c1bf08cd` |
| 普查原件 | 未改；只加 `research/aes-half-census-2026-12-29/SUPERSEDED-BY-CARD21.json` 指標 |
| 開工 AES subject | `34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1`（1118 檔） |
| 結案 AES subject | `21c079d2ea6a9ddeb6c5e5017e04cff9bce44311fe7dcc8576c618af904ae990`（1130 檔） |
| 回滾快照 | `ROLLBACK-SNAPSHOT.json` + `ROLLBACK-MANIFEST-FULL.json`：原始 31 筆 pre-write 備份＋sealed baseline clone 全樹來源；67/67 AES 變更路徑全部有還原動作，temp-tree 還原模擬重算回開工 subject `34feeb09…`/1118 檔 |
| 寫入集 | 自有目錄、AES 政策 patch／殘餘帳／必要修補、共用 U1 收據 append、普查 superseded 指標；其餘唯讀 |
| 卡30/31 | 開工與結束皆不存在，無虛構指紋、無衝突列；見 `CARD30-31-RECONCILIATION-START-END.json` |
| 冪等 | `IDEMPOTENCY-RULES.json`、`dedup_key` 211 個全唯一；`IDEMPOTENCY-DRILL-RECEIPT.json` 顯示同 key 重跑 `duplicate=true`、不重複建帳 |

## 3. 211 列全量對帳

### 3.1 原始與最終桶數

原始口徑：`76 明示不入帳（NONE_NO_GAP 52 + EXPLICIT_NO_DO 20 + RETIRE 4）＋135 入帳承接（PATCH_BASE 2 + RESIDUAL_LEDGER 59 + OWNER_TRUE_GATE 7 + NEXT_STAGE_MAKER 67）＝211`。

| 桶 | 原始列數 | 最終列數 | 變動 |
|---|---:|---:|---|
| NONE_NO_GAP | 52 | 52 | — |
| EXPLICIT_NO_DO | 20 | 20 | — |
| RETIRE | 4 | 3 | −1（HCS-S2-005 未執行退役→RESIDUAL） |
| PATCH_BASE | 2 | 4 | +2（HCS-S6-046、HCS-S8-012 條件升級） |
| RESIDUAL_LEDGER | 59 | 54 | +1（S1-007）＋1（S2-005）−2（升級）−5（refresh superseded） |
| OWNER_TRUE_GATE | 7 | 7 | — |
| NEXT_STAGE_MAKER | 67 | 66 | −1（S1-007） |
| SUPERSEDED_BY_REFRESH | 0 | 5 | +5（新增明文桶） |
| **合計** | **211** | **211** | **0** |

原始 76 列明示不入帳列全部保留於 `NON-ENTRY-REGISTER.tsv`（76 列），76 個決策參照皆存在；其中 1 列（HCS-S2-005）依 `C21-R-RETIRE-UNEXECUTED` 最終轉 RESIDUAL，故最終非入帳桶為 75 列、入帳承接／帳本桶為 136 列。這是明文規則遷移，不是暗中改桶。

### 3.2 逐列遷移（共 9 列，全部有規則編號）

| stable_id | before → after | 規則 |
|---|---|---|
| HCS-S1-007 | NEXT_STAGE_MAKER → RESIDUAL_LEDGER | `C21-R-TIE-EARLIER-ACCEPTANCE` |
| HCS-S2-001 | RESIDUAL_LEDGER → SUPERSEDED_BY_REFRESH | `C21-R-REFRESH-SUPERSEDED` |
| HCS-S2-002 | RESIDUAL_LEDGER → SUPERSEDED_BY_REFRESH | `C21-R-REFRESH-SUPERSEDED` |
| HCS-S2-005 | RETIRE → RESIDUAL_LEDGER | `C21-R-RETIRE-UNEXECUTED` |
| HCS-S2-006 | RESIDUAL_LEDGER → SUPERSEDED_BY_REFRESH | `C21-R-REFRESH-SUPERSEDED` |
| HCS-S4-001 | RESIDUAL_LEDGER → SUPERSEDED_BY_REFRESH | `C21-R-REFRESH-SUPERSEDED` |
| HCS-S4-002 | RESIDUAL_LEDGER → SUPERSEDED_BY_REFRESH | `C21-R-REFRESH-SUPERSEDED` |
| HCS-S6-046 | RESIDUAL_LEDGER → PATCH_BASE | `C21-R-CONDITIONAL-UPGRADE-GUARDIAN-FORGERY` |
| HCS-S8-012 | RESIDUAL_LEDGER → PATCH_BASE | `C21-R-CONDITIONAL-UPGRADE-R1A1-FORGERY` |

`211-ROW-MAP.tsv/jsonl` 逐列有 before、after、rule_id、owner、carrier、trigger、expiry、post-expiry、reason、refs。第二席從原始 freeze／CENSUS 與 on-disk ledger 獨立重跑：211 ID 集合相等、桶間遷移僅上述 9 列且全有 rule_id、diff=0。對帳式：**211 + 疑義 2（外計）**。

### 3.3 1b 抽核、邊界、refresh、retire、未查列

- 12 列 SPOTCHECK 不一致依預登記規則裁定：真相軸取較嚴（HALF_SET_MASQUERADING > HALF_SET_HONEST > FULL_SET）；處置軸取較早承接（PATCH_BASE > RESIDUAL_LEDGER > NEXT_STAGE_MAKER）；涉及真門／不做／退役邊界不改判。
- 僅 HCS-S1-007 遷 MAKER→RESIDUAL；HCS-S5-004、HCS-S7-031 為邊界不改判，各建一筆疑義殘餘，共 **N=2**，不計入 211（`DOUBT-RESIDUALS.tsv`）。
- 擴大抽核：補列 9、冒充 22、真門邊界列全查，其餘分層；不一致率未超預登記 5% 門檻。詳見 `SPOTCHECK-RESOLUTION.tsv`、`EXPANDED-SPOTCHECK.tsv`、`PREREGISTERED-AUDIT-THRESHOLD.json`。
- 安裝刷新 5 列已逐列核銷為 SUPERSEDED_BY_REFRESH（S2-001/002/006、S4-001/002）；未修列照原處置入帳，未假稱已修（`REFRESH-CROSSCHECK.tsv/json`）。
- RETIRE 4 列：3 列執行核銷（HCS-S7-034/035/050）；1 列 HCS-S2-005 因 stale duplicate CKRS cache 仍在且本票禁止刪 cache，未執行→RESIDUAL＋trigger。`RETIRE-EXECUTION.json` 明載 `cache_deleted=false`。
- 11 列未查項（Orca live、UAC/ACL、VM remote、GitHub readback 等）已在 `NOT-CHECKED-DISPOSITION.tsv` 逐列給去向；無無主項。
- 冒充 22 列已做宣稱降級公告與掃描，`DOWNGRADE-GREP-RECEIPT.json` 22/22 命中；原普查檔案未改。
- FULL_SET 列不借封存全綠當新鮮證據；保留原文或明示宣稱降級。

### 3.4 殘餘帳、fleet 去向、三佇列

- AES 新增 additive hash-chain 殘餘帳 `AES/AMBP/governance/CARD21-RESIDUAL-LEDGER.jsonl`，現 64 events、鏈驗證 `ok=true`；舊簽章 P1 `RESIDUAL-LEDGER.jsonl` 8 行 bytes 未改。R1-A1~A6（HCS-S8-012~017）全數有交叉參照且 open／依規則升級或保持；R-FLEET-02/04 入 AES 帳並註明 fleet 來源／非凍結主體，R-FLEET-03/05/06 排除並各建 `C21-FLEET-03/05/06` 新承接工單，R-FLEET-01 在 RETIRE 明示退役不補送。
- 三佇列載體與消費者讀回：
  - `queues/RESIDUAL-QUEUE.tsv` 61 列（SHA-256 `72f755cbc28492839e4974b65f8ce8ac77b88d4e2e84040d97fd9206ca4e1959`）
  - `queues/OWNER-TRUE-GATE-QUEUE.tsv` 7 列（`dc7b2e63b34f694318b647197336886138c8af335c802de17c24b24ad825ee55`）
  - `queues/MAKER-INPUT-QUEUE.tsv` 67 列（`137e62bc87e60cedb168982b8681e1176bd722589c97676429b12ec669b01036`）
  - 另 `FLEET-HANDOFF-QUEUE.tsv` 3 列、`NON-ENTRY-REGISTER.tsv` 76 列、`DOUBT-RESIDUALS.tsv` 2 列
  - 消費者讀回 `QUEUE-CONSUMER-SIGNIN.json`：全部列數與 SHA 相符、`ok=true`、receipt digest `9378e20e127f14025ee554fae69fdd0eac6b556f714c1fe486a73881e252c4cc`。
- 每列均有責任工單、可判定觸發事件＋日期、具體到期後果；schema validator 擋禁用填充詞「待授權／長期／適時」，`validate_ledgers.py` `ok=true, errors=[]`。
- OWNER_TRUE_GATE 7 列合併於 `OWNER-PETITION-PACK.md/json`（只備不按，`pressed=false`），含判準、證據、不按後果、唯一那一下與到期動作；送達證據見 `verification/OWNER-PETITION-DELIVERY-RECEIPT.json`（HANDOFF／Owner 可見面，acknowledged_by_owner=false）。
- MAKER 67 列為輸入佇列（含 1 列 withdrawn 邊界標記），有 dedup、相依、優先序、觸發、到期、到期後果；本票不施工、不宣稱完成。

## 4. PATCH_BASE 修補、負測、mutation、外審

4 列以 `FAKE_COMPLETION` 分類同票修補，明細見 `PATCH_BASE-REPAIR/PATCH-RECEIPT.json`、`RCA.md`、`policy-patch/POLICY-PATCH-RECEIPT.json`：

| 列 | 根因 | 修補 |
|---|---|---|
| HCS-S6-012 / HCS-S6-040（同根因只修一次） | 政策 facts 缺 visibility/remote_owner/audience，呼叫端自填可令 public remote 被 AUTO | active policy v1.1.0（digest `c0326cbd...`）、schema v1.1、兩入口 fail-closed；權威 facts 需 verified/fresh/conflict-free 且有來源與 receipt；缺／未知／衝突／過期／自填 private＋實查 public→非 AUTO；force→FORBID，tag/merge/release→ESCALATE；只有 branch+PRIVATE/OWNER/OWNER_ONLY 全綠才 AUTO。歷史 r21 bytes 未改。 |
| HCS-S6-046（條件升級） | `make_guardian_review()` 可自簽 hash-only receipt，兩消費者接受偽造 PASS | mint helper 改不可用 draft；驗證要求 pinned external anchor、Ed25519 簽章、issuer/key id、reviewer≠author、subject/version/review digest、freshness、有效期；缺 anchor fail-closed；trusted system time 不接受 caller backdate/NaN；`governance.policy_amendment` 共用驗證。 |
| HCS-S8-012（R1-A1 條件升級） | TUNED provider pin/capability inputs 未綁 evidence，偽造 receipt 被接受 | `_bind_tuned_evidence` 綁 PROVIDER-PIN、MODEL-ENTRY SHA、HARNESS-READONLY、DIRECT-REVIEW-HARNESS、source_ref/source_sha；build 與 validate 都跑；偽造 provider/model/harness/capability 全拒。 |

- 負測矩陣：`PATCH_BASE-REPAIR/NEGATIVE-MATRIX-RECEIPT.json` 共 48 列、`all_cells_ok=true`；`row_counts_by_entry` 為 policy_engine 27、release_gate 21（grid rows 42、special rows 6、forgery cases 2），覆蓋 branch/tag/force/merge/release × public/private/unknown/缺值及自填 private＋實查 public、無 provider、未驗/過期/衝突、偽造 receipt 等案例。
- Mutation：`PATCH-BASE-MUTATION-RECEIPT.json` `ok=true`；3/3 cases 停用修補→對應測試 exit 1（轉紅），還原後 exit 0（轉綠），restored SHA 與原 SHA 相同。
- 第二席 forgery 嘗試：`verification/SECOND-SEAT-FORGERY-ATTEMPT.md`（Euclid，fresh context，same-model bounded）；未共用 builder 攻擊腳本。所有 forged guardian 與 TUNED 生產預設變體被拒、正控制綠；發現的 caller-time 與 source 綁定 caveat 已修，非預設／same-subject replay 限制明列於第 8 節。
- 第二席 Round1 整票複核曾指出四項 blocking（delta receipt 頂層欄位/gate ALLOW 未落、rollback 未覆蓋全部 67 變更、CURRENT-STATUS standing 狀態與失效事實矛盾、review 收據/任務未收尾）；已逐項修補：`DELTA-REVALIDATION-RECEIPT.json` 加齊 top-level `subject_digest/blocking=0/negative_matrix_ok/mutation_red`，`verification/BASELINE-PATCH-GATE-RECEIPT.json` 為實際 `ALLOW`（67 paths）、full rollback manifest 67/67 並重算回開工 subject、`CURRENT-STATUS` 改記 `T11_T12_INVALIDATED_BY_SUBJECT_CHANGE_NOT_REUSABLE`。Round1 findings 保存於 `verification/SECOND-SEAT-REVIEW-ROUND1-FINDINGS.json`；最終 fresh-context Round2 收據 `verification/SECOND-SEAT-REVIEW-RESULT.json`。

## 5. 全量回歸與安裝面

- 首輪全量：`980 passed, 9 failed, 5 skipped`（`verification/PYTEST-FULL-ROUND1.log`）；逐項 RCA 修補後第二輪 `989 passed, 5 skipped, 0 failed`（`ROUND2`）；因第二席 Round1 要求補強 baseline gate allowlist 並重建交付，最終在最終 subject 上第三輪全量：**`989 passed, 5 skipped, 0 failed`，exit 0**（`verification/PYTEST-FULL-ROUND3.log`、`FULL-PYTEST-SUMMARY.json`）。
- 15 個基線 F：`verification/15F-BASELINE-MAP.tsv` 全數 `PASS_FINAL_FULL_RUN_ROUND3`；5 個 skipped 原屬環境/平台條件，非本票宣稱綠。
- 新交付 ZIP：`AES/release/aes-1.1.2-p2-20261229-c21-plugin.zip`，ZIP SHA `cd2530ea5cf30fa5fc407648d63eccc40846b706b409f665eda2f628293fb3ac`；解出 plugin tree SHA `2a81e6d6c58611ac4d8a5f2a3b39c2e68827dee5049abec16335cab72e96ccad`（907 files）。
- 安裝面 fresh-process smoke：`INSTALL-SURFACE-SMOKE.json` 通過（version exit 0、doctor exit 0、self-claimed private push facts 在無權威 provider 時 `ESCALATE` exit 3，不是 AUTO）。
- 三站指紋：PC workspace 為 `p2-20261229-c21`；seat2 mount 仍 `p2-20261229`（honest drift，未宣稱 parity）；VM `UNREACHABLE_UNVERIFIED`。active Codex cache 唯讀指紋為 `p2-20261229`、901 files、tree `99b32550...`，與 c21 不同，已如實列出，未越界刷新 global cache。
- delta 重驗：`DELTA-REVALIDATION-RECEIPT.json`；沒有把封存舊綠冒充新鮮全量綠。

## 6. Watcher／T11、T12

- 機制：Windows Task Scheduler 一次性任務 `AES-Card21-T11T12-Watch-20261229`，watcher ID `C21-T11T12-WATCH-20261229`；XML、query、enabled 讀回均在 `watcher/`。
- 首次真實排程 tick：scheduled `2026-12-29T10:54:40Z`，actual observed `2026-12-29T10:54:42Z`，`LastTaskResult=0`，未手動 `/Run`；心跳鏈 `HEARTBEATS.jsonl` 1 行、hash-chain `ok=true`。該 tick 觀測時 subject 已變，狀態為 `AUTHORIZATION_INVALIDATED_SUBJECT_CHANGED`，證明舊授權不沿用且 fail-closed。
- 中斷 fail-closed：停用 task 後讀回 Disabled，注入 stale heartbeat 得 `AUTHORIZATION_INACTIVE_HEARTBEAT_FAIL_CLOSED`；恢復後 Enabled。
- 到期注入：`2027-01-05T00:00:01Z` → `AUTHORIZATION_INVALIDATED_EXPIRED`，`auto_invalidate=true`、`push_executed=false`、`uac_attempted=false`，產生送達報告。
- 共用 watcher registry：`AES/AMBP/governance/WATCHER-REGISTRY.json` 單筆；卡30 watcher 不存在，去重對帳一筆。公開 release 永遠升級 Owner；本票未推公開 repo、未實際推送、未實際提權。

## 7. 清舊登記與基線 patch 機械 gate

- R-P1-02：`AES/evidence/p2/CARD21-ORCA-R-P1-02-DISPOSITION.json` 登記 Owner 依 Orca V5 不做；非殘餘。
- MODEL-CHAIN-DECISION：`AES/evidence/p2/MODEL-CHAIN-DECISION.json` 回寫 `owner_acceptance=ACCEPTED`、`active_routing_changed=false`；active routing 變更仍為真門，未切換（`MODEL-CHAIN-WRITEBACK-RECEIPT.json`）。
- P1 證據包舊快照：新增 `AES/evidence/p1-pev3/CARD21-P1-SUPERSEDED-BY-P2.json` superseded 指標指向 P2／卡21 現行真相，舊 bytes 未改。
- 基線 patch 規則：`AES/src/aes/r23/baseline_patch_gate.py` 與 CLI `aes r23 baseline-patch-gate`；只允許 `FAKE_COMPLETION` 分類，其他分類（含 capability expansion）DENY；需 frozen baseline triple、actual subject、Owner auth SHA、delta receipt（ok、blocking=0、negative_matrix_ok、mutation_red）且不得碰受保護歷史。實際 gate plan `BASELINE-PATCH-GATE-PLAN.json`（67 changed paths）與 `verification/BASELINE-PATCH-GATE-RECEIPT.json` 為 **ALLOW**；負測見 `AES/tests/test_c21_baseline_patch_gate.py`；規則文件 `AES/AMBP/governance/BASELINE-PATCH-RULE.md`；與卡30 policy_runtime 邊界明文對帳（卡30目錄不存在，無合併寫入）。

## 8. 殘餘、限制與誠實揭露

- T11/T12 原常設授權因本票修補使 subject 自 `34feeb09...` 變為 `21c079d2...`，依規則自動失效、不得沿用；本票未重新啟用或按 Owner 真門。
- 第二席 forgery probe 揭露並保留的非阻塞限制：same-subject 已簽 guardian receipt 可重放（非 single-use，需未來 stateful nonce／ledger）；`validate_tuned_package(require_independent_review=False)` 非預設路徑仍未綁 task_need/policy_caps/health_caps，且無生產 caller 使用該非預設值；生產預設 `True` 全拒偽造。
- live workspace 尚無 pinned guardian verifier anchor（故意 fail-closed）；因此正控制只在 in-memory 測試錨下綠，真實生產需要 Owner/外部簽章者 provision anchor，非本票自行代簽。
- 安裝漂移：active Codex cache 與 seat2 mount 仍 P2，不是 c21；未越界刷新，未宣稱三站一致。VM 不可達、未驗；Orca live／UAC／ACL／GitHub readback 未查列已在 `NOT-CHECKED-DISPOSITION.tsv` 登記。
- HCS-S2-005 stale duplicate CKRS cache 仍在；因禁止刪 cache，保留為 RESIDUAL＋trigger，未假稱退役。卡30/31 目錄皆不存在，無期間衝突。
- Owner 呈請包 `pressed=false`，7 個真門待 Owner；MAKER 67 列只建輸入佇列不施工；四轉換點、Wave5、active routing、public release、SUNF、ACC-2/Gen2、卡17、Orca V5、刪 cache、代簽 owner_acceptance、花真錢、approve 下放全部未做。

## 9. 五條件判定

| 條件 | 判定 | 依據 |
|---|---|---|
| 不假完成 | met | 4 列假完成級真修補、負測 48 列、mutation 3/3、第二席 forgery 拒絕；未以「已登記」代替修補 |
| 功能實測綠 | met | 全量 989 passed / 0 failed / 5 skipped exit 0；15F 全綠；install smoke 與新 ZIP tree 指紋一致 |
| 可追溯可回滾 | met | 31 筆 pre-write snapshot、rollback digest 檢查、ZIP 讀回、共用帳 append 保留前綴冪等、Superseded pointer |
| 殘餘誠實列清 | met | 54 RESIDUAL 桶＋64 event hash-chain 殘餘帳；61 列佇列；疑義 2 外計；MAKER 67、OWNER_GATE 7 各有載體與簽收；fleet 逐筆去向 |
| 宣稱不超標 | met | `TEST_ENV_ONLY`、`host_authenticity_verified=false`、`public_release=false`、`formal_qualification=false`；未宣稱 parity、production、public 或 Owner 已按 |

## 10. 封存讀回、還原與共用收據

- 封存讀回：新 ZIP 解壓並重算 plugin tree `2a81e6d6...` 一致；fresh process smoke 見上。
- 還原演練：`restore_rollback.py --simulate` 以 full manifest（67/67 AES changed paths＋6 outside actions）在 temp tree 還原並重算回開工 subject `34feeb09…`/1118；原始 31 筆 pre-write 備份 digest 亦全符；未破壞現行版本。最終收據 `verification/SEAL-READBACK-AND-RESTORE-RECEIPT.json`、`verification/RESTORE-ROLLBACK-DRYRUN.json`。
- 共用收據：`AES/evidence/p2/U1-FETCH-RECEIPTS.jsonl` 原有第 0 行前綴 bytes 不動；seq=1（第 2 行）為中間 subject 歷史收據，最新 seq=2（第 3 行）為最終 subject 變更摘要，summary 以 `【卡21】` 開頭、帶冪等 key、subject 變更／closure／帳本／佇列／watcher／patch 指針；重跑同 key 回 `duplicate=true`。最新位置與 line_hash 見 `CARD21-B-LEDGER-2026-12-29/SHARED-RECEIPT-APPEND-RECEIPT.json`。
- 普查原件 inputs 未改，`research/aes-half-census-2026-12-29/SUPERSEDED-BY-CARD21.json` 只加 superseded 指標。

## 11. 這次放掉的東西最壞會怎樣

這次放掉的是「對 live 外部主機／Owner 真門的實際驗證與常設授權啟用」：最壞情況是外部站（VM、GitHub remote、UAC/ACL）之後被誤認為已驗或授權仍有效而繞過真門；但本票已用 fail-closed、subject 綁定失效、watcher 到期／中斷、Owner 呈請與宣稱上限把這個風險擋在 TEST_ENV_ONLY，現階段不會自動推送、提權或宣稱 production/public 完成。
