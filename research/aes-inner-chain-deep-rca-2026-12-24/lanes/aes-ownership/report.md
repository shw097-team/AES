# T04 — AES 主體所有權深度 RCA（aes-ownership lane）

> Snapshot：AES S0 `328e0e7`（v1 首次交付 commit，非 tag，`git describe = v0.11.0-5-g328e0e7`）→ S1 v1.0.0 release `a02ddca`（tag `v1.0.0`，tag object `b814bdb`）／main `6d38d96`（只多 `evidence/v1/delivery/remote-readback.json`）。
> Claim ceiling：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。所有 repo/cache 唯讀；本 lane 只寫 `research/aes-inner-chain-deep-rca-2026-12-24/lanes/aes-ownership/`。
> 完整機讀資料：`matrix.json`；原始指標／探針：`evidence/`、`evidence/raw/`。

## 1. 結論摘要

**S0 把 6 個 HIGH-confidence 內鏈 domain 能力（OIRP / Compiler / Knowledge / SBB / FDE / Delivery）實作在 AES 主體，是真的吸收，不是命名重疊。S1 確實把它們改成 facade 並把實作搬入 child repo（含 commit/tag/receipt），屬真實改善；但只屬「位置搬移 + facade」，不是根因全關閉。**

| 項目 | S0 `328e0e7` | S1 `a02ddca`／`6d38d96` | 判定 |
|---|---|---|---|
| AES `src/aes` | 43 py／18,694 LOC／555 funcs（499 top）／14 classes | 44 py／16,427 LOC／482 funcs（439 top）／10 classes | −2,267 LOC（−12.1%）、−73 funcs |
| `*_v1.py` 17 + `v1_audit.py` | 18 檔 7,929 LOC（42.4% src）／243 top funcs | 6 個 domain 模組只剩 66 LOC、0 func／0 class | 6 模組 −2,422 LOC（−97.4%）、−81 funcs |
| 6 個 HIGH domain（知識/OIRP/Compiler/SBB/FDE/Delivery） | 2,488 LOC／67 top（81 all）／5 classes；**child static import = 0** | 6×11-LOC facade，動態委派 child runtime | 真正改成 delegation；但 child 端舊模組仍在跑 |
| 其餘 12 個 v1 模組 | shared harness 2（JIT/prefab）1,315 LOC；AES control-plane 10（含 `cee_v1`、`v1_audit`）4,126 LOC | 不變（only `binding_v1` +54 LOC lock checks） | control plane 合理留 AES；shared/CEE 歸屬未裁決 |
| child release | S0 lock 指向舊 commit（CKRS `2ec7090`／PA `8a9493e`），tag/執行檔不存在 | CKRS `v0.7.0` `7104d26`；PA `Compiler 0.5.0`／`FDE 0.4.0` `6333584`；receipts 124 passed／756 passed 1 skipped | 實質 child 內容升級成立（≈S0 AES 實作原樣搬入） |
| 剩餘 draft／缺口 | — | PA plugin ZIP／host cache 無 `pa_ases` runtime；child CLI 仍用舊模組；AMBP scope/CR/ mirror 未改；binding 仍硬編 legacy cache | **P0×2、P1×5（見 §11）** |

**根因判定**：R1「責任／範圍語意漂移」與 R2「驗證代理錯位」在 S1 只修了 **AES repo 內的實作位置**；**canonical 契約（AMBP write scope/CR closure）、child 產品路徑唯一性、安裝封裝與 host mount 對齊**仍未修，屬局部修補。

## 2. S0 量化與 ownership 分類（17 個 `*_v1.py` + `v1_audit.py`）

Metrics：`evidence/module_metrics_s0_s1.json`；aggregate：`evidence/category_summary.json`。LOC = 非空非註解行；`fn_top` = module-level `def`；`fn_all` 含 method／nested。

### 2.1 真正 domain 實作（6，S0 誤置於 AES；S1 移至 child）

| S0 模組（AES） | S0 LOC | fn_top／fn_all | child static import | S0 import graph | Expected owner（AMBP r14 components／PACK03） |
|---|---:|---:|---:|---|---|
| `knowledge_v1.py` | 1,191 | 18／28 | 0 | 僅 stdlib | AES-CKRS：Knowledge Search／AIKD／Adaptive Research／Evidence（`AMBP/sources.json:1172-1175`） |
| `oirp_v1.py` | 212 | 6／7 | 0 | stdlib + `.control_ledger` | PA-ASES Blueprint Compiler：OIRP（`sources.json:1176-1179`） |
| `compiler_v1.py` | 220 | 8／10 | 0 | stdlib + `.control_ledger` + `.oirp_v1` | PA-ASES Blueprint Compiler：四 PACK／六 payload／OpenSpec／ABAR admission |
| `sbb_v1.py` | 535 | 24／24 | 0 | 僅 stdlib（自帶 canonical_json/digest） | PA-ASES Blueprint Compiler：SBB（PACK03/04 與 FDE TRC 雙消費） |
| `fde_v1.py` | 72 | 2／2 | 0 | stdlib + `.control_ledger` | PA-ASES FDE Stack：RCA Specialist／Oracle Lock（`sources.json:1180-1183`） |
| `delivery_v1.py` | 258 | 9／10 | 0 | stdlib + `.control_ledger` | PA-ASES FDE Stack：Deliver／install／rollback |
| **合計** | **2,488** | **67／81** | **0** | 5 classes | — |

`trust_anchors.py`（非 `_v1`）另有 A1/A2 pytest summary parser（`SUMMARY_RE/ANSI_RE/SUMMARYISH_RE/_undecorate/pytest_summary_allowed`，約 59 行）亦屬 FDE Assure 能力，S1 移入 PA `assure_v1.py`（見 §4）。

### 2.2 Shared harness／無單一 child owner（2，留 AES）

| 模組 | LOC | fn_top | 理由 |
|---|---:|---:|---|
| `jit_v1.py` | 772 | 21 | AMBP components `JIT harness` 七能力為跨 K/BC/FDE/CORE 共享；`sources.json:1188-1191`；無單一 child owner。CKRS 另有自己的 `jit.py`（449 LOC，O0-O8 research DAG）。 |
| `prefab_v1.py` | 543 | 20 | prefab lifecycle 為 shared（BC-9/FDE-11/K-8/CORE-9）；無單一 child owner。 |
| **合計** | **1,315** | **41** | 保留 AES 但所有權規格缺口仍在（RCA-OWNERSHIP.md F6 自承） |

### 2.3 AES 薄控制面／治理（10，留 AES 合理）

| 模組 | LOC | fn_top／fn_all | 角色 |
|---|---:|---:|---|
| `binding_v1.py` | 273 | 11／12 | 版本矩陣／live binding（S1 +54 LOC lock/dirty/tag checks） |
| `stages_v1.py` | 310 | 8／8 | RRR/ABAR/FSAR 分層、stale |
| `host_v1.py` | 144 | 6／6 | host matrix／unattended routing |
| `security_v1.py` | 121 | 7／7 | secret scan／供應鏈 |
| `evidence_v1.py` | 68 | 3／3 | evidence receipt contract |
| `scope_v1.py` | 135 | 4／4 | full-scope no-shrink |
| `governance_v1.py` | 719 | 33／33 | CR crosswalk／治理 |
| `tools_v1.py` | 796 | 23／23 | tool/technology registry |
| `cee_v1.py` | 917 | 19／20 | CEE 三收斂描述性契約（DESCRIPTIVE_ONLY；shared K/BC/FDE/CORE，無單一 child owner） |
| `v1_audit.py` | 643 | 21／22 | 13 類審計／final gate |
| **合計** | **4,126** | **135／138** | — |

其餘 24 檔 pre-v1/legacy `src/aes` = 10,517 LOC／250 top funcs；整包 S0 `child static import = 0`（`evidence/import_graph_s0_s1.json`）。

### 2.4 S0 的 child 實際狀態（與 S0 文件自述的落差）

S0 的 `core/AES.lock.json` pin：
- `AES-PA-ASES.source_commit = 8a9493e3491a…`（舊 baseline）、`source_tree = 54b886d6…`，但 plugins 寫 `0.5.0 / 0.4.0`、`release_tag = null`；zip sha 為 `44b57950… / a51a2566…`（S1 前 dirty bytes）。
- `AES-CKRS.source_commit = 2ec70906…`、`source_tree = b48c5704…`，但 `product_version = 0.7.0`、`plugin_tree_sha256 = 25df2984…`、`release_tag = v0.7.0`；實際 tag `v0.7.0` 於 **2026-12-24 09:50:48 +0800** 才建立（晚於 S0 `02:32:04 +0800` 7 小時）。

即 S0 的「版本綁定／tree 對齊」只是字串與舊樹自洽，非 child commit/tag/release 對齊。

## 3. 能力分派矩陣（expected child vs actual AES location）

| 能力 | Expected owner（AMBP r14） | S0 實際落點（AES） | S1 AES | S1 canonical child | S1 狀態 |
|---|---|---|---|---|---|
| OIRP | PA-ASES Blueprint Compiler | `src/aes/oirp_v1.py` 212 LOC/6 fn | 11-LOC facade → `load_pa_module("oirp_v1")` | `AES-PA-ASES/src/pa_ases/oirp_v1.py` 212 LOC/6 fn | 位置已搬；child CLI 仍用舊 `oirp.py`（695 LOC） |
| Compiler/AMBP 2.0 | PA-ASES Blueprint Compiler | `compiler_v1.py` 220/8 | 11-LOC facade → `pa_ases.compiler_v1` | `compiler_v1.py` 220/8 | 已搬；舊 `compiler.py`（250 LOC）與 `bundle.py` 仍服務 PA CLI |
| Knowledge/AIKD/Evidence | AES-CKRS | `knowledge_v1.py` 1,191/18 | 11-LOC facade → `load_ckrs_module("knowledge_v1")` | `plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py` 1,191/18 | 已搬；CKRS zip 有含 runtime；舊 `aikd.py` 1,080 LOC 仍為 builtin 主路徑 |
| SBB | PA-ASES Blueprint Compiler | `sbb_v1.py` 535/24 | 11-LOC facade → `pa_ases.sbb_v1` | `sbb_v1.py` 535/24（byte-identical） | 已搬；舊 `sbb.py` 395 LOC＋AES `full_scope.validate_sbb_decision` 仍並存 |
| FDE RCA/9 gates | PA-ASES FDE Stack | `fde_v1.py` 72/2 | 11-LOC facade → `pa_ases.fde_v1` | `fde_v1.py` 72/2 | 已搬；舊 `rca.py` 497／`gate.py` 439 LOC 仍在 child |
| Delivery/install/LKG | PA-ASES FDE Stack | `delivery_v1.py` 258/9 | 11-LOC facade → `pa_ases.delivery_v1` | `delivery_v1.py` 258/9 | 已搬；舊 `deliver.py` 706 LOC 仍為 PA CLI 路徑 |
| Assure A1/A2 parser | PA-ASES FDE Stack | `trust_anchors.py` 內 ~59 行 | `trust_anchors.py` 212 LOC，alias 5 symbols from child | `pa_ases/assure_v1.py` 51 LOC/2 fn（`assure.py:428-436` re-export） | 已搬；probe 證 `pytest_summary_allowed.__module__ == "pa_ases.assure_v1"` |
| JIT 七能力 harness | Shared（無單一 child） | `jit_v1.py` 772/21 | 未搬 | 無；CKRS 另有 `jit.py` 449 LOC | 規格缺口仍在 |
| Prefab lifecycle | Shared（無單一 child） | `prefab_v1.py` 543/20 | 未搬 | 無 | 規格缺口仍在 |
| CEE 描述性 | Shared K/BC/FDE/CORE（無單一 child） | `cee_v1.py` 917＋`cee.py` 678 | 未搬 | PA `research.py` 106 LOC 有 preregister/holdout 重疊概念 | 未裁決；AES 內兩套 CEE |
| 控制面 10 項 | AES thin control plane | 4,126 LOC | 留 AES；binding +54 LOC | n/a | 合理保留 |

## 4. S1 facade／child_runtime 驗證

### 4.1 6 個 HIGH 模組確實是 facade（不再是實作）

`git diff --ignore-cr-at-eol 328e0e7..a02ddca` 的真實 delta（排除 CRLF/LF 噪音）：`src/aes` 12 檔 +289/−2,795（raw 133 檔 +8,009/−13,173 → ignore-CR +1,877/−7,041）。6 模組 numstat：

| 模組 | S0→S1 numstat (ignore CR) | S1 LOC / lines / fn / class | S1 imports |
|---|---|---:|---|
| `knowledge_v1.py` | +9/−1,279 | 11 / 14 / 0 / 0 | `from .child_runtime import load_ckrs_module as _load_owner_module` |
| `oirp_v1.py` | +11/−234 | 11 / 14 / 0 / 0 | `from .child_runtime import load_pa_module as _load_owner_module` |
| `compiler_v1.py` | +11/−241 | 11 / 14 / 0 / 0 | 同上 |
| `sbb_v1.py` | +9/−625 | 11 / 14 / 0 / 0 | 同上 |
| `fde_v1.py` | +11/−75 | 11 / 14 / 0 / 0 | 同上 |
| `delivery_v1.py` | +11/−279 | 11 / 14 / 0 / 0 | 同上 |

每個 facade 只有 docstring + import + `_impl = _load_owner_module("<name>")` + `for _name in dir(_impl): globals()[_name] = getattr(_impl, _name)`。`child_runtime.py` 新增 159 行／137 LOC／9 top funcs + 1 method／1 class `ChildRuntimeError`。

`trust_anchors.py`（248→212 LOC，−36 LOC；6→4 funcs）import `_load_pa_module("assure_v1")` 並 alias 符號；`pa_ases/assure_v1.py` 51 LOC／2 funcs 為新 canonical（由 `pa_ases/assure.py` re-export）。

### 4.2 child 端檔案與 S0 AES 實作的關係（搬移而非新寫）

- `knowledge_v1.py`：與 S0 AES `knowledge_v1.py` 僅差 docstring 第一行（1 行）；LOC 同 1,191，fn_top 同 18（sha S0 `103f264b…` → child `8fed28d0…`）。
- `oirp_v1.py`／`compiler_v1.py`／`fde_v1.py`／`delivery_v1.py`：各只差 docstring 第一行與 `from .control_ledger` → `from .v1_common`（2 行）。
- `sbb_v1.py`：與 S0 AES **byte-identical**（sha `3e0f5549…`）。
- `pa_ases/v1_common.py`（5 LOC）只提供 `canonical_digest`；`assure_v1.py` 為 S0 `trust_anchors` parser 區塊（A1/A2 邏輯不變）。

**判讀**：S1 滿足了「canonical 實作在 child owner repo」的位置條件，但 child 新增 runtime LOC 2,544（純 6 domain = 2,488）是從 AES 原樣搬移，不是 child 端獨立語義升級；且 child 原有同名領域模組未被取代（見 §6.2）。

### 4.3 `child_runtime.py` 解析與 fail-closed

- CKRS 解析順序：env（`AES_CKRS_ROOT`／`CKRS_PLUGIN_ROOT`／`CKRS_HOME`）→ `child_runtime.py` 與 cwd 的 ancestors（`base/AES-CKRS/plugin-dist/ckrs`、`base/codex-local-plugins/fullstack-v100/ckrs`、`base/ckrs`；`_normalize_ckrs` 找 `scripts/ckrs_runtime/__init__.py`，含 `base/ckrs/<version>` 依名稱反序）→ `Path.home()/.codex/plugins/cache` 的 `*/ckrs/*`、`*/ckrs`（依完整路徑字串 `sorted(reverse=True)`）。
- PA 解析順序：env（`AES_PA_ASES_ROOT`／`PA_ASES_ROOT`／`PA_ASES_HOME`）→ ancestors（`base/AES-PA-ASES/src`、`base/src`、`base/AES-PA-ASES`；需 `pa_ases/__init__.py`）。**無 home cache fallback**。
- 載入：`load_ckrs_module` 插入 `root/scripts` 到 `sys.path[0]` 後 `import ckrs_runtime.<name>`；`load_pa_module` 插入 root 後 `import pa_ases.<name>`。
- Fail-closed：找到 root 但 import 失敗 → `ChildRuntimeError("CHILD_RUNTIME_LOAD_FAILED:<owner>")`；找不到 root → 仍先嘗試 ambient `importlib.import_module(name)`，失敗才 `ChildRuntimeError("CHILD_RUNTIME_MISSING:<owner>")`。若 ambient `sys.path` 已有同名套件，會載入非預期副本（fallback 非嚴格）。

### 4.4 實測 probes（`evidence/raw/probes/probe_results.json`；沙箱僅在 lane 內）

1. **Workspace 沙箱**（S1 src + child src）：六個 facade 的 `_impl.__file__` 全部落在 `AES-CKRS`／`AES-PA-ASES`；呼叫 `oirp_v1.route_request`、`fde_v1.validate_rca`、`trust_anchors.pytest_summary_allowed` 回傳 child 實作結果。
2. **新增 ownership test** 在沙箱跑：`3 passed in 0.15s`。
3. **模擬空主機**（`_ancestors` 回空、空 USERPROFILE、無 env）：`resolve_ckrs_root()=None`／`resolve_pa_root()=None`；`load_ckrs_module` → `CHILD_RUNTIME_MISSING:AES-CKRS`；`load_pa_module` → `CHILD_RUNTIME_MISSING:AES-PA-ASES`；`import aes.knowledge_v1` → `CHILD_RUNTIME_MISSING:AES-CKRS`。fail-closed 邏輯本身成立。
4. **實際新 host cache（`aes-current-v100-20261224`）＋非 workspace cwd**：`resolve_ckrs_root → C:\Users\user\.codex\plugins\cache\ckrs-local\ckrs\0.6.0`（舊快取！），`resolve_pa_root → null`；`aes.knowledge_v1` → `CHILD_RUNTIME_LOAD_FAILED:AES-CKRS`；`aes.oirp_v1`／`aes.trust_anchors` → `CHILD_RUNTIME_MISSING:AES-PA-ASES`。
5. **舊 cache（`aes-fullstack-v100`）**：AES runtime 43 檔、`knowledge_v1.py` 54,350 bytes sha `103f264b…`（S0 內部實作）、無 `child_runtime.py`；可獨立 import（`has_internal_KnowledgeStore=true`）。
6. **Workspace marketplace `codex-local-plugins/current-v100-20261224`**（cwd=HOME）：CKRS 由同目錄 `ckrs` 解析；PA 仍解析到 workspace `AES-PA-ASES/src` —— 只是因祖先目錄有 repo sibling，不是安裝可攜。

## 5. 測試：是否真呼叫 child runtime

| 測試集 | S0 | S1 | 說明 |
|---|---|---|---|
| AES `v1/tests` | 49 檔／55 test funcs／3,809 LOC | 50 檔／58 test funcs／3,854 LOC | +`test_ownership_inner_chain.py`（56 行、3 tests） |
| AES `tests`（legacy） | 28 檔／265 test funcs | 28 檔／265 test funcs（不變） | 3 檔只改 tree pin `25df→0b37` |
| CKRS plugin-dist tests | 0.6.0：5 檔／45 test funcs | 0.7.0：6 檔／47 test funcs | +`test_knowledge_v1.py`（2 tests）；root tests 25／79 不變；receipt **124 passed** |
| PA `tests` | 0.4.0：37 檔／275 test funcs | 0.5.0/0.4.0：38 檔／281 test funcs | +`test_v1_ownership_modules.py`（6 tests）；receipt **756 passed, 1 skipped** |

結論：
- **行為測試確實執行 child code**：16 個既有 v1 需求測試 import `aes.{oirp,compiler,knowledge,sbb,fde,delivery}_v1` 並呼叫函式；S1 後這些名字是 child 模組 re-export，因此跑的是真的 child 實作（不是 mock）。`v1/tests`／`tests` 無 `unittest.mock`／`MagicMock` 包 child_runtime。
- **但沒有 fail-closed／安裝隔離測試**：無任何測試斷言 `ChildRuntimeError`／`CHILD_RUNTIME_MISSING`／`CHILD_RUNTIME_LOAD_FAILED`；新 ownership test 只檢查 `_impl.__file__` 路徑字串、facade 無特定 token、`pytest_summary_allowed.__module__` 與 workspace sibling 檔案存在，依賴 `AES-CKRS`／`AES-PA-ASES` sibling。
- **legacy 測試矛盾**：`tests/test_cli_and_isolation.py::test_runtime_has_no_pa_ases_or_ckrs_imports` 仍斷言 `src/aes/*.py` 無 `from|import pa_ases|ckrs`；S1 因使用 `importlib` 字串而照樣 PASS，但測試意圖與新 delegation 架構相反。
- lane 內 copy 實跑新 child 測試：PA `6 passed in 0.18s`；CKRS `2 passed in 0.11s`（`evidence/raw/probes/child_*_new_tests.txt`）。AES ownership 沙箱 `3 passed`。

## 6. S0→S1 量化與殘餘重複

### 6.1 AES／child 量化

- AES `src/aes`：18,694→16,427 LOC（−2,267，−12.13%）；lines 20,485→17,979；files 43→44（+child_runtime）；fn_top 499→439（−60）；fn_all 555→482（−73）；classes 14→10。
- 6 domain：2,488→66 LOC（−2,422，−97.35%）；fn_top 67→0；fn_all 81→0。
- shared harness：1,315→1,315（0）；control plane 10：4,126→4,180（+54 = binding_v1）；trust_anchors：248→212（−36）；child_runtime：+137。
- child 新增 runtime：CKRS `knowledge_v1` 1,191；PA `oirp/compiler/sbb/fde/delivery_v1` = 212+220+535+72+258 = 1,297；`assure_v1` 51；`v1_common` 5；合計 **2,544 LOC**（其中 2,488 = S0 AES 六模組原 LOC）。
- Child release commit churn（ignore CR）：CKRS `1323841..7104d26` 25 檔 +2,226/−484；PA `cca5fbe..6333584` 35 檔 +1,833/−27。AES `328e0e7..a02ddca` 133 檔 +1,877/−7,041（raw +8,009/−13,173，差額為 CRLF/LF 正規化）。

### 6.2 是否仍有 duplicate implementation？**是（P1）**

1. **Child 內部兩套模型並存**：搬入的 `*_v1` 模組沒有被 child 產品 CLI/runtime 消費：
   - PA `src/pa_ases/cli.py` 仍 import `oirp / compiler / deliver / rca / gate / assure`；`chain.py` 用 `compiler/deliver/assure`；`tasks.py` 用 `compiler/deliver`。src 內唯一引用新 v1 模組的是 `assure.py:429` re-export `assure_v1`（`evidence/child_duplicate_scan.json`）。
   - CKRS `builtin.py:448` import `aikd, artifacts, audit, jit`；src 內無任何模組引用 `knowledge_v1`（只有 tests）。舊模組：`aikd.py` 1,080 LOC/25 fn、`r5_contracts.py` 1,405/31、`jit.py` 449/14。
   - 舊 vs 新名稱重疊極少（`oirp_v1` vs `oirp.py` 0 共同 public 名；`sbb_v1` vs `sbb.py` 0；`knowledge_v1` vs `aikd.py` 0）；API／語義不同，屬兩套實作並存。
2. **AES 內其他 domain-shaped／重疊邏輯未裁決**：
   - `full_scope.py` `validate_sbb_decision`（SBB-LI 驗證器；AES 內第三套 SBB 模型）vs child `sbb.py`／`sbb_v1.py`；
   - `paases_bridge.py` `verify_bundle`（166 LOC AMBP bundle verifier）vs child `compiler_v1`／`compiler.py`；
   - `cee.py` 678 LOC＋`cee_v1.py` 917 LOC 兩套 CEE，且 PA `research.py` 106 LOC（preregister/holdout）概念重疊；
   - `ckrs_v050_bridge.py` 535＋`research_adapter.py` 604＋`ckrs_bridge.py` 129 LOC 的 CKRS artifact readers；
   - `jit_v1` 772＋`prefab_v1` 543 LOC shared harness vs CKRS `jit.py` 449 LOC。
   這些部分屬 prior RCA 承認的 AES 控制面 adapter／規格共享缺口；S1 未移動、未裁決，語義漂移風險仍在。
3. **Binding 檢錯對象錯位**：`binding_v1.build_version_matrix` 的 `runtime_source` 仍檢 `pa_ases/compiler.py`、`deliver.py`、`ckrs_runtime/__init__.py`，不是 facade 實際載入的 `*_v1.py`／`assure_v1.py`；`cache_dir` 仍硬編不存在的 `created-by-me-remote/...`、`ckrs-local/...`。S1 新增 lock/ZIP/manifest/commit/tree/dirty/tag 檢查（真實改善），但仍可在 v1 runtime 缺失／cache 錯置時 PASS。

## 7. Release／ZIP／lock／receipt／host cache 對齊

資料：`evidence/alignment_audit.json`、`evidence/cache_receipt_crosscheck.json`。

### 7.1 repo 對齊（S1 良好）

- AES `src/aes` 44 檔 == `plugin-dist/aes/runtime/src/aes` 44 檔（hash 全同）；core 的 `AES.lock.json`／`profiles/aes-joint.json`／`contracts/aes-orchestration.schema.json` 與 plugin-dist runtime 相同。
- `release/aes-1.0.0-plugin.zip` sha `ca0f814b…`、807,458 bytes、148 files == `core/release-pin.json`；gpt-upgrade `aes-1.0.0-plugin.zip` 同 sha；zip 內含 `aes/runtime/src/aes/child_runtime.py`（5,234 bytes，sha `ecef409e…`）與 6 個 527-byte facade。
- `gpt-upgrade-2026-12-23-v100/SHA256SUMS.txt`：4 個 zip 全部相符（AES `ca0f814b…`、CKRS `ad804c38…`、Compiler `4fa8e6ad…`、FDE `1b744e28…`）。
- AES lock S1：`AES-CKRS.source_commit=7104d26…`、tree `c938a602…`、`plugin_tree_sha256=0b37a6ee…`、manifest `df8c3cb9…`、`release_tag=v0.7.0`、`mounted_*` 同值；PA `source_commit=6333584…`、tree `625c1f6a…`、zip shas `4fa8e6ad…`／`1b744e28…`；與 child repo 實測全部相符。
- CKRS v0.7.0：`plugin-dist/ckrs` tree digest `0b37a6ee…`（recompute 相符）、plugin.json sha `df8c3cb9…`、release zip `ad804c38…`（265,421 bytes、57 files），與 receipt、gpt zip、lock 一致。receipt `FORMAL_RELEASED_PRIMARY`、rollback `v0.6.0`、124 passed。
- PA `6333584`：`plugin-dist/*.zip` shas `4fa8e6ad…`（8,483 bytes、8 files）／`1b744e28…`（10,830 bytes、10 files）與 lock、gpt、receipt 一致；plugin.json 的 sha `004213…`／`bcd9bfcb…` 與 receipt `manifest_sha256` 相同；receipt 佇列 `runtime_sha256` 對應 child 新檔。receipt `PAASESV1OwnerRuntimeReleaseReceipt`、`formal_release_primary_local`、756 passed 1 skipped。

### 7.2 封裝／mount 缺口（P0）

- **PA plugin ZIP 不含 runtime**：`pa-ases-blueprint-compiler-0.5.0.zip` 只有 8 檔、`pa-ases-fde-stack-0.4.0.zip` 只有 10 檔（皆 `plugin.json`＋`references`＋`skills`；無 `src/pa_ases`、無任何 `*_v1.py`/`assure_v1.py`）。child receipt 自寫 `runtime_under: "src/pa_ases"`（在 repo 而非 plugin）。
- **新 host cache／marketplace 也不含 PA runtime**：`aes-current-v100-20261224` 的 compiler 8 檔、FDE 10 檔，`has_src_or_runtime_dir=false`、`has_pa_ases_py=false`。AES 新 cache runtime 44 檔（= repo src，含 facade/child_runtime）；CKRS cache 65 檔、tree `0b37a6ee…`（含 `knowledge_v1.py`）。
- 因此 installed AES 1.0.0 從 cache 執行時，PA 的 5 個 facade＋`trust_anchors`（assure_v1）沒有任何可解析的 owner runtime（§4.4 probe 4 實證 `CHILD_RUNTIME_MISSING:AES-PA-ASES`）；只有依賴 workspace sibling `AES-PA-ASES/src` 或 env 才可運作。
- **CKRS cache 回退會命中舊樹**：`~/.codex/plugins/cache` 同時存在 `ckrs-local/ckrs/0.6.0`、`aes-fullstack-v100/ckrs/0.7.0`（舊樹 `25df2984…`，無 knowledge_v1）、`aes-current-v100-20261224/ckrs/0.7.0`（新樹 `0b37a6ee…`）。`sorted(reverse=True)` 字典序為 `ckrs-local/…` > `aes-fullstack-v100/…` > `aes-current…`，故回退先取 `ckrs-local/0.6.0` → `CHILD_RUNTIME_LOAD_FAILED:AES-CKRS`。

### 7.3 Host cache old vs new vs repo drift（唯讀量測，未修改）

| 位置 | AES runtime src | CKRS 0.7.0 | PA compiler 0.5.0 | PA FDE 0.4.0 |
|---|---|---|---|---|
| old cache `aes-fullstack-v100` | 43 檔；`knowledge_v1` 為 S0 內部實作（54,350 B，sha `103f264b…`）；無 `child_runtime.py` | 63 檔；tree `25df2984…`（舊）；無 `knowledge_v1.py` | 8 檔 metadata-only | 10 檔 metadata-only |
| new cache／marketplace `aes-current-v100-20261224` | 44 檔 == repo S1（facade 527 B、`child_runtime.py` 5,234 B） | 65 檔；tree `0b37a6ee…` == repo/lock；有 `knowledge_v1.py` | 8 檔 metadata-only（缺 runtime） | 10 檔 metadata-only（缺 runtime） |
| repo S1 | 44 檔 | tree `0b37a6ee…`、zip `ad804c38…` | repo `src/pa_ases` 有全部 v1 模組；plugin ZIP 無 | repo `src/pa_ases` 有全部 v1 模組；plugin ZIP 無 |

`~/.codex/config.toml`（唯讀）：`aes-fullstack-v100`、`aes-current-v100-20261224` 及 legacy marketplaces 同時列為 enabled=true，兩代 cache 並存。結論：**host drift 可量測且真實存在；S1 repo 與新 cache 一致，但新 cache 本身缺 PA runtime，且舊 cache 舊樹仍在可能被選中。**

## 8. Current AMBP／canonical 契約：只搬 code，治理未修

`a02ddca` 在 `AMBP/` 下只改 `AMBP/r14/FULL-SCOPE-ACCEPTANCE.json`；`sources.json`／`dag.tsv`／`governance/CR-REGISTER.tsv`／`blueprint/*` 全部未改。

- **GOV-1（P1）**：`AES/AMBP/dag.tsv` 行 139–150（T138–T149，E01–E12）write_scope = `src/aes; AES-PA-ASES; AES-CKRS; tests; plugin-dist; release`；T143 行 144（OIRP/AMBP）與 T144 行 145（SBB/Tool）明確允許 `src/aes`。T174–T185 行 175 起 scope 含 `AES-PA-ASES/fde; src/aes/effects_v2.py; tests; release`；T186 行 187 起 CORE 只有 `src/aes/...`。
- **GOV-2（P1）**：`dag.tsv` 無任何 `v1/tests` 字樣（0 hits）；T198–T208 行 199–209 write_scope 只 `checks; evidence/v1; delivery`。v1 測試無 canonical write scope。
- **GOV-3（P1）**：`AMBP/governance/CR-REGISTER.tsv` 行 8（CR-V1-07→`src/aes/sbb_v1.py`）、9（08→`compiler_v1.py`）、10（09→`trust_anchors.py`）、11–13（10/11/12→`knowledge_v1.py`）、16（15→`delivery_v1.py`）全部 `CLOSED_V1_LOCAL_TESTED`；S1 後這些 AES 檔已成 11-LOC facade／parser 委派，closure evidence 仍指向 AES 而非 child 檔／child tests／receipts。
- **GOV-4（P1）**：`AMBP/r14/README.md:4` 寫「runtime v1.0.0 與 Release 尚未實作」，root `AMBP/README.md:4` 寫已實作、CR closed；`AMBP/r14/` 缺 `OWNER-AUTHORIZATION-2026-12-23-v1-loop.md`（root 有）；`sources.json`／`dag.tsv`／`WORKSTREAMS.tsv`／`TRACEABILITY.tsv` root 與 r14 hash 相同。mirror 矛盾未修。
- **GOV-5（P1）**：`evidence/v1/audits/single-owner.json` metrics 只計 `authority_sha256`／`canonical_writer`／`owner_count`／plugins 清單；S0、S1 都 PASS，從未檢查能力落點或 child runtime 路徑；13 類 audit `summary.json` 全 PASS 不証明 ownership。
- **GOV-6（P1）**：legacy `tests/test_cli_and_isolation.py::test_runtime_has_no_pa_ases_or_ckrs_imports` 仍要求 AES 無 child import（與 delegation 相反，只因 importlib 字串而過）。
- **GOV-7（P2）**：S1 只更新 `README.md`／`AGENTS.md`／`plugin-dist/aes/README.md`；`RELEASE-v1.0.0.md`／`CLOSEOUT.md`／`HANDOFF.md` 仍為 S0 文字。

## 9. 舊 S0 evidence 是否仍會誤導

| 文件（S0 snapshot） | S0 說法／問題 | S1 狀態 |
|---|---|---|
| `AES@328e0e7:README.md §2` | 把 OIRP/Compiler/Knowledge/SBB/FDE/Delivery 列為 AES v1 runtime 能力；並稱版本綁定／live tree 對齊 | S1 `README.md` 已改為 thin control plane＋owner 表（正確）；但 S0 本文若被當現狀會誤導 |
| `AES@328e0e7:RELEASE-v1.0.0.md` | 「新增 runtime（v1 modules）：… oirp_v1… knowledge_v1… sbb_v1… fde_v1… delivery_v1」 | **S1 未更新**（不在 diff），仍暗示 AES 新增實作 |
| `AES@328e0e7:CLOSEOUT.md` | 「實作：v1 runtime 模組、… PA-ASES Compiler 0.5.0／FDE 0.4.0、CKRS 0.7.0 live binding」 | **S1 未更新**；S0 當時 child 只是 dirty WIP，說法過度 |
| `AES@328e0e7:HANDOFF.md` | v1 runtime 完整落地／executable modules | **S1 未更新** |
| S0 `core/AES.lock.json` | CKRS commit `2ec7090`/tree `b48c…` 卻標 `v0.7.0`/tree `25df…`；PA `8a9493e`/`54b8…` 卻標 0.5.0/0.4.0 | S1 lock 已更新為真實 child commit/tree/zip（正確） |
| `research/aes-v1.0.0-release-2026-12-24/RCA-OWNERSHIP.md`（candidate） | 行 9「已採取的修正」、F1–F6 | **S1 後候選**。6 模組搬移＋`assure_v1`＋新測試＋child tags/receipts 等陳述**經原件重驗屬實**；但未記錄：PA runtime 不在 plugin ZIP／host cache、child CLI 仍用舊模組（兩套並存）、cache 回退選到舊 `ckrs-local 0.6.0`、`binding_v1` 仍硬編舊 cache 路徑。所以它可作為 S1 改善證據，**不可當成完整 closure** |
| `research/aes-ckrs-loop-rca-2026-12-24/evidence/crosswalk.json` | S0 snapshot 2026-12-24T01:15Z；S0 `328e0e7`；child WIP；C05–C10 | 對 S0 準確，且已標明後續 remediation 為 boundary evidence；不可脫帽當 S1 現狀 |

## 10. 殘餘 P0／P1

### P0（目前發佈／安裝正確性）

1. **P0-1 安裝包無法解析 PA-ASES runtime（packaging/mount 缺口）**：PA plugin ZIP（8/10 檔 metadata-only）與 `aes-current-v100-20261224` cache/marketplace 皆無 `src/pa_ases`；`child_runtime.resolve_pa_root` 無 cache fallback。已安裝 cache 非 workspace cwd 實測：`oirp_v1`、`trust_anchors` 等 → `CHILD_RUNTIME_MISSING:AES-PA-ASES`。AES 1.0.0 plugin 安裝後不能自足執行被委派的 PA 能力。
2. **P0-2 cache 優先序錯誤＋舊 S0 cache 仍在 host**：`child_runtime` cache glob 字典反序先取 `ckrs-local/ckrs/0.6.0`，再 `aes-fullstack-v100/ckrs/0.7.0`（舊樹 `25df2984…`），最後才是新樹 `aes-current-v100-20261224/ckrs/0.7.0`；非 workspace 實測 `knowledge_v1` → `CHILD_RUNTIME_LOAD_FAILED:AES-CKRS`。host config 同時 enabled 舊 S0 marketplace 與新 marketplace；舊 cache AES 仍存 S0 內部實作。

### P1（ownership／治理閉環）

1. **P1-1 child 內部兩套實作**：PA/CKRS CLI/chain/builtin 仍走舊 `oirp.py/compiler.py/sbb.py/rca.py/gate.py/deliver.py/aikd.py/r5_contracts.py/jit.py`；搬入的 `*_v1` 只被 AES facade 與測試消費（除 `assure_v1` re-export）；duplicate 只是搬進 child，不是消除。
2. **P1-2 治理契約未改**：AMBP `dag.tsv` E/CORE 寬 scope、`v1/tests` 無 scope、`CR-REGISTER.tsv` closure 指向 AES facade、r14 mirror 狀態矛盾＋缺 v1-loop auth、`single-owner` audit 不看落點。
3. **P1-3 `binding_v1` 檢錯對象**：硬編 legacy 不存在 cache 路徑；`runtime_source` 檢 `compiler.py/deliver.py/ckrs_runtime/__init__.py`，不檢實際 v1 runtime；live binding 仍可能 PASS 而 v1 檔缺失／cache 錯置。新增 lock/dirty/tag checks 是實質改善但不夠。
4. **P1-4 其他 AES overlap 未裁決**：`full_scope.validate_sbb_decision`、`paases_bridge.verify_bundle`、`cee.py`/`cee_v1.py`（vs PA `research.py`）、`ckrs_v050_bridge.py`/`research_adapter.py`、`jit_v1`/`prefab_v1`（vs CKRS `jit.py`）。
5. **P1-5 測試與文件**：無 child-runtime missing/fail-closed/installed-mount 測試；legacy isolation test 與 delegation 相反；`RELEASE-v1.0.0.md`／`CLOSEOUT.md`／`HANDOFF.md` 仍 S0 文字。

### 可執行修補（建議）

1. 把 `src/pa_ases`（或明確 runtime 路徑）納入 PA plugin-dist／zip 與重建 host cache；或在安裝契約明訂 runtime 位置並加 PA cache fallback。
2. `child_runtime`：依語義版本排序（非字典序）、以 tree/digest pin 驗 owner runtime、明確拒絕/警告多 owner，移除對 `ckrs-local/0.6.0` 的優先；host 側停用舊 marketplace／清舊 cache 屬 Owner 動作（本 lane 不執行）。
3. child 產品路徑改指向 `*_v1` 或退役舊模組，補 child CLI-level 回歸；避免 child 內兩套模型。
4. 以 additive CR 修 AMBP：收窄 E01–E12 write scope、新增 `v1/tests` scope、更新 CR closure evidence 至 child 檔＋child tests＋receipts、對齊 r14 mirror README 與 auth、擴充 `single-owner` audit 檢查 capability placement。
5. `binding_v1`：檢視真實 v100 cache/marketplace 與 v1 runtime SHA；補 fail-closed/installed-cache 測試；更新 S1 release notes／closeout／handoff。

## 11. 限制

- 全部本地 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；未改任何產品 repo/tag/cache/config。
- 未重跑 AES 全套 pytest 或 child 全量 124／756 套件；receipt 計數引用自 committed receipts（未本地重證）。只實跑新 ownership 測試 copy：AES 3 passed、PA 6 passed、CKRS 2 passed。
- 無網路／remote readback 重驗；AES `evidence/v1/delivery/remote-readback.json` 自述 v1.0.0→`a02ddca`、main `6d38d96`，未重新 fetch。CKRS/PA child repo 無 remote，其 tag/receipt 為 local-only，不能證明已 push／Release。
- S0 child worktree 的 dirty 細節沿用前輪 boundary evidence；本 lane 以 S0 lock 的舊 commit/tree 與 child tag 建立時間（09:48–09:50 +0800 晚於 S0 02:32）證明時序。
- 靜態函式計數含 nested/method；LOC 為非空非註解。child 測試函式靜態計數（CKRS 126）與 receipt passed（124）可能因收集／param 差異，兩者並列。
- CEE/JIT/prefab 無單一 child owner、AES bridges 屬 adapter 或重複邏輯，屬依 AMBP components + 前輪判讀的裁決建議，不是已證 runtime crash。
- Raw diff 同時列 raw 與 `--ignore-cr-at-eol`，避免把 S1 CRLF 正規化誤計為功能刪除。

## 12. 證據索引（lane 內）

- `matrix.json`：本任務機讀矩陣（18 模組列、能力分派矩陣、量化、對齊、缺口、RCA）。
- `evidence/module_metrics_s0_s1.json`、`evidence/module_table_s0_s1.txt`、`evidence/category_summary.json`、`evidence/import_graph_s0_s1.json`
- `evidence/child_v1_metrics.json`、`evidence/child_duplicate_scan.json`、`evidence/tests_and_overlap.json`
- `evidence/alignment_audit.json`、`evidence/cache_receipt_crosscheck.json`
- `evidence/raw/probes/probe_results.json`、`evidence/raw/probes/child_pa_new_tests.txt`、`evidence/raw/probes/child_ckrs_new_tests.txt`
- `evidence/raw/s0`／`raw/s1`（git archive 抽出的 src/aes、v1/tests、tests，供重算）；`raw/children`（CKRS 0.7.0 與 PA 0.5.0-0.4.0 關鍵 runtime／receipts；已 pruned 體積大的歷史 delivery 文件與 CKRS root tests，關鍵 metrics 已在 JSON）
- `evidence/raw/scripts/*.py`：read-only 分析與 probe 腳本（路徑皆相對於 lane）
