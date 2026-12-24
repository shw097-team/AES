# T02 — AES-CKRS 歷史版本與 v0.7.0 `knowledge_v1` 深度 RCA

> **Claim ceiling:** `TEST_ENV_ONLY`；`host_authenticity_verified=false`。  
> **Lane:** `research/aes-inner-chain-deep-rca-2026-12-24/lanes/ckrs-versions/`  
> **Snapshot:** 2026-12-24T02:29Z（local repo HEAD `7104d26814309ac4635366db44775df5d9710447`，`main` clean，tag `v0.7.0`）。  
> **Write boundary:** 僅寫本 lane；AES-CKRS repo、tag、release ZIP、host cache 均未修改，亦無 bytecode/temp 留在 repo。

## 1. 結論摘要

1. **CKRS 歷史不是全部只有版號。** `v0.5.0` 與 `v0.6.0` 都有實際 wired runtime／命令增量，且 `v0.5.2` 則是明確的 version-label/allowlist-only 版本。
2. **`v0.5.1` 是窄加法相容修補，不是全域升級。** 它只新增 read-only `aes-handoff` extension／strict guard／AIKD reference pack；raw tag diff 的 883 檔中有 837 檔是沿線帶入的歷史 research 文件，產品 runtime Python 僅 5 檔 `+320/-4`。
3. **`v0.6.1`／`v0.6.2` 是 `DEPRECATED_COUNTEREXAMPLE`。** 兩者雖有實驗性 orchestration 程式碼，release 記錄已把它們降為負面證據，不可作為有效升級基線。
4. **`v0.7.0` 有真實的新增原始碼與測試，但沒有接上實際 CLI／capability。** `knowledge_v1.py` 1,284 行、2 classes、28 defs，59 行測試且有 2 passed；但 CKRS plugin runtime 內 **0 個 runtime importer**，唯一 importer 是 `plugin-dist/ckrs/tests/test_knowledge_v1.py:11`。`builtin.py`／`cli.py` 未改，CLI 仍為 69 commands／18 capabilities，無新能力註冊。AES production `src/aes`（44 個 Python 檔）與 packaged runtime 亦 **0 個 importer**；只有 AES 測試 import `aes.knowledge_v1` shim。
5. **`v0.7.0` 的 `knowledge_v1.py` 不是獨立重寫。** 與 AES v1 pre-fix（commit `c7fdb159…`，`src/aes/knowledge_v1.py`）相比，只差第 1 行 docstring；第 2 行起完全 byte-identical（`f2a77c…`），且 schema 字串仍是 `aes.knowledge.v1`。可判定為 near-verbatim transfer/adaptation，不是 independent rewrite；commits 證明時序為 AES 先、CKRS 後，commit message 自述 `Move canonical knowledge_v1 ... into CKRS`，但主觀影本意圖仍需 T05 session 證據。
6. **`v0.7.0` release 收據／pytest／probe 對同一 tag/commit/source tree 一致，但 ZIP 有一個實質邊界：** 全部 artifact 皆在 `7104d26`／tag `v0.7.0` 下追蹤；receipt、124-pass pytest、install probe 都記 raw source tree `0b37a6ee…`。但 tracked ZIP 做 LF 正規化，解壓後 member tree 是 `da49be8c…`，不是 `0b37a6ee…`；install probe 的 raw log 顯示它是從 repo `plugin-dist/ckrs`（marketplace 本地來源）安裝，不是從 release ZIP 安裝。
7. **Current host cache 仍漂移。** `~/.codex/plugins/cache/aes-fullstack-v100/ckrs/0.7.0` tree 仍為舊 `25df2984…`，缺 `knowledge_v1.py`，且 README／plugin.json 仍是舊版；AES current pin 則為 `0b37a6ee…`。本 lane 未改 cache；這是「同一 version label 0.7.0 對應三個不同 tree」的掛載風險。

## 2. 方法與證據邊界

- 直接從 `AES-CKRS` 本地 git objects 讀 tag、peeled commit、tree、parents、tracked blobs；不 checkout、不修改 index。`GIT_OPTIONAL_LOCKS=0`、`PYTHONDONTWRITEBYTECODE=1`、`PYTHONUTF8=1`，temp 指到本 lane。
- 版本比較以**語意前版**為 `diff_from_basis`：
  - `v0.2.1`（earlier baseline，無 adjacent diff）
  - `v0.3.0 ← v0.2.1`
  - `v0.5.0 ← v0.3.0`
  - `v0.5.1 ← v0.5.0`
  - `v0.5.2 ← v0.5.1`
  - `v0.6.0 ← v0.5.2`
  - `v0.6.1 ← v0.5.0`（counterexample 分支實際基線）
  - `v0.6.2 ← v0.6.1`（counterexample 實驗擴張）
  - `v0.7.0 ← v0.6.0`
- `git diff --numstat`／`--name-status` 區分：
  - `runtime_python`：`plugin-dist/ckrs/scripts/**/*.py` 與 skills 下 `.py` runtime module。
  - `skill_docs`：skills 下非 Python 文件。
  - `tests`：`plugin-dist/ckrs/tests/**` 與 repo `tests/**`。
  - `release_artifacts`：`releases/**`。
  - `plugin_metadata_docs`：plugin `plugin.json`／README／`dependencies.json`／config。
  - 其餘為 docs/research/history。
- 量化不是以版本號推論：每個版本都重算 plugin tree digest、manifest SHA、ZIP bytes/SHA/member tree、receipt/pytest/probe 交叉一致性。完整 raw 在 `evidence/raw/versions_computed.json`；全 changed-files 清單亦在其中。

## 3. 關鍵版本一覽表

| Version | 角色與分類 | Annotated tag object | Commit | Plugin tree（raw source） | Commit date (local) | Plugin files total/runtime/tests | scripts `.py` lines | static tests | ZIP bytes/files | ZIP SHA-256 |
|---|---|---|---|---|---|---:|---:|---:|---:|---|
| `v0.2.1` | earlier baseline | `7d3ee2470f30` | `7cfe492ab87e` | `7da78202c3ad` | 2026-12-16T13:05:44+08 | 46 / 43 / 3 | 1,354 | 12 | 無 tagged ZIP | — |
| `v0.3.0` | earlier baseline；substantive runtime | `2572a99c11aa` | `03642c3557d0` | `02f8b96628f6` | 2026-12-18T16:49:37+08 | 49 / 45 / 4 | 2,893 | 27 | 無 tagged ZIP | — |
| `v0.5.0` | substantive runtime upgrade | `4673636054ff` | `fb8659fc0687` | `6fbabda2abf9` | 2026-12-19T09:08:59+08 | 52 / 48 / 4 | 4,525 | 30 | 207,502 / 48 | `9a33989e4fa9…` |
| `v0.5.1` | narrow compatibility fix | `0040082dbacf` | `32032561ff97` | `dd09fa9781ac` | 2026-12-21T13:52:10+08 | 57 / 52 / 5 | 4,526 | 32 | 223,492 / 52 | `14762b2a40f7…` |
| `v0.5.2` | metadata-version-only | `6a86c9aa77d7` | `cc6cb2c6aaac` | `1ba016ff9d32` | 2026-12-21T15:58:52+08 | 57 / 52 / 5 | 4,526 | 32 | 224,596 / 52 | `97cd70ca434c…` |
| `v0.6.0` | global runtime remediation（wired substantive） | `f0c52ffbb54f` | `1323841667ca` | `6ec12a4d597f` | 2026-12-21T19:39:00+08 | 63 / 56 / 7 | 5,971 | 45 | 255,955 / 56 | `47cdbbcc9ab1…` |
| `v0.6.1` | **deprecated counterexample only** | `c592260e4fb7` | `94fd2956e397` | `3e1a11d33d49` | 2026-12-19T13:56:02+08 | 54 / 50 / 4 | 6,263 | 30 | 230,157 / 50 | `53a021dbd913…` |
| `v0.6.2` | **deprecated counterexample only** | `dfcdd130c3af` | `462430d102de` | `f7818fc220b0` | 2026-12-19T22:46:50+08 | 54 / 50 / 4 | 6,932 | 30 | 240,479 / 50 | `860ab3bc59ec…` |
| `v0.7.0` | global runtime remediation；**unwired library addition** | `cc453b014c4b` | `7104d2681430` | `0b37a6eedb6f` | 2026-12-24T09:50:47+08 | 65 / 57 / 8 | 7,255 | 47 | 265,421 / 57 | `ad804c388bfa…` |

> 完整 64 字元 hash、annotated tag object、commit tree object、parents 均在 `matrix.json#versions[*]` 與 `evidence/raw/versions_computed.json`。`scripts .py lines` 指 `plugin-dist/ckrs/scripts/**/*.py` 的 physical lines，並非全部 skills Python 行數。

### 3.1 Lineage／前版關係

- `v0.5.0` commit `fb8659…` 是 merge commit（2 parents：`03642c…`、`6da26c…`）。
- `v0.5.1`、`v0.5.2`、`v0.6.0`、`v0.7.0` 各自 tag commit 均為單 parent 的 release commits；`v0.7.0` 的 parent 是 `1323841667cacc78aa30caf397e5c3415c32b1af`（`v0.6.0`）。
- `v0.6.1` parent tag lineage 以 `v0.5.0` 為實際基線，但 commit 日期（2026-12-19）早於 `v0.5.1`／`v0.5.2`／`v0.6.0`；`v0.6.2` 又晚於 `v0.6.1`。因此不可按 SemVer 或時間單獨推「越新越有效」；`DEPRECATED_COUNTEREXAMPLE` 是 release 記錄的正式判定。
- Raw `git for-each-ref`／完整 history 在 `evidence/raw/git_refs.txt`、`evidence/raw/git_history.txt`、`evidence/raw/tag_lineage.json`。

## 4. 逐版本裁決與量化

### 4.1 `v0.5.0` — substantive runtime upgrade（真實 wired，但不是品質／成本優勝）

- **Tag/commit/tree:** annotated tag `4673636054ff…` → commit `fb8659fc…` → repo tree `ac329dbc…`；plugin subtree `59173056…`；plugin tree digest `6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f`。
- **Release artifact:** `releases/ckrs-0.5.0-skills-plugin.zip` tracked at tag，207,502 bytes／48 files，SHA `9a33989e4fa95338c35260764a46b2da8059cc84e79f89c9a216230ddf3cae37`；package manifest 對 ZIP member hash 全部一致；receipt、pytest log hash、install-probe tree 均與 raw tree `6fbabda2…` 一致；pytest receipt **104 passed / 0 failed**（130.39s）。
- **Diff vs `v0.3.0`:** total 214 files `+25,527/-859`；runtime_python 9 files `+2,229/-109`，新增 `artifacts.py`、`audit.py`、`jit.py`，並有 `builtin.py` 等 4 個 runtime 檔修改；tests 6 files `+1,478/-288`；release artifacts 8 files。
- **實際消費:** `plugin-dist/ckrs/scripts/ckrs_runtime/builtin.py:433-436` 直接 import／register `jit`、`artifacts`、`audit`，不是只新增檔案。
- **分類:** `substantive_runtime_upgrade`。  
  **反證／限制:** 這不是「全面優於 Native」的證明；release receipt 保留 `v0.5_public_rfc_dev_pilot: COST_FAIL`，且 `v0.3.0` frozen eval 不重用。

### 4.2 `v0.5.1` — narrow compatibility fix（read-only handoff guard）

- **Tag/commit/tree:** tag `0040082dbacf…` → commit `32032561ff97…` → repo tree `7c7fd50c…`；plugin tree `dd09fa9781ac95799029e62146067bb0e8102e2dee8d8f1c565732ac5446c204`。
- **Artifact:** 223,492 bytes／52 files，ZIP SHA `14762b2a40f74a0ffcf48b1ce737670c6bfa6497ac980464dca57626f6486914`；ZIP member tree 與 raw source 完全一致；receipt/pytest（**106 passed**）／probe 全部 `dd09fa97…`。
- **Raw tag diff 不能直接當產品升級:** 883 files `+192,865/-1,850`，其中 **837 files / +190,089** 是 docs/research/history 沿線帶入；產品 runtime 實質 delta 只有：
  - runtime_python 5 files `+320/-4`：新增 `skills/research/references/handoff/ckrs_module.py`（260 行）、`strict_guard.py`（55 行）與 `knowledge/ckrs_module.py` 小改；`extension_api.py` 新增 `handoff` subdir（`extension_api.py:20`）；`__init__.py` version。
  - `plugin-dist/ckrs/tests/test_aes_r7_candidate.py` 新增 42 行，`test_c01.py` 修改；release artifacts 34 files（含舊版本 ZIP/rollback 記錄）。
- **實際消費:** `handoff/ckrs_module.py:258-259` register `aes-handoff` command；extension_api 可掃 handoff subdir；屬 additive read-only protocol guard，不能称为 global runtime upgrade。
- **分類:** `narrow_compatibility_fix`。  
  **反證:** 版本字串、專案外 docs 與眾多研究檔不構成 runtime 功能；只有 handoff extension 的局部接線是實質變化。

### 4.3 `v0.5.2` — metadata-version-only（無 runtime 語意升級）

- **Tag/commit/tree:** tag `6a86c9aa77d7…` → commit `cc6cb2c6aaac…`；plugin tree `1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc`。
- **Artifact:** 224,596 bytes／52 files，ZIP SHA `97cd70ca434caba1dfa214436f186f9b0a0fafa9d2a9d4f1e08231daf5a68cec`；raw source＝ZIP member tree；pytest **106 passed**；所有 receipt 欄位一致。
- **Diff vs `v0.5.1`:** total 25 files `+865/-212`；registry categories：runtime Python **2 files `+4/-4`**、tests 1 file `+2/-2`、release 9 files、docs/metadata 15 files。
  - `ckrs_runtime/__init__.py`：`__version__` `0.5.1 → 0.5.2`（2 行之差）。
  - `skills/research/references/handoff/ckrs_module.py`：3 行版本 gate/錯誤字串 `0.5.1 → 0.5.2`。
  - `plugin.json:4`、plugin README、版本測試與 releases 文件。
- **實際消費:** 無新 command、無新 capability、無新演算法；只是版本允許集合與重封。
- **分類:** `metadata_version_only`。

### 4.4 `v0.6.0` — global-runtime remediation；同時是 wired substantive runtime upgrade

- **Tag/commit/tree:** tag `f0c52ffbb54f…` → commit `1323841667ca…`；plugin tree `6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1`。
- **Artifact:** 255,955 bytes／56 files，ZIP SHA `47cdbbcc9ab1209690413b49c67e9b317f78e7ed163964ea66909ff475051cce`；manifest／receipt／pytest **122 passed**／probe 全部一致；ZIP member tree 與 raw source `6ec12a4d…` 相等。
- **Diff vs `v0.5.2`:** total 38 files `+4,578/-413`；runtime Python 8 files `+2,692/-309`：
  - 新增 `aikd.py` 1,137 行。
  - 改 `builtin.py`（+18/-2）、`r5_contracts.py`（+297/-5）、`handoff/ckrs_module.py`（+461/-260）、`strict_guard.py`（+442/-33），新增 `tree_pin.py` 241 行。
  - tests 6 files `+1,095/-8`（含 `test_r2p8_aikd.py` 360 行、`test_r2p8_strict_handoff.py` 479 行）。
  - release artifacts 9 files；docs/metadata 11 files。
- **實際消費:** `builtin.py:448-449` `from . import ... aikd` 後 `aikd.register(api)`；capabilities 增加 `aikd_runtime`、`strict_handoff_guard`、`tree_pin_verification`（`builtin.py:189,198,201`）。handoff 直接 `_GUARD`／`_TREE_PIN` 載入與應用；這是 real wired runtime，不只是文件。
- **分類:** `global_runtime_remediation`（R2-P8 cross-stack remediation；secondary `substantive_runtime_upgrade`）。  
  **反證／限制:** `r2_p8_runtime` receipt 自述 `IMPLEMENTED_LOCAL_TESTED`／`TEST_ENV_ONLY`；不是外部品質或成本優勝證明；`v0.6.1`／`v0.6.2` 的失敗不可倒推為 `v0.6.0` 無程式碼，亦不可把實驗版反推為可推薦主版。

### 4.5 `v0.6.1`／`v0.6.2` — 僅標記 deprecated counterexample

- `v0.6.1`: tag `c592260e4fb7…` → commit `94fd2956e397…`；plugin tree `3e1a11d33d49…`；與 `v0.5.0` 相較新增 `orchestration.py` 等 16 個 runtime Py 檔、`+2,011/-24`，tests 5 files。Artifact 230,157 bytes／50 files、ZIP SHA `53a021dbd913…`。**正式判定：`DEPRECATED_COUNTEREXAMPLE`；`EVAL_INVALID_CEILING`／三臂 pilot 只有 2/4 cells／成本 gates fail。**
- `v0.6.2`: tag `dfcdd130c3af…` → commit `462430d102de…`；plugin tree `f7818fc220b0…`；與 `v0.6.1` 相較 5 個 runtime Py 檔 `+700/-16`、tests 6 files；Artifact 240,479 bytes／50 files、ZIP SHA `860ab3bc59ec…`。**正式判定：`DEPRECATED_COUNTEREXAMPLE`；held-out verdict `INVALID`（calibration/schema/ceiling/activation-analyzer failures）。**
- 這兩版有實驗程式碼，但 release 記錄的正式有效性已被 held-out／evaluation 反證；不列入有效升級基線，也不能用它們的版本號證明「有較新就較好」。
- Receipts/pytest/probe/package ZIP 一致性仍已檢查：兩版各自 tracked tag 內 artifact hash、pytest raw hash、install-probe tree 均一致；但一致性 != 品質或升級有效性。

### 4.6 `v0.7.0` — 真實原始碼增量，但 unwired；ownership 宣稱只部分成立

#### 4.6.1 Commit/tag/lineage 與變更量

- Tag `v0.7.0`（annotated object `cc453b014c4bc5f74c7ca62b53e7a4ef572faf95`）peels to commit `7104d26814309ac4635366db44775df5d9710447`，parent `1323841667cacc78aa30caf397e5c3415c32b1af`（`v0.6.0`），commit date `2026-12-24T09:50:47+08:00`。
- Repo tree object `c938a6024e82d118be66dcfaa8cb588fe8610d51`；plugin subtree object `f85359c4c995e50b2464051f637f8727cd94f23b`。
- Plugin identity：raw source tree SHA-256 `0b37a6eedb6fdf697f80bc5369d35e63719f40d1fb9f109c85b3e81466f32f7c`；manifest `plugin.json` SHA-256 `df8c3cb9807cb848250dba3309942f4fd126609a3aa7f7f661a66c171990cf73`。
- Diff `v0.6.0 → v0.7.0`：**25 files，+3,342/-1,600**（1 binary ZIP）。
  - runtime_python：2 files `+1,286/-2`；`scripts/ckrs_runtime/knowledge_v1.py` 新增 1,284 行；`skills/research/references/handoff/ckrs_module.py` ±2 行（version gate 增加 `0.7.0`）。
  - tests：3 files `+62/-3`（新增 `test_knowledge_v1.py` 59 行，2 個 `test_`）。
  - plugin metadata/docs：2 files `+38/-51`；repo docs/research 9 files `+1,420/-1,544`；release artifacts 9 files。
- `plugin.json:4` 為 `"version": "0.7.0"`，但 `scripts/ckrs_runtime/__init__.py:3` 仍 `__version__ = "0.6.0"`；CLI `version` 讀 plugin.json 所以自報 0.7.0，但 package init version 未同步（非致命，但屬 metadata 不一致）。

#### 4.6.2 `knowledge_v1.py` 原始碼與功能盤點

- Path `plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py`，SHA-256 `8fed28d0926df6cf5647205dcd1b1376c5fc2870e4bbf7ae3eb65578d0d219f6`，54,370 bytes，1,284 physical lines／1,199 nonblank／1,191 code-like（排除空行與 comment-only）。
- AST：**2 classes、28 function/method defs**：
  - `EvidenceSpan`（line 198）：`to_dict`
  - `KnowledgeStore`（line 307-949）：`__init__`, `add_raw`, `add_structure`, `add_semantic`, `inspect_record`, `list_records`, `_select_span`, `retrieve`, `verify_fallback_claim`
  - 模組級主要函式：`acl_allows`, `make_receipt`, `receipt_digest_valid`, `make_span`, `validate_rrr`（line 952）, `validate_semantic_ledger`（line 1035）, `validate_aikd_obligations`（line 1168）等。
- Imports 僅標準庫：`__future__`, `dataclasses`, `hashlib`, `json`, `re`, `typing`；無 PA-ASES、無 AES import。
- Schema 字串保留 `SCHEMA = "aes.knowledge.v1"`、`RECEIPT_SCHEMA = "aes.knowledge.receipt.v1"`（`knowledge_v1.py:30-31`）。
- 測試 `plugin-dist/ckrs/tests/test_knowledge_v1.py` 59 行，兩個 test：
  - `test_raw_structure_semantics_across_acl_and_receipts`
  - `test_raw_change_invalidates_derived_and_clears_cache`
- 本 lane 重跑該 targeted test：`2 passed in 0.09s`（`evidence/raw/pytest_knowledge_v1_rerun.txt`）。這證明 library 在 standalone 測試中可執行，不證明 CLI/capability 有接線。

#### 4.6.3 實際 CLI／capability 消費檢查（核心反證）

- `git grep`＋AST 掃描 plugin runtime／skills／tests：`knowledge_v1` 的 importer 只有
  `plugin-dist/ckrs/tests/test_knowledge_v1.py:11` `from ckrs_runtime import knowledge_v1 as kv`；
  **runtime importer = 0**。
- `builtin.py`／`cli.py` 在 `v0.6.0 → v0.7.0` 完全沒有變更；沒有 `api.command(...)` 新註冊；CLI 實跑 `plugins` 仍為 **69 commands／9 extensions／0 load errors**，`capabilities` 仍 **18 capabilities**（`evidence/raw/cli_worktree_plugins.txt`、`cli_worktree_capabilities.txt`）。無任何 capability 名稱或 basis 引入 knowledge store。
- 進一步檢查 AES S1 production 路徑：`src/aes/knowledge_v1.py` 確實存在 thin shim（line 9-12 用 `child_runtime.load_ckrs_module("knowledge_v1")`），但掃描 44 個 `src/aes/*.py` 與 packaged runtime，**production importer = 0**；只有 AES tests（`v1/tests/test_req_110_*.py`、`test_req_128_*.py`）import `aes.knowledge_v1`。因此不能把「AES 有 shim／有 tests」當成 actual CLI／capability 已消費。
- **判定:** `v0.7.0` 不是「只有版號」也不是「docs-only」：它有真實 library source 與 test；但 `effective_cli_or_capability_upgrade = false`，ownership runtime 遷移在有效能力層面 **未閉合**。

#### 4.6.4 與 AES v1 pre-fix `knowledge_v1.py` 的 hash／行級關係

- AES pre-fix：commit `c7fdb159299a0e5be133b3e7e1e8635987691799`，`src/aes/knowledge_v1.py`，54,350 bytes，SHA-256 `103f264b74263c478e533348e6a74528e0f213c3969e469a8f87b4e400dc1ad8`，1,284 lines。
- CKRS `v0.7.0`：54,370 bytes，SHA-256 `8fed28d0926df6cf5647205dcd1b1376c5fc2870e4bbf7ae3eb65578d0d219f6`，1,284 lines。
- **關係：** 唯一 diff 是第 1 行 docstring 由 AES 版本改為 CKRS 版本；第 2 行起 byte-identical，雙方 body SHA-256 同為 `f2a77c911a35fa3664c80ce0615e6f2216c809b2ad55da4549552f847608dffa`；文字序列相似度 0.998804268。這足以支持 **near-verbatim transfer / adapted copy**，排除 independent rewrite。
- **歷史方向邊界：** AES pre-fix commit date `2026-12-24T00:22:22+08:00` 早於 CKRS `v0.7.0` commit `2026-12-24T09:50:47+08:00`；CKRS commit body 自述 `Move canonical knowledge_v1 RAW/STRUCTURE/SEMANTICS/JIT ... into CKRS plugin runtime`。commits 可證時序與搬移宣稱，但誰在何 session、以何指令作出 copy/adapt、是否經由其他暫存檔，仍須 T05 session 證據；不可只憑 mtime 或檔案相似度宣稱主觀因果。

## 5. v0.7.0 Release Receipt／Pytest／Install Probe／ZIP 交叉檢查

### 5.1 同一 commit／tag／raw source tree

- `releases/ckrs-0.7.0-release-receipt.json`、`ckrs-0.7.0-pytest-receipt.json`、`ckrs-0.7.0-pytest.txt`、`ckrs-0.7.0-install-probe.json`、`ckrs-0.7.0-install-probe-raw.txt`、`ckrs-0.7.0-package-manifest.json`、`ckrs-0.7.0-package-report.json`、`ckrs-0.7.0-release-notes.md`、`ckrs-0.7.0-skills-plugin.zip` 全部都在 tag `v0.7.0`／commit `7104d26` tree 中，WORKTREE clean 時 bytes 與 tag 相同。
- Release receipt：version `0.7.0`、tag `v0.7.0`、rollback LKG `v0.6.0`、`FORMAL_RELEASED_PRIMARY`；tree `0b37a6ee…`、manifest `df8c3cb9…`；archive SHA/bytes/files 與 tracked ZIP 全部一致；`install_tree_match=true`、`lkg_rollback_ok=true`。
- Pytest receipt：`124 passed / 0 failed`、154.74s；`raw_sha256=5a638053…`、195 bytes 與 tracked `ckrs-0.7.0-pytest.txt` 一致；tree `0b37a6ee…`。
- Install probe receipt：installed 0.7.0／installed tree `0b37a6ee…`／expected `0b37a6ee…`／`tree_match=true`；LKG `0.6.0` tree `6ec12a4d…`。

### 5.2 但 ZIP 解壓 tree 與 raw source/probe tree 不相同

- Tracked ZIP：265,421 bytes、57 files、SHA-256 `ad804c388bfa6670fb051702078d80401e51269b54932dd2e3c525e66a8cfcea`；其 57 個 member hash 全部與 `ckrs-0.7.0-package-manifest.json` 的 file entries 相符，manifest 的 `archive_sha256` 也相符。
- 但 ZIP 解壓後，按其 member bytes 重算 CKRS 定義的 tree digest 是：
  **`da49be8c6115ccb3ff1f03bd6415ff6e6e949bd74a311c22ea3048780a97becb`**
  不是 raw source tree `0b37a6eedb6fdf697f80bc5369d35e63719f40d1fb9f109c85b3e81466f32f7c`。
- 原因可由 `scripts/build_release.py:24-27` 直接看到：`TEXT_SUFFIXES` 成員在寫入 ZIP 前替換 `\r\n` → `\n`。5 個檔案受影響：`README.md`、`config/ckrs/knowledge/connectors/u1-policy.json`、`plugin.json`、`scripts/ckrs_runtime/__init__.py`、`skills/research/references/methods/ARIS-LICENSE.txt`。tag raw tree hash 是以 CRLF 原 bytes 計；ZIP 是 LF normalized。
- `ckrs-0.7.0-install-probe-raw.txt` 顯示 official probe 是 `codex plugin marketplace add <AES-CKRS repo> --json`，再 `plugin add ckrs@ckrs-local`，plugin list 的 source path 是 `AES-CKRS\plugin-dist\ckrs`；**它安裝的是 live source directory，不是這個 tracked ZIP**。所以 probe 的 `0b37` 對 raw source 成立，但不能證明 ZIP 解壓為 `0b37`。
- 實測把 tracked ZIP 解到 lane temp 後執行 `scripts/ckrs.py version`：回報 version `0.7.0`，但 `plugin_tree_sha256 = da49be8c…`（`evidence/raw/cli_zip070_extracted_version.txt`）。
- Package report 的 `plugin_tree_sha256: 0b37…` 是 raw source tree；`crlf_in_zip_members: false` 僅表示 ZIP members 已做 LF 正規化。兩欄並列容易被下游解讀為 ZIP tree 也對 pin 成立；若以 ZIP 當可安裝 release artifact 並用 CKRS tree digest 對 pin，會得到 `da49` 而非 `0b37`。

## 6. Host Cache／Mount Drift 量測（未修改 cache）

| 路徑 | Tree digest | Files total | Runtime files | 與 current tag 關係 |
|---|---|---:|---:|---|
| `AES-CKRS/plugin-dist/ckrs` + `v0.7.0` tag raw | `0b37a6eedb6f…` | 65（57 runtime + 8 tests） | 57 | 基準；AES current profile/lock pin |
| tracked `ckrs-0.7.0-skills-plugin.zip` 解壓 | `da49be8c6115…` | 57（無 tests） | 57 | LF normalized，與 raw source 不同；不等於 0b37 |
| `~/.codex/plugins/cache/aes-fullstack-v100/ckrs/0.7.0`（current host） | `25df2984125a…` | 63 | 56 | 舊 cache；不等於上述任何一個 |
| `~/.codex/plugins/cache/ckrs-local/ckrs/0.6.0`（LKG） | `6ec12a4d597f…` | 63 | 56 | 與 `v0.6.0` tag 一致（LKG 正常） |

### 6.1 Cache 與 current tag 的檔案差異

- Missing：`scripts/ckrs_runtime/knowledge_v1.py`、`tests/test_knowledge_v1.py`。
- Modified：`README.md`（cache 7,088B，tag 5,826B）、`plugin.json`（cache 993B，tag 1,116B）、`tests/test_c01.py`、`tests/test_r2p8_strict_handoff.py`。
- Runtime 層實際差異：**1 個 missing runtime file（knowledge_v1.py）＋2 個 modified runtime/metadata file（README.md、plugin.json）**；cache 目錄建立時間 2026-12-24T01:14:25Z（逐 lane raw `cache_drift.json` 記錄），早於 S1 `v0.7.0` commit 01:50:47Z。
- `.codex` cache 的 `plugin.json` 仍 version `0.7.0`，但 manifest SHA 是舊 `d9a9b9ac…`，不是 current tag `df8c3cb9…`；因此單看 version string 無法區分新舊 0.7.0。

### 6.2 對新版掛載的影響（boundary）

1. **既有 host cache 不因 tag/commit 更新而自動等同於新 release。** 同名版本 `0.7.0` 的 cache 仍 `25df…`，缺 `knowledge_v1.py`，且 plugin.json/README 舊；若官方 install 以同名版本已存在而 skip，會保留 stale cache。這是 mount drift，不是本 lane 可代為 hand-edit 的修復。
2. **即使重新由 tracked ZIP 解壓，樹也不等於 pin `0b37…`。** ZIP member tree `da49…` 表示 fresh mount from ZIP 會與 current AES pin/tree receipt 不一致；需要使用 raw source 的 official install／marketplace，或先修正 release packaging／版本／pin 流程（由 Main/T06 決定，不在本 lane 改 repo）。
3. **Current AES pin 也是邊界：** current `AES/core/AES.lock.json:73-87` 與 `core/profiles/aes-joint.json:14-217` 期待 CKRS `0.7.0`／tree `0b37…`；但實際 host cache 是 `25df…`。因此「有 0.7.0 cache」與「pin readback 通過」不能互相替代；mount 的身分必須以實際 tree digest 對照。
4. **禁止 hand-edit cache：** 本 lane 僅讀取 cache，未改寫、未刪除、未重新安裝任何 cache；正式修復需經 official marketplace/install 或 release owner 流程。

## 7. 反證與常見誤判

- **反證 1（版號 ≠ 能力）:** `v0.5.2` 的 runtime diff 只有 4 行版本字串／allowlist；`v0.7.0` plugin.json 升版但 `ckrs_runtime.__version__` 停留在 `0.6.0`，且 `knowledge_v1` 無 CLI 接線。不能以 `plugin.json` version、tag 名、docs claim 當實質升級。
- **反證 2（有 code ≠ wired capability）:** `knowledge_v1.py` 是真 code 且 targeted tests pass，但 runtime importer 0；AES production importer 0；CLI 仍 69 commands/18 capabilities。這是「unwired library addition」，不是有效 CLI/capability 升級。
- **反證 3（有 docs/receipts ≠ artifact bytes 一致）:** `v0.6.0` 122 passed → `v0.7.0` 124 passed 的 receipts 與 ZIP SHA 真的存在且一致到同 tag，但 ZIP LF normalization 使 member tree `da49…`；install probe 安裝 raw source directory，不是 ZIP。兩個事實要並列，不能互相抹去。
- **反證 4（counterexample）:** `v0.6.1`/`v0.6.2` 有大量 orchestration code，仍被官方記錄為 `DEPRECATED_COUNTEREXAMPLE`；版本存在不等於有效升級。
- **反證 5（history noise）:** `v0.5.1` vs `v0.5.0` raw tag diff 883 檔中 837 檔是 research/docs history；不能把 raw total +192k 當成 runtime 增量。

## 8. 量化總表（required primary history 5 版）

| 版本 | Runtime Python diff（vs basis） | 新增／關鍵模組 | Tests 變化 | Release artifact | 分類 |
|---|---:|---|---:|---|---|
| `v0.5.0` | 9 files `+2,229/-109` | `artifacts.py`, `audit.py`, `jit.py` | 6 files `+1,478/-288` | 48 files / 207,502B；104 passed | substantive runtime upgrade（wired） |
| `v0.5.1` | 5 files `+320/-4` | `handoff/ckrs_module.py`, `strict_guard.py`（narrow extension） | 3 files `+433/-379` | 52 files / 223,492B；106 passed | narrow compatibility fix |
| `v0.5.2` | 2 files `+4/-4` | 無（version strings/allowlist） | 1 file `+2/-2` | 52 files / 224,596B；106 passed | metadata-version-only |
| `v0.6.0` | 8 files `+2,692/-309` | `aikd.py`（1,137 行）, `tree_pin.py`（241 行） | 6 files `+1,095/-8` | 56 files / 255,955B；122 passed | global runtime remediation（wired） |
| `v0.7.0` | 2 files `+1,286/-2` | `knowledge_v1.py`（1,284 行，unwired） | 3 files `+62/-3`；targeted 2 passed | 57 files / 265,421B；receipt 124 passed | global runtime remediation／unwired library；非有效 CLI 升級 |

> 原始 diff 分類數字（含 docs/research noise）在 `matrix.json#versions[*].diff_from_basis`；完整 changed-file list 在 `evidence/raw/versions_computed.json`。`v0.5.2` 的 runtime Python diff 計算含 `knowledge` 的 `.py` 與 scripts 的 `__init__.py`，不計 docs。

## 9. 限制（Explicit Limits）

1. 本 lane 是本機唯讀資料；`claim_ceiling=TEST_ENV_ONLY`、`host_authenticity_verified=false`。無 remote configured，未做 GitHub Release/遠端 readback，不能證明遠端是否有其他 0.7.0。
2. 只重跑直接相關的 `plugin-dist/ckrs/tests/test_knowledge_v1.py`（2 passed）；未重跑完整 124-test suite（避免長時間與不必要 repo/tmp 寫入風險）。完整 receipt 的 raw log hash 與其 tree identity 已直接核對；receipt 自報仍為 `TEST_ENV_ONLY`。
3. Import 分析是靜態 AST／grep（掃 CKRS runtime/skills/tests 與 AES 44 個 production Python 檔）；未做 runtime instrumentation，因此不能把靜態 0 importer 解讀為「永遠不可能由未追蹤的外部 caller 動態載入」；但就 repo 內 actual CLI/capability 路徑，0 importer／無新命令是直接反證。
4. `knowledge_v1` 與 AES pre-fix 的 hash/diff 證明程式碼血緣和近逐字相同，但 commit timestamp 只證明時序；主觀 causal direction（誰複製誰、經過哪個 session/動作）留待 T05 sessions-intent，不在此 lane 過度宣稱。
5. `cache_drift.json` 的建立／修改時間只是修正佐證，不單獨作因果證明；主要證據是 bytes/tree digest、tracked artifact 與 raw probe path。
6. 未修改 AES-CKRS repo、tag、release ZIP、host cache，也沒有 push 或遠端寫入；所有產物僅位於本 lane。

## 10. Evidence Index

- `matrix.json` — T02 curated version array、diff stats、classification、feature/release/mount evidence。
- `evidence/raw/versions_computed.json` — 完整版本／diff／artifact checks（含所有 changed paths）。
- `evidence/raw/git_refs.txt`、`git_history.txt`、`tag_lineage.json` — refs、history、tag→commit/tree/parents/ancestry。
- `evidence/raw/adjacent_diff_numstat.txt`、`adjacent_diff_summary.json` — 逐 adjacent raw numstat/name-status。
- `evidence/raw/v070_import_graph.txt`、`aes_consumption_scan.json` — knowledge_v1 import graph、AES production scan、AES CKRS pins。
- `evidence/raw/v070_knowledge_v1_vs_aes_pre_diff.txt` — AES pre-fix vs CKRS v0.7.0 unified diff。
- `evidence/raw/v070_release_evidence.json` — 0.7.0 receipt／pytest／probe／manifest／report／notes raw evidence。
- `evidence/raw/cache_drift.json`、`cli_zip070_extracted_version.txt`、`cli_worktree_*.txt` — cache 三樹漂移、ZIP 解壓 CLI tree、current CLI readback。
- `evidence/raw/pytest_knowledge_v1_rerun.txt` — targeted tests rerun raw log。
- `evidence/scripts/collect_ckrs_versions.py`、`collect_aes_consumption.py`、`build_matrix.py` — 可重現唯讀收集與 matrix 建置腳本。

