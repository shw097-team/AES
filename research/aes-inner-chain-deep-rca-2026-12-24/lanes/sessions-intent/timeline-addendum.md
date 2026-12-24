# T05 Timeline Addendum — ownership 錯置、修正、commit、release 與邊界

> 前輪截止：`2026-12-24T01:33:00Z`；本輪會話截止：`2026-12-24T02:18:00Z`。
> 第一輪 RCA 根 `01a2a598...` 在 `02:15:19Z` 後的第二輪 RCA（含 4 個新 lane 與 guardian）排除為 current RCA。所有 locator 為 `<session_id>#ordinal=<N>` 或檔案行號；raw 去敏摘錄見 `evidence/selected-session-evidence-redacted.txt`、`evidence/direct-current-state.txt`。

## A. 前輪已固定（01:33Z 前，保留作因果前置）

| UTC（2026-12-24） | 事件 | 證據／locator |
|---|---|---|
| 01:00 前後 | AES v1 施工已把 17 個 `*_v1.py` + `v1_audit.py` 放在 AES；child 0.7.0/0.5.0/0.4.0 僅 dirty 版本字串／WIP | 前輪 `codex-sessions/report.md:22,45,104-108`；`RCA-OWNERSHIP.md:19-29` (candidate，已用當前 git 重驗) |
| 01:00–01:19 | 用戶要求 ownership RCA；四 lane 確認 AMBP 宣告式 owner 與可執行 write_scope 不一致 | 前輪 `codex-sessions/report.md:108,139-141`（`01a2a379#o4872`, `#o5530`, `#o5538`, `#o5637`） |
| 01:26–01:33 | 開始把 canonical 實作搬回 child：knowledge_v1→CKRS、AES façade、PA build-plugins 0.5.0/0.4.0；targeted test 2 passed，仍有環境相依失敗，尚無 child commit/tag/push | 前輪 `codex-sessions/report.md:46,141`（`01a2a379#o5683`, `#o5718`, `#o5854`, `#o5861`, `#o5896`, `#o5910`） |

## B. 01:33Z–02:18Z 新增／延伸事件

| UTC | 事件與命令證據 | locator |
|---|---|---|
| 01:33:51–01:34:22 | ownership RCA 報告以 CKRS `report-audit` 驗證；首次 `INVALID_FILE_LOCATOR` 後修正，重跑 `ok=true`（coverage 0.8148、41 locators）。JIT O0–O5/O7/O8 推進，O6 無 trigger 被正確拒絕，最終 DAG `COMPLETE`。 | `01a2a379#o6006`, `#o6036`（out `#o6009`, `#o6039`）；`#o6029` |
| 01:35:56–01:38:27 | CKRS `build_release.py` 重建 57-file deterministic LF ZIP；`knowledge_v1.py` + `test_knowledge_v1.py` 尚未 commit；targeted test `17 passed`。 | `01a2a379#o6104`, `#o6216`, `#o6223` |
| 01:38–01:50 | CKRS 完整回歸收斂為 `124 passed`；PA 重建 0.5.0/0.4.0 plugin ZIP（8/10 members, LF=false CRLF）並跑 `756 passed, 1 skipped`。 | CKRS `#o6428`, `#o6635`；PA `#o6369`, `#o6522`, `#o6538` |
| 01:44:05–01:52:42 | 前輪 fresh reviewer Meitner：`ACCEPT`、0 blocking、7 nonblocking；要求不要把 pre-fix snapshot 與 live worktree 混用。 | `01a2a5b8...` `#o401` |
| 01:48:47 | PA commit `6333584` `release: PA-ASES v1 ownership runtime 0.5.0/0.4.0`，35 files +1833/-27；tag 指令尾端 PowerShell 解析失敗（exit 1），但下一次 `tag --list` 顯示三 tags 均存在且指向 `6333584`。 | `01a2a379#o6578`（out `#o6581` exit 1）、`#o6585`（out `#o6588`） |
| 01:45:18–01:50:39 | CKRS 官方 CLI 在隔離 `CODEX_HOME` 完成 0.7.0 marketplace add + plugin add（installed/enabled）；LKG rollback probe 安裝 0.6.0 成功；不是改主機 cache。 | `01a2a379#o6467`（out `#o6471`）、`#o6482`（out `#o6486`） |
| 01:50:46 | CKRS commit `7104d26`（25 files +3342/-1600），tag `v0.7.0`；receipt 隨後寫入 `124 passed`、ZIP SHA `ad804c38…`、tree `0b37a6ee…`。 | `01a2a379#o6648`（out `#o6651`）、`#o6641`（out `#o6644`） |
| 01:51–01:54 | AES `build_release_v1.py` 首次輸出 ZIP；ownership RCA 報告複製到 `RCA-OWNERSHIP.md`；CKRS research run manifest 49 files verified（`total_hits=1712`）。 | `01a2a379#o6662`, `#o6726`, `#o6733`（out `#o6736`） |
| 01:55:11–02:03:26 | 獨立 fresh FSAR reviewer Descartes（新 context）：`ACCEPT`、0 blocking、6 advisory。確認 6 隻 AES `*_v1.py` 為 521–527B adapter、6 個 canonical 實作在 child；child commits/tags clean；ownership regression 3、PA 6、CKRS 2 passed（抽查，未跑全量）。Advisory：`plugin-dist/aes/README.md` 舊版、manifest/evidence pre-finalization、`previous_main_commit`、AMBP/CR mirror、未跑 2 個 final tests。 | `01a2a5c2...` `#o380`；spawn `01a2a379#o6790` |
| 02:04:51–02:06:03 | 修正 reviewer advisories：README 同步進 `plugin-dist/aes` 後重建 AES ZIP `ca0f814b…`（807,458 B, 148 files）；full-scope 完成；finalize 首次因 `REVIEW_RAW_MISSING` fail，補齊 review raw 後重跑成功。 | `01a2a379#o6944`, `#o6951`, `#o6968`（out `#o6971` fail）、`#o6996` |
| 02:09:31 | AES commit `a02ddca` `fix(aes): delegate v1 domain runtime to inner-chain owners`（133 files +8009/-13173）；`main` 為 ancestor；AES 全量 `277 passed, 2 skipped`（02:08:48）。 | `01a2a379#o7083`（out `#o7086`）；`#o7049` |
| 02:10:09–02:11:25 | `v1.0.0` tag 指 `a02ddca`；ff merge 到 `main`；askpass 兩次 `unable to get password`（exit 128）；02:10:56 `ls-remote` 讀回 child remote refs 仍為舊 `1323841`/`cca5fbe`；02:11:25 用 process-env basic header push 成功：`main 6a11fa9..a02ddca`、new tag `v1.0.0`、research branch `328e0e7..a02ddca`。 | `01a2a379#o7111`, `#o7125`, `#o7140`, `#o7148`, `#o7156`（out `#o7160`） |
| 02:12:11–02:13:27 | `publish_release.py` 建 GitHub Release：18 assets（含 AES/CKRS/PA ZIP、receipts、tests、RCA），remote readback true；後續把 readback 記入 `AES/evidence/v1/delivery/remote-readback.json`，commit `6d38d96` 並 push `main`。 | `01a2a379#o7178`（out `#o7181`）、`#o7187`（out `#o7190`）、`#o7217`（out `#o7220`）、`#o7224`（out `#o7228`） |
| 02:13:53–02:14:13 | 從四個 ZIP 解壓更新工作區 `codex-local-plugins/fullstack-v100`，讀回版本 AES 1.0.0/CKRS 0.7.0/Compiler 0.5.0/FDE 0.4.0；同日 `codex plugin list --json` 因另一個 stale marketplace `pi-oaea-local` 載入失敗（exit 1），未見官方 `codex plugin add` 成功。 | `01a2a379#o7239`（out `#o7242`）、`#o7246`（out `#o7249`） |
| 02:15:00–02:15:47 | 清理 probe/pycache（4 temp trees, 2 pycache）；最終 AES test 4 passed；`verify-manifest` 1336 files verified、doctor PASS、matrix `791149f8…`；final summary 宣稱完成。 | `01a2a379#o7253`, `#o7281`, `#o7288`, `#o7295`（out `#o7298`）、`#o7309` |

## C. 正反證據並列與 residual

| 主張 | 支持證據 | 反證／限制 |
|---|---|---|
| S0 的內鏈能力被窄化到 AES 主體 | S0 commit `c7fdb15` 一次加入 17 個 `*_v1.py` + `v1_audit.py`；child HEAD 仍 `1323841`/`cca5fbe`，0.7.0/0.5.0/0.4.0 只是 dirty 版本／重封；AES v1 tests 無 child import。前輪 `codex-sessions/report.md:22,104-108`；`RCA-OWNERSHIP.md:19-31`。 | v0.6/v0.7 真有 child commits/tags/push/Release/tests（`01a29639#o3951/o3974/o3984`；`01a2976a#o4377/o4399/o4414/o4659`；前輪 report `:19-20,39-40,112-114`）。不能推成「全程只升 AES」。 |
| S1 已把 6 個 HIGH-confidence canonical implementation 移回 child | 現行 source 實長：CKRS `knowledge_v1.py` 1284 lines；PA `oirp_v1` 237、`compiler_v1` 244、`sbb_v1` 630、`fde_v1` 78、`delivery_v1` 282、`assure_v1` 60 lines；AES 6 _v1 為 521–527B adapter；`child_runtime.py` 159 lines fail-closed；`trust_anchors.py` delegate `assure_v1`。commit `7104d26`、`6333584`、`a02ddca`；CKRS 124、PA 756/1 skip、AES 277/2 skip；fresh FSAR ACCEPT。 | S1 不能回寫 S0；child 新 commit/tag **未推到 remote**（見下）；PA plugin ZIP 仍不含 Python runtime；官方主機 plugin list/install 未成功。 |
| Release 與 remote readback | GitHub Release URL 與 18 assets 寫入 `remote-readback.json`；tag target `a02ddca`；AES main 由 `a02ddca` 再到 metadata follow-up `6d38d96`；CKRS isolated probe tree match、LKG v0.6.0 rollback OK。 | `01a2a379#o7140` 的 `ls-remote` 顯示 remote child refs 仍是舊 `1323841`/`cca5fbe`；02:10–02:15 無 child push 命令；`git remote -v` 在 `AES-CKRS`/`AES-PA-ASES` 為空。release asset ZIP 存在不等於 child git branch/tag 已遠端發布。 |
| Install/mount | 工作區 `codex-local-plugins/fullstack-v100` 已更新；掃描時主機 cache `aes-current-v100-20261224` mtime `02:19:20Z` 有 1.0.0/0.7.0/0.5.0/0.4.0，CKRS cache tree `0b37a6ee…` 對 S1 receipt。 | cache 建立時間晚於 session cutoff `02:18:00Z`，且無 session 命令證據；不得算入 02:15 結案會話。新視窗官方 `codex plugin list` exit 1。 |
| 根因是否完全關閉 | Runtime ownership 已修；CKR/PA commits/tags 本地存在；FSAR + manifest + release。 | **治理層未完全關閉**：`AES/AMBP/dag.tsv:139-150` 仍給 T138–T149 跨 `src/aes; AES-PA-ASES; AES-CKRS; tests; plugin-dist; release` 寬 scope；`:187-198` CORE 仍只給 `src/aes/...`；`:199-209` 無 `v1/tests`；`CR-REGISTER.tsv:8-16` CR-V1-07/08/09/10/11/15 仍以 `src/aes/*_v1.py` 作 closure；`AMBP/r14/governance/CR-REGISTER.tsv` 仍是 20 筆 `MUST_CLOSE_BEFORE_GATE`，root 為 20 筆 `CLOSED_V1_LOCAL_TESTED`。Descartes `#o380` AF-05 已指出。 |

## D. 與歷史意圖的三個關鍵區分

1. **Owner explicit vs AI proposal**：Owner 明示全棧包含 AES + CKRS + Compiler + FDE（H041/S03:4274）、要求把 OIRP/AIKD/SBB/CEE 聯合升級 PA-ASES 與 CKRS（H044/S04:17）、追問是否產出新版 PA-ASES 與 CKRS（H048/S04:941）；但「CKRS/PA 各自獨立版號」「OIRP 放 Compiler、AIKD 放 CKRS、SBB 放 FDE」主要是 AI 建議（H050-H058、H070、H115）。Owner 沒有逐字要求三個 child 都標 `1.0.0`。
2. **集中化施工 vs 授權 child 升級**：Owner 12/20 決策把 PA-ASES/CKRS 複製進 AES 系列並保留原意（H224/S16:2627、H226/S16:2631、H197），但 AMBP REQ-AES-018 明說凍結現有 baseline 不等於副本不可 upgrade，允許另開 candidate branch/version（H230/S16:2654）。因此集中化不是「只能改 AES 主體、不准改 child」。
3. **功能 vs Same SemVer**：歷史要求是能力/責任/驗收，不是同號；v0.6/v0.7 也以不同版本矩陣（CKRS 0.5.1/0.6.0; Compiler 0.3.5/0.4.0; FDE 0.1.1/0.2.0）實際發布。AMBP r14 分軸版本矩陣（`01a2a379#o4834/#o4856` 前輪摘要）亦未要求全部 1.0.0。

