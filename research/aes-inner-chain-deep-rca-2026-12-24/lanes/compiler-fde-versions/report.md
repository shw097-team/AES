# T03｜Blueprint Compiler 與 FDE Stack 版本實質內容深度 RCА（第二輪）

- Lane：`compiler-fde-versions`（T03）
- 日期：2026-12-24
- 寫域：僅 `research/aes-inner-chain-deep-rca-2026-12-24/lanes/compiler-fde-versions/`；未修改任何 repo/tag/cache。
- 證據等級：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；本報告為 T03 lane 局部讀回，最終裁決交 Main。
- Snapshot：`AES-PA-ASES` main `HEAD=633358414f4d98318646799dda250a323e9d4008`（tree `625c1f6a5092f4e1eaa655deddb0d3e18fbf2a62`），tags `pa-ases-blueprint-compiler-v0.5.0`/`pa-ases-fde-stack-v0.4.0` 同指此 commit；工作樹 clean。此為 ownership 修補後的 **S1**，前輪 T05 snapshot（HEAD `cca5fbe` + uncommitted WIP）是 **S0**。

## 0. 結論摘要

| 版本（Compiler／FDE） | Commit/tag | 實質判定（逐套件） |
|---|---|---|
| 0.3.4／0.1.0 | `8a9493e`（baseline tag `aes/baseline`/`baseline-aes-pa-ases-8a9493e`/`release/2026-12-12`；無專屬 plugin tag） | **BASELINE**。舊 0.3.4/0.1.0 ZIP 由 `e03fc83` 補存於 `archive/plugin-zips-v0.1.0-v0.3.4/`（`0d360c82…`／`7f6500d6…`）。 |
| 0.3.5／0.1.1 | tag 5b8d819（tree 198f13e4；版本 bump commit `e03fc83`、證據 commit `5b8d819`） | **FDE：實質 runtime 升級**（+436/-18 LOC，new `gate.py` 207 行；strict AES verify-grant gate + execution/assure/deliver/cli/recovery；測試 +35）。**Compiler：skills 文字新增 only**（owner-intent-reconstruct、comparative-evaluation 各 22/21 行 ×core+dist），無 Compiler runtime 變更，屬版本重標/重封。 |
| 0.4.0／0.2.0 | tag `cca5fbe`（tree d33b8ba5） | **兩套件皆實質 runtime 升級**。Compiler：`oirp.py` 764、`compiler.py` 6/-5、shared `sbb.py` 442、`test_oirp` 193（+shared `test_sbb` 211）。FDE：`rca.py` 551、`gate.py` +297/-24、`assure.py` +68/-22、`deliver.py` +99/-2、`cli.py` +62/-1、`rca_investigator.toml` 23；FDE-owned tests 751 行。總 +3756/-120（45 files）。 |
| 0.5.0／0.4.0 | tag `6333584`（tree 625c1f6a） | **OWNERSHIP RELOCATION／COPY，非新獨立能力**。新增 7 個 runtime 模組共 1,539 行 + `compiler.py` 6 + `assure.py` 10 + test 103；但 5 個 v1 模組是 AES S0（`328e0e7`）近逐字複製（`sbb_v1.py` byte-identical；其餘僅差第 1 行 docstring 與 digest import 行），`assure_v1.py` 是 AES S0 `trust_anchors.py` A1/A2 parser 抽出；只有 `v1_common.py` 8 行是新 glue。子 repo 內只有 `assure.py` re-export module；其他 v1 模組只被 tests／peer modules import，未接進 child CLI 或舊 oirp/sbb/rca/deliver 路徑。ZIP 仍 skills-only（無 `.py`）。 |

**RCA-OWNERSHIP.md 候選 claim 反查**：其 S0 缺陷描述（CRLF ZIP、builder 硬編 0.4.0/0.2.0、無 0.5.0/0.4.0 commit）在目前 S1 已修復（ZIP LF 且可由 builder byte-identical 重現、builder 版本 0.5.0/0.4.0、有 commit/tag/receipts）；「AES 只留薄 adapter」為真（AES HEAD `a02ddca` 5 個 adapter 各 522–526 B，`trust_anchors` 12,080 B 委派 assure_v1）；但「canonical v1 能力已由 child 擁有」實質上是**把 AES S0 程式搬入 child**，且 child 整合與封裝仍有殘留缺口（詳 §6）。

## 1. 版本血緣與 tag／commit／tree

| 里程碑 | Commit | Tree | 日期 (+08:00) | Parent | 版本 Compiler/FDE |
|---|---|---|---|---|---|
| baseline | `8a9493e3491a…` | `54b886d660…` | 2026-12-12T14:51:49 | 732fb94, 0cf5eca | 0.3.4 / 0.1.0 |
| cand strict gate | `10135b64987f…` | `93850e7db9…` | 2026-12-20T10:16:18 | 8a9493e | 0.3.4 / 0.1.0 |
| cand skills rebuild | `6903a0ef2b05…` | `6ffc0294bd…` | 2026-12-21T12:24:23 | 10135b6 | 0.3.4 / 0.1.0 |
| cand gate guard | `97840fddb315…` | `4b33a4077a…` | 2026-12-21T12:38:47 | 6903a0e | 0.3.4 / 0.1.0 |
| release bump | `e03fc83d6057…` | `faa009540f…` | 2026-12-21T13:52:10 | 97840fd | 0.3.5 / 0.1.1 |
| **tag 0.3.5/0.1.1** | `5b8d819ff05d…` | `198f13e44f…` | 2026-12-21T13:58:10 | e03fc83 | 0.3.5 / 0.1.1 |
| test clock fix | `50b837ef72ee…` | `fefeafd8ac…` | 2026-12-21T15:31:55 | 5b8d819 | 0.3.5 / 0.1.1 |
| test-only promotion | `b891ff4255ae…` | `3be2f60e29…` | 2026-12-21T15:52:34 | 50b837e | 0.3.5 / 0.1.1 |
| **tag 0.4.0/0.2.0** | `cca5fbe2df21…` | `d33b8ba5b2…` | 2026-12-21T19:39:01 | b891ff4 | 0.4.0 / 0.2.0 |
| **tag 0.5.0/0.4.0** | `633358414f4d…` | `625c1f6a50…` | 2026-12-24T09:48:49 | cca5fbe | 0.5.0 / 0.4.0 |

- Annotated tag 物件剝離後：compiler-v0.3.5／fde-v0.1.1→`5b8d819`；compiler-v0.4.0／fde-v0.2.0→`cca5fbe`；compiler-v0.5.0／fde-v0.4.0→`6333584`。兩套件在各 stage 共用同一 commit，因 repo 是單一 `src/pa_ases` 套件＋共用 `scripts/build-plugins.py`＋兩個 `plugin.json` 的 **shared release train**；逐套件能力歸屬依檔案/技能/模組歸屬拆分（矩陣有列 shared）。
- `aes-pa-ases-main-2026-12-21`→`b891ff4`，tag 訊息明示「test-only; plugin versions 0.3.5/0.1.1 unchanged」；`0.4.0/0.2.0` tag 建構在它之上，故 `0.3.5→0.4.0` diff 含 `50b837e`/`b891ff4` 兩個非 plugin runtime commit（test-only + docs/receipts）。
- Raw：`evidence/git_versions.json`（完整 tags、numstat、commit stats）、`evidence/diff_*.patch`。

## 2. 逐版本逐套件量化表（substantive vs version-only）

### 2.1 0.3.4/0.1.0 → 0.3.5/0.1.1（`8a9493e..5b8d819`）

總計 **34 files, +777/-55**（不含 4 個 binary ZIP/archive）。分類相加完全對帳：

| 類別 | files | + | - | 內容 |
|---|---:|---:|---:|---|
| `src/pa_ases` runtime | 6 | 436 | 18 | `gate.py` +207（new）、`execution.py` +117/-3、`deliver.py` +48/-6、`cli.py` +39/-6、`assure.py` +22/-3、`recovery.py` +3 |
| tests | 2 | 36 | 1 | `test_gate_trust_root.py` +35（new）、`test_plugins.py` +1/-1（EXPECTED_SKILLS 改 8 skills） |
| skills（core+plugin-dist） | 8 | 162 | 0 | comparative-evaluation 21×2、owner-intent-reconstruct 22×2、fde-rca 20×2、fde-sbb 18×2 |
| manifests/build/plugin.json | 9 | 88 | 29 | core/package/refs manifests、build scripts、2 個 plugin.json 版本列（+1/-1 each） |
| docs/receipts | 5 | 55 | 7 | AGENTS/README、CR、pytest receipt+raw |
| binary ZIP/archive | 4 | - | - | 舊 0.3.4/0.1.0 歸檔 + 新 0.3.5/0.1.1 ZIP 重建 |

- 逐套件：**FDE 0.1.1 = substantive runtime upgrade**：`AesGrantGate`（AES `verify-grant` 子程序呼叫、approved root/state DB 信任根、每 phase binding、grant/lease/attempt digest 檢查）、Executor strict_gate、assure receipt gate binding/consume grant-lease-attempt、deliver sealed install/rollback receipt + `verify-install-receipt`、recovery strict reconcile forbidden；測試 `test_gate_trust_root` 1 個（35 行）。
- **Compiler 0.3.5 = skill-doc-only + version/repack**：0 行 Compiler runtime；僅新增 `owner-intent-reconstruct`/`comparative-evaluation` 兩份 SKILL.md（core + plugin-dist 鏡像共 86 行）、core manifest/ref manifest/package manifest 更新、plugin.json `0.3.4→0.3.5`、ZIP rebuild、archive 舊 bytes。ZIP 5,480→8,080 B，增量全來自新增 skills 檔案與 manifest，不是 runtime。
- 0.3.5 tag commit `5b8d819` 本身只改 receipt/raw（raw 124 行縮成 11 行摘要 + receipt JSON），不含 source。

### 2.2 0.3.5/0.1.1 → 0.4.0/0.2.0（`5b8d819..cca5fbe`）

總計 **45 files, +3756/-120**（其中 binary 4 檔不計行）：

| 類別 | files | + | - | 內容 |
|---|---:|---:|---:|---|
| `src/pa_ases` runtime | 8 | 2289 | 54 | `oirp.py` +764、`sbb.py` +442、`rca.py` +551（三新檔）；`gate.py` +297/-24、`assure.py` +68/-22、`deliver.py` +99/-2、`cli.py` +62/-1、`compiler.py` +6/-5 |
| tests | 6 | 1170 | 14 | `test_oirp.py` +193、`test_sbb.py` +211、`test_rca.py` +330、`test_r2_p8_strict_gate_assure_deliver.py` +370、`test_gate_trust_root.py` +51/-9、`delivery/tools/tests/test_adjudication_merge.py` +15/-5 |
| skills（core+dist） | 10 | 30 | 22 | 小幅 reference 文字更新 |
| agent toml | 1 | 23 | 0 | `.codex/agents/rca_investigator.toml` |
| manifests/build/plugin.json | 5 | 16 | 16 | packages manifests、build-plugins 版本、plugin.json 版本 |
| docs/receipts | 11 | 228 | 14 | AGENTS/README/CR/RELEASE、install probe、promotion receipt、r2p8 receipt、pytest raw 等 |
| binary ZIP/archive | 4 | - | - | 舊 0.3.5/0.1.1 歸檔 + 新 ZIP |

Runtime 與測試逐套件歸屬（shared 為分析拆分，總數不變）：

| 歸屬 | runtime + | runtime - | 主要檔案 | tests |
|---|---:|---:|---|---|
| Compiler 專屬 | 770 | 5 | `oirp.py` 764、`compiler.py` 6/-5 | `test_oirp.py` 193 |
| FDE 專屬 | 1015 | 48 | `rca.py` 551、`gate.py` 297/-24、`assure.py` 68/-22、`deliver.py` 99/-2 | `test_rca` 330 + `test_r2_p8` 370 + `test_gate` 51/-9 = 751，另 `.codex/agents/rca_investigator.toml` 23 |
| Compiler+FDE 共用 | 504 | 1 | `sbb.py` 442、`cli.py` 62/-1 | `test_sbb.py` 211 |

- 實質性檢查（非只信 commit message）：`oirp.py` 有真 OIRP strict role/AI escalation 防護、source→atom→body→REQ→case reverse closure、coverage denominators、CLI；`sbb.py` 有真 Named→Selected→Qualified→Active 狀態機、per-tool pin/license/smoke/exit/grant、auto-install/intall 副作用拒絕、grant 重用拒絕、reassess/rollback；`rca.py` 有 R0–R3、RCA-01..08、boundary flags 禁止 oracle/canonical/new-workflow、實驗單一變因、handoff；`gate.py` 擴充 Windows ACL/owner/sid 檢查與每 phase binding。對應 tests 共 10+8+14+9+3 test functions，皆 import child `pa_ases` 模組。
- 判定：**Compiler 0.4.0 與 FDE 0.2.0 均屬真實 runtime 能力升級**（不是重標）。Skills 與 manifests 只佔小比例。

### 2.3 0.4.0/0.2.0 → 0.5.0/0.4.0（`cca5fbe..6333584`）

總計 **35 files, +1833/-27**（binary 2 檔）：

| 類別 | files | + | - | 內容 |
|---|---:|---:|---:|---|
| `src/pa_ases` runtime | 9 | 1555 | 0 | 新檔 1,539：`oirp_v1` 237、`compiler_v1` 244、`sbb_v1` 630、`fde_v1` 78、`delivery_v1` 282、`assure_v1` 60、`v1_common` 8；改 `compiler.py` +6、`assure.py` +10 |
| tests | 1 | 103 | 0 | `tests/test_v1_ownership_modules.py`（6 test functions、19 asserts） |
| skills（core+dist） | 12 | 44 | 0 | blueprint-compile 6×2、owner-intent 5×2、fde-assure 2×2、fde-deliver 2×2、fde-rca 3×2、fde-sbb 4×2 |
| manifests/build/plugin.json | 5 | 18 | 16 | packages manifests、build scripts 版本 `0.5.0/0.4.0`、plugin.json 版本 |
| docs/receipts | 6 | 113 | 9 | AGENTS/README、RELEASE-2026-12-24-V1 12、v1 release receipt 54、pytest receipt 19、pytest.txt 12 |
| binary ZIP | 2 | - | - | 兩 ZIP 重建（LF、固定 timestamp） |

Runtime 歸屬：

| 歸屬 | + | 檔案 | 實質來源 |
|---|---:|---|---|
| Compiler 專屬 | 487 | `oirp_v1.py` 237、`compiler_v1.py` 244、`compiler.py` 6 | `oirp_v1`/`compiler_v1` = AES S0 `src/aes/*_v1.py` 近逐字複製（各僅差 line 1 docstring + digest import 行；AES SHA `177d7ad5…`/`1be268d7…`）；`compiler.py` +6 為 PACK04 SBB_DECISION 文字投影 |
| FDE 專屬 | 430 | `fde_v1.py` 78、`delivery_v1.py` 282、`assure_v1.py` 60、`assure.py` 10 | `fde_v1`/`delivery_v1` = AES S0 近逐字複製（各差 2 行）；`assure_v1` 抽出 AES S0 `trust_anchors.py` 的 A1/A2 parser（`SUMMARY_RE`/`pytest_summary_allowed`）；`assure.py` 只是 import re-export |
| shared | 638 | `sbb_v1.py` 630、`v1_common.py` 8 | `sbb_v1.py` 與 AES S0 **byte-identical**（SHA `3e0f5549…`）；`v1_common` 8 行 canonical digest helper |

- **複製 vs 新能力**：7 個新檔共 1,539 行中，1,531 行是 AES S0 搬家/抽出，只有 8 行 `v1_common.py` 為新 glue；test 103 行新。實質上是「ownership 搬家」不是 child 獨立發明新功能。Child repo 新增之可執行程式碼 LOC 確實可觀（+1,555），但淨新能力≈0；與 0.4.0 的 2,289 runtime 新增（新 OIRP/SBB/RCA 引擎）性質不同。
- **整合度**：`git grep` 顯示 child `src` 內只有 `assure.py:429` re-export `assure_v1`；`compiler_v1`→`oirp_v1`/`v1_common`，其他 v1 模組彼此 import digest。`cli.py` 未 import 任一 v1 模組，舊 `compiler.py`/`sbb.py`/`rca.py`/`deliver.py` 也未呼叫 v1 新模組；只有 tests 直接 import 六模組。`compiler.py` 新增 6 行只把 `contracts[name startswith SBB_DECISION:]` 文字寫進 PACK04，不呼叫 `sbb_v1`、不驗 digest/consumer receipt。相對 AES S0 的 18 個 v1 模組＋49 tests/55 test functions，child 只涵蓋 6 模組＋6 test functions；AES HEAD `a02ddca` 才把 AES 內部改為薄 adapter（5 個 adapter 522–526 B + `trust_anchors` 委派 `assure_v1`）。

## 3. 產物、ZIP 可重現性、receipt 驗核

| 版本 | Compiler ZIP sha256 (bytes) | FDE ZIP sha256 (bytes) | ZIP==plugin-dist tree | ZIP payload |
|---|---|---|---|---|
| 0.3.4/0.1.0 | `0935b16bc42d5bbb72822072a318b4694f955655a274ccd5abee1a6a72772db9` (5480) | `a1dd0146d19027a6dc209954f3545670aca7a68da5c786d00f871e19c73dca9e` (7583) | True | 8/10 files，無 .py |
| 0.3.5/0.1.1 | `5da4ad6f25d1683a4ecdb6acb0d504a47f73f0870e9ed5b5e561e2672529f77d` (8080) | `7320aedd4d4aadb7849ec7bf9135dfaeeffe508fdb45b1894e480bd0764f4d71` (10074) | True | 8/10，無 .py |
| 0.4.0/0.2.0 | `65202dec010823a94029866d77299469b9fac894e7e0c6a5afbb2b072c3d2c02` (8092) | `8df9acbd03c121294c5c2f0a6ee33880c3b9ba5302d19a3fbdfb5395c7579dc4` (10290) | True | 8/10，無 .py |
| 0.5.0/0.4.0 | `4fa8e6adff674cd91f176144d37e80b1f7fe0ef2ff337f7365d177e75a0e319b` (8483) | `1b744e2876bd6bd8df3c63ff34b68ea42e655493b6750c4578764511a2251ee3` (10830) | True | 8/10，無 .py |

- **可重現性（S1 已修）**：在 lane 內複製工作樹執行 `scripts/build-plugins.py`／`build-packages.py`（bytecode off），重建 ZIP 與 committed HEAD ZIP **byte-identical**（上表 4fa8e6ad…/1b744e28…）；package_digest 重算相符 `a063ff3f…`/`1a55513d…`。ZIP 內容 LF、固定 timestamp `1980-01-01`、成員排序。S0 時 builder 硬編 0.4.0/0.2.0 且 ZIP 為 CRLF 不可重現；S1 `scripts/build-plugins.py` 已改 `0.5.0/0.4.0` 並修正。
- **ZIP/封裝缺口**：release receipt 寫 `runtime_under: src/pa_ases`，但兩個 ZIP 只含 `plugin.json`+skills+references（Compiler 8 檔、FDE 10 檔），**0 個 runtime `.py`**。Source 在 repo `src/pa_ases/`，不在 packaged plugin 中；包裝後 host 只有 skills 文字，呼叫 `pa_ases.*` 需另備 repo/env/installed package。
- **Receipt raw hash 的 line-ending 細節**：三個 receipt 的 `raw_sha256`/`raw_bytes` 都與 committed git blob（LF）不符，但**與 CRLF 轉換後的 bytes 完全相符**：0.3.5 claimed `13fa3c94…`/867 vs LF blob `de7ff53f…`/856；0.4.0 claimed `de1837f7…`/935 vs LF `38dc91df…`/923；0.5.0 claimed `89656817…`/935 vs LF `d5b72ea0…`/923。屬 Windows 工作樹 CRLF hash 被提交為產物 receipt，非 falsification，但下游驗 hash 需正規化 EOL。
- **v1 release receipt**：所有 claimed `runtime_sha256`（7 檔）、ZIP sha/bytes、plugin.json manifest sha 均與 commit `6333584` 實物相符；receipt、pytest receipt/raw、source、ZIP 同在一 commit（release commit 與 evidence 同 commit，屬 pre-commit 執行後一起提交；無獨立事後 commit）。0.4.0 receipt 宣稱 750 passed/1 skipped、ZIP sha 與實際相符；0.3.5 receipt 674 passed/1 skipped/1 deselected 與 archive ZIP sha 相符。
- **R2-P8 依賴關係**：0.4.0/0.2.0 tag 的 parent 鏈包含 `50b837e`（時鐘測試修正）與 `b891ff4`（test-only promotion 文件），非 plugin code；正式 0.4.0 runtime 在 `cca5fbe` 本身。

## 4. 宿主 cache 現況（本地 FS 快照）

| 來源 | Compiler | FDE | 與 repo HEAD plugin-dist | 含 runtime `.py` |
|---|---|---|---|---|
| repo `plugin-dist`（HEAD 6333584） | 0.5.0（8 檔，plugin.json SHA `00421303…`） | 0.4.0（10 檔，`bcd9bfcb…`） | 基準 | 否 |
| cache `aes-current-v100-20261224` | 0.5.0（8 檔） | 0.4.0（10 檔） | **完全相同**（tdigest `3cbe8e6f…`/`65e1835f…`） | 否 |
| workspace `codex-local-plugins/current-v100-20261224` | 0.5.0（8 檔） | 0.4.0（10 檔） | **完全相同** | 否 |
| cache `aes-fullstack-v100`（S0 舊） | 0.5.0（8 檔，plugin.json CRLF 983 B `2b1924ad…`） | 0.4.0（10 檔，CRLF 1054 B `a34b80b0…`） | 不同：plugin.json bytes + 3/5 skill 檔為舊版文字（diff 列 `plugin.json`, `skills/blueprint-compile/SKILL.md`, `skills/owner-intent-reconstruct/SKILL.md` / FDE 4 skills） | 否 |
| cache `pa-ases-aes-local` | 0.4.0（8 檔，`8ed40b36…`） | 0.2.0（10 檔，`0fabd6fc…`） | 不同（舊版本） | 否 |

- AES runtime 交叉：cache `aes-current-v100-20261224/aes/1.0.0/runtime/src/aes` 與 AES repo HEAD `a02ddca` 相同（adapter 522/526/521/521/526 B；`trust_anchors.py` 12,080 B；無 `assure_v1.py`，因 assure parser 在 child）；cache `aes-fullstack-v100` 仍是 S0 大模組（`oirp_v1` 10,315 B、`sbb_v1` 26,460 B 等）且無 `child_runtime.py`（S0 版）。這證明 S1 cache 已同步 AES adapter，但兩個 PA plugin cache dir 仍只有 skills；且 cache AES runtime 不含 `pa_ases` 套件，`child_runtime.load_pa_module` 只靠 env/ancestor `AES-PA-ASES/src` 或 installed `pa_ases` 才能找到 child v1 模組。
- 完整逐檔 SHA/cache 比對：`evidence/artifact_verification.json`（鍵 `cache`, `head_dist`, `aes_runtime_caches`）。

## 5. 測試實跑（read-only；env 設 lane tmp；`PYTHONDONTWRITEBYTECODE=1`、`PYTHONUTF8=1`、`-p no:cacheprovider`）

- 全量 rerun（`python -B -m pytest -o addopts='' -q -p no:cacheprovider --basetemp=<lane>/...`）：**12 failed, 744 passed, 1 skipped in 123.73s**（receipt 宣稱 756 passed, 1 skipped；總 case 757 一致）。12 failures 全屬環境相依：11 個 gate/ACL 測試因 sandbox 帳號 `…\CodexSandboxUsers` 對 temp root 有寫入權限而被 `AES_VERIFY_GRANT_UNTRUSTED` 拒絕（`tests/test_gate_trust_root.py` 2、`tests/test_r2_p8_strict_gate_assure_deliver.py` 9）；1 個 `delivery/tools/tests/test_case_probe.py::test_authority_probe_hashes_every_listed_file` 缺外部 `PA-ASES_Workspace/PA-ASES_AMBP/ACTIVE-TARGET.json`。不是 v1/0.4.0 新功能邏輯失敗。
- 直接相關 targeted rerun（`test_v1_ownership_modules.py`, `test_plugin_reproducibility.py`, `test_plugins.py`, `test_oirp.py`, `test_sbb.py`, `test_rca.py`）：**69 passed in 1.05s, exit 0**。包含 6 個 v1 ownership tests（import child modules、bundle 6-member validation、legacy projection、SHA256SUMS/LKG、A1/A2 parser、SBB registry、FDE nine gates）。
- 執行後 `git status --porcelain` 為空、HEAD 不變；測試 basetemp 與重建複本已刪，lane 僅剩證據檔（62 檔）。
- 注意：receipt 的 756 passed 在本次 sandbox 未能全量重現（僅環境差異）；v1 功能 targeted 全綠。歷史 0.3.5/0.4.0 套件未在本次重跑，只驗 receipt 內容與 hash。

## 6. RCA-OWNERSHIP.md／ownership-rca 候選 claim 反查與殘留缺口

| Candidate claim | 本次原件反查 | 狀態 |
|---|---|---|
| F2：S0 時 PA 0.5.0/0.4.0 ZIP 為 CRLF、builder 仍硬編 0.4.0/0.2.0、不可重現 | S0（01:33Z 前）真；S1 6333584 已改 builder 為 0.5.0/0.4.0、ZIP LF、重建 byte-identical | 歷史真，現在已修 |
| 六個 HIGH-confidence 能力原只在 AES 實作；現已移入 child canonical runtime | Child 檔案存在且 committed，但內容是 AES S0 原文複製/抽出（`sbb_v1` byte-identical；4 檔僅差 docstring+import；`assure_v1` 抽出 trust_anchors parser）；只有 `v1_common` 新 | remediation 形式成立、但不是 child 原生新實作（net new capability≈0） |
| AES 改為薄 adapter、不再含實作副本 | AES HEAD `a02ddca`：`oirp_v1/compiler_v1/sbb_v1/fde_v1/delivery_v1` 各 522–526 B adapter，委派 `pa_ases.*_v1`；`trust_anchors` 12,080 B 委派 `assure_v1`；cache aes-current 同 | CONFIRMED |
| 新增 child-owner tests 與 AES facade regression | Child `tests/test_v1_ownership_modules.py` 6 tests/103 行存在且 targeted PASS；但相較 AES S0 v1 49 檔/55 tests，child 僅 6 個契約級 test functions，覆蓋窄；未在本次獨立跑 AES suite | 窄範圍 CONFIRMED |
| 新版 release/封裝已完成 ownership 閉環 | 兩 plugin ZIP 仍 8/10 檔 skills/references only、0 runtime `.py`；cache aes-current 的 PA plugin 目錄同 repo dist、無 `.py`；cache AES runtime 只有 adapter、不含 `pa_ases` | **殘留缺口** |

**殘留缺口（供 T06/T04 匯總）**：
1. **封裝不含 runtime**：plugin-dist ZIP 與 host cache PA plugin 目錄只含 skills/references/plugin.json；`pa_ases/*_v1.py` 只存在 repo `src/`。若宿主只安裝 plugin 而不另備 repo/installed package，`pa_ases` 呼叫會失敗。`runtime_under: src/pa_ases` 只是 repo 相對宣告。
2. **Child 整合不完整**：除 `assure.py` re-export `assure_v1` 外，child CLI/舊 runtime 未接 v1 模組；`compiler.py` 的 SBB 只是 6 行文字投影、未驗 SBB decision/digest/consumer；child 自身產品功能（0.4.0 的 oirp/sbb/rca/deliver）與 v1 契約並存雙軌（未統一）。
3. **搬移非原創**：1,539 新 runtime LOC 中 1,531 行為 AES S0 搬遷/抽出，僅 8 行 helper 新；AES 曾自行實作的問題在程式碼層面仍可由 git 歷史追溯到 `c7fdb15`，child 是被動接收複本，未形成 child 原生設計/演進。
4. **測試面窄**：child 僅 1 個 v1 測試檔 6 個函式；AES S0 原有 49 檔/55 test functions 的 v1 審計並未同步遷入 child，child 端回歸與 negative-case coverage 未證。
5. **Receipt hash 的 EOL 相依**：raw_sha256 是 Windows CRLF 工作檔 hash，git commit 正規化為 LF 後 blob hash 不同；需在驗證器做 CRLF/LF 正規化或統一 LF hash，否則 provenance 檢查易誤判。
6. **Host cache AES-fullstack-v100 仍殘留 S0 舊 runtime**；目前新增 `aes-current-v100-20261224` 才是 S1 adapter 版；舊 cache 與新 cache 並存，需確認宿主實際載入路徑（本 lane 未做 live loader probe）。

## 7. 限制與產物索引

**限制**：無網路／remote（PA repo 無 remote）；全量 pytest 在 sandbox 有 12 個環境失敗（ACL/外部路徑），756 全綠 receipt 未原樣重現；未重跑歷史版本 tests；shared 歸屬為分析拆分；host cache 為 FS 快照非 live Codex mount；AES 內部 suite 未在本次重跑；`secret_scan` 未做。

**主要產物**：
- `matrix.json`（機器可讀矩陣，含 lineage、transitions、per-suite matrix、remediation、receipts、cache、tests、limitations、exact hashes）
- `report.md`（本報告）
- `evidence/git_versions.json`、`evidence/collect_git.py`（git tags/milestones/numstat/diffs metadata）
- `evidence/artifact_verification.json`、`evidence/verify_artifacts.py`（ZIP members/dist/cache/receipt/runtime comparisons）
- `evidence/build_matrix.py`
- `evidence/diff_0.3.4_to_0.3.5.patch`、`diff_0.3.5_to_0.4.0.patch`、`diff_0.4.0_to_0.5.0.patch`
- `evidence/pytest-v1-full-rerun.txt`、`evidence/pytest-v1-ownership-targeted.txt`
- `evidence/rebuild-plugins-stdout.txt`、`evidence/rebuild-packages-stdout.txt`
