# AMBP r7 飄移與覆蓋審查（Drift & Coverage Audit）

## 1. 需求覆蓋審查
- 來源：`AMBP/sources.json` r7 = 20 turns／47 REQ／50 DAG／76 AC。
- REQ-AES-001..036（r6 歷史）保留；REQ-AES-037..047（r7 新增 11 項）全部出現在 `AMBP/blueprint/02-domain-requirements.md`、`AMBP/openspec/changes/build-aes/specs/aes/spec.md`（`### Requirement: REQ-AES-037..047`）與 bundle `packs/02-domain-requirements.md`。
- AC-AES-59..76（18 項）全部出現在 `AMBP/acceptance/cases.tsv` 與 bundle `packs/04-implementation-verification.md`；DOC_CONTRACT_TESTED（59、69、70、71、73、76）與 PLANNED（60–68、72、74、75）分列。
- 每個 REQ-AES-037..047 至少對應 1 個 DAG 任務（T39–T50）與 1 個 AC；反向：每個新 DAG 任務有 write_scope 與 expected。

## 2. 飄移審查（revision/version/digest/status）
- `src/aes/__init__.py` AMBP_REVISION、`core/profiles/aes-joint.json` ambp_revision、`core/AES.lock.json` components.AES.ambp_revision、`AMBP/sources.json` revision、bundle.json revision 全為 `2026.12.21-r7`；product_version 全為 `0.5.0`。
- bundle_digest／content_digest 在 bundle.json、lock.json、e2e evidence 與 plugin-dist runtime 一致（見 evidence/r7/SELF-CHECK.json）。
- 歷史 r6 evidence 與 v0.3/v0.4/v0.5 evidence 保留不改寫；舊 AC-01..58 不改寫。

## 3. 來源反向檢查
- 反向：bundle pack 內每個 REQ/AC → sources.json → spec/cases.tsv 一致；sources acceptance expected 與 cases.tsv expected 逐字相同。
- 藍圖來源：三藍圖（bp_global r2 / bp_ckrs r1 / bp_pa r1）→ `AMBP/r7/BLUEPRINT-TRACEABILITY.tsv` 的 blueprint_id/phase/req/dag/ac 對應；未把藍圖候選誤寫為正式 AMBP 已完成 runtime。
- 上游唯讀：PA-ASES_Workspace／CKRS_Workspace／AES_Workspace/source 未修改。

## 4. 內部衝突與阻斷
- 衝突已裁決：v0.5.0 package release（已發布）vs AMBP r7 主用可施工（新定案）→ 狀態分離：package release 不變、AMBP r7 = AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION、R2-P8 = AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED。
- 已知阻斷（保持 OPEN，未偷渡 PASS）：CR-U04 同 DB 接縫、CR-U05 remote CKRS tree mismatch、CR-U02 CKRS 兩紅、CR-U11 host native plan、CR-U12 PA J5/HOLD、CR-U10 paases evidence 加嚴、CR-U06 OIRP/AIKD 缺件。
- 鏈路：AES CLI/doctor → AMBP bundle → profile/lock → tests → evidence → manifest；`plugin-dist/aes/runtime` 同步 r7。

## 5. 治理過重檢查
- 新增僅 1 個 CR（CR-AES-022）＋ 1 份 Owner authorization；不新增 plugin／runtime／scheduler／required check；不自批 formal qualification/J5；不重跑無限 LOOP（本輪最多 3 iterations，實際見 LOOP-LOG）。
- 自檢矩陣見 SELF-CHECK-REPORT.md；未把文件契約測試當 runtime PASS。

## 6. 工具／技術／選型／工作流／開源項目覆蓋
- 見 `AMBP/r7/TOOLCHAIN-COVERAGE.tsv`：已安裝（AES/CKRS/PA/Compiler/FDE/QMD/rg/Python/pytest/Node/git）、MISSING（gh CLI）、NOT_INSTALLED（部分 CKRS specialists）、PLANNED（OIRP/AIKD/SBB/RCA/CEE 加嚴）、NOT_REQUIRED（CI hardening optional）。
