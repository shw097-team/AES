# T05｜Blueprint Compiler 與 FDE Stack 內鏈升級實況報告

- 研究 lane：`compiler-fde-chain`
- 日期：2026-12-24
- 範圍：`AES-PA-ASES` 的 Compiler 0.5.0／FDE 0.4.0 宣告、repo HEAD／diff／tag／ZIP／file list、宿主舊新 cache 掛載、執行期來源，以及 AES v1.0.0 `binding_v1` 的驗證方式。
- 證據等級：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；本報告是 T05 lane 的局部讀回與套件級判定，供 Main 交叉比對，**不代替 Main 作全棧最終判決**。
- 寫域限制遵守：未修改任何 repo、tag、ZIP、git 狀態或歷史研究；所有新檔僅在本 lane。所有 Python 檢查與測試皆使用 `PYTHONDONTWRITEBYTECODE=1`、`PYTHONUTF8=1`、`TEMP/TMP=<lane>/evidence/tmp`，pytest 加 `-p no:cacheprovider`。

> **T07 snapshot correction（NB-01）：** 本 lane 的 baseline／`working_tree_changes` 是 T01 原始打包狀態；矩陣彙整稍晚，並行 session `01a2a379` 自 `01:26Z` 起已開始 child 補救，稍後 final status 因而多見 `build-plugins.py` 與新 `*_v1.py` 等未提交檔。文中「Compiler 僅 +6 行」「FDE 純重標」精確描述原始 packaged baseline；截至 `01:33Z` cutoff，所有補救仍未提交、無 child commit/tag/release，主判定不變。

## 0. Lane 摘要（供 Main 交叉比對）

| 套件 | AES v1.0.0 宣告 | 本次原物讀回 | 套件級判定（T05） |
|---|---:|---|---|
| Blueprint Compiler | `0.5.0` | PA main HEAD `cca5fbe` 的 committed/tagged 版本仍是 `0.4.0`；工作樹未提交地將 `plugin.json` 改 `0.5.0`、重封 ZIP（`44b57950…`），另有 `compiler.py` +6 行 SBB 文字投影 | **NARROW WIP；不是已證獨立 0.5.0 升級**。有真實但極窄的未提交 code delta，不是只有版本字串；但無 commit/tag/release/新測試，掛載 cache 只換 plugin.json |
| FDE Stack | `0.4.0` | PA main HEAD `cca5fbe` 的 committed/tagged 版本仍是 `0.2.0`；工作樹只有 `plugin.json` 改 `0.4.0` 與 ZIP 重封（`a51a2566…`），無 source/skill/reference/test diff | **僅 WIP/版本重標**。worktree 與掛載 cache 均未找到相對於 0.2.0 的實質 FDE 功能 delta |

共同重點：

1. PA repo 的 head 與兩個舊 tag 都停在 `cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7`（tree `d33b8ba5…`）；無任何 ref、tag 或可及/不可及 commit 晚於 `2026-12-21`。沒有 `0.5.0/0.4.0` 的獨立 release commit/tag/release receipt。
2. 兩套最新 ZIP 的 payload 相對 HEAD ZIP，**只有 `plugin.json` 內容不同**（版本字串＋換行）；其餘 skills/references bytes 全部相同。ZIP 由 `2026-12-23 23:29:50 +08:00` 的 time stamp 與 CRLF 可證，**不是**由 repo 的 `scripts/build-plugins.py`（仍寫死 0.4.0/0.2.0、固定 1980 時間、要求 LF）產生。
3. 兩個 worktree ZIP 的 `plugin.json` bytes 與相鄰 `plugin-dist/*/plugin.json` 也不一致：ZIP/新 cache 為 CRLF（Compiler 983 B／FDE 1054 B），`plugin-dist` 目錄為 LF（961 B／1032 B）；JSON 語意相同，但 bytes 不同。既有 PA 測試 `test_plugin_payload_is_lf_normalized` 因此失敗（目標測試 42 passed, 1 failed）。
4. 新 cache `aes-fullstack-v100` 的 Compiler 0.5.0／FDE 0.4.0 只是 8／10 個 plugin.json＋skills＋references 檔，沒有 `src/scripts/tests/runtime`，且與 `codex-local-plugins/fullstack-v100` 完全相同；與舊 cache `pa-ases-aes-local` 相比，**只有 plugin.json 不同**。兩者的 skills/references 全數 byte-identical，無新能力掛載證據。
5. 執行期上，預設 Python 找不到 `pa_ases` 或 `aes`（無 installed distribution metadata、無 console entrypoint）；`python -m pa_ases --version` 需手動設 `PYTHONPATH=AES-PA-ASES/src` 才回 `pa-ases 0.1.0`。所以 plugin 封裝的 skills 文字雖要求 `python -m pa_ases ...`，宿主不能靠掛載的 plugin bytes 直接取得內鏈 runtime。
6. AES `binding_v1` live readback 目前回 `PASS / errors=[]`（含 `require_release_zip=True`），但這是**窄而弱的驗證**：只核 manifest/ZIP 內的版本字串與特定舊 cache 路徑，加上「某個 PA repo source 檔存在」；不驗獨立 commit/tag/release/runtime 打包，也不核 lock 的 ZIP SHA／dist-vs-archive bytes。實況中 dist 與 ZIP 的 `plugin.json` bytes 已不同仍 PASS；in-memory 把 tree/archive/runtime SHA 與 runtime path 改壞也仍 PASS。
7. AES `core/AES.lock.json` 現已把 plugin_zip_sha256 更新成本次未提交的新 ZIP（`44b57950…`／`a51a2566…`），但 `source_commit` 仍是 `8a9493e3…`（tree `54b886d6…`，Dec 12 baseline），不是 PA 實際 HEAD `cca5fbe`（tree `d33b8ba5…`）。AES `gpt-upgrade-2026-12-23-v100` 的兩個 PA ZIP 與 PA 工作樹 ZIP 相同，來源是 AES `build_release_v1.py` 直接 `shutil.copy2`，不是 PA 獨立 release。

## 1. 共同基線、時序與 repo 狀態

### 1.1 AES-PA-ASES

- `HEAD = cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7`；`HEAD^{tree} = d33b8ba5b28b947fdf6693e4c3676ef367776d10`；branch `main`；`git remote -v` 空（無可核遠端 release/tag）。
- 兩個 annotated plugin tag 均在相同 commit：`pa-ases-blueprint-compiler-v0.4.0`、`pa-ases-fde-stack-v0.2.0`；HEAD 訊息為 `release: PA-ASES plugins 0.4.0/0.2.0 R2-P8 OIRP/SBB/RCA runtime`。
- Staged changes：0。Unstaged（皆為既存修改，本次未動）：
  - `M plugin-dist/pa-ases-blueprint-compiler.zip`
  - `M plugin-dist/pa-ases-blueprint-compiler/plugin.json`
  - `M plugin-dist/pa-ases-fde-stack.zip`
  - `M plugin-dist/pa-ases-fde-stack/plugin.json`
  - `M src/pa_ases/compiler.py`
- `git log --all --since=2026-12-21T19:39:02+08:00`：0 commits；最高 ref 建立時間 `2026-12-21T19:39:09+08:00`。
- `git fsck --no-reflogs --unreachable`：107 個 unreachable commits，最新日期 `2026-12-12T15:37:31+08:00`，無更晚候選；`git log --all --grep=0.5.0` 僅命中 2026-12-09 無關產品史 commit `aa78b6a8…`。
- 基底版本：`pyproject.toml` 與 `src/pa_ases/__init__.py` 均 `0.1.0`；core `core/2026.12.07-r1`；CLI（設 source PYTHONPATH）`pa-ases 0.1.0`。這些不是 plugin semver。

Raw：`evidence/git-head.txt`、`git-status.txt`、`git-diff-full.patch`、`git-provenance-search.txt`、`git-provenance-search-2.txt`、`git-unreachable-commits-summary.txt`、`git-fsck-reflog.txt`、`post-check-git-status.txt`。

### 1.2 隨時間變化的關鍵

- `src/pa_ases/compiler.py` 的 +6 行在 2026-12-22 已存在（mtime `2026-12-22T10:37:33Z`），也是 2026-12-23 BC/FDE R0 報告所見的 dirty。
- 但 2026-12-23 先前 R0 報告當時的 `plugin-dist` 仍是 0.4.0/0.2.0、ZIP 仍是 `65202dec…`/`8df9acbd…`，AES lock 也仍 pin 舊 SHAs；**在報告之後的本輪讀回已出現後續 WIP**：
  - `2026-12-23T15:29:50-51Z`：`codex-local-plugins/fullstack-v100`、`aes-fullstack-v100` 新 cache 與兩支新 ZIP（`44b57950…`/`a51a2566…`）出現；
  - `2026-12-23T16:00:29Z`：AES `core/AES.lock.json`／`aes-joint.json` 更新為新 ZIP SHAs 與 0.5.0/0.4.0；
  - `2026-12-24T00:41:02Z`：PA `plugin-dist/*/plugin.json` 兩個目錄檔轉為 LF（961/1032 B），與 ZIP/new cache 的 CRLF bytes 分叉。
  - mtime 僅輔助時序，判定以 git diff、檔案 SHA-256、ZIP 成員與 cache 逐檔比對為準。
- AES repo 讀回：branch `research/aes-v1.0.0-fullstack-2026-12-23`、HEAD `328e0e740a8ac20703828b97663ed23c6776b180`、tree `5810d563…`、工作樹 clean；AES version `1.0.0` / AMBP `2026.12.23-r14`；本地 refs 未見 `v1.0.0` tag（只有舊 `v0.11.0`）。此為背景，不作為 T05 的全稱結論。

Raw：`evidence/aes-repo-git-overview.txt`、`evidence/artifact-mtimes.txt`。

## 2. Blueprint Compiler 0.5.0

### 2.1 宣告與 repo 實物

- AES 宣告：`AES/core/profiles/aes-joint.json:12`、`AES/core/AES.lock.json:57`、`AES/AGENTS.md:13`、`AES/gpt-upgrade-2026-12-23-v100/README.md` 皆稱 Blueprint Compiler `0.5.0`。
- PA committed 實物：HEAD `cca5fbe` 的 `plugin-dist/pa-ases-blueprint-compiler/plugin.json` 仍為 `0.4.0`；ZIP `65202dec010823a94029866d77299469b9fac894e7e0c6a5afbb2b072c3d2c02`（8092 B）；tag `pa-ases-blueprint-compiler-v0.4.0` 指向同一 commit。
- Worktree 實物：`plugin-dist/pa-ases-blueprint-compiler/plugin.json` 為 `0.5.0`（LF 961 B, SHA `00421303…`）；ZIP 為 `44b57950f7ec9c6700c88c93bd1208c586a547366ceaf128034ab7117e239f8f`（8095 B）；**皆未提交**。

### 2.2 支持「有實質 content」的證據（但範圍與層級有限）

1. **歷史 0.4.0 本身有實質內容**：`cca5fbe` 的 commit stat 顯示 40 files changed、3666 insertions；包含 `src/pa_ases/oirp.py`（+764）、`sbb.py`（+442）、`rca.py`（+551）、`gate.py`、`assure.py`、`deliver.py` 等與 `tests/test_oirp.py`、`test_sbb.py`、`test_rca.py`、`test_r2_p8_strict_gate_assure_deliver.py`。歷史 release receipt 記錄 750 passed/1 skipped（`delivery/RELEASE-2026-12-21-R2P8.md:3-6`）。這證明 **0.4.0/0.2.0 曾是實作級升級**，但不能移動到 0.5.0/0.4.0。
2. **Worktree 的 +6 行不是空字串**：`src/pa_ases/compiler.py:118-123` 在 `_pack04()` 中過濾 `sources['contracts']` 的 `name` 是否以 `SBB_DECISION:` 開頭，則在 PACK04 追加：
   - 標題 `## SBB decision consumption（PACK03→PACK04 投影）`
   - 每個符合項一行 `- \`{name}\`：{rule}`。
   直接 probe 顯示當輸入 `SBB_DECISION:tool-alpha` 時，PACK03 與 PACK04 都會出現該 name/rule，非前綴的 `OTHER_CONTRACT` 不出現在 PACK04（`evidence/compiler-dirty-sbb-projection-probe.txt`）。因此它不是「完全只改 plugin.json 版本字串」。
3. **範圍限制**：此 delta 是跨 PACK03→PACK04 的文字重複投影；沒有 decision_id/version/digest/state schema，沒有 SBB ledger/qualification 驗證，沒有 FDE TRC 或雙 consumer digest readback，也沒有新增測試（`tests/` 無 `SBB_DECISION` 命中）。它改變 bundle digest 的輸入文字，但不構成完整的 SBB 雙消費實作。

### 2.3 窄化、WIP 或版本字串證據

- `git diff --name-status` 對 Compiler 只有三個檔：ZIP、`plugin.json`、`src/pa_ases/compiler.py`。`plugin.json` 只改 version `0.4.0 → 0.5.0`；compiler +6 行；無 staged、無新 commit、無新 tag、無新 release receipt。
- **Docs／builder 未同步**：PA `AGENTS.md:36`、`README.md:29-30`、`QUALIFICATION-STATUS.md`、`delivery/RELEASE-2026-12-21-R2P8.md` 仍寫 0.4.0/0.2.0；`scripts/build-plugins.py:28` 仍 `version: "0.4.0"`，FDE 常數仍 `0.2.0`，且 builder 固定 ZIP time `1980-01-01`。目前 ZIP 成員 timestamp 是 `2026-12-23 23:29:50`，不是 builder 產物。
- **ZIP 與 plugin-dist bytes 不一致**：ZIP 內 `pa-ases-blueprint-compiler/plugin.json` 983 B、22 組 CRLF、SHA `2b1924adc40a8bd34e3ff05cf0723f1ee062f4fe102c264cd85d4f1ecc6c0fd6`；相鄰 `plugin-dist/.../plugin.json` 961 B 全 LF、SHA `004213039a1a68df797b56ccf9c3e4cd1c171dad7f45b6ce7f3c8a53a71bda16`。JSON 物件相同，bytes 不同。ZIP 的其餘 7 個成員與 plugin-dist 相同 bytes。
- **ZIP 對 HEAD ZIP**：payload 只有 `plugin.json` 不同（版本字串與 LF→CRLF），另外 7 個檔案 bytes 相同；ZIP bytes 差 3 B（8092→8095），但成員時間戳/壓縮 layout 也已改變。
- **ZIP file list（8 成員）**：`plugin.json`（983 B, `2b1924…`）、`references/authority.md`（277, `5e25da…`）、`references/manifest.json`（678, `151eae…`）、`references/qualification.md`（729, `f40374…`）、`skills/blueprint-compile/agents/openai.yaml`（45, `c9cc7c…`）、`skills/blueprint-compile/SKILL.md`（4802, `78c501…`）、`skills/comparative-evaluation/SKILL.md`（1454, `fbe48b…`）、`skills/owner-intent-reconstruct/SKILL.md`（1877, `26da63…`）。完整 list 見 `evidence/plugin_artifacts.json`。
- **發佈面**：無 0.5.0 的 independent commit/tag/release receipt；AES gpt-upgrade 的 `pa-ases-blueprint-compiler-0.5.0.zip` 與 PA worktree ZIP SHA 相同，但 `build_release_v1.py:109-110` 只是直接 copy PA worktree ZIP，非獨立建置/驗收。
- **掛載面**：舊 cache `pa-ases-aes-local/pa-ases-blueprint-compiler/0.4.0` 8 檔，tree digest（本 lane 定義）`e3c26dec…`；其 `plugin.json` SHA `8ed40b36…` 與 HEAD ZIP 成員相同。新 cache `aes-fullstack-v100/pa-ases-blueprint-compiler/0.5.0` 8 檔，tree digest `a255bc48…`；與舊 cache **唯一差異是 plugin.json**（版本＋LF→CRLF）；與 plugin-dist 也只差 plugin.json 的換行 bytes；與 `codex-local-plugins/fullstack-v100` 完全相同。無 `src/scripts/tests/runtime`。
- **執行期面**：plugin 只帶 skills/references；`blueprint-compile/SKILL.md` 提供 `python -m pa_ases compile|revise`，`owner-intent-reconstruct/SKILL.md` 指向 `pa_ases.oirp`/`pa_ases.compiler` CLI，`comparative-evaluation/SKILL.md` 指向 `aes cee ...`；但新 cache 228 檔中無任何 `pa_ases` Python 檔，預設 Python 也無法 import `pa_ases`。0.5.0 不是新的 runtime 套件。

### 2.4 Compiler RCA（局部）

- **現象**：AES profile/lock/ZIP label 為 0.5.0，PA repo/tag/HEAD 實際 committed 為 0.4.0；worktree 有未提交的 0.5.0 manifest/ZIP + 6 行 code projection；新 cache 只改 metadata。
- **直接原因（本地已證）**：版本推進由未提交的 manifest 字串、ZIP 重封與 AES-side pin/copy 合成；repo 的正式 builder、release receipt、commit/tag、docs 未更新。
- **促成因素（已證／假設）**：AES v1.0.0 的 binding/doctor 主要看版本欄位與現有 source 路徑，不以 PA 獨立 commit/release/runtime packaging 為 gate；AES lock 的 `source_commit` 仍停舊 baseline，但 `plugin_zip_sha256` 已指向 WIP ZIP，形成「舊 source pin + 新未提交 bytes」並存；host 有新舊 marketplace cache 並存，舊 cache 仍在，新 cache 從本地複製 marketplace 源生成。
- **根因成熟度**：屬本地可重現的 provenance/流程落差（OBSERVED）；是否為 Owner 授權的 WIP 或遺漏，需 Main/CR 再判，本 lane 不推定惡意或全稱意圖。
- **反證**：不能說 Compiler 完全沒有新程式碼（+6 行實際行為存在）；不能說 0.4.0 歷史上沒有實質內容（HEAD 有 3666 行 insertion 與舊測試 receipt）；也不能排除其他未掛載/未列出的外部 artifact，因 PA repo 無 remote 可查。

### 2.5 最小修補方向（不在此施工）

1. 先停止以 dirty tree 作 canonical／release baseline：保留 diff 證據；由 Owner CR 決定回退或走 feature branch 提交，先釘 source_commit/tree、plugin version、ZIP SHA、runtime tree、AES consumer binding 六欄一致。
2. 若保留 0.5.0，先同步 `scripts/build-plugins.py` 版本與打包流程，確保 ZIP 由 `plugin-dist` 目錄以 LF、固定時間、可重現方式重建；修正 ZIP vs 目錄的 CRLF bytes 不一致，再補 SBB 投影正反例（decision ID/digest/unknown state/未 qualify/TRC readback）與完整 regression raw，最後才有 release commit/tag/receipt。
3. 若 0.5.0 的意圖包含 comparative-evaluation/AMBP/SBB 等升級，需把真正功能落在具備可執行入口的實作與測試；只增加 version 字串、skills 或文字投影不足以宣稱獨立升級。
4. 修補 AES `binding_v1`：驗 PA `git HEAD/tree/clean` 與 lock `source_commit`；驗 ZIP 與 dist 逐檔 bytes、lock `plugin_zip_sha256`、archive SHA；驗 packaged runtime 或明示 skills-only；改用實際 `aes-fullstack-v100` cache 路徑並在 metadata-only 時 fail/label；不得用 `runtime_source` 單檔存在即當 LIVE_RUNTIME_SOURCE。

## 3. FDE Stack 0.4.0

### 3.1 宣告與 repo 實物

- AES 宣告：`AES/core/profiles/aes-joint.json:13`、`AES/core/AES.lock.json:58`、`AES/AGENTS.md:13`、gpt-upgrade README 皆稱 FDE Stack `0.4.0`。
- PA committed 實物：HEAD `cca5fbe` 的 `plugin-dist/pa-ases-fde-stack/plugin.json` 仍 `0.2.0`；ZIP `8df9acbd03c121294c5c2f0a6ee33880c3b9ba5302d19a3fbdfb5395c7579dc4`（10290 B）；tag `pa-ases-fde-stack-v0.2.0` 指向同一 commit。
- Worktree 實物：`plugin.json` 改 `0.4.0`（LF 1032 B, SHA `bcd9bfcb…`）；ZIP `a51a2566f6e1ea027c501891e4402956ca4aba16b6e0e7f42ed40ae18a06b704`（10294 B）；未提交。

### 3.2 支持「FDE 曾有實質升級」的證據（但屬舊版）

- `cca5fbe` 的 0.2.0 release commit 確實有 FDE 類 runtime 實作：`rca.py`（551 行）、`sbb.py`（442 行）、`gate.py`/`assure.py`/`deliver.py` 修改，以及 `tests/test_rca.py`、`test_sbb.py`、`test_r2_p8_strict_gate_assure_deliver.py` 等；R2-P8 receipt 版本明確記為 `pa-ases-fde-stack 0.2.0`，ZIP SHA 為舊 `8df9acbd…`。
- 本次 targeted 舊功能測試中 `tests/test_sbb.py`、`tests/test_rca.py` 等通過；這只支持 **舊 committed 0.2.0 源碼功能**，不能支持 0.4.0。
- AES 主體有 `AES/src/aes/fde_v1.py`（`validate_rca`、`nine_gate_receipt`）及 v1 tests；但它 import 的只有 `aes.control_ledger`，不含 `pa_ases`，屬 AES 主體新增模組，不是 FDE plugin source/ZIP/Skill。

### 3.3 僅 WIP／版本重標證據

- `git diff --name-status` 對 FDE 只有：`plugin-dist/pa-ases-fde-stack.zip`、`plugin-dist/pa-ases-fde-stack/plugin.json`；**0 個 source/skill/reference/test 檔變更**。FDE worktree 相對 HEAD 的 ZIP payload 亦只有 `plugin.json` 不同（`0.2.0→0.4.0`、LF→CRLF）；五個 skills 與四個 references bytes 全部與 HEAD/舊 cache 相同。
- ZIP 與 plugin-dist bytes 不一致：ZIP 內 `pa-ases-fde-stack/plugin.json` 1054 B、22 組 CRLF、SHA `a34b80b0bb6d630a18b47a70f0ace8e8f92f6b84faa7e68e3585484a1dcfa84a`；相鄰目錄檔 1032 B、全 LF、SHA `bcd9bfcb…`。其餘 9 個成員 bytes 相同。
- ZIP file list（10 成員）：`plugin.json`（1054, `a34b80…`）、`references/authority.md`（277, `5e25da…`）、`references/effects.md`（677, `bfa4f0…`）、`references/manifest.json`（678, `151eae…`）、`references/qualification.md`（729, `f40374…`）、`skills/fde-assure/SKILL.md`（1794, `a08825…`）、`skills/fde-deliver/SKILL.md`（2391, `b4a56a…`）、`skills/fde-execute/SKILL.md`（2487, `c5096d…`）、`skills/fde-rca/SKILL.md`（1794, `756fe1…`）、`skills/fde-sbb/SKILL.md`（1717, `cede76…`）。完整 list 見 `evidence/plugin_artifacts.json`。
- **舊版 docs/builder/release 全未更新**：PA AGENTS/README/QUALIFICATION、`delivery/RELEASE-2026-12-21-R2P8.md` 仍 FDE 0.2.0；`scripts/build-plugins.py:41` 仍 `version: "0.2.0"`；無 0.4.0 commit/tag/release receipt。AES gpt-upgrade 的 `pa-ases-fde-stack-0.4.0.zip` 只是 copy 同一個 worktree ZIP（SHA `a51a2566…`）。
- **掛載面**：舊 cache `pa-ases-aes-local/pa-ases-fde-stack/0.2.0` 10 檔，tree digest `6931c0b0…`，plugin.json `0fabd6fc…` 與 HEAD ZIP 成員相同；新 cache `aes-fullstack-v100/pa-ases-fde-stack/0.4.0` 10 檔，tree digest `7f11a047…`，與舊 cache **唯一差異 plugin.json**（版本＋LF→CRLF）；與 plugin-dist 也只差 plugin.json bytes；與 `codex-local-plugins/fullstack-v100` 完全相同；無 `src/scripts/tests/runtime`。
- **執行期面**：FDE plugin 只帶 5 個 skills、4 個 references 與 plugin.json；skills 的 `python -m pa_ases assure-run/...`、`execute`、`deliver`、`rca-record` 指令及 `pa_ases.sbb` API 都要 repo `src/pa_ases` 或安裝版才存在。預設 Python 無 `pa_ases`，預設 `python -m pa_ases` exit 1；手動 `PYTHONPATH=AES-PA-ASES/src` 才會 import 至該 repo 的 `src/pa_ases`（產品版本仍是 0.1.0）。新 cache 全樹無 `pa_ases` Python 模組。
- `AES/src/aes/binding_v1.py:214` 把 `src/pa_ases/deliver.py` 當 FDE `runtime_source`，但其 SHA `16ca1d56…` 與 HEAD 完全相同，且不在 FDE ZIP/cache 中；這只證明有一份未改的 PA 主體檔存在，不證明 FDE 0.4.0 有實作。

### 3.4 FDE RCA（局部）

- **現象**：AES 標示 FDE 0.4.0，PA repo/tag/HEAD 及 release receipt 仍是 0.2.0；worktree 與 cache 只把版本欄位改成 0.4.0 並重封 ZIP。
- **直接原因（已證）**：FDE 沒有對應的 0.4.0 source/test/commit/tag/release 變更；只有未提交的 `plugin.json` 與 ZIP bytes，新 cache 僅為 marketplace 源的副本。
- **促成因素（已證／假設）**：AES 主體新增 `fde_v1.py` 與 v1 tests，容易在「AES 改很多」的敘事下被誤認為 FDE plugin 也升級；`binding_v1` 只檢版本欄位與既有 `deliver.py` 存在，未檢原始碼差異、commit、release 或 packaged runtime；AES lock 舊 source commit 與新 WIP ZIP pin 並存。
- **根因成熟度**：本地 version-relabel-only 為 OBSERVED；是否為有意預留的 placeholder 或後續施工未完成屬 HYPOTHESIS，需 Main 交叉 T02/T03 意圖與 session 再判。
- **反證／限制**：FDE 歷史上 0.2.0 有真實 runtime 與 tests；不能說 FDE 整個產品沒有功能。也不排除其他未列出的外部/遠端 0.4.0 source（本地 PA repo 無 remote 可查）；但本次指定 repo、cache、ZIP、AES 證據中不存在。

### 3.5 最小修補方向（不在此施工）

1. 不要再把 FDE 0.4.0 掛成僅 plugin.json 的 relabel；Owner CR 先決定要回退 label 至 0.2.0，或按正式版本流程於 PA repo 新增真正的 FDE 功能 delta（例如 typed RCA routing、A1/A2 parser、SBB→TRC、exact-set/install/rollback 等）與對應 tests/Skills。
2. 以正式 builder 重建 FDE plugin-dist 與 ZIP 並確保 LF、ZIP vs 目錄一致、hash 紀錄、新版 release receipt；保留舊 0.2.0 ZIP bytes，不覆寫歷史 tag。
3. 在 `binding_v1` 將 FDE `runtime_source` 從「單一未改 `deliver.py` 存在」提升為版本化的實作/tree/commit + packaged runtime 檢查；新增 `fde_v1` 僅能記在 AES 主體能力，不得計入 FDE plugin 升級。
4. 以 fresh tests / real entry / host cache readback 證明新版 dependency chain，否則維持 `UNVERIFIED/HOLD`，不要以 AES install probe（只裝 AES 1.0.0）代替 FDE 安裝驗證。

## 4. 宿主 cache 與 AES binding_v1 交叉驗核

### 4.1 掛載對照

| 對象 | Compiler | FDE | 是否有 runtime |
|---|---:|---:|---|
| 舊宿主 cache `pa-ases-aes-local` | 0.4.0（8 檔） | 0.2.0（10 檔） | 否（僅 plugin.json/skills/references） |
| 新宿主 cache `aes-fullstack-v100` | 0.5.0（8 檔） | 0.4.0（10 檔） | 否 |
| `codex-local-plugins/fullstack-v100` 源 | 0.5.0（與新 cache 全同） | 0.4.0（與新 cache 全同） | 否 |
| PA `plugin-dist` 目錄（worktree） | 0.5.0（LF；8 檔） | 0.4.0（LF；10 檔） | 否；repo `src/pa_ases` 另在套件外 |
| PA worktree ZIP | 0.5.0（CRLF plugin.json；8095 B） | 0.4.0（CRLF；10294 B） | 否 |
| HEAD committed/tag ZIP | 0.4.0（8092 B, `65202dec…`） | 0.2.0（10290 B, `8df9acbd…`） | 否 |

- 樹摘要（本 lane 演算法：檔案依 relative path 小寫排序，對 `path\0bytes\0sha256\n` 串接後 SHA-256）：Compiler dist `1e5fee08…` vs new cache `a255bc48…`，兩者僅 `plugin.json` 不同；FDE dist `bb6aa966…` vs new cache `7f11a047…`，僅 `plugin.json` 不同。完整每檔 SHA 與 ZIP 成員見 `evidence/plugin_artifacts.json`。
- `binding_v1` 內硬編碼的舊路徑 `C:/Users/user/.codex/plugins/cache/created-by-me-remote/pa-ases-...` 目前不存在（該根目錄已無 PA-ASES plugin；只剩 storyforge-profile 等）。因此 binding 讀到的 `cache_version=""`、`cache_tree_sha256=""`、`cache_is_metadata_only=false`，不能反映實際 `aes-fullstack-v100` 或 `pa-ases-aes-local` 的 metadata-only 狀態。

### 4.2 `binding_v1` 實際行為

- Live readback（本 lane 實跑，`PYTHONPATH=AES/src`）：
  - plain：`status=PASS`, `ok=true`, `errors=[]`；
  - `require_release_zip=True`：`PASS`, `errors=[]`；
  - Compiler：declared/dist/archive=`0.5.0`、`source_version="0.1.0"`、runtime_source=`AES-PA-ASES/src/pa_ases/compiler.py`（SHA `a17f9553…`，dirty）、cache_dir=不存在的 `created-by-me-remote/.../0.5.0`、artifact_kind=`LIVE_RUNTIME_SOURCE`、errors=[]；
  - FDE：declared/dist/archive=`0.4.0`、`source_version="0.1.0"`、runtime_source=`AES-PA-ASES/src/pa_ases/deliver.py`（SHA `16ca1d56…`）、cache_dir=不存在的 `created-by-me-remote/.../0.4.0`、artifact_kind=`LIVE_RUNTIME_SOURCE`、errors=[]。
- 原始碼事實：
  - `binding_v1.py:102-163` 只讀 dist `plugin.json` 的 `version`、archive 內 `*/plugin.json` 的 `version`、cache `plugin.json` 的 `version`；`dist_tree_sha256`、`archive_sha256`、`runtime_source_sha256` 只是記錄（沒有 expected digest 比對）。
  - `_plugin_entry` 的 `LABEL_MISMATCH`/`ARCHIVE_VERSION_MISMATCH`/`CACHE_VERSION_MISMATCH` 都只比版本字串；`RUNTIME_SOURCE_MISSING` 只查單一硬編碼 repo 檔存在，且 `CACHE_USED_AS_RUNTIME` 只防 runtime_source 位在 cache_dir 底下（實際 source 在 PA repo，永遠 false）。
  - `verify_version_matrix`（249-280）不檢查 lock 的 plugin_zip_sha256、不檢查 `source_version` 值、不檢查 git commit/tag/release receipt、不檢查 ZIP 與 dist bytes 一致、不檢查 runtime 是否被包進 plugin、不檢查實際 import/entrypoint。
- **反例（實物已成立）**：目前 Compiler/FDE dist `plugin.json` bytes 與 ZIP 成員 bytes 不同（LF vs CRLF），`binding_v1` 仍回 PASS；這直接推翻其 docstring 中「live plugin-dist manifest, source/runtime tree and packaged archive bytes must agree」的實作承諾。
- **in-memory negative probe**：把 matrix 的 `dist_tree_sha256`、`archive_sha256` 改為全 0、`runtime_source_sha256` 清空、runtime path 改不存在、`source_version`/`cache_version` 改 `9.9.9` 後，`verify_version_matrix` 仍回 `[]`；只有把 `dist_version` 改錯才回 `BINDING_MISMATCH:VERSION`。證明它只核版本欄位，不核 runtime/provenance hash 的真實性。
- `AES/evidence/v1` 本身未見獨立持久化的 `AES_V1_VERSION_MATRIX` JSON；只有 `AES/evidence/v1/review/fsar-raw.md:70` 引用 `binding_v1.check_live_bindings(...)=PASS`，以及 `AES/evidence/v1/delivery/install-probe.json`（僅安裝 AES 1.0.0 vs 0.11.0，不涵蓋 Compiler/FDE）。本 lane 的 live readback 已存於 `evidence/aes-binding-v1-live-readback.json`。
- AES `core/AES.lock.json:50-65`：`source_commit=8a9493e3…`（其 tree `54b886d6…` 與 lock `source_tree` 相符，但非 PA HEAD `cca5fbe`）、`product_version=0.1.0`、plugins `0.5.0/0.4.0`、plugin_zip_sha256=本次 worktree 新 ZIP `44b57950…/a51a2566…`。這是「舊 commit pin＋新未提交 ZIP pin」的 provenance 斷裂，binding 未對此報錯。
- `AES/src/aes/compiler_v1.py` 與 `fde_v1.py` 是 AES 主體新模組（只 import AES 內 `control_ledger`/`oirp_v1` 等），並未有 `pa_ases` import；不可把它們計為 Compiler/FDE 內鏈套件獨立升級的證據。

## 5. 歷史需求與既有研究報告反查（candidate claims → 原件）

| Candidate claim（來源） | 原件反查 | 本次狀態 |
|---|---|---|
| 2026-12-17 報告建議將 CKRS 比較評測契約抽成 `comparative-evaluation` skill 併入 Blueprint Compiler（來源報告 310-346），但明列「新 Skill 實際施工與測試 NOT_RUN」「新版 Compiler 實際效益 NOT_RUN」（1204,1290-1298） | 目前 0.5.0 工作樹未新增 CEE skill/code，只有既有 `comparative-evaluation` skill 與 6 行 SBB 文字投影；AES 主體有 `cee.py`/`cee_v1.py` 及 CLI，plugin cache skills 仍同舊版 | 屬研究建議，未落地成獨立 0.5.0 plugin 升級 |
| BC R0（2026-12-23）稱 PA repo `cca5fbe`、local plugin-dist 0.4.0/0.2.0、只 dirty `compiler.py`、AES labels 0.5.0/0.4.0、created-by-me-remote metadata-only（報告 17-20,95-102,155-160） | HEAD/tags/old ZIP 與 labels 全部確認；目前另多了 plugin.json x2/ZIP x2 未提交 WIP；AES.lock 現 pin 新 WIP ZIP SHAs；created-by-me-remote PA cache 已不在，新 `aes-fullstack-v100` cache 存在且等於 fullstack-v100 源 | 大部分確認，但屬報告後的狀態漂移；需以本次原件為準 |
| FDE R0（2026-12-23）稱 local FDE 0.2.0、無 0.4.0 source/tree/tests、mounted 0.4.0 metadata-only（報告 16-19,136-149,233,342） | 確認；新增的是未提交的 plugin.json 0.4.0 + ZIP；新 cache 0.4.0 與舊 0.2.0 只差 plugin.json，且 AES binding 以未改 `deliver.py` 單檔存在回 PASS | 確認並更精確化為 version-relabel-only |
| AES `evidence/v1/review/fsar-raw.md:70` 稱 live binding PASS、三 plugins consistent | 實跑確實 PASS；但原始碼顯示只檢版本欄位＋單一 source 檔存在，不檢 archive/dist bytes、commit/release/runtime；dist 與 ZIP bytes 不同仍 PASS | Claim 字面成立，但 scope 比 docstring/敘事窄，不可用來證明獨立升級 |
| 歷史藍圖/討論（`source/.../AES-PA-ASES FDE Stack_微重構升級藍圖.md:86,648`；`.../AES v1.0.0...討論.md:243-244,3197`）把 0.5.0/0.4.0 當 current baseline，但明說上游完整 source/tree/Host E2E 尚未取得/MISSING-PARTIAL | 本次確認 labels 存在，但指定 repo/cache 仍找不到 0.5.0/0.4.0 的完整獨立 source/tests/host E2E；兩者實為未提交 relabel/WIP | 歷史不確定性延續，未被文件宣告消除 |

## 6. 反證、限制與不確定性

1. **反證**：不能把本 lane 讀成「Compiler/FDE 過去沒有任何實質升級」；HEAD `cca5fbe` 的 0.4.0/0.2.0 版本確實含大量 OIRP/SBB/RCA/Assure/Deliver 程式與 750 passed/1 skipped 歷史 receipt。也不能說 Compiler 只有版本字串而完全沒有 code delta；其 +6 行文字投影是實際行為變更（只是未提交且極窄）。
2. **範圍限制**：PA repo `git remote -v` 為空，未做網路／GitHub 遠端查詢；AES repo 的遠端與 tag 也只讀本地 refs（本地未見 v1.0.0 tag）。若有未列在本 workspace 的外部候選 artifact，本 lane 未涵蓋。
3. **測試限制**：未重跑 PA 全套 750 tests（先前 receipt 是 2026-12-21 舊 commitments）。本次只跑直接相關 43 個 PA tests（42 pass, 1 fail）與 6 個 AES v1 binding/compiler/fde tests（all pass）；結果已保留 raw。另有 compiler +6 行 ad hoc probe，不是正式 test suite。
4. **宿主限制**：`host_authenticity_verified=false`；本次只查檔案系統 cache、ZIP、Python import/CLI 與 AES code，未實際啟動 Codex 宿主 session 以觀察 skill router 是否載入 0.5.0/0.4.0。Skills 仍可能作為純文字程序被宿主讀用，但不能因此推定其附帶的 `pa_ases` runtime/API 可用。
5. **時間點限制**：來源研究報告日期 2026-12-23 早於本次看到的部分 WIP 變更（plugin.json/ZIP/AES lock 更新）；報告只能作 candidate claim，不能取代本次原件讀回。mtime 只作輔助，最終以 git object/hash 與 ZIP/cache bytes 為準。
6. **不確定性**：沒有證據證明這些 worktree 改動由哪個 session／角色授權或是否計劃下一步提交；本 lane 只判 artifact/provenance 狀態為 `UNVERIFIED`／`WIP`，不替 Main 作意圖或全棧最終裁決。

## 7. 產物與 raw evidence 索引

- 主矩陣：`lanes/compiler-fde-chain/matrix.json`（T05_COMPILER_FDE_CHAIN_MATRIX；包含兩套件各列 declared/head/commits/diff/zip/file list/tests/release/mount/runtime/pin/determination/locators）。
- Git raw：`evidence/git-head.txt`、`git-status.txt`、`git-diff-full.patch`、`git-diff-stat.txt`、`git-diff-name-status.txt`、`git-tags.txt`、`git-log-40.txt`、`git-provenance-search*.txt`、`git-unreachable-commits-summary.txt`、`git-fsck-reflog.txt`、`post-check-git-status.txt`。
- ZIP／cache raw：`evidence/plugin_artifacts.json`（完整 ZIP 成員、dist/new/old cache 每檔 SHA 與比較）、`plugin-json-line-endings.json`、`plugin-artifact-analysis-stdout.txt`、`host-plugin-cache-inventory.json`。
- Runtime raw：`evidence/runtime-probe-raw.txt`、`runtime-probe-from-repo-root-no-pythonpath.txt`、`compiler-dirty-sbb-projection-probe.txt`。
- Tests raw：`evidence/pytest-targeted-compiler-fde-raw.txt`（exit 1；42 passed, 1 failed）、`pytest-aes-binding-compiler-fde-targeted-raw.txt`（exit 0；6 passed）。
- AES binding raw：`evidence/aes-binding-v1-live-readback.json`、`aes-binding-v1-live-readback-stdout.txt`、`aes-binding-v1-negative-probe.json`、`aes-binding-v1-negative-probe-stdout.txt`、`aes-repo-git-overview.txt`。
- 重建腳本：`evidence/inspect_plugin_artifacts.py`、`evidence/build_t05_matrix.py`（皆只寫本 lane）。
