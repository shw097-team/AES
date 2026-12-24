# r15 additive tasks

## T209 — Main+Governance

- depends_on: `T208`
- write_scope: `AES/AMBP/r15/baseline; AES/AMBP/governance/R15-WIP-ABSORPTION.tsv; AES/v1/tests/test_r15_wip_preflight.py`
- expected: Committed baseline 6d38d96/7104d26/6333584 與 r14 bundle 3bfb9bf0 凍結；dirty/untracked WIP 只列吸收清單且 preflight FAIL，不給完成信用 [REQ:135,146]
- acceptance: `AC-AES-275,AC-AES-276`
- rollback: 不改產品 repo；移除本次新增 r15 baseline/preflight 檔，恢復 preflight 文件至上一個 committed 基線；不 reset/rebase 歷史。

## T210 — PA-ASES Owner+Main

- depends_on: `T209`
- write_scope: `AES-PA-ASES/scripts/build-plugins.py; AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler; AES-PA-ASES/plugin-dist/pa-ases-fde-stack; AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler.zip; AES-PA-ASES/plugin-dist/pa-ases-fde-stack.zip; AES-PA-ASES/tests/test_plugin_reproducibility.py; AES-PA-ASES/tests/test_plugins.py`
- expected: 兩個 PA plugin build 內含 canonical src/pa_ases、runtime.json digest/version/build revision、完整 entrypoint；deterministic LF ZIP；installed-only 載入成功 [REQ:131,140]
- acceptance: `AC-AES-229,AC-AES-230,AC-AES-256,AC-AES-257`
- rollback: 還原 build-plugins.py 與 plugin-dist 至 child HEAD bytes，只刪本次新 build 目錄/未發布產物；不覆寫歷史 ZIP。

## T211 — PA-ASES Owner+Main

- depends_on: `T210`
- write_scope: `AES-PA-ASES/src/pa_ases; AES-PA-ASES/tests/test_v1_cli_consumption.py; AES-PA-ASES/tests/test_compile_v1.py; AES-PA-ASES/tests/test_legacy_deprecation.py; AES-PA-ASES/tests/test_v1_import_graph.py`
- expected: Production CLI/chain/compile 路徑委派 canonical *_v1 modules 並以 compiler_v1 做六 payload 驗證；舊影子模型移除或 deprecated，import-graph/receipt 可證 [REQ:134]
- acceptance: `AC-AES-238,AC-AES-239,AC-AES-240`
- rollback: revert PA task commit 並重跑 PA full suite；保留舊 wrapper/tests 歷史，不改寫已發布 ZIP/tag。

## T212 — PA-ASES Owner+Validation

- depends_on: `T210,T211`
- write_scope: `AES-PA-ASES/pyproject.toml; AES-PA-ASES/tests/test_plugin_runtime_packaging.py; AES-PA-ASES/delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json; AES-PA-ASES/README.md; AES-PA-ASES/AGENTS.md; AES-PA-ASES/QUALIFICATION-STATUS.md; AES-PA-ASES/scripts/build-plugin-receipt.py; AES-PA-ASES/plugin-dist/plugin-package-manifests.json; AES-PA-ASES/delivery/evidence/v1-owner-runtime-2026-12-24/pytest.txt; AES-PA-ASES/delivery/evidence/v1-owner-runtime-2026-12-24/pytest-receipt.json; AES-PA-ASES/tests/test_build_plugin_receipt.py; AES-PA-ASES/delivery/RELEASE-2026-12-24-V2.md`
- expected: Installed package/entrypoint metadata、release receipt、artifact tests 與 PA status docs 證明無 workspace import 且 v1 module 完整；版本/hash 與證據一致 [REQ:131,140,142,143]
- acceptance: `AC-AES-231,AC-AES-258,AC-AES-265`
- rollback: 移除新測試並還原 pyproject 至 child HEAD；保留失敗 raw 與 RCA，不改歷史 release bytes。

## T213 — CKRS Owner+Main

- depends_on: `T209`
- write_scope: `AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/builtin.py; AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py; AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/__init__.py; AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_cli.py; AES-CKRS/plugin-dist/ckrs/tests/test_c01.py; AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py; AES-CKRS/plugin-dist/ckrs/tests/test_runtime_version_contract.py; AES-CKRS/plugin-dist/ckrs/tests/test_aes_r7_candidate.py`
- expected: CKRS production CLI 註冊並消費 knowledge_v1；runtime __version__ 與 plugin.json 0.8.0 一致；stale 0.6 斷言移除，version/capabilities 測試通過 [REQ:133]
- acceptance: `AC-AES-235,AC-AES-236,AC-AES-237`
- rollback: revert CKRS task commit 並重跑 CKRS full suite；保留 0.6.0 歷史檔與舊 tag，不修改已發布 ZIP。

## T214 — CKRS Owner+Main

- depends_on: `T213`
- write_scope: `AES-CKRS/scripts/build_release.py; AES-CKRS/plugin-dist/ckrs/plugin.json; AES-CKRS/releases/r15; AES-CKRS/releases/ckrs-0.8.0-skills-plugin.zip; AES-CKRS/releases/ckrs-0.8.0-release-receipt.json; AES-CKRS/tests/integration/test_release_identity.py; AES-CKRS/README.md; AES-CKRS/AGENTS.md; AES-CKRS/RELEASE-STATUS.md; AES-CKRS/VERSION.json; AES-CKRS/releases/ckrs-0.8.0-package-manifest.json; AES-CKRS/releases/ckrs-0.8.0-package-report.json; AES-CKRS/releases/ckrs-0.8.0-pytest.txt; AES-CKRS/releases/ckrs-0.8.0-pytest-receipt.json`
- expected: CKRS child builder 產生 unversioned canonical ZIP + deterministic manifest/receipt/report；runtime __version__=0.8.0；receipt 綁 source_commit/source_tree/release_tag v0.8.0/plugin_tree_sha256/plugin_manifest_sha256/release_artifact{path,sha256,bytes}；解壓 tree 與 plugin-dist LF policy 一致；install probe 使用 archive；CKRS status docs/VERSION 同步 [REQ:133,140,142]
- acceptance: `AC-AES-237,AC-AES-256,AC-AES-257,AC-AES-258`
- rollback: 只刪新 r15 產物並還原 builder/manifest 至 child HEAD；保留先前 0.7.0 ZIP/tag/receipt。

## T215 — Release+Main

- depends_on: `T211,T212,T214`
- write_scope: `AES/evidence/r15/remote; AES/evidence/r15/release-grant.json`
- expected: 取得另行 Owner release grant 後從 child repo push 新 commit/immutable namespaced tags/Release assets，並以真實 git ls-remote 與實際 asset bytes 寫入 AES/evidence/r15/remote 與 remote-readback；未取得 grant 時只寫明示 HOLD_NO_RELEASE receipt，不得宣稱 published [REQ:141]
- acceptance: `AC-AES-259,AC-AES-260,AC-AES-261`
- rollback: 未取得 grant 僅撤回 staging 計畫/新 staging receipt；已 push 的新 tag 以 Owner 核准新版本 revert，不 force-push、不移動既存 tags。

## T216 — AES Owner+Main

- depends_on: `T209`
- write_scope: `AES/src/aes/child_runtime.py; AES/v1/tests/test_inner_chain_runtime_resolution.py; AES/v1/tests/test_req_132_negative.py; AES/src/aes/runtime_distribution.py; AES/core/runtime-bindings.json; AES/v1/tests/test_ownership_inner_chain.py`
- expected: Lock-pinned deterministic resolver 拒絕 stale 0.6/metadata/invalid env/ambiguous/corrupt root 與 ambient site-packages；同內容多 copy 可接受，正反/audit 測試通過 [REQ:132]
- acceptance: `AC-AES-232,AC-AES-233,AC-AES-234`
- rollback: 還原 child_runtime.py 與 v1 tests 至 AES HEAD，保留 negative raw 作 RCA；不改寫歷史產品證據。

## T217 — AES Owner+Main

- depends_on: `T210,T216`
- write_scope: `AES/src/aes/binding_v1.py; AES/src/aes/doctor.py; AES/src/aes/cli.py; AES/v1/tests/test_req_138_positive.py; AES/v1/tests/test_req_138_negative.py; AES/v1/tests/test_req_107_positive.py; AES/v1/tests/test_req_107_negative.py; AES/v1/tests/test_req_129_negative.py; AES/v1/tests/test_runtime_distribution_negative.py; AES/tests/test_doctor_installed_runtime.py`
- expected: binding/doctor 讀實際 installed cache/marketplace，驗 child commit/tree/runtime hash/archive/release receipt；empty HOME/metadata/tampered fail-closed，最多 DEVELOPMENT_ONLY [REQ:138]
- acceptance: `AC-AES-250,AC-AES-251,AC-AES-252`
- rollback: revert AES task commit；保留上一版 binding receipt 為歷史，不覆寫舊 evidence。

## T218 — Main+Governance

- depends_on: `T209`
- write_scope: `AES/AMBP/sources.json; AES/AMBP/dag.tsv; AES/AMBP/acceptance/cases.tsv; AES/AMBP/blueprint; AES/AMBP/bundle; AES/AMBP/traceability; AES/AMBP/OWNER-AUTHORIZATION-2026-12-24-r15-inner-chain-closure.md; AES/AMBP/r15/sources.json; AES/AMBP/r15/dag.tsv; AES/AMBP/r15/acceptance/cases.tsv; AES/AMBP/r15/blueprint; AES/AMBP/r15/bundle; AES/AMBP/r15/additive-requirements.json; AES/AMBP/r15/additive-requirements.tsv; AES/AMBP/r15/dag-additive.tsv; AES/AMBP/r15/acceptance-additive.tsv; AES/AMBP/r15/traceability-additive.tsv; AES/AMBP/r15/openspec; AES/v1/tests/test_r15_write_scope_exclusivity.py`
- expected: r14 130/208/228 snapshot 全保留且不改；active root DAG 歷史 T138-T149 收斂為 closure-only scope（指向 AMBP/r15/legacy-closure），additive r15 T209-T225 無 broad/overlap/owner-mix、明列 v1/tests、無 orphan；root/r15 active mirror 同步；overlap/越界 checker fail-closed [REQ:135,137]
- acceptance: `AC-AES-241,AC-AES-242,AC-AES-243`
- rollback: 刪除本次新增 r15 目錄與 checker test，保留 r14 sources/bundle 原 bytes；不刪歷史資料。

## T219 — Main+Governance

- depends_on: `T218`
- write_scope: `AES/AMBP/README.md; AES/AMBP/IMPLEMENTATION-ENTRY.md; AES/AMBP/MIRROR-SYNC.json; AES/AMBP/governance/CR-REGISTER.tsv; AES/AMBP/governance/CR-REGISTER.md; AES/AMBP/governance/CR-INNER-CHAIN-CLOSURE-01.md; AES/AMBP/governance/CR-CLOSURE-AMENDMENT-R15.tsv; AES/AMBP/r15/README.md; AES/AMBP/r15/governance/CR-REGISTER.tsv; AES/AMBP/r15/governance/CR-REGISTER.md; AES/AMBP/r15/governance/CR-INNER-CHAIN-CLOSURE-01.md; AES/AMBP/r15/governance/CR-CLOSURE-AMENDMENT-R15.tsv`
- expected: Append CR-INNER-CHAIN-CLOSURE-01 與 CR-CLOSURE-AMENDMENT-R15.tsv 指向存在 child canonical module/test/receipt、無 AES facade；MIRROR-SYNC 記錄 immutable r14 baseline+diffs 與 active root/r15 hash pairs；root/r15 README/CR 同步且不修改 r14 任何檔案 [REQ:136,137,142]
- acceptance: `AC-AES-244,AC-AES-245,AC-AES-246,AC-AES-247,AC-AES-248,AC-AES-249`
- rollback: 移除追加 CR row/amendment/mirror manifest，還原 README 至 r14 committed 版本；不得刪除未變更的 r14 歷史。

## T220 — Main+Architecture Owner

- depends_on: `T209,T218`
- write_scope: `AES/AMBP/governance/ADR-R15-SHARED-OWNER.md; AES/AMBP/governance/OWNERSHIP-MATRIX-R15.tsv; AES/AMBP/governance/OWNERSHIP-BOUNDARY.json; AES/AMBP/governance/capability-placement.json; AES/src/aes/governance_v1.py; AES/v1/tests/test_req_144_positive.py; AES/v1/tests/test_req_144_negative.py; AES/v1/tests/test_req_144_audit.py`
- expected: ADR/matrix/OWNERSHIP-BOUNDARY.json/capability-placement.json 明定 CEE/JIT/prefab 與六個 child capability 的單一 owner/consumer/import boundary；tests 拒 duplicate/unowned import [REQ:144]
- acceptance: `AC-AES-268,AC-AES-269,AC-AES-270`
- rollback: revert ADR/matrix/governance_v1 change 至 HEAD；保留 review 失敗證據為歷史。

## T221 — AES Owner+Main

- depends_on: `T210,T211,T213,T214,T216,T217,T220`
- write_scope: `AES/src/aes/release_gate_r15.py; AES/scripts/release_gate_r15.py; AES/v1/tests/test_req_145_positive.py; AES/v1/tests/test_req_145_negative.py; AES/v1/tests/test_req_145_audit.py`
- expected: Fail-closed release gate 檢查四元件 commit/tag/runtime/substance diff/consumer/tests/packages/install/readback；AES-only、version-only、cache-only、dirty WIP、self-report bypass 全 BLOCK [REQ:145]
- acceptance: `AC-AES-271,AC-AES-272,AC-AES-273`
- rollback: revert gate files 並停止宣稱 release；保留 failed raw、不得刪除失敗證據或降級 gate。

## T222 — Validation+Main

- depends_on: `T210,T211,T212,T213,T214,T215,T216,T217`
- write_scope: `AES/scripts/r15_installed_only_e2e.py; AES/v1/tests/test_req_139_positive.py; AES/v1/tests/test_req_139_negative.py; AES/evidence/r15/installed-e2e; AES/tests/test_cli_and_isolation.py; AES/tests/test_installed_only_e2e.py`
- expected: Clean temp HOME/non-workspace cwd 安裝四 artifact，執行 AES facades 與 CKRS/PA production CLIs，loaded paths 僅 installed root；missing/stale/tampered fail [REQ:139,131,132,133,134,138,140,141]
- acceptance: `AC-AES-253,AC-AES-254,AC-AES-255,AC-AES-229`
- rollback: 只移除本次 r15 e2e harness/temp HOME receipts；不改產品檔；保留任何失敗 raw。

## T223 — Validation+Main

- depends_on: `T209,T210,T211,T212,T213,T214,T216,T217,T218,T219,T220,T221,T222`
- write_scope: `AES/v1/tests/test_r15_anti_regression.py; AES/v1/tests/test_r15_baseline_red_fixed_green.py; AES/tests/test_r15_release_gate_matrix.py; AES/evidence/r15/anti-regression`
- expected: Required suite 覆蓋 16 REQ；committed HEAD baseline RED、fixed fixture GREEN、negative mutants FAIL；含 stale cache/missing PA/duplicate model/wide scope/mirror/docs drift/dirty WIP/self-report [REQ:143]
- acceptance: `AC-AES-265,AC-AES-266,AC-AES-267,AC-AES-275`
- rollback: 只移除新 r15 tests/harness 輸出；保留 baseline RED raw；不還原或刪除歷史證據。

## T224 — Main+Docs

- depends_on: `T215,T218,T219,T222`
- write_scope: `AES/README.md; AES/AGENTS.md; AES/CLOSEOUT.md; AES/HANDOFF.md`
- expected: AES 現行 docs 與 errata 同步 canonical v1/packaging/installed/版本/限制及 TEST_ENV_ONLY 邊界；CKRS/PA docs 已由 T214/T212 更新；不以 WIP/版本字串宣稱完成，歷史 bytes 不改 [REQ:142]
- acceptance: `AC-AES-262,AC-AES-263,AC-AES-264`
- rollback: 還原 docs 至 committed 文字並移除新增 errata；保留歷史 release notes。

## T225 — Main+Reviewer

- depends_on: `T209,T210,T211,T212,T213,T214,T215,T216,T217,T218,T219,T220,T221,T222,T223,T224`
- write_scope: `AES/evidence/r15/final-acceptance; AES/core/AES.lock.json; AES/core/profiles/aes-joint.json; AES/DELIVERY-MANIFEST.json; AES/RELEASE-v1.1.0.md; AES/release/aes-1.1.0-plugin.zip; AES/plugin-dist/aes; AES/evidence/v1/delivery/remote-readback.json; AES/evidence/remediation/receipt.json; AES/evidence/remediation/raw; AES/evidence/remediation/substance-dashboard.json; AES/evidence/v1/governance/substance-dashboard.json; AES/AMBP/evidence/substance-dashboard.json; AES/scripts/build_gpt_release.py; AES/scripts/verify_release_readback.py; AES/gpt-upgrade-2026-12-24-v110; AES/core/release-pin.json; AES/evidence/v1/delivery/install-readback.json; AES/evidence/v1/delivery/rollback-receipt.json; AES/evidence/v1/delivery/lkg.json; AES/evidence/v1/delivery/reinstall-readback.json; AES/evidence/remediation/subject`
- expected: Clean-branch 全量 replay：all AC pass、child suites/receipts/install/remote gate 齊全或明示 HOLD_NO_RELEASE；dirty WIP/missing grant 卻宣稱發布必 BLOCK；final receipt 由獨立 receiver/PA consume 可重算並標 TEST_ENV_ONLY [REQ:139,143,145,146]
- acceptance: `AC-AES-271,AC-AES-273,AC-AES-274,AC-AES-276`
- rollback: 只撤回本次新增 final-acceptance/manifest 檔；任何 gate 失敗保持 OPEN/HOLD，不以 rollback 當通過。

