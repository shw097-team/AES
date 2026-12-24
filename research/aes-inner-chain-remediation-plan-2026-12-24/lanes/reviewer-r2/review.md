# AES 全棧內鏈修復方案 — 第二輪 Fresh Adversarial Review

**Verdict: REJECT**（仍有未解 blocking 與新 blocking；不可交付）

- 審查對象：`research\aes-inner-chain-remediation-plan-2026-12-24` 目前最新檔案
- 審查方式：獨立靜態對照 + 以暫存副本重跑 harness；未修改產品 repo、deliverable、handoff 或原 raw
- Claim ceiling：`TEST_ENV_ONLY`；`host_authenticity_verified=false`

## 1. 前輪 B01–B07 裁決

| ID | 裁決 | 摘要 |
|---|---|---|
| B01 | RESOLVED | RUNBOOK 已改為 clean baseline → refresh active lock → preflight READY → 才 copy candidate；control auth 在 repo 外 |
| B02 | RESOLVED | 簽署後 token 要求與 `DRAFT_PENDING_OWNER_SIGNATURE` 拒絕已同時在 refresh/preflight 實施 |
| B03 | NOT RESOLVED | target spec/acceptance/bundle 仍多處要求 CKRS `0.7.x`（應為 `0.8.0`） |
| B04 | NOT RESOLVED | Oracle 必要 PA plugin ZIP 無 T209–T225 owner；CU 檔案有 51 筆（49 唯一路徑）未被任何 task scope 覆蓋 |
| B05 | NOT RESOLVED | R-12 只檢查 r14 的 17/31 個檔案與 19 個 active pair，且不拒絕未申報 root/r15 mismatch；fixture 僅 seed 17 檔 |
| B06 | NOT RESOLVED | R-19/R-21 要求的 receipt 欄位與 composite subject digest 無法由實際 pinned PA `run_exact_set` 產生；只有 fixture 手造 receipt 能過 |
| B07 | RESOLVED | 無 grant 分支可回 `conditional_status=HOLD_NO_RELEASE` 且構成 25/25 PASS；HOLD 正測存在。但另有 no-grant stale publication blocking（見 N-04） |

## 2. B01–B07 逐項證據

### B01 — RESOLVED

- `handoff\RUNBOOK.md:7,17`：owner auth 與 active lock 放 repo 外 control dir。
- `handoff\RUNBOOK.md:28-51`：refresh active lock 與 preflight 必須先完成；`:30` 明示不得在 copy candidate 後立刻 refresh。
- `handoff\RUNBOOK.md:62-83`：只有 preflight READY 後才 copy r15 candidate 與施工。
- `handoff\NEW-SESSION-PROMPT.md:13-14` 同步同次序。
- `handoff\validation\scripts\refresh_baseline_lock.py:55-59` 確實對任何 dirty/untracked abort；與新的呼叫次序相容。
- 未再要求先 copy candidate 再 refresh；DAG T218 擁有 r15 candidate 路徑，T219 擁有 README/CR/mirror。此項 resolved。

### B02 — RESOLVED

- `handoff\ambp-r15\OWNER-AUTHORIZATION-DRAFT.md:3,7-14,45`：draft 有 `DRAFT_PENDING_OWNER_SIGNATURE`；簽署後要求狀態改 `AMBP_AUTHORIZED_FOR_CONSTRUCTION` 並刪除所有 DRAFT 字樣。
- `handoff\validation\scripts\refresh_baseline_lock.py:65-70`：先拒絕 DRAFT，再要求精確 token。
- `handoff\validation\scripts\preflight.py:189-202`：DRAFT 與 token 同時檢查，draft 不會被接受。
- 功能上符合 B02。N.B. token 仍是 substring 檢查，沒有簽章驗證；此為非阻斷性硬化建議。

### B03 — NOT RESOLVED

目標版本仍不一致；下列都不是 baseline/LKG 舊版陳述，而是施工目標／驗收：

- `handoff\ambp-r15\dag-additive.tsv:6`（T213 expected）：要求 runtime `__version__` 與 `plugin.json` `0.7.x` 一致。
- `handoff\ambp-r15\acceptance-additive.tsv:8`（AC-AES-235 positive）：要求 plugin.json、`__version__`、manifest、ZIP 全一致為 `0.7.x`。
- `handoff\ambp-r15\sources.json:1333`、`:2730`、`:4252` 同樣保留 `0.7.x`。
- 已編譯 candidate bundle 也繼承錯誤：`handoff\ambp-r15\bundle\packs\03-architecture-contracts.md:13` 說 CKRS `0.7.x`；`04-implementation-verification.md:219`（T213）與 `:469`（AC-235）仍寫 `0.7.x`。
- 對照 `handoff\validation\oracle-remediation.json` 的 R-03/R-04/R-05/R-09/R-14/R-16 與 `verify_remediation.py` 的 `version_pins()` / fixture builder 均要求 `0.8.0`。\n- 因此目標版本並未在 Oracle/spec/acceptance/bundle 全一致，B03 未解。

### B04 — NOT RESOLVED

1. **Oracle 必要輸出沒有 write_scope owner**
   - `handoff\validation\scripts\verify_remediation.py:664`（R-02）與 `:1127`（R-09）硬性檢查 `AES-PA-ASES/plugin-dist/<plugin_id>.zip`（unversioned）；R-15 `local_map` 也使用同路徑。
   - `handoff\ambp-r15\dag-additive.tsv:3`（T210）只擁有 `AES-PA-ASES/scripts/build-plugins.py` 與兩個 plugin-dist **目錄**，不擁有任何 `plugin-dist/*.zip`。T225 只擁有 AES 自己的 `release/aes-1.1.0-plugin.zip` 與 bundle 複本。故 Oracle R-02/R-09/R-15 的必要 child ZIP 輸出路徑無 T209–T225 owner。

2. **CU 檔案大量 orphan**
   - 以 T209–T225 write_scope 對 `handoff\implementation\change-units.json` 全部 `files` 做 repo-prefix/目錄前綴覆蓋比對：共 **51 筆 orphan mappings / 49 個唯一路徑**。
   - 代表：CU-01 `AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler-0.6.0.zip`、`...fde-stack-0.5.0.zip`、`tests/test_plugin_reproducibility.py`、`tests/test_plugins.py`；CU-02 `scripts/build-plugin-receipt.py`、整組 `delivery/evidence/r15-plugin-runtime-2026-12-24/*`、`tests/test_build_plugin_receipt.py`；CU-04/09 `src/aes/runtime_distribution.py`、`core/runtime-bindings.json`、多個 `v1/tests/test_req_107/129_*`；CU-07/08 多個 `src/pa_ases/*_v1.py`、legacy wrappers、PA tests；CU-16 全部 `evidence/v1/delivery/{install-readback,rollback-receipt,lkg,reinstall-readback}.json`。
   - CU-02 的 `change-units.json:85-93` 指定 `delivery/evidence/r15-plugin-runtime-2026-12-24/release-receipt.json`，但 T212 scope（`dag-additive.tsv:5`）擁有的是 `delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json`；CU-02 的實際路徑無 owner。
   - CU-12、CU-14、CU-03、CU-15 的所有 listed files 在靜態映射中確實可由 T218/T219、T220、T225、T215/T225 覆蓋；但整體 B04 仍因上列 orphan/必要 ZIP 無 owner 而未解。

3. **交付文件仍指向舊 scope 計畫**
   - `deliverable\AES_INNER_CHAIN_REMEDIATION_SOLUTION.md:128` 仍稱 CU-11 是 `E01–E12/K/BC/FDE/CORE 60 tasks`；`implementation-blueprint.md:98-176` 保留大量已標示失效的舊 E01–E12 表。與 canonical T209–T225 衝突，不可作為授權施工表。

### B05 — NOT RESOLVED

正向部分：`verify_remediation.py:1284-1340` 的 R-11 已讀 `CR-CLOSURE-AMENDMENT-R15.tsv` 並檢查每個引用路徑存在；`:1343-1434` 的 R-12 不再要求 r14 內有 r15 新 amendment，而是 r14 17 檔與 active 19 檔分開；fixture 已同步。這些方向正確。

但仍不滿足 REQ-137／AC-248／AC-249 的 immutable/parity 承諾：

1. **r14 不是全快照驗證，只是 17 檔 subset**
   - `verify_remediation.py:1354-1362` 硬編 17 個 `r14_rels`；`:1392-1411` 只迭代這 17 檔。
   - pinned baseline AES `6d38d96` 的 `AMBP/r14` 實際有 **31** 個檔案（`git -C AES ls-tree -r --name-only 6d38d96 -- AMBP/r14`），未覆蓋的 14 檔包含 `MASTER-BLUEPRINT.md`、`FULL-SCOPE-ACCEPTANCE.json`、`IMPLEMENTATION-ENTRY.md`、`OWNER-AUTHORIZATION-*`、`TOOL-COVERAGE.md`、`TOOLCHAIN-REGISTRY.json`、`TRACEABILITY.*`、`WORKSTREAMS.tsv`、`openspec/changes/build-aes/*`。
   - `REQ-AES-137`（`additive-requirements.tsv:8`）要求 `AMBP/r14/**` 不可變；AC-AES-249 要求 manifest 逐檔重算。修改上述任一未列檔案不會被 R-12 發現。fixture 也只建立這 17 檔 r14（`fixture_builder.py:965-978`），所以 selftest 測不到此缺口。

2. **active root/r15 parity 只檢查 19 檔，不拒未申報/額外共用檔**
   - `verify_remediation.py:1363-1366` 的 `active_rels` 固定 19 檔；`:1412-1428` 只檢查這 19 檔。manifest 可含其他 pairs，但不檢核；亦不掃描其他 root/r15 共用檔案。
   - 獨立實驗：在 fixture 之 `AMBP/EXTRA.md` 與 `AMBP/r15/EXTRA.md` 寫入不同內容並 commit，再跑 `verify_remediation.py --case R-12`，結果 **PASS，errors=[]，active_pairs=19**。這與 AC-AES-248/249 的「未申報 hash pair/undeclared active pair=0 → FAIL」不符。
   - 實際 root AMBP 在 baseline 有遠多於 19 個 active 類檔案；目前 checker 無法保證全 active mirror。

3. **active root 歷史 CR rows 可被改寫而不被檢出**
   - R-11 只讀 amendment；R-12 只比 active root=r15 與 r14 snapshot。若把 active root `governance/CR-REGISTER.tsv` 的歷史 rows 改寫並同步 r15，仍可過 R-11/R-12；這違反 REQ-137 的「歷史 CR rows 不得重寫」。

因此 B05 仍未解；不能以「原 17 歷史檔 subset」替代 REQ-137 的 `AMBP/r14/**` 全快照與 active parity 契約，除非同步縮小 REQ/AC 並明文承認未覆蓋 14 檔（目前未如此做）。

### B06 — NOT RESOLVED

已確認正向：
- R-03（`verify_remediation.py:732-859`）與 R-17（`:1958-2080`）已把 pinned installed cache stage 到 clean temp HOME/non-workspace cwd，subprocess env 移除 child env 與 PYTHONPATH；R-17 只用 staged installed paths；不依賴 workspace src/plugin-dist。獨立暫存 selftest 也 PASS。
- R-10（`:1217-1281`）檢查 T138–T149 + T209–T225、單一 repo、broad exact/ending `/*`、pairwise overlap、`AES/v1/tests/` 覆蓋；既有 broad/overlap mutant 均被抓。
- R-11（`:1284-1340`）已驗路徑存在。
- R-14/R-15（`:1624-1903`）非 fixture 模式才允許 approved GitHub remote，實際用 `git ls-remote` 與 GitHub Release API asset bytes；local bare/assets 只在 `AES_REMEDIATION_FIXTURE=1`。
- R-16（`:1906-1955`）讀 AES 4 docs + AMBP README/r15 README + CKRS 4 docs/VERSION.json + PA 3 docs，並檢查版本/關鍵字。
- 我在 workspace 暫存副本用最新 scripts 重跑 `run_selftest.py`：positive 25/25 PASS、preflight READY、HOLD 25/25 PASS（R-14/R-15 `HOLD_NO_RELEASE`）、12 mutants 全 FAIL。

但 **R-19/R-21 與真實 PA producer 不相容**：

- `verify_remediation.py:153-179` 的 `compute_subject_digest` 是 canonical JSON composite hash（oracle/exact、lock/profile、AES 子樹、child HEAD/tree）。
- R-19（`:2103-2170`）把這個 composite digest 當 `expected_subject_digest` 傳入 `pa_ases.assure.consume`（`:2142-2145`）。
- R-21（`:2226-2369`）要求 actual remediation receipt 的 `subject_tree_digest` 等於該 composite、且 receipt 必須有 `oracle_sha256`、`exact_set_sha256`、`claim_ceiling`、`host_authenticity_verified`（`:2260-2269`），並驗 raw 路徑。
- 但 pinned PA `6333584:src/pa_ases/assure.py:59-62,97,141-158` 的 `run_exact_set(subject_dir=...)` 只計算 `tree_digest(subject_dir)`（`:13-20`，path\0sha + newline join，非 canonical JSON composite），且 receipt **沒有** `oracle_sha256`、`exact_set_sha256`、`claim_ceiling`、`host_authenticity_verified` 欄位，也沒有外部 subject digest/selector 參數。
- `change-units.json:340`（CU-08）只說保持 `assure.py` public API、parser symbols re-export；全部 change-units / blueprint / patch-outline 沒有任何指令修改 `run_exact_set` 以接受 composite digest 或新增上述欄位（handoff 非 validation 區搜尋無 `oracle_sha256`/`run_exact_set` 對應施工項）。
- Fixture 不是由真實 PA 產生：`fixture_builder.py:998-1036` 直接手造 `subject_tree_digest=subject_digest`、`oracle_sha256`、`exact_set_sha256`、`claim_ceiling` 等欄位；fixture 的 PA 也是 stub（`PA_MODULES`），所以 synthetic 25/25 不證明 R-19/R-21 可由實際 PA 通過。
- 因此真實施工若照 CUs 產 receipt，R-19 會因 `STALE_OR_FOREIGN_SUBJECT`、R-21 會因缺欄位/ORACLE_SHA、EXACT_SET_SHA 等 FAIL。B06 的「actual 25-case PA receipt + PA consume + independent subject」未形成可執行閉環。

附帶非阻斷：R-17 以 test function **名稱 regex** 判類別，fixture 本身四個測試都是 `assert True`；R-17 可被命名滿足，但 R-03 另有獨立 installed probe，故先列非阻斷。

### B07 — RESOLVED（窄義）

- `verify_remediation.py:1675-1684` 在無 grant 時 R-14 回 `conditional_status=HOLD_NO_RELEASE`；`:1771-1786` 在無 grant 且有 sealed HOLD remote-readback 時 R-15 回 PASS/HOLD。兩者 required=true，因此 25/25 可過、0 skip。
- `run_selftest.py:295-349` 有 explicit no-grant HOLD positive；最新 `raw/selftest-mutants.json` 與我的暫存重跑均為 25/25 PASS、R-14/R-15 conditional_status=HOLD_NO_RELEASE。
- 但 HOLD 分支仍忽略另一個 publication artifact 的已發布宣稱，見新 blocking N-04。

## 3. 新 Blocking（不客氣）

### N-01 — Oracle 與 blueprint/CU/patch 的 PA 封裝契約互相矛盾，無法同時滿足

- Oracle/verifier 要求：
  - `handoff\validation\scripts\verify_remediation.py:639-642,756-758`：`runtime.json` 必須有 `plugin_version`、`runtime_digest`（等於 `runtime_digest(pkg)`），且 PA ZIP 路徑為 unversioned `plugin-dist/<plugin_id>.zip`（`:664,1127`）。
  - `verify_remediation.py:1801-1816` 的 R-15 local asset map 也使用 unversioned `plugin-dist/<plugin_id>.zip`。
- 實作藍圖/CU/patch 要求：
  - `handoff\implementation\patch-outline.diff:53-61` 的 runtime.json 只有 `runtime_tree_sha256`，沒有 `runtime_digest`；`implementation-blueprint.md:43,50,203` 也規格化 `runtime_tree_sha256`。
  - `patch-outline.diff:71-72` 產生 versioned `plugin-dist/<name>-<version>.zip`；`implementation-blueprint.md:262-263`、`REQ-AES-131`（`additive-requirements.tsv:2`）也要求 versioned/build-revision 限定檔名且不得覆寫歷史 ZIP。
- 這使新 SESSION 照 blueprint/CU/patch 做會直接被 R-01/R-02/R-03/R-09/R-15 判 FAIL；若改為覆寫 unversioned `plugin-dist/<plugin_id>.zip` 以迎合 Oracle，又違反 REQ-140/歷史 bytes 不可覆寫。兩邊必須先統一（欄位名、ZIP 名稱、是否保留舊 ZIP、lock key），目前未統一。

### N-02 — Release receipt 路徑／schema 與 Oracle R-09/R-14/R-15 不一致

- `verify_remediation.py:1634` R-14 讀 `AES-PA-ASES/delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json`（T212 scope 也只擁有此路徑，`dag-additive.tsv:5`）。
- 但 `change-units.json:85-93`（CU-02）與 `patch-outline.diff:110-111` 產生 `delivery/evidence/r15-plugin-runtime-2026-12-24/release-receipt.json`，且無任何 task scope 擁有它。
- Schema 也不符：
  - R-14 要求 receipt `release_tag`（`verify_remediation.py:1569,1587-1589`）、`runtime_payload_sha256`（`:1598`）、`plugins[pid].zip_sha256`（`:1601-1607`）。
  - 可是 patch receipt（`patch-outline.diff:133-151`）只有 `archive_sha256`、`plugins` 無 `zip_sha256`，也沒有 `release_tag`、`runtime_payload_sha256`；`rollback_lkg` 不等於 `release_tag`。
  - CKRS 方面，R-09/R-14 要 `release_artifact.sha256`（`verify_remediation.py:1156,1595`）、`release_tag`、`source_commit`、`source_tree`、`plugin_tree_sha256`；patch `build_release.py`（`patch-outline.diff:473-489`）卻產生 `kind=CKRS_R15_RELEASE_RECEIPT`、`archive_sha256`、`rollback_lkg`，沒有 `release_artifact`/`release_tag`/`source_*`。
- 因此依 blueprint/patch 產出的實際 receipt 會使 R-09/R-14/R-15 FAIL；fixture 手造的是 Oracle 期望形狀，不是 patch 會產生的形狀。

### N-03 — R-19/R-21 的「actual 25-case receipt」只能由 fixture 手造，不屬任何施工 CU（與 B06 同根）

- 見 B06 詳細：actual PA `run_exact_set` 的 seal 沒有 R-21 要求欄位，也無法產生 verify 的 composite `subject_tree_digest`；CU/blueprint/patch 未包含修改 producer 的工作。這不是測試門檻太嚴，而是執行程式碼不存在；fixture 的 `assure.py`/receipt builder 不是 pinned PA 的真程式。列為 blocking，要求補 CU＋patch＋真 PA 相容測試（或統一 verifier/PA schema，且 PA 真实生成、consume 可重驗）。

### N-04 — 無 grant 的 HOLD 分支可與「已發布」artifact 並存而仍 PASS

- `fixture_builder.py:1080-1083` 在 fixture 建 `AES/evidence/r15/remote/publication.json`，內容 `status:"PUBLISHED_AND_READBACK"`。
- `run_selftest.py:301-320` 的 HOLD 正測只刪 `release-grant.json`、改 `evidence/v1/delivery/remote-readback.json` 為 HOLD；**沒有刪/改 `evidence/r15/remote/publication.json`**。
- `verify_remediation.py` R-14（`:1675-1684`）與 R-15（`:1771-1785`）只讀 `remote-readback.json`，完全不檢查 `evidence/r15/remote/publication.json`。故我暫存 HOLD fixture 仍保留 `PUBLISHED_AND_READBACK` publication.json，但 R-14/R-15 仍 PASS、總分 25/25。
- 這違反 RUNBOOK`:97`/REQ-141「無 grant 不得宣稱已發布」與 HOLD `claimed_published=false` 的全程一致性。HOLD 正測應 clean 或 checker 應 fail 任何仍有 published publication artifact 的狀態；目前 selftest 並未證明真正無發布宣稱。

## 4. 非阻斷性問題

1. `deliverable\AES_INNER_CHAIN_REMEDIATION_SOLUTION.md:128` 仍稱 CU-11 為 E01–E12/K/BC/FDE/CORE 60 tasks；`implementation-blueprint.md:98-176` 保留舊 E01–E12 tables（雖在 `:91` 聲明失效，仍與 CU JSON 名稱矛盾）。建議清掉或明確 archive 到附錄且加警示。
2. `implementation-blueprint.md:287,290-292` 列的 docs/tests（`AMBP/r15/MASTER-OWNERSHIP-REPORT.md`、`tests/test_ambp_r15_upgrade.py`、`test_ownership_scope_audit.py`、`test_jit_prefab_boundary.py`、`test_delivery_v1_negative.py`、`CKRS test_knowledge_v1.py` 等）也未落在任何 T209–T225 scope；與 B04 orphan 同類。
3. `handoff\validation\baseline-lock.json` 的 `owner_authorization` 仍鎖 `AES/AMBP/OWNER-AUTHORIZATION-2026-12-23-r14-construction.md`；若新 SESSION 忘了 `--lock` 用 default lock，preflight 可能憑 r14 auth 回 READY。RUNBOOK 有正確傳 active lock，故列非阻斷；建議移除 default r14 auth fallback 或要求 lock 必須 pin r15 auth。
4. R-16 仍是 keyword/string 檢查（版本、production、runtime、immutable 字樣），不能證明 doctext 語意；R-17 只以 function name regex 判類別且 fixture 測試是 `assert True`。不是本輪 blocking 主因，但屬判別力硬化項。
5. `raw` 中 selftest summary 與各 mutant/positive 的 mtime 現已一致（最新 selftest 覆蓋後）；我的暫存重跑亦一致。此點非缺陷。

## 5. 我的獨立檢查範圍與限制

已做（read-only / 僅暫存副本）：
- 逐一讀取指定 deliverable、RUNBOOK/README/PROMPT、auth draft、CR、DAG/additive tables、sources/bundle、blueprint/CU/patch/rollback、Oracle/exact-set/lock、harness scripts、raw 摘要與 reviews 目錄現況。
- 驗證 bundle digest/lock oracle hash/exact-set hash；讀取 pinned `AES@6d38d96:AMBP/r14` 樹（實得 31 檔）與 pinned `AES-PA-ASES@6333584:src/pa_ases/assure.py`（實際 `run_exact_set` 形狀）。
- 以 workspace 內短路徑暫存副本執行最新 `run_selftest.py`（不寫原 raw、不改交付檔）：TEMP run exit 0；positive 25/25 PASS、HOLD 25/25 PASS、preflight READY、12 mutants 全 FAIL。
- 對 fixture 注入未申報 root/r15 mismatch（`AMBP/EXTRA.md` vs `AMBP/r15/EXTRA.md`）後跑 `--case R-12`：rc=0 PASS、errors=[]、active_pairs=19（見 B05）。
- 檢查 HOLD fixture 的 `evidence/r15/remote/publication.json` 仍為 `PUBLISHED_AND_READBACK` 但 R-14/R-15 仍 PASS（見 N-04）。

未做／限制：
- 未對真實產品 workspace 套用任何修補，也未跑真實 post acceptance（目前不存在 clean fixed workspace）；所有 product claims 仍 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。
- 未連線真實 GitHub remote 驗證 asset bytes/token（本輪站內檔案無 release grant／無完成施工）。
- 未執行每個未列入 selftest 的額外 mutation；B04/N-01/N-02/N-03 係以 pinned source 與 Oracle/CU/patch 靜態 diff 確定，非依賴 synthetic fixture 推測。
- 未審查 `lanes\validation-harness` 與 `handoff\validation` 的全部逐檔一致性（以 handoff 為 canonical 並以最新 handoff scripts 執行自測）；B04 已足以獨立構成 NOT RESOLVED。

**最終：REJECT。** B03/B04/B05/B06 尚未真正修好，且新增 N-01–N-04 四個阻斷性契約/判別力缺口；本交付在修正前不可交給新 SESSION 施工或宣稱 complete。
