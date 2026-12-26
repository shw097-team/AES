# L3 並行唯讀審查報告 — AMBP r21（工程收斂／驗證設計）

- **Lane：** `L3-convergence-verification`
- **受審快照：** `AES/AMBP/r21`（`r21_tree_digest=8d6470fa15d183165caaa44b5f5192bc356ba89a2882da373911d94e4b72558b`，演算法與 `MIRROR-SYNC.json` 相同，排除 4 個動態 receipt 檔後 82 files；審查期間主線仍有並行寫入，以下結論以本快照為準）
- **裁決：** **REJECT**（`blocking_for_ambp` 不為空；不可直接宣告為最終可施工定案）
- **Claim ceiling：** `TEST_ENV_ONLY`；`host_authenticity_verified=false`
- **範圍：** 只讀 `AES/AMBP/r21`、研究來源（Owner 政策包研究、工程收斂／鏈路優化 RCA、JIT addendum、policy integration map）與 `AMBP/r20/validation`、`AES/tests/test_ambp_r21_upgrade.py`；未修改受審程式、DAG、政策包或證據，未執行 git。

---

## 一、總體結論

r21 的**來源骨架大致忠實**：29 個 convergence WP + 14 個 policy WP 的 ID、標題、WP 依賴與 G phase，逐項對回兩份 `UPGRADE_BACKLOG.json` 的差異為 0；r21 的 183 REQ / 288 DAG / 387 AC、43 個具名 WP、234 個具名工具、14 decision classes / 14 forbid rules / 4 Owner exception classes / 18 terminology entries 均有對應資料。r20 validator 重跑為 PASS，r20 tree / sources / bundle pins 保持不變；bundle strict compiler 驗證 PASS；intent ledger 與 trusted pins PASS；policy pack JSON Schema 驗證 0 errors；31 個來源原檔與 r21 內嵌副本的 bytes/SHA-256 全部一致。

但**不能據此 ACCEPT 為「完整可執行施工定案」**。本 lane 找到 8 個 blocking findings，主要集中在：(1) G0–G5 階段與 gate DAG 沒有被真正排序且存在 WP-03A 的 G0/G3 直接矛盾；(2) 全部 72 個新 AC 的 oracle 測試檔沒有任何 WP 的 write scope 擁有；(3) 多個 WP 的來源驗收被判到不涵蓋其核心行為的共用 AC，甚至被弱化；(4) full-scope machine contract 出現與 50 個 r21 task 不相容的「131」；(5) r21 validator 的 scope/oracle PASS 是省略 runtime authority path 檢查所得，會遮蔽現行 runtime 的 `AUTHORITY_PATH_NOT_APPROVED`；(6) `IMPLEMENTATION-ENTRY.md` 的 negative harness 自檢命令無法執行；(7) 現有 full pytest raw log 不是全綠（9 個 FAILED）；(8) policy integration map 明定的「每個 gate 必須引用 rule_id + 預設 class_id/verdict」在 r21 gate 產物中完全缺失且未綁定 WP/AC。

---

## 二、BLOCKING FINDINGS

### BLK-01 — G0–G5 未形成正確的階段順序，且 WP-03A 同時被要求屬於 G0 與 G3

**證據**

- `governance/GATE-TASKS.tsv` / `dag.tsv` 的 T282–T287 彼此沒有「前一 gate → 後一 gate」依賴：T283 只依賴 T243/T244/T245/T246/T248/T278，不依賴 T282；T284 不依賴 T282/T283；T285 不依賴 T284；T286 不依賴 T285；T287 也不依賴 T286。T288 只確認六 gate 都會被等待，不能防止後段 gate 在早段 gate 尚未 PASS 前先 PASS。`validate_r21.py` 只檢查 T288 依賴六 gate、且 43 個 WP task 是六 gate 的直接依賴，**沒有檢查 gate 序或 WP phase 順序**。
- `sources.json#REQ-AES-165`、`WORKSTREAMS.tsv#R21-06`、`IMPLEMENTATION-ENTRY.md` 的 G0 列，均把 **WP-03A（T253）** 列為 G0 必做；但 `governance/WP-COVERAGE.tsv` 給 WP-03A 的 `g_phase=G3`，T253 依賴 T245（G1），且只被 T285（GATE-G3）直接收納，T282（GATE-G0）不依賴 T253。若照 GATE-G0 或 DAG 施工，G0 無法包含 WP-03A；若照文件要求，G0 被 G1 依賴阻塞，形成不可同時滿足的順序矛盾。
- `WP-05B`（T265）的 `g_phase=G4`，但它是 GATE-G5 的直接依賴、`IMPLEMENTATION-ENTRY.md` 也把 T265 放在 G5 列；同一 WP 的 phase 與 gate 歸屬不一致。
- `IMPLEMENTATION-ENTRY.md` 的 G4 列也漏列 T263（GATE-G4 實際依賴 T263），而 G2 列已列 T263；跨階段 WP 的掛接方式沒有統一。

**影響：** 不滿足本 lane 的「依 G0–G5 正確排序」與「DAG/gates 無衝突」要求；以 gate receipt 為準的執行器可提前產生後段 gate PASS，或卡在 WP-03A 的循環式驗收定義。  
**必要修補：** 二選一釐清 WP-03A 階段（建議保留來源 Wave 3/G3，修正 REQ-165、R21-06 與 runbook 的 G0 列），並為 T283→T282、T284→T283、T285→T284、T286→T285、T287→T286 加上明確 gate 順序依賴（或將順序做成 validator 的 fail-closed predicate）；對 `G0;G5`、`G1;G5`、`G0;G2;G4` 等多階段 WP 補上逐階段驗收錨點，同步 WP-05B phase 與 gate 歸屬。

### BLK-02 — 72 個新 AC 的 oracle 測試檔沒有被任何 WP 的 write scope 擁有

**證據**

- `full_scope/oracle-lock.json` 的 72 個 cases 全部指向 `tests/test_ambp_r21_construction.py::test_ac_aes_316` … `test_ac_aes_387`；`acceptance/cases.tsv` 與 `sources.json#acceptance_cases` 的 72 個新 AC `verification` 也全部指向同一個檔案。
- 現行 `AES/tests` **沒有** `test_ambp_r21_construction.py`；只有 baseline 自檢用的 `tests/test_ambp_r21_upgrade.py`（6 tests，對應 r21 validator / r20  immutability / WP coverage / policy schema / tool registry / mutant catalog，不是 72 個 oracle node）。
- 檢查 T239–T281 全部 122 個 `write_scope` 條目，無任何一項包含 `tests/test_ambp_r21_construction.py`；`dag.tsv` 的 43 個 WP 各自測試檔是 `test_current_truth.py`、`test_policy_decision_chain.py` 等，並未擁有 oracle-lock 裡的這個共用檔。
- `IMPLEMENTATION-ENTRY.md` 的施工 loop 要求「依 assigned write scope」施工，因此在不越權寫入的前提下，43 個 WP 完成後仍不會產生這 72 個 oracle node；`oracle-lock` 沒有可執行的 test owner。

**影響：** 全量驗收 oracle 的 72 個新增節點 dangling；G5 的 `oracle-lock`／fresh full-scope 驗收不具可達性。  
**必要修補：** 把 `tests/test_ambp_r21_construction.py` 明確指派給一個具名 WP/task 的 `write_scope`（或把 72 個 test node 拆到各 WP 的測試檔並同步重生成 `oracle-lock.json`、`sources.json`、`acceptance/cases.tsv`、`TRACEABILITY.tsv`），再以 negative test 驗證「oracle 指向不存在的 test node 必須 fail-closed」。

### BLK-03 — WP 的來源驗收被共用 AC 漏接，且 WP-05B 等驗收被實質弱化

**證據**

- 43 個 WP 只映射到 13 組三相 AC triplet；同組多個 WP 共享完全相同的三條 AC。`CR-REGISTER.tsv` 雖然保留了來源 WP 的完整 `acceptance` 文字，但 `WP-COVERAGE.tsv#acceptance_cases`、`oracle-lock.json` 與 `IMPLEMENTATION-ENTRY.md` 的施工步驟 2 只綁「three ACs」，沒有為 CR `acceptance` 建立 test node。
- 具體漏接例子：
  - **WP-03A（chore lane/post-closeout fence）** 只綁 `AC-AES-331/332/333`；三條 AC 均在談 G0 清單、CI/release gate 與 convergence/hygiene，完全沒有 PRODUCT_CHANGE/EVIDENCE_REBUILD/NON_SHIPPED_CHORE 分類、closeout 後不升版、新 goal 需授權 receipt 等驗收。
  - **WP-05A（三地矩陣）** 只綁 `AC-AES-331/332/333`；沒有 VM/Hermes/PC 矩陣、不可達站標 `NOT_VERIFIED`、LKG rollback dry-run、同缺陷不得被版本升號隱藏等驗收。
  - **WP-06A（private eval）** 只綁 `AC-AES-382/383/384`；這三條是 r21 validator／negative harness／independent review，完全不含 `pass^k`、false-completion、語義 mutant、置信區間、20–50 私有任務或相同凍結任務集比對。
  - **WP-PP-09（host PEP）** 綁 `AC-AES-364/365/366`，不含 host_capabilities、hook crash/timeout deny、emitted-call capture、post-effect verification；**WP-PP-12（policy explain/plain language）** 同樣綁這三條，沒有 CLI explain、拒絕碼、4 例外卡片、白話摘要；**WP-PP-13（紅隊 12+ 類與 differential）** 綁 `AC-AES-382/383/384`，不含 red-team case verdicts、Cedar/OPA differential 邊界。
  - **WP-05B**：`CR-REGISTER.tsv` 的來源 acceptance 明列「no-codex 環境完成 read-only plan + doctor + sample loop、adapter conformance 通過 Codex 與第二宿主、host receipt 記 adapter/version 而非 binary path」；但 `AC-AES-360` 只要求「無 Codex 執行檔環境回報 UNKNOWN/HOST_NOT_ENFORCEABLE 而非硬編路徑」——只是回報 UNKNOWN，即可滿足較弱 AC，實質降低 WP-05B 的成功門檻。
  - **WP-04A/04C/04D/00B/00C** 的凍結 A/B protocol/seed/task set、duplicate-body 單存條件與 operator-fed ratio、paired token/wall/quality/fidelity 量測、S0/S2/S3 replay 與公式/source hash、兩次 wrapper payload digest 相同與 out unwritable 前置失敗等來源 acceptance，均未在 assigned AC 中完整重述或建立獨立 test node。

**影響：** 只驗 72 個 AC 即可讓多個 WP 被標為 `IMPLEMENTED_TESTED`，但其實作行為未被 oracle 驗收；直接違反「全量、不縮範圍、防降級、需求覆蓋」的任務要求。  
**必要修補：** 為每個 WP 的來源 acceptance 建立可執行且可反向映射的 AC/test node（允許一條 AC 拆多 test node，但不可只靠共用 triplet）；將上述漏接與弱化條文補回 `acceptance/cases.tsv`、`WP-COVERAGE.tsv#acceptance_cases`、`CR-REGISTER.tsv` 與 `oracle-lock.json`，並用 negative test 檢查「WP acceptance 無對應 test node / AC 比來源弱」必須失敗。

### BLK-04 — Full-implementation machine contract 含錯誤的「131」task/count

**證據**

- `full_scope/FULL-IMPLEMENTATION-CONTRACT.json#completion_predicate` 寫 `all_131_r21_dag_tasks_or_wp_gates_done: true`。
- 同一檔 `required_r21_task_ids` 只有 T239–T281 共 43 個 WP task，`required_gate_task_ids` 為 T282–T287 共 6 個，`final_task_id` 為 T288 共 1 個，總計 **50** 個 r21 task；`evidence/R21-CLOSURE-RECEIPT.json#new_dag=50`、`counts.dag=288` 亦與 50 一致。全樹與 r21 文件中沒有對「131」的定義或來源。
- `validate_r21.py` 只檢查 `all_43_wps_status`、`all_six_gates_pass`、`fresh_independent_review_blocking`，不檢查這個 131 predicate key，因此 PASS 收據遮蔽了此不一致。

**影響：** machine completion predicate 與 `required_r21_task_ids` 互相矛盾，為典型的未量測／過期數字；任何真的讀取該 predicate 的自動化 runner 會得到不可滿足或語義錯誤的 closure 條件。  
**必要修補：** 移除 131 並改成可從 `required_r21_task_ids`＋`required_gate_task_ids`＋`final_task_id` 推導的 50-node 全量 predicate，加入 validator 與 negative mutant。

### BLK-05 — r21 validator 的 scope/oracle PASS 繞過了 runtime 的 authority-path 檢查，且 GAP-004 的修復沒有 WP write scope

**證據**

- `validation/validate_r21.py` 第 12 段呼叫 `full_scope.validate_scope_contract(scope)`，**沒有傳 `root=repo`**。實測同一份 `full_scope/scope.json` 傳 `root=AES` 時，回傳 `['AUTHORITY_PATH_NOT_APPROVED']`；不傳 root 時回 `[]`。這是因為現行 `full_scope._is_governance_ref()` 的 allowlist 沒有 `AMBP/r21/OWNER-AUTHORIZATION-2026-12-27.md`。
- validator 另外只比對 `scope.owner_authority_sha256` 與固定 `r21/OWNER-AUTHORIZATION...` 的 SHA，沒有要求 `scope.owner_authority_ref` 必須指向該檔；`validate_scope_contract` 在 `root=None` 時也完全不解析 `owner_authority_ref`／`source_manifest_ref`。因此把 `owner_authority_ref` 或 `source_manifest_ref` 改成另一個檔名（保留 sha 欄位）仍會被 `validate_r21.py` 判 PASS；negative harness 亦無此類 mutation。
- `GAP-R21-004` 承認「Current AES full_scope/runtime whitelist predates r21; construction WP-00D/WP-05A must add additive r21 support」，但 WP-00D（T242）的 write scope 是 `.github/workflows/validate.yml; scripts/release_gate_r16.py; src/aes/release_gate_r16.py; tests/test_r21_ci_release_gate.py`，WP-05A（T264）是 `scripts/three_site_matrix.py; evidence/r21/three-site-matrix.json; tests/test_three_site_matrix.py`；**沒有任何 WP write scope 包含 `AES/src/aes/full_scope.py` 或 authority allowlist 所在檔**。GAP 被指派給沒有權限修改的 WP。

**影響：** `R21-SELF-CHECK`／`R21-AUDIT-REPORT` 的「scope/oracle PASS」不是 runtime 等價的 scope validation；r21 scope 目前無法通過真正的 `full_scope.validate_scope_contract(..., root=...)`，而 GAP-004 在既有 43 WP write scope 下也無法被修好。  
**必要修補：** 要麼把 `full_scope.py`／allowlist 的 additive 擴充明確納入某個 WP 的 write scope 與驗收（例如 WP-00D/05A 的新 task scope），並以 `root=repo` 重跑 scope validator；要麼在 r21 closure/claim 中把此項標成真正 blocker 而非 PASS。另加 mutation：改 `owner_authority_ref`／`source_manifest_ref` 為錯誤路徑必須拒絕。

### BLK-06 — `IMPLEMENTATION-ENTRY.md` 的 negative harness 自檢命令不能執行

**證據**

- `IMPLEMENTATION-ENTRY.md` 的 self-verification 區塊第 46 行：
  `python -B AMBP\r21\validation\validate_r21_negative.py --root .`
- 實際執行回傳：`usage: validate_r21_negative.py [-h] [--out OUT]`、`error: unrecognized arguments: --root .`（exit 2）。該腳本只接受 `--out`，不接受 `--root`。

**影響：** runbook 的第一段自動自檢流程即失敗，不符合「可直接進入施工」與「適合無人值守高自動化」的命令契約。  
**必要修補：** 從文件移除 `--root .`（harness 以自身 `__file__` 解析 REPO），或給腳本增加 `--root` 並在隔離 copy 測試；把修正後的命令實跑並保存 raw receipt。

### BLK-07 — 全量 pytest 尚未全綠，且 audit report 對 full pytest 過度宣稱

**證據**

- 現有 raw log `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/pytest-aes-full.txt`（完成至 100% 並有 `short test summary info`）列出 **9 個 FAILED**：
  - `tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_integrated`（`FSOC:ANCHOR:ANCHOR_CANDIDATE_MISMATCH`、`FSOC:ANCHOR:ANCHOR_PYCACHE_PRESENT`、`FSOC:SUBJECT_TREE_DIGEST_MISMATCH`）
  - `tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_fail_closed`
  - `tests/test_ambp_r10_upgrade.py::test_r10_dop_and_no_hold`
  - `tests/test_ambp_r11_upgrade.py::test_loop_audit_is_structural_only`
  - `tests/test_ambp_r12_upgrade.py::test_r12_external_trust_anchor_rejects_reseal_tamper`（`ANCHOR_PYCACHE_PRESENT`；此單項可能由測試/審查過程的 `__pycache__` 觸發，**不列為核心產品缺陷證據**，其餘 6 項 subject/anchor digest 失敗不受此影響）
  - `tests/test_ambp_r12_upgrade.py::test_r12_anchor_root_mode_explicit_and_no_marker_fallback`（`ANCHOR_CANDIDATE_MISMATCH`、`SUBJECT_TREE_DIGEST_MISMATCH`）
  - `tests/test_ambp_r12_upgrade.py::test_r12_loop_audit_recomputes_subject_and_snapshot_rows`
  - 另 2 個 `tests/test_vnext_pa_integration.py` 的 ACL/sandbox 權限失敗（`AES_VERIFY_GRANT_UNTRUSTED`，訊息指向 `CodexSandboxUsers` 具寫入權限）。
- 至少 6 個失敗可由 r21 baseline 直接解釋：`full_scope._subject_from_root()` 會納入新增的 `AMBP/r21/**`，而 runtime 仍維持 r20 的 1.1.2 / r20 anchor，導致 r20 anchored loop-audit 的 subject tree digest 與 r21 新樹不符；這是「加入 additive r21 baseline」與舊 r20 anchor/subject digest 之間的實際整合回歸。
- `evidence/R21-AUDIT-REPORT.md` 卻在「整合/升級回歸」列寫「full pytest suite」並把證據指向「pytest log」；在快照中該 log 是上述失敗 log，且 r21 tree 內沒有內嵌 pytest raw receipt。`R21-SELF-CHECK.json` 只跑 6 個 targeted baseline tests（本 lane 重跑 `pytest -q ... tests/test_ambp_r21_upgrade.py` 為 6 passed），不能替代 full suite。

**影響：** 「整合/升級回歸全綠」與「所有 r20/AES 測試全綠」的宣稱不成立；在 G5 前，full pytest 仍是未通過狀態。  
**必要修補：** 先釐清並處理 r21 additive tree 與 r20 external anchor 的 subject digest 衝突（不可覆寫 r20 歷史 anchor；需以 additive 方式處理或明確列為正式 blocker/前置 WP），清理 `__pycache__` 等環境污染，處理 ACL 測試環境；修正 audit report 的證據路徑與收據，並在真正 green 後保存 raw pytest log 與摘要，不得在 FAIL 狀態下寫 full suite PASS。

### BLK-08 — Policy integration map 的 gate-level policy binding 完全缺失

**證據**

- 來源 `deliverables/aes-owner-policy-pack-2026-12-26/INTEGRATION_MAP.md` §6.1 明列下一版 AMBP 最低要求：**「AMBP 編制器：每道 gate 必須引用 `rule_id` + 預設答案（`class_id/verdict`）；缺 → fail-closed 不編入」**；同 §2 也要求 L1 AMBP gate defaults。
- r21 的 `governance/GATE-TASKS.tsv` 只有 `task_id, kind, depends_on, owner_repo, owner, status, implementation_status`；T282–T288 沒有任何 `rule_id`、`class_id`、`default_verdict` 或 policy ref。`dag.tsv`、`WP-COVERAGE.tsv`、`CR-REGISTER.tsv`、`policy/POLICY-CROSSWALK.tsv` 也沒有 gate-level policy binding 欄位或對應 AC。
- `AES_CHECK_SPEC_V1.policy_digest` 的合成定義（`SHA256(policy_pack_digest ‖ routing ‖ oracle ‖ severity policy digests)`）只出現在衝突裁決 C-08／來源文件，未被任何 WP 的 acceptance_cases、dag expected 或 oracle-lock 綁定；`PolicyBundleV1` 也只在 REQ-170/C-09 名稱層面出現，無 `PolicyBundleV1` 的產物／schema／WP test node。

**影響：** policy pack v1.0 雖已 admitted，但「政策如何綁到 AMBP gate」這個 integration map 的明確最低要求沒有進入 r21 gate 結構與驗收；施工後可能出現 policy runtime 存在、但 AMBP gate 本身不引用任何 policy default 的斷鏈。  
**必要修補：** 在 gate model（GATE-TASKS 或新 additive gate contract）加入必填 `policy_rule_id`、`decision_class_id`、`default_verdict` 與對應 digest binding，並在 `validate_r21.py` fail-closed；指定 WP-PP-02/03/12 或新 gate policy WP 的 AC/test node，並補 `AES_CHECK_SPEC_V1` 合成 policy_digest 的 schema/negative tests。

---

## 三、NON_BLOCKING FINDINGS

1. **NB-01 — 決策記錄少了 12 errata / 11 root causes 的逐條明細。** `governance/R21-DECISION-RECORDS.json` 只有 `errata_count: 12`、`root_cause_count: 11`，沒有 12 條 errata 與 11 條 root cause 的條目、採納 WP 或 adoption location；`AC-AES-328` 要求「逐條列出…12 errata 與 11 root causes 的採納位置」。validator 只比對兩個計數，未比對條目。建議把來源 `RCA_MATRIX.json` 的條目 ID/摘要/採納位置嵌入 decision records，並加入 negative mutation。
2. **NB-02 — Validator / negative harness 的檢查盲點。** 66 個 mutants 的核心集合良好，但未覆蓋：(a) `GATE-TASKS.tsv` 的 `depends_on` 與 `dag.tsv` gate deps 不一致（實測 validator 完全不比較 `gate_rows` 的依賴）；(b) `owner_authority_ref`/`source_manifest_ref` 路徑被替換（validator 只在無 root 模式呼叫 `validate_scope_contract`，會放行）；(c) `completion_predicate.all_131...`；(d) `R21-NEGATIVE-TESTS.json` 缺失或非 PASS（不在 required payload，也不是 validator 條件）；(e) `WP-COVERAGE.acceptance_cases` 指向不存在 AC 或 CR/WP/DAG 欄位不一致；(f) `oracle-lock` test_node 指向不存在 test 檔或 test method；(g) errata/root cause 條目。建議將以上加入 negative mutations 並在 validator 建立 fail-closed 斷言。
3. **NB-03 — 需求來源反向映射粒度過粗。** `TRACEABILITY.tsv` 的 24 個新 REQ 全部共用相同的 5 個泛用 `source_refs`（兩個 HANDOFF、兩個 UPGRADE_BACKLOG、OWNER-AUTHORIZATION），沒有逐條指定兩份研究成果中對應的 WP/issue/section；`WORKSTREAMS.tsv` 的 R21 rows 多數只列單一代表性 task（例如 R21-06=`T239`，未列 T253/T268/T279；與同 REQ 的 `TRACEABILITY.tsv` task 集合不一致）。另外 `R21-SOURCE-MANIFEST` 的 31 個來源原檔 hash 與實檔一致（本 lane 實測 0 missing / 0 mismatch），但 validator 未驗原檔是否存在與 hash 相等；目前資料本身通過。
4. **NB-04 — Gate acceptance 欄位與相依 WP 的 AC 集合不完全一致。** 72 個新 AC 中只有 54 個出現在 gate/final 的 `acceptance` 欄位；其餘 18 個（AC-319..324、361..366、370..375）只存在於 WP task 的 `acceptance` 欄位。若 gate runner 以 `dependency task DONE` 遞迴檢查 task acceptance，尚可成立；但目前契約/validator 未明確要求這條遞迴，且 `GATE-G0` 也漏列 T253 的 AC 群，建議在 gate row 明確記錄 `acceptance = union(dep wp task acceptance)` 並由 validator 檢查，避免 gate 收據遺漏。
5. **NB-05 — `R21-AUDIT-REPORT` 的證據可定位性不足（部分與 BLK-07 重疊）。** 例如「整合/升級回歸」只寫「r20 pin receipt, pytest log」，未列檔名、SHA-256 或 raw receipt 位置；r21 tree 的 `evidence/` 也沒有該 pytest log。建議 audit report 每一列都指向 r21 內可驗證的 receipt 路徑與 digest，或明確標 `EXTERNAL_EVIDENCE`。
6. **NB-06 — Policy schema 的封閉性註解與 `if` 子 schema 不完全相符。** 頂層 title 宣稱「additionalProperties:false at every object level」，但 `$defs.decision_class.allOf[0].if` 物件未設 `additionalProperties:false`。實務上 JSON Schema 的 `if` 僅作 condition、不使未知欄位放行（`jsonschema` 對 admitted pack 0 errors），故列為描述/結構衛生項目而非 blocking；若要名副其實，補上 `additionalProperties:false` 或修正 title。
7. **NB-07 — 目前 validator 是「admission baseline self-check」不是「施工全量驗收」。** `R21-SELF-CHECK.json` 從未執行 43 WP 的實作測試或 72 個 oracle test nodes；它只驗 baseline metadata/digests。這點與 `GAP-R21-001` 的 `NOT_STARTED` 聲明一致，應避免任何後續摘要把它讀成 WP 已實作或已測試。建議在 receipt 的 `checks` 中明列 `not_run_product_wp_acceptance=true`。

---

## 四、正向查核結果（本 lane 實測或逐檔核對）

- **WP 來源保真：** 29 個 convergence WP（含 WP-JH-01/JF-01/JS-01）與 14 個 policy WP 的 ID、標題、`depends_on_wp`、來源類別及 policy `g_phase`，與來源 convergence/policy `UPGRADE_BACKLOG.json` 對照 **0 diffs**；CR-REGISTER 的 `acceptance` 文字與來源 acceptance 字串對照 **0 diffs**（但見 BLK-03 的 AC/test 綁定缺口）。
- **DAG 基本健全性：** 288 個 task ID 唯一、T239–T288 無缺口、無 unknown dependency、無 cycle；43 個 WP task 全部可回溯到 T288；六 gate 與 T288 的依賴表在 `dag.tsv` 與 `GATE-TASKS.tsv` 之間目前一致（只缺 gate-to-gate 順序，見 BLK-01）。
- **r20 保留：** `validate_r20.py` 重跑 PASS；r20 tree digest `988ba7...`、sources SHA `2cba42...`、bundle `c9447b...` 與 r20 validator 的 159/238/315/59-file pins 一致；r19 immutability negative 亦被 harness 覆蓋。
- **Validator / policy / bundle / intent：**
  - `validate_r21.py --root .` 於快照輸出 `ok=true/status=PASS/errors=[]`，`r21_tree_digest=8d6470...`、`receipt_digest=4962a64e...`（但其 scope 檢查有 BLK-05 bypass；此 PASS 不能作為最終 ACCEPT）。
  - `policy_pack.v1.0.admitted.json` 通過 `policy_pack.schema.json` 封閉 schema（jsonschema 0 errors）；status/effective/version、14 classes、14 forbids、4 exception classes、18 terminology、hard caps 全 null、`values_adopted=false` 與 `R21-POLICY-ADMISSION` digest 一致；v0.2 draft 到 v1.0 admitted 僅 status/version/effective/authority basis/status note 變更，沒有降級 schema。
  - `compiler_v1.validate_bundle_v1(..., require_intent=True)` PASS：6 members、288 DAG tasks、intent_status=`VERIFIED_INTENT_BOUND`；`verify_bundle` SHA/content digest 一致；intent ledger 以 `TRUSTED-PINS.json` 驗證 PASS（ledger digest `023ac76a...`）。
  - `R21-NEGATIVE-TESTS.json` 記錄 66/66 rejected、`ok=true`；腳本 catalog 為 66 個 mutant、唯一名稱，與收據一致。本 lane 抽核了 validator 的檢查邏輯與 `--root .` 命令錯誤，未另行改寫收據。
  - `tests/test_ambp_r21_upgrade.py` 執行 **6 passed**（targeted baseline tests only）。
  - 31 個 `R21-SOURCE-MANIFEST` 來源的原檔存在且 SHA-256 與 manifest 一致（0 missing / 0 mismatch）；234 個 tools = r20 229 保留 + 5 policy differential/candidate tools，titles/dispositions 與 r21 negative registry 宣稱一致（本 lane 讀取 `TOOLCHAIN-REGISTRY.json` 與 `TOOL-COVERAGE.md`）。
- **Link optimization 覆蓋（設計層面）：** 模型（WP-04A：真實 catalog + isolated A/B，不得先砍 router）、工具（WP-04B：help/example/error catalog）、證據（WP-04C：CKRS U1/bridge 單通道 + consumer receipt）、上下文（WP-04D：lane slice + compact return + fidelity）、治理（WP-04E：單一 loop-step wrapper，不新增 runtime）、入口（WP-00A：generated CURRENT + quiescence fence）、宿主（WP-05B：host-neutral adapter/no-Codex conformance）均有具名 WP、write scope、量測欄位與 rollback/feature-flag；沒有發現新增第四 runtime/scheduler/daemon/registry 的設計。**限制：** 這些設計在 AC 層面的量測/驗收綁定不完整（BLK-03），所以「可量測」仍只是 CR/來源文字層面，尚未成為 gate 可執行 oracle。

---

## 五、裁決與結案條件

**Verdict：REJECT（blocking findings 未歸零）。**

在修正下列項目並重新產生一致快照、validator PASS、negative harness PASS、G5 fresh independent review 之前，不可宣告 r21 為最終可施工定案，也不可宣稱 full pytest 全綠或 WP 驗收可全量閉環：

1. 修正 BLK-01 gate 順序與 WP-03A/WP-05B phase 矛盾；
2. 修正 BLK-02 72 個 oracle test node 無 owner；
3. 修正 BLK-03 WP-specific acceptance 漏接/弱化；
4. 修正 BLK-04 131 predicate；
5. 修正 BLK-05 runtime scope validator/allowlist 與 GAP-004 無 write scope；
6. 修正 BLK-06 runbook negative command；
7. 釐清並修正 BLK-07 full pytest 9 failures 與 audit 過度宣稱；
8. 補齊 BLK-08 gate-level policy binding / AES_CHECK_SPEC policy_digest。

本報告只提出審查裁決與必要修補；依 lane 約束未修改任何受審檔案、未執行 git、未實作 WP。
