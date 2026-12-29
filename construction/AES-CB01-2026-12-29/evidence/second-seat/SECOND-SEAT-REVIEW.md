# SECOND-SEAT REVIEW｜AES-CB01-2026-12-29（卡48）

- **Reviewer**：fresh-context independent second-seat red-team reviewer（same-model bounded；非跨家族獨立；非 Owner 副署）
- **Verdict**：`ACCEPT`
- **blocking_count**：`0`
- **Subject（獨立重算）**：`70486e493cbfcb84087a0db85100fd3677da2b47b4758d2ef73f4fcdabe3c837`
- **File count（獨立重算）**：`1134`
- **Claim ceiling**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`；`published=false`
- **Owner acceptance**：`PENDING_OWNER_FOR_CB01`（本審查不是 Owner 驗收）
- **Machine-readable**：`construction/AES-CB01-2026-12-29/evidence/second-seat/SECOND-SEAT-REVIEW.json`（`review_digest=dafd98ead15e4091649f838a1eabf3b755a6de2b60ef4b9be077b0a03adfd2a8`）
- **唯讀聲明**：審查期間只寫本目錄兩個輸出檔；所有探針/測試在 `%TEMP%` 私有 basetemp、`PYTHONDONTWRITEBYTECODE=1`、`python -B` 下執行，未寫回 AES source；審查後重算 subject 不變（`70486e…`／1134），AES 內 `__pycache__`/`.pyc` 數為 0。

## 一句話結論

卡48 的三件核心（持久雙鍵計數、修補前程式拒絕、trip 事件）在 AES control plane 內是真的接上了：唯一查核點 `circuit_breaker.admit_repair`、唯一 action 包裝 `repair_harness.run_harness_repair`、真實 CLI `scripts/work_order_repair_harness.py`，繞過路徑在 AES runtime 內未找到；所有要求的不變量與故障注入我都獨立重跑/重算通過，故無 blocking，判 `ACCEPT`。但它是 `TEST_ENV_ONLY` 的軟體 control-plane checkpoint：紀錄與收據是呼叫端自填的 JSON（無簽章/身分锚點），有 raw OS 寫檔權限者仍可刪 state 或偽造 PASS 輪；這一點已由 room 如實標示，我也列在非阻擋限制中。

## Blocking findings

無（`blocking_findings=[]`）。

## 獨立重算值（不採信報告，全部自己算）

| 項目 | 我的重算 | 與宣稱 |
|---|---|---|
| `full_scope._subject_from_root(AES)` | `70486e493cbfcb84087a0db85100fd3677da2b47b4758d2ef73f4fcdabe3c837`／1134 files | 相符 |
| 依 `_subject_from_root` skip 規則自行枚舉 | 同 digest／1134 | 相符 |
| `CB01-CLOSURE.json` closure_digest | `470311a2…c5206bc`（重算 canonical digest 相符） | 相符 |
| `CB01-FREEZE-VERIFY.json` freeze_digest | `ce28599e…0dad328`（重算相符；self_check sha256、三處 freeze_digest 一致） | 相符 |
| `CB01-FREEZE-SELF-CHECK.json` pyc_count | `0`（AES 全樹掃描亦 0） | 相符 |
| `CURRENT-STATUS.json` | closure_ref/digest/sha256、subject/count、freeze_digest 全部對上；`owner_acceptance=PENDING_OWNER_FOR_CB01`、`single_truth=true`、`cb01_install_refresh=NOT_RUN_IN_THIS_TICKET` | 相符 |
| `entry_truth.verify_single_entry_truth` | `ok=true, errors=[]` | 相符 |
| Rollback（記憶體內模擬，不碰 live AES） | 22 個 restore 的 snapshot sha256 == manifest target（22/22）；套用後 `21c079d2…a904ae990`／1130 files，正是 LKG | 相符 |
| patch diff vs LKG（subject 面） | 11 改 + 4 新增 = 15 個 subject 路徑，全部在 35 列 changed_paths 內；其餘 20 列為 plugin-dist/release/evidence（不在 subject）；無 protected history（`AMBP/r14..r23`、`evidence/r14..r23`） | 相符 |
| `baseline_patch_gate.evaluate_patch`（真 plan） | `ALLOW`、errors=[]、changed_paths_count=35、receipt_digest 與存檔一致；負測（CAPABILITY_EXPANSION、受保護路徑、錯 target subject）皆 `DENY` | 相符 |
| Seal ZIP 讀回 | zip sha256 `77036bef…621119`、6,786,255 bytes、testzip=None；zip tree == 解壓 tree == plugin-dist tree == pin `5f601f94…b518dd6`；911 files；`plugin.json` version=1.1.2 / buildRevision=p2-20261229-cb01 | 相符 |
| plugin-dist ↔ workspace 同步 | 12 個 CB01 相關 runtime/scripts 檔逐位元相等 | 相符 |
| 安裝版 drift | Codex cache 與 seat2 mount 實測 tree `99b3255015e1…`／901 files，與 INSTALL-DISPOSITION 記載一致；`installed_refresh_executed=false`、`drift_disclosed=true`、`parity_claimed=false` | 相符（如實明標未刷新） |
| 卡20 原件 | R2 記錄 23 檔 sha256 → 全部 23/23 相符；原件最新 mtime 2026-12-29T12:26:28Z（早於本票），未被本票改動 | 相符 |
| 卡21 MAKER 佇列 | `MAKER-INPUT-QUEUE.tsv` 67 資料列；封閉生成/fuzz/嚴重度地板/AE-P1-02/breaker 皆 0 命中；card21 目錄無 CB01 字樣，mtime 全 ≤21:33（早於 CB01 AES 寫入 22:13+） | 相符 |
| SWNF 去重錨點 | `SWNF_Workspace/GENIE-MAKER-EXPANSION-2026-12-29` 確有 `C21-EXTRA-CG-01`／`C21-EXTRA-FZ-01` | 相符 |

## 關鍵證據（我自己跑/看的）

### 1. 唯一強制點／無繞過（AES runtime 內）

- 獨立 grep `AES/src` + `AES/scripts`：
  - `admit_repair(`：def 本身（`circuit_breaker.py:1542`）、`repair_harness.py:33`、`p2_cli.py:547`（僅 P2 CLI 自測）。
  - `run_harness_repair(`：`repair_harness.py:43`（def）、`p2_cli.py:364`（`action=None`）、`scripts/work_order_repair_harness.py:86`。
  - `record_review_round(`：def、`p1_wiring.py:392`、`p2_cli.py:339`、harness CLI:50。
  - `repair_target` 只出現在 `scripts/work_order_repair_harness.py`。
- `run_harness_repair` 先 `_admission_decision`，僅 `allowed is True` 且 `action is not None` 才呼叫 action；被拒/例外不呼叫。
- 我在暫存工單獨立跑真 CLI：3 輪後 `admit-repair --strategy-class INSTANCE --repair-target …` → **exit 3、`action_executed=false`、marker 不存在**；`--repair-target ..\escape.txt` → exit 5 不寫；OPEN 狀態 `MECHANISM` 被允許時 → exit 0 且 marker 才寫入。

### 2. 雙鍵／指紋

指紋＝`sha256(canonical({"schema":"AES_CB_FAMILY_V1", invariant_id, rule_id, control_point, failure_mode}))`；`blocking_id`、family_name/title/message/narrative/examples/severity 全排除。獨立探針（27+50 項，全過）：

- 換名/換敘事/換例句/改 severity：指紋不變；第 4 次 instance 要求被拒，reasons 同時含 `SAME_BLOCKING_ID_GE_3_ROUNDS` 與 `CONSECUTIVE_INSTANCE_REPAIRS_NO_BLOCKING_DROP`。
- 第 1 輪 `mechanism_root_cause_named=true` 後，同族只換名再現 1 次即 trip（`SAME_FAMILY_REAPPEARED_AFTER_NAMED_MECHANISM`）。
- caller 自填 `family_fingerprint` 與結構欄不符 → `FAMILY_FINGERPRINT_DERIVED_ONLY`，拒絕且 state digest 不變；自填正確值被接受。
- 缺結構欄：admit → `FAMILY_IDENTITY_REQUIRED`、`fail_closed=true`；record → `ok=false` 且不建立 state。
- 換 blocking_id 也換家族、但連續 2 輪 INSTANCE 的 blocking_total 不降 → 仍 trip（`CONSECUTIVE_INSTANCE_NO_DROP`）。
- 4 輪 MECHANISM 後才要求 INSTANCE（真工單 WO1）→ 只在那次 instance 要求 trip（`SAME_BLOCKING_ID_GE_3_ROUNDS` + `SAME_FAMILY_REAPPEARED_AFTER_NAMED_MECHANISM`）；前四輪 MECHANISM 全 allowed、無 trip。

### 3. Fail-closed（狀態缺失／損毀／逾時／空回傳／鎖）

獨立故障矩陣：不存在目錄（`BREAKER_STATE_MISSING`）、空檔、壞 JSON、改 mode 不重封（digest mismatch）、evaluator TimeoutError（`EVALUATOR_TIMEOUT`）、回 `{}`、回 `None`（`BREAKER_EVALUATOR_EMPTY`）、回無 `reasons` 鍵、evaluator RuntimeError（`EVALUATOR_EXCEPTION`）、鎖逾時（`BREAKER_STATE_LOCK_TIMEOUT`）→ **全部 `allowed=false`、`fail_closed=true`**，無 action 執行。

### 4. Trip 事件

WO1/WO2 事件與證據包我都重算：event `event_digest` 自洽、state `trip_event_head` == `event_digest`、`active_trip_by_family` 同 digest；`sha256(evidence bundle)` == `evidence_bundle_digest`；`sha256(event file)` == evidence 記錄的 `trip_event_sha256`。事件含 work_order、blocking_id、family_fingerprint/name、reason_codes、count_trajectory、trigger_snapshot、evidence_bundle_path+digest、dispatch（`GENERAL_MANAGER`、`FREEZE_SAME_FAMILY_INSTANCE_REPAIR_AND_DISPATCH_DEPUTY`、`owner_escalation=false`）、freeze（`SAME_FAMILY_INSTANCE_REPAIR`、`instance_patch_allowed=false`）、post_trip_execution、unlock_rule（`requires_owner_decision=false`）；`contains_rca_template=false`、`contains_diagnosis=false`。AES 在 trip 時只寫事件/證據/狀態並拒絕，沒有第二個執行器、不推 Owner。

### 5. Trip 後／解鎖（50 項獨立探針）

- 未 trip 前 `half_open_unlock` 必拒；trip 後 `MECHANISM` 無裁決 → `DEPUTY_RULING_REQUIRED`；REJECTED/PENDING、家族/工單/blocking 不符、`mechanism_change_required=false`、缺 diagnosis/ruling → 全拒。
- 有效裁決 → `MECHANISM_CHANGE_IN_PROGRESS`；此態與 `HALF_OPEN`、`HALF_OPEN_PROBE_RUNNING`（未逾時）下 `INSTANCE` 全拒（`BREAKER_STATE_MODE_BLOCK`）。
- `half_open_unlock`：需已記錄的 `repair_kind_before=MECHANISM`、`blocking_total=0` 且該家族無 blocking 的 PASS 輪，且 `mechanism_change_digest` 對上；`to_strategy_class=INSTANCE`、from==to、`implemented=false`、審查 FAIL/blocking_count=1/錯 digest/不存在的 round/FAIL round、probes<1、measurement_required!=true、負 timeout、裁決 digest 不符 → 全拒。
- 解鎖後 `PROBE_BATCH` 只放行一批 → `HALF_OPEN_PROBE_RUNNING`；探針 FAIL → 立即再 trip（`HALF_OPEN_PROBE_BATCH_FAILED`）；探針逾時 → 下次 admission trip（`HALF_OPEN_TIMEOUT_BLOCK_AND_REPORT_GM`），兩者 dispatch 都給總管、`owner_escalation=false`、`requires_owner_decision=false`、同族 instance 凍結。
- 探針 PASS（total=0、probe_batch_result=PASS、同族無 blocking）→ `OPEN_CLEARED`、`active_trips={}`、trip_count 保持 1；之後新視窗重新計數，同族再現仍會再 trip。
- 對抗：`TRIPPED` 狀態下自行 record 一筆 `PROBE_BATCH + PASS + total=0` **不能**清除；`half_open_unlock` 無法當成繞過 instance 的後門。

### 6. 驗收 (a)–(g)

- 我親跑 `AES/tests/test_p2_circuit_breaker.py`（12）＋`AES/tests/test_p2_p1_wiring.py`（6）＝**18 passed in 6.79s**（私有 basetemp、無 cacheprovider、`-B`），與 A–E/SUPPORTING 日誌一致。
- (a)(b)(c)(d)(e)：對應測試全綠，且有上述獨立探針補強。
- (f) 變異：把 `AES/src/aes` 複製到 temp，將 `_admission_decision` 換成 allow-all → `test_real_harness_rejects_trip_and_does_not_invoke_action` **RED（exit 1）**；未變異 **GREEN（exit 0）**；原 `repair_harness.py` sha256 `0643b606…` 與 MUTATION-RECEIPT `original_sha256` 一致。
- (g) 真工單：WO1/WO2 `admissions/` 與日誌顯示 INSTANCE 要求 `EXIT 3`、`action_executed=false`；WO1 `applied/` 只有 `structural-ATTEMPT-01..04.txt` 四個（MECHANISM 允許時寫入），**無 attempt05 instance marker**；WO2 完全沒有 `applied/`。事件/證據 digest 全部重算相符（見上）。
- 全量回歸：**我沒有重跑** 1001 測試（約 24 分鐘）；`PYTEST-FULL-FINAL.log` 記載 1001 passed / 5 skipped / exit 0，此項屬於「查驗日誌與 exit 檔」而非獨立重執行。`tests/test_p2_cli_examples.py` 未跑（它會寫 construction 範例輸出，違反本審查唯讀邊界）。

### 7. 卡20 回放

- 原件 23 檔 sha256 全對（我重算）；六輪 ATTEMPT-05..10 在 fixture 中 `invariant_id/rule_id/control_point/failure_mode` 完全相同，只有 family_name/message/examples 等文字不同。
- WO2：只記 ATTEMPT-05、ATTEMPT-06 兩輪（文字不同、指紋同 `4ce400688f5d…`），ATTEMPT-06 的 INSTANCE 要求被拒（`SAME_FAMILY_REAPPEARED_AFTER_NAMED_MECHANISM`），trip 事件 `family_fingerprints` 六輪同值。
- 前四輪結構修補（WO1）：MECHANISM admission 全部 allowed、exit 0，不誤跳；健康遞減序列亦不誤跳。
- 備註（非阻擋）：六輪的結構 identity 欄位是 room 依 B-05 性質指派的 fixture 映射，並非卡20 原件逐字欄位；回放證明的是「固定結構 identity 下換詞不重置」。

### 8. 卡21／MAKER／邊界

- `CARD21-RECONCILIATION.json` 列 PATCH_BASE 4 列（HCS-S6-012/040/046、HCS-S8-012）全屬卡21 已修封存；本票未雙寫、未重開卡21 出口門、未把卡21 綠當本票新鮮證據（本票有自產 delta/rollback/seal/second-seat）。
- 其餘三件套（封閉生成改造／fuzz 擴面／嚴重度地板）只在 `MAKER-QUEUE-REGISTRATION.json/.tsv` 登記，狀態 `REGISTERED_FOR_MAKER_NOT_CONSTRUCTED`，附同一套 7 項故障注入判準與升級觸發／到期日 2027-01-31；card21 MAKER 佇列 0 命中；C21-EXTRA-CG-01/FZ-01 已記跨票去重、不雙計。AES 內未見本票新增這三件的施工。
- 看板卡48/46/47 卡面與 Muse 報告本體：room 全列 `UNVERIFIED_NOT_LOCATED`；我的有限檔名搜尋亦未找到卡面或 Muse 報告本體（僅找到無關 MUSE 研究/工具檔），未發現誇稱。
- Legacy `r21/controls.py:1250 FAMILY_LIMIT=2`、`policy_runtime.py:2154 FAMILY_LIMIT=2` 仍在，但已在 `SOURCE-RECONCILIATION.tsv`（THRESH-01／LEGACY-01）明文登記為歷史語義，且現行 P2 路徑用 `circuit_breaker.THRESHOLDS`（3／1／2），`wave2_review_gate` 不再用 in-memory registry；`request_patch(` 無 production caller。
- 安裝版：本票未刷新，`INSTALL-DISPOSITION.json`、`INSTALL-REFRESH-NOT-RUN.txt`、`CURRENT-STATUS.json`、`NINE-DIM-BASELINE.md` 均明標 drift，實測安裝面樹確為舊版 `99b325…`。

## 非阻擋發現（建議後續硬化，不影響本次 ACCEPT）

| ID | 級別 | 摘要 | 證據 |
|---|---|---|---|
| NB-01 | LOW | `half_open_unlock` 對 falsy `timeout_seconds`（數值 0）以 `or DEFAULT` 靜默帶入 3600 秒而非拒絕；負數/字串"0"會拒 | `circuit_breaker.py:1850-1858`；探針 timeout_seconds=0 → ok=true HALF_OPEN。不是繞過（仍需裁決＋機制＋PASS 審查＋探針批） |
| NB-02 | LOW | evaluator 回傳只驗 dict/非空/有 `reasons` 鍵；`{"reasons": None}` 會被當「無觸發」而 allowed | 探針 monkeypatch evaluator 回 `{"reasons": None}` → INSTANCE_REPAIR_ALLOWED；真 evaluator 永遠回 list，逾時/空/None/RuntimeError 皆 fail-closed |
| NB-03 | INFO | 空白 ruling_id/diagnosis_summary/ruling 拒絕碼是 `BREAKER_INPUT_INVALID` 而非 `DEPUTY_RULING_INVALID` | `circuit_breaker.py:1095-1131`；仍 allowed=false、fail_closed=true |
| NB-04 | LOW | 信任邊界：輪次內容/totals/strategy_class/各收據皆呼叫端自填 JSON，無簽章；有權刪 `state.json` 可重置計數（admit 對缺失 fail-closed，但 `record_review_round` 會新建零計數 state）；計數僅由 itemized `blocking_findings` 累加 | 已由 `TEST_ENV_ONLY`／`host_authenticity_verified=false` 宣告；刪 state 屬 raw OS 邊界。探針：3 輪 total=3 但 findings=[] 仍以 no-drop 觸發 |
| NB-05 | INFO | `strategy_class` 由呼叫端宣告；OPEN/OPEN_CLEARED 下 `MECHANISM` 不需裁決即 allowed | `circuit_breaker.py:1398-1422`；探針 MECHANISM_REPAIR_ALLOWED。設計如此（只拒逐實例），但需靠審查誠實 |
| NB-06 | INFO | blocking_id 正規化涵蓋 B5/b05/B_5/B-05，但 `B-005` 等非正規寫法仍是不同鍵；改四個結構欄＝新家族（已文件化），靠同號≥3 與 no-drop 兩道後備 | `DESIGN-THREE-QUESTIONS.md` Q2；跨 id＋跨家族 no-drop 探針仍 trip |
| NB-07 | LOW | half-open 逾時是 lazy 偵測（下次 admission 才 trip），且事件 family 用觸發呼叫的 blocking_id/family 而非 half_open 目標 | `circuit_breaker.py:1163-1178`；模式會進 TRIPPED（全域凍結 instance），無 instance 缺口；建議事件改錨 half_open 目標 family |
| NB-08 | LOW | `loop_audit` 的 CB01 additive 容忍清單沿用 card21，含 `R23:RESIDUAL_LEDGER_NOT_BOUND` 等廣義碼；僅在 CB01 closure digest/subject/file_count 全對時生效 | `loop_audit.py`；我重跑 `audit_loop(AES)` → ok=true、`STRUCTURAL_PASS_ONLY`、errors=[]。建議未來按 closure 重導清單 |
| NB-09 | INFO | AES patch 檔 mtime（22:13–23:09 local）與 room evidence 時戳（14:09–15:40）時序對不上；但所有內容 digest 全部重算相符 | 屬 provenance 觀察；以內容 digest 綁定為準，wall-clock 次序無法由 mtime 證明 |
| NB-10 | INFO | 卡20 六輪的結構 identity 欄位是 room 指派映射，非原件欄位 | 見「卡20 回放」備註 |
| NB-11 | INFO | CB01 改動仍是未 commit 的 working tree（git HEAD 5556779 含 card21/P2 舊況）；rollback 為模擬非 live restore | rollback manifest 22/22 snapshot sha 相符，記憶體模擬得 LKG 21c079d2…／1130 |

## 誠實限制（本審查自身的限制）

1. **未重跑 1001 全量回歸**（約 24 分鐘）；只親跑 18 個目標測試＋50+27 項獨立探針＋獨立重算全部 digest。全量綠為「查驗日誌/exit 檔」等級。
2. **未跑 `test_p2_cli_examples.py`**：該測試會把 CLI 範例輸出/收據寫進 construction 範例目錄，違反本席唯讀邊界；其覆蓋由 `P1-GATE-p2-cli.log`（sha256 已驗）與我親跑真 CLI 路徑替代。
3. **Same-model fresh-context、非跨家族獨立、非 Owner 副署**；`cross_family_independent=false`、`same_model_bounded=true`。
4. **純 control-plane checkpoint**：不覆蓋 raw OS 直接寫檔／刪 state／偽造收據；`TEST_ENV_ONLY`、`host_authenticity_verified=false`、Owner acceptance pending，未誇稱 production/formal/published，也無 cost/token 誇稱。
5. 安裝版（Codex cache／seat2 mount）仍是舊 build revision，room 已如實列 drift；本審查實測其樹與記載一致，未宣稱 installed==sealed。

## 建議（非 required_fix，本票不阻塞）

- 未來 ticket 可收緊：`half_open_unlock` 對顯式 `timeout_seconds<=0` 拒絕（NB-01）；evaluator 回傳 `reasons` 型別檢查（NB-02）；`_validate_deputy_ruling` 代碼統一（NB-03）；timeout 事件錨定 half_open 目標家族（NB-07）；loop_audit 容忍清單按 closure 重導（NB-08）。
- 結案報告請保留 NB-04/NB-05 的信任邊界文字，避免任何「不可偽造／不可繞過（OS 級）」的過度宣稱。
