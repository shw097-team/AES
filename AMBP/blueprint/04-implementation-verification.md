# 04 — Implementation & Verification（AES v0.9.0／AMBP 2026.12.21-r10）

## 1. P8 runtime 實作落點

| AC | 功能 | 實作／測試 |
|---|---|---|
| 60 | 同 DB goal binding／activation 單一權威 | `src/aes/round_guard.py`、`plan_registry.py`、`orchestrator.py`；`tests/test_vnext_control_seams.py` |
| 61 | OIRP role strict projection／AI 不升 explicit／反向閉合 | `AES-PA-ASES/src/pa_ases/compiler.py`、`oirp.py`；`tests/test_oirp.py` |
| 62 | AIKD DOC-00／EEE／12-slot／NRTV 介面 | `AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/aikd.py`；`tests/test_r2p8_aikd.py` |
| 63 | CEE DESCRIPTIVE_ONLY／evidence-verify 加嚴 | `src/aes/cee.py`、CKRS `r5_contracts.py`、evidence references；`test_cee.py`、`test_v041_evidence_axes.py` |
| 64 | SBB 四狀態機／per-tool gates／不自動安裝 | `AES-PA-ASES/src/pa_ases/sbb.py`；`tests/test_sbb.py` |
| 65 | RCA R0–R3／八責任／C08／oracle 不變 | `AES-PA-ASES/src/pa_ases/rca.py`、`.codex/agents/rca_investigator.toml`；`tests/test_rca.py`、CKRS C08 |
| 66/74 | strict gate trusted root/DB/ACL/fencing；expected IDs／raw；exact members | `paases_evidence.py`、`paases_bridge.py`、PA `gate.py`、`assure.py`、`deliver.py`；對應 P8 tests |
| 67/75 | strict_guard 接入 exporter；handoff binding；tree pin | CKRS `strict_guard.py`、`tree_pin.py`、handoff exporter；AES `research_adapter.py`、`ckrs_v050_bridge.py` |
| 68 | host raw export／真本機 probe／M2–M4／hash-pinned CI | `host_adapter.py`、`orchestration.py`、`.github/workflows/aes-global-p8-candidate.yml`、`requirements-aes-ci.lock` |
| 72 | T-G28 七類整合 dogfood | `scripts/dogfood_p8.py`、`scripts/dogfood_fixtures/`；`tests/test_p8_dogfood.py` |

## 2. 契約摘要

- `PlanRevision` 為 append-only／CAS；舊版 immutable；每 mission 至多一 ACTIVE；下游變更 `REVISION_INVALIDATED`。
- `ExecutionGrant` 與 `LaneLease` 由 AES 唯一持有；PA 每 phase 以 AES `verify-grant` 取得新鮮 ALLOW／DENY；缺 lease／fencing／scope／digest 即拒。
- `DelegationReceipt`、`HostEventVerificationReceipt`、`AcceptanceReceipt`、`ReviewerReceipt` 保留 raw refs；`HOST_RAW_VERIFIED_LOCAL` 僅本地 raw 驗證，不是 host attestation；`COOPERATIVE_OBSERVATION` 不進 strict。
- `CKRSResearchRequest`／`CKRSResearchHandoff` 強制 request／brief／scope／plan／task binding；`AESIntegrationEvidenceManifest` 以相對 POSIX 路徑、SHA-256、bytes 驗證 exact inventory。
- CEE 固定 `DESCRIPTIVE_ONLY`；退役相對優勢 claim 不得恢復。

## 3. 驗收結果

- sources：21 turns／48 REQ（REQ-AES-001..048）／51 DAG（T01..T51）／77 AC（AC-AES-01..77）。
- P8 runtime AC：`AC-AES-60..68、72、74、75、77` = `PASS_TESTED`（TEST_ENV_ONLY；exact test nodes＋raw）。
- 文件契約：`AC-AES-37..47、59、69..71、73、76` 等 = `DOC_CONTRACT_TESTED`。
- 其餘歷史 runtime AC 保留 `PASS_TESTED`；本輪無 `PLANNED` acceptance。

## 4. 驗證命令

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"
$env:PYTHONPATH = "$PWD\src"
python -B -m aes version
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B scripts\dogfood_p8.py --out evidence\r8\dogfood
python -B scripts\secret_scan.py
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

PA／CKRS 各自全量回歸與 plugin ZIP tree 驗證見 `evidence/r8/`。

## 5. 回滾

- 程式／文件：git revert 本輪 commit，歷史 v0.6.1 tag `dd71b85` 仍可讀。
- 套件：保留 `release/aes-0.6.1-plugin.zip` 與舊 tags／bytes；安裝／LKG drill 以版本化 dist 驗證。
- 狀態：RoundGuard SQLite、PA checkpoint、CKRS raw 不改寫；UNKNOWN 依 reconcile；舊 tag 不移動。

## 6. 邊界

- `TEST_ENV_ONLY`、`host_authenticity_verified=false`；非宿主簽章或 formal qualification。
- 作品授權維持現狀；外部獨立評測、J5／宿主簽章僅可選待辦，不阻斷本地全功能使用。
- 不改 GitHub ruleset／required check；不改原始上游；不改歷史證據。


## 7. r9 FSC 全棧閉環實作落點（AES 0.8.0）

| 需求 | 實作落點 | 測試 |
|---|---|---|
| REQ-049 DOP | `core/profiles/aes-joint.json`（purpose/nonblocking）、`src/aes/purpose.py`、`load_profile` 驗證 | `tests/test_ambp_r9_upgrade.py::test_r9_identity_profile_and_purpose`、`::test_r9_governance_routes_nonblocking_and_safety` |
| REQ-050/051 RCC | `src/aes/closure.py`、`cli.py`（`aes closure project|verify|summary`） | `::test_r9_closure_projection_and_lineage`、`::test_r9_closure_cli_and_fail_closed`、`::test_r9_owner_summary_missing_metrics` |
| REQ-052/053 TRC | `src/aes/tool_realization.py`、`cli.py`（`aes tools project|verify`） | `::test_r9_tool_realization_contract`、`::test_r9_tool_realization_negative_matrix` |
| REQ-054 JIT | `src/aes/capability_routing.py`、`cli.py`（`aes capability registry|verify`） | `::test_r9_capability_routing_registry_and_decisions`、`::test_r9_capability_routing_violations` |
| REQ-055 EDL | `scripts/edl_dogfood.py`（Tier B）、動態 metadata | `::test_r9_edl_dogfood_improves_and_rejects` |
| REQ-056 CI | `.github/workflows/validate.yml`、`aes-global-p8-candidate.yml`、`requirements-aes-ci.lock`、`tests/conftest.py` | `::test_r9_ci_workflows_and_test_root_harness` |
| REQ-057 preflight | `scripts/closure_preflight.py` | `::test_r9_closure_preflight_positive_and_negatives` |
| REQ-058 summary | `src/aes/closure.py::owner_summary`、`cli.py` | `::test_r9_owner_summary_missing_metrics` |
| REQ-059 matrix | `AMBP/r9/TOOLCHAIN-COVERAGE.tsv`、blueprint 03 | `::test_r9_toolchain_matrix_anti_downgrade` |
| REQ-060 AMBP r9 | AMBP r9 sources/blueprint/OpenSpec/acceptance/bundle/CR-AES-026/authorization r11/plugin-dist/release ZIP/evidence | `::test_r9_sources_acceptance_and_bundle_compile`、`::test_r9_docs_cr_authorization_and_selfcheck`、`::test_r9_plugin_dist_lock_release_sync`、`::test_r9_evidence_artifacts_exist` |

## 8. r9 驗收結果（本地 TEST_ENV_ONLY）

- sources：27 turns／60 REQ／69 DAG／97 AC；`PLANNED`＝0。
- 新 acceptance：AC-AES-78..97 全部 `PASS_TESTED`（其中 AC-93 為 `DOC_CONTRACT_TESTED`）。
- 全量回歸：AES、PA、CKRS pytest；Tier A dogfood 7/7；EDL Tier B IMPROVED；closure preflight 正負測；manifest/secret scan；release ZIP v0.8.0 install/readback。

## 9. r9 邊界

- 本地證據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不冒充宿主簽章/J5/formal qualification。
- 歷史 r8 與更早 evidence/tag/ZIP bytes 不改寫；原始上游唯讀；ruleset 不變；無第四 plugin/runtime/scheduler。
- 作品授權維持現狀；外部獨立評測、J5/宿主簽章為可選待辦；CEE 固定 DESCRIPTIVE_ONLY。


## 10. r10 全棧落地實作落點（AES 0.9.0）

| 需求 | 實作落點 | 測試 |
|---|---|---|
| REQ-061/062 工具鏈 | `scripts/qualify_toolchain_r10.py`、`src/aes/tool_realization.py`、`core/toolchains/r10-toolchain.json` | `tests/test_ambp_r10_upgrade.py::test_r10_toolchain_registry_real`、`::test_r10_qualification_runner` |
| REQ-063/064 D1/D2 | `src/aes/closure.py`、`src/aes/cli.py` | `::test_r10_closure_strict_identity`、`::test_r10_tools_project_sources_dag` |
| REQ-065/066/068 loop | `src/aes/loop_audit.py`、`cli.py`、`evidence/r10/capability-routing-decisions.json` | `::test_r10_loop_audit_integrated`、`::test_r10_loop_audit_fail_closed`、`::test_r10_dop_and_no_hold` |
| REQ-067 EDL | `scripts/edl_r10_report.py`、`evidence/r10/dogfood/*` | `::test_r10_edl_real_defects` |
| REQ-069 matrix | `AMBP/r10/TOOLCHAIN-COVERAGE.tsv` | `::test_r10_toolchain_matrix_and_anti_downgrade` |
| REQ-070..072 delivery | AMBP r10/bundle/lock/plugin-dist/release v0.9.0/evidence r10 | `::test_r10_sources_bundle_and_docs`、`::test_r10_release_sync_and_evidence`、`::test_r10_ci_contract` |

## 11. r10 驗收結果（本地 TEST_ENV_ONLY）

- sources：28 turns／72 REQ（001..072）／83 DAG（T01..T83）／117 AC（01..117）；無未完成／阻斷案例。
- 必要工具 8 項全部 QUALIFIED_ACTIVE；EDL Tier B 真實缺陷 2/2 修復；loop audit STRUCTURAL_PASS_ONLY；全量回歸與 CI same SHA success。

## AMBP r11 / AES 0.10.0 — FSCL（SBB-FSOC-FSAR）增量

- **FSOC** (`AES_FULL_SCOPE_CONTRACT`) 凍結 20 個 r11 outcomes 與 exact cases；r10 72 REQ/83 tasks 以 `lineage.authority_ref` 繼承，不以 ID prefix 推斷。
- **Authoritative Oracle Lock** (`AES_ORACLE_LOCK`) 綁定 scope digest、typed metrics/op/value/unit 與非數值 expected；下游降級輸出 `ORACLE_DOWNGRADE_DENIED`。
- **SBB-LI** 保留單一 FDE SBB core，Compiler 設計入口與 Execute 施工入口共用決策記錄；`SBB-DECISIONS.json` 三筆決策投影 PACK03/04。
- **JIT/TRC** 對 14 能力 exact-set 由 task features 推導 trigger，raw/consumption receipt 必須存在且 task/digest/kind/effect 相符；install task 不得自我消費。
- **FSAR** 由 distinct context 讀 immutable snapshot，輸出 `AES_FULL_SCOPE_REVIEW`；僅有 findings/verdict，無寫入/Oracle/終態權。
- **Mission Acceptance** `verify_accept` 分離 TASK/PHASE/MISSION；只有真 `AES_VERIFIED_EXECUTION_LEDGER` + FSAR + binding + CAS 可將 Mission 寫 `ACCEPTED`。
- **EDL/DF**：D3 缺失 JIT evidence refs、D4 資格化自我消費為 r11 真缺陷；DF-01..20、FS-01..12、SBB-01..10 皆為可重跑測試。

詳細契約與變更：`AMBP/r11/SELF-CHECK-REPORT.md`、`AMBP/r11/BLUEPRINT-TRACEABILITY.tsv`、`AMBP/r11/DESTRUCTIVE-GAP-TESTS.json`。


## AMBP r12 / AES 0.11.0 — 完整檢查與缺口修補

- **REQ-AES-093** — FSOC v2 完整 committed universe：scope 必須列 14 active outcomes + 92 inherited outcomes（r10 72 + r11 20），committed_outcome_count=106；active REQUIRED 必須具 task_ids/capability_ids/priority/acceptance_kind/oracle_env/source_refs/cases，inherited 每項具 parent_revision/parent_bundle_digest/parent_evidence_ref；不得只審 20 delta。
- **REQ-AES-094** — FSOC/Oracle authority 與 lineage 防偽：owner_authority_ref/source_manifest_ref 必須 resolve repo 內檔並核 sha256；scope parent_scope_digest=parent digest、revision+1；scope change/downgrade 必須有真實 CR/authority 檔與 sha；禁止任意非空字串放行。
- **REQ-AES-095** — Oracle Lock 精確映射與 typed metric：oracle case outcome_id 必須等於 scope 宣告該 case 的 outcome；監測 metrics 只驗 threshold schema（op/unit/value）不得用 spec 自證；DESIGN 變更只可由合法 CR sha 放行。
- **REQ-AES-096** — Mission evidence trust anchor：full_scope_evidence DB table；full_scope_gate finalize --state 註冊 bundle；verify_accept 只接受已註冊 bundle、trusted runner sha 與 scope/oracle/ledger/subject/build/plan/revision 全一致；未註冊回 MISSION_SCOPE_UNTRUSTED。；外部 detached trust anchor（置於 repo／snapshot／plugin-dist／ZIP 之外）必須釘住 TCB sha、subject/build digest、release ZIP、ledger/binding/raw exact set、evidence inventory、snapshot_digest 與 REVIEW-BRIEF；缺 anchor 或任一不符 fail-closed。
- **REQ-AES-097** — 單一 Mission 終態語義：RoundGuard.finish ACCEPTED 在整合 DB 必須對應 orchestrator acceptance binding 同 digest與 mission；Task/Phase round 只回 round_state_only=true/mission_terminal=false；禁止第二 ACCEPTED writer 冒充 Mission 終態。
- **REQ-AES-098** — 動態 DAG 交易式失效：revise_plan 同交易撤銷舊 tickets/grants、release 舊 leases、將舊 task_results 標 REVISION_INVALIDATED、回報 unknown_effects 與 applied_effects_preserved；新 repair task 進新 revision，不再靠 lease expiry 卡住。
- **REQ-AES-099** — SBB Decision proof 強化：output_digest 必須等於 canonical decision body digest；候選必須具 name/disposition/fit_gap/why_or_reject；consumer task 在 DAG，source refs 存在；Compiler PACK03/04 消費 decision_id+output_digest。
- **REQ-AES-100** — JIT trigger/evidence 防偽：strict trigger 必須精確等於 structured features 派生集合與 trigger_basis；INVOKED raw/consumption receipt 必須有正確 kind/capability/producer/consumer/task/digest/effect/output artifact hash；tamper artifact digest fail closed。
- **REQ-AES-101** — TRC 真實消費收據強化：probe 必須 returncode=0、observed_version=pin、executable_sha256 對齊；consumer receipt 必須 kind=AES_TOOL_CONSUMPTION_RECEIPT、exit=0、command 非空、input_digest=probe output_sha256；registry errors 必使 loop audit FAIL_CLOSED。
- **REQ-AES-102** — EDL r12 paired runner：D5 任意 authorized_change_ref 放行降級與 D6 oracle outcome 對調先前 RED；修後 after green；same_oracle 由 before/after run manifest oracle_digest 相等計算；regression_failures 動態計算，cost/tokens NOT_MEASURED、wall_seconds 為實測秒數（>=0）。
- **REQ-AES-103** — 文件/版本漂移修補：AGENTS/README/AMBP r12 現行 plugin bindings、toolchain r12、授權 r14/CR029、計數/pytest 狀態一致；移除候選/UNIMPLEMENTED/PLANNED/runtime 缺口與舊 r10 路徑殘留。
- **REQ-AES-104** — AMBP r12 全量編制：106 REQ / 119 DAG / 177 AC；新增 REQ-093..106/T106..T119/AC-156..177；四 Blueprint/OpenSpec/bundle/CR/auth/SBB decisions 重建；r10/r11 歷史 artifact 不改寫。
- **REQ-AES-105** — Full-scope acceptance r12：v2 scope full universe、22 new exact cases 真實執行 raw/ledger/binding、獨立 FSAR ACCEPT、FULL_SCOPE_ACCEPTED、Mission Gate E2E 以 trusted registration 得到 MISSION_ACCEPTED+idempotent reuse。；FSAR ACCEPT 後 finalize 必須核對外部 trust anchor 與 review seal（review_digest/raw_sha256/reviewer context）；snapshot_digest 必須等於 anchor 釘住之 MANIFEST digest。
- **REQ-AES-106** — 版本封裝與交付：AES 0.11.0/r12；lock/profile/plugin-dist/release ZIP/install/LKG/manifest/secret scan/pytest/PA/CKRS/loop audit 全更新；推送 main/tag v0.11.0/Release/readback/CI；歷史 tags/bytes immutable、ruleset 不改、optional 非阻斷。；release／plugin-dist／ZIP 與 evidence inventory 受外部 trust anchor pin 防止候選同步重封；anchor 檔案不得位於被驗 root 內。
