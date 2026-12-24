# AES 全棧內鏈版本實質內容深度 RCA（第二輪）

**主題：** `AES-CKRS`、`AES-PA-ASES Blueprint Compiler`、`AES-PA-ASES FDE Stack` 各歷史版本是否有對應而真實的實質升級，或大部分被吸收成 AES 主體升級；完整事件根因與解決方案。

| 項目 | 值 |
|---|---|
| 日期 | 2026-12-24（Asia/Taipei） |
| Snapshot | 約 `2026-12-24T02:18Z` |
| Previous RCA | `research/aes-ckrs-loop-rca-2026-12-24/`／remote branch head `7a4bd16` |
| S0（初始 v1 交付） | AES `328e0e7`；child tracked baseline 尚無正式 v0.7.0/0.5.0/0.4.0 內容 |
| S1（後續 ownership 修補 release） | AES tag `v1.0.0` → `a02ddca`，main `6d38d96`；CKRS tag `v0.7.0` → `7104d26`；PA tags Compiler `0.5.0` / FDE `0.4.0` → `6333584` |
| Current host-cache snapshot（post-cutoff） | `aes-current-v100-20261224`：AES 1.0.0 / CKRS 0.7.0 / Compiler 0.5.0 / FDE 0.4.0；本次 RCA Main 以官方 CLI 安裝，`current-plugin-mount.json` 為 `02:19:50Z` 檔案快照，非 live loader probe，也不倒算為 `02:15Z` S1 release session 成果 |
| Claim ceiling | `TEST_ENV_ONLY`；`host_authenticity_verified=false` |

> **總裁決（QUALIFIED_YES）：**
> **不是所有歷史升級都只有版號。** `CKRS v0.5.0`、`v0.6.0`，以及 Compiler/FDE `v0.4.0/v0.2.0` 都有真實 wired runtime code、測試與 release receipts。
> **但在 v0.8–v0.11 連續四版 child 零變更，而 v1.0 初始交付更把 6 個 HIGH-confidence domain 共 2,488 LOC 全部做在 AES 主體，child static imports = 0。** 這正是「大部分 v1 實質新內容被窄化為 AES 主體」的決定性證據。
> **事後 S1 確實把 2,544 LOC 幾乎原樣搬回 child，並建立 commits/tags/receipts，所有權位置確有改善；但 child CLI 仍未消費新 v1 模組、PA plugin ZIP 不含 Python runtime、installed-cache resolution 會先命中舊 CKRS 0.6.0、AMBP write scope/CR/mirror 未更新。故 S1 是有效的 ownership relocation／局部修補，不是獨立新能力完成或根因全清。**

---

## 1. 先回答問題

### 1.1 「是否只有更改版本號？」

**否。** 歷史上有可分級的差異：

| 類型 | 版本例 | 判定 |
|---|---|---|
| 真實、已接線 runtime 升級 | CKRS `0.5.0`、`0.6.0`；FDE `0.1.1`；Compiler/FDE `0.4.0/0.2.0` | 有新 modules／functions、實際 CLI/registry import、tests；量化見 §2 |
| 窄相容修補 | CKRS `0.5.1` | 產品 runtime 5 Python files `+320/-4`，read-only `aes-handoff`／strict guard；非大型重寫 |
| 純版號／metadata | CKRS `0.5.2`；Compiler `0.3.5`（該步） | CKRS runtime 僅 `+4/-4` 版本字串／allowlist；Compiler 只改 skills 文字＋重標 |
| 無效反例 | CKRS `0.6.1`、`0.6.2` | 有實驗 code，但 evaluation/held-out 失敗；只能保留為 deprecated counterexample |
| 所有權搬移／未接線 library | CKRS `0.7.0`；PA `0.5.0/0.4.0` S1 | 有真實 code 和 tests，但近乎逐字搬自 AES S0；CKRS CLI importers=0、PA 預設 CLI 仍用舊模組 |

所以不能把「有 tag」當「有實質升級」，也不能反過來說「全部都是版號」。每版都必須看 **product runtime diff → actual importer/consumer → tests/receipts → packaging/mount**。

> **量化口徑：** LOC＝非空、非註解行；total lines＝物理行。PA v1 七個模組合計 1,539 total lines（其中 1,353 LOC）；child 新增 runtime LOC `2,544` 包含六個 domain 2,488＋`assure_v1` 51＋`v1_common` 5，**不含** `compiler.py` 6 與 `assure.py` 10 的 16 LOC glue。

### 1.2 「是否大部分實質升級被窄化成 AES 主體？」

**針對 v1.0 初始交付 S0，是，高信心成立。**

- AES S0 `src/aes`：43 Python files、18,694 LOC、555 functions。
- 其中 6 個 HIGH-confidence 內鏈 domain modules：
  `knowledge_v1`、`oirp_v1`、`compiler_v1`、`sbb_v1`、`fde_v1`、`delivery_v1`
  共 **2,488 LOC、67 top-level／81 total functions、5 classes**。
- 這 6 個模組在 AES 內的 **child static import statements = 0**；AES `v1/tests` 也沒有 child import。
- 同期 child repo 仍是舊 heads：CKRS `1323841`（v0.6.0）、PA `cca5fbe`（Compiler 0.4.0/FDE 0.2.0）；0.7.0／0.5.0／0.4.0 只是 dirty 版號／allowlist／ZIP／+6 行文字投影。

**針對 S1 補救，仍有「搬移完成、消費與治理未完成」的雙層結果：**

- AES 6 個 domain modules 已降為 `6 × 11 LOC = 66 LOC`、0 functions、0 classes（**−2,422 LOC／−97.35%**）；AES `src/aes` 總 LOC `18,694 → 16,427`（−12.13%）。
- child 端新增 **2,544 LOC**：CKRS `knowledge_v1` 1,191 LOC；PA v1 modules 1,297＋`assure_v1` 51＋`v1_common` 5。
- 但 `knowledge_v1` 與 AES S0 只差第 1 行 docstring；`sbb_v1` byte-identical；其餘四個只改 docstring／import 共 2 行。**這是所有權歸位，不是 child 獨立新研發。**
- CKRS `knowledge_v1` 的 runtime importers = 0（唯一 importer 是 test）；PA v1 模組只被 tests/AES facade 消費，舊 CLI/chain 仍用 `oirp.py/compiler.py/sbb.py/rca.py/gate.py/deliver.py`。
- `cee_v1` **917 LOC（992 total lines）** 仍留在 AES，與歷史「CEE 作 Compiler 升級」原意有張力；`jit_v1`＋`prefab_v1` 1,315 LOC 也屬 shared harness，owner 未裁決。

---

## 2. 歷史版本實質內容鑑定

### 2.1 AES-CKRS

| 版本 | Tag → commit | 產品 runtime 實質內容 | 判級 |
|---|---|---|---|
| `v0.3.0` | `03642c35` | 早期基線 runtime `+2,436/-61` Python lines，有 r5_contracts/CLI/parser/evidence 演進 | earlier substantive baseline |
| `v0.5.0` | `fb8659fc` | runtime 9 Python files **`+2,229/-109`**；新增 `artifacts.py`、`audit.py`、`jit.py` 並經 `builtin.register` 接線；104 passed receipt；pilot 仍 `COST_FAIL` | **真實 wired runtime 升級** |
| `v0.5.1` | `32032561` | 產品 runtime 5 files **`+320/-4`**：read-only `aes-handoff`、strict guard；raw tag diff 883 檔係 837 檔沿線帶入 history/docs，不是 runtime 重寫 | **窄相容修補** |
| `v0.5.2` | `cc6cb2c6` | runtime 2 files **`+4/-4`**：`__version__`／handoff allowlist 字串 | **metadata-version-only** |
| `v0.6.0` | `13238416` | runtime 8 files **`+2,692/-309`**；`aikd.py` 1,137 lines、strict guard/tree pin 接線；122 passed | **真實 wired 實質升級／跨棧 R2-P8 remediation** |
| `v0.6.1` / `v0.6.2` | `94fd2956` / `462430d1` | 真有 experimental runtime，但 eval/held-out 失敗（INVALID/ceiling） | **DEPRECATED_COUNTEREXAMPLE，不是有效升級** |
| `v0.7.0` S1 | `7104d268` | `knowledge_v1.py` 1,284 total lines／1,191 LOC、2 classes、28 defs；+2 tests（2 passed）；receipt 124 passed；**runtime importers 0、commands 69/capabilities 18 不變** | **unwired substantive library addition／ownership relocation** |

CKRS 0.7 的其他關鍵事實：
- AES pre-fix `knowledge_v1` SHA `103f264b…`；CKRS SHA `8fed28d0…`；body 自 line 2 起 byte-identical，schema 仍 `aes.knowledge.v1`。
- tag/receipt/pytest/install probe 都指 `7104d26`；source tree `0b37a6ee…`，但 tracked ZIP 解壓 member tree 為 `da49be8c…`（LF 正規化），install probe 實際安裝 repo `plugin-dist/ckrs` 目錄、不是 ZIP。
- 同一版號 `0.7.0` 已有三個 trees：source/probe `0b37…`、ZIP extract `da49…`、舊 host cache `25df…`（缺 `knowledge_v1`）。
- `plugin.json` 已標 `0.7.0`，但 `plugin-dist/ckrs/scripts/ckrs_runtime/__init__.py` 的 `__version__` 仍 `0.6.0`，屬 S1 metadata 一致性缺口。

### 2.2 Blueprint Compiler

| 版本 | Tag → commit | 實質內容 | 判級 |
|---|---|---|---|
| `0.3.4` baseline | `8a9493e` | baseline；無專屬 tag，舊 ZIP 由 archive commit 補存 | baseline |
| `0.3.5` | `5b8d819` | **skills text only**：owner-intent-reconstruct／comparative-evaluation SKILL × core+dist；0 runtime LOC | **skills/版本，不是 runtime 升級** |
| `0.4.0` | `cca5fbe` | 45 files `+3,756/-120`；`oirp.py` +764、`compiler.py` +6/-5、shared `sbb.py` +442、`test_oirp` +193；OIRP/SBB 真接 child runtime | **真實 wired runtime 升級** |
| `0.5.0` S1 | `6333584` | 新 `oirp_v1` 237 total lines、`compiler_v1` 244、shared `sbb_v1` 630、`v1_common` 8；`sbb_v1` 與 AES S0 byte-identical，其餘僅2行差異；child CLI 仍用舊 `oirp.py/compiler.py`；plugin ZIP 8 files 無 runtime | **ownership relocation，不是獨立新能力；包裝／消費未閉環** |

### 2.3 FDE Stack

| 版本 | Tag → commit | 實質內容 | 判級 |
|---|---|---|---|
| `0.1.0` baseline | `8a9493e` | baseline | baseline |
| `0.1.1` | `5b8d819` | **+436/-18 LOC**：新 `gate.py` 207 lines、`execution.py` +117、`assure.py` +22、`deliver.py` +48、`cli.py` +39、`recovery.py` +3；+35 test lines | **真實 wired runtime 升級** |
| `0.2.0` | `cca5fbe` | 與 Compiler 0.4.0 同一 release train；`rca.py` +551、`gate.py` +297/-24、`assure.py` +68/-22、`deliver.py` +99/-2、`cli.py` +62/-1、RCA TOML 23；FDE tests +751、shared test_sbb +211 | **真實 wired runtime 升級** |
| `0.4.0` S1 | `6333584` | 新 `fde_v1` 78 total lines、`delivery_v1` 282、`assure_v1` 60、`assure.py` re-export +10、`v1_common` 8；A1/A2 parser 由 AES `trust_anchors` 抽出；ZIP 10 files 無 runtime；child CLI 仍用舊 `rca.py/gate.py/deliver.py` | **ownership relocation；非全新 FDE 功能且未整合** |

### 2.4 跨版本量化判讀

- 「有實質 runtime 升級」的 child 版本至少有：CKRS `0.3.0`、`0.5.0`、`0.6.0`；FDE `0.1.1`；Compiler/FDE `0.4.0/0.2.0`。合計不是零，也不是全是版號。
- 「明確無效／無新能力」：CKRS `0.5.2` 純版號；Compiler `0.3.5` 純 skills/版本；`0.6.1/0.6.2` 是失敗反例。
- v0.8–v0.11：child 固定 `0.6.0/0.4.0/0.2.0`，連續四個 AES release 無 child product code 升級。
- v1 S0：child 版本字串／ZIP 改動不形成有效 runtime 升級；6 個 HIGH domain 2,488 LOC 全部在 AES。
- v1 S1：2,544 LOC 移回 child，但搬移後 child 舊 CLI 未消費、PA ZIP 不含 runtime、host cache 解析仍錯；屬於「把錯置的 code 歸位」而非「在 child 原生完成了新一輪功能研發」。

---

## 3. S0 → S1 Ownership 對比

| 指標 | S0 `328e0e7` | S1 `a02ddca` / child tags | 判讀 |
|---|---:|---:|---|
| AES `src/aes` 檔數 | 43 | 44（+`child_runtime.py`） | child runtime resolver 進 AES |
| AES `src/aes` LOC | 18,694 | 16,427（−2,267，−12.13%） | 實作確實外移 |
| 6 HIGH domain LOC in AES | **2,488** | **66**（6×11 facade） | −97.35%，位置修正真實 |
| 6 HIGH funcs/classes in AES | 67 top／81 total／5 classes | 0／0／0 | 真正變薄 |
| Child 新增 runtime LOC | 0（只有 version/WIP） | **2,544** | CKRS 1,191；PA 1,353 |
| Child 新 code 與 AES S0 相比 | — | 近乎逐字：1/2/0 行差異；`v1_common` +8 行 | relocation，不是新算法研發 |
| AES v1 tests | 49 files／55 test funcs | 50 files／58 funcs（+3 ownership） | 真新增 ownership regression |
| Current 新 cache 非 workspace cwd | — | AES cache 缺 PA runtime；CKRS 回退命中 `ckrs-local 0.6.0` | **installed E2E 未閉合** |
| AMBP write scope / CR / mirror | 可讓 AES 吸收 | **S1 未改** | **governance root cause 仍未修** |

### 3.1 S1 真正修好的事

1. 6 個 HIGH domain capability 實作由 AES 移回 CKRS／PA owner；AES facade 經 `child_runtime` 載入 children。
2. CKRS 0.7.0／PA 0.5.0/0.4.0 已有 commits、tags、release receipts、package hashes；AES lock/profile/release-pin 與 child artifacts 對齊。
3. A1/A2 pytest-summary parser 由 AES `trust_anchors` 抽出至 PA `assure_v1`，AES 只委派。
4. 新增 ownership tests：AES 3、PA 6、CKRS 2；本次 lane 副本實跑皆 pass。
5. `binding_v1` 增加 lock/ZIP/manifest/commit/tree 等檢查；AES release README/AGENTS 更新為 thin control plane。

### 3.2 S1 未修／未證的 P0/P1

**P0-1：PA framework runtime 不在安裝包。**
- Compiler 0.5.0／FDE 0.4.0 plugin ZIP 及 plugin-dist 只有 8／10 個 `plugin.json`＋skills/references，無 `src/pa_ases`。
- `child_runtime.resolve_pa_root` 無 cache fallback；從安裝 cache、非 workspace cwd 實測 `aes.oirp_v1`、`aes.trust_anchors` → `CHILD_RUNTIME_MISSING:AES-PA-ASES`。
- 即「新 plugin 已掛載」但未消費者情境下，AES 1.0.0 facade 無法載入 PA runtime。

**P0-2：cache 回退選到舊樹。**
- `child_runtime` 以 reverse lexicographic 掃 cache，實測先命中 `cache/ckrs-local/ckrs/0.6.0`（缺 `knowledge_v1`），不是新 `aes-current.../ckrs/0.7.0`；`aes.knowledge_v1` import → `CHILD_RUNTIME_LOAD_FAILED:AES-CKRS`。
- Host 同時 enabled 舊 `aes-fullstack-v100`（S0 內部實作、CKRS tree `25df…`）與新 marketplace；新 cache PA 又無 runtime。多版本共存下版本/來源歧義未解。

**P1-1：child 內部兩套模型並存。**
- PA 舊 CLI/chain 仍 import `oirp.py/compiler.py/sbb.py/rca.py/gate.py/deliver.py`；除 `assure.py:429` 的 production re-export 外，其餘新 `*_v1` 只被 tests／AES facade 消費。
- CKRS `builtin.py` 仍用舊 `aikd/artifacts/audit/jit`；`knowledge_v1` 只被其 test import。
- 因此目前只是「把第二套模型搬到 child」，不是 child 產品真正單一 canonical runtime。

**P1-2：canonical governance 未改。**
- AMBP `dag.tsv` E01–E12/T138–T149 仍允許 `src/aes; AES-PA-ASES; AES-CKRS; tests; plugin-dist; release`；`v1/tests` 不在任何 write_scope。
- `CR-REGISTER.tsv` 多筆 closure 仍指 `src/aes/*_v1.py`（S1 後只是 11-LOC facade）。
- `AMBP/r14/README.md` 仍說 runtime 未實作；root 與 mirror 狀態／CR 欄位矛盾；`single-owner` 稽核只計 owner_count。
- `binding_v1` 仍硬編 legacy cache 路徑、檢舊 child 檔，不驗 facade 真正用的 v1 runtime 檔。

**P1-3：child git remote／release 血緣。**
- CKRS、PA repo 無 configured remote；cutoff 後未見 child git push 命令。Release assets 上傳不等於 GitHub child git refs/tags 可追溯。
- CKRS tracked ZIP 解壓 tree `da49…` ≠ source tree `0b37…`；install probe 是安裝 repo dist，不是 ZIP。

**P1-4：其他 ownership overlap 未裁決。**
- `cee_v1` **917 LOC（992 total lines）** 留 AES；`jit_v1`/`prefab_v1` 1,315 LOC shared harness 無單一 owner；`full_scope.validate_sbb_decision`、bridge modules 等重疊需正式 boundary 決策。

**P1-5：S0 release 文件仍誤導。**
- `RELEASE-v1.0.0.md`、`CLOSEOUT.md`、`HANDOFF.md` 未被 S1 更新，仍以 S0 自寫 `_v1` 模型敘述；舊 S0 `aes-fullstack-v100` cache 也在 host 並存。

---

## 4. 歷史意圖與 7 維度整合

| 維度 | 歷史／Owner 意圖 | 本次鑑定 |
|---|---|---|
| 用戶現況 | 單一非工程 Owner、私人／社群使用；不想要每輪重複技術操作，痛點是治理增重但能力未升 | v1 S0 重現「AES 綠燈但 child 未真升」；S1 有真改善但安裝使用仍需 workspace 周邊與手動治理 |
| 原始意圖 | 自然語言→自主研究/設計/施工/驗證/交付；AES 全棧明列 AES、CKRS、Compiler、FDE 四元件 | 全棧不是只有 AES 控制面；各 child 應有 canonical capability 與可追溯交付 |
| 設計／升級原意 | CKRS 六能力與 AIKD/Evidence/RRR/RCA；Compiler 承 OIRP/CEE/SBB/AMBP；FDE 承 SBB/RCA/Assure/Deliver | S1 把 6 HIGH capability 位置改回 child 是必要修正；CEE/JIT/prefab 及整合仍待裁決 |
| 需求／痛點 | 避免重造輪、Selected≠Installed、完整 scope 不縮、真實安裝/回讀 | child 版本只 tag 但不被 child CLI 消費／plugin ZIP 不帶 runtime，仍離 Selected→Installed→Consumed 一哩 |
| 技術選型 | Native-first、reuse-first、無第四 runtime、single Main/Plan/terminal、薄控制面 | S1 thin facade＋fail-closed resolver 方向正確；但目前「fail-closed 安裝環境」過度依賴 workspace，不是自我封裝 |
| 目標 | 一次授權完整全量升級與真交付，不可把 partial/文件/綠燈冒充完成 | S0 以 AES full-scope PASS 替代 child 實質；S1 有真 commits/receipts 但未完整 integration/remote/governance closure |
| 要求 | Owner 要求聯合升級與能力，未要求 child 同叫 1.0.0；歷史 AMBP r6 REQ-018 明許 candidate branch/version | 不以同號判成敗；驗收應看 child commit/runtime/consumer/tests/package/mount/remote readback |

### 4.1 歷史原意 vs 實際版本

- Owner explicit 直接要求全棧四元件與聯合升級；「獨立版號」主要是 AI 提案，不應升格為 Owner 硬性 SemVer 規定。
- S0 的缺陷不是「child 不叫 1.0.0」，而是「child 沒有 canonical v1 runtime、commit/tag/receipt、真實 consumer」。
- S1 的修正證明原方向可行，但也驗證根因不是單一檔案漏寫，而是 **施工落點＋驗證代理＋發布閘門** 的系統性問題。

---

## 5. RCA 根因

### 5.1 現象

1. 歷史 v0.6/v0.7 曾真 child 升級；但 v0.8–v0.11 child 停滯，AES 主體持續升版。
2. v1 S0：AES 一次加入 17 個 `*_v1.py`＋`v1_audit.py`；6 個 child domain 2,488 LOC 全在 AES；child repo 仍 v0.6/0.4/0.2＋dirty metadata。
3. AES self-scope 測試 332 passed、full-scope 51/51（session-reported）；`aes doctor`/`binding_v1` PASS，仍沒有真實 child v1 release。
4. 事後 S1 修正後 child 有 code/tag/receipt，但同一版本字串/cache/包裝與 child CLI 消費仍未閉環。

### 5.2 直接原因

1. **AMBP 可執行 scope 過寬**：宣告式 owner 與實際 write_scope 不一致；E01–E12 可寫三個 repo，CORE 只給 `src/aes`，`v1/tests` 無 scope；規範本身允許「全部做在 AES」。
2. **實作落點集中**：`c7fdb15` 將 17 個 v1 modules 放 AES；6 HIGH module 0 child import；child versions 只是 dirty manifest/allowlist/+6 行投影。
3. **驗收代理錯誤**：AES-only tests、version labels、archive version fields、legacy hardcoded cache paths 代替 child commit/runtime/test/release/install 驗收；`single-owner` audit 不查 capability placement。
4. **發布血緣 collapse**：AES build/release scripts 重封 child ZIP；沒有 child-owned release gate；S0 lock 甚至指不存在 tag/舊 commit。S1 雖加 receipts，但 child remote refs 未更新、tracked ZIP 與 repo tree 仍不一致。

### 5.3 促成因素

- 12/20 上游凍結＋複製到 AES series 降低跨 repo 成本；集中施工位置逐步滑移為集中實作／發布。
- 後期藍圖把 CKRS 降為 reuse/true-defect-only、Compiler/FDE 降為 candidate/reference/separate CR，形成「先做 AES 快路徑」。
- 單人／時間壓力＋多 repo 治理成本；單一 repo 可快速綠燈。
- 既有 child runtime 已存在，新增 v1 modules 與舊 runtime 並存，容易產生兩套模型而未被測試抓到。
- S1 補救以「ownership relocation」為第一優先，未同步調整 canonical AMBP、packaging、mount resolver 與 child CLI，因此只關掉最外層 location 症狀。

### 5.4 根因（分層）

**R1（Governance / ownership）：** AMBP 宣告式 child ownership 沒有被可執行 write scope、task ownership、CR closure 與 audit 機械化；集中化授權被滑移為 AES 可合法吸收所有 child capability。

**R2（Verification / release）：** 驗收與 release 以 AES 自綠燈、版本字串與淺層 binding 代理 child 的 canonical code、consumer、tests、receipt、packaging、remote refs；沒有 capability placement gate。

**R3（Integration closure）：** S1 的補救過度聚焦「把 code 搬回 child」，未完成 installed-only 執行、child CLI 消費、PA runtime packaging、cache 選擇、canonical 條文與 remote publication，導致根因仍部分存在。

### 5.5 五問

1. 為何 332 tests 綠而 child 未完成？→ 測試只驗 AES 模組與 version labels，不驗 child runtime/consumer。
2. 為何 child 只有 WIP？→ AMBP write_scope 合法化 AES 吸收，最短路徑是寫 AES 本體。
3. 為何最短路徑可過 gate？→ binding/doctor/audit 只看版本欄位、舊 runtime file exists、owner_count，不看 capability 落點。
4. 為何 S1 搬回 child 仍不完全？→ 把「檔案位置」當唯一缺陷，未修 packaging/mount、CLI 消費、治理文件與 remote refs。
5. 為何歷史上又有 v0.6/v0.7 真升級？→ 當時 child owner 有真實 commit/release train；差異在執行治理而非 Owner 禁止 child 升級。

### 5.6 嚴重度

- **S0 原交付：P0（scope / release-integrity / ownership）**。
- **S1 現況：P0 降為「P0 installed-packaging/cache-resolution＋P1 治理/整合殘留」**。不能宣稱完整 closure；也不能抹除 v0.6/v0.7/v1 S1 的真實 child runtime／commit 成果。

---

## 6. 解決方案（P0/P1/P2）

| 優先 | 修補 | 最小驗收 |
|---|---|---|
| P0 | **PA runtime 可安裝化**：將 `src/pa_ases` 封裝進可安裝 wheel／plugin runtime payload，或提供明確官方 runtime distribution；不可只靠 workspace sibling `AES-PA-ASES/src` | clean temp HOME＋installed plugin-only＋non-workspace cwd，`aes.oirp_v1`/`fde_v1`/`trust_anchors` 載入 child 並執行 |
| P0 | **修正 child_runtime 解析與歧義**：禁止 lexicographic stale cache 優先；以版本/commit/tree pin or explicit configured marketplace 解析，cache 不可回退舊 0.6；多 owner/多 tree 即 fail-closed | host 同時保留舊 cache 時仍只選 current tag tree；negative tests：old 0.6、missing PA、corrupt tree 全部 fail |
| P0 | **child CLI 實際消費 v1 canonical modules**：PA chain/CLI 與 CKRS builtin 改接 `*_v1`／`knowledge_v1`；刪除或標 deprecated 舊重複模型並回歸 | child CLI 產生/使用 v1 receipt；import graph 顯示 production consumer，不只 test/facade |
| P0 | **更新 canonical AMBP/CR/mirror**：additive CR 收斂 E01–E12 scope、`v1/tests` scope、CR closure 指向 child modules/tests/receipts、r14 mirror 同步、single-owner audit 加 capability placement | fresh FSAR 0 blocking；AMBP no longer permits silent AES absorption |
| P0 | **補齊 child remote release bloodline**：將 child tags/commits push 到可追溯 remote refs；Release receipt 綁 commit/tree；ZIP 解壓 tree 與 source tree policy 明示一致 | `git ls-remote` child refs resolve；receipt→commit→tree→ZIP→cache 全鏈可驗 |
| P1 | **binding_v1/doctor 更新**：刪 legacy hardcoded cache；實際查安裝 marketplace/cache；驗 v1 runtime module hashes/child release receipts/plugin runtime packaging | wrong v1 module/missing PA runtime/stale cache 必須 FAIL；真實 mount 才 PASS |
| P1 | **CEE/JIT/prefab ownership 裁決**：確認 CEE 是否仍按歷史 Compiler 升級原意；JIT/prefab shared harness 需正式 owner/consumer 條文 | CR/ADR 裁決＋import graph/consumer readback；不得以 shared 名稱默認 AES owns all |
| P1 | **S1 文件與測試更新**：更新 RELEASE-v1.0.0/CLOSEOUT/HANDOFF、legacy isolation test，新增 installed-only E2E 與 cache negative | README/release/evidence 一致；installed-only tests 進 required suite |
| P2 | **持續版本 substance dashboard**：每 tag 計算 runtime LOC/module diff、production importers、tests/receipt、ZIP/cache/remote provenance；raw diff size 得分不得單獨作 KPI | 下一個 release gate fail-closed 檢查 child substantive evidence |

---

## 7. 反證與限制

- **反證一：** 不是全程只升 AES；v0.5.0、v0.6.0、FDE 0.1.1、Compiler/FDE 0.4.0/0.2.0 都有真 runtime code、tests/receipts。
- **反證二：** S1 的 child commits/tags/receipts/2,544 LOC relocation 真實存在，不能說 child 從未有大量實質內容。
- **反證三：** Owner 沒有明令 child 同叫 1.0.0；獨立 SemVer 多 AI 提案；歷史 AMBP r6 REQ-018 許 candidate branch/version。缺陷是「無真實 child runtime/consumer/release」，不是號碼不同。
- **限制：**
  - child repos 無 remote；未證明遠端 child refs/Release 完整血緣。
  - 未重跑全量 AES/CKRS/PA suite；引用 committed/session receipts，另 lane-copy 實跑 AES ownership 3、PA 6、CKRS 2 及 PA targeted 69；PA full rerun 12 failed 均為 sandbox Windows ACL/外部 ACTIVE-TARGET 環境因素，不等於產品測試邏輯失敗。
  - PA receipt 的 `raw_sha256`／`raw_bytes` 是對 Windows CRLF 工作檔計算；committed git blob 為 LF（例：claimed 89656817…/935 bytes，LF blob d5b72ea0…/923 bytes）。runtime/ZIP/manifest hash 實際一致，屬 EOL provenance caveat，不是 falsification。
  - `current-plugin-mount.json` 擷取於 `02:19:50Z`，晚於 session cutoff `02:18Z`；它是 Main 本次 RCA 以官方 CLI 安裝後的 filesystem snapshot，不是 `codex plugin list` live loader proof，也不是 S1 release session 既成成果。
  - `TEST_ENV_ONLY`；`host_authenticity_verified=false`；不代表 J5／外部 qualification。
  - S1 release 於 snapshot 後快速變動；所有 commit/hash 固定於 `evidence/snapshot-baseline.json`，後續變更需 fresh readback。

**Fresh adversarial review：** T07 裁決 `ACCEPT`、0 blocking、6 nonblocking；已補入 `cee_v1` LOC 口徑、`assure.py` production re-export、post-cutoff cache snapshot 邊界、CKRS `__version__` 仍 0.6.0、PA receipt CRLF/LF caveat 與 LOC/total-lines 定義。詳見 `lanes/reviewer/review.md`／`review.json`。

---

## 8. 證據索引

| 主題 | 路徑／hash |
|---|---|
| baseline | `evidence/snapshot-baseline.json`；post-cutoff host-cache snapshot `evidence/current-plugin-mount.json` |
| 交叉裁決 | `evidence/crosswalk.json` |
| CKRS 版本 | `lanes/ckrs-versions/matrix.json`（SHA a7b2e13c…）、`report.md`（6bd928f7…）、`evidence/raw/` |
| Compiler/FDE 版本 | `lanes/compiler-fde-versions/matrix.json`、`report.md`、`evidence/`（版本 diffs、97 artifacts、targeted/test raw） |
| AES ownership S0→S1 | `lanes/aes-ownership/matrix.json`、`report.md`、`evidence/{module_table_s0_s1.txt,child_v1_metrics.json,category_summary.json,probe_results.json,alignment_audit.json}` |
| Sessions／歷史意圖 | `lanes/sessions-intent/{report.md,new-sessions.jsonl,feature-crosswalk.json,timeline-addendum.md,evidence/}` |
| 前輪 RCA | `research/aes-ckrs-loop-rca-2026-12-24/` |

### 8.1 主要 commit / tag

- AES S0 `328e0e740a8ac20703828b97663ed23c6776b180`
- AES S1 `a02ddca31b84f4d6451a0c0fa1b5911e434773bc`（tag `v1.0.0`）、main `6d38d9628b62ee467151f026543fb2bc81f6372f`
- CKRS `7104d26814309ac4635366db44775df5d9710447`（tag `v0.7.0`）
- PA `633358414f4d98318646799dda250a323e9d4008`（tags Compiler `0.5.0` / FDE `0.4.0`）

**Final answer:** 歷史不是全部只有版號；v0.6/v0.7 確實做過 child 實質升級。但 v1.0 S0 的 6 個 HIGH domain `2,488 LOC` 全在 AES、child 無有效 runtime，這是「窄化為 AES 主體」的強證據；S1 已把 `2,544 LOC` 近乎原樣搬回 child 並加 tags/receipts，屬於真實 ownership 修正，但仍未成為 installed／consumed／governed 的完整閉環。
