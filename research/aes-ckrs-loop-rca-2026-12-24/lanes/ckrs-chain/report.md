# T04 CKRS 內鏈升級鑑定報告（ckrs-chain）

- 日期：2026-12-24（UTC；本地研究）
- Lane：`research/aes-ckrs-loop-rca-2026-12-24/lanes/ckrs-chain/`
- 研究範圍：唯讀檢查 `AES-CKRS` repo／ZIP／官方 cache、`AES` v1.0.0 的 CKRS pin/binding/doctor、既有研究報告。
- 寫入範圍：僅本 lane；未修改任何 repo、tag、ZIP、cache、git 狀態，未 commit/push，未輸出憑證。
- Claim ceiling：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。本報告只交 T04 lane 鑑定與候選判定，不替 Main T06 做全稱最終判決。
- 機器可讀矩陣：`lanes/ckrs-chain/matrix.json`；raw 證據索引：`lanes/ckrs-chain/evidence/raw-index.json`。

> **T07 snapshot correction（NB-01）：** 本報告的「2 檔 3+/3-／只有 plugin.json 與 allowlist」精確描述 `AES-CKRS` **已追蹤／原始封裝基線**，不是 `01:28Z` 的完整 live worktree。矩陣彙整時，並行 session `01a2a379` 已開始 child 補救；raw `01:28Z` status 曾含未追蹤 `knowledge_v1.py`，而 matrix 的 `untracked` 陣列漏列它。該檔及後續補救均未提交；到 `01:33Z` cutoff 仍無 child commit/tag/release。主裁決（無獨立實質升級／release）不變。

## 1. 摘要判定

**分項判定：本地 0.7.0 版本／tree 25df／ZIP／當下掛載 cache 的 byte 對齊是 `VERIFIED`；但「CKRS 已獨立完成 0.7.0 實質升級、提交、測試、release、mount」是 `CONTRADICTED`；整體證據狀態為 `PARTIAL`。**

這是因為兩個層次要分開：

1. **版本與 bytes 對齊確實存在**：目前工作樹 `plugin-dist/ckrs`、未追蹤的 `releases/ckrs-0.7.0-skills-plugin.zip`、新掛載的官方 cache `aes-fullstack-v100\ckrs\0.7.0` 完全同一樹（63 files）；`ckrs.py version` 回 `0.7.0`、tree `25df2984…`、manifest `d9a9b9ac…`；AES profile、doctor（dist 與 cache 路徑）也回對齊／PASS。
2. **但這不是從 CKRS 獨立升級流程產生的 0.7.0**：`AES-CKRS` HEAD 仍是 `1323841667cacc78aa30caf397e5c3415c32b1af`（tag `v0.6.0`），`v0.6.0..HEAD` 為 0 commits，沒有 `v0.7.0` tag，repo dirty：2 個未提交 modified 檔 + 1 個未追蹤 ZIP；diff 只有 2 檔 3 inserted／3 deleted；唯一程式碼效果是把 `0.7.0` 加入 `aes-handoff` 版本白名單。ZIP 更直接由 AES v1.0.0 的 `build_release_v1.py` 從 live CKRS tree 重打包，沒有 CKRS release receipt／package manifest／pytest receipt／install probe；ZIP 內附的 tests 仍硬斷言 `0.6.0`，實跑 3 個直接相關 node 全失敗。

因此，若主張只限「本地有一份 0.7.0 bytes，且與 AES 的 25df pin、ZIP、掛載 cache 對齊」，可判 `VERIFIED`；若主張是「CKRS 內鏈獨立升級、已版本化、已發布或已通過自身測試」，現有證據不支持，且多項直接反證。

### Claim-level verdicts

| 主張 | 判定 | 主要依據 |
|---|---|---|
| 本地 dist、0.7.0 ZIP、新 mounted cache 均報 `0.7.0` 且 tree=`25df…`，bytes 對齊 | `VERIFIED` | `evidence/artifact-analysis.json`；三個 `version` raw；ZIP extraction |
| CKRS repo 已完成 0.7.0 commit／獨立版本化 | `CONTRADICTED` | HEAD=`v0.6.0`；0 commits after；無 `v0.7.0` tag；dirty |
| 0.7.0 是超越版本字串／相容白名單的實質功能升級 | `CONTRADICTED` | diff 僅 2 檔 3+/3-；capabilities 18 項僅 version 不同；commands 69、extensions 9 完全不變 |
| CKRS 0.7.0 已獨立 release 並通過對應測試 | `CONTRADICTED` | 無 0.7 receipt／manifest／pytest／probe；AES build script 直接重打包；extracted ZIP tests 3/3 fail |
| CKRS 0.7.0 已由獨立 CKRS 流程掛載 | `PARTIAL` | 新 cache 存在且 bytes 一致；但屬 `aes-fullstack-v100`，且 cache／local marketplace 建於本次 T01 研究時段，非獨立 release 來源 |
| AES profile／doctor／`binding_v1` PASS 足以證明 CKRS 發布血緣與實質升級 | `CONTRADICTED` | `binding_v1` 未驗 expected tree 欄位；self-reported CLI tree；AES.lock 多欄位錯配；registry 不認 25df |
| AES profile `0.7.0`／tree `25df` 與目前 dist、ZIP、cache 對齊 | `VERIFIED` | profile、CLI version、ZIP extraction、cache、`aes doctor --ckrs-root` 一致性 |

## 2. 支持「實質升級」的事實（反方最強證據）

1. **目前確實有可執行的 0.7.0 artifact，而非只有文件字串**。以 `python -B` 讀回：
   - working dist：`version=0.7.0`、`plugin_manifest_sha256=d9a9b9ace8bd2938b7a800a2fb4ada1e3f14417bb62d8cd778a89a3bd79cf06a`、`plugin_tree_sha256=25df2984125a6f44b1acd0c569fd29b9d84ce276bb901ff2dc119f47c79e8a7a`；exit 0（`evidence/cli/dist__version.txt`）。
   - 新官方 cache：同 version／manifest／tree；exit 0（`evidence/cli/cache-v100-070__version.txt`）。
   - 舊 `ckrs-local` cache：仍為 `0.6.0`、tree `6ec12a4d…`、manifest `690efbdc…`；exit 0（`evidence/cli/cache-ckrslocal-060__version.txt`）。
2. **ZIP、dist、cache 三方 byte-identical**。安全抽取 0.7.0 ZIP 後，63 檔逐檔 SHA-256 與 dist、cache 全部相同；`dist vs zip`、`dist vs cache`、`zip vs cache` 的 only-left、only-right、changed 均為空。ZIP 為 282,367 bytes、SHA-256 `0c52b3312022dfd8a12c04194352534a7bea8afb93710d1786439daa636b234c`；無 duplicate／unsafe entries（`evidence/artifact-analysis.json`；`evidence/files/artifact_analysis_run.txt`）。
3. **不只改 `plugin.json` 版本字串：`aes-handoff` 行為有可觀察的一行擴大**。`plugin-dist/ckrs/skills/research/references/handoff/ckrs_module.py:220-223` 把允許版本由 `("0.5.2","0.6.0")` 擴為含 `"0.7.0"`，錯誤訊息同步。extracted ZIP 的 handoff 測試實跑時，`aes-handoff` 回傳 exit 0、`ok=true`、`plugin_binding.version=0.7.0`，之後才因測試硬斷言 `0.6.0` 失敗（`evidence/tests/zip-070-stale-tests.txt`）。這是真正的小型相容性改動，不能說「只改 plugin.json 一行」。
4. **digest 可重算且與 AES pin 一致**。以 CKRS 的 `path\0sha256\n` 演算法重算 dist、ZIP 解壓樹、cache，三者皆 `25df…`；以 AES 自己的 `binding_v1.ckrs_tree_digest()` 重算 dist 也得 `25df…`（`evidence/aes-binding/03_binding_v1_readback.txt`）。`ckrs.py tree-pin-verify --expected 25df…` 回 `matches=true`（但 `registry_known=false`，見後）。
5. **AES doctor 確實可從當下 dist 與新 cache 讀回 `VERIFIED_READBACK`**。預設 AES repo root 執行 `doctor --ckrs-root`（dist 或 cache）皆 exit 0、`ckrs_live_binding.ok=true`、observed/expected version 0.7.0、observed/expected tree 25df…（`evidence/aes-binding/02_aes_doctor.txt`、`04_aes_doctor_mounted_cache.txt`）。
6. **ZIP 也被納入 AES v1.0.0 GPT／Codex 升級包**：`AES/gpt-upgrade-2026-12-23-v100/ckrs-0.7.0-skills-plugin.zip` 與 `AES-CKRS/releases/…0.7.0…zip` SHA-256 完全相同，且列入該升級包 `SHA256SUMS.txt`（`evidence/artifact-analysis.json` `zip_copies`）。這證明它是 AES v1 交付的一部分，但同時也是「它不是 CKRS 獨立 release」的證據。

## 3. 支持「窄化／版本字串／未提交 WIP」的事實

### 3.1 Repo 狀態仍在 v0.6.0，且工作樹未提交

- Branch：`main`；HEAD：`1323841667cacc78aa30caf397e5c3415c32b1af`，同 tag `v0.6.0`（tag object `f0c52ffbb54faf55e0eaa855d9ca3b5097ed76c5`）。
- `git log v0.6.0..HEAD` 與 `git log --all v0.6.0..HEAD` 均為空 → commits after `v0.6.0` = **0**。
- `git rev-parse --verify v0.7.0^{commit}` exit 128；`git show-ref --verify refs/tags/v0.7.0` exit 128；`git tag --list v0.7.0` 空；`git ls-files *0.7.0*` 空。
- `git status --porcelain=v2 --branch`：
  - `.M plugin-dist/ckrs/plugin.json`
  - `.M plugin-dist/ckrs/skills/research/references/handoff/ckrs_module.py`
  - `? releases/ckrs-0.7.0-skills-plugin.zip`
  - `git diff --cached` 空 → 沒有 staged 變更；repo／worktree clean = **false**。
- `git remote -v` 空；無 configured remote，故本地無法做 push／GitHub release readback。這是限制，不是「遠端一定沒有」的證明。
- 文件與常數仍全指 0.6.0：`VERSION.json:7,400-410`、`AGENTS.md:1,14`、`RELEASE-STATUS.md:1,18`、`plugin-dist/ckrs/README.md:3`、`plugin-dist/ckrs/scripts/ckrs_runtime/__init__.py:3`（`__version__ = "0.6.0"`）。在整個 AES-CKRS repo（排除 `.git`、ZIP）搜尋 `0.7.0|25df2984`，只有兩檔三行命中：`plugin.json:4`、`handoff/ckrs_module.py:220,222`（`evidence/files/rg-070-aes-ckrs.txt`）。

### 3.2 version-identifying diff 只是一個標籤＋一個版本白名單

`git diff --stat`：2 files changed, 3 insertions, 3 deletions。完整內容見 `evidence/git/14_diff_all.txt`：

| 檔案 | 行 | 變更 | 性質 |
|---|---:|---|---|
| `plugin-dist/ckrs/plugin.json` | 4 | `"version": "0.6.0"` → `"version": "0.7.0"` | manifest 版本標籤 |
| `plugin-dist/ckrs/skills/research/references/handoff/ckrs_module.py` | 220,222 | allowlist 加 `"0.7.0"`；錯誤訊息同步 | 只允許新版本通過既有 gate |

其他非測試檔案全部 byte-identical（`git_tag_v0_6_0__vs__dist_working_tree.changed` 僅這 2 個）。CLI 語意對照（舊 cache 0.6.0 vs 新 cache 0.7.0，路徑正規化後）：

- `capabilities`：18 項能力，唯一差異是欄位 `version` `0.6.0→0.7.0`；能力清單、狀態、basis 全同。
- `plugins`：69 commands、9 extensions、全部路徑正規化後完全相同，diff_count=0。
- 無新增模組、無新增命令、無新 parser／QMD／AIKD／orchestration 邏輯（`evidence/cli/normalized-diff.json`）。

所以「實質升級」在目前 diff 下無法成立；最精確描述是**版本身分與 handoff 相容白名單的小修補 WIP**。

### 3.3 沒有 CKRS 獨立 release／test；ZIP 由 AES build script 產生

- `AES-CKRS/releases/` 沒有 `ckrs-0.7.0-package-manifest.json`、`…package-report.json`、`…release-receipt.json`、`…pytest.txt`、`…pytest-receipt.json`、`…install-probe.json`、`…release-notes.md`、`…push-readback.json`；只有一個 untracked ZIP。
- `AES/evidence/v1/process/scripts/build_release_v1.py:113-124` 明文：
  - 「Rebuild the CKRS 0.7.0 archive from the current live tree so its bytes match the patched CKRS 0.7 handoff handler and tree pin.」
  - 讀 `WS/AES-CKRS/plugin-dist/ckrs`，寫 `WS/AES-CKRS/releases/ckrs-0.7.0-skills-plugin.zip`，再 copy 到 AES 的 `gpt-upgrade-2026-12-23-v100/`。
- AES repo HEAD `328e0e740a8ac20703828b97663ed23c6776b180` 下該 script 為 tracked、targeted status clean（`evidence/git/aes_tracked_script.txt`、`aes_targeted_status.txt`），不是只存在於某個未提交暫存腳本。
- 時序佐證（只作補強，不單獨當因果）：2026-12-23 07:25Z 的舊研究報告仍看到 clean 0.6 repo／舊 5419 mount；local marketplace CKRS 檔 mtime 為 15:29:50Z（plugin.json）、15:54:56Z（handoff）；AES profile/lock 寫入 16:00:29Z；AES release ZIP 18:04:26.494Z；CKRS 0.7 ZIP 18:04:26.573Z（晚 79 ms）；新 `aes-fullstack-v100` cache 建於 2026-12-24T01:14:25Z，old `ckrs-local/0.6.0` cache 建於 2026-12-21T11:57:08Z（`evidence/files/mount-timestamps.txt`）。即新掛載是本次 T01 研究時段建立，不是歷史獨立 CKRS release 的安裝收據。
- 新 ZIP 包裝品質也未走完 CKRS 舊流程：v0.6.0 官方 ZIP 56 files（不含 `tests/`），0.7.0 ZIP 63 files，額外加入 7 個 test files；dist/cache 與 ZIP 的 `tests/` 仍是 0.6.0 assertions。這是 packaging regression，且直接證明沒有同樹回歸 gate。

### 3.4 Extracted 0.7.0 artifact 的直接測試失敗

在 lane 的 extracted ZIP 及忠實 repo layout 副本上，以 `PYTHONDONTWRITEBYTECODE=1`、`PYTHONUTF8=1`、`TEMP/TMP` 指向 lane、`python -B -m pytest -q -p no:cacheprovider` 執行直接相關 node：

- `test_c01.py::test_single_portable_manifest_and_marketplace`：`plugin["version"] == "0.6.0"` 失敗，實際 `0.7.0`（`tests/test_c01.py:34`）。
- `test_c01.py::test_cli_version_is_real_entrypoint`：`body["version"] == "0.6.0"` 失敗，實際 `0.7.0`（`tests/test_c01.py:120`）。
- `test_r2p8_strict_handoff.py::test_aes_handoff_valid_run_and_binding_backward_compatible`：`body["plugin_binding"]["version"] == "0.6.0"` 失敗，實際 `0.7.0`（`tests/test_r2p8_strict_handoff.py:259`）。
- 結果：**3 failed**（exit 1）。首次 standalone 執行有 2 個 `test_c01` 因解壓樹沒有 repo 父層而先報 FileNotFound；已在 lane 建 `plugin-dist/ckrs`＋`.agents/plugins/marketplace.json` 的忠實 layout 重跑，兩者確實都在版本 assertion 失敗。兩個 raw 都保留：`evidence/tests/zip-070-stale-tests.txt`、`evidence/tests/zip-070-c01-layout-tests.txt`。

### 3.5 AES pin／binding 有對齊，但驗證與 provenance 有缺口

**A. `ckrs.py version` 與 `tree_pin` 是自報＋caller pin。**

- `scripts/ckrs_runtime/builtin.py:51-64` 在執行當下遞迴讀目前 plugin tree 算 digest；`67-99` 的 `version` 讀 `plugin.json` 的 `name/version`，再以固定字串回 `release_class="formal_release"`、`foundation_level="PRIMARY_RELEASED_OUTCOME_DRIVEN_CLOSURE"`，不從 git tag／release receipt 判斷。這個 tree hash **不是循環自我雜湊**（不把 digest 本身放入輸入），但屬 same mutable workload 的 **self-reported identity**；AES `_check_live_ckrs` 直接信任該 JSON，且自己標註 `CLI_VERSION_AND_TREE_READBACK_NOT_ATTESTATION`（`AES/src/aes/cli.py:89-144`）。
- `handoff/tree_pin.py:30-112` 的 `PIN_REGISTRY` 仍是舊 0.5.x pins，沒有 25df。實跑 `tree-pin-verify --expected 25df…` 得 `matches=true` 但 `registry_known=false`、`resolved_entry.id="caller_supplied_full_pin"`（`evidence/cli/dist__tree-pin-verify-25df.txt`）。即 CKRS 本身沒有把 25df 登錄為已核可 release pin，只因呼叫端給了完整 digest 而比對成功。

**B. 兩個 tree digest 是不同演算法，不是矛盾。**

| 值 | 函式／演算法 | 顯示欄位 |
|---|---|---|
| `720c6736f30250cfd2b0584b3a3d0fe36da3c4f5e39a11696af50352240d51b7` | `AES/src/aes/binding_v1.py:32-48` `tree_digest()`：排序 `[{path,sha256}]` 為緊湊 canonical JSON；只排除 `.git`、`__pycache__`、`.pyc/.pyo`，**包含 `tests/`** | `plugins.ckrs.dist_tree_sha256`（line 154） |
| `25df2984125a6f44b1acd0c569fd29b9d84ce276bb901ff2dc119f47c79e8a7a` | CKRS `builtin.py:51-64`：排序 `rel\0file_sha256\n`；排除 `tests`、`__pycache__`、`.pytest_cache`、`.git`；AES `binding_v1.py:51-63` `ckrs_tree_digest()` 是它的對應實作 | `ckrs.py version.plugin_tree_sha256`、AES profile `ckrs_plugin_tree_sha256` |

因此 baseline `mount-and-baseline.json:195`（720c…）與 `version`（25df…）本應不同；同名式欄位但不同演算法/納入範圍。用 `ckrs_tree_digest(dist_dir)` 重算就是 25df…（`03_binding_v1_readback.txt`）。舊 v0.6.0 同理：AES generic `44952418…` vs CKRS `6ec12a4d…`。

**C. `binding_v1` 的 PASS 並沒有把 `dist_tree_sha256` 對到 expected tree。**

- `binding_v1.py:217-225` 把 CKRS 的 `cache_dir` 硬編成 `~/.codex/plugins/cache/ckrs-local/ckrs/0.7.0`（不存在）；實際新掛載是 `aes-fullstack-v100/ckrs/0.7.0`。因不存在，matrix `cache_version=""`、`cache_is_metadata_only=false`、`cache_tree_sha256=""`。所以它不是 metadata-only cache；只是 binding 根本沒讀到新 cache。
- `source_version` 在 `binding_v1.py:222` 硬編 `"0.7.0"`，未讀 `scripts/ckrs_runtime/__init__.py`（實際仍 `0.6.0`）。review 摘要（`AES/evidence/v1/review/review.json:117`）寫「cache marked metadata-only」，與本次實跑欄位不符，不能以該摘要取代原件。
- `verify_version_matrix()`（lines 249-280）只驗 declared/dist/archive version 相等、runtime source 存在/非 cache、errors 清單；不重算或比對 `dist_tree_sha256`、`source_version`、`runtime_source_sha256`、cache tree。無寫檔的 in-memory mutation probe（在回傳 matrix 副本上）把 `dist_tree_sha256`、`source_version` 改為全零／bogus 仍回 `errors=[]`（`evidence/aes-binding/06_binding_negative_probe.txt`）。注意：`check_live_bindings` 每次會從檔案重建 matrix，所以實際 `dist_tree_sha256` 是新算的，只是**未被拿去和 profile pin 比對**；此 probe 證明的是 verifier 覆蓋缺口，不是宣稱靜態檔案已可被改而不被重算。
- `doctor` 有兩層：`_check_live_ckrs` 只在有 `--ckrs-root` 時以子程序跑 `ckrs.py version` 比 expected version/tree；`v1_live_bindings` 只有在 `root.parent` 下有 `AES-PA-ASES` 與 `AES-CKRS` 時才跑（`cli.py:579-636`）。T01 baseline 用 `--root plugin-dist/aes/runtime`，所以 `v1_live_bindings=NOT_IN_SPLIT_WORKSPACE`（`mount-and-baseline.json:96`）；我們以 AES repo root 執行則 `v1_live_bindings=PASS`。兩者都保留，不能把 `NOT_IN_SPLIT_WORKSPACE` 當成 binding 失敗或 PASS 的充分證明。

**D. `AES.lock.json` 的 CKRS 區塊混合新舊欄位，沒有綁到真實 0.7.0。**

`AES/core/AES.lock.json:69-88` 實讀：

| 欄位 | 值 | 反查 |
|---|---|---|
| `product_version` | `0.7.0` | 與 dist plugin.json 同 |
| `plugin_tree_sha256` / `mounted_plugin_tree_sha256` | `25df…` | 與 dist/cache 同 |
| `release_tag` | `v0.7.0` | **不存在**（rev-parse exit 128） |
| `source_commit` / `source_tree` | `2ec70906…` / `b48c5704…` | 為 `baseline-aes-ckrs-2ec7090`（0.5.0 歷史 baseline），不是 HEAD `1323841…` |
| `previous_main_commit` | `cc6cb2c6…` | 是 HEAD 的 parent（v0.5.2），不是新的 0.7 commit |
| `plugin_manifest_sha256` | `690efbdc68d0843956a428adc2229af239dd1b11dd10b81d3a355efd1c35c50d` | 是 **v0.6.0** manifest SHA；實際 0.7.0 是 `d9a9b9ac…` |

（`evidence/aes-binding/05_lock_profile_crosscheck.json`、`05_lock_profile_crosscheck.txt`；git 反查 `evidence/git/23…25`。）

## 4. 舊研究報告（candidate claim）反查

`research/aes-ckrs-microrefactor-2026-12-23/research-report.md` 是 2026-12-23 07:25Z 的歷史快照，不能直接當現值，但其原件可反查：

- 報告 lines 18-19、93-95、144-145、163、170：當時 AES-CKRS repo clean、main `1323841`、tag `v0.6.0`；mounted 0.7.0 tree `5419ce27…`、plugin displayName 寫 `CKRS-0.6.0`；AES v0.11.0 profile 期望 0.6.0/tree `6ec12…`，doctor `BINDING_MISMATCH`；無來源 commit／同 tree 回歸／release receipt，故 K01 P0、HOLD。
- 原件 `research/aes-ckrs-microrefactor-2026-12-23/ckrs-version.json`：tree `5419ce27…`、manifest `1e791875…`、plugin_root `<codex-plugin-root>/created-by-me-remote/ckrs/0.7.0`；`aes-doctor-ckrs-0.7.0.json`：`ok=false`、expected `0.6.0/6ec12…` vs observed `0.7.0/5419…`。
- 現況已被本次 25df… 的 local marketplace／WIP patch 取代：現行官方 cache 是 `aes-fullstack-v100\ckrs\0.7.0`，tree 25df，plugin.json version 0.7.0，AES profile 也改期望 25df；舊 `created-by-me-remote/ckrs/0.7.0` 現不在本機 cache 掃描結果中。舊報告「無來源 commit／無同 tree 回歸／無 release receipt」仍是真缺口，但不能拿 `5419…` 當現值。

## 5. RCA 因果鏈

### 現象

AES v1.0.0 宣稱全棧內鏈 CKRS `0.7.0`、tree `25df…`，local dist／archive／live mounted cache 對齊且 doctor PASS；但查上游 CKRS repo，仍停在已發布的 `v0.6.0` commit，0.7.0 只存在未提交 working tree 與 untracked ZIP，且 packaged tests 仍要求 0.6.0。

### 直接原因

1. 為讓 AES v1 的 CKRS pin／doctor 通過，CKRS working tree 被直接套上 2 檔小 patch：`plugin.json` 版本改 0.7.0，及 `aes-handoff` allowlist 加 0.7.0；這使 CKRS 自算 tree 從 `6ec12…` 變成 `25df…`。
2. AES v1 的 `build_release_v1.py` 直接從 live `AES-CKRS/plugin-dist/ckrs` 重打包 0.7.0 ZIP 到 CKRS `releases/`，再 copy 到 AES GPT 升級包；未呼叫 CKRS 自己的 release／test／receipt 流程。
3. AES profile、程式常數、lock 新欄位、local marketplace 與官方 cache 都對齊這份 patched tree；`aes doctor --ckrs-root` 只讀 `ckrs.py version` 的自報 version/tree，故 PASS。
4. CKRS repo 端沒有 commit、tag、release receipt、同 tree pytest、install/rollback readback；其餘 docs/tests/runtime constant 仍 0.6.0，因此形成「下游已宣稱對齊、上游仍是 uncommitted WIP」的狀態。

### 促成因素

- **身分以版本字串＋當前樹 digest 為主**：plugin.json 的 version 可直接改，tree 由同樹即時算，沒有外部簽章或 commit-bound provenance。
- **AES pin 是需求端常數**：`orchestration.py:30` 的 `CKRS_V050_PLUGIN_TREE`、profile、lock 都鎖 25df；expected pin 與被檢查樹互相對齊，但沒有要求被檢查樹必須來自某個 clean commit/tag。
- **binding 驗證面窄**：`binding_v1` 對 CKRS 使用通用 AES tree 演算法、欄位不與 expected tree 比對；cache path 留在舊 `ckrs-local`；`source_version` 常數化；AES.lock 的 manifest/tag/source commit 未被驗證。
- **跨 repo 打包 convenient shortcut**：AES build 直接寫 CKRS 的 `releases/` 產物，讓 ZIP 看起來像 CKRS release artifact，但缺少 CKRS 端 receipt、版本文件與測試更新。
- **研究 T01 重新建立本地 fullstack marketplace／cache**：新 0.7.0 mount 真的存在，但它是本次研究時段建立，不等於過去已完成獨立 CKRS 發布。

### 根因（限 T04 範圍）

AES v1.0.0 的內鏈驗證以「version label＋當下 content tree digest＋本地封裝對齊」代理「CKRS 獨立升級／發布」，沒有把 CKRS 上游 commit、release receipt、同樹回歸與文件／版本一致性設為必要 gate；因此 CKRS 0.7.0 被窄化為未提交的相容性 WIP + AES 側重打包，而不是可追溯的獨立 CKRS 升級。

### 影響

- AES v1.0.0 GPT／Codex 升級包內的 CKRS 0.7.0 ZIP 無法從任何 CKRS git commit／tag 重建；只能從 dirty workspace 重現。若工作樹被清理或覆蓋，25df 的來源即失。
- `AES.lock` 的 `release_tag`／`plugin_manifest_sha256`／`source_commit` 不能共同支撐「已綁 CKRS 0.7.0」；供應鏈／審計會誤以為下游已驗上游 release。
- packaged tests 會失敗，使用者若從 ZIP 解壓執行測試會得到 0.7.0 vs 0.6.0 的 3 個失敗（另有測試因 ZIP 非 repo layout 的環境失敗風險）。
- 尚未觀察到 runtime 功能回歸；小 patch 的 handoff 實跑成功。此為 provenance／release integrity 問題，不是已證明的 runtime crash。

## 6. 反證、替代假說與保留

1. **可能只是「本地 pre-release candidate」，不是正式發布**：AES README:4 明寫 `PACKAGED_AND_INSTALL_VERIFIED_LOCAL_NOT_TAGGED`，所以「沒有 tag」單獨不必然反駁 local-only 主張。但即使是 local candidate，仍應有 commit／diff／test／receipt 的可追溯性；這裡只有 dirty workspace 與 stale tests，故只能 support 很窄的「本地 bytes 對齊」，不能 support「獨立升級完成」。
2. **可能 0.7.0 的設計本意就是只加相容白名單**：若是如此，我們不能證明 Owner 曾要求更大功能升級；但 repo 沒有任何 0.7 CR／changelog／Version 文件，且測試／runtime `__version__` 仍 0.6.0，故連「已定案的小版本」都未成立。需 T02 歷史意圖與 Main T06 再判。
3. **dirty tree 可能只是 commit 前 WIP，之後會補提交**：在本次讀回時刻確實未提交，這正是 `WIP` 判定；未來有新 commit/tag/test 時應重新鑑定，不能把本次 snapshot 永久化。
4. **舊報告 5419 與現 25df 不同，可能只是舊 cache 過時**：是；原件顯示 5419 是舊 snapshot，本次已更新為 25df，故不把 5419 當反證；只保留「當時已指出缺 provenance、到 25df 仍未補 commit/test/release」。
5. **digest 不同可能是 bug**：不是；是 AES generic JSON digest 與 CKRS path-NUL digest 的演算法／排除範圍不同（見 §3.5B）。真正的 bug 是 AES binding 把 generic digest 放在 `dist_tree_sha256` 卻未驗 expected tree、cache path 錯、`source_version` 硬編。
6. **`binding_v1` in-memory probe 是否誇大漏洞**：我們沒有改任何檔案；`check_live_bindings` 每次重建 matrix，故不能據 probe 說「磁碟 digest 可任意造」。可據此說「`verify_version_matrix` 不檢查 digest/source_version，PASS 的唯一 bytes 證明只來自重建時算值未與 expected 比對」，加上 doctor 的自報 CLI tree。
7. **遠端可能已有不同狀態**：AES-CKRS 無 configured remote，本次未呼叫網路或 GitHub API；因此只能判本地 repo/cache/artifact，不能宣稱遠端絕對不存在其他 0.7 發布。

## 7. 限制

- 唯讀 scope；所有產物只在 `lanes/ckrs-chain/`，未寫 repo／cache／ZIP；byte 結果是本次 readback 的 `TEST_ENV_ONLY`，`host_authenticity_verified=false`。
- 未跑全量 pytest（避免長測試與非必要寫入風險）；只跑 3 個直接相關 extracted ZIP node，已足證 packaged tests 與 0.7 版本不一致，但不能外推其他 runtime regression。
- 未重新取得舊 `5419…` tree 的原始 cache 檔案；只能以微重構報告與其原始 JSON evidence 當歷史 snapshot。
- mtime／CreationTimeUTC 只作時序佐證；主要因果由原始碼、git diff/status/tag、AES.lock 與實跑測試支撐。
- 未評估 Owner 真意、未替 Main 做全稱最終判決；T06 需與 history-intent、compiler/fde-chain 交叉整合。

## 8. 最小修補與交接（本次未執行）

| 優先 | 建議 | 驗收／readback |
|---|---|---|
| P0 | 由 CKRS owner 決定 0.7.0 是 local-only 還是正式版本；若保留 0.7.0，先在 `AES-CKRS` 建 branch 提交現有 2 檔 patch，補齊 runtime `__version__`、tests、README/VERSION/AGENTS/release notes/changelog；若不做，撤回 AES v1 對 0.7.0 的宣稱與升級包 0.7 ZIP。 | clean checkout commit；`git show` diff；`test_c01`/handoff tests 不再斷言 0.6.0 |
| P0 | 以 CKRS 自己的 packager／release 流程重產 ZIP：對外 manifest 不含 tests（或明示政策），產 package manifest/report、release receipt、pytest receipt、install probe、rollback、remote readback；在 clean commit/tag 上重跑 direct/full tests。 | `v0.7.0` tag → commit/tree → ZIP SHA → extracted tree；所有 receipt 綁同一 commit/tree |
| P0 | 修 AES binding：`binding_v1` 改用 `ckrs_tree_digest()` 並比對 profile `ckrs_plugin_tree_sha256`；移除／實讀 `source_version`；cache_dir 不硬編舊 `ckrs-local`；`verify_version_matrix` 驗 manifest SHA、tag/commit、dist/zip/cache 一致性；新增 wrong-tree／wrong-manifest／wrong-source-version 負測。 | `check_live_bindings` 負測必須拒絕；doctor 在正確 root 下執行 v1 binding；review 摘要與原件一致 |
| P1 | 對齊 `AES.lock.json` CKRS 區塊（actual release commit/tree、release_tag、plugin_manifest_sha256 `d9a9…` 或新值、mounted tree/version）；若 lock 的 `source_commit` 本來就是 baseline 欄位，另加 `release_commit`，避免混稱。 | `git rev-parse` source/release/tag 全 resolve；manifest hash 實算等於鎖定值 |
| P1 | 更新 CKRS `PIN_REGISTRY` 登錄新 tree 與 release evidence（若正式 0.7）；更新 `tree-pin-verify` 測試與 capabilities basis；保留歷史 v0.6.0 tag/ZIP/old cache，不改寫。 | `tree-pin-verify --expected 25df…` `registry_known=true`；history tags/bytes 不變 |
| P1 | 重建 local marketplace → 以官方 `codex plugin` 流程重新安裝 → fresh readback 三方 hash；T01 baseline 若需 `v1_live_bindings`，改用 AES repo root 或修 doctor 讓 runtime root 也能定位 split workspace。 | cache dir created fresh；CLI `version`、ZIP extraction、profile、lock、doctor 全部同樹同 commit |

**交接 Main T06 的一句話**：CKRS 的 `0.7.0` 在目前本地檔案層級「真的對齊」AES 的 `25df…` pin，並被正式掛載；但它是未提交、未 tag、未測試通過、未經 CKRS release receipt，且 diff 僅版本白名單的 WIP，ZIP 由 AES v1 build 腳本產生；不可把 `VERIFIED_READBACK` / `binding PASS` 當成獨立實質升級或發布血緣證明。後續由 T06 與歷史原意／compiler-fde lane 交叉判全稱結論。

## 9. 主要 raw 證據索引

所有檔案在 `research/aes-ckrs-loop-rca-2026-12-24/lanes/ckrs-chain/evidence/`；完整 file/hash 清單見 `raw-index.json`。

| 證據 | 內容 |
|---|---|
| `git/01_head_branch_status.txt`～`09_untracked_all.txt` | HEAD、branch、status v2、log、tags、remotes（空）、untracked |
| `git/10_diff_stat.txt`～`17_commits_after_v060_all_refs.txt` | 精確 diff、name/numstat、`git diff --check`（exit 2，CRLF 提醒）、v060..range 空 |
| `git/18_git_archive_v060.txt`、`v060-git-archive.tar` | 唯讀 `git archive` 擷取 v0.6.0 tree 至 lane，作 byte 對照 |
| `git/19_staged_diff_stat.txt`～`31_head_plugin_version.txt` | staged 空；v0.7 tag 缺失；source commit/tree／HEAD 反查 |
| `evidence/artifact-analysis.json`、`evidence/files/artifact_analysis_run.txt` | dist/zip/cache/v060 的 63 檔逐檔比對、tree 演算法結果、ZIP metadata、copies、mtime |
| `files/mount-timestamps.txt` | cache／marketplace／zip／lock／profile／舊報告 UTC 時序 |
| `files/rg-070-aes-ckrs.txt` | repo 內 `0.7.0|25df` 只 2 檔 3 行 |
| `cli/dist__version.txt`、`cache-v100-070__version.txt`、`cache-ckrslocal-060__version.txt` | 三個 root 的 `ckrs.py version` exit 0 原文 |
| `cli/*__capabilities.txt`、`*__plugins.txt`、`cli/normalized-diff.json` | 0.6 vs 0.7 能力／命令等價；僅 version 不同 |
| `cli/dist__tree-pin-verify-25df.txt` | full 25df match 但 `registry_known=false` |
| `aes-binding/01_aes_version.txt`、`02_aes_doctor.txt`、`04_aes_doctor_mounted_cache.txt` | AES v1 version、dist doctor、mounted cache doctor（exit 0） |
| `aes-binding/03_binding_v1_readback.txt` | `binding_v1` 實跑 matrix、720c vs 25df、cache path 缺失、v1 PASS |
| `aes-binding/05_lock_profile_crosscheck.json/.txt` | AES.lock 欄位 vs git/tag/actual 反查 |
| `aes-binding/06_binding_negative_probe.txt` | in-memory matrix tamper probes（digest/source_version 不被 verify 檢查） |
| `tests/zip-070-c01-layout-tests.txt`、`tests/zip-070-stale-tests.txt` | extracted 0.7 ZIP 的 3 個直接測試，3 failed；layout 說明 |
| `raw-index.json` | 上述 raw 檔案（不含 extracted trees）之 bytes/SHA-256 |

### 執行環境摘要

- 所有 CKRS CLI／AES CLI／Python／pytest 均在 `PYTHONDONTWRITEBYTECODE=1`、`PYTHONUTF8=1`、`python -B`、`TEMP=TMP` 指向 lane 下執行；pytest 使用 `-p no:cacheprovider`。
- Git 以 `GIT_OPTIONAL_LOCKS=0`、`--no-optional-locks --no-pager -c core.fsmonitor=false` 讀取；全程未 stage/commit/push。
- 未輸出任何 token／secret／credential；git remote 查詢回空，無 URL 正規化後外洩。
