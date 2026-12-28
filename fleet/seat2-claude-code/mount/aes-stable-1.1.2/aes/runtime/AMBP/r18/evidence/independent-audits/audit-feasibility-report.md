# AMBP r16 落地可行性／需求鏈路／治理獨立審查報告

- **審查 lane：** `research/aes-ambp-r17-upgrade-2026-12-25/lanes/audit-feasibility/`（唯一寫入目錄）
- **審查日期：** 2026-12-25
- **審查對象：** `workstreams/r17ws/AES/AMBP/r16`（AMBP r16 additive baseline；r17 建置前）
- **Baseline pins：**
  - `workstreams/r17ws/AES`：branch `ambp-r17-20261225`，HEAD `60b2c77ecf85f073ab040874a1aa57e198419e95`（r16 內容自 `4ddb4dd` 起，`4455b8c`/`60b2c77` 只增 research-run evidence/docs）
  - `workstreams/r17ws/AES-CKRS`：`426ca61ab1258d45b0c65bbc0167d47887e9972b`
  - `workstreams/r17ws/AES-PA-ASES`：`da459e56521005cfeb932fa2b881402e6799a4a2`
- **Claim ceiling：** `TEST_ENV_ONLY`；`host_authenticity_verified=false`。本報告是唯讀 AMBP 文件／結構／可建置性審查，不是產品實作 PASS，也不宣稱 runtime 已升格或 release。
- **唯讀聲明：** 本 lane 未改動任何 canonical repo、r16 或 r17 檔案；所有命令只讀，輸出只寫到本 lane 的 `report.md`、`findings.json` 與 `_work/`。審查期間觀察到 Main 在 `workstreams/r17ws/AES/` 並行建置 r17：先出現 `?? AMBP/r17/`，其後 `git status --porcelain` 再見 ` M src/aes/full_scope.py`、`?? v1/tests/test_ambp_r17_validation.py`（皆為 Main 的並行 r17 產物，本 lane 未建立／修改；`git status --short -- AMBP/r16` 為空，r16 tracked files 未變）。

---

## 1. 執行摘要

| 等級 | 數量 | 說明 |
|---|---:|---|
| **BLOCKING** | **6** | 不修補即不應進入 r17 施工／不得宣告 r16 baseline construction-ready 的問題 |
| MAJOR（非阻斷，但需修） | 12 | 所有權、追蹤、scope、rollback、治理重複、部分 gap 覆蓋 |
| MINOR／DOC DRIFT | 3 | 可於 r17 additive 重建時修正的描述／metadata drift |

**總體裁決（建議）：`HOLD_FOR_R17_REMEDIATION`（6 blocking）。** r16 的機器計數與自檢可重現 PASS（156 REQ / 235 DAG / 306 AC；self-check digest `65f015…`），但「可直接進入實作施工」的落地條件不成立：mirror 所需檔案超出 write_scope、DAG 兩個終點互不等待且最終審計檔缺少 11 個前置、child-owned 需求之 AC 驗證全集中 AES repo、基線 RED 證據對應舊 commit 集合，且 G-17 未被任何 requirement/task/AC 覆蓋、版本字串與 PROPOSED Owner decision 衝突。

---

## 2. 實際重跑的命令與結果（已驗證）

### 2.1 解析／審計命令

| 命令 | 結果 |
|---|---|
| `python -B research\...\lanes\audit-feasibility\_work\audit1.py` | 寫出 `_work/results1.json`、`_work/audit1.out.txt`；sources vs `dag.tsv`/`bundle/dag.tsv`/`cases.tsv`/`TRACEABILITY.tsv` mismatch 全為 0；235 tasks 無 missing/dup dep、無 cycle；27 新 task field issues 0 |
| `python -B research\...\lanes\audit-feasibility\_work\audit2.py` | 寫出 `_work/results2.json`；bundle 6 member hash 全匹配、4 pack == blueprint 全 match；source manifest 7/7 hash 匹配；scope issues 0；oracle issues 0；WORKSTREAMS 分析如 §7 |
| `python -B research\...\lanes\audit-feasibility\_work\audit3.py` 及後續 one-liner | 以 `git -C ... ls-files` 取得三個 pinned repo 樹（AES 1941、CKRS 1784、PA 522 files）比對 write_scope 與 planned test；DAG reachability 以實際 `depends_on` 重算 |
| `python -B -X utf8 -c ...`（見 `_work/` scripts） | 重算 bundle member hash、source manifest hash、owner auth sha、scope/oracle parity、planned test ownership、orphan tests、mirror 差異覆蓋、F/G 對應、stale 字串掃描 |

### 2.2 重跑 r16 validator（不寫 canonical）

工作目錄 `workstreams/r17ws/AES`，設定 `PYTHONDONTWRITEBYTECODE=1`：

```powershell
python -B AMBP/r16/validation/validate_r16.py --root . --out research\aes-ambp-r17-upgrade-2026-12-25\lanes\audit-feasibility\_work\recheck-self-check.json
```

結果：exit 0；`PASS`；`ok=true`；`error_count=0`；`errors=[]`；`receipt_digest=65f015f362903f1fd18ddc67baa4f40b6791780c14ba9203805416fd254be024`。重跑 JSON 與 committed `evidence/R16-SELF-CHECK.json` 逐項相同（`out` 除外）。

### 2.3 負測與 baseline 對照

- committed `evidence/R16-NEGATIVE-TESTS.json` 與 `lanes/baseline/r16-negative.json` JSON 完全相同：
  - `kind=AES_AMBP_R16_NEGATIVE_TESTS`、`mutant_count=21`、`cases` 21 keys、`all_rejected=true`、`receipt_digest=899c6f42212f09d1ceeaa1f5f8d66562961db30c13ec8300cb9dd5b5a37ed885`。
- `git status --porcelain`（`workstreams/r17ws/AES`）審查期間先見 `?? AMBP/r17/`，稍後為 ` M src/aes/full_scope.py`、`?? AMBP/r17/`、`?? v1/tests/test_ambp_r17_validation.py`（皆 Main 並行 r17 建置，非本 lane）；`git status --short -- AMBP/r16` 0 筆，r16 tracked files 無修改。
- **推論邊界：** 本次未執行 planned tests（全部 `PLANNED_FOR_CONSTRUCTION`，磁碟上不存在）；未執行產品 runtime／child suite；r16 的 78 新 AC 之真實 RED/GREEN 只能由未來施工證據驗證。

---

## 3. 解析摘要（計數、鏡像、bundle、scope/oracle）

### 3.1 Counts（已驗證）

| 項目 | 實際 | 文件宣稱 | 結果 |
|---|---:|---:|---|
| requirements | 156 | 156 | 一致（r14 130 + r15 16 + r16 10） |
| DAG tasks | 235 | 235 | 一致（T01–T208 208 + T209–T225 17 + T226–T235 10） |
| acceptance cases | 306 | 306 | 一致（AC-01..228 228 + AC-229..276 48 + AC-277..306 30） |
| TRACEABILITY rows | 156 | 156 | 一致 |
| turns | 41 | 41 | 一致（32 legacy + 9 anchors：O-PREV-01..07 + O-CUR-01..02） |
| WORKSTREAMS rows / evidence rows | 89 / 89 | 89 | 一致；家族 R0 18、E/K/BC/FDE/CORE 各 12、GATE 11；**無任何 r16 新 task** |
| CR-REGISTER legacy | 20 | 20 | 一致 |
| R16-CHANGE-REQUESTS | 26 | 26 | 一致（CR-R16-01..26 ↔ REQ-131..156 1:1） |
| scope outcomes / inherited / oracle cases | 26 / 130 / 78 | 26 / 130 / 78 | 一致；committed_outcome_count=156 |
| new AC status | 78/78 `PLANNED_FOR_CONSTRUCTION` | 同 | 一致；228 legacy 皆非 planned |

### 3.2 完整性與 digest（已驗證）

- `sources.json` ↔ `dag.tsv` / `bundle/dag.tsv` / `acceptance/cases.tsv` / `TRACEABILITY.tsv`：0 mismatches（逐欄比對）。
- bundle：6 members hash 全匹配；`bundle/packs/01..04` 與 `blueprint/01..04` byte-identical；`bundle_digest=b4a59d9a…`、`content_digest=9b52043b…`（validator self-check 重算 PASS）。
- R16 source manifest：7/7 sources 檔案存在且 sha256 匹配；`owner_authority_sha256=614d1315…` 與實際 `OWNER-AUTHORIZATION-2026-12-24-r16.md` 匹配；`source_manifest_sha256=0ccc6da9…` 匹配。
- OWNER-INTENT-ANCHORS.json實際 sha256=`5ccaf639…` 與 sources `intent_ledger.evidence_sha256` 匹配；9 anchors 存在。
- full_scope：0 scope issues；26 outcomes 的 `statement` 等於 sources requirement text，`task_ids` 等於 trace tasks，`cases` 等於 trace ACs；78 oracle cases 的 `id/outcome_id/test_node/assertion_id` 與 acceptance 對應。
- **重要觀察：** 78/78 oracle `test_node` 開頭皆為 `v1/tests/...`（AES repo 相對路徑），無任何 oracle case 的 `test_node` 位於 AES-CKRS 或 AES-PA-ASES。

---

## 4. T209–T235 × REQ-AES-131..156 對應與 planned test 可行性

### 4.1 需求→task→AC→planned test owner repo（已驗證）

所有 26 新 REQ 皆有 3 個 AC（positive/negative/audit）；26/26 有 trace row、CR row、scope outcome、oracle cases。**但 78 個 AC 的 `planned:` test 路徑全部位於 AES repo 的 `v1/tests/`（53 個不同檔案）；0 個在 child repo。**

| REQ | requirement owner_repo | tasks (trace) | AC | planned test 檔案（全部 AES `v1/tests/`） | test owner task(s) |
|---|---|---|---|---|---|
| REQ-AES-131 | AES-PA-ASES | T210,T212,T222 | 229–231 | test_req_131_positive/negative, test_ambp_r16_final_audit | T223,T235 |
| REQ-AES-132 | AES | T216,T222 | 232–234 | test_req_132_positive/negative, test_ambp_r16_final_audit | T216,T223,T235 |
| REQ-AES-133 | AES-CKRS | T213,T214,T222 | 235–237 | test_req_133_positive/negative, test_ambp_r16_final_audit | T223,T235 |
| REQ-AES-134 | AES-PA-ASES | T211,T222 | 238–240 | test_req_134_positive/negative, test_ambp_r16_final_audit | T223,T235 |
| REQ-AES-135 | AES | T209,T218,T219,T220 | 241–243 | test_req_135_positive/negative, test_ambp_r16_final_audit | T223,T235 |
| REQ-AES-136 | AES | T219 | 244–246 | test_req_136_positive/negative, test_ambp_r16_final_audit | T223,T235 |
| REQ-AES-137 | AES | T219 | 247–249 | test_req_137_positive/negative, test_ambp_r16_final_audit | T223,T235 |
| REQ-AES-138 | AES | T217,T222 | 250–252 | test_req_138_positive/negative, test_ambp_r16_final_audit | T217,T235 |
| REQ-AES-139 | AES | T222,T225 | 253–255 | test_req_139_positive/negative, test_ambp_r16_final_audit | T222,T235 |
| REQ-AES-140 | AES-PA-ASES | T210,T212,T214,T222 | 256–258 | test_req_140_positive/negative, test_ambp_r16_final_audit | T223,T235 |
| REQ-AES-141 | AES | T215,T222 | 259–261 | test_req_141_positive/negative, test_ambp_r16_final_audit | T223,T235 |
| REQ-AES-142 | AES | T212,T214,T224 | 262–264 | test_req_142_positive/negative, test_ambp_r16_final_audit | T223,T235 |
| REQ-AES-143 | AES | T212,T221,T223,T225 | 265–267 | test_req_143_positive/negative, test_ambp_r16_final_audit | T223,T235 |
| REQ-AES-144 | AES | T220 | 268–270 | test_req_144_positive/negative, test_ambp_r16_final_audit | T220,T235 |
| REQ-AES-145 | AES | T221,T225 | 271–273 | test_req_145_positive/negative, test_ambp_r16_final_audit | T221,T235 |
| REQ-AES-146 | AES | T209,T223,T225 | 274–276 | test_req_146_positive/negative, test_ambp_r16_final_audit | T223,T235 |
| REQ-AES-147 | AES-PA-ASES | T226,T232,T235 | 277–279 | test_req_147_positive/negative, test_ambp_r16_final_audit | T232,T235 |
| REQ-AES-148 | AES-PA-ASES | T227,T228,T232,T235 | 280–282 | test_req_148_positive/negative, test_ambp_r16_final_audit | T232,T235 |
| REQ-AES-149 | AES-PA-ASES | T228,T232,T235 | 283–285 | test_req_149_positive/negative, test_ambp_r16_final_audit | T232,T235 |
| REQ-AES-150 | AES | T229,T231,T235 | 286–288 | test_req_150_positive/negative, test_ambp_r16_final_audit | T229,T235 |
| REQ-AES-151 | AES | T231,T235 | 289–291 | test_req_151_positive/negative, test_ambp_r16_final_audit | T231,T235 |
| REQ-AES-152 | AES-CKRS | T230,T232,T235 | 292–294 | test_req_152_positive/negative, test_ambp_r16_final_audit | T232,T235 |
| REQ-AES-153 | AES | T232,T235 | 295–297 | test_req_153_positive/negative, test_ambp_r16_final_audit | T232,T235 |
| REQ-AES-154 | AES | T233,T235 | 298–300 | test_req_154_positive/negative, test_ambp_r16_final_audit | T233,T235 |
| REQ-AES-155 | AES-PA-ASES | T234,T232,T235 | 301–303 | test_req_155_positive/negative, test_ambp_r16_final_audit | T232,T235 |
| REQ-AES-156 | AES | T235 | 304–306 | test_req_156_positive/negative, test_ambp_r16_final_audit | T235 |

（`test_ambp_r16_final_audit.py` 全名 `v1/tests/test_ambp_r16_final_audit.py`；僅 T235 write_scope 擁有。）

### 4.2 Planned test 路徑與 owner repo 檢查

- **78/78** AC verification 是 `planned:v1/tests/...` 格式；**53/53** 不同路徑在 pinned baseline 不存在（status honesty 成立，validator negative `PLANNED_TEST_ALREADY_EXISTS` 亦通過）。
- **0 orphan、0 multi-owner**（以 r16 新 tasks write_scope 計）；但 **owner repo 全為 AES**。
- **8 個 child-owned REQ**（PA-ASES：131,134,147,148,149,155；CKRS：133,152）共 24 個 AC，**0 個** planned test 位於 child owner repo；owner repo 的 `tests/`、`plugin-dist/ckrs/tests/` 完全沒有被任何 AC verification 引用。
- **36 個 write_scope 內 test-like `.py` 路徑未被任何 planned AC 引用**：12 個是 baseline 已存在檔、24 個是新建檔。其中包含：
  - T220 `v1/tests/test_req_144_audit.py`（但 AC-270 指向 T235 的 `test_ambp_r16_final_audit.py`）
  - T221 `v1/tests/test_req_145_audit.py`（但 AC-273 指向 T235 的 `test_ambp_r16_final_audit.py`）
  - T209 `v1/tests/test_r16_wip_preflight.py`、T218 `v1/tests/test_r16_write_scope_exclusivity.py`、T223 `test_r16_anti_regression.py`/`test_r16_baseline_red_fixed_green.py`、T222 `tests/test_installed_only_e2e.py`、PA/CKRS child 新測試（T210–T214、T226–T230、T234 等）
- **task acceptance ↔ own test scope：** 27 個新 task 共 **112** 條 task→acceptance AC 關係；**16 個 task 接受之 AC 為 0 個落在自己 write_scope**（T209–T215、T218、T219、T224–T228、T230、T234）。整體 **70/112** 條的 planned test 檔不在該 task write_scope；只有 T216(1)、T217(2)、T220(2)、T221(2)、T222(2)、T223(3)、T229(2)、T231(2)、T232(12)、T233(2)、T235(12) 有部分或全部自持（合計 42/112，其餘 70 條全為跨 task/跨 repo）。
- **child tasks 自行測試檔（write_scope 內）與 AC 無關：** T210 `tests/test_plugin_reproducibility.py`、`tests/test_plugins.py`；T211 `test_v1_cli_consumption.py`、`test_compile_v1.py`、`test_legacy_deprecation.py`、`test_v1_import_graph.py`；T212 `test_plugin_runtime_packaging.py`、`test_build_plugin_receipt.py`；T213 4 個 CKRS tests；T214 `test_release_identity.py`；T226–T228、T230、T234 child intent tests — 皆不在任何 AC `verification` 或 oracle `test_node` 中。

### 4.3 Write-scope 路徑異常（已驗證）

| Task | 異常 token / 目標 | 事實 |
|---|---|---|
| T209 | `AES::AMBP/r16/baseline` | pinned r16 無 `baseline/`；且 T209 的驗收 AC-275/276 由 T223/T235 測試檔驗證，T209 唯一 test `test_r16_wip_preflight.py` 未被任何 AC 引用 |
| T218 | `AES::AMBP/traceability` | 不存在此檔或目錄；root 實際為 `AMBP/TRACEABILITY.tsv`/`.md`；`_work/results1.json` scope_status 顯示 `new(under:AMBP)` |
| T218 | expected 要求指向 `AMBP/r16/legacy-closure` | `AMBP/r16/legacy-closure` 不存在，且不在 T218 或任何 task 的 write_scope |
| T225 | `AES::evidence/remediation/subject` | 檔名可疑（單數、無副檔名）；r16 無處引用，像是截斷/typo |

### 4.4 範圍重疊（已驗證）

- T209–T225 兩兩：**0** overlap（REQ-135 literal 條件通過）。
- T226–T235 兩兩：**0** overlap。
- r15↔r16 交叉：**12 個 token-pair、6 個 task-pair、4 個實質 pair**（皆 DAG ordered，validator 放行）：
  - T211（`AES-PA-ASES::src/pa_ases` 整個目錄）× T226、T227、T228、T234 的 9 個檔案路徑（`oirp_v1.py`, `intent_anchor_v1.py`, `cli.py`, `intent_projection_v1.py`, `compiler.py`, `intent_delta_v1.py`, `compiler_v1.py`, `intent_migration_v1.py`, `intent_compatibility_v1.py`）
  - T213 × T230 完全相同的兩個檔：`plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py`、`knowledge_v1.py`
  - T217 × T231：`src/aes/cli.py`
- T211 是**目錄級 scope**（不是逐檔），所以雖然 DAG ordered（T226/T227/T228/T234 皆依賴 T211），在並行施工時會與整個 PA src tree 互斥；REQ-135「不得沿用 broad scope 讓 AES 合法吸收 child 實作」與 design report「逐檔明列」在此不成立。屬於 scope 治理問題（MAJOR）。

### 4.5 Mirror / active root 寫入範圍缺口（BLOCKING）

`AMBP/r16` 與 active root `AMBP/` 共有 **35 個非 evidence 共用 live 檔案**，其中 **28 個目前 byte 不同**（r16 已改、root 仍 r14 bytes）。REQ-137、AC-247/249 要求 root 與 r16 逐檔 byte-identical、undeclared active pair=0。但以下 **12 個「不同且未被任何 T209–T235 AES write_scope 覆蓋」** 的共用檔案，任何授權 task 都無法更新：

`full_scope_spec.json`、`GOAL.md`、`MASTER-BLUEPRINT.md`、`TRACEABILITY.md`、`TRACEABILITY.tsv`、`full_scope/scope.json`、`full_scope/oracle-lock.json`、`governance/OWNERSHIP-ENFORCEMENT.json`、`openspec/changes/build-aes/design.md`、`proposal.md`、`tasks.md`、`specs/aes/spec.md`。

（另有 5 個目前 byte 相同但也不在任何 T209–T235 AES scope 的共用檔：`TOOL-COVERAGE.md`、`TOOLCHAIN-REGISTRY.json`、`WORKSTREAMS-EVIDENCE.tsv`、`WORKSTREAMS.tsv`、`governance/OWNERSHIP-ENFORCEMENT.md`；一旦需改也無人有 scope。）

---

## 5. DAG／依賴／跨 repo 鏈路（已驗證）

- 全 235 tasks：0 missing dep、0 self-dep、0 duplicate dep、0 duplicate task id、0 cycle；Kahn topo 235/235。
- 但依賴覆蓋存在以下具體缺口：

### 5.1 兩個互不等待的終點與缺邊（BLOCKING）

| 起點 task | 應具備的前置（實際不是祖先） | 證據／影響 |
|---|---|---|
| **T235** | `T212,T214,T215,T218,T219,T220,T221,T222,T223,T224,T225`（11 個 r15 tasks） | T235 是 `v1/tests/test_ambp_r16_final_audit.py` 唯一 owner；此檔同時是 **26 個 audit AC（16 個 r15 AC-231/234/237/240/243/246/249/252/255/258/261/264/267/270/273/276 + 10 個 r16 AC-279..306）** 的 verification。T235 可在這 11 個 task 未完成時執行，r15 audit 測試必失敗或檢查不到實際 child/receipt 證據。 |
| **T225** | `T226–T235` 全部 10 個 r16 tasks | T225 是 r15 final acceptance（expected 「Clean-branch 全量 replay：all AC pass、child suites/receipts/install/remote gate…」）但完全不依賴 r16 tasks；T235 也不是依賴 T225。無任何單一 terminal task 等待 156/235/306 全部完成。 |
| **T219** | `T210,T211,T212,T213,T214,T215,T222` 等 child 實作 tasks | T219 depends 只有 `T218`；但其 expected/AC-244..245 要 CR amendment 指向「存在 child canonical module/test/receipt」；它可在 child 檔尚未建立前先跑。 |
| **T221** | `T212,T215,T222,T225` | T221 release gate expected 檢查四元件 package/install/readback/CR closure；其 deps 只有 T210,T211,T213,T214,T216,T217,T220，未等 T212 PA receipt、T215 remote、T222 installed E2E、T225 final。 |

### 5.2 跨 task acceptance-test 鏈路

- 以 DAG reachability 重算：在 27 新 tasks 的 112 條 task→acceptance AC 關係中，70 條的 planned test 檔不在該 task 自己 write_scope；其中 **66 條（distinct task-pair 41 組）** 的 test owner task 不在 accepting task 的 DAG 前置祖先中（正確方向檢查：test owner 應為 accepting task 的祖先或自己）。
- 最集中者：**T223**（owns `test_req_131..146_*` 等 pos/neg）與 **T235**（owns 全部 audit tests）。child tasks T210–T214、T226–T228、T230、T234 沒有任何 AC 驗證檔在自己 repo；T212、T214、T215、T218–T225 的 acceptance 需靠 T235 的 audit 檔，但 T235 不依賴其中 11 個。

---

## 6. 26 條 CR、F-01..F-08、G-01..G-18 覆蓋驗證

### 6.1 26 條 CR（已驗證：格式／link 全通過）

- `R16-CHANGE-REQUESTS.tsv` 26 rows ↔ REQ-AES-131..156 精確 1:1；`requirement/tasks/acceptance_cases/workstreams` 與 TRACEABILITY/CR-MAP 0 mismatch；owner 全部單一 token 且等於 requirement owner；status 全部 `OPEN_FOR_CONSTRUCTION`；closure_evidence 全指 `AMBP/r16/evidence/R16-CR-MAP.json`；owner_decision_ref 全指 `OWNER-AUTHORIZATION-2026-12-24-r16.md`。
- 所有 CR 的 tasks 清單雖與 trace tasks 一致，但 trace 本身有 §6.4 的 task 漏列，因此 CR 對應承襲同樣缺口。

### 6.2 F-01..F-08（多為 full；F-02 partial）

`sources.json` 的 r16 10 REQs 有 `rca_findings`；F/IC 全數出現：

| RCA finding | 對應 REQs（rca_findings） | 判斷 |
|---|---|---|
| F-01 | 147,153,156 | FULL：trusted pin/authority/legacy ceiling/治理欄位皆在 REQ+AC |
| F-02 | 148,153,154 | **PARTIAL**：REQ-148 僅要求「每條 r16 新增需求」quote-bound lineage；AC-282 只交叉核對 10 條 r16 新 REQ。r15 131–146 及 r14 130 條 requirements 仍只有 `{id,text}`（r15 另加 owner/priority/status），無 atoms/projections/quote-bound 欄位；F-02 原本所指的 r15 需求無 lineage 未全覆蓋（僅以 legacy 邊界保留） |
| F-03 | 150,153 | FULL：GoalCard objective exact projection、PlanRevision/TaskSpec binding、stale 失效皆有 AC |
| F-04 | 149,153 | FULL：semantic_delta、same-ID text change、REVISE base/new digest、empty case 有 AC-283..285 |
| F-05 | 148,151,153,155 | FULL：bundle 宣告 ledger 時驗 ref/digest/PACK01/02；無 ledger 舊 schema 只可 UNVERIFIED_LEGACY；重封 semantic injection 在 AC-281 明列 |
| F-06 | 148,149,151,153,155 | FULL：review intent_fidelity 軸、NOT_PERFORMED/INSUFFICIENT、caller flag 不可升 PASS |
| F-07 | 152,153 | FULL：CKRS quote-bound EvidenceSpan/store append-only/semantic_pass 不強制 true |
| F-08 | 150,151,153,154,156 | FULL：ResearchRequest binding、HandoffIntentCapsule、roundtrip E2E、決策溯源 |

IC-01..IC-08 全部有至少一個 REQ：IC-01→147；IC-02→148,155；IC-03→149,155；IC-04→150；IC-05→151,156；IC-06→152；IC-07→153,154；IC-08→154,155,156。

### 6.3 G-01..G-18（18 項中 16 項 requirement 級 full/conditional；1 partial、1 partial/unmapped）

`G-xx` 只出現在 r16 `evidence/INNER-CHAIN-REMEDIATION-PLAN.md` 的表格；r15 reqs 本身沒有 `rca_findings`/`gap_ids` 機器欄位，r16 sources/CR 沒有 machine-readable G-gap→REQ map，因此「全覆蓋」只能以 prose 對照人工重算，不能由 validator 重算。

| Gap | 指派 REQ | tasks | AC | 覆蓋判斷與證據 |
|---|---|---|---|---|
| G-01 | 131 | T210,T212,T222 | 229–231 | FULL（req/AC）；但 pinned PA baseline 已有 `plugin-dist/*/runtime.json` + `src/pa_ases`（loop1 commit），僅 ZIP 仍無 runtime；gap 描述對 pinned baseline 部分 stale |
| G-02 | 132 | T216,T222 | 232–234 | FULL；pinned AES 已有 `src/aes/child_runtime.py`（loop1 前已存在、loop1 又有 commits），baseline RED 需重測 |
| G-03 | 133 | T213,T214,T222 | 235–237 | FULL（req/AC）；但 pinned CKRS 426ca61 已新增 `knowledge_cli.py` 且 `builtin.py:450,455` 註冊、`knowledge_cli.py:6` import `knowledge_v1`，「無 production consumer」已 stale；殘留 `__version__=0.6.0` vs plugin.json 0.7.0 |
| G-04 | 134 | T211,T222 | 238–240 | FULL（req/AC）；pinned PA `cli.py:11-12` 已 import 全部六個 v1 模組（同時仍 import legacy），「完全無 v1 consumer」已部分 stale |
| G-05 | 135 | T209,T218,T219,T220 | 241–243 | FULL（req/AC）；T218 的 legacy-closure 目標路徑缺 scope（見 BLOCKING B01） |
| G-06 | 136 | T219 | 244–246 | FULL（req/AC）；T219 缺 child tasks 前置（B02） |
| G-07 | 137 | T219 | 247–249 | **PARTIAL / 不可施工**：mirror 需全共用檔 byte-identical，12 差異檔無 write_scope（B01）；T218 expected 卻實作 root 更新但 trace/CR 未列 T218 |
| G-08 | 138 | T217,T222 | 250–252 | FULL |
| G-09 | 139 | T222,T225 | 253–255 | FULL（req/AC）；T225 不依賴 r16 tasks（B02） |
| G-10 | 140 | T210,T212,T214,T222 | 256–258 | FULL |
| G-11 | 141 | T215,T222 | 259–261 | FULL（含 no-grant HOLD 條件正測） |
| G-12 | 142 | T212,T214,T224 | 262–264 | **PARTIAL mapping**：T219 expected 明列 `[REQ:136,137,142]` 且寫 README/CR docs，但 trace/CR tasks 無 T219；即 docs sync 工作漏列 |
| G-13 | 143 | T212,T221,T223,T225 | 265–267 | FULL（req/AC）；但 baseline RED 證據依賴舊 pin（B04） |
| G-14 | 144 | T220 | 268–270 | FULL（req/AC）；ownership map 之 capability 名稱與實際 planned 模組不對應（見 MAJOR） |
| G-15 | 145 | T221,T225 | 271–273 | FULL（req/AC）；T221 缺 T212/T215/T222/T225 前置（B02） |
| G-16 | 146 | T209,T223,T225 | 274–276 | FULL（req/AC）；T209 自持 test unreferenced、acceptance 由 T223/T225 測；T209 scope `AMBP/r16/baseline` 不存在 |
| G-17 | 143 | （REQ-143 tasks 不含 T222） | 265–267 無明列 | **UNMAPPED / PARTIAL（BLOCKING B05）**：REQ-143、AC-265..267、T212/T221/T223/T225 皆未提 legacy isolation test 語意；只有 T222 write_scope 含 `tests/test_cli_and_isolation.py`，但 T222 不是 REQ-143 trace task、也不接受 AC-265..267。legacy AC-AES-13 仍 PASS_TESTED 並要求 `test_runtime_has_no_pa_ases_or_ckrs_imports`，與 thin facade 委派 installed child 有潛在矛盾 |
| G-18 | 140 | T210,T212,T214,T222 | 256–258 | **PARTIAL**：REQ-140/AC-256..258 明示 archive deterministic/LF/固定 timestamp；但未明示 PA receipt raw hash 在 CRLF working file vs LF blob 的 normalization 與 raw byte policy；r16 sources/AC/tasks 搜尋 `CRLF`/`EOL`/`raw byte` 無對應條文（僅 REQ-152 的 raw bytes quote 不同） |

### 6.4 追溯映射不一致（已驗證）

| Task | task expected 內 `[REQ:...]` | trace tasks 實際包含 | 問題 |
|---|---|---|---|
| T218 | `[REQ:135,137]`（mirror sync、root/r16 active 更新） | REQ-135 のみ | REQ-137 trace/CR tasks 只有 T219，漏掉實際更新 root sources/dag/cases/blueprint/bundle 的 T218 |
| T219 | `[REQ:136,137,142]` | REQ-135,136,137 | trace REQ-135 收 T219 但 expected 無 135；expected 的 REQ-142（AMBP active/r16 README/CR docs sync）未列入 REQ-142 tasks/CR-R16-12 |
| T220/T221/T223 | 各自 [REQ:144]/[REQ:145]/[REQ:143] | 另有 REQ-135/143/146（audit/integration ACs） | trace 以 audit/integration 擴充 task 清單，但 task expected 未載明，文件與機器欄位不一致 |
| T235 | expected 無 `[REQ:...]`（文字只有 REQ:156 + r16 final audit） | REQ-147..156 全部 | 缺機器 tag，且 T235 expected 只說覆蓋 10 REQ，但其實際 audit test 檔承擔 16 r15 audit AC |

---

## 7. WORKSTREAMS、治理負擔與 metadata drift

### 7.1 WORKSTREAMS.tsv / WORKSTREAMS-EVIDENCE.tsv（MAJOR）

- 兩個檔與 r14 **byte-identical**（sha256 相同）；89 rows 全 `IMPLEMENTED_LOCAL_TESTED`；validator `_status_honesty` 與 `_tool_governance_check` 反而硬性要求這 89 列不變。
- r16 26 新 REQ 的 trace `workstreams` 共引用 46 個 legacy workstream IDs（BC 3、CORE 8、E 9、FDE 5、GATE 9、K 6、R0 6）；**46 個之中 0 個 `required_reqs` 含任何新 req 131–156**；9 個 GATE（FINAL,G00,G01,G02,G03,G04,G05,G08,G09）被 r15 新 REQ 使用；G03 expected 仍寫「AMBP compiled；130 REQ/208 DAG/228 AC」。
- WORKSTREAMS 沒有任何一列 task_id 是 T209–T235（只有 legacy T198–T208 等）。因此 traceability 的 workstream 欄位是「掛在舊 r14 workstream 名稱上」，不是 r16 真正新增／更新的 workstream 覆蓋；AC-306 要求「workstream（限 78 IDs）」對 r16 10 REQ 成立（26 distinct 全在 named 78），但 r15 16 REQ 混用 9 個 GATE ID（89 rows 體系）且無 remap/allowlist，與 r16 design report 自己的警告不一致。

### 7.2 治理負擔／治理過重（MAJOR，治理設計觀察）

- 26 CR rows 為 26 新 REQ 的機械 1:1 複製：summary 只是 requirement 文字截斷、closure_gate 全相同 `R16-IMPLEMENTATION-GATE`、closure_required 幾乎同一句樣板、closure_evidence 全指同一 `R16-CR-MAP.json`、owner_decision_ref 全指同一 `OWNER-AUTHORIZATION-2026-12-24-r16.md`、owner_decision_status 全相同、rollback 幾乎同一句；15 欄位 × 26 列主要是重複 metadata，缺少逐 CR 的獨立 rationale/risk/decision。
- 同一 26 REQ 同時分散在 sources requirements、TRACEABILITY.tsv、scope outcomes(26+130)、oracle cases(78)、acceptance cases(306)、R16-CHANGE-REQUESTS(26)、CR-MAP(26)、dag tasks(235)、blueprint/pack 4 份、openspec 4 份；治理負擔主要是重複校驗面而非決策資訊。
- validator 內建 `governance_weight` 指標：`overhead_ratio=2.333`（threshold 3.0）、`tools=229`、`adr=30`、`named_workstreams=78`、`gates=11`、`new_daemon/new_planner/new_scheduler=0`、`alias_disposition_conflicts=0`、`tools_missing_adr=0`，無 flag；此為機器門檻 PASS，但無法反映上述 26 份樣板 CR 與 legacy workstream 重用的語意負擔。

### 7.3 Ownership map / 其他 metadata

- `governance/OWNERSHIP-ENFORCEMENT.json` 的 `capability_owners` 新增 `intent_fidelity_v1`→AES-PA-ASES、`intent_evidence_store_v1`→AES-CKRS、`intent_binding_gate_v1`→AES；但 T226–T235 planned write_scope 沒有任何同名模組（PA 實際是 intent_anchor_v1/intent_projection_v1/intent_delta_v1/intent_migration_v1/intent_compatibility_v1；AES 實為 intent_binding_v1/intent_handoff_v1/intent_governance_v1/intent_audit_v1/control_ledger.py；CKRS 實為 knowledge_v1/r5_contracts/knowledge_cli）。capability 名和 canonical path/tests 無映射，且 validator 只檢查這三個 string→owner 固定值。
- `MASTER-BLUEPRINT.md §6` 宣稱 15 類自檢「全部由 validation/validate_r16.py 與 negative harness 驗證」，但 R16-SELF-CHECK.json 的 `checks` 只有 8 組：bundle、intent_fidelity、lineage_and_counts、scope_and_ownership、scope_oracle_contract、source_reverse、status_honesty、tool_governance_anti_degradation；feasibility、internal conflict、blocker linkage、integration regression、destructive gap 等 15 軸沒有獨立 named check/receipt（tool_governance 內有 native_e2e_ok/unattended_ok 子欄位，仍非 15 類完整對應）。
- `governance/R16-DECISION-RECORDS.json` DR-R16-004 state=`PROPOSED`、approved_by=null，chosen：「不固定；列為 AI_PROPOSAL/PROPOSED，待 Owner DecisionRecord 另核准」；README.md:13 明示版本／SemVer／版本列車未由 Owner 固定；但 AC-235（cases.tsv:236）要求「全一致為 0.8.0」、T214（dag.tsv:215）expected「runtime __version__=0.8.0；release_tag v0.8.0」、T225（dag.tsv:226）write_scope `RELEASE-v1.1.0.md`/`release/aes-1.1.0-plugin.zip`、REQ-131 0.6.0/0.5.0 目標；與 REQ-156「版本/發布宣告需 Owner decision、AI 不得自批」及 README 明示衝突。
- `R16-ADDITIVE-DESIGN.json` / design report 的 tasks `depends_on` 與實際 built dag 不一致：T226 設計 2 deps vs built 24；T228 2 vs 15；T229 1 vs 19；T230 2 vs 16；T231 4 vs 45；T232 5 vs 31；T234 3 vs 4；T235 4 vs 9；共 8 個 task 設計依賴被 build 加上 legacy/transitive deps（屬歷史 design artifact drift，非阻斷）。
- `evidence/research-run` 的 reviewer-r2 審查主體是 clean worktree `1d64a46` 的 dirty diff（` M src/aes/full_scope.py` + untracked `AMBP/r16/` + test），其 verdict/收據對應 `1d64a46`，實際交付 commit 為 `4ddb4dd` 與其上 docs commits `60b2c77`；沒有針對 `4ddb4dd`/`60b2c77` commit 的 fresh review receipt（provenance drift，MINOR/治理）。
- r17 `GOAL.md` baseline 寫「AMBP r16 `4ddb4dd…` / branch `ambp-r16-20261224`（AES）」，但 `workstreams/r17ws/AES` 實際 branch `ambp-r17-20261225`、HEAD `60b2c77…`（`4ddb4dd` 後 2 個 evidence/docs commits；`ambp-r16-20261224` 與 `ambp-r17-20261225` 目前同指 `60b2c77`）；r17 文件 metadata drift（MINOR，可修）。

---

## 8. Stale / doc drift 清單（可修，多為 NON-BLOCKING）

| 位置（r16 相對路徑） | 現況 | 應為／實際 | 影響 | 分級 |
|---|---|---|---|---|
| `README.md:25` | 「自檢與 12 類 negative mutants」 | `evidence/R16-NEGATIVE-TESTS.json` `mutant_count=21`、21 cases、`all_rejected=true` | 描述 count drift | 非阻斷（r16 reviewer-r2 已知 N2） |
| `GOAL.md:6` | 「12 negative mutants」 | 同上 21 | 同上 | 非阻斷 |
| `sources.json:2293` component role | 「12 類負測」 | 同上；已鏡像到 `blueprint/03-architecture-contracts.md:19` 與 `bundle/packs/03-architecture-contracts.md:19` | 若不改 sources 重建，bundle digest 會再變；需同步 rebuild | 非阻斷（需 additive 重建才能修） |
| `evidence/research-run/*`（CLOSEOUT/HANDOFF/TASKS/SESSION-STATUS/delivery-manifest） | 多處提「12 negative mutants」殘留 N2 | 21；historical r16 evidence 本身已記錄為 residual，禁止改寫歷史 bytes | 僅供 errata 附註 | 非阻斷（歷史） |
| `evidence/research-run/scripts/build_r16.py:405,792,806` | build script 仍寫 12 類／12 negative | 21 | rebuild 會再產生 stale 文字 | 非阻斷（下次 rebuild 要修） |
| `AMBP/r16` design evidence tasks deps vs built dag | 8 tasks design deps 少於 built | built deps 見 §7.3 | 可重算性/文件漂移 | 非阻斷 |
| `R16-ADDITIVE-DESIGN` / `R16-DESIGN-LANE-REPORT` 「T226..T235 write_scope 彼此不重疊」 | 字面 true（僅 r16 彼此）；「全部 task ...逐檔明列」不實 | T211/T210/T218/T225 仍有目錄級 scope；交叉 6 task-pair overlap | 治理/scope 描述 drift | 非阻斷（MAJOR 相關） |
| `GOAL.md`（r17 run，非 r16） baseline | AES 4ddb4dd / branch ambp-r16-20261224 | 實際 r17ws HEAD 60b2c77 / branch ambp-r17-20261225 | baseline 指紋不一致 | 非阻斷（r17 doc fix） |
| `sources.json` line refs | r14 old source_refs 如 `sources.json U31/U32` 不是檔案路徑（legacy 107–130） | validator 視為 legacy token；new reqs source_refs 均有對應檔案 | 非本次新缺陷，記錄供源反向審查 | 觀察 |

**12 vs 21 分級：** 明確是文件描述 drift，不影響 self-check/negative/計數/digest；可於 r17 additive 重建修正，**NON-BLOCKING**。但若 r17 以 r16 sources 重建而未同步修改這 4 處（README/GOAL/sources component role/blueprint+pack mirror），會繼續把 stale 文字帶進 r17，故列為必須處理的 doc fix。

---

## 9. BLOCKING findings（6）

### AUD-B01 — REQ-137/135 mirror 與 legacy-closure 無授權 write_scope 可完成（BLOCKING）

- **證據：**
  - `AMBP/r16` 非 evidence 與 root 共用 35 檔，28 檔 byte 不同；其中 12 差異檔不在任何 T209–T235 AES scope（清單見 §4.5）。
  - T218 write_scope 有 `AES::AMBP/traceability`（不存在 path），沒有 `AMBP/TRACEABILITY.tsv/.md`、`AMBP/full_scope/**`、`AMBP/full_scope_spec.json`、`AMBP/GOAL.md`、`AMBP/MASTER-BLUEPRINT.md`、`AMBP/openspec/**`、`AMBP/governance/OWNERSHIP-ENFORCEMENT.json`。
  - T218 expected 要求 active root DAG 歷史 T138–T149 收斂 closure-only 指向 `AMBP/r16/legacy-closure`，但該目錄不存在且不在任何 task scope。
  - AC-247/249（cases.tsv 對應 REQ-137）要求 root 與 r16 逐檔 byte-identical、undeclared active pair=0。
- **影響：** T218/T219 在授權 scope 內無法使 AC-247/249 PASS；若施工者順手改未授權 root 檔即違反 single-owner/write_scope fail-closed；若不改則 mirror gate 必 FAIL。屬不可施工。
- **修正建議：** 在 r17 additive scopes 補齊所有需更新的 root AMBP 檔案（或把 T218 scope 明列完整路徑清單，勿用 typo 目錄）；建立 `AMBP/r16/legacy-closure/` 於 scope；同步修正 REQ-137 trace/CR task list 包含 T218（見 M02）。

### AUD-B02 — DAG 缺邊：T235/T225 兩個終點互不等待、T235 缺 11 個 r15 前置、T219/T221 缺 child/receipt 前置（BLOCKING）

- **證據（已重算 ancestors）：**
  - T235 的祖先不含 `T212,T214,T215,T218,T219,T220,T221,T222,T223,T224,T225`；但 `v1/tests/test_ambp_r16_final_audit.py`（T235 唯一 write_scope）是 26 個 audit AC（16 R15 + 10 R16）唯一 planned verification。
  - T225 的祖先不含任何 `T226..T235`；T235 也不依賴 T225。全 DAG 無單一 terminal 涵蓋 156/235/306。
  - T219 deps 只有 T218；缺 `T210..T215,T222` 等；T221 deps 為 T210,T211,T213,T214,T216,T217,T220，缺 `T212,T215,T222,T225`。
  - 66 條 acceptance-task→AC 之 test owner 不在 accepting task 祖先鏈上（§5.2）。
- **影響：** DAG 排程可讓最終審計/release gate/CR amendment 在必要 child 施工與 receipt 之前執行，audit AC 或 closure gate 會讀不到應存在檔案；兩個 terminal 無法形成單一 final gate，違反「all AC pass、全量 closure」。
- **修正建議：** 補 `T235 depends_on` 至少加入全部 r15 實作/gate tasks（或拆分 r15/r16 audit 檔由對應 tasks 各自擁有）；建立單一 final gate（T225 或新增 T236）依賴 T225 與 T235 及所有 tasks；補 T219→child tasks、T221→T212/T215/T222/T225；重新以 DAG reachability 驗所有 accepting task 之 test owner 為其祖先或自己。

### AUD-B03 — Child-owned REQ 的 78/78 AC 驗證全落 AES `v1/tests/`，child repo 零 AC 測試；36 個 test scope 未被任何 AC 引用（BLOCKING）

- **證據：**
  - 全部 78 新 AC 的 planned path 都是 AES repo `v1/tests/...`；53 個 distinct path 全屬 AES tasks（T216/T217/T220/T221/T222/T223/T229/T231/T232/T233/T235）；oracle 78/78 `test_node` 亦同。
  - 8 個 child-owned REQ（PA：131,134,147,148,149,155；CKRS：133,152）共 24 AC，無任何 test path 在 AES-PA-ASES 或 AES-CKRS。
  - child tasks T210–T214、T226–T234 的 write_scope 內新增/修改 test 檔（如 T226 `tests/test_intent_anchor_v1.py`、T230 `plugin-dist/ckrs/tests/test_intent_evidence_span.py`、T213 `test_runtime_version_contract.py`）未被任何 AC verification/oracle 引用。
  - 36 個 write_scope test-like `.py` 未被任何 AC 引用（12 existing + 24 new）；70/112 acceptance links 不在該 accepting task scope。
- **影響：** child owner task 不能在自己的 repo/scope 內產出或關閉自己被指派的 AC 驗收；「需求 owner repo → task → AC → planned test path」在 8/26 新 REQ 斷鏈。單一 owner 只能說 test owner 是 AES，不是 requirement/implementation owner；施工與驗收責任分離，容易被誤判 child task PASS。
- **修正建議：** 為 child-owned REQ 把至少 pos/neg（或 child unit）驗證落於 child tasks 的 child test paths（或以明確 cross-repo binding 欄位雙向聲明由 AES integration suite 接受，並在 CR/trace/oracle 記 owner）；把 orphan test scope 對應到 AC 或標 supporting test；更新 REQ-143/AC 測試映射。

### AUD-B04 — 基線 RED 證據 (6d38d96/7104d26/6333584) 與 r16 pinned baseline (1d64a46/426ca61/da459e5) 不一致，無 refresh baseline lock/RED（BLOCKING）

- **證據：**
  - r15 plan §2.1 / `handoff/validation/baseline-lock.json` pin：AES `6d38d962…`、CKRS `7104d26…`、PA `6333584…`；r15 baseline report `handoff/validation/raw/baseline-report.json` `snapshot.commits` 同此三 SHA，25 cases 2 pass / 23 fail（R-18,R-20 pass），`snapshot.mode=git-archive-committed`。
  - r16 REQ-146（sources）與 T209 expected pin：AES `1d64a46…`、CKRS `426ca61…`、PA `da459e5…`；GOAL baseline 同；r16 evidence `R16-PA-COMPILE-RECEIPT` 等亦以新 baseline 為準。
  - 實際 git diff：AES 6d38d96..1d64a46 5 commits / 745 files changed；CKRS 7104d26..426ca61 1 commit（新增 `knowledge_cli.py`、`test_knowledge_cli.py`、修改 builtin.py、plugin.json）；PA 6333584..da459e5 2 commits / 103 files（新增兩 plugin runtime.json + `src/pa_ases` 整棵、版本化 loop1 zips、plugin.json 0.5.0/0.4.0 loop1）。
  - 已驗證 pinned worktree 實際狀態：CKRS `plugin-dist/ckrs/plugin.json` version 0.7.0、`__init__.py` `__version__=0.6.0`、`knowledge_cli.py` import knowledge_v1 且 `builtin.py` 註冊 `knowledge-cli`；PA `plugin-dist/pa-ases-blueprint-compiler/runtime.json` 已存在且 kind/plugin_version/runtime_root/runtime_digest 齊全，`plugin-dist` dirs 含 `src/pa_ases` (53 files)，但 `plugin-dist/*.zip` 8/10 entries 仍無 runtime/ src；PA `cli.py:11-12` import 六個 v1 模組（同時 import legacy）。
  - r15 INNER-CHAIN-REMEDIATION-PLAN §2.2 明講 loop1 commits 426ca61/e8c2fa3 只能 potential overlap，須 `refresh_baseline_lock.py` 重新鎖定並重跑 preflight/baseline/post；r16 baseline 內無新 baseline-lock／新 RED raw／re-baselined oracle 檔。
- **影響：** AC-265/T223 要求的「committed HEAD baseline RED、fixed GREEN、negative mutant 全拒」目前引用的 23 fail 結果不是在 r16 pinned commits 上量測；部分 r15 gap 描述（G-01/G-03/G-04 等）對 pinned baseline 已過時（部分 positives 已綠或半綠）。照抄舊 RED 會變成假 baseline 證據；重跑可能不是 16 REQ 全部 RED。
- **修正建議：** 以 r16 pinned commits 重新執行 refresh_baseline_lock / baseline harness 並保存 raw receipt（列明哪些 r15 cases 仍 RED、哪些因 loop1 已 GREEN 或需改為回歸斷言）；更新 G-01/G-02/G-03/G-04 的 wip_status 與 REQ/AC 期望，勿把舊 baseline RED 當新基線證據。

### AUD-B05 — RCA gap G-17 未映射到任何 requirement/task/AC，且與 legacy AC-AES-13 衝突（BLOCKING）

- **證據：**
  - `handoff/baseline/gap-register.json` G-17：legacy AES isolation test forbids static child imports, conflicting with thin facade delegation; must test absence of domain implementation instead；指派 REQ-143。
  - REQ-143 text、AC-265/266/267 expected（cases.tsv:266–268 row）全無隔離測試／`test_cli_and_isolation.py`／`test_runtime_has_no_pa_ases_or_ckrs_imports` 字樣；以 `Select-String` 掃描 r16 sources/cases/dag 僅 legacy AC-AES-13（REQ-010）及 legacy verification 提到該函式。
  - REQ-143 trace tasks = T212,T221,T223,T225；T221/T223/T225 write_scope 均無 `tests/test_cli_and_isolation.py`；唯一包含此檔的 T222 不在 REQ-143 trace/CR tasks，也不接受 AC-265..267。
  - 現行 `workstreams/r17ws/AES/tests/test_cli_and_isolation.py::test_runtime_has_no_pa_ases_or_ckrs_imports` 仍以 regex 禁止 src/aes/*.py 任何 `from|import pa_ases|ckrs`；legacy `acceptance/cases.tsv` 的 AC-AES-13（PASS_TESTED）仍將它列為 verification。
- **影響：** r16 宣稱 G gaps 全覆蓋不成立；施工 T222 若因 installed-only E2E 需要改此檔，沒有任何 task expected/AC 要求變更或保護測試語意；若不改，legacy test 可能與 thin facade delegation 衝突。REQ-143/T223 的 anti-regression 也不會驗到 G-17 定義的正確替代檢查（absence of domain implementation）。
- **修正建議：** 在 r17 additive 版本把 G-17 明列到 REQ-143（或新 REQ）與對應 task/AC（例如 T222 或新增 T223 子項）：要求更新 legacy isolation test 為「AES 無 domain implementation / 只允許 thin facade 委派」並保留 legacy 歷史 receipt 解說；同步修正 trace/CR tasks。

### AUD-B06 — 版本／SemVer 內部衝突：DR-R16-004 PROPOSED「未固定」vs AC-235/T214/T225 硬編碼 0.8.0/1.1.0（BLOCKING）

- **證據：**
  - `governance/R16-DECISION-RECORDS.json` decisions[3] `DR-R16-004`: `state=PROPOSED`、`approved_by=null`、`authority=AI_PROPOSAL`，chosen「不固定；列為 AI_PROPOSAL/PROPOSED，待 Owner DecisionRecord 另核准；r16 僅保留 planning label 與 semver 候選」。
  - `README.md:13`：「版本／SemVer／版本列車未由 Owner 固定；AI 提案只能 PROPOSED」。
  - `acceptance/cases.tsv:236` AC-AES-235 expected：「…全一致為 0.8.0」；`dag.tsv:215` T214 expected：「…runtime __version__=0.8.0；receipt 綁 … release_tag v0.8.0 …」；`dag.tsv:226` T225 write_scope `AES::RELEASE-v1.1.0.md`、`AES::release/aes-1.1.0-plugin.zip`；REQ-131 目標 Compiler 0.6.0/FDE 0.5.0；REQ-133 CKRS 0.8.0。
  - REQ-156/AC-304/305 要求版本／freeze／release 宣告需 Owner decision/CR ref，AI 不得自批；版本字串冒充 Owner decision 需 fail。
- **影響：** 施工若按 AC-235/T214/T225 硬編碼 0.8.0/1.1.0 出貨包與 release docs，即無 Owner 核准的版本列車；若不照做，AC/T expected fail。形成內部矛盾與治理 gate 自相衝突（亦影響 T225 final acceptance 與 REQ-140/142 版本一致性）。
- **修正建議：** 二選一並一致化：(a) 另立 Owner DecisionRecord 明確批准 0.6.0/0.5.0、CKRS 0.8.0、AES 1.1.0 版本列車；或 (b) 將 REQ-131/133/140/142、AC-235、T214/T225 的版本參數化為「由 lock/version.json 注入之一致新 SemVer，不得等於歷史版本」，移除 hardcoded 0.8.0/1.1.0，並在 T235 governance 檢查版本決策來源。

---

## 10. 非阻斷 findings（MAJOR 12 / MINOR 3 摘要；完整結構見 findings.json）

| ID | 等級 | 主題 | 主要證據 |
|---|---|---|---|
| AUD-M01 | MAJOR | WORKSTREAMS/evidence 全量沿用 r14，new REQs 掛 legacy workstreams | §7.1；89 rows byte-identical；46 used、0 required_reqs 含新 req；9 GATE；G03 130/208/228 |
| AUD-M02 | MAJOR | trace/CR task 清單與 expected `[REQ]` 不一致 | T218 missing REQ-137；T219 expected REQ-142 not in trace tasks；T219/220/221/223 tags vs trace 不一致；T235 無 tag |
| AUD-M03 | MAJOR | 目錄級／重複 scope 與 DAG-ordered overlap | T211 `src/pa_ases` × T226/T227/T228/T234；T213×T230 knowledge_cli/knowledge_v1；T217×T231 cli.py |
| AUD-M04 | MAJOR | F-02 僅覆蓋 10 r16 新 REQ，r15/r14 requirements 仍 {id,text} | REQ-148「每條 r16 新增需求」；AC-282 audit 只 10 REQ |
| AUD-M05 | MAJOR | G-18 raw receipt EOL/raw byte policy 未明列 | REQ-140/AC-256..258/tasks 搜無 CRLF/EOL；僅 archive LF |
| AUD-M06 | MAJOR | 15 類自檢 overclaim：validator 只有 8 個 check group | MASTER-BLUEPRINT §6 vs `R16-SELF-CHECK.json.checks` 8 keys；缺 feasibility/conflict/blocker linkage 等獨立 receipt |
| AUD-M07 | MAJOR | orphan planned tests / audit 檔名不一致 | T220 `test_req_144_audit.py`、T221 `test_req_145_audit.py` 不在任何 AC；24 新 test files unreferenced；全 36 |
| AUD-M08 | MAJOR | ownership capability labels 無 canonical path/tests 對應 | `intent_fidelity_v1`/`intent_evidence_store_v1`/`intent_binding_gate_v1` vs planned module names |
| AUD-M09 | MAJOR | 歷史 bytes 衝突：T212 覆寫已存在 PA release-receipt path | pinned PA `delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json` 已存在（0.5.0/0.4.0）；REQ-140 指定同路徑重用；REQ-142 說歷史 evidence additive errata 不改寫歷史 bytes |
| AUD-M10 | MAJOR | rollback 不完整（T218/T225/T212/T214） | T218 rollback 只刪 r16 dir/checker 未還原 root AMBP；T225 rollback 只撤回新增 final-acceptance/manifest 未還原 core/AES.lock/profile/release-pin/evidence；T212/T214 覆寫既有 receipt 無還原 |
| AUD-M11 | MAJOR | 治理重複／樣板 CR（治理過重） | §7.2；26 CR 全同 gate/evidence/status/owner-decision；15 欄位重複；validator ratio 2.333≤3.0 PASS 但資訊冗餘 |
| AUD-M12 | MAJOR | scope token typo/不存在的目標路徑 | T218 `AMBP/traceability`、`AMBP/r16/legacy-closure`；T209 `AMBP/r16/baseline`；T225 `evidence/remediation/subject` |
| AUD-N01 | MINOR | 12 vs 21 negative mutants 文件 drift | README:25、GOAL:6、sources:2293→blueprint/03:19 & bundle/packs/03:19；research-run script lines；歷史 evidence residual |
| AUD-N02 | MINOR | baseline/review commit/branch metadata drift | r17 GOAL 4ddb4dd vs HEAD 60b2c77、branch label；r16 reviewer-r2 subject 1d64a46 dirty vs delivered 4ddb4dd/60b2c77 |
| AUD-N03 | MINOR | design evidence deps 與 built dag 不一致 | 8 tasks（T226/228/229/230/231/232/234/235）design deps 2/2/1/2/4/5/3/4 vs built 24/15/19/16/45/31/4/9 |

### 其他通過/差異說明

- **26 條 CR 的 unmapped/partial：** link-level 0 unmapped；但 CR tasks 繼承 trace 對 T218/T219 的漏列（AUD-M02），且全部 CR summary/closure evidence 樣板化（AUD-M11）。
- **F-01..F-08：** 8/8 有 requirement 覆蓋；F-02 partial（AUD-M04），其他 7 項在 requirement/AC 文字層 full。**不宣稱實作已通過**（PLANNED）。
- **G-01..G-18：** 18/18 在 gap register 有指派 REQ；requirement/AC 層 16 full/conditional、G-17 partial/unmapped（AUD-B05）、G-18 partial（AUD-M05）、G-07 不可施工（AUD-B01）；且 G-xx 無 r16 machine-readable mapping。
- **RESULT：** r16 是「可重算的 PLANNED construction baseline」，但不是「roll-out feasible without remediation」；6 blocking 需在 r17 additive 修補／重算後再進施工。

---

## 11. 已驗證 vs 推論（明確區分／限制）

**已實際驗證（本 lane 重算）：** 計數與 parity、bundle/source manifest hash、owner auth sha、scope/oracle parity、DAG missing/cycle/reachability、27 新 task owner/scope tokens、78 AC planned test path repo/owner、36 unreferenced test paths、70/112 acceptance link 統計、WORKSTREAMS 89 rows 與 required_reqs 統計、F/G nominal mapping（依 sources/gap register/prose）、mirror 35 共用/28 差異/12 差異無 scope、基線 commit 內容差異（git diff/log/cat-file）、pinned PA/CKRS 檔案狀態（read-only grep/zip listing）、stale 字串位置、validator self-check fresh PASS 與 digest 相同、negative committed==baseline JSON 相同。

**推論（未執行產品）：** r16 新 AC 的實際 RED/GREEN 結果、child runtime 安裝行為、PA/CKRS/ AES 產品 build 結果、r17 施工後能否通過 T223/T232/T235 tests；以上皆 `PLANNED`／未實作，不在本報告宣稱 PASS。版本衝突對實際打包的影響、mirror 不可施工的後果、DAG 缺邊導致的錯誤排程結果屬依已驗證結構之工程推論，已在 findings 中標示。

**未修改 canonical：** 本 lane 只寫 `research/aes-ambp-r17-upgrade-2026-12-25/lanes/audit-feasibility/**`。證據檔：`_work/results1.json`、`_work/results2.json`、`_work/audit1.out.txt`、`_work/recheck-self-check.json`、`_work/audit*.py`、`findings.json`。
