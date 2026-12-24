# AES 全棧內鏈可執行 Implementation Blueprint（T03）

**狀態**：`BLUEPRINT_READY_FOR_PREDEV_REVIEW`（不是施工授權、不是 `IMPLEMENTED`、不是 `RELEASED`）  
**唯一基線**：AES `6d38d9628b62ee467151f026543fb2bc81f6372f`（tag `v1.0.0`=`a02ddca31b84f4d6451a0c0fa1b5911e434773bc`）、AES-PA-ASES `633358414f4d98318646799dda250a323e9d4008`、AES-CKRS `7104d26814309ac4635366db44775df5d9710447`（tag `v0.7.0`）。  
**資料來源**：AES/CKRS/PA 全部產品事實以 `git show HEAD:<path>` 讀取；工作區 dirty/untracked 僅列為 WIP overlap，不當基線。前兩輪 RCA 為 `research/aes-ckrs-loop-rca-2026-12-24/` 與 `research/aes-inner-chain-deep-rca-2026-12-24/`。  
**證據邊界**：`TEST_ENV_ONLY`、`host_authenticity_verified=false`；本文件不宣稱任何命令已執行、不授予施工權、不修改產品 repo/AMBP canonical/tag/remote。

---

## 0. 先決條件：clean worktree / preflight

目前 workspace 三個 repo 都有另一 session 的 WIP，且與本藍圖高度重疊：

| Repo | 已見 WIP 重疊點（只列代表） | 與藍圖衝突 |
|---|---|---|
| AES | `src/aes/child_runtime.py`、AMBP r14/dag/CR/scope/sources、`core/AES.lock.json`、`tests/test_*`、`v1/tests/test_req_130_negative.py`；untracked `v1/tests/test_inner_chain_runtime_resolution.py`、`AMBP/governance/OWNERSHIP-ENFORCEMENT.*` | `child_runtime.py` 是 CU-04 核心；AMBP/CR/scope 是 CU-11/12；同檔會有整段 hunk 衝突；lock 是 CU-01/03/09 輸入 |
| AES-PA-ASES | `scripts/build-plugins.py`、`src/pa_ases/cli.py`、`src/pa_ases/delivery_v1.py`、兩個 `plugin.json`、plugin tests；untracked `plugin-dist/*/src/`、`runtime.json`、`*-0.5.0-loop1-20261224.zip`、`*-0.4.0-loop1-20261224.zip`、`tests/test_v1_cli_consumption.py` | CU-01/02/07/08 全數重疊；WIP 以同版號 + `buildRevision` 另造 ZIP，會使「同 version 同 bytes」與既有 tag 不可變契約分叉 |
| AES-CKRS | `plugin-dist/ckrs/plugin.json`、`builtin.py`、`scripts/build_release.py`；untracked `knowledge_cli.py`、`test_knowledge_cli.py`、`*-0.7.0-loop1-20261224-*`、ZIP | CU-05/06 重疊；同版 `0.7.0` 重建 ZIP 會覆寫已發布 artifact 身分 |

**強制 preflight（施工者第一步）**

1. 不在現有 dirty workspace 直接施工；先由 WIP owner 保存/提交/丟棄，或以三個 clean worktree 建於上述 exact commit：
   ```powershell
   git -C AES worktree add --detach ..\AES-r15-implementation 6d38d9628b62ee467151f026543fb2bc81f6372f
   git -C AES-PA-ASES worktree add --detach ..\AES-PA-ASES-r15-implementation 633358414f4d98318646799dda250a323e9d4008
   git -C AES-CKRS worktree add --detach ..\AES-CKRS-r15-implementation 7104d26814309ac4635366db44775df5d9710447
   ```
2. 每個 worktree 必須 `git status --porcelain=v1 --untracked-files=all` 為空、`git rev-parse HEAD` 等於上列 baseline；發現任何 modified/untracked/ignored-secret 即 `STOP_PREFLIGHT_DIRTY`，不得 `git reset --hard` 或 `git clean -fd` 自動清掉他人 WIP。
3. 固定版本與不可變性：不得重建/覆蓋既有 `v0.7.0`、`pa-ases-blueprint-compiler-v0.5.0`、`pa-ases-fde-stack-v0.4.0`、`v1.0.0` 的已發布 bytes 或 tag。本方案建議新版本：
   - AES `1.1.0`（LKG `1.0.0` / deployed baseline `6d38d96`）
   - CKRS `0.8.0`（LKG `0.7.0`）
   - PA Blueprint Compiler `0.6.0`（LKG `0.5.0`）
   - PA FDE Stack `0.5.0`（LKG `0.4.0`）
   - PA 套件 `pa_ases.__version__` `0.2.0`（LKG `0.1.0`；與 plugin 路由版本分軸）
4. 所有命令設定 `PYTHONDONTWRITEBYTECODE=1`、`PYTHONUTF8=1`；不得把憑證檔內容、token、私鑰寫入 stdout/receipt/manifest。

---

## 1. 已選定設計與 tradeoff

### 1.1 PA Compiler / FDE plugin 封裝：兩個 plugin 都自足

**選定**：兩個 plugin 各自帶同一份 canonical `pa_ases` Python runtime，放在 ZIP/plugin 根的 `src/pa_ases/`；同一 `scripts/build-plugins.py` 從同一 `src/pa_ases` 快照建置兩個 dist 與 ZIP。`runtime.json` 記錄 `runtime_contract="pa-ases-runtime.v1"`、`package_version`、`runtime_root="src/pa_ases"`、`runtime_digest`、逐檔 SHA-256、runtime tree SHA-256、來源 commit（由 CI/env 注入，未提供則 `UNKNOWN`，不可偽稱）。兩 plugin 的 runtime tree hash 必須完全相同。

**為何不用共享 runtime / 第三個 runtime**：
- 不能新增第四 plugin/runtime/scheduler；若另發 `pa-ases-runtime` 安裝包，會違反本專案單一產品邊界且需要宿主另做安裝動作。
- 若讓 FDE 依賴 Compiler 的 runtime，只安裝 FDE 或 Compiler 損壞時無法 fail-closed 自足，且插件載入順序不可控。
- 自足的重複成本是每個 ZIP 多約一份標準庫 `pa_ases`；換來「installed-only、任一 plugin 單獨存在即可執行、無隱性跨 plugin import、無全域 site-packages 假陽性」。以單一 builder 同步維護，版本漂移由 `runtime.json` 與 binding gate 偵測，不靠人為同步。

**落點與排除**：`plugin-dist/<plugin>/src/pa_ases/**`、`plugin-dist/<plugin>/runtime.json`、`plugin-dist/<plugin>/plugin.json`（版本 `0.6.0`/`0.5.0`）。ZIP 頂層為 `<plugin>/...`；text 成員 LF、固定 ZIP timestamp `(1980,1,1,0,0,0)`、sort key 小寫；排除 `tests/`、`__pycache__/`、`*.pyc`、`*.pyo`、`.pytest_cache/`。`plugin.json` 不放 `buildRevision` 非 schema 欄位；版本只用 SemVer，build provenance 放 `runtime.json`/release receipt。

### 1.2 child_runtime resolver：pin 為王、ambiguity fail-closed

**優先序（固定、不得跳級）**
1. **Explicit env**：`AES_CKRS_ROOT` / `AES_PA_ASES_ROOT`（相容舊 `CKRS_PLUGIN_ROOT`、`PA_ASES_ROOT` 等）。只要設定即為 authoritative；若路徑不存在、缺 runtime、版本/tree hash 與 pin 不符，立即回 named error，**不 fallback** 到 workspace/cache。
2. **Exact installed cache by pin**：由 `AES_RUNTIME_MANIFEST`（預設 `<AES repo>/core/runtime-bindings.json`）讀取 owner/version/runtime tree hash/receipt；只在 `$CODEX_HOME/plugins/cache/<marketplace>/<plugin>/<exact-version>/`（`CODEX_HOME` 預設 `~/.codex`）找精確版本目錄，不列舉、不排序其他版本。PA 的兩個宣告 carrier plugin 必須在同一 pin version；若兩個都存在，必須 runtime tree hash 一致且都等於 pin，否則 `CHILD_RUNTIME_AMBIGUOUS`；任一宣告 carrier 存在但損壞亦 fail，不 silently fallback 到另一 carrier。任何未宣告 plugin/cache、或同 plugin 多個 marketplace 命中，全部 fail-closed；以 explicit env 或 `AES_ACTIVE_MARKETPLACE` 消歧。
3. **Workspace dev fallback（opt-in only）**：僅當上一步沒有任何 installed candidate，且 `AES_RUNTIME_ALLOW_WORKSPACE=1`，才查兄弟 repo `AES-CKRS/plugin-dist/ckrs`、`AES-PA-ASES`（`src/pa_ases` 或 `runtime/pa_ases`）；仍必須符合 pin 的版本/tree hash。預設不允許，避免 installed-only 環境意外依賴 workspace。
4. 全無有效 candidate：`CHILD_RUNTIME_MISSING:<owner>` 或 `CHILD_RUNTIME_VERSION_UNAVAILABLE:<owner>:<version>`。

**額外 fail-closed**：禁止 `sorted(cache.glob(...), reverse=True)`；驗證 `plugin.json` 版本、`runtime.json`（PA）或 `knowledge_v1.py` 存在與 tree digest、所有 canonical module hash；`_load()` 若 `sys.modules` 已有同名模組但 `__file__` 不在本次 owner root，回 `CHILD_RUNTIME_IMPORT_CONFLICT`，不得默默使用已載入的舊模組；import 後驗證 `__file__` 位於 owner root。解析結果 receipt 需含 `source_kind`、`marketplace`、`root`、`version`、`runtime_digest`、`module_hashes`。

### 1.3 CKRS `knowledge_v1` production consumer

新增 `plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py`，由 `builtin.register()` 註冊 production command `knowledge`，子命令：
- `knowledge query --corpus <json> --query <text> --principal <id> [--groups ...] [--top-k N] [--include-derived]`
- `knowledge validate-ledger --artifact <json>`（呼叫 `knowledge_v1.validate_semantic_ledger`）
- `knowledge validate-aikd --artifact <json>`（呼叫 `knowledge_v1.validate_aikd_obligations`）
- `knowledge inspect --corpus <json> --source-id <id>`

`--corpus` 是明確宣告的 JSON，內含 `store_id` 與 `records[]`（每筆 `source_id/content/locator/version/acl/consumer/retrieval_route`；可選 `structure_spans[]`、`semantic_views[]`）。此為 invocation-scoped deterministic adapter：用 canonical `KnowledgeStore` 執行 `add_raw`/`add_structure`/`retrieve` 或 validators，輸出附 `schema_version`、`runtime_module_version`、`runtime_module_sha256`、`receipt` 的 JSON；任何 `DENY` 或 `semantic_pass != false` 以非零退出。無隱藏持久 DB、無第 4 runtime。

`builtin.cmd_capabilities` 新增 `canonical_knowledge_v1_runtime`（`AVAILABLE`，basis 指向 production `knowledge` command 與 validator），並保留既有能力。`ckrs_runtime/__init__.py` 的 `__version__` 更新為 `0.8.0`；`cmd_version` 同時回 `runtime_version` 與 `manifest_version`，若兩者不等於 `plugin.json.version` 即回 `RUNTIME_VERSION_MISMATCH` non-zero。`cpabilities` 可回 `runtime_version`。

### 1.4 PA CLI/chain 真正消費 v1 與舊模組收斂

- `compiler_v1.py` 成唯一 compile/revise canonical 實作：新增 `compile_bundle(sources_path,out_dir)` 與 `revise(...)`，內部使用 `oirp_v1.ingest_sources`/`route_request`/`delta_impact`，產物用 `validate_bundle_v1` 驗六 payload，輸出 `compiler_contract="v1"` receipt。`compiler.py`、`oirp.py` 降為 deprecated compatibility facade（只 import/delegate v1，不再有實作）。
- `cli.py` 的 `compile`/`revise` 直接 import `compiler_v1`；`chain.py` 與 `tasks.py` 走同一 v1 compile path。
- FDE v1 production paths：`rca-record`/`rca-handoff` 呼叫 `fde_v1.validate_rca`/`nine_gate_receipt`；新增 `sbb-validate` 呼叫 `sbb_v1.validate_registry_directory`/`verify_dual_consumption`；新增 `deliver-package` 的 install/verify/rollback actions 直接呼叫 `delivery_v1.install_plugin`/`verify_install`/`rollback_install`；`chain.py` 的 stage dist 用 `delivery_v1.build_sha256sums` 並用 `verify_sha256sums` 讀回。`assure.py` 保留既有 API，但 parser symbols 已從 `assure_v1` re-export；`cli.py` 的 summary parser 相關入口直接 import `assure_v1`。
- 舊模組政策（本輪不刪、不加第二實作）：`compiler.py`、`oirp.py`、`sbb.py`、`rca.py`、`gate.py`、`deliver.py` 保留 import path 與名字，函式 body 只 delegate canonical v1 或保留尚未遷移的 compatibility helper，並在外部呼叫時發 `DeprecationWarning`（套件內部相容呼叫以私有 wrapper 或 warning filter 控制，不讓預設 CLI 被 warning 污染 stdout）；`assure.py` 保留完整 stable API，parser 已屬 v1 re-export。CI 增加 AST/import graph gate：禁止舊模組重新出現 canonical domain 實作、禁止 `cli.py`/`chain.py` 直接 import 舊模組（除非經 `_compat` 單一入口）。

### 1.5 binding_v1 / doctor 真實安裝驗證

新增 `src/aes/runtime_distribution.py` 作為共用 discovery/verification 邏輯，`binding_v1.py`、`child_runtime.py`、`cli.py` 共用：
- 掃描 `$CODEX_HOME/plugins/cache/<marketplace>/<plugin>/<version>`，記錄 `marketplace`、`cache_dir`、`manifest_sha256`、tree SHA、runtime metadata、module hashes、child release receipt path/hash。
- `binding_v1.build_version_matrix` 不再硬編 legacy cache 路徑；改呼叫 discovery。matrix 增加 `installed_distribution`、`runtime_distribution`、`module_hashes`、`child_receipts`、`package_hashes`；並驗證 dist tree vs ZIP extracted member tree（LF 正規化後）一致、plugin manifest 一致、ZIP manifest 版本一致、runtime payload 完整且兩 PA plugin tree hash 相同。
- `verify_version_matrix` fail-closed：沒有實際 installed cache（workspace-only）→ `INSTALLED_RUNTIME_MISSING`；多 marketplace 命中且未指定 → `BINDING_AMBIGUOUS_INSTALLED_CACHE`；metadata-only cache / 缺 `knowledge_v1.py` / 缺 PA runtime / module hash 不合 / child receipt 缺或版本/path/commit 不合 / `__version__` 不合 → 各自 named error。
- `doctor` 新增 `runtime_distribution`、`installed_cache`、`child_receipts` checks；預設要求 installed cache。`--ckrs-root` 只作為額外指定，不再取代 installed 檢查；`--workspace-only` 僅供 diagnostic，結果必 `status=WORKSPACE_ONLY_NOT_INSTALLED`, `ok=false`，不能當 production PASS。新增 `aes runtime-status [--json]` 唯讀輸出同一驗證結果。

### 1.6 AMBP additive r15 scope / CR / mirror / single-owner

> **Superseding r1 note：** 本節下方 E01–E12/K/BC/FDE/CORE 表只是舊草案參考，**不是施工授權**。Canonical write scope 以 `handoff/ambp-r15/dag-additive.tsv` 的 **T209–T225** 與 `change-units.json` 為準；任何舊檔名（`OWNERSHIP-SCOPES.tsv`、`CR-CLOSURE-REMEDIATION.tsv`、`MIRROR-MANIFEST.json`）一律以 Oracle 實際檔名取代：`CR-CLOSURE-AMENDMENT-R15.tsv`、`MIRROR-SYNC.json`、`OWNERSHIP-BOUNDARY.json`、`capability-placement.json`。
- 不改 r14 130 REQ / 208 DAG / 228 AC 與其歷史 bytes。`AMBP/r14/**` 是不可變歷史快照，任何 r15 修復不得修改它（R-12 以 baseline commit + hash 驗證）。現行 active root `AMBP/**` 與 `AMBP/r15/**` 共用 canonical 檔案必須 byte-identical，並由 `AMBP/MIRROR-SYNC.json` 列出 r14 baseline_commit + 全檔 hash 與 active root/r15 hash pairs。
- Canonical T209–T225 排他 scope：每個 task 只落在單一 repo（AES / AES-CKRS / AES-PA-ASES），不得 AES-child mixing、不得 broad root、不得兩兩相同或目錄前綴重疊；`AES/v1/tests/**` 必須由至少一個 scoped task 明列。Active root DAG 歷史 T138–T149 收斂為 closure-only 單一 repo scope（指向 `AMBP/r15/legacy-closure/Txxx.md`）；r14 snapshot rows 不動。T220 擁有 `OWNERSHIP-BOUNDARY.json`、`capability-placement.json`、ADR/matrix/tests；T225 擁有 final lock/profile/manifest/release/substance/evidence/remote-readback/receipt。
- CR：新增 `AMBP/governance/CR-INNER-CHAIN-CLOSURE-01.md` 與 `CR-CLOSURE-AMENDMENT-R15.tsv`（root 與 r15 mirror 同步）。舊 r14 CR rows/bytes 不改；amendment 每個 focused CR 必須 CLOSED* 並指向實際存在的 child canonical module + child test + receipt，不可只指 `src/aes/*_v1.py`/`trust_anchors.py` facade。
- Mirror / bundle：`AMBP/MIRROR-SYNC.json` 是唯一 mirror manifest；禁止修改 r14 README/CR/acceptance 來製造 parity。`AMBP/r15/bundle` 六成員由 PA v1 compiler 重編，bundle/content digest 寫入 README/lock/final receipt。
- Single-owner capability audit：`capability-placement.json` 固定六個 child capability 的 owner/canonical path/SHA-256/thin facet；child production consumer 必須實際從 child runtime 載入；install probe 不得從 workspace/PYTHONPATH fallback。

#### E01–E12 / K / BC / FDE / CORE exclusive scope 表

| Task | Owner | Exclusive write_scope（相對各自 repo；多項以 `;`） |
|---|---|---|
| E01 | AES_CONTROL | `src/aes/binding_v1.py; src/aes/child_runtime.py; src/aes/runtime_distribution.py; core/runtime-bindings.json; core/AES.lock.json; core/profiles/aes-joint.json; v1/tests/test_req_107_positive.py; v1/tests/test_req_107_negative.py; v1/tests/test_inner_chain_runtime_resolution.py` |
| E02 | AES_CONTROL | `src/aes/cli.py; src/aes/orchestration.py; src/aes/paases_bridge.py; tests/test_vnext_runtime.py; v1/tests/test_ownership_runtime_cli.py` |
| E03 | AES_CONTROL | `src/aes/stages_v1.py; src/aes/scope_v1.py; tests/test_req_113_contract.py; v1/tests/test_req_113_positive.py; v1/tests/test_req_113_negative.py` |
| E04 | CKRS_RUNTIME | `CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py; CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py; CKRS/plugin-dist/ckrs/tests/test_knowledge_v1.py; CKRS/plugin-dist/ckrs/tests/test_knowledge_cli.py` |
| E05 | CKRS_RUNTIME | `CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/builtin.py; CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/__init__.py; CKRS/plugin-dist/ckrs/plugin.json; CKRS/scripts/build_release.py; CKRS/plugin-dist/ckrs/tests/test_c01.py; CKRS/plugin-dist/ckrs/tests/test_aes_r7_candidate.py; CKRS/releases/ckrs-0.8.0-*` |
| E06 | PA_COMPILER | `PA/src/pa_ases/compiler_v1.py; PA/src/pa_ases/oirp_v1.py; PA/src/pa_ases/compiler.py; PA/src/pa_ases/oirp.py; PA/src/pa_ases/cli.py; PA/src/pa_ases/chain.py; PA/src/pa_ases/tasks.py; PA/tests/test_v1_cli_consumption.py; PA/tests/test_compile_v1.py` |
| E07 | PA_COMPILER | `PA/src/pa_ases/sbb_v1.py; PA/src/pa_ases/sbb.py; PA/tests/test_sbb_v1.py; PA/tests/test_sbb_compat.py` |
| E08 | PA_FDE | `PA/src/pa_ases/fde_v1.py; PA/src/pa_ases/assure_v1.py; PA/src/pa_ases/delivery_v1.py; PA/src/pa_ases/gate.py; PA/src/pa_ases/deliver.py; PA/tests/test_fde_v1.py; PA/tests/test_assure_v1.py; PA/tests/test_delivery_v1.py` |
| E09 | PA_FDE | `PA/src/pa_ases/rca.py; PA/src/pa_ases/recovery.py; PA/tests/test_rca_v1_consumption.py; PA/tests/test_recovery.py` |
| E10 | AES_CONTROL | `src/aes/jit_v1.py; src/aes/prefab_v1.py; v1/tests/test_req_119_positive.py; v1/tests/test_req_119_negative.py; tests/test_jit_prefab_boundary.py` |
| E11 | AES_VERIFY | `scripts/e2e_mission_acceptance.py; scripts/e2e_mission_acceptance_r12.py; tests/test_cli_and_isolation.py; tests/test_installed_only_e2e.py; v1/tests/test_ownership_inner_chain.py` |
| E12 | AES_RELEASE | `scripts/build_gpt_release.py; scripts/verify_release_readback.py; gpt-upgrade-2026-12-24-v110/**; release/aes-1.1.0-plugin.zip; core/release-pin.json; DELIVERY-MANIFEST.json; RELEASE-v1.1.0.md` |
| K01 | CKRS_EVIDENCE | `evidence/v1/knowledge/K01-version-matrix.json` |
| K02 | CKRS_EVIDENCE | `evidence/v1/knowledge/K02-cee-evidence.json` |
| K03 | CKRS_EVIDENCE | `evidence/v1/knowledge/K03-aikd-obligations.json` |
| K04 | CKRS_EVIDENCE | `evidence/v1/knowledge/K04-corpus-coverage.json` |
| K05 | CKRS_EVIDENCE | `evidence/v1/knowledge/K05-retrieval-acl.json` |
| K06 | CKRS_EVIDENCE | `evidence/v1/knowledge/K06-context-contract.json` |
| K07 | CKRS_EVIDENCE | `evidence/v1/knowledge/K07-jit-dag.json` |
| K08 | CKRS_EVIDENCE | `evidence/v1/knowledge/K08-prefab-eval.json` |
| K09 | CKRS_EVIDENCE | `evidence/v1/knowledge/K09-claim-ledger.json` |
| K10 | CKRS_EVIDENCE | `evidence/v1/knowledge/K10-rca-handoff.json` |
| K11 | CKRS_EVIDENCE | `evidence/v1/knowledge/K11-same-digest-consumers.json` |
| K12 | CKRS_EVIDENCE | `evidence/v1/knowledge/K12-research-handoff.json` |
| BC01 | PA_COMPILER | `PA/docs/blueprint/BC01-source-map.json; PA/docs/blueprint/BC01.md` |
| BC02 | PA_COMPILER | `PA/docs/blueprint/BC02-role-matrix.json; PA/docs/blueprint/BC02.md` |
| BC03 | PA_COMPILER | `PA/docs/blueprint/BC03-dispositions.json; PA/docs/blueprint/BC03.md` |
| BC04 | PA_COMPILER | `PA/docs/blueprint/BC04-intent-support.json; PA/docs/blueprint/BC04.md` |
| BC05 | PA_COMPILER | `PA/docs/blueprint/BC05-sbb-consumers.json; PA/docs/blueprint/BC05.md` |
| BC06 | PA_COMPILER | `PA/docs/blueprint/BC06-six-payload.json; PA/docs/blueprint/BC06.md` |
| BC07 | PA_COMPILER | `PA/docs/blueprint/BC07-traceability.tsv; PA/docs/blueprint/BC07.md` |
| BC08 | PA_COMPILER | `PA/docs/blueprint/BC08-jit-context.json; PA/docs/blueprint/BC08.md` |
| BC09 | PA_COMPILER | `PA/docs/blueprint/BC09-prefab-lifecycle.json; PA/docs/blueprint/BC09.md` |
| BC10 | PA_COMPILER | `PA/docs/blueprint/BC10-cee-descriptive.json; PA/docs/blueprint/BC10.md` |
| BC11 | PA_COMPILER | `PA/docs/blueprint/BC11-review-layering.json; PA/docs/blueprint/BC11.md` |
| BC12 | PA_COMPILER | `PA/docs/blueprint/BC12-AMBP-CANDIDATE.json; PA/docs/blueprint/BC12.md; PA/tests/test_blueprint_contracts.py` |
| FDE01 | PA_FDE | `PA/delivery/fde-r15/FDE01-source-map.json; PA/tests/fde_r15/test_FDE01.py` |
| FDE02 | PA_FDE | `PA/delivery/fde-r15/FDE02-overlap-negative.json; PA/tests/fde_r15/test_FDE02.py` |
| FDE03 | PA_FDE | `PA/delivery/fde-r15/FDE03-rca-contract.json; PA/tests/fde_r15/test_FDE03.py` |
| FDE04 | PA_FDE | `PA/delivery/fde-r15/FDE04-effect-matrix.json; PA/tests/fde_r15/test_FDE04.py` |
| FDE05 | PA_FDE | `PA/delivery/fde-r15/FDE05-task-harness.json; PA/tests/fde_r15/test_FDE05.py` |
| FDE06 | PA_FDE | `PA/delivery/fde-r15/FDE06-trc-matrix.json; PA/tests/fde_r15/test_FDE06.py` |
| FDE07 | PA_FDE | `PA/delivery/fde-r15/FDE07-execute-ledger.json; PA/tests/fde_r15/test_FDE07.py` |
| FDE08 | PA_FDE | `PA/delivery/fde-r15/FDE08-assure-oracle.json; PA/tests/fde_r15/test_FDE08.py` |
| FDE09 | PA_FDE | `PA/delivery/fde-r15/FDE09-review-handoff.json; PA/tests/fde_r15/test_FDE09.py` |
| FDE10 | PA_FDE | `PA/delivery/fde-r15/FDE10-delivery-lkg.json; PA/tests/fde_r15/test_FDE10.py` |
| FDE11 | PA_FDE | `PA/delivery/fde-r15/FDE11-prefab-cee.json; PA/tests/fde_r15/test_FDE11.py` |
| FDE12 | PA_FDE | `PA/delivery/fde-r15/FDE12-handoff.json; PA/tests/fde_r15/test_FDE12.py` |
| CORE01 | AES_CONTROL | `src/aes/governance_v1.py; AMBP/r15/AUTHORITY-REGISTER.tsv; tests/test_aes_r15_core.py` |
| CORE02 | AES_CONTROL | `AMBP/governance/OWNERSHIP-BOUNDARY.json; evidence/r15/core/CORE02-overlap-register.json` |
| CORE03 | AES_CONTROL | `src/aes/round_guard.py; tests/test_round_guard.py; evidence/r15/core/CORE03-terminal.json` |
| CORE04 | AES_CONTROL | `src/aes/plan_registry.py; evidence/r15/core/CORE04-plan-boundary.json` |
| CORE05 | AES_CONTROL | `src/aes/host_v1.py; evidence/r15/core/CORE05-host-matrix.json` |
| CORE06 | AES_CONTROL | `src/aes/full_scope.py; evidence/r15/core/CORE06-rrr-profile.json` |
| CORE07 | AES_CONTROL | `AMBP/r15/ABAR-PROFILE.json; evidence/r15/core/CORE07-abar-precheck.json` |
| CORE08 | AES_CONTROL | `AMBP/r15/FSAR-PROFILE.json; .codex/agents/aes_scope_reviewer.toml` |
| CORE09 | AES_CONTROL | `AMBP/r15/JIT-MATRIX.tsv; evidence/r15/core/CORE09-jit-matrix.json` |
| CORE10 | AES_CONTROL | `src/aes/orchestrator.py; evidence/r15/core/CORE10-stale-graph.json` |
| CORE11 | AES_CONTROL | `src/aes/cee_v1.py; evidence/r15/core/CORE11-cee-ledger.json; v1/tests/test_req_123_positive.py; v1/tests/test_req_123_negative.py` |
| CORE12 | AES_CONTROL | `AMBP/r15/MASTER-OWNERSHIP-REPORT.md; evidence/r15/core/CORE12-global-report.json` |

實作規則：`OWNERSHIP-SCOPES.tsv` 的 path 正規化後若兩個 active task 重疊，或某任務新增/修改檔案不在自己的 scope，`ownership_audit` 必須 `FAIL`；Main 可以 merge，但 merge commit 不新增超出上述 scope 的生產檔。任務執行順序仍依 r15 DAG；scope 表解決「誰可寫」，DAG 解決「何時可寫」。K/BC/FDE 的證據/設計 path 是**封閉輸出**，若需要修改生產檔，必須回到對應 E owner（E04–E09/E11/E12）而不能自行取得臨時 scope；此即防止 broad `src/aes;AES-PA-ASES;AES-CKRS;tests;plugin-dist;release` 再現。

### 1.7 CEE / JIT / prefab 邊界正式化

裁決（預設，列入 `AMBP/governance/OWNERSHIP-BOUNDARY.json`、`OWNERSHIP-MATRIX-R15.tsv`、`ADR-R15-SHARED-OWNER.md` 與 `capability-placement.json`）：
- **AES owns**：通用 `cee_v1.py`（descriptive-only ledger/no-superiority claim）、`jit_v1.py`（控制面 JIT applicability/routing）、`prefab_v1.py`（qualified prefab lifecycle/replay boundary）。它們是共享 **governance/harness**，不得包含 OIRP/knowledge/compiler/FDE/delivery 實作。
- **CKRS owns**：知識層的 JIT state/cache/invalidation 與 knowledge retrieval/prefab 評估輸入；CKRS 以 JSON receipt 暴露，不 import AES。
- **PA owns**：Compiler/FDE 自己的 JIT context/route receipts 與 prefab 評估輸出；不 import AES。
- **禁止**：AES 以 shared 名義新增 domain duplicate；child import AES；prefab/cee 結果被當全域 PASS 或授權。邊界由 static import 測試、capability owner table 與 `ownership_audit` 驗證。

---

## 2. Change Units（16）

機器可讀版本見 `change-units.json`（欄位：id/repo/files/depends_on/changes/acceptance/negative_tests/rollback/risk/priority）。摘要：

| CU | Repo | 目的 | 主要檔案 |
|---|---|---|---|
| CU-01 | PA | 自足 PA runtime 封裝入兩個 plugin | `scripts/build-plugins.py`、`plugin-dist/*/src/pa_ases/**`、`runtime.json`、`plugin.json` |
| CU-02 | PA | PA release receipt/package manifest/再現性與全量測試 | `scripts/build-plugin-receipt.py`、`plugin-dist/*-package-manifest.json`、`delivery/evidence/v1-owner-runtime-2026-12-24/**` |
| CU-03 | AES | 新 GPT/release bundle、SHA、release-pin 與 receipt | `scripts/build_gpt_release.py`、`gpt-upgrade-2026-12-24-v110/**`、`release/aes-1.1.0-plugin.zip`、`core/release-pin.json` |
| CU-04 | AES | fail-closed child runtime resolver + pins | `src/aes/child_runtime.py`、`src/aes/runtime_distribution.py`、`core/runtime-bindings.json`、resolver tests |
| CU-05 | CKRS | `knowledge_v1` production CLI/capability/version | `knowledge_cli.py`、`builtin.py`、`__init__.py`、CKRS tests |
| CU-06 | CKRS | CKRS 0.8.0 封裝/manifest/receipt，對齊 CLI 版本 | `scripts/build_release.py`、`plugin.json`、`releases/ckrs-0.8.0-*` |
| CU-07 | PA | CLI/chain/tasks 真正消費 v1 modules | `compiler_v1.py`、`oirp_v1.py`、`cli.py`、`chain.py`、`tasks.py` |
| CU-08 | PA | 舊模組 deprecated re-export 與雙模型收斂 | `compiler.py`、`oirp.py`、`sbb.py`、`rca.py`、`gate.py`、`deliver.py`、`assure.py`、import-graph tests |
| CU-09 | AES | binding_v1 實查 installed cache/marketplace、module hash、child receipt、runtime distribution | `src/aes/binding_v1.py`、`src/aes/runtime_distribution.py`、`v1/tests/test_req_107_*`、new negatives |
| CU-10 | AES | doctor 與 `runtime-status` fail-closed 整合 | `src/aes/cli.py`、doctor tests、runtime distribution negatives |
| CU-11 | AES | r15 exclusive ownership scope（E01–E12/K/BC/FDE/CORE）、不改歷史 | `AMBP/r15/OWNERSHIP-SCOPES.tsv`、r15 sources/blueprint、`tests/test_ambp_r15_upgrade.py` |
| CU-12 | AES | CR closure amendment、active root/r15 mirror parity + r14 immutable manifest、exclusive scope audit | `AMBP/governance/CR-CLOSURE-AMENDMENT-R15.tsv`、`AMBP/MIRROR-SYNC.json`、`AMBP/README.md`、`v1/tests/test_r15_write_scope_exclusivity.py` |
| CU-13 | AES | docs/release 文件更新、legacy isolation test 修正、installed-only E2E | `README.md`、`AGENTS.md`、`RELEASE-v1.1.0.md`、`tests/test_cli_and_isolation.py`、`tests/test_installed_only_e2e.py` |
| CU-14 | AES | CEE/JIT/prefab 與 capability 邊界正式化 | `AMBP/governance/OWNERSHIP-BOUNDARY.json`、`capability-placement.json`、`ADR-R15-SHARED-OWNER.md`、`v1/tests/test_req_144_*.py` |
| CU-15 | AES | grant-gated child remote publication + actual ls-remote/asset readback；no-grant sealed HOLD | `evidence/r15/release-grant.json`、`evidence/r15/remote/**`、`evidence/v1/delivery/remote-readback.json` |
| CU-16 | AES | release/LKG/rollback drill 與可驗證 rollback receipt | `scripts/verify_release_readback.py`、`evidence/v1/delivery/{install-readback,rollback-receipt,lkg}.json` |

---

## 3. 各主題必須落地的 acceptance / negative（新 SESSION 直接照做）

### 3.1 Packaging / build / ZIP / receipt
- `python -B scripts/build-plugins.py`（PA）重建兩個 dist/ZIP；第二次重建到另一個目錄 bytes 完全相同；兩 plugin 的 `runtime.json.runtime_digest` 相同且逐檔 hash 全符合。
- 檢查 ZIP：`src/pa_ases/__init__.py`、`v1_common.py`、`oirp_v1.py`、`compiler_v1.py`、`sbb_v1.py`、`fde_v1.py`、`assure_v1.py`、`delivery_v1.py` 全在；無 `tests/`、`__pycache__`、`.pyc`；無 CRLF；版本 `0.6.0`/`0.5.0` 與 `plugin-dist/*/plugin.json`、ZIP member `plugin.json` 一致；舊 `0.5.0`/`0.4.0` ZIP bytes 未被覆蓋。
- Negative：刪 `src/pa_ases/assure_v1.py` 後重建/測試必 FAIL；把兩 plugin runtime tree 改成不同 → `PA_RUNTIME_DISTRIBUTION_MISMATCH`；把 ZIP 某 runtime member 改 1 byte → binding FAIL；把 `plugin.json` version 改成舊值 → manifest/receipt mismatch FAIL；把舊 ZIP 覆蓋同版 → immutability test FAIL（使用既有 hash 對照）；將 text 寫 CRLF → reproducibility test FAIL。
- PA `build-plugin-receipt.py` 產生 `delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json`（kind=PAASESV1OwnerRuntimeReleaseReceipt），必要欄位: release_tag、source_commit/source_tree（實際 git）、runtime_payload_sha256、plugins.<id>.{version,zip_sha256}、ZIP/bytes/manifest SHA、runtime_digest/module hashes、pytest raw SHA、LKG versions。receipt digest canonical、無自我 PASS；不得寫入 token。
- AES `build_gpt_release.py` 產生 `gpt-upgrade-2026-12-24-v110/`（含 AES ZIP、PA 0.6.0/0.5.0 ZIP、CKRS 0.8.0 ZIP、README、SHA256SUMS、release receipt），所有 SHA 由實際 bytes 計算；`verify_release_readback.py --manifest` 驗 SHA256SUMS 與每 ZIP 成員 tree。

### 3.2 `child_runtime` 正反測（AES）
- Pos：臨時 `CODEX_HOME` 只放安裝 layout `cache/mkt-a/ckrs/0.8.0`（帶 `knowledge_v1.py`）及 `cache/mkt-a/pa-ases-blueprint-compiler/0.6.0/src/pa_ases`，cwd 在 workspace 外，沒有 sibling repos；`aes.knowledge_v1`、`aes.oirp_v1`、`aes.fde_v1`、`aes.trust_anchors` 全部載入成功且 `__file__` 在 cache root。
- Pos：explicit `AES_CKRS_ROOT` 指向 pin-matching tree → 採用 env；驗 receipt `source_kind=ENV`。
- Pos：cache 缺、`AES_RUNTIME_ALLOW_WORKSPACE=1`、sibling repo tree==pin → 才用 workspace；receipt `source_kind=WORKSPACE_DEV_OPT_IN`。
- Neg1 stale lexicographic：cache 有 `cache/zzz/ckrs/0.6.0` 或 `cache/a/ckrs/9.9.9` 但無 pinned `0.8.0` → `CHILD_RUNTIME_VERSION_UNAVAILABLE`，不命中舊/新任意字串排序。
- Neg2 explicit invalid：`AES_CKRS_ROOT` 指向 0.7.0 或缺 runtime，即使 cache 有 0.8.0 → `CHILD_RUNTIME_PIN_MISMATCH`，不 fallback。
- Neg3 ambiguity：兩個 marketplace 都有 `ckrs/0.8.0` 且 tree 不同（或相同但未指定 marketplace）→ `CHILD_RUNTIME_AMBIGUOUS`；PA 兩 carrier 同版但 tree 不同 → 同錯。
- Neg4 workspace-only：cache 無、sibling 有但未設 `AES_RUNTIME_ALLOW_WORKSPACE` → `CHILD_RUNTIME_MISSING`（不是 PASS）。
- Neg5 corrupt/cache-only metadata：缺 `knowledge_v1.py`、缺 `runtime.json`、module hash 不合、symlink/reparse escape → named FAIL。
- Neg6 import conflict：測試先在 `sys.modules` 注入不同 root 的 `pa_ases.oirp_v1` → `CHILD_RUNTIME_IMPORT_CONFLICT`。

### 3.3 CKRS production consumer 正反測
- Pos：`python plugin-dist/ckrs/scripts/ckrs.py knowledge query --corpus fixture.json --query beta --principal alice` 回 `receipt.operation=retrieve`、`receipt.decision=ALLOW`、`results[].source_id` 正確、`semantic_pass=false`、`runtime_module_sha256` 等於 `knowledge_v1.py` 實際 SHA。
- Pos：`knowledge validate-ledger` 及 `knowledge validate-aikd` 對有效 fixture 回 ALLOW；`version` 回 `version=0.8.0`、`runtime_version=0.8.0`；`capabilities` 含 `canonical_knowledge_v1_runtime` 且 status `AVAILABLE` 並有 consumer command。
- Pos：ACL deny fixture（principal 無權）回 `decision=DENY`, `error_code=ACCESS_DENIED` 或 `ACCESS_DENIED` receipt，CLI exit non-zero；raw content 不被 derived 取代（`raw_replaced=false`）；source digest 改變後語義 stale。
- Pos：validation negative：`semantic_pass=true`、duplicate/missing source_id、bad quote digest、AIKD `nrtv.verified=true` 全 DENY/non-zero。
- Neg：直接 import 沒經 `ckrs_runtime` CLI 的 production test 不計；`knowledge_v1` 只剩 test importer 時 consumer gate FAIL。`__version__` 留 0.6.0 或與 plugin 0.8.0 不合 → `RUNTIME_VERSION_MISMATCH`。

### 3.4 PA v1 consumption / deprecation 正反測
- Pos：CLI `compile`/`revise` 輸出 `compiler_contract=v1` 且呼叫 `compiler_v1.validate_bundle_v1`；`chain` 走同一條 compile/validate/delivery v1；`deliver-package install/verify/rollback` 使用 `delivery_v1` 產生/讀回 receipt；`rca-record` 使用 `fde_v1.validate_rca`；`sbb-validate` 使用 `sbb_v1`。
- Pos：`import pa_ases.compiler` 仍可用且 `compiler.compile_bundle is compiler_v1.compile_bundle`（或同 wrapper delegate），外部呼叫發 `DeprecationWarning`；`assure.pytest_summary_allowed` 仍為 `assure_v1` symbol（module 名保持）。
- Neg：把 `cli.py` 改回 `from .compiler import compile_bundle` / `from .deliver import install` → import-graph test FAIL；在舊模組增加任何 domain body（AST 偵測 function body > 1 或包含 canonical tokens）→ FAIL；`deliver-package` 對 bad ZIP 路徑 `../evil` → `UNSAFE_ARCHIVE_PATH`；`verify_install` LKG 缺 → `LKG_MISSING`；`sbb_v1` 無 grant install → non-zero/DENY；`fde_v1` 無效 RCA 或缺 gate → DENY。

### 3.5 binding_v1 / doctor 負測
- Pos：temp `CODEX_HOME` 下單一 marketplace 的 cache 完整含 CKRS 0.8.0（knowledge_v1）、Compiler 0.6.0/ FDE 0.5.0（完整 runtime）、child release receipts → `check_live_bindings(..., require_installed=True)` PASS；matrix 含 marketplace、cache 路徑、module hashes、runtime tree、receipt hashes。
- Neg1 空 HOME/absent cache：即使 workspace repos 完整 → FAIL `INSTALLED_RUNTIME_MISSING`（不得 PASS）。
- Neg2 metadata-only cache（只有 plugin.json）→ `METADATA_ONLY_CACHE_NOT_RUNTIME` + FAIL。
- Neg3 stale cache：舊 `ckrs-local/ckrs/0.6.0` 與新 0.8.0 並存 → 只認 pinned 0.8.0；若 pinned 不存在，FAIL（不回傳舊 PASS）。
- Neg4 module hash tamper：cache 的 `knowledge_v1.py` 或 PA `delivery_v1.py` 改 1 byte → `MODULE_HASH_MISMATCH`。
- Neg5 PA missing runtime in cache（8/10 file 舊 disease）→ `RUNTIME_PAYLOAD_MISSING` / `CACHE_NOT_RUNTIME` FAIL。
- Neg6 child receipt 缺/版本不合/commit 不符/ZIP SHA 不合/only AES facade closure → `CHILD_RECEIPT_MISSING|MISMATCH` FAIL。
- Neg7 multiple marketplaces 同 pinned version 不同 tree → `BINDING_AMBIGUOUS_INSTALLED_CACHE` FAIL；workspace-only `aes doctor --workspace-only` 必 `ok=false`。

### 3.6 Legacy isolation test 修正（不是刪測）
`tests/test_cli_and_isolation.py::test_runtime_has_no_pa_ases_or_ckrs_imports` 的 naive regex 保留其合法目的：AES **source-level** 不得 static `import pa_ases`/`ckrs`（所有 child 取用必須走 `child_runtime`）。修改為：
1. static source check 保留；
2. 新增 check：六個 facade 不含 domain class/def body，且各 facade 只 import `child_runtime` 後 delegate；
3. 執行 `child_runtime.owner_runtime_status()`/resolver receipt，要求每個 owner module 的 `__file__` 在 owner root（CKRS/PA），不能在 AES 或 ambient site-packages；
4. 新增 negative fixture：在 `sys.path` 放入偽造 `pa_ases` 模組但不符 pin，assert `CHILD_RUNTIME_*` fail-closed；fake `ckrs_runtime` 同。

### 3.7 Boundary formalization 測試
`tests/test_jit_prefab_boundary.py` 及 ownership audit：AES 的 `cee_v1/jit_v1/prefab_v1` 不含 `KnowledgeStore`/`ingest_sources`/`validate_bundle_v1`/`install_plugin` 等 child tokens；CKRS/PA 的 runtime source 不含 `from aes`/`import aes`；AES 的這三個 shared 模組輸出 `claim_ceiling`，不產生 mission terminal/授權；任何 child JIT/prefab 檔違規 import AES 或 AES duplicate domain 即 FAIL。

---

### 3.8 PA assurance receipt producer（不收改 PA `run_exact_set`）

- 在 T225 建立 `AES/evidence/remediation/subject/subject.json`，內容為獨立可重算的 subject manifest：`schema_version=1`、`kind=AES_REMEDIATION_SUBJECT`、oracle/exact hashes、lock/profile hashes、`AES/src`/`v1/tests`/`plugin-dist`/`AMBP/r15/bundle` tree digests、AES-CKRS 與 AES-PA-ASES 的 HEAD/tree、`claim_ceiling=TEST_ENV_ONLY`、`host_authenticity_verified=false`。
- 使用**未修改**的 pinned PA `pa_ases.assure.run_exact_set`：`exact_ids=R-01..R-25`、`runners[case_id]` 呼叫 harness `verify_remediation.py --case ID --case-out ...` 產生 Observation、`oracle={id: expected}`、`subject_dir=<AES>/evidence/remediation/subject`、`out_dir=<AES>/evidence/remediation`、`raw_dir=<AES>/evidence/remediation/raw`、`scope="remediation-post"`、`subject_label="aes-r15-remediation"`。
- `run_exact_set` 會用自身 `tree_digest(subject_dir)` 寫入 receipt 的 `subject_tree_digest`，`raw_ref` 相對 `out_dir` 指向 `raw/<run_id>/<case>.json`；把產生的 receipt 複製為 `AES/evidence/remediation/receipt.json`（保持 native schema，不手加 `oracle_sha256`/`claim_ceiling` 等 PA 不產生的欄位）。
- R-19 以 `pa_ases.assure.consume(receipt, expected_exact=ids, expected_subject_digest=pa_subject_tree_digest(subject_dir), oracle=... , raw_root=<AES>/evidence/remediation, expected_scope="remediation-post")` 真實消費；R-21 獨立重算 subject.json 與 PA `tree_digest(subject_dir)`、逐 raw 綁定及 remote readback seal。
- R-14/R-15 無 grant 時同時檢查 `AES/evidence/r15/remote/publication.json` 不得仍聲稱 published；HOLD 需把 publication 與 remote-readback 均改/寫為 `status=HOLD_NO_RELEASE`、`claimed_published=false`。

## 4. Remote / version / rollback / LKG（具體）

### 4.1 版本與 LKG

| 元件 | Baseline/LKG | 新版本 | Commit baseline | 發布 artifact |
|---|---|---|---|---|
| AES | `1.0.0` / `6d38d96`（tag v1.0.0=`a02ddca`） | `1.1.0` | `6d38d96` | `release/aes-1.1.0-plugin.zip` |
| CKRS | `0.7.0` / `v0.7.0`=`7104d26` | `0.8.0` | `7104d26` | `releases/ckrs-0.8.0-skills-plugin.zip` |
| Compiler | `0.5.0` / `pa-ases-blueprint-compiler-v0.5.0`=`6333584` | `0.6.0` | `6333584` | `plugin-dist/pa-ases-blueprint-compiler.zip` |
| FDE | `0.4.0` / `pa-ases-fde-stack-v0.4.0`=`6333584` | `0.5.0` | `6333584` | `plugin-dist/pa-ases-fde-stack.zip` |

### 4.2 推 `shw097-team/AES` namespaced refs（先設 approved origin，不含 token）

新 child commits 先各自在 clean worktree commit；child local tag 可用既有 convention：CKRS `v0.8.0`、PA `pa-ases-blueprint-compiler-v0.6.0` / `pa-ases-fde-stack-v0.5.0`。推送時映到 AES remote 的 namespaced refs（沿用既有 `aes-series/aes-ckrs/main`、`aes-series/aes-pa-ases/main`、`aes-ckrs/vX` convention）：
```powershell
$remote = "https://github.com/shw097-team/AES.git"
git -C AES-CKRS remote add origin $remote   # 若已存在改用 remote set-url；不得把 token 寫進 URL
git -C AES-PA-ASES remote add origin $remote
git -C AES-CKRS push $remote "HEAD:refs/heads/aes-series/aes-ckrs/main" "refs/tags/v0.8.0:refs/tags/aes-ckrs/v0.8.0"
git -C AES-PA-ASES push $remote "HEAD:refs/heads/aes-series/aes-pa-ases/main" "refs/tags/pa-ases-blueprint-compiler-v0.6.0:refs/tags/aes-pa-ases/blueprint-compiler-v0.6.0" "refs/tags/pa-ases-fde-stack-v0.5.0:refs/tags/aes-pa-ases/fde-stack-v0.5.0"
```
推送前 `git ls-remote` 驗 remote ref 不存在；已存在且指向其他 commit 即 `HOLD_REMOTE_REF_CONFLICT`（不 force push、不改歷史）。推送後 readback：
```powershell
git ls-remote $remote "refs/heads/aes-series/aes-ckrs/main" "refs/tags/aes-ckrs/v0.8.0" "refs/tags/aes-ckrs/v0.8.0^{}" "refs/heads/aes-series/aes-pa-ases/main" "refs/tags/aes-pa-ases/blueprint-compiler-v0.6.0" "refs/tags/aes-pa-ases/blueprint-compiler-v0.6.0^{}" "refs/tags/aes-pa-ases/fde-stack-v0.5.0" "refs/tags/aes-pa-ases/fde-stack-v0.5.0^{}"
```
`scripts/verify_release_readback.py` 讀 `git rev-parse HEAD` 與 `git rev-parse <tag>^{}`，逐 ref 比對；release asset 上傳後讀 asset SHA-256（`gh release view --json assets` 或 API；若 `gh` 不可用，保留 `UNKNOWN`/HOLD，不得宣稱已遠端發布）。AES 自身最後才 `git push origin HEAD:refs/heads/research/aes-inner-chain-remediation-2026-12-24`、`refs/tags/v1.1.0:refs/tags/v1.1.0` 並 readback；這一步需 Owner/政策授權，不由此 blueprint 授權。

### 4.3 Rollback 摘要（詳見 `rollback-plan.md`）
- 任一步 fail：停、保存 receipt、只回報 failed CU，不修改其他層；不得用 force push、rebuild 同版 ZIP、覆寫 tag。
- 安裝層：先備份目前 cache/installation receipt 與 `installed.lkg`；新版本 install 後 verify readback；rollback 用安裝器 LKG 回到 baseline artifacts（AES 1.0.0 / CKRS 0.7.0 / Compiler 0.5.0 / FDE 0.4.0），再驗 tree/sha/CLI version。已推送的 namespaced target tags 視為不可變歷史，rollback 不刪 tag，只把 current pin/install/LKG 指回 baseline 並記 `ROLLED_BACK_TO_LKG`。

---

## 5. Docs / tests 更新清單

**Docs**：`AES/README.md`（runtime distribution/resolver、版本/ownership）、`AES/AGENTS.md`（preflight、child refs、新錯誤碼）、`AES/RELEASE-v1.1.0.md`、`AES/HANDOFF.md`、`AES/CLOSEOUT.md`、`AES/AMBP/README.md`、`AES/AMBP/r15/README.md`、`AES/AMBP/r15/MASTER-OWNERSHIP-REPORT.md`、`AES/gpt-upgrade-2026-12-24-v110/README.md`、`AES-PA-ASES/delivery/RELEASE-2026-12-24-V2.md`、`AES-PA-ASES/README.md`（runtime in plugin）、`AES-CKRS/RELEASE-STATUS.md`、`AES-CKRS/VERSION.json`、`AES-CKRS/plugin-dist/ckrs/README.md`。`AMBP/r14/**` 與歷史 release notes 不改 bytes，僅由 root/r15 指標標示為歷史。

**Tests**：
- AES: `v1/tests/test_inner_chain_runtime_resolution.py`（新增）、`v1/tests/test_req_107_{positive,negative}.py`（改 installed-only）、`v1/tests/test_req_129_{positive,negative}.py`、`tests/test_cli_and_isolation.py`（修正 legacy isolation）、`tests/test_installed_only_e2e.py`（新增）、`tests/test_ambp_r15_upgrade.py`（新增）、`tests/test_ownership_scope_audit.py`（新增）、`tests/test_jit_prefab_boundary.py`（新增）。
- PA: `tests/test_plugin_reproducibility.py`、`tests/test_plugins.py`、`tests/test_plugin_runtime_packaging.py`（新增）、`tests/test_v1_cli_consumption.py`（新增）、`tests/test_delivery_v1_negative.py`（新增）、`tests/test_build_plugin_receipt.py`（新增）。
- CKRS: `plugin-dist/ckrs/tests/test_knowledge_cli.py`（新增）、`test_knowledge_v1.py`、`test_c01.py`（版本 0.8.0/runtime_version）、`test_aes_r7_candidate.py`（版本 allowlist）、新增 `test_runtime_version_contract.py`。

---

## 6. 建議施工順序與 gate

1. Clean preflight（三個 clean worktree）→ baseline raw snapshot。
2. CU-01 PA runtime payload + CU-02 receipt（child PA 先 commit/tag/release）。
3. CU-05 CKRS CLI/capability + CU-06 CKRS 0.8.0 package（child CKRS commit/tag/release）。
4. CU-07/08 PA v1 CLI/chain consumption & deprecation；重跑 PA tests，更新 PA release receipt。
5. CU-04 AES runtime-bindings + resolver；CU-09/10 binding/doctor。
6. CU-03 AES GPT/release bundle；CU-14 boundary；CU-11/12 AMBP r15 scope/CR/mirror/audit；CU-13 docs/tests。
7. CU-15 remote push/readback（需授權）、CU-16 install → readback → rollback/LKG → reinstall drill。
8. Fresh independent review + exact-set Oracle + secret scan + manifest verify；任何 in-subject 改動觸發重編 r15 bundle、重算 ledger、新 review，不得只改文件宣稱完成。

**Blockers / open conditions（如實列出）**：
- 本藍圖不授予外部 GitHub push/tag/release 權限；CU-15 必須有 Owner 對 remote refs/assets 的明確授權，否則停在本地 receipt 並標 `HOLD_REMOTE_AUTH_UNAVAILABLE`。
- 現有 workspace dirty/untracked WIP 未經 WIP owner 處理前，任何實作都被 `STOP_PREFLIGHT_DIRTY` 阻斷。
- 宿主 Codex 的 live plugin loader／official `codex plugin add/list` 未在本輪重跑；installed-only 驗收以真實 cache filesystem + CLI probe 為準，`host_authenticity_verified=false`。若需求要求在宿主 live loader 上宣稱正式掛載，需另取外證，不能把本藍圖或本地 receipt 當成 host attestation。
- 無憑證/secret 可寫入 repo、lane、receipt 或 log；若 WIP 中出現任何憑證，preflight 必須先由持有人移除並輪替，不得複製進新 worktree。

---

## 7. 交付物

- `implementation-blueprint.md`（本檔）
- `change-units.json`（16 CU，機器可讀，含每 CU negative tests）
- `patch-outline.diff`（可貼用骨架/patch hunk；不是產品修改）
- `rollback-plan.md`（分層 rollback/LKG/readback）
- `evidence/raw/`（baseline/HEAD/WIP overlap/來源 hash/掃描 raw）
