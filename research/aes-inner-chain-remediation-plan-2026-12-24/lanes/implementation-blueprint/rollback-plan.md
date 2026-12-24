# Rollback / LKG Plan — AES 全棧內鏈 r15 Remediation

## 0. 邊界

- 本計畫是施工前 rollback 設計，不是已執行證據。
- 任何 rollback 都不得改寫歷史 tag、已發布 ZIP、r14/r12 歷史 bytes 或刪除他人 WIP。
- 所有 receipt 維持 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不得寫入憑證。
- 若工作樹 dirty/untracked 或目標 remote ref 已存在且指向別的物件，先 `HOLD`，不可用 `reset --hard`、`clean -fd`、force push 或覆寫同版 ZIP 解決。

## 1. LKG 基準（last known good）

| 元件 | LKG 版本 | Commit/tag | 不可變 artifact | 已知 SHA-256 / 放置位置 |
|---|---|---|---|---|
| AES | `1.0.0` | deployed baseline `6d38d9628b62ee467151f026543fb2bc81f6372f`；historical tag `v1.0.0`=`a02ddca31b84f4d6451a0c0fa1b5911e434773bc` | `release/aes-1.0.0-plugin.zip` | `ca0f814b355a194314aa967b89332542992417ac6d2b7621316ebd99ab59a4a9`（807458 B） |
| AES-CKRS | `0.7.0` | `7104d26814309ac4635366db44775df5d9710447` / tag `v0.7.0` | `releases/ckrs-0.7.0-skills-plugin.zip` | `ad804c388bfa6670fb051702078d80401e51269b54932dd2e3c525e66a8cfcea`（265421 B；plugin tree `0b37a6ee…`） |
| PA Blueprint Compiler | `0.5.0` | `633358414f4d98318646799dda250a323e9d4008` / tag `pa-ases-blueprint-compiler-v0.5.0` | `plugin-dist/pa-ases-blueprint-compiler.zip` | `4fa8e6adff674cd91f176144d37e80b1f7fe0ef2ff337f7365d177e75a0e319b`（8483 B） |
| PA FDE Stack | `0.4.0` | `633358414f4d98318646799dda250a323e9d4008` / tag `pa-ases-fde-stack-v0.4.0` | `plugin-dist/pa-ases-fde-stack.zip` | `1b744e2876bd6bd8df3c63ff34b68ea42e655493b6750c4578764511a2251ee3`（10830 B） |

> `v1.0.0` tag 指向 `a02ddca`，而本次 committed baseline HEAD 是 `6d38d96`；rollback 文件必須兩者分開記錄，不得把 tag 當成 HEAD 或把 `6d38d96` 當 tag。

目標版本（要回滾掉的 candidate）：AES `1.1.0`、CKRS `0.8.0`、Compiler `0.6.0`、FDE `0.5.0`、PA package `0.2.0`。

## 2. 停止與失敗處理規則

1. 第一個 gate 失敗即停該 CU 及下游，不繼續發布；先前 CU 的 receipt 保留，不宣稱整體 PASS。
2. 只用 clean worktree 內的少量 revert 或重新建置；不得在含有其他 session WIP 的 workspace 做 `git reset --hard`、`git checkout -- .`、`git clean`。
3. 任何 in-subject 修改後，舊的 bundle、ledger、review、full-scope acceptance、anchor 都失效；rollback 後若仍要宣稱新的通過，必須重新產生對應 digest/evidence，不可重用舊 digest。
4. 已推送的 target tag 視為不可變歷史。rollback **預設不刪 remote tag、不 force push**；改為把 current pin、installed cache 與 LKG 指向 baseline，並在 receipt 記 `ROLLED_BACK_TO_LKG`。只有 Owner 明確核准且 ref 從未對外公告時，才可另案移除該新 ref。
5. 若任何步驟發現憑證/secret，立即停止，不輸出內容；由持有人輪替並清除，再重新做 preflight。

## 3. 分層 rollback 順序（由外到內、再回讀）

### 3.1 Preflight / clean worktree

- 若施工前 `git status --porcelain=v1 --untracked-files=all` 非空：回報 `STOP_PREFLIGHT_DIRTY`，不進入施工。
- 已使用 clean detached worktree 時，失敗可直接丟棄該 worktree（`git worktree remove --force <clean-worktree>` 只限路徑已驗證、無未提交變更）；不得丟棄原 dirty workspace。

### 3.2 產品 commit（本地）

依賴順序為 PA runtime (`CU-01/02/07/08`) → CKRS (`CU-05/06`) → AES (`CU-03/04/09/10/11/12/13/14/16`) → remote (`CU-15`)。

- 若 child 尚未推送：各 child worktree 以新增 revert commit 還原該 child 的 CU，或若只是本地未發布，直接丟棄 clean worktree；主 repo 不受影響。
- 若 AES 已合併但未推送：在 clean worktree 建立 **新增 revert commit** 還原 AES 變更，禁止改寫已存在歷史 commit。需要回到 baseline 檔案時用 `git revert <commit>`，不要 `reset` 共享 main。
- 若任一 repo 的歷史 tag/ZIP/r14 hash 被改動：立即失敗 `HISTORY_MUTATION`；不得「修回去」後宣稱沒事，必須從不可變 baseline 還原並保留失敗 evidence。

### 3.3 發布 artifact / pin

1. 還原 `AES/core/runtime-bindings.json`、`core/AES.lock.json`、`core/profiles/aes-joint.json` 至 baseline pin（CKRS `0.7.0` / Compiler `0.5.0` / FDE `0.4.0`）。
2. 還原 `core/release-pin.json` 至 `aes-1.0.0-plugin.zip` SHA `ca0f…`；刪除/停用新建 v110 bundle 的 current 指標（歷史目錄可保留為未發布 artifact，不覆寫 v100）。
3. 若 `runtime-bindings` 指向已構建但未安裝的 candidate，先改回 baseline；不要用舊版 ZIP 覆寫新檔名，使用 baseline 原檔名/原 SHA。

### 3.4 安裝/cache rollback（真實檔案，不用 mock）

對每個 installed root（在隔離 temp root 驗證後再對正式目標執行）：

1. 保存目前 `installed`、`installed.lkg`（若存在）和安裝 receipt；若沒有 LKG，明確回 `LKG_MISSING`，不要自行猜 baseline。
2. 以已驗 SHA 的 baseline artifact 重新安裝：
   - AES：`release/aes-1.0.0-plugin.zip`（或既有 `delivery_v1.install_plugin` 的 LKG 流程）
   - CKRS：`releases/ckrs-0.7.0-skills-plugin.zip`
   - PA：Compiler `0.5.0` ZIP、FDE `0.4.0` ZIP（注意這是 LKG 原檔名 `plugin-dist/pa-ases-blueprint-compiler.zip` / `pa-ases-fde-stack.zip`，不是新版本名）
3. 對每个 root 執行 verify：manifest version、archive SHA、逐檔 SHA/tree、entrypoint `version` 輸出。
4. 重跑 `aes doctor --codex-home <temp>`/`runtime-status` 的 LKG fixture，確認：
   - CKRS tree 與 `0.7.0` baseline 對齊；
   - PA 兩 plugin 回到 baseline 0.5.0/0.4.0（此 LKG 不含 runtime payload；因此 AES 1.1.0 resolver 若仍要求 pin 0.8.0 會 fail；正式 rollback 必須同時把 AES 安裝回到 1.0.0 baseline，或使用 LKG 相容 pin/代碼。預設採**整條 release train rollback 到 baseline**，避免混合版本）。

### 3.5 Cache / host state

- 不刪除舊 cache/舊 marketplace；用 pin/current 指標選擇 baseline，避免破壞其他版本共存。
- 若安裝工具建立新的 `installed.lkg`，保留舊 receipt 與新 rollback receipt：
  - `rollback-receipt.json`：`kind=AES_V1_ROLLBACK_RECEIPT`，`rolled_back_to_version`、`archive_sha256`、verification readback、`claim_ceiling=TEST_ENV_ONLY`。
- Host live plugin loader 的 official `plugin list` 若不可用，rollback readback 只宣稱 filesystem/CLI readback；不得宣稱 host attestation 已證。

### 3.6 Remote rollback

- 不 force push，不刪歷史 tag。
- 已推送的 target refs（例如 `refs/tags/aes-ckrs/v0.8.0`）保留但發布狀態記為 `ROLLED_BACK`/not recommended；LKG refs 仍為 `v0.7.0` / baseline commits。
- Release receipts 增加 `rollback_to_lkg` 與 `remote_target_ref_retained=true`，由 Owner/發布流程決定是否另案 deprecation release note；不能把 remote tag 刪除當成 rollback 完成。

## 4. 分 CU rollback 索引

| CU | 失敗時 rollback | 不可碰 |
|---|---|---|
| CU-01 | revert `scripts/build-plugins.py`、兩個 plugin dist 與新 `0.6.0/0.5.0` ZIP | 舊 `0.5.0/0.4.0` ZIP |
| CU-02 | 移除新 receipt/manifest/evidence；與 CU-01 一起 revert | 舊 release receipt |
| CU-03 | revert AES GPT builder、new v110 dir、release zip/pin；還原 v1.0.0 pin | `gpt-upgrade-2026-12-23-v100`、`release/aes-1.0.0-plugin.zip` |
| CU-04 | revert `child_runtime.py`、runtime distribution、新 pins/tests | 已安裝 cache（不改它） |
| CU-05/06 | revert CKRS CLI/version/build 與新 `0.8.0` release 檔 | `0.7.0` ZIP/receipt |
| CU-07/08 | revert PA v1 CLI/legacy facade 與 package version；若已推 child tag，不刪 tag，只回報 deprecated/LKG | 舊 `0.5.0/0.4.0` ZIP |
| CU-09/10 | revert binding/doctor；若 CI 已啟用嚴格 gate，不降低為舊 fail-open，先停用新 job 並保留 FAIL | 真實 installed cache |
| CU-11/12 | revert r15 CR amendment/active root/r15 mirror 與 checker；以新增 revert commit 回復 baseline active root（不修改 r14 snapshot）；重建 MIRROR-SYNC 指向 baseline active root | r14/r12 歷史 bytes、`AMBP/r14/**` |
| CU-13/14 | revert docs/tests/boundary files | 歷史 release notes |
| CU-15 | 無 grant 時只撤回 staging/HOLD receipt；有 grant 已 push 的 target refs 留存，current/LKG 指回 baseline，Owner 才可另案處理未公告 ref | 既有 remote refs / 歷史 tags |
| CU-16 | 還原隔離安裝 root 或保留 LKG；若 rollback drill 本身失敗，不宣稱可 rollback，先修 LKG/重跑 | baseline ZIPs/tags |

## 5. 回滾後必要 readback / evidence

1. `git rev-parse HEAD` 與各 baseline commit/tag；`git status --porcelain` clean。
2. 每個 baseline artifact 的實際 SHA-256/bytes 與上表一致。
3. 安裝 root 的 plugin.json/version、runtime tree hash、entrypoint 輸出。
4. `aes runtime-status`/doctor 的 LKG 結果（如整個 release train 回 baseline 1.0.0，要承認 baseline resolver 本身未含 r15 fail-closed 修補；不得把 r15 才有的保證倒推出現在 baseline 上）。
5. `rollback-receipt.json` canonical digest 驗證成功、無 secret、`TEST_ENV_ONLY`。
6. Remote readback 顯示 baseline/ref 狀態或 target ref `ROLLED_BACK` 標記；若未做/無憑證，以 `UNKNOWN`/`HOLD` 表示，不可寫 PASS。

## 6. 特殊注意：混合版本禁止

新 AES `1.1.0` resolver 的 pin 是 CKRS `0.8.0`/PA `0.6.0`+`0.5.0`；baseline CKRS `0.7.0`/PA `0.5.0`+`0.4.0` 不含新的 runtime payload（PA 0.5.0/0.4.0 是 skills-only 8/10 檔）。因此：

- 正式 rollback 預設 **整條 release train 回 baseline**（AES 1.0.0 + CKRS 0.7.0 + Compiler 0.5.0 + FDE 0.4.0），不可只回 child 而保留要求新 pin 的 AES 1.1.0。
- 若 Owner 要求只回單一 child，必須先把 AES pin 改到相容版本且證明舊 resolver/binding 能接受，否則會停 `CHILD_RUNTIME_VERSION_UNAVAILABLE`；這是 fail-closed 正確行為，不得繞過 resolver/改 pin 造假。
