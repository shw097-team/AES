# Fresh-context 唯讀 Code Review 2 — AES v0.3.0

- HEAD：`243196a538f31196d1490a03af09ff42b2234726`；工作樹乾淨。
- 範圍：前輪 `fresh-review-code-1.md` 的 F1–F7、`src/aes/{round_guard,orchestration,cli,cee,ckrs_v050_bridge}.py`、`tests/*`、profile、orchestration JSON Schema、AMBP r3 spec/blueprint/acceptance、CKRS v0.5 baseline 與交付 manifest。
- 唯讀驗證：`PYTHONPATH=src python -B -m pytest -o addopts='' -q -p no:cacheprovider` → `121 passed, 1 skipped`；`python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .` → `ok=true`、`153/153`、missing/unlisted/hash_mismatch/bytes_mismatch/unsafe_paths/duplicates/errors 全空。
- 結論：**P0 = 0、P1 = 0、P2 = 4 → ACCEPT**。核心 gate 與交付 manifest 無阻斷項；以下 P2 為非阻斷之契約／測試／追溯殘差。

## 前輪 F1–F7 核對

| 項 | 狀態 | 核對結果 |
|---|---|---|
| F1 goal_key 必填 | 已修 | `src/aes/round_guard.py:213-223` 強制非空 64-hex，`:245-248` 對新 mission 重用 key 回 `GOAL_KEY_CONFLICT`；`:235-243` 防同 mission 換 key。負測 `tests/test_round_guard.py:373-403` 覆蓋同 key／不同 binding＋新 mission 與缺 key。 |
| F2 doctor fail-closed | 已修 | `src/aes/orchestration.py:167-168` 要求 profile tree 恰等於常數；`src/aes/cli.py:75-95` 以單一 `verified` 同時驅動 `ok` 與 `VERIFIED_READBACK`，涵蓋 object 型別、name、version、tree、runtime dependency。 |
| F3 M1 錯誤碼／shape | 部分修 | 程式固定回 `SINGLE_LANE_JUSTIFIED_REQUIRED`（`src/aes/orchestration.py:647-653`），非物件 lane 先回 `LANES_INVALID`；spec 與 AC-31 已同步，但 blueprint 仍殘留舊碼（見 P2-2）。 |
| F4 CEE synthetic provenance | 已修 | `src/aes/cee.py:620-624` 將 synthetic 豁免與 provenance 驗證分離；`:701-707,727-730` synthetic 回 `evidence_provenance_verified=false`、`claim_scope=NOT_PROVEN`、`synergy=false`；交付證據亦已同步。 |
| F5 v0.5 bridge 嚴格規則 | 大部分修 | `src/aes/ckrs_v050_bridge.py:65-124` 已驗 `root_ref`、`issues`、重複 path、unlisted inventory；`:155-211` 驗 brief/JIT/summary/audit/schema；`:177-190` 嚴格處理 triggered/O6/O1b/O3b；`src/aes/orchestration.py:569-590` 已驗 `triggered_challenge_complete` 與 child 必要雜湊。仍缺 canonical duplicate 與部分 child 欄位（見 P2-1）。 |
| F6 新負測／AC traceability | 大部分修 | 已新增 M1 無 reason／非 dict lane、M1+`ckrs_full`、doctor name／非 object、bridge unlisted／`triggered=false`+O6 DONE／brief COMPLETE、CEE synthetic 與非 synthetic 缺 provenance 測試；惟仍有測試與 AC node 殘差（見 P2-3、P2-4）。 |
| F7 manifest／e2e／AC-35 | 已修 | 實際 `verify-manifest` 全綠（153 files）；`scripts/e2e_demo.py:62` 已改 v0.3.0；`AMBP/acceptance/cases.tsv:36` AC-35 已回 `HOLD`。 |

## P2（非阻斷）

| ID | 嚴重度 | 精確 locator | 缺陷／重現 | 建議 |
|---|---|---|---|---|
| P2-1 | P2 | `src/aes/ckrs_v050_bridge.py:98-124`；`src/aes/orchestration.py:577-590`（產生端 `src/aes/ckrs_v050_bridge.py:227-238`；baseline `AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/artifacts.py:228-246`） | v0.5 bridge 未重現 baseline 的 canonical 唯一性拒絕：manifest 額外列入 `answer.md` 或內容相同之第二報告且同步 file_count/total_bytes 時仍會接受（baseline 會回 `MULTIPLE_CANONICAL_REPORTS`／`DUPLICATE_CANONICAL_REPORT`）。activation 消費端也未檢查 `child_ckrs_run.run_ref` 與 `canonical_report`，手造 receipt 可缺這兩個產生端固定欄位。 | 在 `_verify_manifest` 補同內容報告與其他 `research-report.md`/`answer.md` 的拒絕；在 `_validate_ckrs_binding` 補 `run_ref`、`canonical_report` 必填與型別檢查，並加負測。 |
| P2-2 | P2 | `AMBP/blueprint/02-domain-requirements.md:110`；`AMBP/openspec/changes/build-aes/design.md:184-185`；`README.md:91` | 契約文件仍有舊敘述：blueprint 寫 `SINGLE_LANE_JUSTIFIED`（實作／spec／AC 為 `SINGLE_LANE_JUSTIFIED_REQUIRED`）；design 仍寫 `init(..., goal_key=None)` 預設 derive `SHA256(binding)`，與 `src/aes/round_guard.py:213-223` 的必填 64-hex 相反；doctor 說明數處漏列 `name`／`runtime_dependency_on_pa_ases`。 | 同步 blueprint、design、README 的錯誤碼、必填 goal_key 與 doctor 五欄位 predicate；重新編 AMBP bundle。 |
| P2-3 | P2 | `AMBP/acceptance/cases.tsv:9,30`；`tests/test_round_guard.py:317,388` | AC-29 指向不存在的 `test_default_goal_key_from_binding_blocks_new_mission`；AC-08 指向不存在的 `test_status_reports_rounds_strategies_effects`（實際為 `test_status_reports_rounds_strategies_effects_activations`）。兩 AC 仍標 `PASS_TESTED`，驗收 traceability 失效。 | 將 AC-29 改指 `test_goal_key_required_and_same_key_blocks_changed_binding_alias`（及 alias test），AC-08 改指實際 test node；同步 acceptance 與 bundle。 |
| P2-4 | P2 | `tests/test_cli_and_isolation.py:57-70`；`tests/test_cee.py:492-519`；`tests/test_ckrs_v050_bridge.py:89-135` | 新負測仍有缺口：doctor 未測 `runtime_dependency_on_pa_ases=true`（predicate 在 `src/aes/cli.py:79-85`）；CEE 未測空 `raw_ref`／空 `judge_id`／非 bool `independent_of_maker`（驗證在 `src/aes/cee.py:472-485`）；bridge 未直接測 manifest 路徑逃逸、audit `report_ref` 不符與 brief↔JIT hash 不符。 | 依 F6 清單補上述負測，確保 fail-closed 分支不僅存在程式碼亦被回歸覆蓋。 |

## 備註

- `goal_key` 仍是 caller 宣告的穩定 64-hex，不是由 GoalCard 自動派生；此點已與更新後 REQ-AES-020／CR-AES-014 一致，列為契約邊界而非缺陷。
- CEE 非 synthetic provenance 仍屬 caller-supplied local structural declarations（非密碼學 attestation），`CR-AES-016` 已明示；不影響本次 ACCEPT。
