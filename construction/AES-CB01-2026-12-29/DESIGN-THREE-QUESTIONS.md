# DESIGN THREE QUESTIONS｜AES-CB01-2026-12-29

## ① 強制點在哪（唯一查核點、無繞過路徑）

- **函式級唯一查核點**：`AES/src/aes/p2/circuit_breaker.py::admit_repair`。所有業務判斷（雙鍵計數、三 trip 條件、trip 事件、拒絕對）只在這裡做。
- **唯一 action 執行包裝**：`AES/src/aes/p2/repair_harness.py::run_harness_repair` 先呼叫 `_admission_decision`（轉呼叫 `admit_repair`），只在 `allowed is True` 時才呼叫 caller 傳入的 `action`。被拒時回傳 `action_executed=false`，action 不被呼叫。
- **真實 CLI 入口**：`AES/scripts/work_order_repair_harness.py admit-repair`。其 `--repair-target` 只能在 `work_order_dir` 內，且只有 `run_harness_repair` 放行後才寫入。AES runtime 內沒有第二個 repair action 執行路徑；`p1_wiring.wave2_review_gate` 僅記錄 review round，`p2_cli breaker-admit` 僅回傳 admission 判決、不執行 action。
- **記錄面不是放行面**：`record_review_round` 只存事實；`inspect_state` 唯讀；`half_open_unlock` 只驗收據並把狀態移到 HALF_OPEN，之後仍需 `admit_repair(PROBE_BATCH)`。
- **證據**：`evidence/acceptance/ACCEPTANCE-MATRIX.json` (g)、`evidence/real-work-order/REAL-WORK-ORDER-EVIDENCE.json`（trip 後 action marker 不存在）、`evidence/mutation/MUTATION-RECEIPT.json`（拿掉 `_admission_decision` 後同一測試轉紅）、`evidence/ENFORCEMENT-POINT-PROOF.json`（靜態呼叫面掃描）。
- **誠實邊界**：本票是 AES control-plane 內的 software checkpoint，不是 OS sandbox。擁有 raw OS 寫檔權限者可繞過本控制面直接改檔；此宿主級邊界不在本票，已在 `SOURCE-RECONCILIATION.tsv` 與結案限制列明，宣稱不超過 `TEST_ENV_ONLY`。

## ② 家族指紋怎麼算（換名不重置）

```json
{
  "schema": "AES_CB_FAMILY_V1",
  "invariant_id": "<structured mechanical identifier>",
  "rule_id": "<structured rule identifier>",
  "control_point": "<mechanical checkpoint id>",
  "failure_mode": "<mechanical failure mode>"
}
```

- `family_fingerprint = sha256(canonical_json(payload))`。
- 計數鍵是雙鍵：`(blocking_id, family_fingerprint)`。`blocking_id` 是獨立第一鍵，用於「同號 blocking ≥3 輪」；`family_fingerprint` 用於「同族機制根因命名後再重演」與跨編號家族追蹤。
- **刻意排除**：`family_name`、`title`、`message`、`narrative`、`examples`、`severity`、任何自由文字或示例字串。換名、換敘事、換例句不會改變指紋。
- **防覆寫**：caller 若自填 `family_fingerprint` 且與結構欄重算不符，即 `FAMILY_FINGERPRINT_DERIVED_ONLY` 拒絕；缺任一結構欄即 `FAMILY_IDENTITY_REQUIRED` fail-closed，不以缺值建立新家族。
- **改結構欄的對策**：若有人連結構欄都改，仍受同一 `blocking_id` 的獨立 ≥3 輪門檻保護；且 review 記錄與 trip 事件保留原結構欄及 trajectory，可供總管／副手追查。
- 卡20 B-05 ATTEMPT-05..10 全部映射同一結構 identity，因此六輪 fingerprint 完全相同（見 `evidence/real-work-order/REAL-WORK-ORDER-EVIDENCE.json` `work_order_2.family_fingerprints`）。

## ③ trip 後執行者與解鎖路徑

1. **trip**：`admit_repair(INSTANCE)` 任一理由成立 → 寫 `circuit-breaker/evidence/trip-evidence-*.json`、`circuit-breaker/trip-events/TRIP-*.json`，事件 `dispatch.recipient = GENERAL_MANAGER`、`action = FREEZE_SAME_FAMILY_INSTANCE_REPAIR_AND_DISPATCH_DEPUTY`、`dispatch.owner_escalation = false`，並凍結同 `(blocking_id, family_fingerprint)` 的 instance repair。
2. **副手診＋裁**：總管派副手；副手回傳 `kind=DEPUTY_RULING`、`ruling_id`、`verdict`（非 REJECTED/UNRESOLVED/PENDING）、`mechanism_change_required=true`、`diagnosis_summary`、`ruling`，且 work_order／blocking_id／family_fingerprint 對上。
3. **總管轉**：本票不在 AES 內做派工系統；trip 事件就是給總管的結構化輸入。AES 不含 RCA 模板，也不產生診斷。
4. **施工房修**：trip 後 `admit_repair(STRATEGY_MECHANISM)` 只在帶有效副手裁決時允許；狀態進 `MECHANISM_CHANGE_IN_PROGRESS`。沒有裁決回 `DEPUTY_RULING_REQUIRED`。
5. **第二席驗**：施工房交 `MECHANISM_CHANGE_RECEIPT`（`implemented=true`、`from_strategy_class != to_strategy_class`、`to_strategy_class != INSTANCE`、`!= failed_strategy_class`），第二席 replay 一輪審查，必須是 `SECOND_SEAT_REVIEW_RECEIPT` `verdict=PASS`、`blocking_count=0`、綁 `mechanism_change_digest` 且 `review_round_id` 已在 state 內記錄為 `repair_kind_before=MECHANISM`、`blocking_total=0`。
6. **half-open 量測探針批**：`half_open_unlock` 驗齊副手裁決＋機制改造＋已記錄 PASS 審查＋`HALF_OPEN_PROBE_BATCH_PLAN`（`probes>=1`、`measurement_required=true`、timeout>0）才進 `HALF_OPEN`。之後 `admit_repair(PROBE_BATCH)` 只放行一批；探針 review PASS（`blocking_total=0` 且 family 無 blocking）→ `OPEN_CLEARED`；FAIL → 立即再 trip。
7. **逾時維持擋**：`HALF_OPEN_PROBE_RUNNING` 逾時後，下一次 admission 會再 trip `HALF_OPEN_TIMEOUT_BLOCK_AND_REPORT_GM`，事件仍派總管、`owner_escalation=false`，不推 Owner。
8. **無輪次上限**：本流程沒有固定 loop 次數上限；熔斷只拒絕逐實例修補並強制換策略類別，不是停等授權。
