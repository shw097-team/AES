# R1 最終 fresh-context 獨立審查報告 — AMBP r21

- **審查角色**：R1 final structural / fresh-context independent reviewer
- **受審對象**：`AES/evidence/r21/AMBP/r21`
- **受審 revision**：`2026.12.27-r21-fullstack-convergence-owner-policy-construction`
- **受審內容 digest**：`936bac522cfb909c0d2d9de3f066ebfd97c9622aaf2e0fc67ba4eebe024df6dc`（87 files）
- **實體檔案數**：90 files；差額 3 個是目前存在且被 digest 規則排除的 `MIRROR-SYNC.json`、`R21-SELF-CHECK.json`、`R21-NEGATIVE-TESTS.json`；`R21-INDEPENDENT-REVIEW.json` 尚不存在。`research/aes-ambp-r21-fullstack-upgrade-2026-12-27/deliverable/AMBP/r21` 同為 90 files，逐檔 SHA-256 與受審 subject 相同。
- **Claim ceiling**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；runtime 仍為 AES `1.1.2`；43/43 產品 WP 皆為 `ADMITTED_FOR_CONSTRUCTION` / `NOT_STARTED`。
- **最終裁決**：**REJECT**（1 個 blocking finding、2 個 non-blocking findings）。

## 0. 審查方法與限制

1. 先讀兩份來源 SESSION HANDOFF、L1/L2/L3 舊審查 REPORT 與 verdict，再直接讀最終 r21 受審檔、兩個來源 `UPGRADE_BACKLOG.json`、`ROADMAP.md` 與 `RCA_MATRIX.json`。沒有把 L1/L2/L3 的成功宣稱或施工摘要當作結論。
2. 唯讀重跑題定 validator，另以 `python -B` 唯讀計算 tree digest、dot/s 計數、SHA-256、DAG 閉包、WP/AC/oracle ownership、schema、policy digest 與 decision record 對照。
3. 未執行 git、未執行任何 WP、未修改 r14–r20 或 r21。為遵守「只可寫兩個檔」限制，沒有重跑會在 `workspace/tmp` 建立暫存副本的 negative harness，也沒有重跑會建立 pytest 暫存/快取的 full pytest；題定作法是以 raw log 的 dot/s 計數、exit file、SHA-256 與 receipt 核對。
4. 本報告與同目錄 `verdict.json` 是本次僅有的兩個寫入檔。

## 1. 親跑驗證結果

### 1.1 題定 validator

工作目錄 `C:\Projects\Agent_Workspace\AES_Workspace\AES` 執行：

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
python -B evidence\r21\AMBP\r21\validation\validate_r21.py --root .
```

結果：

- exit code = **0**
- `ok=true`、`status=PASS`、`errors=[]`
- `counts`: requirements 183、dag 288、acceptance 441、trace 183、source_wps 43（29 convergence + 14 policy）、new_requirements 24、new_dag 50、new_acceptance 126、oracle_cases 126、tools 234
- `r21_tree_file_count=87`、`r21_tree_digest=936bac522cfb909c0d2d9de3f066ebfd97c9622aaf2e0fc67ba4eebe024df6dc`
- `receipt_digest=76c42d34672af978cbfaed208e39839ad43b3dc87f2648dd6c6bd9724255bdc9`
- 重跑結果與磁碟上 `R21-SELF-CHECK.json` 的 JSON 物件完全相同
- `r20_tree_digest=988ba7e40ba3a9d359763beaa1c21c3f71498945f89e5f665888bdfd28f0a053`、`r20_sources_sha256=2cba42baae6034b10ed6c1d4b30266b963f9ba7d6bcba6a7fd1d784ea1d10e2a`
- `runtime_scope_validation`: `ok=false`、`errors=["AUTHORITY_PATH_NOT_APPROVED"]`、`disposition=AUTHORITY_PATH_NOT_APPROVED_SCHEDULED_IN_WP-00D_NOT_A_RUNTIME_PASS`

後一項不是被 validator 偷藏起來的 PASS：它被明列在 self-check、`R21-GAP-REGISTER.json#GAP-R21-004`、`FULL-IMPLEMENTATION-CONTRACT.json#runtime_scope_obligation`，且 WP-00D/T242 的 write scope 已包含 `AES/src/aes/full_scope.py` 與 `AES/src/aes/trust_anchors.py`，其專屬 AC-391 亦要求未來 `root=repo` 驗證通過。以「施工藍本」而言可接受為 G0 尚未施工的明示義務；不能把它說成目前 runtime scope 已 PASS。

另唯讀執行 `python -B evidence\r21\AMBP\r21\validation\validate_r21_negative.py --help`，exit 0，argparse 只接受 `--out`，證實最終 runbook 已移除舊的非法 `--root .`。

### 1.2 Pytest raw logs

- `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/pytest-aes-full.txt`：
  - `"."` = **554**、`"s"` = **3**、`F`/`E`/`x`/`X` 皆為 **0**
  - size 648 bytes、SHA-256 `443222906cebad05adb0828ff9c5359ad0ef4185074d1aea236fa5e57775290b`，與 `pytest-receipts.json`、`EVIDENCE-RECEIPTS.json` 一致
  - `pytest-aes-full.exit.txt` 內容為 `0`，exit code 0
- `pytest-r21.txt`：
  - `"."` = **6**、`"s"` = **0**、失敗/錯誤字元 = **0**
  - SHA-256 `45bfa02eb2bcc205181c91eac5bc5d585a911d72bcfda4459f29db25af6b48c9`，與 receipt 一致
  - `pytest-r21.exit.txt` 內容為 `0`，exit code 0
- `pytest-receipts.json` 申報 full 為 554 passed / 3 skipped / 0 failed / 0 errors，targeted 為 6 passed / 0 skipped / 0 failed。
- 掃描 skip 標記只見於既存 legacy/環境條件測試（例如歷史 r14、外部 anchor、symlink 權限）；r21 targeted 0 skip，126 個新 AC oracle 沒有以 skip 代替；三 skip 不能解釋為新 r21 驗收被關掉。

### 1.3 負向破壞證據

- `R21-NEGATIVE-TESTS.json` 與 `research/.../evidence/r21-negative-latest.json` 位元相同（SHA-256 `ce7a99fecbf64b1f6e3deb133ed35f6007bb550fa01f864320794444439efe97`），記錄 `mutant_count=93`、`rejected_count=93`、`ok=true`、`all_rejected=true`。
- 唯讀 import `validate_r21_negative.py` 後，`MUTATIONS` 恰為 93 個唯一名稱；receipt 的 93 個 mutation 名稱、expected_error 與腳本順序完全一致，receipt_digest 重算相符（`141214da62416c8404f317b84f99c1ca54deed57192f92dca4c64f17033b8ed6`）。本次未重跑會寫 temp copy 的 harness，但收據內容不是摘要代填，且與最終 validator/腳本的錯誤碼對應。

## 2. 先前所有 blocking findings 逐項核對

| 舊 finding | 最終狀態 | 直接核對結果 |
|---|---|---|
| **L1-B01** | 已修補 | `REQ-AES-165`、`WORKSTREAMS.tsv#R21-06` 已不含 WP-03A；WP-03A (T253) 僅屬 G3。43 個 WP 有單一 `projected_gate`，`source_phase_scope` 保留來源 provenance；G4 runbook 已列 T263、G5 已列 T265。六 gate 目前是 T282→T283→T284→T285→T286→T287 的鏈，T288 依賴全部六 gate。 |
| **L1-B02** | 已修補 | `R21-DECISION-RECORDS.json` 不是只有 count：有 C-01..C-16、D1..D6、ERR-01..12、RC-01..11，共 45 筆，且每筆均有 reason/scope/rollback/adopted WPs/tasks/ACs；TSV 同為 45 筆。ERR/RC 與來源 `RCA_MATRIX.json` 的 12/11 條內容、title、claimed/correction、issues 對照一致。與 AC-329 的新狀態矛盾另列 R1-BLK-01。 |
| **L1-B03** | 已修補 | C-05 已落入 14 條 forbid 的 typed `category`（ACTION/SEVERITY/AMENDMENT/CLAIM）與封閉 schema；C-07 的 `AES_GATE_DECISION_V1` 已進入 6 個 receipt families、contract、PolicyBundleV1 與 AC-436；C-16 的 `ENFORCEMENT_CLOSURE` / `ACCEPTANCE_CLOSURE` 已是明列互不推導的 contract 定義，AC-437 有 oracle。 |
| **L1-B04** | 已修補 | 建立 43 個一對一 dedicated WP AC（AC-AES-388..430）及 `WP-ACCEPTANCE-MATRIX.tsv`；43 條 CR 的每一 acceptance clause 均為其 dedicated AC expected 的子句，且對應 oracle node 在該 WP 自己的 write_scope。舊被指漏接的 WP-03A/05A/06A、PP-07/09/12/13、00B/00C 皆有專屬 oracle，不再只靠泛用 triplet。 |
| **L1-B05** | 已修補 | `sources.json.requirement_traceability` 已為 183 筆；與 `TRACEABILITY.tsv` 全部欄位逐列一致，REQ-AES-160..183 均存在。 |
| **L2-BLK-01** | 已修補 | `facts_model.required_fields` 已含 `egress_class`、`audit_core_bypass` 與 enum；所有 predicate 被引用欄位抽取為 `action_kind,audit_core_bypass,change_class,egress_class,evidence.gate_receipt,sole_copy,target_scope`，均被 facts model 宣告。`PDP-CONTRACT.md` 明列缺任一 predicate-referenced 欄位係 INTERNAL_REMEDIATION/HOLD，AC-434 直接驗收。 |
| **L2-BLK-02** | 已修補 | 14 個政策 WP 各有 dedicated AC；全部 43 條來源 acceptance clause 均在 effective acceptance 與 dedicated expected 中。`IMPLEMENTATION-ENTRY.md` per-WP loop 已要求同時讀 primary base ACs、dedicated AC 與 CR 原文，不再只讀三條共用 AC。 |
| **L2-BLK-03** | 已修補 | 政策包未量測的 `tunable_thresholds`（sample_count/release_cycles/unexplained_shadow_disagreements）、budget hard caps、rolling window、TTL、max_pending 全為 `null`；numeric leaf 只剩固定安全不變量 `0/0/100/0` 與 `owner_count=1`。`activation_model` 明確界定固定安全不變量與待 G0 校準參數；AC-433 negative 禁止在生成規範硬編 30/2/900/3/24h。只有 3 條 CR 的 effective acceptance 與 raw 不同（WP-00D 上調、WP-01E2/PP-10 校正門檻），且以 `source_acceptance_raw` 原樣保留、明標 policy alignment，不是靜默刪除。 |
| **L3-BLK-01** | 已修補 | 見 L1-B01；G0–G5 現已線性排序，無 WP 跨多重 gate 的矛盾歸屬。 |
| **L3-BLK-02** | 已修補 | `oracle-lock.json` 126 個新 AC case 的 test_node 均存在且有 write-scope owner；43 個 dedicated oracle 均在所屬 WP 自身 write_scope；不再指向無主的 `test_ambp_r21_construction.py`。 |
| **L3-BLK-03** | 已修補 | 見 L1-B04 / L2-BLK-02；43 個 WP 各有獨立 dedicated AC，不再共用 13 組 triplet 當唯一驗收。 |
| **L3-BLK-04** | 已修補 | `all_131_r21_dag_tasks_or_wp_gates_done` 已不存在；contract 改為 50 個 required r21 tasks（43 WP + 6 gate + T288）、`required_r21_task_count=50`，並有對應 negative mutant。 |
| **L3-BLK-05** | 已修補（仍有一項明示未完成義務） | validator 現在實際呼叫 `validate_scope_contract(scope, root=repo)` 並把 `AUTHORITY_PATH_NOT_APPROVED` 記成 `runtime_scope_validation.ok=false`，不再當成 runtime PASS；scope ref/source ref 路徑亦有負測。WP-00D/T242 的 write_scope 已納入 `full_scope.py`、`trust_anchors.py` 與 root=repo 驗收。 |
| **L3-BLK-06** | 已修補 | `IMPLEMENTATION-ENTRY.md` 的 negative harness 命令已無 `--root .`；`--help` 證實腳本參數只有 `--out`。 |
| **L3-BLK-07** | 已修補 | 最終 full pytest raw log 為 554 passed / 3 skipped / 0 failed、exit 0；r21 專跑 6 passed。先前 9 個 fail 不再出現在收據中。 |
| **L3-BLK-08** | 已修補 | `GATE-POLICY-BINDINGS.json` 有 7 個 gate/final 綁定（T282..T288），GATE-TASKS 每列具 `policy_rule_id=R-023-TEST-GATE-RUN`、`policy_class_id=DC-TEST-GATE-RUN`、default `AUTO`、policy digest、check-spec formula 與 acceptance union；`PolicyBundleV1` 已建立、digest/activation model/rule/class 對照通過並有 AC-440/441。 |

## 3. 結構、計數與階段投影

1. **來源 WP 分母**：來自 convergence 來源 `UPGRADE_BACKLOG.json` 29 個 + policy 來源 `UPGRADE_BACKLOG.json` 14 個，合計 43。`WP-COVERAGE.tsv`、`CR-REGISTER.tsv`、`dag.tsv` 的 T239..T281 與來源 43 個 ID/順序一致；WP 的 title、depends_on、g_phase、raw acceptance 與來源差異為 0。
2. **計數**：`sources.json` 與 TSV 同為 183 REQ / 288 DAG / 441 AC / 183 trace。r20 的 159 REQ、315 AC、238 DAG、trace 159 筆為 r21 前綴且完全相同。r21 新增 24 REQ、50 DAG、126 AC；126 = 72 base-requirement AC + 43 dedicated WP AC + 11 control AC。126 個新 AC 全在 `oracle-lock.json`。
3. **WP 狀態**：43/43 WP 與 CR 均 `ADMITTED_FOR_CONSTRUCTION` / `NOT_STARTED`、`owner_decision_required=false`；7 個 gate/final rows 也都 `NOT_STARTED`。`pending_owner_decisions=[]`、`owner_decision_required_count=0`。
4. **DAG 與 gate 順序**：288 task ID 唯一、無未知依賴、無 cycle；50 個 r21 task 全可達 T288。六 gate 實際 depends_on：
   - T282 GATE-G0：T239,T240,T241,T242,T264,T267,T268,T269,T270,T271,T279
   - T283 GATE-G1：T282 + T243..T248,T278
   - T284 GATE-G2：T283 + T249..T252,T261,T262,T263,T274,T275,T277
   - T285 GATE-G3：T284 + T253..T255,T273,T276
   - T286 GATE-G4：T285 + T256..T260,T272,T280
   - T287 GATE-G5：T286 + T265,T266,T281
   - T288 FINAL-FULL-CLOSE：T282..T287
5. **WP phase 投影**：43/43 各有一個 `projected_gate`，且 `WP-COVERAGE.g_phase`、`CR-REGISTER.phase/g_phase`、`WP-PHASE-PROJECTION` 三者相同。來源 `source_phase_scope` 另存且與來源 waves/g_phase 對照 43/43 相同；例如 WP-03A 的來源與 projected gate 都是 G3，WP-05B 來源 provenance 為 G4、最終驗收 gate 為 G5（與來源 ROADMAP 的 G5 相符），JIT 三個 WP 保留 G0–G4 provenance、以 G2 作唯一 final gate。這是明示的單一 final-gate 模型，不是同一 T task 在不同 gate 各自宣稱完成。
6. **write_scope**：43 WP 間只剩 3 個重疊檔，且全部已被 DAG 祖先順序化：`gate_router.py` (T245→T248)、`round_guard.py` (T250→T263)、`control_ledger.py` (T269→T274)。沒有無序並行重疊。
7. **43/43 dedicated AC 與 oracle owner**（全部亦列於 `WP-ACCEPTANCE-MATRIX.tsv` 與 `oracle-lock.json`）：

| WP | Task | Gate | Dedicated AC | Test node |
|---|---|---|---|---|
| WP-00A | T239 | G0 | AC-388 | `tests/test_current_truth.py::test_wp_wp_00a` |
| WP-00B | T240 | G0 | AC-389 | `tests/test_convergence_receipt.py::test_wp_wp_00b` |
| WP-00C | T241 | G0 | AC-390 | `tests/test_validate_negative_readonly.py::test_wp_wp_00c` |
| WP-00D | T242 | G0 | AC-391 | `tests/test_r21_ci_release_gate.py::test_wp_wp_00d` |
| WP-01A | T243 | G1 | AC-392 | `tests/test_evidence_graph.py::test_wp_wp_01a` |
| WP-01B | T244 | G1 | AC-393 | `tests/test_receipt_cache.py::test_wp_wp_01b` |
| WP-01C | T245 | G1 | AC-394 | `tests/test_gate_router.py::test_wp_wp_01c` |
| WP-01D | T246 | G1 | AC-395 | `tests/test_manifest_v2.py::test_wp_wp_01d` |
| WP-01E1 | T247 | G1 | AC-396 | `tests/test_historical_hole_replay.py::test_wp_wp_01e1` |
| WP-01E2 | T248 | G1 | AC-397 | `tests/test_shadow_router.py::test_wp_wp_01e2` |
| WP-02A | T249 | G2 | AC-398 | `tests/test_closed_schemas.py::test_wp_wp_02a` |
| WP-02B | T250 | G2 | AC-399 | `tests/test_failure_family.py::test_wp_wp_02b` |
| WP-02C | T251 | G2 | AC-400 | `tests/test_severity_policy.py::test_wp_wp_02c` |
| WP-02D | T252 | G2 | AC-401 | `tests/test_property_invariants.py::test_wp_wp_02d` |
| WP-03A | T253 | G3 | AC-402 | `tests/test_chore_lane.py::test_wp_wp_03a` |
| WP-03B | T254 | G3 | AC-403 | `tests/test_claim_receipt.py::test_wp_wp_03b` |
| WP-03C | T255 | G3 | AC-404 | `tests/test_finding_registry.py::test_wp_wp_03c` |
| WP-04A | T256 | G4 | AC-405 | `tests/test_model_capability_admission.py::test_wp_wp_04a` |
| WP-04B | T257 | G4 | AC-406 | `tests/test_cli_self_explaining.py::test_wp_wp_04b` |
| WP-04C | T258 | G4 | AC-407 | `tests/test_ckrs_evidence_channel.py::test_wp_wp_04c` |
| WP-04D | T259 | G4 | AC-408 | `tests/test_lane_slice.py::test_wp_wp_04d` |
| WP-04E | T260 | G4 | AC-409 | `tests/test_loop_step_governance.py::test_wp_wp_04e` |
| WP-JH-01 | T261 | G2 | AC-410 | `tests/test_dynamic_harness.py::test_wp_wp_jh_01` |
| WP-JF-01 | T262 | G2 | AC-411 | `tests/test_runtime_feedback.py::test_wp_wp_jf_01` |
| WP-JS-01 | T263 | G2 | AC-412 | `tests/test_stopping_rules.py::test_wp_wp_js_01` |
| WP-05A | T264 | G0 | AC-413 | `tests/test_three_site_matrix.py::test_wp_wp_05a` |
| WP-05B | T265 | G5 | AC-414 | `tests/test_host_neutral_adapter.py::test_wp_wp_05b` |
| WP-06A | T266 | G5 | AC-415 | `tests/test_private_eval.py::test_wp_wp_06a` |
| WP-07A | T267 | G0 | AC-416 | `tests/test_hygiene_index.py::test_wp_wp_07a` |
| WP-PP-00 | T268 | G0 | AC-417 | `tests/test_policy_pin.py::test_wp_wp_pp_00` |
| WP-PP-01 | T269 | G0 | AC-418 | `tests/test_policy_decision_chain.py::test_wp_wp_pp_01` |
| WP-PP-02 | T270 | G0 | AC-419 | `tests/test_policy_engine.py::test_wp_wp_pp_02` |
| WP-PP-03 | T271 | G0 | AC-420 | `tests/test_policy_verify_grant.py::test_wp_wp_pp_03` |
| WP-PP-04 | T272 | G4 | AC-421 | `../AES-PA-ASES/tests/test_policy_gate_contract.py::test_wp_wp_pp_04` |
| WP-PP-05 | T273 | G3 | AC-422 | `tests/test_policy_record_result.py::test_wp_wp_pp_05` |
| WP-PP-06 | T274 | G2 | AC-423 | `tests/test_budget_ledger.py::test_wp_wp_pp_06` |
| WP-PP-07 | T275 | G2 | AC-424 | `tests/test_policy_family_breaker.py::test_wp_wp_pp_07` |
| WP-PP-08 | T276 | G3 | AC-425 | `tests/test_policy_amendment.py::test_wp_wp_pp_08` |
| WP-PP-09 | T277 | G2 | AC-426 | `tests/test_host_pep_fail_closed.py::test_wp_wp_pp_09` |
| WP-PP-10 | T278 | G1 | AC-427 | `tests/test_policy_shadow.py::test_wp_wp_pp_10` |
| WP-PP-11 | T279 | G0 | AC-428 | `tests/test_policy_telemetry.py::test_wp_wp_pp_11` |
| WP-PP-12 | T280 | G4 | AC-429 | `tests/test_policy_explain.py::test_wp_wp_pp_12` |
| WP-PP-13 | T281 | G5 | AC-430 | `tests/test_policy_redteam.py::test_wp_wp_pp_13` |

126 個新 AC 的 test_node 都能反查到唯一 WP write_scope；4 個 control AC（AC-325/326/327/437）的 acceptance 只列在 T288 final row，但 oracle 檔 `tests/test_r21_ci_release_gate.py` 仍屬 WP-00D/T242 write_scope，非無主節點。所有 126 個新 AC 都出現在 T288 的 acceptance，contract 要求 `all_126_new_acceptance_cases_pass` 與 `all_43_dedicated_wp_acceptance_cases_pass` 皆為真。

## 4. 決策記錄核對與新 blocking finding

### 4.1 已通過部分

- C-01..C-16、D1..D6、ERR-01..ERR-12、RC-01..RC-11 皆逐筆存在；JSON 45 筆、TSV 45 筆。
- 45 筆的 `reason_zh/scope/rollback/adopted_in_wps/adopted_in_tasks/adopted_in_acs` 全部非空，且其中引用的 WP/task/AC ID 全部存在（0 個 dangling ref）。
- 12 條 errata 的 `claimed`/`correction`/`evidence` 與來源 `23-RCA_MATRIX.json` 對應；11 條 root cause 的 title、issues、mechanism、evidence、why_controls_failed 亦保留。
- 16 個 conflict 的 resolution 可回指具體 artifact；沒有 `PENDING_OWNER` 或待 Owner 清單。

### 4.2 R1-BLK-01 — AC-AES-329 的決策狀態集合與 D1–D6 實際 status 直接矛盾

- `acceptance/cases.tsv`、`sources.json` 的 **AC-AES-329** 明確寫：
  > 所有 decision 狀態為 `ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION` 或 `ADOPTED_BY_POLICY`，`pending_owner_decisions=[]`。
- AC-AES-329 有正式 oracle node：`tests/test_policy_pin.py::test_ac_aes_329`，列入 `oracle-lock.json`，且屬 `all_126_new_acceptance_cases_pass` 的必過集合。
- 實體 `R21-DECISION-RECORDS.json#d1_d6` 的 6 個 status 卻分別是：
  - D1 `ADOPTED_D_ERRATA_AND_CG_CR_PLAN`
  - D2 `ADOPTED_CURRENT_FENCE_DECISION`
  - D3 `ADOPTED_POLICY_PREDICATE`
  - D4 `ADOPTED_FULL_LINK_IMPLEMENTATION`
  - D5 `ADOPTED_POLICY_HYGIENE_SAFETY`
  - D6 `ADOPTED_JIT_WP_SCOPE`
- `R21-DECISION-RECORDS.tsv` 同樣保留這 6 個 status。除了 conflict/errata/RC 是 `ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION` 外，D1–D6 全部不在 AC-329 允許的兩個字串集合中；r21 其他文件亦沒有宣告這 6 個主題化字串是 AC-329 的合法例外。
- Validator 只在 `validate_r21.py:629-631` 檢查 `.startswith("ADOPTED_")`，所以 `errors=[]`；它沒有執行 AC-329 原文的封閉集合，negative mutants 也只把 D2 改成 `PENDING`。這是典型「validator 寬鬆檢查掩蓋 acceptance-to-data 矛盾」。
- **影響**：未來依 AC-329 實作 `test_ac_aes_329` 時，若忠實檢查 AC 原文，將永久失敗；若讓它通過，就只能把 oracle 放寬成 `startswith("ADOPTED_")` 或忽略 D1–D6，直接削弱已准入驗收。由於 `all_126_new_acceptance_cases_pass=true` 是 FINAL-FULL-CLOSE 硬條件，這會使藍本無法按原驗收閉環。
- **必要修補**：在下一 additive revision 中統一單一真相，建議保留 AC-329 的兩個正式 status，將 D1–D6 的 `status` 正規化為 `ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION`，主題化代碼改放 `resolution_code/topic`；同步 JSON、TSV、揭示文件、sources/cases、scope/oracle、bundle/mirror/closure digests，並新增「D1..D6 放入未列舉 status 即 validator 拒絕」negative mutant。若不改 status，就必須明示改寫 AC-329 的合法集合與 oracle，但那是更改已准入 acceptance，必須同版完整重封並重新獨立審查。

## 5. Policy pack、PolicyBundleV1 與 gate policy binding

- **Pack/schema**：`policy_pack.v1.0.admitted.json` 狀態 `ADMITTED_PRIMARY_POLICY_PACK_R21`、effective=true、policy_version=1.0.0；digest 重算為 `95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938`，與 admission、mirror、closure、bundle、gate bindings 全部一致；raw pack SHA-256 `ae2ab4ee3153e0db436ceb1e13f55248e435a26c3e47c243b9a89341643179f8`。JSON Schema 2020-12 驗證 0 errors，schema `$id=urn:aes:owner-policy-pack:v1.0-admitted:schema`、title 為 v1.0；遞迴掃描所有 object schema 皆有 `additionalProperties:false`。
- **33 個具型別政策類別/物件**：14 decision classes + 14 typed forbid rules + 4 Owner exception classes + 1 ODD = 33。forbid category 計數為 ACTION 8、SEVERITY 4、AMENDMENT 1、CLAIM 1；四例外為 `INTENT_CONFLICT/IRREVERSIBLE_ACTION/BUDGET_OVERRUN/POLICY_NOT_COVERED`，owner_model 的例外清單相同；另有 18 terminology entries。
- **Facts**：見 L2-BLK-01；`egress_class` enum PUBLIC/PRIVATE/UNKNOWN、`audit_core_bypass` boolean；`unknown_value_policy=MISSING_OR_UNKNOWN_FAILS_CLOSED_TO_ESCALATE`。
- **Null 門檻**：所有 sample/cycle/shadow disagreement、hard caps、rolling window、TTL、max pending 全為 null；固定安全不變量分離為 false-allow=0、false-negative=0、high-risk replay=100%、unexplained disagreement=0；`values_adopted=false`。這消除了舊的 30/2-cycles/900/3/24h 硬編矛盾。原始來源 acceptance 的 `>=30/2` 只保留在明確標示的 `source_acceptance_raw` provenance 欄，不是生效規範。
- **Receipt families**：6 個家族 `AES_POLICY_DECISION_V1`、`CLAIM_RECEIPT_V1`、`AES_GATE_DECISION_V1`、`AES_STOP_DECISION_V1`、`RuntimeFeedbackEnvelopeV1`、`CONVERGENCE_RECEIPT_V1` 在 pack、contract、PolicyBundleV1、AC-436 一致。
- **PolicyBundleV1**：檔案存在，kind=`PolicyBundleV1`，status=`ADMITTED_COMPILED_POLICY_OBJECT`，14 class、activation_model digest 與 pack 相同、receipt families 相同、`missing_or_stale_policy=FAIL_CLOSED`，consumer WPs 含 WP-JH-01/PP-02/PP-03；AC-441 指定 WP-JH-01 Harness 消費。
- **Gate binding**：T282..T288 共 7 筆完整綁定，含 rule/class/default/digest/formula/policy ref；validator 對 GATE-TASKS/JSON/pack/DAG acceptance union 的檢查全通過。每 gate 均綁 `R-023-TEST-GATE-RUN` + `DC-TEST-GATE-RUN` + `AUTO`；符合最低「rule_id + class_id/default_verdict」要求。
- **已披露的 runtime scope 缺口**：現行 `full_scope.validate_scope_contract(scope, root=repo)` 仍回 `AUTHORITY_PATH_NOT_APPROVED`；它不是隱藏 pass，已寫在 self-check/gap/contract，並由 WP-00D/T242 承接。這一點不影響本次對「施工藍本」的結構判定，但必須在 G0 完成後才可能使 runtime full-scope 驗證通過。

## 6. 反造假／邊界檢查

1. **r20 未改寫**：`AES/AMBP/r20` tree digest 重算為 `988ba7e40ba3a9d359763beaa1c21c3f71498945f89e5f665888bdfd28f0a053`（59 個 digest-scoped files），r20 sources SHA-256 `2cba42baae6034b10ed6c1d4b30266b963f9ba7d6bcba6a7fd1d784ea1d10e2a`，bundle pin `c9447bcb4943ce7139f943f8ab351e102b9de14b12c1f692ab04662f2a8b2f30`；r20 validator 在 r21 validator 內重跑 PASS。歷史 r20 的 requirements/AC/trace 與 r21 對應前綴完全相同。
2. **r21 不在 r20 subject tree**：r21 位於 `AES/evidence/r21/AMBP/r21`；`AES/AMBP/r20` 下遞迴搜尋無任何名稱含 r21 的項目。r20 實體 62 files = 59 digest-scoped + 3 排除收據，未混入 r21。
3. **未以 skip 造假**：見 §1.2；所有 skip 均在 legacy/環境分支，r21 targeted 0 skip，三 skip 數與 554 pass 可從 raw dot/s 精確重算。
4. **狀態未誇大**：全部 43 WP `NOT_STARTED`；無任何 WP/CR/task 被宣稱 `DONE`/`PASS_TESTED`（除既有 315 個 r20 PASS_TESTED AC 與其歷史任務）。`R21-SELF-CHECK`、gap register、audit report 均明示 admission 自檢不是產品 WP 已實作或 runtime 已升級。
5. **來源一致性**：31/31 `R21-SOURCE-MANIFEST` 條目存在，bytes/SHA-256 與 subject 副本及原研究來源檔一致；43 WP 均在 r21 反向映射，24 新 REQ source_refs 完整。
6. **Bundle/intent**：bundle digest `86c0c3de4eb827c0e07dcb5272eb04efc611822f2043a451b47dc8f914f6ceb9`；strict compiler 0 errors、intent status `VERIFIED_INTENT_BOUND`、ledger digest `023ac76a663611ea43dd0233b0d1b56390831c0d1a4ff725f1e0e53ab596a1bf`。

## 7. Non-blocking findings

### NB-R1-01 — 研究證據資料夾仍留有舊快照檔

- `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/build-r21-latest.json` 仍寫舊的 `acceptance=387`、`wps`/tree 82、舊 tree 8d6470…、舊 policy 955e3523…；`r21-self-check-latest.json` 也仍是舊 387 AC/82 file 快照。
- 最終權威 `EVIDENCE-RECEIPTS.json` 指向的是 subject 內最終 `R21-SELF-CHECK.json`（441 AC、87 files、SHA-256 3ae0a5c…）與最終 `R21-NEGATIVE-TESTS.json`（93/93），兩者皆與本次重跑/重算一致；`r21-negative-latest.json` 也已是最終版。因此舊檔不影響 subject digest/准入，但會混淆人工閱讀，建議移到 archive 或標 `SUPERSEDED`。

### NB-R1-02 — Gate binding 的 `policy_bundle_ref` 命名與指向不一致

- `policy/GATE-POLICY-BINDINGS.json` 的 7 筆 `policy_bundle_ref` 全指向 `policy/policy_pack.v1.0.admitted.json`，不是實際存在的 `policy/POLICY-BUNDLE-V1.json`。真正用於 gate 的 rule/class/default/digest/formula/policy ref 均齊全且被 validator 核對，PolicyBundleV1 也獨立存在並由 AC-441 綁定 WP-JH-01，因此不阻塞。
- 建議把該欄改名 `policy_pack_ref`，或明確改指 PolicyBundleV1 並同步驗證器，避免日後讀者把兩者混為一談。

## 8. 綜合裁定

作為「主用 + 可執行施工」的 **blueprint**，r21 的結構完整度已大幅高於先前快照：所有先前 16 個 blocking ID 均能由最終檔實質反證已修補；43/43 WP 的專屬 AC 與 oracle ownership、183/288/441 追蹤、G0→G5 順序、policy facts/null thresholds/typed forbid/bundle/gate binding、r20 保留、pytest raw green counts 均可重算通過。43 個產品 WP 尚未施工、runtime 1.1.2、TEST_ENV_ONLY 與 runtime scope 尚未通過都不是本次造假或超額宣稱，而是已明示的後續施工義務。

然而，AC-AES-329 與 D1–D6 的狀態字串差異是**新的實質阻塞**：它直接位於 126 個新驗收 oracle 與 FINAL-FULL-CLOSE 的硬通過條件中，且 validator 以較弱的 `startswith("ADOPTED_")` 放行，會讓未來施工者面臨「照 AC 寫測試必失敗、讓測試過必須弱化 oracle」的兩難。依「有任一 unresolved blocking finding 不得 ACCEPT」規則，本 R1 最終裁決為 **REJECT**；修補此狀態契約並重封 digests 後才可再送最終獨立審查。
