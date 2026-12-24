# L2 inner-chain 審查報告（AES 1.0.0 / CKRS 0.7.0 / PA-ASES Compiler 0.5.0 / FDE 0.4.0）

## 0. 範圍、口徑與結論摘要

- 受測 workspace：`C:\Projects\Agent_Workspace\AES_Workspace`
- 受測 repo：`AES`、`AES-CKRS`、`AES-PA-ASES`；另唯讀檢查本機 plugin-dist ZIP 與 `~/.codex/plugins/cache`。
- 本 lane 僅寫入 `research/aes-fullstack-1.0.0-operational-loop-2026-12-24/lanes/inner-chain/`；未修改 repo、git ref、release ZIP、plugin cache，亦未執行任何安裝或 pytest。
- 證據口徑：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。以下 blocking 均為**靜態原始碼／實際檔案／封裝位元組／CLI 唯讀輸出**確認；動態 smoke 因本輪提前停止而未完成，限制見 §7。
- 優先級口徑：**P0、P1 計為 blocking；advisory 不阻斷**。

### 確認 blocking 數

| 級別 | 數量 | 判定 |
|---|---:|---|
| P0 | **4** | 全部 blocking |
| P1 | **1** | blocking（gate 無法偵測 P0／無法證實實際 runtime） |
| **Blocking 合計** | **5** | **不可宣告「內鏈實質升級已完成／0 blocking」** |
| Advisory | 3 | 非阻斷，交 Main/L4 後續收斂 |

### 一句話結論

版本號、tag、commit、tree、ZIP 位元組與重建腳本彼此高度一致，六個 AES adapter 也確實是薄 wrapper 而非重複實作；但 **canonical v1 runtime 沒有被 CKRS／PA-ASES 的產品 CLI 真正消費，PA plugin ZIP 完全不含 Python runtime，且 AES resolver 可選到舊版或 ambient 模組**。以產品入口與非 workspace 安裝的可執行性衡量，目前是「**canonical 實作與封裝資料真實，但產品 wiring／發行尚未完成**」，不能只憑版號與測試專用 import 宣告實質升級完成。

---

## 1. Findings（P0 / P1 / Advisory）

| ID | 級別 | 標題 | Blocking | 主要 locator |
|---|---|---|---|---|
| IC-P0-01 | P0 | PA plugin-dist ZIP 只含 skills/docs，零 Python runtime；非 workspace 安裝不可執行 `pa_ases.*` | YES | `AES-PA-ASES/scripts/build-plugins.py:1,24-70,72-125`；`raw/integrity.json:archives.pa_*` |
| IC-P0-02 | P0 | PA CLI 與 admission 仍走 legacy 模組；5/6 個 canonical PA v1 模組無產品入口 consumer，`assure_v1` 僅 A1/A2 parser 被 re-export | YES | `AES-PA-ASES/src/pa_ases/cli.py:10-23,181-188,276-307,340-377`；`assure.py:429-435`；`bundle.py:105-157` vs `compiler_v1.py:50-144` |
| IC-P0-03 | P0 | CKRS `knowledge_v1` 未註冊進 CKRS CLI／extension／skill，也未被 AES 產品 CLI 消費；只剩 tests、adapter、evidence 腳本直接 import | YES | `AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/builtin.py:440-452`；`raw/static_graph.json:ckrs_knowledge_v1_references` |
| IC-P0-04 | P0 | AES `child_runtime` 會忽略無效 env root、以字典逆序挑到舊 `ckrs-local/0.6.0`（或缺失 `knowledge_v1` 的 stale `0.7.0`），root 為 None 時還會 import ambient 模組且不驗 `__file__`／`sys.modules` | YES | `AES/src/aes/child_runtime.py:resolve_ckrs_root,_normalize_ckrs,_load,resolve_pa_root`；`raw/integrity.json:caches` |
| IC-P1-01 | P1 | `binding_v1`／doctor 未綁定真正被 import 的 v1 runtime；PA runtime_source 仍指 legacy `compiler.py`／`deliver.py` 且硬編 `source_version="0.1.0"`，cache_dir 指向不存在的 `ckrs-local/ckrs/0.7.0` | YES | `AES/src/aes/binding_v1.py:build_version_matrix,verify_version_matrix` |
| IC-A01 | Advisory | `assure_v1` 沒有 AES `assure_v1.py` 薄 adapter，而由 `trust_anchors` 直接 `load_pa_module("assure_v1")`； delegation 正確但介面不一致 | NO | `AES/src/aes/trust_anchors.py:22-27`；`AES/src/aes/*_v1.py` 清單 |
| IC-A02 | Advisory | 本機 `aes-fullstack-v100` cache 的 `1.0.0` AES 少 `child_runtime.py`、`0.7.0` CKRS 少 `knowledge_v1.py`，與 `aes-current-v100-20261224` 不一致；會放大 P0-04 | NO | `raw/integrity.json:caches.aes_fullstack_1_0_0,caches.ckrs_fullstack_0_7_0` |
| IC-A03 | Advisory | `trust_anchors.DEFAULT_ANCHOR` 硬編 workspace 絕對路徑；非 workspace 安裝若未設 `AES_TRUST_ANCHOR`，full-scope／loop-anchor 驗證無預設可用 anchor | NO | `AES/src/aes/trust_anchors.py:ANCHOR_ENV,DEFAULT_ANCHOR` |

---

## 2. 逐項證據與影響

### IC-P0-01 — PA ZIP 不含 runtime，非 workspace 安裝不可跑

**Raw 事實**

- `raw/integrity.json:archives.pa_blueprint_compiler_0_5_0`
  - `sha256 = 4fa8e6adff674cd91f176144d37e80b1f7fe0ef2ff337f7365d177e75a0e319b`
  - `bytes = 8483`、`file_count = 8`、`python_members = []`、`scripts_members = []`、`contains_pa_ases_runtime = false`
- `raw/integrity.json:archives.pa_fde_stack_0_4_0`
  - `sha256 = 1b744e2876bd6bd8df3c63ff34b68ea42e655493b6750c4578764511a2251ee3`
  - `bytes = 10830`、`file_count = 10`、`python_members = []`、`scripts_members = []`、`contains_pa_ases_runtime = false`
- `raw/integrity.json:rebuild.pa.archives`：以 `build-plugins.py` 在 lane tmp 重跑，兩個 ZIP 均 `byte_identical = true`。因此這不是「拿錯舊 ZIP」，而是**現行 build script 的設計就是 skills-only**。
- `AES-PA-ASES/scripts/build-plugins.py:1` 明寫 `Build the two private skills-only plugins in Agent Plugins 1.0 format.`；`main` 只寫 `plugin.json`、`skills/**/SKILL.md`、`references/*`，完全沒有複製 `src/pa_ases`。
- `AES-PA-ASES/plugin-dist/pa-ases-*/plugin.json` 宣稱版本 `0.5.0`／`0.4.0`，但內容無任何 `.py`；skills 文字仍直接要求 `pa_ases.oirp_v1`／`pa_ases.compiler_v1`／`pa_ases.assure_v1` 等 API（例：`AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler/skills/blueprint-compile/SKILL.md:88-89`；`.../pa-ases-fde-stack/skills/fde-assure/SKILL.md:38`）。
- `AES/src/aes/child_runtime.py:resolve_pa_root` 只查 env `AES_PA_ASES_ROOT`／`PA_ASES_ROOT`／`PA_ASES_HOME` 與目錄 ancestors，**沒有 cache fallback**；且目前 Python 環境 `importlib.util.find_spec("pa_ases")` 為 `None`。
- AES ZIP 本身也不含 child runtime：`raw/integrity.json:archives.aes_1_0_0` 的 `contains_child_ckrs_runtime=false`、`contains_child_pa_runtime=false`（148 files 均為 AES 自身）。

**影響**
將兩個 PA plugin ZIP 解壓到 workspace 之外（或現行 plugin cache）後，不存在任何 `pa_ases` 套件可 import；AES 的 `oirp_v1/compiler_v1/sbb_v1/fde_v1/assure_v1/delivery_v1` adapter 會落入 `CHILD_RUNTIME_MISSING/LOAD_FAILED`（或在 P0-04 的 ambient fallback 下載入非 owner 模組）。這直接符合 PLAN D2 的 P0 條件「PA plugin ZIP 不含 runtime」。

### IC-P0-02 — PA 產品 CLI 仍消費 legacy；v1 未被 wiring

**Raw 事實**

- `raw/static_graph.json:pa_cli_import_edges`
  - `pa_ases.cli` top-level imports 為 `.assure`、`.bundle`、`.chain`、`.compiler`、`.deliver`、`.doctor`、`.execution`、`.gate`、`.recovery`、`.tasks`、`.util`。
  - `direct_v1_top_level_imports = []`。
  - lazy dispatch 只 import `.oirp`（`cli.py:341,347`）與 `.rca`（`cli.py:355,361`）；`assure` 僅在 `cli.py:248` import `tree_digest`。
- `AES-PA-ASES/src/pa_ases/cli.py`
  - `:15` `from .compiler import compile_bundle, revise`；`:16-17` `from .deliver import ...`；`:181-188` `compile/revise/import`；`:276-307` `deliver`；`:340-350` `oirp-check/discover`；`:354-377` `rca-*`。全部是 legacy 模組。
- `AES-PA-ASES/src/pa_ases/assure.py:429-435` 是唯一 PA src 對 v1 的 import：只從 `.assure_v1` 取 `ANSI_RE, SUMMARYISH_RE, SUMMARY_RE, _undecorate, pytest_summary_allowed`（A1/A2 parser），不是把九閘／`assure` 主流程切到 v1。
- `AES/src/aes/trust_anchors.py:22-27` 直接 `_load_pa_module("assure_v1")`，AES 自身 anchor 驗證會用 A1/A2 parser；但 PA CLI 的 `assure-run`／`assure-consume` 仍呼叫 legacy `assure.run_exact_set`／`assure.consume`。
- `raw/static_graph.json:pa_v1_references`：`oirp_v1` 的 PA src importer 只有 `compiler_v1.py` 自己（canonical 內部 import）；`compiler_v1`、`sbb_v1`、`fde_v1`、`delivery_v1` 在 PA src 無其他 importer。其餘引用集中在：
  - `AES/src/aes/v1_audit.py`（只有 `compiler_v1`、`oirp_v1`；而 `v1_audit` 無 CLI 入口，只被 AES 測試 import）
  - `AES/src/aes/{compiler,oirp,sbb,fde,delivery}_v1.py` 薄 adapter
  - `AES/v1/tests/*`、`AES-PA-ASES/tests/test_v1_ownership_modules.py`
  - `AES/evidence/v1/process/scripts/build_tool_evidence.py`、`build_release_v1.py`（證據生成腳本，不在安裝 runtime）

**舊 CLI／新 v1 admission semantics 差異（源碼已確認，未執行差異探測）**

- `AES-PA-ASES/src/pa_ases/bundle.py:105-157` 的 legacy `validate_bundle` 只檢查 `files` 清單完整性、digest、精確檔名清冊；**不要求 `REQUIRED_ROLES` 六個固定角色，也不檢查 DAG cycle／duplicate task_id**。
- `AES-PA-ASES/src/pa_ases/compiler_v1.py:14-21,50-144` 則要求六個指定成員（四 PACK + `dag.tsv` + `discovery.json`）、恰六個、DAG 表頭／重複／未知依賴／cycle 檢查。PA CLI `compile`／`import` 目前都不呼叫它。
- `AES-PA-ASES/src/pa_ases/deliver.py:245-735` 是 legacy `build_dist/install/rollback/verify_install/install_package/verify_package`；canonical `delivery_v1.py:19-255` 是另一套 `build_sha256sums/install_plugin/verify_install/rollback_install` API，CLI 只 import 前者。
- `AES-PA-ASES/src/pa_ases/oirp.py:57-88` 的 legacy `strict_role` 對缺 `role`／AI speaker 直接 raise；`oirp_v1.py:ingest_sources` 則另有 `speaker_role` 相容與 ledger 降級錯誤紀錄。`compiler.py:4-7,127-173` 使用 legacy `strict_role` 與 legacy `validate_bundle`，故 CLI `compile` 不套用 v1 admission。

**影響**
即使 PA repo 內有六個 canonical v1 模組，PA 產品 CLI 的 compile/import/deliver/oirp-check/rca-record 等入口仍使用舊語義；「0.5.0／0.4.0 內鏈升級」只在 tests、AES adapter/audit 與證據腳本中生效，並未成為 child 產品入口的實際 admission。此為 D2 的 P0。

### IC-P0-03 — CKRS `knowledge_v1` 未被任何產品入口消費

**Raw 事實**

- canonical 實作確實存在且內容非 stub：`AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py` 54,370 B；`raw/integrity.json:lock_manifest_consistency.ckrs_knowledge_v1_on_disk` SHA-256 `8fed28d0926df6cf5647205dcd1b1376c5fc2870e4bbf7ae3eb65578d0d219f6`，與 ZIP member、package manifest 完全一致。
- CKRS 入口 `plugin-dist/ckrs/scripts/ckrs.py` → `ckrs_runtime/cli.py:main` → `builtin.register`：
  - `builtin.py:440-452` 註冊 `version/capabilities/plugins/brief/bootstrap-research/budget`，並只在 `:448` import `.aikd, .artifacts, .audit, .jit`；**沒有 `knowledge_v1`**。
  - `builtin.py:159-204` 的 `capabilities` 清單也沒有 `knowledge_v1` capability。
- 實際唯讀 CLI `python -B .../scripts/ckrs.py version`（cwd=lane tmp）回傳 `version=0.7.0`、tree `0b37a6ee...`、entries `["research","knowledge-search","technical-investigation"]`、`runtime_dependency_on_pa_ases=false`；無 knowledge runtime 入口。
- 實際唯讀 CLI `python -B .../scripts/ckrs.py plugins` 回傳全部 commands 與 10 個 loaded extensions；commands 中沒有 knowledge／`knowledge_v1` 命令，extensions 均為 skills 模組。`raw/static_graph.json:ckrs_cli_import_edges.includes_knowledge_v1=false`。
- `raw/static_graph.json:ckrs_knowledge_v1_references` 全 workspace 只有 9 個 Python 檔案引用：
  - canonical owner：`AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py`
  - CKRS 測試：`AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_v1.py:11`
  - AES adapter：`AES/src/aes/knowledge_v1.py:11` 及 plugin-dist 同檔
  - AES tests：`v1/tests/test_req_110_{positive,negative}.py`、`test_req_128_{positive,negative}.py`、`test_ownership_inner_chain.py`
  - 證據生成腳本：`AES/evidence/v1/process/scripts/build_knowledge_evidence.py:51`
  - **沒有任何 `AES/src/aes/cli.py`、`AES/src/aes/orchestrator.py`、`research_adapter.py`、CKRS skills 或 CKRS extension 的產品消費路徑。**
- `AES/plugin-dist/aes/skills/aes-workflow/SKILL.md` 與 `AES/README.md` 宣傳 canonical knowledge store，但 `aes` CLI 也沒有對應 command；AES `knowledge_v1` adapter 僅能由外部 caller 直接 `from aes import knowledge_v1`。

**影響**
`knowledge_v1` 目前是「已存在的 library + 測試對象」，不是被產品入口使用的 runtime；一般使用者透過 CKRS CLI/AES CLI 不會走到它。這符合 PLAN D2「child canonical v1 runtime 無入口 importer」的 P0。需留意：此結論是 product-entry reachability；直接 `import ckrs_runtime.knowledge_v1` 或直接 import AES adapter 在 pack 完整時可被 Python 觸發，並非檔案不存在。

### IC-P0-04 — resolver fallback 可靜默選舊 child／ambient 模組

**Raw 事實（source＋實機 cache 狀態）**

- `AES/src/aes/child_runtime.py:resolve_ckrs_root`：
  1. 逐一讀 `AES_CKRS_ROOT`、`CKRS_PLUGIN_ROOT`、`CKRS_HOME`；若值存在但 `_normalize_ckrs` 回 `None`，**直接忽略並繼續**，不是 fail-closed。
  2. 再掃 ancestors 的 `AES-CKRS/plugin-dist/ckrs`、`codex-local-plugins/fullstack-v100/ckrs`、`ckrs`。
  3. 最後掃 `~/.codex/plugins/cache` 的 `*/ckrs/*`，使用 `sorted(..., reverse=True)` 的**字串逆序**，不是 semver/版本 pin。
  4. `_normalize_ckrs` 只檢查 `scripts/ckrs_runtime/__init__.py` 存在，不檢查 `plugin.json.version`、commit/tree、binding、也不檢查 `knowledge_v1.py` 是否存在。
- 實機 cache 狀態（`raw/integrity.json:caches`）：
  - `ckrs-local/ckrs/0.6.0`：`version=0.6.0`、`knowledge_v1_exists=false`、63 files
  - `aes-fullstack-v100/ckrs/0.7.0`：`version=0.7.0`、`knowledge_v1_exists=false`、63 files（**版本標 0.7.0 但缺 canonical `knowledge_v1.py`**）
  - `aes-current-v100-20261224/ckrs/0.7.0`：`version=0.7.0`、`knowledge_v1_exists=true`、`sha256=8fed...`、65 files
  - 依 `sorted(reverse=True)` 的字串順序，`.../ckrs-local/...` > `.../aes-fullstack-v100/...` > `.../aes-current-v100-20261224/...`，因此 cache fallback 第一個就會選 **0.6.0**；若沒有 `ckrs-local`，第二個會選到缺 `knowledge_v1.py` 的 stale `0.7.0`。
- `AES/src/aes/child_runtime.py:_load`：
  - 若 `owner_root is None`，仍執行 `importlib.import_module(module_name)`，而不是 raise `CHILD_RUNTIME_MISSING`；因此只要 PYTHONPATH／site-packages／前一個 plugin 已有 `ckrs_runtime.*` 或 `pa_ases.*`，missing owner 也會被 ambient 套件滿足。
  - 即使找到 `owner_root`，也只是插到 `sys.path[0]` 後 `import_module`；不檢查回傳模組的 `__file__` 是否位於該 root，也不處理已存在 `sys.modules["ckrs_runtime"]`／`sys.modules["pa_ases"]` 的舊套件快取；stale 已 import 套件會優先。
- `raw/integrity.json:caches.aes_fullstack_1_0_0`：本機另有 `version=1.0.0` 的 AES cache 147 files 且 `child_runtime_exists=false`；`aes_current_1_0_0` 才是 148 files 且有 `child_runtime.py`。這是實際 cache drift，非假設。
- `resolve_pa_root` 只查 env/ancestors，完全沒有 cache glob；而 `pa_ases` 目前不是 installed package（`find_spec("pa_ases") == None`）。配合 IC-P0-01，非 workspace 安裝下 PA 只能靠外部 PYTHONPATH 注入（再觸發 `_load` ambient fallback）。

**影響**
在 workspace 內（ancestors 先命中 `AES-CKRS/plugin-dist/ckrs`）通常會拿到 0.7.0；但一旦從已安裝 AES plugin、cache 或其他非 workspace 路徑執行，沒有 env override 時就到 cache 並可能靜默載入 0.6.0／不完整 0.7.0；若 owner root 不存在，ambient 模組還會繞過 fail-closed。這是 PLAN D3 明列的 blocking 降級風險。**未執行動態 resolver smoke**（因提前停止），但選擇順序與 cache 實際內容已由原始碼＋檔案清單確定。

### IC-P1-01 — `binding_v1`／doctor 沒有綁定實際 runtime 與 v1 canonical

**Raw 事實（`AES/src/aes/binding_v1.py`）**

- `build_version_matrix` 對 PA 的 `runtime_source` 設為：
  - `pa_root / "src/pa_ases/compiler.py"`（legacy）
  - `pa_root / "src/pa_ases/deliver.py"`（legacy）
  - 並硬編 `source_version="0.1.0"`（與 plugin 0.5.0/0.4.0 不一致）。
- CKRS 的 `runtime_source` 只設 `plugin-dist/ckrs/scripts/ckrs_runtime/__init__.py`，不是 `knowledge_v1.py`；`cache_dir` 設 `~/.codex/plugins/cache/ckrs-local/ckrs/0.7.0`（實際 cache 是 `ckrs-local/ckrs/0.6.0`，沒有 0.7.0）。
- `verify_version_matrix` 只檢查 manifest version、archive version、ZIP sha、lock commit/tree/tag、dirty state、matrix digest；**不呼叫 `child_runtime` 的 resolver、不驗 `importlib` 載入結果、不驗 `__file__` 所屬 root、不檢查 PA ZIP 內是否含 runtime**。因此 doctor/Binding 綠燈不能證明 canonical v1 可被執行。

**影響**
此 gate 會把「skills-only ZIP」「未 wiring CLI」「fallback 選舊 child」全部放過，且 matrix 自己帶有錯誤的 `source_version=0.1.0`／legacy runtime_source。為 blocking 的 assurance 缺口。

### Advisory

- **IC-A01**：`AES/src/aes/{oirp,compiler,sbb,fde,delivery,knowledge}_v1.py` 都是薄 adapter（AST 僅 import／`_impl`／public name re-export，無 class/def 複製；`raw/static_graph.json:aes_adapter_ast`）。但 `assure_v1` 被 `trust_anchors.py:22-27` 直接 `load_pa_module`，沒有對應的 `AES/src/aes/assure_v1.py` adapter，與其餘六個模式不一致；不構成重複實作，但影響可審計性。
- **IC-A02**：`~/.codex/plugins/cache/aes-fullstack-v100` 存在同版號但缺檔的 drifted tree（AES 1.0.0 缺 `child_runtime.py`；CKRS 0.7.0 缺 `knowledge_v1.py`）。此為 L4 release/cache 範疇，但直接放大 resolver fallback 風險；建議 L4 一併處理/通報。
- **IC-A03**：`AES/src/aes/trust_anchors.py:DEFAULT_ANCHOR` 硬編 `C:\Projects\Agent_Workspace\AES_Workspace\trust-store\r14-anchor.json`。workspace 外安裝需顯式設 `AES_TRUST_ANCHOR` 才有 anchor；屬外部 trust-store 設計下的部署限制，非本次 canonical wiring P0。

---

## 3. 六個指定重點的直接回答

### 3.1 CKRS `knowledge_v1` 有沒有產品 importer？是否 dead/orphaned？

- **產品 CLI／skills／extensions：沒有。**
  - `builtin.register` 只載入 `aikd/artifacts/audit/jit`（`builtin.py:448-452`），`ckrs.py plugins` 無 knowledge command。
  - 所有 CKRS skills `ckrs_module.py` 只 import `ckrs_runtime.core`、`r5_contracts`、`builtin`（`raw/static_graph.json:ckrs_knowledge_v1_references` 無 skills 引用）。
- **AES 產品 CLI：沒有直接/間接 runtime 消費。** 只有 `AES/evidence/.../build_knowledge_evidence.py`（證據腳本）與 tests 直接 import。
- **判定**：canonical 實作非 dead bytes（有真實 class/functions 與 2 個 child tests），但就產品入口而言是 **orphaned／not wired**；依 PLAN D2 列 **P0 blocking**。

### 3.2 PA `oirp_v1/compiler_v1/sbb_v1/fde_v1/assure_v1/delivery_v1` 有被 CLI/product 呼叫嗎？舊 CLI 證據？

| canonical module | PA 產品 CLI | PA src 其他 importer | AES 產品 CLI | 主要非產品 caller |
|---|---|---|---|---|
| `oirp_v1` | 無（`oirp-check/discover` 用 `.oirp`） | `compiler_v1.py` | 無 | AES adapter、`v1_audit`、tests |
| `compiler_v1` | 無（`compile/revise/import` 用 `.compiler`／`.bundle`） | 無 | 無 | AES adapter、`v1_audit`、tests |
| `sbb_v1` | 無 | 無 | 無 | AES adapter、tests、`build_tool_evidence.py` |
| `fde_v1` | 無（`rca-*` 用 `.rca`；assure 用 legacy `.assure`） | 無 | 無 | AES adapter、tests |
| `assure_v1` | 僅 `assure.py:429-435` 借用 A1/A2 parser；assure 主流程仍 legacy | `assure.py` 部分 | `trust_anchors.py:22-27` 直接載入 parser | tests |
| `delivery_v1` | 無（`deliver` 全用 `.deliver`） | 無 | 無 | AES adapter、tests、`build_release_v1.py` |

舊 CLI 與不同 admission semantics 的直接證據見 §2 IC-P0-02（`bundle.validate_bundle` 無六角色/DAG cycle 檢查；`compiler_v1.validate_bundle_v1` 有；`assure.py` 只借 parser；`deliver.py` 與 `delivery_v1.py` 為兩套 API）。故答案：**五個核心 v1 模組未被 PA CLI wiring；`assure_v1` 只有 parser 子集被接上。依 D2 為 P0 blocking。**

### 3.3 CKRS／PA plugin-dist ZIP 是否含 v1 runtime？非 workspace 是否可跑？重建/封裝版本與清單是否正確？

- **CKRS ZIP：含 canonical runtime。**
  - 57 files、`sha256=ad804c388bfa6670fb051702078d80401e51269b54932dd2e3c525e66a8cfcea`、265,421 B。
  - 含 `scripts/ckrs_runtime/knowledge_v1.py`（54,370 B、SHA `8fed28...`）；manifest 57/57 rows 與 ZIP member bytes 完全一致；tests 不入包；`build_release.py` 在 lane 隔離 tmp 重跑 `byte_identical=true`。
  - 但**產品入口不呼叫** `knowledge_v1`（P0-03）。本次未完成解壓後的獨立 smoke（見 §7）。
- **PA ZIP：完全不含 runtime。**
  - Compiler ZIP 8 files、FDE ZIP 10 files，皆 0 個 `.py`；`build-plugins.py` 重跑也 byte-identical。這是**現行打包設計錯誤／缺口**，非 ZIP 損壞。
  - 解壓後無 `pa_ases` package；環境也沒有 installed `pa_ases`；依 `child_runtime.resolve_pa_root` 不會找到 cache runtime（P0-01）。
- **AES ZIP：**148 files、`sha256=ca0f814b...a4a9`，與 `AES/plugin-dist/aes` 148 files 逐 byte 一致（`raw/integrity.json:zip_vs_dir.aes_repo_plugin_dist` 無差異），但不內含 CKRS/PA child runtime。
- **封裝腳本版本／檔清**：
  - CKRS `build_release.py` 由 `plugin.json.version=0.7.0` 命名、manifest/report、LF、fixed timestamp；重跑 bytes 相同；版本／大小／hash 全部對上 README/lock/receipt。
  - PA `build-plugins.py` 版本 `0.5.0`／`0.4.0` 正確寫入 `plugin.json`，但 builder 明確 skills-only；ZIP 的「正確」只是跟隨錯誤的產品範圍（缺 runtime）。
  - AES ZIP 無獨立 builder script 可重跑（本次僅做 ZIP↔plugin-dist exact compare），內容一致。

### 3.4 `child_runtime` 解析順序、fallback、silent downgrade；AES thin adapters 是否重複實作？

- 解析順序與 cache 證據見 IC-P0-04。**可選到舊 child：是（0.6.0 或 stale 0.7.0）；可載入 ambient 模組：是；缺 owner 不必然 fail-closed：是。**
- 另一個方法學問題：env 設了無效 root 時，source 直接忽略而非報錯；這會在「使用者以為指定了 0.7.0」時靜默落到其他 root，屬 same root cause。
- AES 六個 adapter（`knowledge_v1`、`oirp_v1`、`compiler_v1`、`sbb_v1`、`fde_v1`、`delivery_v1`）本身是很薄的 re-export：
  - 例：`AES/src/aes/knowledge_v1.py:11` `_impl = _load_owner_module("knowledge_v1")`，其餘只有 public name 動態複製。
  - `raw/static_graph.json:aes_adapter_ast`：沒有 local class/function 實作；`raw/integrity.json:runtime_hashes` 記錄 src 與 plugin-dist 兩份 adapter 位元組/hash。
  - `AES/src/aes/v1_audit.py` 直接使用 adapter 呼叫 child canonical，(`:94,102,184` compiler；`:382` oirp)，非測試內另寫一份驗證。
- **判定**：AES 這六個 adapter 沒有把 canonical 實作複製回 `src/aes`；真正問題是**delegation 目標解析／packaging／product wiring**，不是 adapter 內部重複實作。`assure_v1` 直接由 `trust_anchors` 載入，亦無重複，僅介面不一致（IC-A01）。

### 3.5 tag / commit / tree / runtime hash 比對

**Git 身分（`raw/integrity.json:git`）**

| repo | HEAD | HEAD tree | branch / tag | status |
|---|---|---|---|---|
| AES | `6d38d9628b62ee467151f026543fb2bc81f6372f` | `e9fe70ef1fc51df5ccdd6542c819913c98ee2897` | `main`；tag `v1.0.0`（annotated `b814bdbb...`）peeled 到 `a02ddca31b84f4d6451a0c0fa1b5911e434773bc`（父 release commit，HEAD 為其 follow-up readback commit） | clean |
| AES-CKRS | `7104d26814309ac4635366db44775df5d9710447` | `c938a6024e82d118be66dcfaa8cb588fe8610d51` | `main`；tag `v0.7.0`（annotated `cc453b01...`）peeled 到 HEAD | clean |
| AES-PA-ASES | `633358414f4d98318646799dda250a323e9d4008` | `625c1f6a5092f4e1eaa655deddb0d3e18fbf2a62` | `main`；`pa-ases-blueprint-compiler-v0.5.0` 與 `pa-ases-fde-stack-v0.4.0` 均 peeled 到 HEAD | clean |

- PA 兩個 repo tree 與 `AES/core/AES.lock.json` 的 `source_commit/source_tree` 相符；CKRS 同。
- CKRS plugin tree digest 實算 `0b37a6eedb6fdf697f80bc5369d35e63719f40d1fb9f109c85b3e81466f32f7c`，與 `AES.lock.json`、`aes-joint.json`、release receipt、package manifest 一致。
- Runtime module hashes：CKRS `knowledge_v1.py` on-disk = ZIP member = package manifest = `8fed28d0...d219f6`（54,370 B）。PA 六個 `*_v1.py` 在 repo/plugin-dist（AES adapter 與 owner）存在且 `integrity.json:runtime_hashes` 有完整路徑/hash；未發現 src 與 plugin-dist adapter 不同步。

**Archive / 依賴版本**

| artifact | bytes | files | SHA-256 | lock/manifest |
|---|---:|---:|---|---|
| CKRS `ckrs-0.7.0-skills-plugin.zip` | 265,421 | 57 | `ad804c388bfa6670fb051702078d80401e51269b54932dd2e3c525e66a8cfcea` | 全部相符 |
| PA `pa-ases-blueprint-compiler.zip` | 8,483 | 8 | `4fa8e6adff674cd91f176144d37e80b1f7fe0ef2ff337f7365d177e75a0e319b` | 相符，但無 runtime |
| PA `pa-ases-fde-stack.zip` | 10,830 | 10 | `1b744e2876bd6bd8df3c63ff34b68ea42e655493b6750c4578764511a2251ee3` | 相符，但無 runtime |
| AES `aes-1.0.0-plugin.zip` | 807,458 | 148 | `ca0f814b355a194314aa967b89332542992417ac6d2b7621316ebd99ab59a4a9` | 與 plugin-dist 相符 |

**判定**：版本/tag/tree/ZIP 位元組層面沒有發現 hash 漂移；AES tag 指向 release commit 而 HEAD 是其 readback follow-up，屬文件聲明的正常狀態。真正落差不在 hash 真偽，而在「被 hash 的 PA ZIP 根本不含 runtime」與「canonical v1 沒被 CLI 消費」。

### 3.6 唯讀 probe／隔離 smoke 狀態

- **已完成（本輪實際執行）**
  1. `probe_static.py`：唯讀 AST/import/reference 掃描，輸出 `raw/static_graph.json`。
  2. `probe_integrity.py`：唯讀 git/file/ZIP/hash/cache 檢查，並在 lane `raw/tmp/` 內以獨立 tmp 重跑 CKRS `build_release.py`、PA `build-plugins.py`（monkeypatch 指向 lane tmp，未寫 repo），輸出 `raw/integrity.json`。
  3. CKRS CLI 唯讀：`ckrs.py version`、`ckrs.py plugins`（cwd 為 lane `raw/tmp`，`PYTHONDONTWRITEBYTECODE=1`）。
- **因使用者中止而未完成（不得宣稱通過）**
  - 從 CKRS ZIP 解壓到 workspace 外執行 `ckrs.py` / 直接 import `knowledge_v1` 的 runtime smoke。
  - PA ZIP 解壓後嘗試 import / AES adapter 在無 workspace sibling、無 env 情況下的 `CHILD_RUNTIME_MISSING` 實測。
  - cache 排序實際回傳 0.6.0、ambient `sys.modules` 汙染、無效 env fallback 的動態 probe。
  - PA legacy vs v1 同一 bundle 的 differential CLI 測試（cycle DAG／五成員 bundle／OIRP role）。
  - 三 repo pytest（因此本報告不宣稱任何測試通過數）。

---

## 4. 實際命令與 raw 結果（精簡）

> 全部臨時目錄為 lane 內 `raw/tmp`；Python 均帶 `-B` 且 `PYTHONDONTWRITEBYTECODE=1`、`PYTHONUTF8=1`、`TMP=TEMP=<lane>/raw/tmp`。

### 4.1 Static probe

```powershell
python -B 'research\aes-fullstack-1.0.0-operational-loop-2026-12-24\lanes\inner-chain\raw\probe_static.py'
```

raw JSON：`research/aes-fullstack-1.0.0-operational-loop-2026-12-24/lanes/inner-chain/raw/static_graph.json`

關鍵 raw：

```json
{
  "ckrs_refs": 9,
  "pa_v1_ref_counts": {
    "oirp_v1": 10,
    "compiler_v1": 10,
    "sbb_v1": 7,
    "fde_v1": 6,
    "assure_v1": 5,
    "delivery_v1": 9
  },
  "pa_cli_direct_v1": [],
  "ckrs_register_includes_knowledge_v1": false
}
```

（`static_graph.json` 內另列出每個引用檔與 area；AES adapter AST 無 top-level class/function 實作。）

### 4.2 Integrity / package rebuild probe

```powershell
python -B 'research\aes-fullstack-1.0.0-operational-loop-2026-12-24\lanes\inner-chain\raw\probe_integrity.py'
```

raw JSON：`research/aes-fullstack-1.0.0-operational-loop-2026-12-24/lanes/inner-chain/raw/integrity.json`

關鍵 raw：

```json
{
  "ckrs_zip": {
    "sha256": "ad804c388bfa6670fb051702078d80401e51269b54932dd2e3c525e66a8cfcea",
    "files": 57,
    "contains_knowledge_v1": true,
    "rebuild_identical": true
  },
  "pa_blueprint_zip": {
    "sha256": "4fa8e6adff674cd91f176144d37e80b1f7fe0ef2ff337f7365d177e75a0e319b",
    "files": 8,
    "python_members": [],
    "contains_pa_ases_runtime": false
  },
  "pa_fde_zip": {
    "sha256": "1b744e2876bd6bd8df3c63ff34b68ea42e655493b6750c4578764511a2251ee3",
    "files": 10,
    "python_members": [],
    "contains_pa_ases_runtime": false
  },
  "aes_zip": {
    "sha256": "ca0f814b355a194314aa967b89332542992417ac6d2b7621316ebd99ab59a4a9",
    "files": 148,
    "contains_child_ckrs_runtime": false,
    "contains_child_pa_runtime": false
  },
  "pa_rebuild_identical": {
    "pa-ases-blueprint-compiler.zip": true,
    "pa-ases-fde-stack.zip": true
  }
}
```

另 `lock_manifest_consistency` raw 全部為 true：ZIP sha/bytes、manifest 57 files、member rows 等值、knowledge_v1 member/on-disk hash 等值；`caches` raw 見 §2 IC-P0-04。

### 4.3 CKRS CLI 唯讀輸出（摘錄）

```powershell
python -B 'C:\Projects\Agent_Workspace\AES_Workspace\AES-CKRS\plugin-dist\ckrs\scripts\ckrs.py' version
python -B 'C:\Projects\Agent_Workspace\AES_Workspace\AES-CKRS\plugin-dist\ckrs\scripts\ckrs.py' plugins
```

`version` 關鍵 raw：

```json
{
  "ok": true,
  "name": "ckrs",
  "version": "0.7.0",
  "plugin_tree_sha256": "0b37a6eedb6fdf697f80bc5369d35e63719f40d1fb9f109c85b3e81466f32f7c",
  "entries": ["research", "knowledge-search", "technical-investigation"],
  "runtime_dependency_on_pa_ases": false
}
```

`plugins` 關鍵 raw：回傳全部 commands 與 10 個 loaded extensions（`knowledge-search`、`parsing`、`connectors`、`orchestration`、`specialists`、`evidence`、`knowledge`、`handoff`、`technical-investigation`），**commands 無 knowledge／`knowledge_v1` 條目，`load_errors=[]`**。對照 `builtin.py:448` 只 import `aikd, artifacts, audit, jit`。

---

## 5. 正反結論（實質升級還是表面版號？）

**已確認的實質部分**

1. canonical v1 檔案真實存在、非 stubs（AST 有大量 class/function；`knowledge_v1.py` 54 KB 與 manifest/hash 一致）。
2. AES 六個 adapter 確實薄；`trust_anchors` 的 A1/A2 parser 確實委派 `pa_ases.assure_v1`。
3. Git tag/commit/tree、lock、profile、receipt、package manifest、ZIP 位元組對齊；CKRS/PA build script 重跑可重現 byte-identical ZIP。
4. CKRS `knowledge_v1` 確實進入 0.7.0 ZIP，不是只留在 workspace。

**尚未成立的升級條件**

1. canonical v1 沒有成為產品 CLI 的預設／可達路徑（CKRS 全無、PA 幾乎全 legacy、AES CLI 不呼叫）。
2. PA 0.5.0/0.4.0 plugin-dist 仍為 skills-only，非 workspace 安裝無法帶 runtime。
3. resolver fail-open／cache fallback 會選舊版或 ambient 模組；`binding_v1` 亦未驗實際 runtime。

**判定**：屬「**canonical 庫與封裝 provenance 有實質內容，但產品消費與非 workspace 可執行性未升級完成**」。以目前狀態 **不能 ACCEPT**，至少 5 個 blocking（4 P0 + 1 P1）。

---

## 6. 給 Main 的最小修正方向（僅建議，本 lane 未修補）

1. **PA 發行**：把 `src/pa_ases`（至少六個 v1 canonical 與其依賴）納入 PA plugin 可安裝 runtime 與 ZIP；同步 `plugin.json`／manifest／lock／binding，並做非 workspace 解壓 smoke。
2. **PA wiring**：將 `cli.py` 的 compile/import/deliver/oirp/rca/assure admission 接到 canonical v1 API，或以 fail-closed 的明確相容層標示 legacy 邊界；避免 compile 與 v1 validator 對六成員/DAG cycle 有不同判準。
3. **CKRS wiring**：為 `knowledge_v1` 加可被 `ckrs.py plugins/capabilities` 發現且可執行的 canonical command 或 extension；AES product entry（至少 CLI/loop audit/full-scope 之一）需實際消費，而不只 tests/evidence script。
4. **Resolver**：env 指定但無效要 fail-closed；cache 改 semver＋版本/tree/manifest pin 檢查，找不到 pinned 0.7.0 即拒絕，不得降級 0.6.0 或 stale 0.7.0；禁止 root=None 的 ambient import，載入後驗 `__file__` 屬 root 並處理 `sys.modules` 污染。
5. **Binding**：把實際 `child_runtime` 解析結果、`__file__`、版本/tree、六個 v1 canonical 是否在 ZIP/安裝樹內納入 fail-closed 檢查；移除 legacy runtime_source 與錯誤 `source_version=0.1.0`。

---

## 7. 限制與交接

- 本報告沒有修補任何 repo；`raw/tmp` 僅為本次 probe/重跑封裝之用，位於 lane 內。
- 動態隔離 smoke 與 pytest 因提前停止未執行（清單見 §3.6）；所有 P0/P1 是 source + artifact 確認，未以「測試全綠」包裝未執行檢查。
- 未對 GitHub remote、release 上傳內容或宿主 plugin 安裝狀態做本次網路/宿主讀回；remote 屬 L4。
- 所有本地證據維持 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。

## 8. Raw 清單

- `raw/static_graph.json` — import/reference graph、PA CLI import edges、CKRS register imports、AES adapter AST、owner symbols。
- `raw/integrity.json` — git HEAD/tree/tag/status、runtime hashes、ZIP 清單/hash、重建結果、ZIP↔dir 比較、cache 狀態、lock/manifest 對照。
- `raw/probe_static.py` — 上述 static probe 腳本。
- `raw/probe_integrity.py` — 上述 integrity/rebuild probe 腳本。
- `raw/tmp/` — 本次 probe 之隔離暫存與封裝重跑產物（僅 lane 內）。
