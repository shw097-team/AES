# T03 Timeline — Codex AES 全棧 AMBP sessions 與內鏈版本證據

> 擷取截止：`2026-12-24T01:33:00Z`（Asia/Taipei 09:33）。
> 範圍：783 個 rollout JSONL 檔（763 條唯一邏輯 thread）；納入 180 條、排除 583 條。完整 metadata／理由見 `session-corpus.json`，逐 session 摘要與 locator 見 `sessions.jsonl`。
> 下表 locator 簡寫為 `<session_id 前 8 碼>#ordinal=<ordinal>`；完整 JSONL 絕對路徑由 `session-corpus.json` 的 `included_session_metadata[].files[].file` 取得。

## 1. 主時間線（以 AMBP 編制／定案／發布 session 為主）

| 時間（UTC） | 主 session | AMBP／版本 | 已實跑動作與證據 | 內鏈（CKRS／Compiler／FDE）實況 |
|---|---|---|---|---|
| 2026-12-19 04:17–10:48 | `01a28c81-e809-7531-a9d3-bd2b83eebafb`（AES_0.2） | AES v0.1.0 → v0.2.0；AMBP `2026.12.19-r2` | 建 AES 新 repo、copy staging 至 `AES_Workspace/AES`、push `8684c3f→76b0d91→ae75664→06da116`（main，o2261/o2351/o3892/o4037）；最終 77→101 tests（回歸通過；`01a28dc0-5972#o193` 101 passed, 1 skipped） | 內鏈只是 baseline 私有副本：CKRS 0.5.0（tree `6fbabda2…`）、PA Compiler 0.3.4／FDE 0.1.0；無 child commit/tagg/release。AES 新增 bridge，但 child bytes 未升級。 |
| 2026-12-19 16:59–12-20 16:53 | `01a28f3c-b296-7fc0-81c7-b1490fbc36ab`（AES v0.5.0） | v0.3/v0.4/v0.5；AMBP r5/r6 | AES v0.4 commit `fcf73f6`／`009bf89`；v0.5 final main `f72472b`、tag `v0.5.0`、push/Release（o9372/o9376）；clean-clone 129 passed 1 skipped（o6414），最終 145 passed 1 skipped（o9364）；官方 plugin 安裝待下一階段 | child 有真實候選 commit：CKRS `667b672`（只讀 `aes-handoff` 擴充，`01a28f3c#o7250`）、PA-ASES `10135b6`（strict gate／receipts，+423/-18，`#o9429`）；已推到 AES repo 的 `aes-series/aes-ckrs/...`、`aes-series/aes-pa-ases/...` series refs（`#o8758`、`#o9436`）；**未合上游 main、無 child tag/Release**。 |
| 2026-12-21 01:34–06:44 | `01a29639-b74f-7f61-9e0a-f711056090cc`（AES 0.6.0） | AES 0.6.0；AMBP `2026.12.21-r7` | AES commit `fb68990`／`af5f365`／`0fee2b3`／`79a1863` 與 tag `v0.6.0`（o1720/o1814/o3951/o3955）；PA tests `674 passed, 1 skipped, 1 deselected`（o3861）；AES `158 passed, 1 skipped`（o3898/o3919）；CKRS `106 passed`（`01a29722-e239#o116`） | **實際 child 升級完成**：CKRS `3203256` tag `v0.5.1`（`#o3951`）、PA Compiler `0.3.5`／FDE `0.1.1` commit `5b8d819`（`#o3951`）；push 至 `shw097-team/AES` 的 `aes-series/aes-ckrs/main`、`aes-series/aes-pa-ases/main`（`#o3974`）；建 4 個 GitHub Releases（`#o3984`）。原始 `CKRS_Workspace`／`PA-ASES_Workspace` 未改。 |
| 2026-12-21 07:04–12:42 | `01a2976a-c390-7e72-a339-7ba82b9a1a15`（AES 0.7.0） | 0.6.0→0.6.1→0.7.0；AMBP r8（`2026.12.21-r8`） | 三 repo 同日 commit：AES `164fe21`、AES-CKRS `1323841`、AES-PA-ASES `cca5fbe`（`#o4377`）；tags（`#o4384`）；`push_all.py` PUSH aes/ckrs/pa EXIT=0（`#o4399`）；4 Releases（`#o4414`）；AES `184 passed, 2 skipped`、PA `750 passed, 1 skipped`、CKRS `122 passed`（o4184/o4201/o4068） | 這是全程最強「實際升級內鏈」證據：CKRS 0.6.0 AIKD/evidence/strict handoff、Compiler 0.4.0 OIRP、FDE 0.2.0 SBB/RCA runtime；原始碼 patch 與 runtime tests 都存在。官方 `& codex @args plugin remove` 舊四插件（`#o4622`）、`marketplace add`+`plugin add` 新四插件（`#o4630`），`codex plugin list` 讀回 AES 0.7.0/CKRS 0.6.0/Compiler 0.4.0/FDE 0.2.0 全部 installed/enabled（`#o4659`；`#o4837`）。 |
| 2026-12-21 12:57–14:38 | `01a298aa-a80b-7122-84a7-a2fddecfd1ce`（aes-0.9.0） | v0.8.0 → v0.9.0；AMBP r9→r10 | AES-only commits：`98adb7e→c253a50` v0.9.0、tag/push（`#o867/#o912/#o1673/#o1680`）、`1dcf9df` final（`#o2052`）；AES tests `213 passed, 2 skipped`（o1648）；PA 750 pass／1 skip；官方 CLI 只更新 `aes@aes-local 0.9.0`（`#o1985`） | **無 child commit／版本 bump**；仍 CKRS 0.6.0、Compiler 0.4.0、FDE 0.2.0。Release 重新打包的是這三個舊版本 child ZIP。 |
| 2026-12-22 00:26–18:25 | `01a29b21-28d8-7030-a305-b80b25378887`（升級 AES 全棧 v0.11.0） | v0.10.0 → v0.11.0；AMBP r11→r12 | AES-only commits `ac29948`、v0.11 delivery `c81cc30`、metadata `6a11fa9`；push／Release v0.11.0（`#o13951/#o13974/#o14038`）；最終 `277 passed, 2 skipped`（o13898/o13906）；full-scope ACCEPT、Mission E2E ACCEPTED | 無 child 版本升級；仍 0.6.0/0.4.0/0.2.0。另在 `AES-PA-ASES/src/pa_ases/compiler.py` 加 6 行 SBB decision→PACK04 投影（`#o6790`），**未見 commit/push/packaging，之後一直呈 dirty**。下一日 00:28 官方 `codex plugin list` 確認本地仍 AES 0.11.0/CKRS 0.6.0/Compiler 0.4.0/FDE 0.2.0（`01a2a379#o4276`）。 |
| 2026-12-23 06:44–12:18 | `01a2a1a2-fad0-70e1-8007-55049b5f0ceb`（AES v1.0.0 微重構升級研究） | R0 研究包；非 v1 runtime | 建立並 push 多個 **AES repo 研究分支**（`#o803/#o1269/#o1678`）；R0 報告明言 `PLAN_ONLY`、不是 v1 AMBP/Release；讀回 CKRS 0.7.0 remote cache 與 AES-CKRS repo `plugin.json 0.6.0` 並存；觀察 `AES-PA-ASES` 工作樹 `M src/pa_ases/compiler.py`（`#o1335`） | 沒有任何 child commit/tag；工作樹 CKRS 0.7.0／PA 0.5.0/0.4.0 僅 metadata draft；報告承認 CKRS 0.7 vs pin mismatch、PA plugin-dist 標籤/ZIP 錯位、dirty compiler.py 未處理（`#o3879`）。 |
| 2026-12-23 12:31–15:08 | `01a2a2e1-62d1-7c02-ae47-708916e2a236`、`01a2a32c-7ec7-7b12-bf4e-cabef32b5485` | AMBP r13 → r14 定案；130 REQ/208 DAG/228 AC | `01a2a2e1` 建 AMBP 套件於 `research/aes-v1.0.0-ambp-microrefactor-2026-12-23`，18/18 自檢、fresh ACCEPT（final `#o1922`）；`01a2a32c` r14 定案，bundle `3bfb9bf0…`、review ACCEPT、push research branch commit `dc8cc4d`、remote `b22b65f`（final `#o1756`）；**未改 AES main、未建 tag/Release** | r13 final 宣稱工具鏈掛載 AES-CKRS 0.7.0/Compiler 0.5.0（`#o1922`）；但同一時間 AES-CKRS／AES-PA-ASES 仍無相應正式 commit/tag/receipt。 |
| 2026-12-23 15:21–2026-12-24 01:33+ | `01a2a379-81fe-78e3-a254-c21002732e9f`（執行 AES 全棧微重構升級） | v1.0.0 construction；AMBP r14；後半 ownership RCA | AES-only commit `c7fdb15`→`f0258ad`（delivery）→`328e0e7`（readback），push branch `research/aes-v1.0.0-fullstack-2026-12-23`（`#o4071/#o4109`）；回歸 `332 passed, 2 skipped`、full-scope 51/51 ACCEPT（上述 messages／pass2）；**no main/tag/Release** | 15:29 直接改 child manifest 0.7.0/0.5.0/0.4.0 並建 ZIP（`#o327`）；15:54 改 AES-CKRS `ckrs_module.py` 允許 0.7.0（`#o1105`）；00:26 用戶授權升格發布後，00:36 助手稱要把三內鏈升 1.0.0（`#o4455`），00:38 實際把三 manifest 改 `1.0.0`（`#o4487`），00:40 助手改口先 RCA 並把版本字串還原 0.7.0/0.5.0/0.4.0（`#o4543/#o4558`）；**全程未見 child commit/tag/push/Release**。00:42 lane 報告：`CKRS 0.7.0` 只是未提交 draft、runtime 仍 0.6.0 內容；Compiler/FDE ZIP 只含 skills/reference、無 Python runtime；AES v1 18 模組自寫 child 能力（`#o4834/#o5530/#o5538/#o5637`）。01:00 用戶要求 ownership RCA（`#o4872`）；01:08–01:19 4 個 ownership lanes 讀出 AMBP 有指定 owner 但 write_scope 寬、無 capability 級排他、v1 AC 指向 `v1/tests` 卻無 task scope。**01:26 後**開始真正寫 child：複製 `knowledge_v1.py` 到 AES-CKRS（`#o5683`）、AES 改為薄 façade（`#o5718`）、PA `build-plugins.py` 改 0.5.0/0.4.0 並重建 ZIP（`#o5854/#o5861`）；targeted child tests `2 passed`（`#o5896`），但 01:31 `test_req_110_positive` 因缺 `AI教程_1208_vol-01.md`／`AIKD.zip` 失敗（`#o5910`）；截止前 child 仍無 commit/push/tag/release，後續 UNVERIFIED。 |

## 2. 被排除的邊界（不計入 180）

| 類別 | 代表 session／根 | 理由 |
|---|---|---|
| `current_rca_boundary` | `01a2a598-8c8b-7962-a368-3ea4ab0cd0a3` 與 4 個 RCA lane＋guardian（6 條） | 就是 2026-12-24 01:11 起的「稽核 AES 全棧升級範圍」RCA 工作 session；依 T03 指示排除，不冒充 AMBP 編制。 |
| `cnpgp_dogfood_only` | `01a2946f-...` 根及 7 條子／guardian | 只寫 `CNPGP_Workspace` 與 `AES_Workspace/cnpgp-dogfood`，未改 `AES/AMBP`。 |
| `cnpgp_only` | `01a29773…`、`01a297f4…`、`01a298ba…`、`01a29d33…` 各根 | 純 CNPGP AMBP／版本／發布；即使工具鏈是 AES 全棧，編制對象不是 AES。 |
| `apgge_only` | `01a29e90…`、`01a2a029…`、`01a2a17b…`、`01a2a2e3…`、`01a2a36f…` 各根 | 純 APGGE 研究／審查／施工／診斷。 |
| `pre_aes_pa_ases_research_only` | `01a28c88-*` 5 條子代理 | 同一 `AES_0.2` 根中較早的 PA-ASES 上游升級研究；還未轉入 AES，不涉及 AES AMBP。 |
| `e12_sunf_research_only` | `01a2a376…` 根及新子代理（含 01:28–01:32 新檔） | E12-CRE／SUNF-VNMCE 研究，不是 AES AMBP。 |
| `gpt_parallel_install_research` | `01a2a271-...` | 新舊 GPT 並行安裝研究，不是 AMBP。 |
| 其他非 AES cwd／自動 Guardian | CKRS_Workspace、HY-LTK、CODEX研究、FHS_NEXT、new-chat、hermes 等 | 逐條列於 `session-corpus.json/excluded_sessions`，含訊號計數與理由。 |

## 3. 版本演進一句話

- **v0.2**：只有 AES 本體從 v0.1→v0.2；child 是 baseline。
- **v0.5**：AES v0.5 發布；child candidate commits 真存在且推到 AES repo 的 `aes-series/*`，但不是 child main/tag/Release。
- **v0.6 / v0.7**：真正同步升級三個 nested child repos，且有 commit/tag/push/Releases/runtime tests（最強反證）。
- **v0.8 → v0.11**：只 bump AES 版本與其 AMBP；child 固定在 CKRS 0.6.0／Compiler 0.4.0／FDE 0.2.0，只有一處未提交 PA compiler.py 修改。
- **v1.0.0 / r14**：AMBP 文字要求分軸版本矩陣與責任指定，但 child `0.7.0/0.5.0/0.4.0` 主要是 dirty metadata draft；v1 runtime 大量自寫於 AES `src/aes/*_v1.py`。截止 01:33 才剛開始把對應能力搬回 child repos，尚未 commit/push/tag/release，故最終是否「只窄化 AES 本體」應由 T04/T05/T06 以當前 repo 驗證續判。
