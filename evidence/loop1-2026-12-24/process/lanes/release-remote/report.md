# L4 release-remote — 營運／交付／遠端一致性審查

## 1. 精簡結論

**結論：不通過；確認 blocking = 5（P0 3、P1 2）。**

- 三 repo 本地工作樹皆 clean，AES／CKRS／PA 的 commit、tree、tag 與本地記錄一致；AES 遠端 `main`、annotated tag `v1.0.0`、GitHub Release `495509899` 與 18 assets 已 fresh 遠端讀回並逐檔下載重算 SHA-256，全部對齊。
- AES/CKRS/PA 四插件封裝 ZIP、GPT 四插件包、兩個本地 `codex-local-plugins` 目錄，以及掛載 cache `aes-current-v100-20261224` 均與 release bytes 對齊。
- 但掛載 cache 同時存在同版本名義的舊內容 `aes-fullstack-v100`（AES 1.0.0 缺 `child_runtime.py`、CKRS 0.7.0 缺 `knowledge_v1.py`，PA plugin 多檔漂移），且舊版 cache 也在 skill roots 中；不能視為已清理或唯一版本。
- `python -B -m aes loop status` fresh 重現 **FAIL_CLOSED**，唯一 error 為 `FSOC:ANCHOR:ANCHOR_EVIDENCE_MISMATCH:evidence/v1/delivery/remote-readback.json`。根因已定位：`trust-store/r14-anchor.json` 的 evidence pin 仍是 parent commit 的 450-byte readback（`663d1d…`），HEAD `6d38d96` 已把該檔更新為 4,356-byte readback（`6a9e01…`），但未重建 anchor。
- PA Blueprint Compiler 0.5.0 ZIP 只有 8 個 skills/reference 檔、FDE Stack 0.4.0 ZIP 只有 10 個，**都沒有任何 PA `src/pa_ases` canonical runtime**；與 AES thin-adapter/已安裝 owner runtime 宣稱不一致（PLAN D2 指定的 P0 類型）。
- `DELIVERY-MANIFEST.json` 1336/1336 fresh verify PASS，但它在 `excluded` 明確排除了 `remote-readback.json`，所以 manifest 綠燈不能掩蓋 anchor mismatch。
- 本次未重新執行 install/readback/LKG drill、三 repo 全量 pytest 或 toolchain 8/8 資格重跑；只檢查到既有收據欄位與 `loop status` 的 structural `trc=true`。Remote readback 則已可獨立重驗並 PASS。

> 邊界：本 lane 僅唯讀；只寫入本 lane。所有本地證據仍為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。本次未修補任何檔案、repo、tag、Release 或宿主 cache。

---

## 2. 發現清單（P0 / P1 / Advisory）

### P0

#### L4-P0-01 — `aes loop status` FAIL_CLOSED：external anchor evidence pin 過期，導致完整交付宣告失效

**確認事實／raw**

```text
python -B -m aes loop status --root C:\Projects\Agent_Workspace\AES_Workspace\AES
exit=1
{
  "ok": false,
  "status": "FAIL_CLOSED",
  "checks": {"dop": true, "rcc": true, "trc": true, "jit": true, "edl": true, "fsoc": false},
  "errors": ["FSOC:ANCHOR:ANCHOR_EVIDENCE_MISMATCH:evidence/v1/delivery/remote-readback.json"],
  "purpose": "PERSONAL_PRIVATE_COMMUNITY",
  "owner_decision_required": []
}
```

Raw 檔：
- `research/aes-fullstack-1.0.0-operational-loop-2026-12-24/lanes/release-remote/raw/loop-status-current.txt`
- `research/aes-fullstack-1.0.0-operational-loop-2026-12-24/evidence/baseline/loop-audit-full.json`

**Root cause**

- `trust-store/r14-anchor.json`（mtime `2026-12-24T02:06:15Z`，`root_mode=repo`）內：
  `evidence["evidence/v1/delivery/remote-readback.json"] = 663d1dd51a5a46039b2b90fd3cea5ef213ecdca30c719afdd6a3d2c36946d589`。
- 目前 `AES/evidence/v1/delivery/remote-readback.json`（4,356 B，mtime `2026-12-24T02:13:20Z`）SHA-256 =
  `6a9e01505367af402f886e1b0d76fc650ffeb0f02493bf415ca72dbb8c4b9a5b`。
- Git：`HEAD=6d38d9628b62ee467151f026543fb2bc81f6372f`（`2026-12-24T10:13:20+08:00`，訊息 `evidence: record verified remote readback for v1.0.0 release`）只改 `evidence/v1/delivery/remote-readback.json`（`+134/-13`）。
- `HEAD^`（`a02ddca…`）的該檔為 450 B，SHA-256 正好是
  `663d1dd51a5a46039b2b90fd3cea5ef213ecdca30c719afdd6a3d2c36946d589`，即 anchor 舊 pin；因此不是 readback 被破壞，而是 **readback 更新後未重建 anchor**。
- Anchor 其餘所有 evidence pin、release ZIP、plugin-dist tree、ledger/binding/raw/review/subject digest 均通過；loop 只報此一 FSOC error。
- 執行鏈：`AES/src/aes/loop_audit.py:211-282`（FSOC/`trust_anchors.verify`）→ `AES/src/aes/trust_anchors.py::verify` §6 evidence pins → `trust-store/r14-anchor.json`。
- Anchor 產生器明確納入此檔：`AES/evidence/v1/process/scripts/build_anchor_v1.py:57`。
- Manifest 明確排除此檔：`AES/evidence/v1/process/scripts/finalize_delivery_evidence_v1.py:55`；目前 `AES/DELIVERY-MANIFEST.json.excluded` 也列有 `evidence/v1/delivery/remote-readback.json`。因此 `verify-manifest` 仍 PASS（1,336/1,336），但 anchor 仍會 fail-closed。

**引用此 evidence／受影響的 locators**

- `trust-store/r14-anchor.json` `.evidence["evidence/v1/delivery/remote-readback.json"]`
- `AES/evidence/v1/process/scripts/build_anchor_v1.py:57`
- `AES/evidence/v1/cr-closure/CR-CLOSURE.json:331`
- `AES/evidence/v1/governance/owner-decision-inputs.json:763`
- `AES/AMBP/governance/CR-REGISTER.tsv:21`（CR-V1-20）
- `AES/src/aes/evidence.py:209`
- `AES/v1/tests/test_ambp_v1_final_audit.py:27`
- `AES/evidence/v1/delivery/remote-readback.json`
- Claim 過度：`CLOSEOUT.md` 稱「任務完成」、`AES/CLOSEOUT.md` 稱已完成交付，但 fresh operational gate 仍是 `FAIL_CLOSED`。

**修補所需的鏈（本次未執行）**

1. 先確認最終 readback 內容後，重建 external anchor（`build_anchor_v1.py`）並 fresh 重跑 `aes loop status`；僅更新 `remote-readback.json` 而不重 pin anchor 必然再次 FAIL_CLOSED。
2. 若只修這個 mismatch 且無 in-subject 變更，manifest 已排除 readback，理論上不需要為它重跑來源／封裝；但 anchor 仍同時 pin review、final-gate、full-scope、install-readback 等，必須在所有最終 evidence 定稿後**最後**重建 anchor。
3. 若後續修 L4-P0-02／L4-P0-03 而造成 child commit、AES lock/profile、plugin-dist、ZIP、GPT、tests、manifest、subject digest 任一變更，則必須重建整鏈：child commit/tag/package → AES lock/profile/release-pin → plugin-dist/ZIP/GPT → 全量回歸與 secret scan → fresh independent review → full-scope ledger/binding/acceptance/E2E → final-gate/manifest/manifest-verify → external anchor → `loop status`。不可只改 anchor 或單一 digest。

---

#### L4-P0-02 — 同版本掛載 cache `aes-fullstack-v100` 是舊內容，仍在 skill roots；存在實際舊版／降級 fallback

**Raw 比較結果**（`raw/verify_packages.py` → `raw/package-compare.json`）

| Cache path | 宣稱版本 | 實際結果 vs 現行 canonical |
|---|---:|---|
| `C:\Users\user\.codex\plugins\cache\aes-current-v100-20261224\aes\1.0.0` | 1.0.0 | 148 files，逐檔 exact PASS |
| `...\aes-fullstack-v100\aes\1.0.0` | **1.0.0** | 147/148；缺 `runtime/src/aes/child_runtime.py`；15 檔 mismatch |
| `...\aes-current-v100-20261224\ckrs\0.7.0` | 0.7.0 | 65 files，逐檔 exact PASS（canonical `plugin-dist/ckrs`） |
| `...\aes-fullstack-v100\ckrs\0.7.0` | **0.7.0** | 63/65；缺 `scripts/ckrs_runtime/knowledge_v1.py`、`tests/test_knowledge_v1.py`；4 檔 mismatch |
| `...\aes-current-v100-20261224\pa-ases-blueprint-compiler\0.5.0` | 0.5.0 | 8 files，逐檔 exact PASS |
| `...\aes-fullstack-v100\pa-ases-blueprint-compiler\0.5.0` | **0.5.0** | 8 files；`plugin.json`＋2 個 SKILL.md mismatch |
| `...\aes-current-v100-20261224\pa-ases-fde-stack\0.4.0` | 0.4.0 | 10 files，逐檔 exact PASS |
| `...\aes-fullstack-v100\pa-ases-fde-stack\0.4.0` | **0.4.0** | 10 files；`plugin.json`＋4 個 SKILL.md mismatch |

`aes-fullstack-v100/aes/1.0.0` 的 15 個 mismatch：
`README.md`、`runtime/core/AES.lock.json`、`runtime/core/contracts/aes-orchestration.schema.json`、`runtime/core/profiles/aes-joint.json`、`runtime/src/aes/{binding_v1,ckrs_v050_bridge,compiler_v1,delivery_v1,fde_v1,knowledge_v1,oirp_v1,orchestration,research_adapter,sbb_v1,trust_anchors}.py`。

**為何 blocking**

- 這不是「舊版目錄另存」而已：`aes-fullstack-v100` 仍宣告相同版本 `1.0.0/0.7.0/0.5.0/0.4.0`，卻缺 AES ownership 修正後的 `child_runtime.py` 與 CKRS canonical `knowledge_v1.py`，且仍有 pre-RCA 的 AES 內嵌實作；若 loader 選中該同版本 cache，會直接回到錯誤 ownership／缺 runtime 狀態。
- 本 session 的 skill roots 同時列出 `aes-current-v100-20261224`（r2-r5）與 `aes-fullstack-v100`（r6-r9）；`aes:aes-workflow`、`ckrs:*`、PA skills 均出現重複來源，不能由版本號消歧。
- `codex plugin list` 因另一個 `pi-oaea-local` marketplace 設定錯誤而 exit 1（見 L4-A-03），所以未能用官方 list 證明目前選中哪一個；但 stale 同版本 cache 仍實際存在且可讀、且被 skill root 暴露，已是交付一致性 blocking。

**修補方向**：只用官方 plugin 指令重裝／對齊 `aes-fullstack-v100` 至 release bytes，或移除該 stale cache 並確認 loader 不再暴露；不要手改 cache 內容。修後重驗所有 cache 逐檔 hash、`codex plugin list`、skill roots。

---

#### L4-P0-03 — PA Blueprint Compiler／FDE Stack ZIP 不含 canonical v1 runtime（PLAN D2 指定的 P0）

**直接 ZIP 清單證據**

- `AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler.zip`（8,483 B，8 files）只有：
  `plugin.json`、`references/{authority,manifest,qualification}.md`、`skills/{blueprint-compile,comparative-evaluation,owner-intent-reconstruct}` 相關檔；**沒有 `src/pa_ases/`、沒有 `pa_ases/oirp_v1.py`／`compiler_v1.py`、沒有可執行 runtime scripts**。
- `AES-PA-ASES/plugin-dist/pa-ases-fde-stack.zip`（10,830 B，10 files）只有 `plugin.json`、`references/*.md`、5 個 `skills/fde-*`；**沒有 `src/pa_ases/`、沒有 `fde_v1.py`／`assure_v1.py`／`delivery_v1.py`／`sbb_v1.py`**。
- `AES-PA-ASES/plugin-dist/<plugin>/` 目錄與 ZIP 逐檔完全一致，故不是打包遺漏 bytes，而是 canonical runtime 根本不在 plugin-dist。
- 對照宣稱：`AES/README.md`／`AES/plugin-dist/aes/README.md` 稱 PA Blueprint Compiler／FDE Stack 提供 canonical `pa_ases.*_v1` 並由 AES adapter 委派；`AES-PA-ASES/README.md` 稱 v1 canonical 在 `src/pa_ases/`，而 `plugin-dist/` 是「兩個 Plugin 的可安裝封裝」。

**影響**：只有 plugin 安裝而無 PA source sibling 時，AES thin adapters 找不到 owner runtime，依設計 fail-closed；目前「四插件包即可營運」的交付閉環不成立。此點與 L2 inner-chain 重疊，但已由本 lane 的封裝清單直接確認，依 PLAN D2 列 P0。

---

### P1

#### L4-P1-01 — 官方 lock/profile 仍宣稱 `LOCAL_NOT_TAGGED`，與實際 tag／GitHub Release 矛盾

- `AES/core/AES.lock.json`：
  - `.status = "PACKAGED_AND_INSTALL_VERIFIED_LOCAL_NOT_TAGGED"`
  - `.components.AES.release_status = "PACKAGED_AND_INSTALL_VERIFIED_LOCAL_NOT_TAGGED"`
  - 同檔 `.components.AES.release_tag = "v1.0.0"`
- `AES/core/profiles/aes-joint.json`：
  - `.release_status = "PACKAGED_AND_INSTALL_VERIFIED_LOCAL_NOT_TAGGED"`
  - `.claim_status.formal_release = "PACKAGED_AND_INSTALL_VERIFIED_LOCAL_NOT_TAGGED"`
  - `.release_tag = "v1.0.0"`
- 實際本地與遠端均已存在 annotated tag `v1.0.0`（tag object `b814bdbb…` → commit `a02ddca3…`）及 GitHub Release `495509899`；`AES.README`、HANDOFF、CLOSEOUT 也自稱已 tag/Release。
- 且 `AES/plugin-dist/aes/runtime/core/{AES.lock.json,profiles/aes-joint.json}` 與 root 完全相同，這份矛盾狀態也隨 plugin-dist／ZIP／已安裝 cache 一起散布。

**分級理由**：不直接使 loop gate fail，但屬正式 release metadata 假狀態，會誤導後續 automation／消費者，列 P1。修補需同步 lock/profile→plugin-dist→ZIP/GPT→manifest→anchor 鏈。

---

#### L4-P1-02 — 舊版本 plugin cache 仍被宿主 skill roots 暴露，fallback 可能選到舊版

實際存在的舊版 cache（全部可讀）：

- `C:\Users\user\.codex\plugins\cache\aes-local\aes\0.11.0`（83 files）
- `...\ckrs-local\ckrs\0.6.0`（63 files）
- `...\pa-ases-aes-local\pa-ases-blueprint-compiler\0.4.0`（8 files）
- `...\pa-ases-aes-local\pa-ases-fde-stack\0.2.0`（10 files）

本次 session 的 Available skills 也確實列出 r10（`aes-local/aes/0.11.0`）、r11（`ckrs-local/ckrs/0.6.0`）、r21-r22（舊 PA）的重複 skills，和 r2-r9 新版並存。雖文件稱其為歷史 LKG／rollback，保留在 workspace `codex-local-plugins` 可接受，但留在宿主 active cache 會令同名 skill 解析依順序而有 fallback 舊版風險；加上 L4-P0-02 的同版本 stale cache，目前不能證明宿主只載入 1.0.0/0.7.0/0.5.0/0.4.0。

**修補方向**：以官方 plugin 指令移除／停用 active cache 中的舊版或明確驗證 loader 只啟用 current；保留真正 LKG 於非 active 目錄。修後重驗 skill inventory。

---

### Advisory / 未完成之獨立重驗（不計入已確認 blocking）

- **L4-A-01（本 lane 驗證缺口）**：因停止新增探測，未 fresh 重跑 install→readback→LKG rollback→reinstall drill、三 repo 全量 pytest、toolchain 8/8 資格。只確認：
  - `AES/evidence/v1/delivery/install-readback.json` 自報 initial 1.0.0（148 files）、rollback 0.11.0（83 files）、final 1.0.0（148 files）皆 `ok=true`；
  - `AES/evidence/v1/delivery/rollback-receipt.json` 自報 rolled_back_to_version `0.11.0`、`ok=true`；
  - `AL-assets` 對應的 `aes-pytest-v100.txt` 等只能證明檔存在／hash 對齊，不能替代重跑。
  - Toolchain 文件宣稱 8/8 `QUALIFIED_ACTIVE_CONSUMED`（`AES/README.md`、`AES/AGENTS.md`、`AES/CLOSEOUT.md`、`AES/core/AES.lock.json.r14_projection.required_tools_status`、`AES/core/profiles/aes-joint.json.toolchain.all_required`）；本次 `loop status` 只顯示 structural `checks.trc=true`，**不等於**本次重新執行 8 個工具的可執行資格／消費證據。Main 應另跑 `AES/scripts/qualify_toolchain_r14.py`（或既有正式入口）保留 fresh raw。
- **L4-A-02**：workspace root `FINAL-REMOTE-READBACK-2026-12-23-v100.json` 仍記錄舊 research branch `f0258ad/328e0e7`、1,333 files，與現行 main `6d38d96`／tag `a02ddca`／Release 18 assets／manifest 1,336 不一致；屬歷史檔但檔名易被誤認為本次 v1.0.0 最終 readback。建議移入 archive 或在檔案內註明 superseded。
- **L4-A-03**：`codex plugin list` 本次 exit 1：`failed to load configured marketplace snapshot(s): pi-oaea-local ... marketplace root does not contain a supported manifest`，並有 remote marketplace 查詢失敗警告；與 AES/CKRS/PA 資產本身無關，但使官方 list 無法作為本次 active 版本證據（raw：`raw/codex-plugin-list.txt`）。
- **L4-A-04（封裝範圍說明）**：`AES/plugin-dist/aes/runtime/core` 未含 root 的 `core/release-pin.json`、`core/ledger-pin.json`；所有有重疊的 `src/aes` 44 檔、`core` 12 檔、`plugin-dist/aes/scripts` 16 檔 hash 均與 root 相同。CKRS raw `plugin-dist/ckrs` 65 files vs release ZIP 57 files 的差值為 8 個 tests 被排除，另 5 個檔僅 CRLF→LF（normalized 內容相同）；本地 `codex-local-plugins` extraction 與 ZIP exact。未在本 lane 證實安裝後因缺少 pin 而失敗，先列觀察，不當成已確認缺陷。
- **L4-A-05**：workspace README 所稱 `shw097-team/CKRS`、`shw097-team/PA-ASES` 上游已凍結 redirect 至 AES，本 lane 未另行網路重查（停止新增探測）；本地兩 child repos 均無 configured remote、lock 記載 `upstream_remote: removed`。此項維持 UNVERIFIED，不是 defect。

---

## 3. 五項任務覆蓋矩陣

| 任務 | 狀態 | 本次確認 |
|---|---|---|
| 1. 三 repo HEAD/tree/tag/remote/clean；AES remote/tag/Release assets | **PASS（remote 已獨立重驗）**；另見 P1 metadata | `AES` main `6d38d96` clean，tree `e9fe70…`，`origin/main=6d38d96`，tag `v1.0.0`→`a02ddca`；`CKRS` main `7104d26` clean，tree `c938a6…`，tag `v0.7.0`→`7104d26`，remote 空；`PA` main `6333584` clean，tree `625c1f…`，兩個 PA tags→`6333584`，remote 空。GitHub API Release 18 assets 全 uploaded，逐檔下載 hash 對齊。 |
| 2. ZIP/GPT/DELIVERY-MANIFEST/release-pin/lock/profile/plugin-dist/本地目錄/cache | **部分 FAIL** | AES 148、CKRS 57、BC 8、FDE 10 的 release ZIP 與 GPT copy hash 對齊；兩個 workspace local plugin 目錄全 exact；current cache exact。`aes-fullstack-v100` 同版本 stale drift（P0-02）；PA ZIP 無 runtime（P0-03）；lock/profile stale NOT_TAGGED（P1-01）；舊 cache 仍暴露（P1-02）。 |
| 3. `aes loop status` FAIL_CLOSED root cause／引用／重建鏈 | **已重現並定位** | 唯 readback anchor pin mismatch；pin 等於 parent 舊檔，HEAD 更新後未重建 anchor。引用與重建鏈見 L4-P0-01。 |
| 4. 版本／claim ceiling／README/AGENTS/HANDOFF/CLOSEOUT/plugin README | **有 blocking 矛盾** | 邊界文字普遍正確保留 `TEST_ENV_ONLY`／`host_authenticity_verified=false`／`J5 optional`；但 closeout「任務完成」與 loop FAIL_CLOSED 矛盾；lock/profile `NOT_TAGGED` 與實際 tag/Release 矛盾；PA plugin 不含其宣稱 canonical runtime。 |
| 5. install/readback/LKG、toolchain 8/8、remote readback 本次獨立重驗 | **remote PASS；其餘僅靜態 receipt，未重跑** | Remote readback：GitHub refs/API/18 assets 下載 hash = PASS。Install/LKG：receipt 欄位 `ok=true` 但未 replay。Toolchain：只有 structural `trc=true` 與文件 claim，未獨立 qualify。詳 L4-A-01。 |

---

## 4. 關鍵 raw 證據

### 4.1 三 repo 本地狀態

命令（完整 raw：`raw/git-local-state.txt`）：

```powershell
$env:GIT_OPTIONAL_LOCKS='0'
foreach ($repo in 'AES','AES-CKRS','AES-PA-ASES') {
  Push-Location $repo
  git status --porcelain=v2 --branch
  git rev-parse HEAD; git rev-parse 'HEAD^{tree}'
  git remote -v   # URL 以 regex redact userinfo 後輸出
  git for-each-ref --format='%(refname) %(objectname)' refs/remotes
  git rev-parse -q --verify 'refs/tags/<tag>'; git rev-parse -q --verify 'refs/tags/<tag>^{}'
  Pop-Location
}
```

Raw 摘錄：

```text
AES:        clean; main=6d38d9628b62ee467151f026543fb2bc81f6372f; tree=e9fe70ef1fc51df5ccdd6542c819913c98ee2897
            origin=https://github.com/shw097-team/AES.git; refs/remotes/origin/main=6d38d962...
            v1.0.0 tag=b814bdbb863242f507546df63d83c63ac93c5b5a -> a02ddca31b84f4d6451a0c0fa1b5911e434773bc (annotated)
CKRS:       clean; main=7104d26814309ac4635366db44775df5d9710447; tree=c938a6024e82d118be66dcfaa8cb588fe8610d51
            remotes empty; v0.7.0 tag=cc453b014c4bc5f74c7ca62b53e7a4ef572faf95 -> 7104d268... (annotated)
PA-ASES:    clean; main=633358414f4d98318646799dda250a323e9d4008; tree=625c1f6a5092f4e1eaa655deddb0d3e18fbf2a62
            remotes empty; pa-ases-blueprint-compiler-v0.5.0 -> 6333584...; pa-ases-fde-stack-v0.4.0 -> 6333584...
```

### 4.2 Remote refs / Release / 18 assets

```powershell
$env:GIT_TERMINAL_PROMPT='0'
git ls-remote https://github.com/shw097-team/AES.git refs/heads/main refs/tags/v1.0.0 'refs/tags/v1.0.0^{}'
```

```text
6d38d9628b62ee467151f026543fb2bc81f6372f    refs/heads/main
b814bdbb863242f507546df63d83c63ac93c5b5a    refs/tags/v1.0.0
a02ddca31b84f4d6451a0c0fa1b5911e434773bc    refs/tags/v1.0.0^{}
```

```powershell
curl.exe -fsSL -H "User-Agent: aes-release-audit" -H "Accept: application/vnd.github+json" `
  -o "...\lanes\release-remote\raw\release-v1.0.0-api.json" `
  "https://api.github.com/repos/shw097-team/AES/releases/tags/v1.0.0"
```

```text
id=495509899 tag=v1.0.0 draft=False prerelease=False target=main assets=18
全部 state=uploaded
```

18 個 `browser_download_url` 下載到 `lanes/release-remote/TMP/gh-release-v1.0.0` 後重算 SHA-256：

```text
ALL_REMOTE_ASSETS_OK True
api_count 18 readback_count 18 name_set_equal True
每檔 actual sha256 == GitHub API digest == 對應本地檔；size == API size == remote-readback.assets[].bytes
```

重點 assets：

```text
aes-1.0.0-plugin.zip                    807458  ca0f814b355a194314aa967b89332542992417ac6d2b7621316ebd99ab59a4a9
ckrs-0.7.0-skills-plugin.zip            265421  ad804c388bfa6670fb051702078d80401e51269b54932dd2e3c525e66a8cfcea
pa-ases-blueprint-compiler-0.5.0.zip      8483  4fa8e6adff674cd91f176144d37e80b1f7fe0ef2ff337f7365d177e75a0e319b
pa-ases-fde-stack-0.4.0.zip               10830 1b744e2876bd6bd8df3c63ff34b68ea42e655493b6750c4578764511a2251ee3
DELIVERY-MANIFEST.json                  243327  d13ad96095836ce6e97a6619729f8603dc5f6f282f1414abda33b07a583a070d
review.json                               8669  448b203472c96b3c144d647567fcdb943bd7b2173ecbdf3e7d1321a967c9fd13
secret-scan.json                           476  0190a1d3ac3eb3e3e1490817cc04e6e587051e1a58dbc330e91ce9d4d6cc9cdb
```

Raw：`raw/release-v1.0.0-api.json`、`raw/release-assets-verified.txt`。18 個 asset 均能在本地找到 byte-identical 對應（例如 `acceptance-result.json` ↔ `AES/AMBP/r14/FULL-SCOPE-ACCEPTANCE.json`、`release-receipt.json` ↔ `AES-PA-ASES/delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json`、`summary.json` ↔ `AES/evidence/v1/audits/summary.json`）。

### 4.3 Loop status／anchor mismatch

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
$env:PYTHONPATH='C:\Projects\Agent_Workspace\AES_Workspace\AES\src'
python -B -m aes loop status --root 'C:\Projects\Agent_Workspace\AES_Workspace\AES'
```

```text
status=FAIL_CLOSED; exit=1
checks: dop,rcc,trc,jit,edl = true; fsoc = false
errors: ["FSOC:ANCHOR:ANCHOR_EVIDENCE_MISMATCH:evidence/v1/delivery/remote-readback.json"]
```

```powershell
Get-FileHash -Algorithm SHA256 trust-store\r14-anchor.json ... # 取 evidence pin
Get-FileHash -Algorithm SHA256 AES\evidence\v1\delivery\remote-readback.json
git -C AES show --stat --oneline HEAD
git -C AES cat-file blob 'HEAD^:evidence/v1/delivery/remote-readback.json' | # Python hashlib over raw bytes
```

```text
anchor pin = 663d1dd51a5a46039b2b90fd3cea5ef213ecdca30c719afdd6a3d2c36946d589
HEAD file  = 6a9e01505367af402f886e1b0d76fc650ffeb0f02493bf415ca72dbb8c4b9a5b (4356 bytes)
HEAD^ file = 663d1dd51a5a46039b2b90fd3cea5ef213ecdca30c719afdd6a3d2c36946d589 (450 bytes)
HEAD 6d38d96 changes only evidence/v1/delivery/remote-readback.json (+134/-13)
anchor mtime 2026-12-24T02:06:15Z < readback mtime 2026-12-24T02:13:20Z
```

### 4.4 封裝、manifest、cache

```powershell
python -B research\aes-fullstack-1.0.0-operational-loop-2026-12-24\lanes\release-remote\raw\verify_packages.py
# 完整 JSON：raw/package-compare.json
```

```text
PLUGIN                   DFILES  VERSION  ZIP_BYTES  ZIP_SHA256
aes                        148    1.0.0     807458   ca0f814b...  dir=zip=True; GPT=release; local=PASS; current-cache=PASS
ckrs                        57    0.7.0     265421   ad804c38...  GPT=release; local vs ZIP=PASS; current-cache vs canonical dir=PASS(65)
pa-ases-blueprint...         8    0.5.0       8483   4fa8e6ad...  dir=zip=True; GPT=release; local=PASS; current-cache=PASS
pa-ases-fde-stack           10    0.4.0      10830   1b744e28...  dir=zip=True; GPT=release; local=PASS; current-cache=PASS
ckrs raw plugin-dist=65: 8 tests excluded from release ZIP + 5 CRLF->LF only (normalized equal)
```

```powershell
cd AES
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

```text
ok=true; file_count_manifest=1336; files_verified=1336
missing=[]; unlisted=[]; hash_mismatch=[]; bytes_mismatch=[]; unsafe_paths=[]; duplicates=[]; errors=[]
EXIT=0
DELIVERY-MANIFEST actual SHA256 = d13ad96095836ce6e97a6619729f8603dc5f6f282f1414abda33b07a583a070d
manifest-verify.json pinned hash = d13ad960... (match=True)
excluded = [DELIVERY-MANIFEST.json, evidence/v1/delivery/delivery-verification.json,
            evidence/v1/delivery/manifest-verify.json, evidence/v1/delivery/remote-readback.json]
```

`core/release-pin.json` 內容與實際一致：version `1.0.0`、bytes `807458`、file_count `148`、sha `ca0f814b…`、`claim_ceiling=TEST_ENV_ONLY`。`core/AES.lock.json` 的 child commits/trees/zip hashes 與本 lane 所查一致；唯一狀態欄矛盾見 L4-P1-01。

`codex plugin list` raw（`raw/codex-plugin-list.txt`）：

```text
Error: failed to load configured marketplace snapshot(s):
- `pi-oaea-local` ... marketplace root does not contain a supported manifest
EXIT=1
```

---

## 5. 本次未改動／後續 gate

- 本 lane 未修改任何 repo、lock、manifest、evidence、cache、tag、Release 或 push；僅寫入 `lanes/release-remote/`。
- Main 修補後最低必要 fresh gate：三 repo clean snapshot → package/manifest/cache 逐檔一致 → aux install/readback/LKG replay → toolchain 8/8 fresh qualification → review/full-scope/final-gate 重建（若有 in-subject 變更）→ external anchor 重建 → `aes loop status` 必須 `ok=true`（`STRUCTURAL_PASS_ONLY` 而非 ACCEPTED）→ remote push/tag/Release assets readback → closeout 才可移除 blocking。

**確認 blocking 總數：5（3 P0 + 2 P1）。**
