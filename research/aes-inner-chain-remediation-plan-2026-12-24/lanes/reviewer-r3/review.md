# AES 全棧內鏈修復方案 — Fresh Adversarial Review R3

- Reviewer role: fresh adversarial reviewer (round 3, independent of prior review verdicts)
- Root: `C:\Projects\Agent_Workspace\AES_Workspace\research\aes-inner-chain-remediation-plan-2026-12-24`
- Reviewed UTC: `2026-12-24T05:34:15.959790+00:00`
- **Verdict: ACCEPT**
- **Blocking count: 0**
- Claim ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`

## 1. 裁決摘要

| 項目 | 裁決 | 主要證據 |
|---|---|---|
| B01 | RESOLVED / PASS | `handoff/RUNBOOK.md:17-30,28-51,62-68`；`refresh_baseline_lock.py:51-70`；`preflight.py` READY raw |
| B02 | RESOLVED / PASS | `OWNER-AUTHORIZATION-DRAFT.md:3-14`；`refresh_baseline_lock.py:64-70`；`preflight.py:189-203` |
| B03 | RESOLVED / PASS | `dag-additive.tsv:6`；`acceptance-additive.tsv:8`；`sources.json:897,1333,2730,4252`；bundle/openspec 已同步為 CKRS 0.8.0；目標語境無 `0.7.x` |
| B04 | RESOLVED / PASS | `dag-additive.tsv:3,13,18`；T210 擁有兩個 canonical ZIP；CU 136 個 listed file entries 全可映射，orphan=0；scope overlap=0/mix=0/broad=0 |
| B05 | RESOLVED / PASS | `verify_remediation.py:1312-1368,1409-1513`；pinned `6d38d96` 的 `AMBP/r14` = 31 檔，R-12 以 `git ls-tree` 全量枚舉；r14 exact-set、r15 宣告、CR append-only、R-11 path existence 均實作並有 mutant |
| B06 / N03 | RESOLVED / PASS | `verify_remediation.py:153-207,2206-2275,2331-2473`；`implementation-blueprint.md:254-260`；`change-units.json:658`；實際 pinned PA `consume`/`run_exact_set` 暫存探針 ACCEPTED |
| B07 | RESOLVED / PASS | `verify_remediation.py:1774-1789,1872-1889`；`run_selftest.py:319-378`；raw 與 fresh selftest 均 HOLD 25/25 PASS |
| N-01 | RESOLVED / PASS | `patch-outline.diff:52-72`；`change-units.json:59-61,96`；`implementation-blueprint.md:43,50,206`；Oracle/R-01/R-02/R-09 與 fixture/verify 一致使用 canonical unversioned ZIP + `runtime_digest` |
| N-02 | RESOLVED / PASS | `patch-outline.diff:111,147-152,477-501`；`change-units.json:83,94-100`；`implementation-blueprint.md:206`；`verify_remediation.py:1179-1204,1686-1695,1730-1734`；fixture receipts 同一路徑/欄位 |
| N-04 | RESOLVED / PASS | `verify_remediation.py:1712-1720,1774-1779,1872-1883`；HOLD 正測會更新 `publication.json`；`published_claim_without_grant` mutant 命中 R-14/R-15；isolated stale-publication 探針亦正確 FAIL |
| 新 blocking | **0** | 無未解 blocking |

## 2. 逐項驗證（依指定 8 項）

### 1) B03 — CKRS 目標版全域 0.8.0：PASS

- `handoff/ambp-r15/dag-additive.tsv:6`（T213 expected）：`runtime __version__ 與 plugin.json 0.8.0 一致`。
- `handoff/ambp-r15/acceptance-additive.tsv:8`（AC-AES-235）：`plugin.json、__version__、manifest、ZIP 與 version/capabilities 全一致為 0.8.0`。
- `handoff/ambp-r15/sources.json:897,1333,2730,4252` 已同步為 0.8.0 / `CKRS 0.8.0 runtime`。
- 已編譯 bundle：`handoff/ambp-r15/bundle/packs/03-architecture-contracts.md:13`、`04-implementation-verification.md:219-220,469`、`openspec/changes/inner-chain-closure/spec.md:15,77`、`tasks.md:39` 均為 0.8.0。
- 對交付/lane/handoff/openspec 搜尋 `0.7.x` 無命中；剩餘 `0.7.0` 只作為 baseline/LKG、歷史檔或負測，非施工目標。

### 2) B04 — Oracle 必要輸出與全部 CU listed files 覆蓋：PASS

- T210（`handoff/ambp-r15/dag-additive.tsv:3`）已明列擁有
  `AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler.zip` 與
  `AES-PA-ASES/plugin-dist/pa-ases-fde-stack.zip` 兩個 canonical ZIP。
- 以最新 `dag-additive.tsv` 對 `handoff/implementation/change-units.json` 的 136 個 listed file entries 做 repo/目錄前綴映射，**未覆蓋 = 0**。CU-13 的 `repo` 欄是複合值 `AES+AES-PA-ASES+AES-CKRS`，需依檔案/前綴解析；解析後 12 個項目全數有對應 T212/T214/T222/T224/T225 owner（僅屬 nonblocking 清晰度問題）。
- T209–T225 scope 靜態檢查：**overlap=0、mixed-owner=0、broad=0**；`fixture_builder.R15_FIXTURE_SCOPES == dag-additive.tsv scopes`，無 fixture 與規格漂移。
- Oracle 必要輸出抽樣均唯一有 owner：`OWNERSHIP-BOUNDARY.json`/`capability-placement.json` → T220；`AES.lock.json`/profile、substance dashboards、`remote-readback.json`、`remediation/receipt.json`、`remediation/subject`、`DELIVERY-MANIFEST.json`、`RELEASE-v1.1.0.md` → T225；PA receipt → T212；CKRS ZIP/receipt → T214；PA canonical ZIPs → T210。

### 3) B05 — R-12 immutable r14 全快照、manifest exact set、active r15 宣告、CR append-only、R-11 路徑：PASS

- **完整 baseline 集合**：`verify_remediation.py:1409-1448` 以 `git ls-tree -r --name-only <baseline_commit> AMBP/r14` 列出全部檔案，再逐檔 `git show` 比對；不再只硬編 17 檔。pinned AES `6d38d96` 的 `AMBP/r14` 實測為 **31 檔**。
- **manifest files exact set**：`verify_remediation.py:1436-1439` 檢查實檔集合 == manifest `immutable_r14_snapshot.files` 集合；漏檔或多檔皆 FAIL。
- **r15 全宣告**：`verify_remediation.py:1450-1498` 取 `AMBP/r15/**` 全部實檔，未在 `active_pairs` 或 `r15_only` 宣告即 `R15_UNDECLARED_FILES`；未宣告 `EXTRA` 的 mutant `r12_extra_r15_file` 命中 R-12（`raw/selftest-mutants.json:191-204`）。
- **active root/r15 parity**：對每個 active pair 驗存在、byte-identical 與雙邊 SHA 宣告一致（`:1481-1495`）。
- **歷史 CR rows**：`:1500-1513` 對 baseline root 的 `CR-REGISTER.{tsv,md}` 要求目前 bytes 以 baseline bytes 為前綴（append-only）；root 歷史改寫並同步 r15 的 mutant `r12_root_cr_rewrite` 命中 R-12（`raw/selftest-mutants.json:209-222`）。
- **R-11 路徑存在**：`:1312-1368` 讀 `AMBP/governance/CR-CLOSURE-AMENDMENT-R15.tsv`，逐路徑解析到 AES/CKRS/PA repo 後以 `p.is_file()` 驗存在，並要求 canonical child module + test + receipt；mutant `cr_closure_aes` 命中 R-11（raw 同上）。
- 附帶：fresh selftest 的 15 個 mutants 全部 caught；本輪未以長路徑 temp 的 R-04/R-12 例外推翻此項（見 nonblocking path-length 備註）。

### 4) B06 / N03 — native PA receipt 契約、actual 25-case consume、獨立 subject/raw/seal 綁定：PASS

- `verify_remediation.py:153-207` 使用 pinned PA `assure.tree_digest` 相同演算法的 `pa_subject_tree_digest(subject_dir)`，並獨立重算 `subject.json` manifest（lock/profile/src/tests/plugin-dist/r15 bundle/child HEAD/tree/oracle/exact）。
- `verify_remediation.py:2206-2275`（R-19）讀 **workspace 實際** `AES/evidence/remediation/receipt.json`，動態 import `pa_ases.assure.consume`，以實際 oracle map、25 IDs、PA tree digest、`raw_root=evidence/remediation`、`expected_scope=remediation-post` 檢驗；tampered copy 必須被拒。
- `verify_remediation.py:2331-2436`（R-21）檢查 native `PAASES_ASSURANCE_RECORD` shape（run_id/scope/subject/subject_tree_digest/exact_set/cases/failures/problems/subject_tree_checked/verdict/product_claim）與逐 raw/case/seal；不再要求 PA 不產生的 `oracle_sha256`/`exact_set_sha256`/`claim_ceiling`/`host_authenticity_verified` 欄位。
- 規格：`implementation-blueprint.md:254-260` 明示「不收改 PA `run_exact_set`」、`subject_dir`/`out_dir`/`raw_dir`、copy latest→`receipt.json`；`change-units.json:658` 與 `run_selftest.py`/`RUNNING-HARNESS.md` 一致。
- 本輪以 pinned committed PA `6333584:src/pa_ases/assure.py` 實作暫存探針：
  - actual pinned `consume` 對 fixture native receipt 回 **ACCEPTED**；tampered copy 回 REJECTED 且含 `RECEIPT_TAMPER`。
  - actual pinned `run_exact_set` 以 25 runners 生成的 native receipt verdict **PASS**，再由 actual pinned `consume` 回 **ACCEPTED**。
  - 該 native receipt 的 keys 為 PA 原始 17 欄位，無上述四項 forbidden fields；fixture 的 `subject_tree_digest` 與 pinned PA `tree_digest(subject_dir)` 相同。

### 5) N-01 / N-02 — PA packaging 與 release receipt 契約全域一致：PASS

- **canonical plugin ZIP**：`patch-outline.diff:71-72` 保持 `OUT / f"{name}.zip"`；`change-units.json:60,96`、`implementation-blueprint.md:50,206`、`verify_remediation.py:692`、fixture `:708-710` 均使用 `plugin-dist/<plugin_id>.zip`；versioned copy 只在 release bundle 另存。
- **runtime.json**：`patch-outline.diff:52-69` 寫 `runtime_digest`；`change-units.json:59-61`、`implementation-blueprint.md:43,203`、Oracle R-01、`verify_remediation.py:657-670` 與 fixture `:693-698` 均以 `runtime_digest` 為契約；`runtime_tree_sha256` 僅出現在禁止/負測文字。
- **PA receipt**：`patch-outline.diff:111,147-152,164`、`change-units.json:83,94-100`、`implementation-blueprint.md:206` 指定 canonical path `delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json`；欄位含 `release_tag`、`source_commit`、`source_tree`、`runtime_payload_sha256`、`plugins.<id>.{version,zip_sha256}`，與 `verify_remediation.py:1686-1695,1730-1734`（R-14/R-09）及 fixture `:714-725` 一致。
- **CKRS receipt**：`patch-outline.diff:477-501`、T214 expected（`dag-additive.tsv:7`）產生 `release_tag`/`source_commit`/`source_tree`/`release_artifact.sha256`/`plugin_tree_sha256`/`plugin_manifest_sha256`；`verify_remediation.py:1179-1204` 與 `:1678-1684` 的欄位檢查一致；fixture `:662-669` 同路徑/欄位。
- 無殘留 `r15-plugin-runtime` canonical path（僅存在於 CU-02 negative-test 文字與「do not emit」規則）。

### 6) N-04 / B07 — 無 grant HOLD 與 stale publication 防護：PASS

- `verify_remediation.py:1712-1720` 定義 `_publication_claim_present()`：檢查 `AES/evidence/r15/remote/publication.json` 的 `claimed_published=true`、`status` 為 `PUBLISHED*` 或存在 `assets`。
- R-14 無 grant 分支（`:1774-1779`）與 R-15 無 grant 分支（`:1872-1883`）均呼叫該檢查，命中即 `HOLD_PUBLICATION_CLAIM_PRESENT`；仍可在乾淨 HOLD 狀態回 `conditional_status=HOLD_NO_RELEASE` 並計 required PASS。
- HOLD 正測 `run_selftest.py:344-348` 已把 `publication.json` 改寫為 `status=HOLD_NO_RELEASE`、`claimed_published=false`；raw `selftest-mutants.json:318-333` 顯示 HOLD 25/25 PASS。
- `published_claim_without_grant` mutant（raw `:227-241`）在移除 grant 而 publication/readback 仍宣稱 published 時命中 R-14、R-15。本輪另做 isolated stale-publication 探針（readback 已改成合法 HOLD，但 publication 仍留 `PUBLISHED_AND_READBACK`），R-14 與 R-15 均回 exit 1 且 errors=`HOLD_PUBLICATION_CLAIM_PRESENT`。
- B07 無 grant path 仍可達 25/25 required PASS（fresh selftest HOLD 25/25）。

### 7) B01 / B02 — RUNBOOK 次序與 Owner auth：PASS

- **B01**：`handoff/RUNBOOK.md:17-30` 明示 active lock 與 preflight 必須在 copy candidate 之前；`:28-51` 指令先 clean baseline→`refresh_baseline_lock.py`→`preflight.py --profile full`；`:62-68` 才 copy r15 candidate/施工；`:86-99` 於 clean committed worktree 跑 post。`refresh_baseline_lock.py:55-59` 對 dirty/untracked 立即 abort；授權與 active lock 放 repo 外，避免製造 dirty。
- **B02**：`OWNER-AUTHORIZATION-DRAFT.md:7-14` 要求 Owner 把狀態改為 `AMBP_AUTHORIZED_FOR_CONSTRUCTION` 並刪除所有 `DRAFT_PENDING_OWNER_SIGNATURE`；`refresh_baseline_lock.py:64-70` 與 `preflight.py:189-203` 都先拒 DRAFT，再要求精確授權 token（含大小寫）。fixture preflight（raw `selftest-preflight.json`）回 READY。

### 8) 前輪非阻斷項：部分已處理；無新增 blocking

- 已修正：deliverable `:128` 不再有「CU-11 E01–E12 60 tasks」；改為 T209–T225 exclusive per-repo scope；TASKS/README/RUNBOOK 的主要執行入口與 digest/15 mutants 說明大致一致（見下方例外）。
- 仍未完全清理但屬非阻斷：`implementation-blueprint.md:98-176,191-192,297-302` 保留舊 E01–E12/CORE/60-row 附錄與一些不在 canonical T209–T225 scope 的檔名，雖在 `:91` 有醒目 superseding r1 note；`patch-outline.diff:794-807,871` 仍出現舊 `AMBP/r15/OWNERSHIP-SCOPES.tsv` / 60 rows 範例。施工入口的 canonical scope 仍以 `dag-additive.tsv`/`change-units.json` 為準。

## 3. 獨立驗證證據

### 3.1 靜態與 JSON 證據

- `handoff/validation/oracle-remediation.json` SHA-256 = `5aae1b22f73e0e90b45dd3d190b70aa046bba804be372010893722fe1525e7a3`；與 `baseline-lock.json.oracle.sha256` 一致。
- `handoff/validation/exact-set.txt` SHA-256 = `6050d7faf50784c9c77d6d1c86b355acd554c4948f3436f29a2076455ca202f3`；與 lock 一致。
- `raw/baseline-report.json:644-646`：`total=25, passed=2, failed=23`（僅 R-18/R-20 pass），符合 RED 2/25。
- `raw/selftest-mutants.json:318-333`：`all_ok=true`、positive 25/25、HOLD 25/25、15 mutants 全部 expected fail。`T04` 文件若仍寫舊 4/25/9 mutants 屬 stale task log（非阻斷）。
- Candidate bundle 實測：`bundle_digest=fac3badc26d912d6540c8b7bfd6351cddda8c28e9f359001628bae5c77bfdf43`、`content_digest=36566c2042dce0c0ab983dff66f4d36e20aea70e5e6b1143a76edbe2d7aa832a`；自算 digest 與 `bundle.json`/deliverable/README 一致，6 members；`validate` 與 `bundle-info` exit 0。

### 3.2 本輪 fresh 暫存執行（不修改原 raw / deliverable / product repo）

- 在短的暫存路徑複製 `handoff/validation/scripts` + oracle/exact，執行 `run_selftest.py --lane-dir <temp>`：exit 0、positive 25/25 PASS、explicit HOLD 25/25 PASS、15/15 mutants ok；暫存目錄已刪除。
- 以 pinned PA `6333584:src/pa_ases/assure.py` 實作 native probe：fixture receipt → actual `consume` ACCEPTED；tampered → REJECTED 含 `RECEIPT_TAMPER`；`run_exact_set` 25-case native receipt PASS 且 actual consume ACCEPTED；無 forbidden receipt fields。
- 以 isolated stale publication fixture 執行 R-14/R-15：兩者皆 exit 1，errors 均含 `HOLD_PUBLICATION_CLAIM_PRESENT`。
- 靜態 scope 比對：136/136 CU file entries 有 T209–T225 owner；overlap/mixed-owner/broad 均 0；`R15_FIXTURE_SCOPES == dag-additive.tsv`。

## 4. 非阻斷觀察（不影響 ACCEPT）

1. `implementation-blueprint.md:98-176,191-192,297-302` 仍保留明顯過時的 E01–E12/CORE 表、`AMBP/r15/MASTER-OWNERSHIP-REPORT.md`、`plugin-dist/ckrs/README.md`、`tests/test_ambp_r15_upgrade.py`、`test_ownership_scope_audit.py`、`test_jit_prefab_boundary.py`、`test_delivery_v1_negative.py`、`test_knowledge_v1.py` 等不在 T209–T225 scope 的檔名；雖有 `:91` superseding note，建議刪除/封存舊表。`patch-outline.diff:794-807,871` 亦有舊 `OWNERSHIP-SCOPES.tsv`/60-row 範例。
2. `TASKS.md:4,6` 仍記載舊 bundle `96f6538d…`、baseline `4/25`、`9 mutants`（實際為 fac3badc、2/25、15 mutants）；不影響 handoff 內容但屬 stale task log。
3. `handoff/validation/oracle-remediation.json.negative_mutants` 只列 12 個；`run_selftest.py` 實際跑 15 個（新增 `r12_extra_r15_file`、`r12_root_cr_rewrite`、`published_claim_without_grant` 未寫入 Oracle metadata）。測試有跑，僅 metadata 不同步。
4. `runtime.json` 次要欄位文本漂移：REQ-131 / CU-01 提到 `build_revision`、`runtime_root`，patch `runtime_meta`（`patch-outline.diff:53-67`）沒有 `build_revision`，fixture runtime.json（`fixture_builder.py:693-698`）用 `runtime_under` 而非 `runtime_root`；Oracle R-01 只檢查 kind/plugin_version/runtime_digest，故不影響目前 gate，但文件與 fixture 應統一。
5. R-12 的 `baseline_commit` 由 `MIRROR-SYNC.json` 自declared，未與 preflight active lock 的 AES pin 交叉比對；也未明示拒絕 symlink。這屬 defense-in-depth 強化，建議補 `baseline_commit == pinned baseline` 與 `is_symlink()` 拒絕。
6. R-11 的 Oracle 僅聚焦 `CR-V1-07/08/09/10/11/15`，與 REQ-136 字面「所有以 `src/aes/*_v1.py` 為 closure evidence 的 CR」相比較窄；需在後續版本釐清 scope 或補齊清單。
7. `baseline-lock.json` 預設 `owner_authorization` 仍 pin r14 授權（非 r15）；RUNBOOK 已要求顯式使用 active lock，但若新 SESSION 忘傳 `--lock` 可能用到舊預設。
8. R-16 仍為關鍵字存在性；R-17 以測試函式名稱 regex 分類，fixture 測試本身是 `assert True`（R-03 另有獨立 installed probe）。不影響本輪 gate。
9. Windows 路徑長度敏感：本輪曾於 260-char 暫存路徑觀察到 R-04 `FileNotFoundError`，縮短暫存路徑後 fresh selftest 全綠；建議 RUNBOOK 明示把 `<outside-repo>` 放短路徑或啟用 long paths。
10. `pa-native-compat.json` 是一次性證據，不在 `run_selftest.py` 自動重建；本輪已重做等價 pinned PA probe 並確認相容。

## 5. 檢查範圍與限制

- 嚴格唯讀審查；未修改交付檔、產品 repo、歷史 raw、Oracle 或 exact-set；只新增 `lanes/reviewer-r3/review.md` / `review.json`。所有暫存 fixture、temp selftest 與探針均在完成後刪除。
- 未進行真實 GitHub remote/Release asset publication/readback，也未取得 Owner release grant；無真實 fixed workspace 可供 post acceptance；因此所有結論維持 `TEST_ENV_ONLY`、`host_authenticity_verified=false`，不代表正式 host attestation 或已發布。
- Fresh selftest 證明的是 synthetic fixture/harness 判別力；native PA probe 證明 pinned PA schema 相容；真實施工仍需新 SESSION 依 RUNBOOK 在 clean worktree 重跑 baseline/preflight/post 全套並保存 raw。
- **最終裁決：ACCEPT；0 個 blocking；非阻斷建議見第 4 節。**
