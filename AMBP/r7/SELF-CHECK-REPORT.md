# AMBP r7 自檢與修補報告（Self-Check Report）

- 定案：AMBP `2026.12.21-r7`；product version `0.5.0`；AMBP governance `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（主用＋可執行施工）；package release 維持 `MAIN_PRIMARY_RELEASED_V0_5_0`；R2-P8 `AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`（runtime 未實作前 PLANNED）。
- Bundle：`210291a570e5e728ce325b2032400c70cd4bc9c1b8375330eb4f304f07ea0a99`（content `6145a1a5f0ce17c4333be4228e680479962f5750f28f4ae219e66bc06a274623`，6 members，revision `2026.12.21-r7`），由 PA-ASES Blueprint Compiler 0.3.4 重建。
- 來源計數：20 turns／47 REQ／50 DAG／76 AC；新 REQ-AES-037..047、T39–T50、AC-AES-59..76（6 DOC_CONTRACT_TESTED＋12 PLANNED）。

## 1. 破壞性缺漏測試（Destructive Gap Tests）
- 既有負測：bundle tamper／unexpected member／missing member／duplicate／unsafe path／empty role 全部拒（`tests/test_manifest_bundle.py`）。
- 新增負測：r7 版本／digest／status 飄移、P8 runtime 誤標 PASS_TESTED、退役 claim 重現、工具未安裝誇稱、remote/local CKRS tree mismatch 未登錄 → 均由 `tests/test_ambp_r7_upgrade.py` 檢出或 CR 登錄。
- 詳細 10 案見 `AMBP/r7/DESTRUCTIVE-GAP-TESTS.json`。

## 2. 來源反向檢查（Source Reverse Check）
- 正向：`sources.json` → PA-ASES compile → `bundle/packs/*`、`dag.tsv`、`discovery.json` → `AMBP/acceptance/cases.tsv`、`openspec/.../spec.md`、`blueprint/01..04`。
- 反向：spec `### Requirement: REQ-AES-037..047` ↔ sources requirements ↔ cases.tsv requirement ↔ bundle pack02/04 ↔ blueprint 02；全部對應；AC-33 歷史文字不改寫，新增 AC-76 記錄 r7 計數。
- 上游 `PA-ASES_Workspace`／`CKRS_Workspace`／`AES_Workspace/source` 唯讀未改。

## 3. 整合／升級回歸審查（Integration/Upgrade Regression Review）
- AES pytest 全套（含 r6 回歸＋r7 新測）：**151 passed, 1 skipped in 27.92s`evidence/tests/pytest-v07.txt`、`evidence/tests/pytest-v07-receipt.json`）；doctor ok、bundle verify ok、e2e_demo 重生 r7 evidence、manifest 293 files verified、secret scan 0 findings；lock/profile/plugin-dist runtime 同步。
- 保留 r6 與 v0.3/v0.4/v0.5 evidence 不改寫；新 evidence 以 `evidence/r7/`、`evidence/tests/pytest-v07.*` 版本化。

## 4. 飄移審查（Drift Review）
- 版本：`src/aes/__init__.py`、profile、lock、sources、bundle 全部 `2026.12.21-r7`；`product_version=0.5.0` 全部一致；`pyproject.toml` 0.5.0 不變。
- Digest：bundle.json、lock.json、e2e-summary.json、ambp-bundle-verify.json、plugin-dist runtime 全部 `210291a570e5e728ce325b2032400c70cd4bc9c1b8375330eb4f304f07ea0a99`。
- 狀態：AMBP `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`；package `MAIN_PRIMARY_RELEASED_V0_5_0`；R2-P8 `AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`；runtime P8 仍 PLANNED。
- 差異登錄：remote CKRS tree `b5a4a6a` vs profile pin `6fbabda` → `BINDING_MISMATCH` 已列 `CR-U05`／`TOOLCHAIN-COVERAGE.tsv`／AC-AES-75 PLANNED。

## 5. 需求覆蓋審查（Requirement Coverage Review）
- REQ-AES-037..047 全部在 blueprint/02、spec.md、bundle pack02；每條有 T39–T50 與 AC-AES-59..76 對應（見 `AMBP/r7/BLUEPRINT-TRACEABILITY.tsv`）。
- 藍圖 phase：I00–I11、P0–P9、C00–C10 全列於 traceability matrix；T-G01..T-G30／TT01..TT25／T01..T26 以群組對應。

## 6. 工具、技術、選型、工作流、開源項目覆蓋度、具名與防降級審查
- 具名矩陣見 `AMBP/r7/TOOLCHAIN-COVERAGE.tsv`：AES 0.5.0（remote+repo）、CKRS 0.5.0（local 6fbabda；remote b5a4a6a mismatch）、PA-ASES Blueprint Compiler 0.3.4、FDE Stack 0.1.0、QMD 2.9.0 READY、ripgrep 15.2.0、Python 3.11.9、pytest、Node、git、GitHub Actions validate（candidate/not required）、gh CLI MISSING、CKRS specialists 7 wired／5+ NOT_INSTALLED、OIRP/AIKD/SBB/RCA/CEE 加嚴 PLANNED。
- 防降級：不新增第四功能 plugin／runtime／scheduler；CEE DESCRIPTIVE_ONLY；不自動安裝工具；未實作不得 PASS_TESTED；不恢復撤回之相對優勢比較；不宣 host attestation／J5／license 變更。

## 7. 落地可行性檢查（Feasibility）
- 每個 REQ 均有 task（T39–T50）、write_scope、exit gate、AC；既有 runtime 不變，P8 以 references／薄 skill 候選方式施工；rollback 為 revert r7 commit 或回 r6 bundle `016fd307…`／v0.4 baseline，不改 tag v0.5.0。
- 未新增工期／成本虛構估算；阻塞條件（缺 host native plan、PA HOLD/J5、CKRS tree mismatch、CKRS 兩紅 CI）均明列 PLANNED／HOLD。

## 8. 單一 Owner／Native E2E／無人值守／衝突／阻斷／鏈路／治理過重
- 單一 Owner：Owner 2026-12-21 預授權 `OWNER-AUTHORIZATION-2026-12-21-r7.md`；Main 唯一 canonical writer；不新增第二 Goal/Plan 或可寫清單。
- Native E2E：維持 `LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION`；`host-probe` plan_available=false → M1 portable；M2/M3/M4 需 HostCapabilityReceipt（PLANNED AC-68）。
- 無人值守：bounded loop ≤3 rounds／2 strategies／early stop／resume 不重置／UNKNOWN 擋重送維持；高自動化邊界在 AMBP 明示，不授予無限權限。
- 衝突：v0.5.0 package release（歷史）vs AMBP r7 主用可施工 → 以狀態分離裁決；舊 AC-01..58 不改寫。
- 阻斷／鏈路：CR-U04 同 DB 接縫、CR-U05 tree mismatch、CR-U02 CKRS 兩紅、CR-U11 host native、CR-U12 PA J5/HOLD、CR-U10 加嚴、CR-U06 OIRP/AIKD 缺件；全部列 PLANNED／HOLD 並在 CR register／traceability 可追。
- 治理過重：本輪僅新增 1 CR（CR-AES-022）＋1 Owner authorization；不新增 required check／plugin／runtime；LOOP 上限 3 iterations，實際 3 iterations 完成（見 `evidence/r7/LOOP-LOG-v0.5.0-r7.md`）。
