# AMBP/r16 獨立破壞性完整性／驗證器審查報告

- **Lane：** `audit-integrity`（獨立唯讀 canonical；唯一寫入本 lane）
- **受審倉庫：** `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17ws\AES`
- **Branch / HEAD：** `ambp-r17-20261225` / `60b2c77ecf85f073ab040874a1aa57e198419e95`
- **受審主體：** `AMBP/r16`，特別是 `validation/validate_r16.py`
- **Claim ceiling：** `TEST_ENV_ONLY`；`host_authenticity_verified=false`
- **總結：** **REJECT_WITH_BLOCKERS** — **blocking 15 件、non-blocking 5 件**
- **新 mutation probe：** **23 個**（另 2 個控制探針：baseline PASS、drop-member REJECT）；其中 **22 個被 r16 validator false-green PASS、1 個被拒**
- **完整機器可讀結果：** `findings.json`；逐探針輸出：`probe_results.json`、`conflict_probe.json`、`blocker_probe.json`

> 本報告只宣稱實際執行過的探針與命令。未執行之 mutation 不列為「已通過」；`tool_coverage`、`native_e2e`、`unattended`、`feasibility` 本輪僅確認 baseline 呼叫或 PASS，未做本軸新突變，殘餘風險見末節。

---

## 1. 執行摘要

`validate_r16.py` 的 baseline 自檢確實 PASS（exit 0、0 errors、`receipt_digest=65f015f362903f1fd18ddc67baa4f40b6791780c14ba9203805416fd254be024`），其內建 21 個 negative mutants 也全部被拒（exit 0、`receipt 899c6f42212f09d1ceeaa1f5f8d66562961db30c13ec8300cb9dd5b5a37ed885`）。既有檢查對 **bundle 缺 member、bundle digest 錯、scope_state HOLD、legacy text 改寫、planned AC 冒充 PASS、mixed child scope、broad scope、composite owner、missing owner_repo、multi-owner planned test、CR owner 錯** 等有效。

但本次以**完整 temp workspace 副本**構造 23 個**有別於內建清單**的新 mutation 後，發現信任鏈仍有系統性 false-green：

1. **Bundle 身分欄位與六 payload 未被外部綁定**：改 `target_ref/scope_ref/mission_id/base_ref/acceptance_ref` 或替換 `pack01` 內容，只要重算 `bundle.json` 內 SHA／digest 即 PASS。
2. **SOURCE-MANIFEST 只被當作檔名／檔案 SHA 錨，條目從未逐檔驗證**：`SOURCE_MANIFEST` 常數在碼內定義但未使用；改 manifest 列出的 evidence 內容 PASS；改 manifest 條目 SHA 後重封 scope/oracle 亦 PASS。
3. **Owner intent anchor 可自洽偽造**：同步改 `O-CUR-01` quote、provenance、source turn、anchor file SHA 與 `intent_ledger.evidence_sha256` 即 PASS；`required_locators` 仍留舊值也未被抓。
4. **Attachments 完全未驗**：把來源 attachment 的 `sha256` 改全零、`bytes` 改 1 仍 PASS。
5. **Oracle/scope/full-scope 鏈未閉合**：改 oracle `test_node` 並重算 digest PASS；把兩個 outcome 的 AC 對調並重封 scope+oracle PASS；改 `full_scope_spec.json` 的 statement/test_node PASS。
6. **Acceptance / traceability 交付物可漂移**：`TRACEABILITY.tsv` 整列內容改成 forged 仍 PASS；`acceptance/cases.tsv` 與 `sources.acceptance_cases` 的 expected/verification 可改成 forged planned／非 planned 仍 PASS。
7. **Status / legacy / workstreams / conflict / blocker**：additive REQ 可改 `PASS_TESTED`；r14 snapshot 與其 manifest 可一起改；`WORKSTREAMS.tsv` 可截成 0 列；`C01` conflict turn 可刪；legacy CR `linked_reqs=9999` 仍 PASS。

---

## 2. Main 六項初步發現之獨立重現

所有重現均在完整 temp workspace 副本執行（不是直接以 `--root canonical --r16-dir temp`，以避免 scope authority 仍讀 canonical 的 cross-tree artifact）。

| Main 初步發現 | 獨立結果 | 探針 | 證據 |
|---|---|---|---|
| bundle `target_ref`/`scope_ref` 注入並重算 digest | **CONFIRMED false-green** | `bundle_target_scope_ref_inject_reseal` | exit 0、0 errors；`refs/heads/FORGED-TARGET`／`scope:forged-scope` 被接受 |
| manifest 有列的 evidence 檔改內容 | **CONFIRMED false-green** | `source_manifest_listed_evidence_tamper` | exit 0、0 errors；`INTENT-RCA-REPORT.md` SHA `ff8dfd...`→`1986fc...`，manifest 列值仍為舊 SHA |
| anchor provenance 與 source turn 同步改且更新 ledger sha | **CONFIRMED false-green** | `anchor_forged_quote_turn_ledger_sync` | exit 0、0 errors；`O-CUR-01` quote 被偽造，ledger SHA 更新，`required_locators` 保留舊 locator 仍未報錯 |
| attachments sha/bytes 改 | **CONFIRMED false-green** | `attachments_sha_bytes_tamper` | exit 0、0 errors；首筆 `bytes 818769→1`、`sha256→0*64` |
| oracle-lock `test_node` 改並重算 digest | **CONFIRMED false-green** | `oracle_test_node_change_reseal` | exit 0、0 errors；`AC-AES-229` test_node 改為 `v1/tests/test_totally_forged_oracle.py` |
| source manifest 條目 sha 改 | **有條件確認（重要差異）** | `source_manifest_row_sha_only_no_reseal` / `source_manifest_row_sha_reseal` | **只改 manifest 條目 SHA、不重封**：exit 1 被拒（`AUTHORITY_SHA_MISMATCH`）。**連同 scope.source_manifest_sha256 + scope digest + oracle digest 重封**：exit 0 PASS。根因仍是「manifest 條目從未逐檔比對」 |

> 誠實註記：Main 第 6 項若只改 manifest 列 SHA，在完整副本中並非直接 PASS；需連動重封 scope/oracle。報告仍將其列為 blocking（R16-AUD-03），因為真正的 member-hash 驗證不存在，重封後即 false-green；修補時應加 `SOURCE_MANIFEST_MEMBER_HASH_MISMATCH` 等 named errors，而不能只依賴 manifest 檔本身的 `AUTHORITY_SHA_MISMATCH`。

---

## 3. 邊界、方法與基線證據

### 3.1 可寫邊界與 canonical 不變性

- 唯一寫入目錄：`C:\Projects\Agent_Workspace\AES_Workspace\research\aes-ambp-r17-upgrade-2026-12-25\lanes\audit-integrity\`
- 所有 copy、mutation、輸出、暫存皆在 `...\lanes\audit-integrity\_work\` 下；canonical 僅讀取。
- 12 個受審關鍵 canonical 檔 SHA 前後完全一致（`changed: []`）；baseline validator 重跑 exit 0，`receipt_digest` 不變。
- 審查期間觀察到 Main 併行在 canonical 加入 `AMBP/r17/` 與 `src/aes/full_scope.py` 的 r17 governance allowlist WIP（`git status` 顯示 M/??）；**非本 lane 寫入**。本 lane 僅對 `AMBP/r16` 做驗證與 temp mutation。

### 3.2 實際執行命令與退出碼

| 命令 | 退出碼 | 摘要 |
|---|---:|---|
| `python -B AMBP/r16/validation/validate_r16.py --root .`（canonical，cwd=AES repo） | 0 | `ok=true`、`status=PASS`、0 errors、receipt `65f015f3...` |
| `TEMP=<lane>\_work\tmp; TMP=<lane>\_work\tmp; python -B AMBP/r16/validation/validate_r16.py --root <canonical> --negative-tests` | 0 | 內建 21/21 rejected、receipt `899c6f42...` |
| `python -B -u run_probes.py`（cwd=lane） | 0 | 23 個 probe entries（1 baseline + 1 drop control + 21 novel）；輸出 `probe_results.json` |
| inline `run_probes` import：`conflict_turn_C01_deleted` | 0 | validator subprocess exit 0、`ok=true`、0 errors |
| inline `run_probes` import：`legacy_cr_unknown_req_link` | 0 | validator subprocess exit 0、`ok=true`、0 errors |
| canonical 前後 SHA 比較 + baseline 重跑 | 0 | `changed: []`；baseline `PASS`；receipt 仍 `65f015f3...` |

### 3.3 探針設計

- 使用 **完整 temp workspace**：每次複製 `r17ws\AES` 與 sibling `AES-PA-ASES`/`AES-CKRS` 的必要檔，以及 workspace `source/`/`research/` 被 `source_refs` 引用的檔案；使 `workspace_root = repo.parents[2]` 的參照可在副本內解析。
- 避免 `--r16-dir` cross-tree artifact：`validate_r16.py` 的 `_scope_oracle` 以 `root=repo` 驗 scope authority，若只改 temp r16 而 root 指向 canonical，authority 可能仍讀 canonical。本 lane 全部用完整副本 `--root <temp_repo>`。
- 所有 mutation 均只在本 lane 的 `_work`；每個 probe 完成後刪除 temp copy。

### 3.4 基線正向證據（positive evidence）

- 結構計數：`156 REQ / 235 DAG / 306 AC / 156 trace`；78 個新增 AC 全為 `PLANNED_FOR_CONSTRUCTION`。
- scope/oracle：26 new outcomes + 130 inherited outcomes；78 oracle cases；scope contract 與 oracle contract 初始結構驗證 PASS。
- tool/governance：tools 229、ADR 30、mandatory consumed 8、R16 CR 26、legacy CR 20；baseline `native_e2e_ok=true`、`unattended_ok=true`。
- 內建負測 21/21 被拒，包含 composite owner、missing owner_repo、mixed child scope、broad scope、orphan/multi-owner planned test、CR owner mismatch 等。
- 控制探針：`bundle_drop_member_control` exit 1，errors：
  - `bundle:BUNDLE_MEMBER_MISSING:packs/03-architecture-contracts.md`
  - `bundle:BUNDLE_UNEXPECTED_OR_MISSING_FILE`
- 控制探針：`source_manifest_row_sha_only_no_reseal` exit 1，error：
  - `scope_oracle_contract:full_scope.validate_scope_contract(root=repo)AUTHORITY_SHA_MISMATCH`
- baseline `pack01..04` 與 `blueprint/01..04` SHA 皆相等（正向），但這個相等在突變後未被 validator 強制（見 R16-AUD-02）。
- attachments baseline 解析：31 筆中 21 筆 literal path 解到且 bytes/SHA 相符；另 10 筆 AI 教程 literal name 少了 `資料庫/` 前綴，但實際檔案在 `source/資料庫/AI教程_1208/`，10/10 以 relocated path 解到且 bytes/SHA 相符（列 R16-AUD-N05）。

---

## 4. Blocking findings（15）

以下每件均可由 `findings.json` 讀到完整 probe details；行號為 `AMBP/r16/validation/validate_r16.py`。

### R16-AUD-01｜Bundle 身分／參照欄位未與 sources 綁定（blocking）

- **分類：** destructive gap / integration regression / drift / governance
- **碼因：** `_bundle_check` L110-120 只驗欄位非空、schema_version、scope_state、revision；未比對 `sources.json` 的 `mission_id/base_ref/target_ref/acceptance_ref/scope_ref`。digest 可於改寫後重算（L154-159）。
- **探針證據：**
  - `bundle_target_scope_ref_inject_reseal`：`target_ref=refs/heads/FORGED-TARGET`、`scope_ref=scope:forged-scope`、重算 digest → exit 0、0 errors。
  - `bundle_other_metadata_reseal`：`mission_id=EVIL`、`base_ref=bundle-digest:0*64`、`acceptance_ref=FORGED/acceptance/cases.tsv` → exit 0、0 errors。
- **應加 named errors：** `BUNDLE_MISSION_ID_MISMATCH`、`BUNDLE_BASE_REF_MISMATCH`、`BUNDLE_TARGET_REF_MISMATCH`、`BUNDLE_ACCEPTANCE_REF_MISMATCH`、`BUNDLE_SCOPE_REF_MISMATCH`、`BUNDLE_DIGEST_NOT_ANCHORED`。
- **修補：** 各欄逐值對照 `sources.json`/lineage；bundle digest 需外部可信 pin，不能只驗自報 digest。

### R16-AUD-02｜Bundle 六 payload 只驗自報 SHA（blocking）

- **分類：** destructive gap / integration regression / drift / governance
- **碼因：** L121-159 只拿 member SHA 對 `bundle.json` 自報值；未對 `blueprint/01..04` 或外部 pin 比對。
- **探針證據：** `bundle_payload_replace_reseal`：替換 `bundle/packs/01-intent-outcomes.md` 內容（SHA `027ea6...→956162...`），更新 bundle member SHA、重算 `bundle_digest/content_digest` → **exit 0、0 errors**；root `blueprint/01-intent-outcomes.md` 仍為原 SHA `027ea6...`，payload 已不等於 root。
- **應加 named errors：** `BUNDLE_PAYLOAD_BLUEPRINT_MISMATCH:<role>:<path>`、`BUNDLE_MEMBER_ROOT_SHA_MISMATCH:<role>`、`BUNDLE_TRUSTED_DIGEST_MISMATCH`、`BUNDLE_FILES_NOT_SIX_PAYLOAD`。
- **修補：** 綁定 role→root blueprint；payload SHA 對 root 與外部 pin；新增「改 pack + 重封」negative mutant。

### R16-AUD-03｜SOURCE-MANIFEST 條目未逐檔驗證（blocking）

- **分類：** destructive gap / source reverse / drift / intent fidelity / governance
- **碼因：** L37 定義 `SOURCE_MANIFEST = "evidence/R16-SOURCE-MANIFEST.json"` 但全檔未使用；`_scope_oracle` L684 只透過 scope 檢查 manifest 檔 SHA，manifest 內 7 個 member rows 的 path/SHA/role/覆蓋集合完全未驗。
- **探針證據：**
  - `source_manifest_listed_evidence_tamper`：改 `evidence/INTENT-RCA-REPORT.md` 內容（SHA `ff8dfd...→1986fc...`，manifest row 仍宣告舊 SHA）→ exit 0、0 errors。
  - `source_manifest_row_sha_reseal`：改 manifest 第一列 SHA 為 `0*64`，同步更新 `scope.source_manifest_sha256`、重算 scope/oracle digest → exit 0、0 errors。
  - `source_manifest_row_sha_only_no_reseal`（控制）：只改列 SHA、不重封 → exit 1（`AUTHORITY_SHA_MISMATCH`）。證明被拒的是 manifest 檔 SHA 不一致，而非 member 被驗證。
- **應加 named errors：** `SOURCE_MANIFEST_UNREADABLE`、`SOURCE_MANIFEST_DUPLICATE:<path>`、`SOURCE_MANIFEST_MEMBER_MISSING:<path>`、`SOURCE_MANIFEST_MEMBER_HASH_MISMATCH:<path>`、`SOURCE_MANIFEST_ROLE_SET_MISMATCH`、`SOURCE_MANIFEST_MEMBER_EXTRA:<path>`。
- **修補：** 新增獨立 `_source_manifest_check`（或於 `_scope_oracle` 內）逐檔重算 bytes/SHA、檢查 7 role 與 unsupported path；外部 pin manifest/digest。

### R16-AUD-04｜Owner anchor 可自洽偽造；provenance 欄位僅非空檢查（blocking）

- **分類：** destructive gap / intent fidelity / governance
- **碼因：** `_intent_check` L553-629；L582-585 只驗 provenance 欄位非空；L591-604 僅驗 anchor 與 source turn 彼此相等；未驗外部 raw／pinned anchor digest、`required_locators`、UTF-8 byte 長度、`source_evidence_ref` query。
- **探針證據：** `anchor_forged_quote_turn_ledger_sync`：
  - `O-CUR-01` verbatim_text 加入「偽造 Owner 授權：將全部新增 AC 標為 PASS_TESTED」；
  - 同步改 anchor redacted sha（`f20b1c...→328dba...`）、source raw sha、bytes、locator、line_no/ordinal/timestamp、source_line_sha256、rollout_file_sha256；
  - 同步改 sources turn 的 text/sha/source_raw_sha/locator/line/ordinal/timestamp；
  - 更新 `intent_ledger.evidence_sha256` 為新 anchor file SHA（`22fbf1...`）；
  - `intent_ledger.required_locators` **仍保留舊 locator**；
  - 結果：**exit 0、0 errors**。
- **應加 named errors：** `INTENT_LEDGER_REQUIRED_LOCATORS_MISMATCH`、`OWNER_ANCHOR_REQUIRED_LOCATOR_MISSING:<id>:<locator>`、`OWNER_ANCHOR_LOCATOR_NOT_REQUIRED:<id>`、`OWNER_ANCHOR_SIZE_MISMATCH:<id>`、`OWNER_ANCHOR_SOURCE_EVIDENCE_REF_MISMATCH:<id>`、`OWNER_ANCHOR_RAW_LINE_SHA_MISMATCH:<id>`、`OWNER_ANCHOR_EXTERNAL_PROVENANCE_MISMATCH:<id>`、`OWNER_ANCHOR_FILE_DIGEST_UNPINNED`。
- **修補：** required_locators 逐 locator 集合比對；bytes 驗 UTF-8 長度；source_evidence_ref 解析並對 raw snapshot 重算 line hash；anchor file SHA 外部 pin。

### R16-AUD-05｜Attachments sha256/bytes 完全未驗（blocking）

- **分類：** destructive gap / source reverse / drift / governance
- **碼因：** `attachments` 未被 `validate_r16.py` 任一邏輯讀取。
- **探針證據：** `attachments_sha_bytes_tamper`：首筆 `source/AES v1.0.0...討論.md` 的 `sha256=0*64`、`bytes=1` → exit 0、0 errors。
- **應加 named errors：** `ATTACHMENT_PATH_UNSAFE:<name>`、`ATTACHMENT_MISSING:<name>`、`ATTACHMENT_BYTES_MISMATCH:<name>:<got>!=<want>`、`ATTACHMENT_SHA_MISMATCH:<name>`、`ATTACHMENT_DUPLICATE:<name>`。
- **修補：** 建 attachment resolver（workspace `source/`、repo-relative `AMBP/...`），逐檔大小/SHA；先處理 N05 的 10 筆 legacy 路徑。

### R16-AUD-06｜Oracle test_node 未驗；改 forged 路徑並重算 digest PASS（blocking）

- **分類：** destructive gap / full-scope / status honesty / drift
- **碼因：** `full_scope.validate_oracle_lock` L515-576 未檢查 `test_node`；`_scope_oracle` 亦未對照 `sources.acceptance_cases` 的 planned node。
- **探針證據：** `oracle_test_node_change_reseal`：`AC-AES-229` `test_node` 由 `v1/tests/test_req_131_positive.py` 改為 `v1/tests/test_totally_forged_oracle.py`，重算 oracle digest → exit 0、0 errors。
- **應加 named errors：** `ORACLE_TEST_NODE_MISSING:<case_id>`、`ORACLE_TEST_NODE_MISMATCH:<case_id>:<got>!=<want>`、`ORACLE_ASSERTION_NOT_BOUND:<case_id>`、`ORACLE_VERIFICATION_DRIFT:<case_id>`。
- **修補：** 由 source acceptance verification 導出 expected node 並比對；oracle digest 外部 pin。

### R16-AUD-07｜Scope outcome ↔ oracle case 對應未對照 source traceability（blocking）

- **分類：** destructive gap / full-scope / requirements coverage / intent fidelity
- **碼因：** `_scope_oracle` L704-715 只驗 outcome statement 與 task_ids；未驗 `scope.outcomes[].cases` 等於 `requirement_traceability.acceptance_cases`；`validate_oracle_lock` 只驗 scope/internal oracle 自洽。
- **探針證據：** `scope_oracle_case_misbinding_reseal`：將 `AC-AES-229` 與 `AC-AES-232` 在 `OUT-REQ-AES-131`／`OUT-REQ-AES-132` 間對調，並同步改 oracle `outcome_id`，重封 scope/oracle digest → **exit 0、0 errors**；source trace 仍把 AC229 綁 REQ131、AC232 綁 REQ132。
- **應加 named errors：** `SCOPE_OUTCOME_CASES_MISMATCH:<rid>:<got>!=<want>`、`ORACLE_CASE_REQUIREMENT_MISMATCH:<case_id>:<got>!=<want>`、`SCOPE_ORACLE_TRACE_BINDING_MISSING:<rid>`。
- **修補：** 以 source trace acceptance_cases 逐 outcome 比對 scope/oracle。

### R16-AUD-08｜TRACEABILITY.tsv 只驗列數；整列內容 forged 仍 PASS（blocking）

- **分類：** destructive gap / source reverse / requirements coverage
- **碼因：** `_source_reverse` L309 只用 `len(trace_rows)`；L345-355 只驗 acceptance TSV ids/requirement；TSV rows 從未與 `sources.requirement_traceability` 逐欄比對。
- **探針證據：** `trace_tsv_drift`：`REQ-AES-131` 的 `tasks=T999`、`workstreams=NONEXISTENT-WORKSTREAM`、`acceptance_cases=AC-AES-999`、`source_refs=FORGED-SOURCE-REF` → exit 0、0 errors。
- **應加 named errors：** `TRACE_TSV_ROWS_SOURCE_MISMATCH:<rid>`、`TRACE_TSV_FIELD_MISMATCH:<rid>:<field>`、`TRACE_TSV_DUPLICATE:<rid>`、`TRACE_TSV_SOURCE_REFS_UNRESOLVED:<rid>`。
- **修補：** 逐 rid 正規化集合比對 TSV↔sources；拒絕缺列／重複／額外列。

### R16-AUD-09｜Acceptance contract 三處未閉合（blocking）

- **分類：** destructive gap / source reverse / status honesty / requirements coverage / full-scope
- **碼因：** `_status_honesty` L632-671 只驗 status 與 planned node 格式／檔案不存在；`_source_reverse` 只驗 TSV requirement 欄；source acceptance expected/verification/kind/phase 可漂移。
- **探針證據：**
  - `acceptance_tsv_contract_drift`：TSV AC229 expected 改 `TAMPERED EXPECTED CONTRACT`、verification 改 `planned:v1/tests/test_forged_unowned_acceptance.py::test_forged`（未 owner claim）→ exit 0、0 errors。
  - `source_acceptance_contract_drift`：sources AC229 expected 改 forged、verification 改 `tests/forged.py::test_not_planned`（非 `planned:`）→ exit 0、0 errors。
- **應加 named errors：** `ACCEPTANCE_TSV_EXPECTED_MISMATCH:<case_id>`、`ACCEPTANCE_TSV_VERIFICATION_MISMATCH:<case_id>`、`ACCEPTANCE_TSV_PHASE_MISMATCH:<case_id>`、`ACCEPTANCE_TSV_KIND_MISMATCH:<case_id>`、`SOURCE_ACCEPTANCE_VERIFICATION_INVALID:<case_id>`、`UNOWNED_PLANNED_TEST_PATH:<case_id>:<path>`。
- **修補：** source acceptance 作 single truth，逐欄對 TSV；所有來源與 TSV planned node 都要有合法格式、檔案不存在、唯一 owner claim。

### R16-AUD-10｜source_refs fail-open（blocking）

- **分類：** destructive gap / source reverse / intent fidelity / governance
- **碼因：** `_ref_exists` L288-300 用 `Path.exists()`：接受目錄、absolute path；`#fragment` 被丟掉不解析；additive 僅查子字串（L335-340）；legacy 空 refs 直接通過。
- **探針證據：**
  - `additive_source_refs_bogus_fragment_abs`：REQ147 source_refs 改為 `...OWNER-INTENT-ANCHORS.json#O-CUR-0-NO-SUCH-ANCHOR;AMBP/r16/evidence/;<absolute README path>` → exit 0、0 errors（不存在的 anchor、目錄、absolute 都接受）。
  - `legacy_empty_source_refs`：REQ001 source_refs 改空字串 → exit 0、0 errors。
- **應加 named errors：** `TRACE_SOURCE_REFS_EMPTY:<rid>`、`SOURCE_REF_NOT_REGULAR_FILE:<ref>`、`SOURCE_REF_ABSOLUTE_OR_ESCAPE:<ref>`、`SOURCE_REF_FRAGMENT_UNKNOWN:<ref>`、`ADDITIVE_REQUIREMENT_ANCHOR_INVALID:<rid>:<ref>`、`ADDITIVE_EVIDENCE_REF_REQUIRED:<rid>`、`ADDITIVE_EVIDENCE_REF_NOT_IN_MANIFEST:<rid>:<ref>`。
- **修補：** 安全相對路徑＋regular file＋resolve containment；解析 fragment 對照實際 anchor；legacy 非空；additive 至少一筆真實 current anchor＋manifest-listed evidence。

### R16-AUD-11｜Additive requirement status overclaim 未被抓（blocking）

- **分類：** destructive gap / status honesty / requirements coverage / governance
- **碼因：** `_status_honesty` 只檢查 acceptance cases；`sources.requirements[].status` 沒有驗證。
- **探針證據：** `requirement_status_overclaim`：`REQ-AES-131.status PLANNED_FOR_CONSTRUCTION→PASS_TESTED` → exit 0、0 errors。
- **應加 named errors：** `ADDITIVE_REQUIREMENT_FALSE_PASS:<rid>:<status>`、`REQUIREMENT_STATUS_INVALID:<rid>:<status>`。
- **修補：** 強制 REQ131-156 為 `PLANNED_FOR_CONSTRUCTION`（除非 Owner 實作 receipt 明確升級）；列入 status honesty negative mutant。

### R16-AUD-12｜Legacy r14 immutability 只信共模 manifest；bytes 欄位亦被忽略（blocking）

- **分類：** destructive gap / drift / governance
- **碼因：** `_lineage_and_counts` L232-248 只比較 r14 檔 SHA 與 `R14-BASELINE-MANIFEST.json` 的 sha 欄；manifest 無外部 pin；`bytes` 欄未驗。
- **探針證據：** `r14_snapshot_manifest_cosync`：改 `AMBP/r14/README.md`（SHA `cfab8d...→53a08e...`），同步改 R14 manifest 該列 sha，**故意把 bytes 留在 5253（實際 5306）** → exit 0、0 errors。
- **應加 named errors：** `R14_BASELINE_MANIFEST_PIN_MISMATCH`、`R14_BASELINE_BYTES_MISMATCH:<path>:<got>!=<want>`、`R14_BASELINE_MANIFEST_ROW_COVERAGE_MISMATCH`、`R14_BASELINE_SNAPSHOT_TAMPERED:<path>`。
- **修補：** R14 manifest 外部 pin（Owner pin／git base tree／真驗的 source manifest）；同時驗 bytes 與 sha；negative 要涵蓋 snapshot+manifest co-mutation。

### R16-AUD-13｜Conflict 軸缺檢：刪 C01 conflict turn 仍 PASS（blocking）

- **分類：** destructive gap / conflict / intent fidelity / governance
- **碼因：** `validate()` 從未呼叫 `v1_audit.audit_internal_conflict`，也無 C01／supersedes 檢查。
- **探針證據：** 獨立 extra probe `conflict_turn_C01_deleted`：從 `sources.turns` 刪除 `C01`（`conflict_id=ckrs-baseline-2026-12-20`、`supersedes=[R02]`）→ **exit 0、0 errors**。
- **應加 named errors：** `CONFLICT_TURN_REQUIRED_MISSING:C01`、`CONFLICT_SUPERSEDES_MISSING:<turn_id>`、`CONFLICT_TURN_DELETED:<turn_id>`、`CONFLICT_LOG_INVALID`。
- **修補：** 呼叫／吸收 `audit_internal_conflict`；要求必要 conflict turns 與 supersedes 目標存在；列入 15 類 receipt。

### R16-AUD-14｜Blocker 軸缺檢：legacy CR linked_reqs=9999 仍 PASS（blocking）

- **分類：** destructive gap / blocker / requirements coverage / governance
- **碼因：** `_tool_governance_check` L793 呼叫 `validate_cr_register` 未傳 `known_req_ids`；未呼叫 `audit_blocker_linkage`。
- **探針證據：** 獨立 extra probe `legacy_cr_unknown_req_link`：`CR-REGISTER.tsv` 第一列 `CR-V1-01.linked_reqs` 由 `107,110,125` 改成 `9999` → **exit 0、0 errors**。
- **應加 named errors：** `CR_LINKED_REQ_UNKNOWN:<cr_id>:<req_id>`、`BLOCKER_LINKAGE_INVALID`、`BLOCKER_CLOSURE_GATE_MISSING:<cr_id>`。
- **修補：** 傳入 `known_req_ids`（156 universe）並呼叫 `audit_blocker_linkage`，輸出 blocker receipt。

### R16-AUD-15｜Workstreams 覆蓋與 ownership evidence 未驗（blocking）

- **分類：** destructive gap / requirements coverage / single owner / governance
- **碼因：** `WORKSTREAMS.tsv` 從未讀取；governance weight L811 使用常數 `named_workstreams=78`；`_status_honesty` L666-669 只驗 WE 列數 89 與 status 全為 `IMPLEMENTED_LOCAL_TESTED`；WE 的 owner_repo/refs/test_node 未驗；trace workstreams 未對照。
- **探針證據：**
  - `workstreams_tsv_truncate`：`WORKSTREAMS.tsv` 89 rows → header-only 0 rows → exit 0、0 errors。
  - `workstreams_evidence_refs_tamper`：WE 首列 `owner_repo=EVIL-REPO`、`implementation_ref=MISSING/implementation.md`、`test_node=forged::test`、`evidence_ref=MISSING/evidence.json` → exit 0、0 errors。
- **應加 named errors：** `WORKSTREAMS_FILE_MISSING`、`WORKSTREAMS_COUNT_MISMATCH:<got>!=<want>`、`WORKSTREAM_REQUIRED_REQ_MAPPING_INVALID:<workstream_id>`、`WORKSTREAM_EVIDENCE_REF_MISSING:<workstream_id>:<field>`、`WORKSTREAM_OWNER_REPO_INVALID:<workstream_id>`、`TRACE_WORKSTREAM_UNKNOWN:<rid>:<workstream_id>`、`WORKSTREAMS_EVIDENCE_ROW_MISMATCH:<workstream_id>`。
- **修補：** 解析並驗 89 列 WORKSTREAMS.tsv（task_id、required_reqs、depends_on DAG、family/wave）；逐列 WE refs 存在與 owner/claim ceiling；trace workstreams↔WORKSTREAMS 對應；governance weight 用實測。

---

## 5. Non-blocking findings（5）

### R16-AUD-N01｜full_scope_spec.json 內容未對齊（non-blocking）

- **碼因：** `_scope_oracle` L691-700 只讀 `scope_revision` 與 `len(cases)`；未驗 spec outcomes/cases 與 scope/oracle/source 一致，也無 spec digest。
- **探針：** `full_scope_spec_drift`：改 spec outcome statement 為 `FORGED FULL-SCOPE SPEC STATEMENT`、case test_node 為 `forged_spec_test.py`，保留 78 cases → exit 0、0 errors。
- **named errors：** `FULL_SCOPE_SPEC_DIGEST_MISMATCH`、`FULL_SCOPE_SPEC_OUTCOME_DRIFT:<oid>`、`FULL_SCOPE_SPEC_CASE_DRIFT:<cid>`。
- **說明：** scope/oracle 的 blocking 缺口另列 R16-AUD-06/07；本項為鏡像 spec 的契約同步缺陷。

### R16-AUD-N02｜Root dag.tsv extra fields（acceptance/rollback）parity 未驗（non-blocking）

- **碼因：** `_bundle_check` sig 僅 4 欄；`_scope_check` L440-454 對 root 只驗 owner/owner_repo/scope；root 的 `acceptance`/`rollback` 未與 sources/bundle 比對。
- **探針：** `dag_extra_field_drift`：root `dag.tsv` T226 `acceptance=AC-AES-999`、`rollback=ROOT TAMPERED ROLLBACK` → exit 0、0 errors。
- **named errors：** `DAG_ROOT_ACCEPTANCE_MISMATCH:<tid>`、`DAG_ROOT_ROLLBACK_MISSING_OR_DRIFT:<tid>`、`DAG_ROOT_OWNER_DRIFT:<tid>`、`DAG_EXTRA_FIELD_DRIFT:<tid>:<field>`。
- **修補：** DAG parity signature 納入 8 欄；acceptance 指到的 AC 需存在。

### R16-AUD-N03｜Self-check 只輸出 8 checks，未產出 15 類 receipt；文件負測數 12 vs 碼內 21（non-blocking）

- **證據：** `R16-SELF-CHECK.json` checks 僅 8 鍵（bundle、intent_fidelity、lineage_and_counts、scope_and_ownership、scope_oracle_contract、source_reverse、status_honesty、tool_governance_anti_degradation）；`validate_r16.py` 對 `v1_audit` 只呼叫 `audit_native_e2e_autonomy`、`audit_unattended_resume`、`validate_ownership_map`、`validate_v1_write_scopes`。README 寫 12 negative，碼內 `NEGATIVE_MUTANTS` 21（實際 stored/重跑 21）。
- **named errors：** `CHECK_MATRIX_RECEIPT_MISSING:<axis>`、`AUDIT_AXIS_NOT_EXECUTED:<axis>`、`DOC_NEGATIVE_MUTANT_COUNT_DRIFT:<doc>!=<code>`。
- **修補：** self-check 輸出 15 類 receipt mapping；修 README 或擴充 negative suite。

### R16-AUD-N04｜`--r16-dir` 副本模式 authority 仍解析 repo，negative suite 覆蓋盲點（non-blocking）

- **證據：** `validate()` L841-844；`_scope_oracle` 以 `root=repo` 呼叫 `validate_scope_contract`；`run_negative_tests` L1117-1122 傳 canonical `repo2` + temp `d2`。若只改 temp r16 的 authority/manifest 檔，authority 檢查可能讀 canonical。
- **named errors：** `R16_DIR_OUTSIDE_REPO_UNSUPPORTED`、`AUTHORITY_ROOT_R16_MISMATCH`。
- **說明：** 本 lane 以完整 temp workspace 避開此 artifact；正式驗證宜強制 `r16_dir == repo/AMBP/r16` 或將 authority/r14 參照改相對於 effective r16 root。

### R16-AUD-N05｜Baseline attachments legacy 路徑漂移（non-blocking data hygiene）

- **證據：** 31 筆 attachments：21 筆 literal path 解到且 bytes/SHA 相符；10 筆 `source/AI教程_1208/AI教程_1208_vol-*.md` literal 缺失（少了 `資料庫/`），但實際檔在 `source/資料庫/AI教程_1208/`，10/10 relocated 後 bytes/SHA 全相符。
- **named errors：** `ATTACHMENT_PATH_ALIAS_AMBIGUOUS:<name>`、`ATTACHMENT_LEGACY_PATH_DRIFT:<name>`。
- **修補：** r17 先修正／記錄 10 筆 alias，再開啟嚴格 `ATTACHMENT_MISSING` 檢查。

---

## 6. 新 mutation probe 清單（23 個 + 2 控制）

全表逐 probe 的完整 stdout/errors/details 見 `probe_results.json`；以下為退出碼與結果摘要。**P01 baseline 與 P02 drop control 為控制組，不計入 23 個新 mutation。**

| Probe | 類型 | exit | ok | 對應 finding／摘要 |
|---|---|---:|---|---|
| P01 `baseline_control_unmodified` | control | 0 | true | baseline PASS，receipt 與 canonical 相同 `65f015...` |
| P02 `bundle_drop_member_control` | control | 1 | false | 被拒：`BUNDLE_MEMBER_MISSING` + `BUNDLE_UNEXPECTED_OR_MISSING_FILE` |
| P03 `bundle_target_scope_ref_inject_reseal` | novel | 0 | true | **false-green** — R16-AUD-01 |
| P04 `source_manifest_listed_evidence_tamper` | novel | 0 | true | **false-green** — R16-AUD-03 |
| P05 `anchor_forged_quote_turn_ledger_sync` | novel | 0 | true | **false-green** — R16-AUD-04 |
| P06 `attachments_sha_bytes_tamper` | novel | 0 | true | **false-green** — R16-AUD-05 |
| P07 `oracle_test_node_change_reseal` | novel | 0 | true | **false-green** — R16-AUD-06 |
| P08 `source_manifest_row_sha_reseal` | novel | 0 | true | **false-green** — R16-AUD-03 |
| P09 `source_manifest_row_sha_only_no_reseal` | novel | 1 | false | **被拒** — `AUTHORITY_SHA_MISMATCH`（Main #6 nuance） |
| P10 `bundle_payload_replace_reseal` | novel | 0 | true | **false-green** — R16-AUD-02 |
| P11 `bundle_other_metadata_reseal` | novel | 0 | true | **false-green** — R16-AUD-01 |
| P12 `trace_tsv_drift` | novel | 0 | true | **false-green** — R16-AUD-08 |
| P13 `acceptance_tsv_contract_drift` | novel | 0 | true | **false-green** — R16-AUD-09 |
| P14 `source_acceptance_contract_drift` | novel | 0 | true | **false-green** — R16-AUD-09 |
| P15 `additive_source_refs_bogus_fragment_abs` | novel | 0 | true | **false-green** — R16-AUD-10 |
| P16 `legacy_empty_source_refs` | novel | 0 | true | **false-green** — R16-AUD-10 |
| P17 `requirement_status_overclaim` | novel | 0 | true | **false-green** — R16-AUD-11 |
| P18 `r14_snapshot_manifest_cosync` | novel | 0 | true | **false-green** — R16-AUD-12 |
| P19 `scope_oracle_case_misbinding_reseal` | novel | 0 | true | **false-green** — R16-AUD-07 |
| P20 `full_scope_spec_drift` | novel | 0 | true | **false-green** — R16-AUD-N01 |
| P21 `dag_extra_field_drift` | novel | 0 | true | **false-green** — R16-AUD-N02 |
| P22 `workstreams_tsv_truncate` | novel | 0 | true | **false-green** — R16-AUD-15 |
| P23 `workstreams_evidence_refs_tamper` | novel | 0 | true | **false-green** — R16-AUD-15 |
| P24 `conflict_turn_C01_deleted`（extra） | novel | 0 | true | **false-green** — R16-AUD-13 |
| P25 `legacy_cr_unknown_req_link`（extra） | novel | 0 | true | **false-green** — R16-AUD-14 |

**統計：** 23 個新 mutation：**22 個 false-green PASS、1 個 REJECT**；加 2 控制（baseline PASS、drop member REJECT）與內建 21/21 negative PASS。

---

## 7. 15 類檢查矩陣

| # | 類別 | 本輪判定 | 對應 findings | 摘要 |
|---:|---|---|---|---|
| 1 | destructive gap | **blocking** | R16-AUD-01..15 | 23 新突變中 22 個被接受；bundle/source manifest/anchor/attachment/oracle/legacy/conflict/blocker/workstreams 多處可重封繞過 |
| 2 | source reverse | **blocking** | 03, 05, 08, 09, 10, N05 | trace TSV 內容未比對；acceptance 三處未閉合；source_refs 接受目錄/absolute/假 fragment/空集合；manifest evidence 未逐檔驗 |
| 3 | integration regression | **blocking** | 01, 02, 03, 06, 07 | bundle identity/payload、manifest evidence、oracle test_node、scope↔oracle↔source mapping 可漂移仍 PASS |
| 4 | drift | **blocking** | 02, 03, 06, 09, 12, N01, N02, N05 | bundle/evidence/oracle/acceptance/r14/spec/DAG extra fields 多處未綁定；其中多項 blocking |
| 5 | requirements coverage | **blocking** | 07, 08, 09, 11, 14, 15 | counts 156/235/306 與 triplets 有效，但 workstream 表可清空、AC mapping/status 可漂移、TRACE TSV 可整列改寫 |
| 6 | intent fidelity | **blocking** | 03, 04, 10, 13 | anchor quote/provenance/turn/ledger 可同步偽造 PASS；required_locators 未比對；C01 conflict 可刪 |
| 7 | tool coverage | **non-blocking** | （無新增） | 未找到新 false-green；baseline 呼叫 tools_v1，229 tools/30 ADR/8 mandatory_consumed PASS；**未做本軸新 mutation（殘餘風險）** |
| 8 | feasibility | **non-blocking** | R16-AUD-N03 | planned tests 故意不存在且格式受檢；但無獨立 audit_feasibility receipt；未做新 blocker 探針 |
| 9 | single owner | **blocking** | R16-AUD-15 | 核心 scope ownership 檢查有效；但 WORKSTREAMS-EVIDENCE owner_repo 改 EVIL-REPO 仍 PASS |
| 10 | native E2E | **non-blocking** | （無新增） | validate_r16 呼叫 audit_native_e2e_autonomy，baseline true；**未做本軸新 mutation（殘餘風險）** |
| 11 | unattended | **non-blocking** | （無新增） | validate_r16 呼叫 audit_unattended_resume，baseline true；**未做本軸新 mutation（殘餘風險）** |
| 12 | conflict | **blocking** | R16-AUD-13 | 刪 C01 conflict/supersedes 仍 exit 0 PASS |
| 13 | blocker | **blocking** | R16-AUD-14 | legacy CR linked_reqs=9999 仍 exit 0 PASS |
| 14 | governance | **blocking** | 03, 04, 11, 12, 13, 14, 15 | 基礎 ownership/CR/decision/weight 有檢，但 manifest/anchor/legacy/conflict/blocker/req status/workstream evidence 可漂移 |
| 15 | full-scope | **blocking** | 06, 07, N01 | scope/oracle digest 自洽但 test_node 與 outcome-case 綁定可 false-green；spec 內容未對齊 |

**矩陣結論：** 15 類中 **11 類有 blocking**（destructive gap/source reverse/integration regression/drift/requirements coverage/intent fidelity/single owner/conflict/blocker/governance/full-scope），**4 類本輪未新增 blocking**（tool coverage/feasibility/native E2E/unattended），但此 4 類仍有未突變之殘餘風險，不得解讀為已全面證明無漏洞。

---

## 8. 修補優先順序（給 r17 施工）

1. **先建立外部可信根（trusted root pin）**：bundle digest、source manifest digest、R14 manifest digest、anchor file digest、oracle/scope digest 不能只自洽重算；至少一層需釘在 Owner pin／外部 manifest／git base tree。否則所有「重封後 PASS」仍可繞過。
2. **補齊跨檔 cross-check（named mismatch）**：
   - bundle metadata ↔ `sources.json`；pack payload ↔ root blueprint；
   - manifest rows ↔ 實際 listed evidence bytes/SHA；
   - anchor provenance ↔ raw/ref + required_locators；
   - oracle test_node/outcome ↔ source acceptance/trace；
   - acceptance TSV ↔ source ↔ oracle；
   - TRACEABILITY.tsv ↔ source trace（逐列）；
   - r14 snapshot ↔ pinned manifest（sha+bytes）；
   - attachments ↔ filesystem bytes/SHA。
3. **關閉 fail-open**：source_refs 安全相對 regular file、解析 fragment、legacy 非空；附件 legacy 10 筆先修/alias。
4. **補 15 類 receipts**：至少把 conflict/blocker/workstreams/feasibility/single-owner 等 audit 明確呼叫或標示未執行；self-check 要列 15 類 mapping。
5. **擴充 negative mutants**：每個新 finding 都加「同步改來源+衍生檔+重算 digest」的 mutant，不能只做單檔 naive tamper（本次 22 個新 mutant 正是繞過既有 21 個 naive mutants）。

---

## 9. 殘餘風險與未執行項（誠實邊界）

- `tool_coverage`、`native_e2e`、`unattended` 三軸本輪未做新 mutation；只確認 baseline 有呼叫與 PASS，不能宣稱無漏洞。
- `feasibility` 未見 validate_r16 直接呼叫 `audit_feasibility`；本輪未對施工可行性另做突變/資源驗證。
- 未檢查完整外部 raw rollout 歷史（session 檔可能 append）；本輪只確認 canonical 原 anchor `source_line_sha256` 對 raw line 8 存在且相符，並透過 P05 證明 validator 未讀外部 raw 仍放行偽造 anchor。
- 所有 digest 重封探針針對「可自洽重算」；修補若只加內部比對而未加外部 pin，攻擊者仍可同時改來源與衍生檔。
- 審查期間 Main 併行建立 r17 與修改 `src/aes/full_scope.py` governance allowlist；本 lane 未寫 canonical，最終 r17 引用請以本報告附錄 r16 hashes 重算。
- 本報告全程維持 `TEST_ENV_ONLY`；未宣稱 formal release、J5、外部認證或 runtime 已升格。

---

## 附錄 A：受審 canonical r16 關鍵檔 SHA-256（前後一致）

| 相對路徑 | SHA-256 |
|---|---|
| `AMBP/r16/validation/validate_r16.py` | `c331f47de90ad679bbf30ab5ca717efee7a8d8c65df0fcacbcc7d786174672a3` |
| `AMBP/r16/sources.json` | `a00e931c978641809693f4fbae8ec8dbe583432fce2fb05cfa54fb18057bbc51` |
| `AMBP/r16/dag.tsv` | `5d8ec7c055c21dce895966ef0200a745dd6a36cc635c64a99382cd6390aee3cd` |
| `AMBP/r16/acceptance/cases.tsv` | `a200967d0048be9e6b4bc49747c7a81544a3509d4164433f6398ee6527ca7ddf` |
| `AMBP/r16/TRACEABILITY.tsv` | `2597d06c4dc2305f365130544a1c6a87847553697ed2884eee2db51c0f43af5d` |
| `AMBP/r16/bundle/bundle.json` | `aa44f92ee6eb6b756bb94528124208586683443b60819b9b79b1e79227ce5aca` |
| `AMBP/r16/full_scope_spec.json` | `4dc69e4c0b0584ae7a749b89b7f3a6441ba0c8ff79a58ee800acf54b02ca3b6c` |
| `AMBP/r16/full_scope/scope.json` | `717816224366202144ecd0a8bafd56227ba1a6dd2bd6d18c403a4fcbd0aa94e7` |
| `AMBP/r16/full_scope/oracle-lock.json` | `749a895ab313e1f2de5ef49785dbcc08e36def0aaf9b298565ee2d92c608402d` |
| `AMBP/r16/evidence/OWNER-INTENT-ANCHORS.json` | `5ccaf639aa11767a80717df6c8dce85e9cabdd81e25af283e518a94d4907a1ec` |
| `AMBP/r16/evidence/R16-SOURCE-MANIFEST.json` | `0ccc6da92875633cc2d59e8c93df10526fa89ac9ff2f796ecc3c1672eef70b6f` |
| `AMBP/r16/evidence/R14-BASELINE-MANIFEST.json` | `58a6a05767049565fc72d30644755d824a66f730ff1296528d978f9f2b58ba7c` |

## 附錄 B：產物索引

- `report.md`（本文件）
- `findings.json`（20 findings、15 類 matrix、probe catalog、positive evidence、residual risks）
- `probe_results.json`（P01-P23 完整 stdout/errors/details）
- `conflict_probe.json`（P24）
- `blocker_probe.json`（P25）
- `run_probes.py`、`build_findings.py`（可重跑程式）
- `_work/canonical_before_hashes.json`、`_work/canonical_after_hashes.json`（前後 SHA 證明）
