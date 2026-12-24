# T03 Report — Codex AES 全棧 AMBP session 盤點與內鏈升級執行證據

## 0. 交付、範圍與主張上限

- 擷取時間：**2026-12-24T01:33:00Z**（Asia/Taipei 09:33）。此為移動中 session 的定格；之後事件不在本包。
- 來源：`C:\Users\user\.codex\session_index.jsonl`（凍結 snapshot 記 696 行索引；moving source）、`C:\Users\user\.codex\sessions\2026\**\*.jsonl` 全量實際掃描 **783 檔＝763 條唯一邏輯 thread**（11 條 thread 由 20 個額外 pagination segment 檔組成，已合併）、以及 `state_5.sqlite` 唯讀 metadata（snapshot `sqlite_thread_rows=2706`；未修改）。精確值見 `session-corpus.json`。
- 結果：**納入 180 條**（10 條 user/main＋170 條 subagent；其中 161 條 cwd 在 AES_Workspace，19 條在 PA-ASES_Workspace 但為明確 AES 專案／AES_AMBP）；**排除 583 條**，全部逐條列於 `session-corpus.json/excluded_sessions`。
- 本報告僅就 session 訊息／工具命令／輸出證據下結論，不冒充 T04／T05 的當前 repo tree、遠端 readback 或測試重跑。所有本地驗收主張均為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；`UNVERIFIED` 均明示。
- **不把 current RCA 算入**：`01a2a598-8c8b-7962-a368-3ea4ab0cd0a3`（稽核 AES 全棧升級範圍，2026-12-24 01:11 起）及其 4 個 RCA lane、guardian（共 6 條）列為 `current_rca_boundary` excluded。

交付檔：`session-corpus.json`、`sessions.jsonl`（180 列）、`timeline.md`、`report.md`。`scripts/scan_pass1.py`、`scripts/extract_evidence.py`、`scripts/build_deliverables.py` 可重跑；41 MB 級 `_pass*.json` 僅為非交付 scratch，完成後已移除。

## 1. Executive verdict（先回答核心問題）

**「所有 AES 全棧 session 都只升級 AES 本體、從未升級 CKRS／Compiler／FDE」不成立；但「v1.0.0 這輪確實把大量應屬內鏈的能力集中到 AES 本體，而對應 child repos 的 0.7.0/0.5.0/0.4.0 沒有正式完成，且後來才開始補做」有很強 session 證據。**

分層裁決：

1. **v0.5（2026-12-20）**：AES v0.5.0 發布到 `shw097-team/AES` main/tag `v0.5.0`；同時在 nested `AES-CKRS` 建 `667b672`、`AES-PA-ASES` 建 `10135b6`，真實推到 AES repo 的 `aes-series/*` candidate refs，但未合上游、無 child tag/Release。
2. **v0.6（2026-12-21）與 v0.7（同日）**：**有實際、可驗證的內鏈升級完成**——CKRS 0.5.1、Compiler 0.3.5／FDE 0.1.1；接著 CKRS 0.6.0、Compiler 0.4.0／FDE 0.2.0；各有 nested repo commits、tags、push、GitHub Releases 與 runtime tests。這是對「內鏈從未升級」最強反證。
3. **v0.8／v0.9／v0.10／v0.11（12/21–12/22）**：只 bump AES 本體版本與 AMBP；三個 child 一直停在 CKRS 0.6.0／Compiler 0.4.0／FDE 0.2.0。仍以「AES 全棧」對外發布，child ZIP 只是舊版重打包；期間另有一筆 `AES-PA-ASES/src/pa_ases/compiler.py` 未提交修改。此段呈現「AES 本體主導、內鏈版本未同步」的漂移。
4. **v1.0.0／AMBP r14（12/23–12/24）**：AMBP r14 明定分層版本矩陣與責任 owner（130 REQ／208 DAG／228 AC），但 child 的 CKRS 0.7.0、Compiler 0.5.0、FDE 0.4.0 在截止前是**未提交 dirty draft／metadata bump**，不是正式 commit/tag/receipt；CKRS 0.7 runtime 仍 0.6.0 內容；Compiler/FDE plugin ZIP 是 skills/reference、不是獨立 Python runtime。AES v1 以 17 個 `*_v1.py` 加 `v1_audit.py` 自寫 OIRP／SBB／Knowledge／FDE 等能力，未 import/執行 child runtime——這是「窄化到 AES 本體」最強支持。
5. **v1.0.0 的 1.0.0 對齊嘗試**：00:36 助手口頭說要把三內鏈升到 1.0.0，00:38 真的把 manifest 改成 `1.0.0` 並改 CKRS allowlist/tests（工作樹試改），00:40 因 Owner 要求先 RCA 而把版本字串還原到 0.7.0/0.5.0/0.4.0；**未見任何 child commit、tag、push、Release 或正式安裝**。所以「實際在 CKRS/PA-ASES repo 完成 1.0.0 升級」為 **NO／UNVERIFIED**。
6. **截止前最新狀態（重要保留）**：`01a2a379` 在 01:26 後已開始把 ownership RCA 結論付諸 child repo：把 `knowledge_v1.py` 複製進 AES-CKRS、AES 改成 façade、PA `build-plugins.py` 版本改 0.5.0/0.4.0 並重包 ZIP；targeted test 2 passed，但 01:31 仍有測試因缺 AI 教程來源失敗，且到 01:33 **未見 child commit/push/tag/release**。因此最終 repo 是否已修補、是否會 commit/發布，應由 T04／T05／T06 以 01:33 後實際 repo 狀態讀回，本 T03 標 `UNVERIFIED`。

## 2. 納入／排除與可審計性

- `session_id` 採用唯一 `metadata.id`（rollout 檔名 UUID／state_5 `threads.id`）；原 JSONL 的 `metadata.session_id` 對子代理常是 root parent，重複不唯一，故另存為 `metadata_session_id`／`root_group`。
- 納入判準：cwd 在 AES_Workspace 或明確 AES 專案，且 user/assistant/tool 內容實質涉及 AES 全棧 AMBP 編制、定案、修訂、審查、升級、施工、驗收、發布，或把內鏈套件納入 AES AMBP。保留 supporting lanes（來源抽取、反證、外部研究、AI 教程抽取），因為其報告直接餵入 AMBP 版本決策。
- 10 個納入根：`AES_0.2`、`AES v0.5.0`、`AES 0.6.0`、`AES 0.7.0`、`aes-0.9.0`、`v0.11.0`、`v1.0.0 微重構研究`、`r13 整合升級 AMBP`、`r14 定案`、`v1.0.0/r14 施工與 RCA`。
- 排除重點：6 條 current RCA；129 條自動 Guardian review（含被歸入 CNPGP／APGGE 等排除根者；均非獨立 AMBP 決策）；CNPGP 5 根（含 `AES×CNPGP dogfood` 只寫 `cnpgp-dogfood`）；APGGE 5 根；`AES_0.2` 同根中 5 條較早的純 PA-ASES 上游研究子代理；E12/SUNF 根及其新子代理；GPT 並行安裝研究；其餘 CKRS/HY-LTK/CODEX研究/FHS_NEXT/new-chat/hermes 等。逐條理由與訊號計數見 `session-corpus.json`。

## 3. Session 對 CKRS／Compiler／FDE 的要求 vs 執行證據

| 期間／session | 對內鏈的要求（user／root） | 執行證據（命令、commit、測試、artifact） | 判定 |
|---|---|---|---|
| v0.2 `01a28c81` | 「完成 AES_PA-ASES × CKRS 全域整合升級，產出完整可用新版 AES」；AES 為 thin joint profile，不自造輪子。 | AES 本體 commit `8684c3f`→`76b0d91`→`ae75664`→`06da116` main/push；77→101 tests；child 只讀 baseline（CKRS 0.5.0/PA 0.3.4/FDE 0.1.0）；無 child commit/tag/release。 | **只升級 AES 本體；child 原封 baseline**。 |
| v0.5 `01a28f3c` | 做 AES_PA-ASES × CKRS 全域整合；AES-PA-ASES／AES-CKRS 為 frozen upstream 的 private copies，只能 candidate additive。 | CKRS candidate `667b672`（只讀 aes-handoff）、PA candidate `10135b6`（+423/-18 strict gate/receipts），AES repo series refs push（`aes-series/aes-ckrs/...`, `...pa-ases/...`）；AES main `f72472b` tag `v0.5.0`；145 pass／1 skip；無 child tag/Release，無上游修改。 | **child 有真實候選 code＋remote series ref，但未完成正式 child promotion**。 |
| v0.6 `01a29639` | 三藍圖全棧升級；AES 0.6.0、AES-CKRS 0.5.1、PA plugins 0.3.5/0.1.1；保持 upstream 唯讀。 | 三 repo commit `79a1863`／`3203256`／`5b8d819`；tags `v0.6.0`／`v0.5.1`／`pa-ases-blueprint-compiler-v0.3.5`／`pa-ases-fde-stack-v0.1.1`；push 成功（o3974）；4 GitHub Releases（o3984）；CKRS 106 pass、PA 674 pass 1 skip 1 deselected、AES 158 pass 1 skip；官方 isolated probe/install + LKG rollback。 | **實際完成 nested child 升級／發布**（remote refs 位於 `shw097-team/AES` 的 `aes-series/*`，不是上游 repo）。 |
| v0.7 `01a2976a` | R2-P8 全量修補：OIRP、AIKD、SBB、RCA Specialist、strict gate、handoff/tree pin；AES 0.7.0、CKRS 0.6.0、Compiler 0.4.0、FDE 0.2.0。 | 三 repo commit `164fe21`／`1323841`／`cca5fbe`（o4377）；tags（o4384）；push_all EXIT=0（o4399）；4 Releases（o4414）；AES 184 pass 2 skip、CKRS 122 pass、PA 750 pass 1 skip；官方 `codex plugin remove/add` 四插件（o4622/o4630），plugin list 讀回四者 installed/enabled（o4659）；GPT 升級包 4 ZIP＋SHA256SUMS；PA/ CKRS child source 真實新增 OIRP/SBB/RCA/AIKD runtime。 | **實際完成 nested child runtime 升級、發布、安裝、測試**（最強反證）。 |
| v0.8/v0.9 `01a298aa` | 「以 AES 全棧工程閉環升級藍圖，完整落地新版 AMBP，施工/升級 AES 全棧」。 | AES-only commit/tag/push v0.8.0、v0.9.0；AES 213 pass 2 skip、PA 750 pass 1 skip；Release 仍包 CKRS 0.6.0/Compiler 0.4.0/FDE 0.2.0；官方 CLI 只 update `aes@0.9.0`。 | **AES 本體／AMBP 升級；child 版本與 bytes 未升級**。 |
| v0.10/v0.11 `01a29b21` | 全棧 LOOP、FSAR、SBB/FSOC/FSAR 修補；v0.11 發布及 README/AGENTS 重構。 | AES-only `ac29948`／`c81cc30`／`6a11fa9`，tag/push/Release v0.11.0；277 pass 2 skip；full-scope ACCEPT；child 仍 0.6.0/0.4.0/0.2.0；一筆 PA `compiler.py` 6-line 修改（o6790）未提交；官方 plugin list 於次日 00:28 顯示 AES 0.11.0 + child 0.6.0/0.4.0/0.2.0。 | **只升 AES 本體；child 停留上一代**（且遺留未提交 child modification）。 |
| v1.0 R0 `01a2a1a2` | 微重構 R0 研究（AES、AES-CKRS、Compiler、FDE、AI 教程）。 | 只 push AES repo 內 research branches；R0 報告 `PLAN_ONLY`；觀察 CKRS 0.7 remote cache、AES-CKRS repo 0.6.0、PA compiler.py dirty；報告列 CKRS 0.7 vs pin 0.6 等 P0 未解。 | **研究／計畫文字；不是 runtime 或 child 升級**。 |
| r13/r14 `01a2a2e1`, `01a2a32c` | 建 AES v1.0.0 AMBP r13/r14，整合全部研究報告與教程；r14 要 130 REQ/208 DAG/228 AC。 | AMBP 包 only；18/18 自檢、fresh ACCEPT；r14 push research branch `dc8cc4d`→`b22b65f`；bundle `3bfb9bf0…`；未改 main/tag/Release；r13 自稱工具鏈掛 AES-CKRS 0.7.0/Compiler 0.5.0 但無 child commit/tag/receipt 證據。 | **AMBP 規格／研究包已建；不是 runtime；child 正式升級 UNVERIFIED**。 |
| v1.0 施工 `01a2a379`（01:26 前） | 全棧微重構施工、full-scope/FSAR、升格 v1.0.0、再檢查內鏈是否都 1.0.0、RCA 啟動。 | AES-only branch commits `c7fdb15`→`f0258ad`→`328e0e7`、332 pass 2 skip、51/51 full-scope ACCEPT；child 0.7.0/0.5.0/0.4.0 只為 dirty working-tree manifest＋ZIP／allowlist；00:38 試改 1.0.0、00:40 還原；無 child commit/push/tag/release；RCA lanes 確認 CKRS 0.7 runtime 仍 0.6.0、Compiler/FDE ZIP skills-only、AES v1 自寫 17 個 `*_v1.py` 加 `v1_audit.py`。 | **支持「v1.0 窄化到 AES 本體」；1.0.0 身體力行為 NO**。 |
| v1.0 `01a2a379`（01:26–01:33） | Owner ownership RCA 開始後，把知識層、Compiler/FDE 能力歸回 child。 | `#o5683` 複製 knowledge_v1 到 AES-CKRS；`#o5718` AES facade/child_runtime；`#o5854/#o5861` PA build-plugins 0.5.0/0.4.0 重建 ZIP；`#o5896` child test 2 passed；`#o5910` 仍有 FileNotFound 測試失敗；截止前無 commit/push/tag/release。 | **修補進行中；不得算完成；後續 UNVERIFIED**。 |

### 3.1 只寫進 AES repo 或計畫文字，vs 實際 child repo 完成

| 動作類型 | 有真實執行證據者 | 只在 AES repo／計畫／工作樹者 |
|---|---|---|
| CKRS 正式升級 | v0.6 `AES-CKRS` commit `3203256` + tag `v0.5.1` + push + Release + tests；v0.7 `AES-CKRS` commit `1323841` + tag `v0.6.0` + push + Release + tests；皆為 `shw097-team/AES` 的 `aes-series/aes-ckrs/main`／namespaced tag。 | v0.5 `667b672` 只在 series candidate ref（未 tag/Release）；v0.8–0.11 無 bump；v1 `0.7.0` 只是 dirty draft（runtime 仍 0.6.0 內容）；01:26 後 copy 進行中、無 commit。 |
| Blueprint Compiler 正式升級 | v0.6 `AES-PA-ASES` commit `5b8d819` + tags `pa-ases-blueprint-compiler-v0.3.5` + push + Release + PA tests；v0.7 `cca5fbe` + tag `...v0.4.0` + push + Release + tests；plugin ZIP built/released。 | v0.5 `10135b6` 只 candidate series ref；v0.8–0.11 無 bump；v1 `0.5.0` 只是 dirty manifest/ZIP、skills-only、無 runtime；01:26 後重建 ZIP 0.5.0 未 commit。 |
| FDE Stack 正式升級 | v0.6 `5b8d819` + tag `...fde-stack-v0.1.1`、Release；v0.7 `cca5fbe` + tag `...fde-stack-v0.2.0`、Release；tests 納入 PA 750 pass。 | v0.5 candidate 同 `10135b6`；v0.8–0.11 固定 0.2.0；v1 `0.4.0` dirty metadata/ZIP、skills-only；無 v1 child commit/release。 |
| 上游 `CKRS_Workspace`／`PA-ASES_Workspace` | 無。v0.5 Owner 政策明確凍結上游，只改 AES 系列私有副本；全部納入 session 對上游 workspace 的 write git／patch 證據為 0。 | 所有 child 變更都在 `AES_Workspace/AES-CKRS`、`AES_Workspace/AES-PA-ASES` 副本，遠端集中到 `shw097-team/AES` series branches/tags；不是上游 repo main。 |

## 4. git / plugin / zip / 測試證據索引

### 4.1 Git／發布

- **AES v0.5**：`01a28f3c#o9372` tag `v0.5.0`；`#o9376` push `main` `fcff6fd..f72472b`；`#o8758` child series refs push；`#o9436` ls-remote 讀回 `667b672`／`10135b6`；無 child tag。
- **AES 0.6.0**：`01a29639#o3951` 三 repo main commits；`#o3974` AES main/tag + CKRS/PA main/namespaced tags push rc 0；`#o3984` 4 Releases HTML URLs。
- **AES 0.7.0**：`01a2976a#o4377` 三 repo commit (`164fe21`／`1323841`／`cca5fbe`)；`#o4384` tags；`#o4399` `PUSH aes EXIT=0 / PUSH ckrs EXIT=0 / PUSH pa EXIT=0`；`#o4414` Releases 與 asset digest。
- **AES 0.9.0**：`01a298aa#o1680` push `main 98adb7e..c253a50`、tag `v0.9.0`；`#o2052` push `1dcf9df`。
- **AES 0.11.0**：`01a29b21#o13913` commit `c81cc30`；`#o13974/#o13991/#o13999/#o14038` remote readback main/tag `c81cc30`→`6a11fa9`、Release `v0.11.0` 4 assets、CI success；`#o14056` 本地仍 child 舊版。
- **v1.0.0**：`01a2a379#o4071` commit `f0258ad`；`#o4109` remote branch `research/aes-v1.0.0-fullstack-2026-12-23` `328e0e7`；**無 main/tag/Release**（lane C 通知 `#o4834`）。r14：`01a2a32c#o1756` 自述 push `dc8cc4d`→`b22b65f` 只 research branch。
- **v0.5–v0.7 child push 均在 `shw097-team/AES` 的 `aes-series/*` refs，不在上游 CKRS/PA-ASES repo；上游零寫入。**

### 4.2 Plugin cache／add／install

- **0.6.0**：`01a29639#o3497` isolated `CODEX_HOME=probe-home-ckrs`：`codex plugin marketplace add .`、`codex plugin add ckrs@ckrs-local` → list version `0.5.1`、installed/enabled true；`#o3505` installed tree hash match true；`#o3512` LKG rollback 到 0.5.0 成功；`#o4074`、`#o4195` 使用官方 `codex plugin remove/marketplace remove/add/plugin add` 更新全域 `codex-local-plugins`（AES 0.6.0、CKRS 0.5.1、PA 0.3.5/0.1.1）。
- **0.7.0**：`01a2976a#o4622` 官方 `& codex @args plugin remove ...` 移除舊四插件；`#o4630` `marketplace add` 三個新 root + `plugin add` 四插件；`#o4659` 官方 list 讀回：`aes@aes-local 0.7.0`、`ckrs@ckrs-local 0.6.0`、`pa-ases-blueprint-compiler@pa-ases-aes-local 0.4.0`、`pa-ases-fde-stack@... 0.2.0`，全部 `installed=true`/`enabled=true`；`#o4837` 再確認且插件 cache 版本相符。
- **0.9.0**：`01a298aa#o1985` 官方 CLI 只 remove/add `aes@aes-local 0.9.0`；child 三插件仍 0.6.0/0.4.0/0.2.0。
- **0.11.0**：`01a29b21` 未見官方 `codex plugin add` 命令；final 自述是 staged `codex-local-plugins/aes-0.11.0` + 切 `config.toml` source。下一日 `01a2a379#o4276` 官方 list 確認為 AES 0.11.0、CKRS 0.6.0、Compiler 0.4.0、FDE 0.2.0。
- **v1.0.0**：截止前無 `codex plugin add` v1 內鏈；`gpt-upgrade-2026-12-23-v100` 有 ZIP 產物，但 child ZIP 是 0.7.0/0.5.0/0.4.0 draft。`01a2a1a2` 曾從 `created-by-me-remote/ckrs/0.7.0` remote cache 讀 CLI（o974 → version 0.7.0），但同一 remote path 在 later `01a2a379#o5046` 已不存在，不能當成 repo 已發布的正式證據。

### 4.3 ZIP／plugin-dist／安裝物

- 0.6：`gpt-reinstall-2026-12-21-v060` 含 AES 0.6.0、CKRS 0.5.1、PA 0.3.5/0.1.1 四 zip；`01a29639#o3988` 重建 CKRS codex-plugin folder ZIP。
- 0.7：`gpt-upgrade-2026-12-21-v070` 四 ZIP 與 aggregate ZIP；`01a2976a#o4495` 複製四個目標 ZIP、`#o4531` 檢查 SHA256SUMS、`#o4559` 讀每個 plugin.json：AES 0.7.0、CKRS 0.6.0、Compiler 0.4.0、FDE 0.2.0；`#o4659` 官方 plugin list 驗證已掛載。
- 0.9：Release 6 assets：AES 0.9.0 plugin ZIP、CKRS 0.6.0 skills ZIP、PA compiler 0.4.0 ZIP、PA FDE 0.2.0 ZIP、fullstack aggregate、SHA256SUMS（`01a298aa#o2107`）。
- 0.11：4 assets：`aes-0.11.0-plugin.zip` 392,118 bytes SHA `abf8318a…`、manifest、notes、SHA256SUMS；內鏈三 ZIP 版本仍 0.6.0/0.4.0/0.2.0。
- v1：`release/aes-1.0.0-plugin.zip`、`gpt-upgrade-2026-12-23-v100/`（4 ZIP + SHA256SUMS）；CKRS 0.7.0 ZIP 含 tests、plugin.json hash 與工作樹曾不一致，PA ZIP 的 plugin.json CRLF 造成測試失敗（lane C 摘要 `01a2a379#o4834`；`01a2a57f-f8b5` 發現）。這些是 draft artifacts，不是 child release。

### 4.4 測試證據（全部僅 `TEST_ENV_ONLY`，不代表 host attestation／J5）

| Session／階段 | 實際輸出摘要（ordinal） |
|---|---|
| `01a28c81` v0.2 | 初版 77 passed（`01a28dc0-5972#o193` 101 passed, 1 skipped；fresh review #2 77 passed 後補至 v0.2 101） |
| `01a28f3c` v0.5 | clean-clone 129 passed, 1 skipped（`#o6414/#o6715`）；最終 `145 passed, 1 skipped`（`#o9364`） |
| `01a29639` 0.6 | CKRS `106 passed`（`01a29722-e239#o116`）；PA `674 passed, 1 skipped, 1 deselected`（`#o3861`）；AES `158 passed, 1 skipped`（`#o3898/#o3919`） |
| `01a2976a` 0.7 | 曾見紅：`1 failed, 276 passed...`? 本階段 `184 passed, 2 skipped`（`#o4184`）、`750 passed, 1 skipped`（`#o4201`）、CKRS `122 passed`（`#o4068`）；另 `17 passed`（`#o4367`）、AIKD 5 passed（`#o4783`） |
| `01a298aa` 0.9 | AES `213 passed, 2 skipped`（`#o1648`）；PA `750 passed, 1 skipped`（`#o1649`） |
| `01a29b21` 0.11 | 曾有 `1 failed, 276 passed, 2 skipped`（`#o13851`）後修補；最終 `277 passed, 2 skipped`（`#o13898/#o13906`） |
| `01a2a1a2` v1 研究 | 只作 R0 research：報告自述 `PLAN_ONLY`；無 v1 runtime 測試通過聲稱；曾觀測舊 r12 基線 `277 passed, 2 skipped`（引用，不是本 session 新跑） |
| `01a2a2e1` / `01a2a32c` r13/r14 | AMBP 套件 checks：18/18 PASS、fresh independent ACCEPT 0 blocking（`01a2a2e1#o1922`、`01a2a32c#o1756`）；是 AMBP 結構檢查，不等于 runtime／內鏈插件驗收 |
| `01a2a379` v1.0 | `332 passed, 2 skipped`、full-scope 51/51 ACCEPT、13 audits PASS（`#o4151/#o4190`）；這是 AES-only v1 repo 測試，未證明 child runtime 升級 |
| `01a2a379` 01:26–01:33 | `2 passed`（PA ownership test＋CKRS knowledge test，`#o5896`）；`test_req_110_positive` 因缺 `source/AI教程_1208/AI教程_1208_vol-01.md` 失敗（`#o5742`）；另因缺 `AIKD.zip` 失敗（`#o5910`）；完整 child regression 截止前未收斂／未 commit |

## 5. 最強支持 vs 最強反證

### 最強支持「窄化成 AES 本體／內鏈未同步」

1. **v1.0.0 專用模組集中在 AES**：ownership RCA 的 AES 實作落點 lane 直接指出 `oirp_v1`／`compiler_v1`（應屬 Compiler）、`knowledge_v1`（應屬 CKRS）、`sbb_v1`／`fde_v1`／`delivery_v1`（應屬 FDE）為 HIGH confidence 錯置；17 個 `*_v1.py` 加 `v1_audit.py` 皆未 import／執行 `pa_ases` 或 `ckrs_runtime`（`01a2a379#o5538`，lane 實作報告）。
2. **AMBP write scope 不排他**：`E01–E12` 全部使用 `src/aes; AES-PA-ASES; AES-CKRS; tests; plugin-dist; release` 廣 scope；`CORE01–CORE12` 只給 AES 本體；K／BC／FDE 以 family 粗粒度授 scope；v1 AC 指向 `v1/tests`，但 `dag.tsv` 無 task write_scope 包含 `v1/tests`（`01a2a379#o5530`）。
3. **child 0.7/0.5/0.4 不是正式完成**：lane C 直接列 CKRS 0.7 runtime 仍是 0.6.0 的 R2-P8 內容、Blueprint Compiler 0.5 ZIP 只有 8 個 skills/reference 無 Python runtime、FDE 0.4 ZIP 只有 10 個 skills/reference；三個新版本無 commit/tag/receipt；AES v1 尚未合 main、無 tag/Release（`01a2a379#o4834`、`#o5637`；`01a2a57f-f8b5#o...` lane 摘要）。
4. **0.8–0.11 只 bump AES**：四個連續版本（0.8/0.9/0.10/0.11）child 固定 0.6.0/0.4.0/0.2.0，無 child commits，但仍以「AES 全棧」發布；plugin list 於 0.11 次日仍讀回舊 child（`01a29b21`；`01a2a379#o4276`）。
5. **v1 對齊 1.0.0 只是工作樹試改**：00:38 修改三個 child manifest 1.0.0、CKRS allowlist/tests，00:40 還原，沒有 commit/tag/push/release/install。

### 最強反證「內鏈其實有升級完成」

1. **v0.6 是真實三 repo 升級、push、Release**：`3203256` CKRS 0.5.1、`5b8d819` PA 0.3.5/0.1.1，有 SHA/zip/install probe/LKG/Release 收據（`01a29639#o3951/o3974/o3984`）。
2. **v0.7 更是真實 runtime 修補到 OIRP/AIKD/SBB/RCA**：`1323841` CKRS 0.6.0、`cca5fbe` PA 0.4.0/0.2.0，AES 184／CKRS 122／PA 750 tests 通過；官方 plugin remove/add 全部四個安裝後 `plugin list` 讀回；Release assets digest 相符（`01a2976a#o4377/o4399/o4414/o4659`）。
3. **v0.5 也有 child candidate code＋remote series ref**：`667b672`／`10135b6` 真 commit、真 push 到 `shw097-team/AES` series refs，不是只有文件（`01a28f3c#o8758/o9436`）；只是未完成 child tag/Release。
4. **AMBP r14 文字未要求全部同號 1.0.0**：lane A/B 分析認為最終文獻是分軸版本＋相容綁定（Product、Plugin、schema、AMBP revision、tree SHA 分開）；AMBP `REQ-AES-107` 要版本矩陣與一致性，並沒有要求 CKRS/Compiler/FDE 都改叫 1.0.0（`01a2a379#o4834/#o4856` 等 lane 摘要）。因此「未同步成 1.0.0」本身不應直接判違反規格；真正問題是 child 0.7/0.5/0.4 的**實體內容／release/traceability**是否完成、是否由內鏈 owner 實作。

## 6. 缺口與不確定性

- **moving target**：`01a2a379` 在截止後仍可能在寫 child repos、commit/push/Release；本報告只到 `2026-12-24T01:33:00Z`，之後為 `UNVERIFIED`。T04/T05 需 fresh repo/git/遠端讀回，不能以本報告替代。
- **v1 child 正式狀態**：截止前 child 無 commit/tag/release；但有 dirty edits（CKRS handoff、plugin manifest；PA compiler.py、plugin manifests/ZIP、build-plugins）及 01:26 後新寫入的 knowledge_v1/facade/assure 等。它們是否等於「完成」須看正式 commit/tag/receipt/測試，不可只憑檔案存在。
- **上游 repo**：納入 session 無 `CKRS_Workspace`／`PA-ASES_Workspace` 的 write git／patch 證據；但這是由 session 工具紀錄推得，不能排除人工或其他 session 改上游。若要全稱「從未改上游」需 T04/T05 直接驗 repo。
- **remote cache 0.7.0**：`created-by-me-remote/ckrs/0.7.0` 在 12/23 曾可讀 version 0.7.0（`01a2a1a2`），12/24 01:07 路徑已不存在（`01a2a379#o5046`）；期間同步來源未證，不能當成 AES-CKRS repo release 或本機 codex-local-plugin 正式安裝。
- **AMBP 結構檢查 ≠ runtime 驗收**：r13/r14 的 18/18、ACCEPT、full-scope 等是 AMBP 文件／結構／工具檢查或 AES 本體 tests；不是 CKRS/Compiler/FDE 內鏈插件獨立 runtime、host attestation 或 J5。
- **部分子代理只做 supporting research**（外部 web、AI 教程抽取、來源盤點、反證），已納入因其為同一 AMBP 決策／版本施工服務；若 T06 要更嚴格區分「直接作者 vs 支援 lane」，可用 `sessions.jsonl` 的 `amdb_actions` 與 `notes` 再分層。
- **locator 截斷**：`sessions.jsonl` key_turns 的 excerpt 為去敏感後短摘錄（≤460 字），完整原句請按 locator 回原 JSONL ordinal 讀；scratch 已移除，重跑 `scripts/scan_pass1.py`／`extract_evidence.py` 可重建掃描（需設定相同 `AES_TASK03_CUTOFF=2026-12-24T01:33:00Z`）。

## 7. 核心 locator 清單（便於 T06 抽引）

| 主題 | locator |
|---|---|
| v0.5 child candidate commits / push | `01a28f3c#o7250`、`#o8758`、`#o9429`、`#o9436` |
| v0.6 三 repo commit / push / Release | `01a29639#o3951`、`#o3974`、`#o3984`；tests `01a29722-e239#o116`、`01a29639#o3861` |
| v0.7 三 repo commit / tags / push / Release | `01a2976a#o4377`、`#o4384`、`#o4399`、`#o4414`；plugin add/list `#o4622`、`#o4630`、`#o4659`；tests `#o4184`、`#o4201`、`#o4068` |
| v0.9 AES-only release | `01a298aa#o912`、`#o1680`、`#o2052`、`#o1985`；tests `#o1648`、`#o1649` |
| v0.11 AES-only release / 遺留 PA patch | `01a29b21#o13913`、`#o13974`、`#o14038`、`#o6790` |
| v1 R0 研究 / dirty child | `01a2a1a2#o803`、`#o1269`、`#o1335`、`#o3879` |
| r14 AMBP | `01a2a32c#o1756`；r13 `01a2a2e1#o1922` |
| v1 AES branch commit / remote | `01a2a379#o4071`、`#o4109`；lane C `#o4834` |
| v1 child version trial / revert | `01a2a379#o4455`（口頭要求）、`#o4487`（1.0 試改）、`#o4558`（還原 0.7/0.5/0.4） |
| ownership RCA 核心 | `01a2a379#o4872`、`#o5530`、`#o5538`、`#o5637`、`#o4834` |
| 截止前 child 補做（未 commit） | `01a2a379#o5683`、`#o5718`、`#o5854`、`#o5861`、`#o5896`、`#o5910` |
| 官方 plugin list 本地現況（00:28） | `01a2a379#o4276` |

