# AES、AES-CKRS LOOP RCA 研究報告

**主題：AES 全棧內鏈「CKRS、Blueprint Compiler、FDE Stack」升級是否被窄化為只升級 AES 主體**

| 項目 | 內容 |
|---|---|
| 日期 | 2026-12-24（Asia/Taipei） |
| 研究快照 | `2026-12-24T01:15Z` 前後（T01 baseline；AES v1.0.0 branch `328e0e7`；child worktrees 為後續並行修補前狀態） |
| Session 語料截止 | `2026-12-24T01:33:00Z` |
| 掛載工具 | AES `1.0.0`、CKRS `0.7.0`、Compiler `0.5.0`、FDE `0.4.0`（`aes-fullstack-v100`） |
| Claim ceiling | `TEST_ENV_ONLY`；`host_authenticity_verified=false` |
| 研究裁決 | **QUALIFIED_YES／分層高信心成立** |

> **一句話裁決：** 「內鏈從未升級」不成立；但 **v1.0.0/r14 這輪交付確實把 CKRS、Blueprint Compiler、FDE 的核心升級需求大量吸收到 AES 主體，三個內鏈套件只有未提交的版本重標、極窄 WIP 或重封 ZIP，沒有形成可追溯的獨立 child 升級／發布**。Owner 並沒有明令禁止 child 升級；根因是「集中施工位置」被語意漂移成「集中實作與發布所有權」，再加上驗收以 AES 自成一體的綠燈與版本字串代理 child 真相。

### 0.1 快照界線（避免把並行補救誤讀成原始交付）

| 讀回 | UTC 時間 | 對象／解讀 |
|---|---:|---|
| T01 mount baseline | 約 `01:17:10Z` | 原始 v1.0.0 打包／交付快照；AES branch head `328e0e7`，child archive 與已追蹤 diff 的基線。 |
| T04 CKRS matrix | `01:28:16Z` | 聚合於另一 active session 已開始補救之後；raw status 已含 `knowledge_v1.py`，但該矩陣的 `untracked` 欄位未列，屬快照混合。 |
| T05 PA matrix | 約 `01:29:48Z` | baseline 欄位記的是補救前狀態；稍後 final status 已見 `build-plugins.py` 與新 `*_v1.py` 等未提交補救檔。 |
| T03 session corpus cutoff | `01:33:00Z` | session 分析截止；`01a2a379` 的補救仍在途、尚無 child commit/tag/release。 |
| final boundary capture | `01:42:55Z` | 只用來記錄並行漂移，不回寫成原始 v1.0.0 已完成。 |

因此，本報告凡稱「CKRS 原追蹤 diff 僅兩檔三行」「Compiler 僅 +6 行」「FDE 僅重標」時，均指 **原始 v1.0.0 packaged artifact／已追蹤基線**；`01:26Z` 後並行 session 已往 child worktree 複製／新增未提交檔案，但到 T03 cutoff 仍無 child commit、tag、release，故主裁決不變。完整邊界見 `evidence/snapshot-boundary.json`。

---

## 1. Executive Verdict

### 1.1 分層結論

| 層次 | 裁決 | 理由 |
|---|---|---|
| 全歷史「AES 專案從未升級內鏈」 | **CONTRADICTED** | v0.5 有 child candidate commits；v0.6 與 v0.7 有真實 nested child commits、tags、push、GitHub Releases、runtime tests、官方 plugin install 讀回。 |
| v0.8–v0.11「AES 連續升版、child 停在舊版」 | **VERIFIED** | AES 0.8/0.9/0.10/0.11 只 bump AES；child 固定 CKRS 0.6.0 / Compiler 0.4.0 / FDE 0.2.0。 |
| v1.0.0/r14「內鏈升級被窄化到 AES 主體」 | **SUPPORTED（高信心）** | 原始交付基線中，AES v1 以 `17` 個 `*_v1.py` 加 `v1_audit.py` 在自身 repo 實作 OIRP、Compiler、Knowledge、SBB、FDE、Delivery；child 只有未提交 WIP／重標；無 child commit/tag/release；binding PASS 不能證明 child 發布或 live mount。 |
| Owner 是否明令 child 都必須叫 `1.0.0` | **NOT_ESTABLISHED** | 獨立版本線主要是 AI 提案；AMBP r14 要的是分軸版本矩陣與實體一致，不是同號。真正缺陷是 child 實體內容、commit、tests、release、mount 的缺口。 |
| v1.0.0 宣稱「內鏈已獨立實質升級完成」 | **CONTRADICTED** | 原始 packaged baseline：CKRS 追蹤 diff 僅兩檔三行 WIP；Compiler 僅 +6 行 SBB 文字投影；FDE 僅版本重標；ZIP／cache 與 repo commit/release 血緣不一致。後續並行補救未提交，仍不改變原交付判定。 |
| 根因是 Owner 明文取消內鏈升級 | **NOT_ESTABLISHED** | 12/20 集中化到 AES 系列副本，但仍要求保留原始意圖且允許 candidate branch/version；v0.6/v0.7 反證 child 升級未被禁止。 |

### 1.2 內鏈逐項判決

| 元件 | 期望版本 | 實際 strongest facts | 判定 |
|---|---|---|---|
| CKRS | `0.7.0` | `AES-CKRS` HEAD 仍是 `1323841`/tag `v0.6.0`；0 commits after v0.6.0；無 `v0.7.0` tag；原追蹤 diff 為 `plugin.json` 版本 + handoff allowlist（2 檔 3+/3-）；runtime `__version__` 仍 `0.6.0`；ZIP 由 AES `build_release_v1.py` 重封；extracted ZIP 3 個 direct tests 失敗 | **本地 bytes／tree 25df 對齊可證；獨立實質升級、release、tests CONTRADICTED** |
| Blueprint Compiler | `0.5.0` | PA HEAD/tags 仍 `0.4.0`/`0.2.0`；只有 dirty `compiler.py:118-123` +6 行把 `SBB_DECISION:*` 文字投影到 PACK04；無 digest/state/consumer/TRC 驗證、無新增測試；0.5 ZIP 僅重標與 CRLF 重封，targeted PA test `42 passed, 1 failed` | **極窄未提交 WIP；非完整 0.5.0 升級** |
| FDE Stack | `0.4.0` | 原始封裝／已追蹤基線中，PA repo FDE worktree delta 僅 `plugin.json 0.2.0→0.4.0` + ZIP 重封；新 cache 10 檔 skills/references 與舊 0.2.0 byte-identical；無 source/skill/reference/test 差異；無 runtime 隨包 | **純版本重標；0.4.0 功能升級 CONTRADICTED** |
| AES 主體 | `1.0.0` | 新增 `oirp_v1.py`、`compiler_v1.py`、`knowledge_v1.py`、`sbb_v1.py`、`fde_v1.py`、`delivery_v1.py` 等在內的 `17` 個 `*_v1.py` 加 `v1_audit.py`；只 import `aes.*`，不 import `pa_ases`/`ckrs_runtime`；session-reported AES-only tests `332 passed, 2 skipped` | **能力落地集中 AES；吸收內鏈責任，支持窄化** |

---

## 2. 用戶現況、原始意圖與升級原意整合

| 維度 | 重建結果 | 關鍵證據 |
|---|---|---|
| 用戶現況 | 單一非工程背景 Owner、個人／授權私人社群使用；要 Native-first、自動收斂、完整交付，不接受只增治理守衛而能力未升；外部評測／J5／作品授權為非阻斷可選 | `history: S03:856,862,3005,4274`；`S16:2630` |
| 原始意圖 | 要以自然語言驅動有界自主工程閉環；「AES 全棧」直接指名 AES、AES-CKRS、Blueprint Compiler、FDE Stack 四元件；並要求 PA-ASES 與 CKRS 聯合升級 | `history: S03:21,4274`；`S04:17`；`S09:729` |
| 設計／升級原意 | OIRP、AIKD、SBB、CEE、RCA Specialist 不是零散工具，而是跨核心／跨 Plugin 的接縫：Compiler 前置 SBB/OIRP/CEE、接收 RCA-to-AMBP；FDE 承載 SBB 生命週期、RCA、Assure、Deliver；CKRS 承載知識／研究／證據與 read-only handoff | `history: S06:10`；`S07:17-19,451,1238,1797`；`S09:2293,2944`；`S11:344,425` |
| 需求／痛點 | ① 避免重造輪子、技術過時；② Selected≠Installed、只加守衛未增能力；③ 版本／pin／mount 與實物不一；④ scope 被切片／摘要冒充完整；⑤ 不想被外部評測、J5 等非必要 HOLD 阻斷 | `history: S03:856,862,4274`；`S16:2630,2631`；`S12:97` |
| 技術選型 | Native Goal/Plan/Subagents/worktrees、OpenSpec、pytest、CKRS/PA 現有 runtime 優先；不新增第四 Plugin／runtime／scheduler；以薄控制面串接 | `history: S04:2372-2378`；`S16:188,194-201`；`S14:18,162` |
| 目標 | 「完整、可用、可自主收斂的新版 AES 全棧」，而非文件完成；child 應在各自產品邊界承接能力升級 | `history: S03:3005`；`S04:17,941,1651-1658`；`S12:190-231` |
| 要求 | 單一 Owner/Main writer、版本矩陣、真實 raw/exact-set、child 獨立版本與可驗收、保留歷史 bytes、不得以 metadata cache 冒充 runtime、fail-closed binding | `AES/AMBP/blueprint/02-domain-requirements.md:110`（REQ-AES-107）；`:121`（REQ-AES-118）；REQ-AES-126／129；`history: S04:1651-1658` |

### 2.1 意圖不是單線，而是三階段收窄

1. **12/17–12/19：共同升級期。** Owner 明確問聯合升級 PA-ASES 與 CKRS，並把 SBB 前置接 Compiler、CEE 作為 Compiler 升級、RCA-to-AMBP、fde-rca 等列為跨 Package 接縫。
2. **12/20：施工位置集中化。** Owner 將上游凍結、複製為 `AES-CKRS`/`AES-PA-ASES`，要求所有施工集中 AES，同時保留原始意圖；歷史 AMBP r6 的 `REQ-AES-018`（`S16:2654/2662`，非現行 r14 同號條文）明文允許副本 candidate branch/version。這是集中化，不是明令取消 child 升級。
3. **12/22–12/24：語意滑移成實作／發布集中。** 後期文字把 CKRS 降為 reuse／true-defect-only、Compiler/FDE 降為 candidate/reference/separate CR；v1 施工直接把能力實作在 `AES/src/aes/*_v1.py`，child 只剩版本與窄修補 WIP。

---

## 3. Codex AES 全棧 AMBP Session 全量盤點

### 3.1 覆蓋

- 實際掃描：`783` 個 JSONL 檔 → `763` 條唯一邏輯 session；解析錯誤 0。
- 納入：`180` 條（`10` 條 user/main + `170` 條 subagents/支持 lane）。
- 排除：`583` 條，逐條理由記錄於 `lanes/codex-sessions/session-corpus.json/excluded_sessions`。
- 截止：`2026-12-24T01:33:00Z`；current RCA session 及 4 個 RCA lanes 列 `current_rca_boundary`，不計入。

### 3.2 納入的 10 個根 session

| 根 session | 標題／角色 | 納入數 | 執行事實摘要 |
|---|---|---:|---|
| `01a28c81` | AES_0.2 | 19 | AES 本體升至 0.2；child 停在 CKRS 0.5.0 / PA 0.3.4 / FDE 0.1.0 |
| `01a28f3c` | AES v0.5.0 | 37 | child candidate commits `667b672`/`10135b6` 推到 AES `aes-series/*`；無 child tag/Release |
| `01a29639` | AES × AES-CKRS × AES-PA-ASES 全域升級施工 | 10 | **真 child 升級**：CKRS 0.5.1、Compiler 0.3.5/FDE 0.1.1；commit/tag/push/4 Releases/tests |
| `01a2976a` | AES 0.7.0 | 16 | **最強反證**：CKRS 0.6.0、Compiler 0.4.0/FDE 0.2.0；commit/tag/push/4 Releases/官方 plugin add+list/tests |
| `01a298aa` | aes-0.9.0 | 3 | AES-only 0.8/0.9；child 0.6.0/0.4.0/0.2.0；官方只更新 `aes@0.9.0` |
| `01a29b21` | 升級 AES 全棧 v0.11.0 | 39 | AES-only 0.10/0.11；child 仍 0.6.0/0.4.0/0.2.0；遺留 PA `compiler.py` 6 行 dirty edit |
| `01a2a1a2` | AES v1.0.0 微重構升級研究 | 22 | 只產研究／PLAN；child 正式升級未證 |
| `01a2a2e1` | 整合升級 AES 全棧 AMBP | 11 | r13 AMBP 結構包；非 runtime／child release |
| `01a2a32c` | AES v1.0.0 全棧 AMBP r14 定案 | 7 | r14 130 REQ/208 DAG/228 AC、bundle `3bfb9bf0…`；只推 research branch |
| `01a2a379` | 執行 AES 全棧微重構升級 | 16 | AES branch 到 `328e0e7`；child 0.7/0.5/0.4 只 dirty；00:38 曾試改 1.0.0，00:40 還原；01:26 後開始 child 補做但截止無 commit |

完整 180 條 metadata、工具證據、patch target、locator 見 `lanes/codex-sessions/sessions.jsonl`；依時間重建見 `timeline.md`。

---

## 4. 內鏈逐項鑑定

### 4.1 CKRS：本地 0.7.0 bytes 對齊是真的；獨立升級是假的

**支持「有對齊」的事實：**
- `AES-CKRS/plugin-dist/ckrs`、`releases/ckrs-0.7.0-skills-plugin.zip`、新官方 cache `aes-fullstack-v100/ckrs/0.7.0` 三方皆 63 檔同樹；`ckrs.py version` 回 `0.7.0`、tree `25df2984…`。
- `aes doctor --ckrs-root` 對 dist 與新 cache 都回 `VERIFIED_READBACK`。

**反證「已獨立實質升級／發布」：**
- repo HEAD `1323841` 仍等於 tag `v0.6.0`；`v0.6.0..HEAD` 0 commits；無 `v0.7.0` tag；`main` dirty，無 staged。
- 原始追蹤 diff 只有 `plugin.json` 版本字串與 `ckrs_module.py:220-223` 允許版本由 0.5.2/0.6.0 擴為含 0.7.0；runtime `__version__` 仍 `0.6.0`；18 項 capabilities 除 version 外全同；69 commands／9 extensions 不變。
- ZIP 由 `AES/evidence/v1/process/scripts/build_release_v1.py:113-124` 從 live tree 重封到 CKRS `releases/`，再複製進 AES GPT 包；無 CKRS release receipt、package manifest、pytest receipt、install probe。
- extracted 0.7 ZIP 的 `test_c01.py:34,120`、`test_r2p8_strict_handoff.py:259` 仍斷言 `0.6.0`；3 個直接相關 node **3 failed**。
- `AES.lock.json` CKRS 區塊混用 `release_tag=v0.7.0`（不存在）、舊 `source_commit`、v0.6.0 manifest SHA；`tree_pin.PIN_REGISTRY` 未收錄 25df。

### 4.2 Blueprint Compiler：只有 +6 行未提交 SBB 文字投影

- `AES-PA-ASES` HEAD `cca5fbe`，兩個 tag 是 Compiler 0.4.0／FDE 0.2.0；無新 commit/tag/release。
- `src/pa_ases/compiler.py:118-123` 未提交 +6 行：在 PACK04 增加名為 `SBB_DECISION:*` 的 `name：rule` 文字列表；PACK03 原本已列 contracts。沒有 decision digest、state/consumer 驗證、TRC readback 或測試。
- worktree 0.5.0 ZIP 為 8 檔 skills/references；與舊 0.4.0 相比 skills/references byte-identical、只有 plugin.json 版本與換行不同；無 runtime。
- `scripts/build-plugins.py` 仍寫死 0.4.0/0.2.0 與 1980 timestamp，現行 ZIP 為外來工具重封且含 CRLF；直接相關 PA tests `42 passed, 1 failed`（`test_plugin_payload_is_lf_normalized`）。

### 4.3 FDE Stack：原始封裝基線為純版本重標

- `AES-PA-ASES` FDE 在 HEAD/tag 仍 0.2.0；worktree delta 只 `plugin.json 0.2.0→0.4.0` 與 ZIP 重封；source/skills/references/tests 相對 HEAD 零差異。
- 新 `aes-fullstack-v100` 0.4.0 cache 共 10 檔；與舊 0.2.0 相比只有 `plugin.json` 版本／換行不同，全部五 skills、四 references byte-identical；無 `src/scripts/runtime/tests`。
- 預設 Python 無 `pa_ases` 模組／console entrypoint；需要手動 `PYTHONPATH=AES-PA-ASES/src`；實際 package 版本仍 `0.1.0`／core `core/2026.12.07-r1`。
- AES `src/aes/fde_v1.py` 是 AES 自己新增的 RCA/nine-gate helper，不在 FDE plugin ZIP，也不 import PA runtime。

### 4.4 AES 主體吸收：窄化的實際形式

- `AES/README.md §2` 與 `AES/src/aes/` 顯示 v1.0.0 新增 17 個 `*_v1.py` 模組加 `v1_audit.py`，其中：
  - Compiler 領域：`oirp_v1.py`、`compiler_v1.py`
  - CKRS 領域：`knowledge_v1.py`
  - FDE 領域：`sbb_v1.py`、`fde_v1.py`、`delivery_v1.py`
- 這些模組只 import `aes.*`，未 import／執行 `pa_ases` 或 `ckrs_runtime`；session-reported 最終輸出 `332 passed, 2 skipped`（`01a2a379#o4151`）是 AES-only，T03/T07 未重跑該全套，不能當 child runtime／release 驗收。
- AMBP `E01–E12` write scope 跨 `src/aes; AES-PA-ASES; AES-CKRS; tests; plugin-dist; release` 過廣；內鏈只有 family 粗粒度 owner；`v1/tests` 未列入 task write_scope。

---

## 5. 版本／Live Binding 鑑別：為何綠燈不能證明內鏈已升級

1. `binding_v1.py:206,215,224` 硬編 legacy cache 路徑 `created-by-me-remote/.../0.5.0,0.4.0` 與 `ckrs-local/.../0.7.0`；這些路徑不存在；新官方 cache 在 `aes-fullstack-v100/...`，完全不在檢查面。
2. 單一變因實驗 `discriminating-binding-empty-home.json`：把 `HOME/USERPROFILE` 指到空臨時目錄，workspace repo 完全不變；`check_live_bindings` 仍回 `ok=true, errors=[]`，三個 cache_observation 的 `cache_version=""`。因此 PASS 不可能是 live host mount 證明。
3. T05 negative probe：把 matrix 副本中的 tree SHA、archive SHA、runtime hash、runtime path、source_version、cache_version 改壞，`verify_version_matrix` 仍 PASS；只有 version label mismatch 被拒。實物 dist plugin.json（LF）與 ZIP/cache plugin.json（CRLF）bytes 不同仍 PASS。
4. AES doctor 有兩層：`_check_live_ckrs` 確實執行 CKRS `version` 並比 version/tree；但 `tree` 是 CKRS 對「當前 mutable tree」自報重算；`v1_live_bindings` 只從 workspace sibling repos、ZIP、profile、lock 建矩陣，未讀實際安裝 cache。
5. `AES/evidence/v1/cr-closure/CR-CLOSURE.json` 仍把 `CR-V1-01/02` 標 `CLOSED_V1_LOCAL_TESTED`，closure evidence 正是上述 `binding_v1.py` 與 `test_req_107_*`。這證明「驗收代理錯位」直接促成錯誤結案。

---

## 6. 交叉證據與反證

### 6.1 最強支持窄化

- v1.0 將 OIRP/Compiler/Knowledge/SBB/FDE 自寫進 AES `src/aes/*_v1.py`，未消費 child runtime。
- child 0.7/0.5/0.4 只有 dirty WIP／重標／重封；無 child commit、tag、release receipt、同樹測試。
- v0.8–v0.11 已出現連續 AES-only 升版、child 版本停滯。
- AES `binding_v1`／doctor 的綠燈在 legacy cache 不存在、甚至空 HOME 仍 PASS。

### 6.2 最強反證／必要保留

- **v0.5**：CKRS `667b672`、PA `10135b6` candidate commits 真正存在並推到 `aes-series/*`。
- **v0.6**：CKRS `3203256`、PA `5b8d819`；commit/tags/push/Releases/tests/install probe 完整。
- **v0.7**：CKRS `1323841`、PA `cca5fbe`；OIRP/AIKD/SBB/RCA runtime 升級；AES 184、CKRS 122、PA 750 tests；官方 plugin add/list 四插件 installed/enabled。這是「內鏈真的能被升級」的決定性反例。
- **Owner 集中化**：12/20 要求工程施工集中在 AES series，不是禁止 child 升級。
- **同號 1.0.0 非硬規範**：AMBP r14 要分軸版本／一致綁定；不能以「沒同號」單獨判錯。
- **並行補救 01a2a379**：01:26Z 後開始把 ownership 結論付諸 child repo；截止 01:33Z 無 commit/push/tag/release，部分測試仍失敗；後續狀態 `UNVERIFIED`，不可回寫成原始 v1.0.0 已完成。

---

## 7. RCA 根因分析

### 7.1 現象

`AES v1.0.0` 本地交付的 session-reported 最終收據稱全棧微重構、332 tests green、full-scope 51/51 ACCEPT（`01a2a379#o4151/#o4190`，本研究未重跑）；但原始 packaged child artifact 並未同步完成：CKRS 追蹤 diff 僅 2 檔 3 行 WIP、Compiler 僅 +6 行文字投影、FDE 純重標；無 child commit/tag/release；binding 仍 PASS。並行補救在截止前仍未提交。

### 7.2 直接原因

1. 17 個 `*_v1.py` 加 `v1_audit.py` 在 AES 主體重寫內鏈能力，未委派 child runtime。
2. 原始交付中的 child 版本被用「改 plugin.json + 重封 ZIP + allowlist」方式對齊 AES profile，而不是 child owner 的版本化施工。
3. AES `build_release_v1.py` 直接從 dirty child tree 重封 CKRS ZIP，抹去「child 是否走過自己的 release gate」的可辨識性。
4. 驗收只看 AES self-contained tests、版本字串、plugin archive version 欄位與存在某個 source file；不驗 child commit/tag/release、dist vs ZIP bytes、同樹 tests、host-importable runtime。
5. `binding_v1` 以 hardcoded legacy cache 與自算 digest 當 live 檢查；cache 缺失被當作「無 manifest 所以不報錯」，於是 fail-open。

### 7.3 促成因素

- 12/20 集中化到 AES repo 降低協調成本，也讓「集中施工位置」變成「集中實作所有權」的捷徑。
- 後期文件把 CKRS 改 reuse/conditional defect、Compiler/FDE 改 candidate/reference/separate CR，與早期聯合升級意圖有張力。
- AES 主體 mini-framework 在同一 repo 可快速綠燈；child 獨立升級需跨 repo commit/test/release，成本較高。
- LOOP 要求完整交付，但「完整」的驗收單位偷偷換成 AES repo 的 AMBP/模組，而非四元件 release train。

### 7.4 根因

**R1（責任／範圍語意漂移，屬高信心因果推論而非直接讀心）：** 把「以 AES 作統一規劃與交付入口」逐步滑移成「能力實作與版本責任可以由 AES 主體吸收」，使 CKRS/Compiler/FDE 從共同升級對象降為版本標籤／供應項。

**R2（驗證代理與發布閘門錯位）：** 以 AES 自寫測試、版本字串、archive 版本欄目及舊 cache 結構檢查代理 child 的 commit/tag/release/test/mount/runtime 真相；未設 child-owner 上台階與 fail-closed provenance gate。

### 7.5 五問

1. **為何 332 tests 綠燈但 child 未完成？** 因測試只驗 AES 自寫 `_v1` 模組與版本標籤，不驗 child runtime/release。
2. **為何 child 只有 WIP？** 因 v1 功能直接寫在 AES 主體，child 只補版本字串與最小 allowlist／投影以讓 AES gate 過關。
3. **為何只有這些改動就能過關？** 因 binding_v1 不驗 child commit/release、不驗 dist-ZIP bytes、不讀實際 cache，且 cache 不存在仍 PASS。
4. **為何驗收設計成這樣？** 因集中化後，交付單位被定義成 AES repo 的 AMBP/模組；child release 沒有成為必要 artifact。
5. **為何會把集中化滑成 AES 吸收？** 因「全棧」原始意圖沒有被機制成 child ownership 上台階；後期 conditional/reuse 語句提供合理化語言。

### 7.6 嚴重度

**P0（scope／release-integrity）。** 這是 v1.0.0「全棧內鏈已升級」宣稱與版本血緣的阻斷缺陷；目前未證 runtime crash 或 child 既有 v0.6/v0.7 能力消失，不誇張為產品整體不可用。

---

## 8. 最小修補路線（本研究未執行施工）

| 優先 | 修補 | 驗收必須證明 |
|---|---|---|
| P0 | 凍結 v1.0.0 的「內鏈已獨立升級」宣稱，標 `PARTIAL/HOLD`，保存本 RCA snapshot；待 child release train 完成再重判 | release notes / AMBP claim 不再把 0.7/0.5/0.4 當已完成獨立升級 |
| P0 | 選定所有權方案並走 CR：A）把 `*_v1` 能力移回 CKRS/PA child，AES 只留 facade；或 B）正式修 AMBP 宣告 AES monolith 擁有，但撤銷 child version 宣稱。不可靜默混用 | CR 明確 owner、import graph、package contents、版本政策 |
| P0 | 三個 child 各自完成 clean branch → 實作 → tests → commit → tag → package → release receipt → install/LKG/readback | `git rev-parse` commit/tag；ZIP／dist／cache 同樹；同樹 direct/full tests；receipt 綁同 digest |
| P0 | CKRS 0.7：更新 runtime `__version__`、白名單、docs、VERSION、tests；用 CKRS 自身 packager；修 stale tests；ZIP 政策明確 | 不再有 0.6.0 assertion；package manifest/release receipt；`tree-pin-verify registry_known=true` |
| P0 | Compiler/FDE：若功能已移回 child，實作 owner modules 並測試；若不做，移除 0.5/0.4 版本宣稱；修 `build-plugins.py` 版本與 LF reproducible policy | 實際 source/test diff；ZIP 可重現；`test_plugin_payload_is_lf_normalized` pass；可 import runtime 或明示 skills-only |
| P0 | 修 `binding_v1`：移除 hardcoded cache；用官方安裝路徑或實查 marketplace；cache 缺失 fail-closed；驗 profile tree pin、dist vs archive bytes、manifest、commit/tag/release receipt；補空 HOME／錯 tree／錯 manifest 負測 | empty HOME／absent cache → FAIL；wrong tree / wrong manifest / dist≠ZIP → FAIL；real mount → readback PASS |
| P0 | 對齊 `AES.lock.json` CKRS/PA 區塊：actual release commit/tree/tag/manifest、plugin ZIP SHA、mounted tree；若 baseline 欄位保留，分開命名 | 每個 pin resolve 到真實 commit/tag；manifest hash 實算相符 |
| P1 | 收斂 AMBP write scope／task owner：把 child solver、test、plugin-dist scope 分權；`v1/tests` 納入 task scope | DAG write_scope 排他；負測拒跨 owner 直接寫 AES 冒充 child |
| P1 | 重建 fresh review、full-scope ledger、manifest、secret scan、remote readback；歷史 tags／ZIP／evidence 不改 | 0 blocking；remote branch readback 同 commit；舊歷史仍可解析 |

---

## 9. 方法與限制

- **方法：** AES Goal/Plan/Tasks、單一 Main writer、4 條並行子代理 lane；CKRS technical investigation（事實／假設分離、locator、反證）；FDE assurance（原生命令、negative-first、fresh readback）；JIT 動態缺口 G1–G5。
- **歷史：** 19/19 檔、2,617,438 bytes、40,847 行、262 claims；Owner explicit 41、agent proposal 115、derived 106；quote 與 report locator 重驗無誤。
- **Session：** 783 JSONL、763 唯一 thread、180 納入、583 排除；截止 `01:33Z`，不把後續並行修補計入原始交付。
- **Repo：** T01 snapshot 讀回 AES `328e0e7`；CKRS `1323841`（v0.6.0）；PA `cca5fbe`（0.4.0/0.2.0）；新掛載 `aes-fullstack-v100` 以官方 `codex plugin marketplace add` / `plugin add` 建立，cache 讀回 1.0.0/0.7.0/0.5.0/0.4.0。
- **限制：**
  - CKRS/PA child repo 無 configured remote，未做其遠端 tag/Release API 查詢；只能判本地 repo/artifact/cache，不可宣稱遠端絕對不存在其他發布。
  - T03 截止後 `01a2a379` 仍活躍，後續 child 補做 `UNVERIFIED`；`evidence/snapshot-boundary.json` 保存後續 drift，不作為原始 v1.0.0 已完成證據。`332 passed, 2 skipped` 與 `51/51` 是 session-reported 收據（`01a2a379#o4151/#o4190`），T03/T07 未重跑。
  - 未跑全量 child tests；CKRS 只跑 extracted ZIP 3 個 direct nodes（3 failed）；PA 跑 43 個 direct tests（42 pass, 1 fail）與 AES 6 個 v1 tests（6 pass）；此敏感度足以證版本／封裝一致性缺陷，不外推所有 runtime。
  - 所有本地收據 `TEST_ENV_ONLY`；`host_authenticity_verified=false`。

### 9.1 Fresh adversarial review

T07 reviewer 裁決 **ACCEPT**、0 blocking、7 項非阻斷修正；本稿已納入快照界線、`17 *_v1.py + v1_audit.py` 計數、歷史 AMBP r6 `REQ-AES-018` 標示、Owner claim ID、session-reported 332/51 標示與證據路徑修正。完整 review 見 `lanes/reviewer/review.md`／`review.json`。

---

## 10. 證據索引

| 主題 | 路徑 |
|---|---|
| GOAL／PLAN／TASKS／DAG | `GOAL.md`、`PLAN.md`、`TASKS.md`、`DAG.tsv` |
| 動態掛載與基線 | `evidence/mount-and-baseline.json`、`evidence/discriminating-binding-empty-home.json` |
| Main 交叉裁決 | `evidence/crosswalk.json`、`evidence/snapshot-boundary.json` |
| 歷史原意全量分析 | `lanes/history-intent/source-index.json`、`claims.jsonl`、`report.md` |
| 全部 AMBP session | `lanes/codex-sessions/session-corpus.json`、`sessions.jsonl`、`timeline.md`、`report.md` |
| CKRS 內鏈 | `lanes/ckrs-chain/matrix.json`、`report.md`、`evidence/` |
| Compiler／FDE 內鏈 | `lanes/compiler-fde-chain/matrix.json`、`report.md`、`evidence/` |
| 重現腳本 | `scripts/` |

### 10.1 重驗命令（Main 交付前執行）

```powershell
$env:PYTHONDONTWRITEBYTECODE="1"; $env:PYTHONUTF8="1"
Set-Location C:\Projects\Agent_Workspace\AES_Workspace
python -B research\aes-ckrs-loop-rca-2026-12-24\scripts\validate_json_outputs.py --root research\aes-ckrs-loop-rca-2026-12-24 --out research\aes-ckrs-loop-rca-2026-12-24\evidence\json-validation.json
python -B research\aes-ckrs-loop-rca-2026-12-24\scripts\secret_scan.py --root research\aes-ckrs-loop-rca-2026-12-24 --out research\aes-ckrs-loop-rca-2026-12-24\evidence\secret-scan.json
```

**最終判決：** 對「AES 全棧內鏈升級是否被窄化為只升級 AES 主體？」的回答是——**全期並非如此，v0.6/v0.7 有真實 child 升級；但 v1.0.0/r14 交付的實態正是如此：能力被寫進 AES 主體，CKRS／Compiler／FDE 只留下未提交版本重標、窄 WIP 與重封 artifact，且現有 binding／綠燈未能揭露這個缺口。**
