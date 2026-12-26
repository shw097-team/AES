# L3 唯讀紅隊反查報告

**受審報告**：`source/AUDIT/AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md`（以下簡稱「主報告」）

**反查時間**：2026-12-26 20:20–20:36 +08:00（所有 live 數字均標註觀測時間）

**角色邊界**：本 lane 全程唯讀；未執行 gate、validator、pytest 或任何會改寫受審 repo 的指令；只在 `research/aes-convergence-link-optimization-2026-12-26/lanes/L3-audit-recheck/` 寫入交付。

**路徑縮寫**：本文的 `E12ROOT` 指實際絕對路徑 `C:\Projects\Agent_Workspace\E12 & SUNF-VNMCE_Workspace\AES_CKRS_LOOP_E12_CRE_KAF_BLUEPRINT_2026-12-25\ambp-full-reaudit-2026-12-26`；`rollout-2026-12-26T08-39-03-01a2afc9-6dab-70a0-8766-c994fa359d16.jsonl` 與 `rollout-2026-12-26T10-34-45-01a2b033-5c3f-72c2-af77-cc16d849f7a5.jsonl` 均位於 `C:\Users\user\.codex\sessions\2026\12\26\`。

## 0. 白話裁決

主報告的方向（分級驗證成本、消除重封稅、阻止打地鼠、量測價值）基本成立；r20 的**收據數字與封存完整性也大體對得上**。但這份報告**不能原樣當成施工決策基線**，因為它同時有：

1. **可重現的數字/欄位錯誤**：例如結案後呼叫數 `+346` 實為 `+566`、r20 subject `910` 實為 `911`、finding `53/9/47` 實為 `55/8/47`、`workstreams 4 棵整樹複本` 實為 4 目錄但 3 個非空、`research 66 目錄` 其實是 66 個即時項目（含檔案）。
2. **把治理指令誤寫成硬 gate**：`AGENTS.md` 與 `r20 HANDOFF` 的確要求任何 subject 變更重跑 full-scope，但 `release_gate_r16.py` 沒有直接驗 r20 full-scope/FSAR/anchor；CI 也只做 manifest 驗證＋預設 `tests` pytest。這是「政策上的全量」，不是「自動強制的全量」。
3. **低估了並行施工風險**：主報告的 Wave 0 建議「立即搬移頂層」，但頂層 `GOAL.md`/`PLAN.md`/`TASKS.md` 正被一個仍活動的雙 AMBP 工作流引用（`TASKS.md:13` 仍是 `IN_PROGRESS`）；同時 20:13–20:20 有 r21 施工腳本直接在頂層生成並修改 `E12 & SUNF-VNMCE_Workspace` 的進行中 subject。本次觀測期間頂層計數由 20:24 的 103 變成 20:35 的 90，代表有另一個 writer 在清理；立即搬移很容易踩到活檔案。
4. **P3「372 個 zip 內容定址去重」與既有不可變邊界直接衝突**：AES/PA/CKRS 三 repo 已追蹤 66 個 ZIP 路徑；372 個 ZIP 中有 54 個重複群、348 個重複參照，多數位於 `release/`、`workstreams/`、historical snapshots。去重會破壞 release-pin、manifest、ZIP 位元釘選與歷史路徑；不能把它降成 P3 家務。
5. **外部證據不滿足主任務的 2026-12-01 切割**：主報告列出的 Meta/Google/OSS-Fuzz 錨點分別是 2018、2016、2021 資料；唯一近期的 arXiv `2610.04433` 依 web_search 回傳為 **v2, 2026-11-18**，也早於 12-01。另 Meta 的 Predictive Test Selection 是 ML 排序＋依賴圖，不是「純依賴圖選取」的實證，不能直接拿來保證 affected-only 的召回率。

因此建議：**保留主報告作為 problem/RCA 草案；先修正 errata 與 gate 條款，再重排 P0–P3；Wave 0 改成有凍結清單的 cutover，Wave 1 做成 additive r21 收據，不可覆寫 r20 歷史證據。**

---

## 1. r20 收據與版本：哪些是真的

下列項目經獨立重算/重讀，對得上：

| 項目 | 反查值 | 主要定位 |
|---|---|---|
| AES 版本/版本線 | `1.1.2` / `r20-20261226` | `AES/CLOSEOUT.md:1-8`、`AES/version.stdout` 捕獲 `research/aes-convergence-link-optimization-2026-12-26/evidence/toolchain/aes-version.stdout.txt` |
| r20 subject | `220d2ac4…`，**911 files** | `AES/evidence/r20/full-scope/acceptance-result.json:1-134`、`snapshot-MANIFEST.json:3,4566-4567`、`CLOSEOUT-AMBP-R20-CKRS-090-PROMOTION-2026-12-26.md:17-23` |
| full-scope | `87/87`、29 REQUIRED outcomes、`FULL_SCOPE_ACCEPTED`、errors `[]` | `acceptance-result.json:8-9,12-134` |
| FSAR | `ACCEPT`、0 blocking、6 advisory | `AES/evidence/r20/full-scope/fsar-review.json:2-38,90,148` |
| AES tests | pytest log 計數 554 個 `.`、3 個 `s`；exit 0 | `AES/evidence/r20/tests/pytest-aes-full.txt:1-8`、`pytest-aes-full.receipt.json:1` |
| CKRS tests | 153 passed | `AES-CKRS/releases/ckrs-0.9.0-pytest.txt` 尾行、`ckrs-0.9.0-pytest-receipt.json` |
| mutants | 34/34、all_rejected true | `AES/AMBP/r20/evidence/R20-NEGATIVE-TESTS.json:2-6` |
| manifest | 3,577 entries，SHA `53c5d61f…706a29` | `AES/DELIVERY-MANIFEST.json:4-6`；本 lane 重算 SHA/entry count 相符 |
| AES ZIP | 6,064,392 B、766 files、SHA `6961af1f…9ae5` | `AES/evidence/r20/remote/readback-verify.json:9-11`；本 lane 以 zipfile/hash 重算相符 |
| CKRS ZIP | 281,104 B、58 files、SHA `72b71c89…7692` | `AES-CKRS/releases/ckrs-0.9.0-skills-plugin.zip`；重算相符 |
| CKRS manifest/tree | `c49a420b…b858` / `7ed12f86…e6aa` | `AES-CKRS/VERSION.json:400-426`；以 `binding_v1.ckrs_tree_digest` 重算相符 |
| secret scan | 0 findings、9,438 repo files + 6,071 ZIP members、exact-token CHECKED | `AES/evidence/r20/security/secret-scan.json:5-6,183-187` |
| PA versions | Compiler `0.6.1`、FDE `0.5.1` | `AES/core/AES.lock.json:58-76`、`codex-local-plugins/fullstack-v112-20261226/.../plugin.json`；注意 CLI `--version` 只印 `pa-ases 0.1.0`，那是 CLI 套件版本，不是元件版本 |
| 本地 refs | AES `main`/branch `037a561…`；tag `v1.1.2` → `1aa03c0…`；CKRS `b6f53da…`/tag `v0.9.0`；PA `fa3b463…`；三 repo clean | `git status --porcelain` 與 `git log` 唯讀檢查；`FINAL-REMOTE-READBACK-2026-12-26-r20.json:15-17,41` |

**重要限定**：

- 這些全都是**本地 `TEST_ENV_ONLY` 收據層**。GitHub release 在 `CLOSEOUT-AMBP-R20…:98-99` 明載 `prerelease=true`；主報告雖在 table 寫了 ceiling，但結論句「已結案發布」容易讓讀者以為是正式 production/qualification。建議所有摘要都保留 `LOCAL_TEST_ENV_ONLY`。
- `AES/evidence/r20/remote/readback.json:15-23` 的 remote SHA 是 release commit `1aa03c0`（19:31 觀測）；final evidence commit `037a561` 的 remote main/branch 是在 root `FINAL-REMOTE-READBACK…:15-17,41` 另記。這不是矛盾，但主報告只列「remote readback 相符」而沒區分 release 與 evidence follow-up commit，屬證據粒度不足。
- `AES-CKRS` **沒有任何 configured remote**（`git remote -v` 為空），`AES-PA-ASES` 亦然；所以「公開 remote 刻意未 push」比較準確的講法是「本 workspace 的 CKRS repo 無 configured remote；歷史公開 repo 未由本次處理」，而不是已驗證某個 configured remote 保持未變。
- Hermes `1.1.2` 的 29/29 最終收據 `hermes-aes-fullstack-trial-2026-12-26-final/trial/logs/RUN-SUMMARY.json:4-13` 時間是 **20:02:26**，晚於主報告 19:47 快照；可證明現在有 Hermes profile 試跑，但不能支撐「19:47 已有最終 Hermes 1.1.2 收據」。而且那是同一台 PC 的 Hermes profile，不是獨立第三地。
- **VM Muse 仍 1.0.0**：主報告來源寫 `PC 試跑證據＋MEMORY`，但本 workspace 無可引用 MEMORY 條目；`MUSE-EDITION-2026-12-24` 只能證明 12-24 的 1.0.0 基線，不能證明 12-26 Muse 現況。此項判 `INSUFFICIENT`，不能當已驗證事實。

---

## 2. Codex session 實測：主報告哪些數字對、哪些錯

計數口徑：讀取 `C:\Users\user\.codex\sessions\2026\12\26\*.jsonl`，把 `response_item.payload.type` 為 `function_call` 或 `custom_tool_call` 視為一次工具呼叫；時間以 rollouts 的 UTC timestamp 換算 +08；快照截止 19:45/19:47、結案點 14:58、升級任務 15:04。

### 2.1 08:39 AES 主修補 session

檔：`rollout-2026-12-26T08-39-03-01a2afc9-6dab-70a0-8766-c994fa359d16.jsonl`

| 主張 | 反查 |
|---|---|
| 08:39 起、19:45 約 11h06 | 第一筆 `2026-12-26T00:39:44Z`＝08:39:44；至 19:45＝11h05m16s。**VERIFIED** |
| 19:45 1,766 次呼叫 | 截止 11:45Z 累計工具呼叫 `1766`（function_call + custom_tool_call）；19:47 亦為 `1766`。**VERIFIED** |
| compaction 3 次 | rollout 內有 3 則 `Context Checkpoint Summary`（本地 11:13:52、15:05:39、18:56:59）。**VERIFIED**（未有獨立 compaction event type，故以 summary 計） |
| 第三段 task 仍跑 | `task_started` 本地 08:39、15:04、18:37；第 4 段 19:52 才開始，19:45 確實在第 3 段。**VERIFIED** |
| 15 時段單小時 278 呼叫、全日最高 | 本地 15 點時段 278；其他最高為 09 點 265、11 點 215、19 點 186。**VERIFIED** |
| **14:58 結案後 +346 次呼叫（約 4.8h）** | 14:58 前累計 `1200`；19:45 累計 `1766`；差額 **`566`**，不是 346。若從 15:04 任務開始算到 19:45 則為 `564`。**CONTRADICTED**。346 只有在裁掉約 8.7 小時前才出現（累計 1420 約在 15:43），與「14:58 結案後」不符。 |
| session 最後狀態 | 20:05:38 結束，總呼叫 `1819`。這表示主報告 19:45「仍在跑」只是一時快照，非最終形狀。 |
| 每呼叫重讀約 44 萬 cached tokens | 19:45 截止的 `token_count` 樣本平均 `cached_input_tokens=537,299`（中位 584,448）；全 session 平均 `531,685`。**99.38% cached** 這個數量級成立，但「約 44 萬」在原始 token_count 口徑下偏低；可能是另一種切法，未給定義。判 **QUALIFIED**。 |

### 2.2 10:34 雙 AMBP session（仍在活動）

檔：`rollout-2026-12-26T10-34-45-01a2b033-5c3f-72c2-af77-cc16d849f7a5.jsonl`

- 第一筆 10:38:11；19:47 截止累計 **918** 次呼叫、**33** 次 `spawn_agent`。主報告的「逾 9h／918／spawn 33」在 19:47 快照 **VERIFIED**。
- 20:27:53 截止已變 **1017** 次呼叫、**37** 次 spawn；即主報告 snapshot 後仍繼續增長。其「最終結案形狀 INSUFFICIENT」的保留正確。
- 17 時段兩個 session 都是 0 次呼叫（主 session hourly: 16→70、17 無、18→73；dual: 16→70、17 無、18→28）。主報告「牆鐘含等待/暫停」有原始 rollout 支撐。

### 2.3 雙 AMBP 審查輪次：主報告明顯落後現場

`E12 & SUNF-VNMCE_Workspace/.../ambp-full-reaudit-2026-12-26/assurance/independent-review-receipt-v*.json` 實讀：

- v6..v11 blocking 正好是 `5, 2, 3, 2, 4, 3`；所以子序列存在。
- 但 v12=5、v13=6、v14=3、v15=1、v16=`ACCEPT_DESIGNATED_PARALLEL_REJECT_BLOCKERS_REPAIRED`（blocking 3）、v17=2、v18=2（**19:36:46，已在主報告 19:47 快照前**）、v19=3（19:55）、v20=3（20:18）。
- 因此「R14 仍 REJECT／七輪枚舉／14+ 輪未結案」是**過時且低估**：19:47 至少已有 18 張 receipt；現在有 20 張，v20 仍 REJECT。blocking 軌跡**不是單調遞減**。
- 20:18 r21 腳本把契約 review budget 延成 `R12–R21` 十輪（`CONVERGENCE_ACCEPTANCE_CONTRACT.json:11-26`）；主報告的「下一大型 AMBP blocking 單調且 ≤6 輪」與目前 20 輪現實差距很大。

### 2.4 CMITP 與其它

- CMITP 主 session 17:50–20:13 有 402 次呼叫；但主報告的「45 分結案 84 分、19:17 R2、fresh BLOCKED 7、暫評 80」沒有在 workspace 留下可重讀的 score receipt；本 lane 不採用這些分數作已證實事實。判 **INSUFFICIENT**。
- CMITP 19:47 前的工具呼叫中，未見真正執行 `aes orchestrate`、`jit-claims`、`jit-deliver` 或 grant 流程的 CLI；只看到一次 `orchestrate` 的 help 查詢（session 01a2b1c2 line 29，09:52:48Z）。這支持「治理命令未實際跑」；但「節點先標 DONE 後交貨」「web-fetch 被擋後自建腳本」未有本 lane 可驗證的原始路徑，故整項判 **QUALIFIED**，不可寫成全 VERIFIED。
- `MUSE` 相關 local `memory` sqlite (`~/.codex/memories_1.sqlite`) 可讀表為空/無 Muse 條目；主報告的 MEMORY 無可重現 locator。

---

## 3. Workspace 衛生與版本入口

### 3.1 頂層真相確已分叉

- `README.md:1` 標題仍是 `AMBP r17`；`CLOSEOUT.md:1`、`HANDOFF.md:1` 也仍是 r17。`AES/README.md:3-8` 已是 1.1.2/r20。**主報告正確。**
- 但 root 同時有 r20 的 `CLOSEOUT-AMBP-R20…`、`HANDOFF-AMBP-R20…`、`PROMOTION-AUDIT-...r20` 等檔。新 session 若照 root README 的入口走，確實會先讀到 r17；這是一個**入口契約分叉**，不只是資訊不存在。
- root `GOAL.md:1`, `PLAN.md:1-17`, `TASKS.md:1-15` 是**另一個正在進行中的雙 AMBP 任務**，不是 r17/r20 closeout 文件；`TASKS.md:13` 仍是 `M09 IN_PROGRESS`。Wave 0 的「搬移頂層舊代散檔」若用寬鬆 pattern 或整層清理，會直接動到這個 active loop 的控制文件。

### 3.2 Live 盤點（與主報告 19:47 快照分開）

| 主報告 19:47 主張 | 本 lane 觀測 |
|---|---|
| 頂層 91 項 | 20:24 為 **103**（68 files + 35 dirs）；20:35 為 **90**（55 files + 35 dirs）。期間 r21 暫存檔被另一方清理；20:13–20:20 曾觀測到 `_r21_probe.py`、`_r21_scanall.py`、`_r21_apply_narratives*.py`、`_r21_patch_gate_test.py`、`_recompute_pins.py`、`_tmp_*_r21*` 在頂層，目標皆是 `E12 & SUNF-VNMCE_Workspace/.../ambp-full-reaudit-2026-12-26`。91 可作 19:47 快照，但 live value 不是常數，不能拿「91」做施工假設。 |
| 全樹 56,771 項目 | 20:25 重算：全樹 entries 70,376（files 58,447 + dirs 11,929）；排除 `\.git\` 路徑後 entries 59,988（files 49,002 + dirs 10,986）。無原始 lane-B 計數定義，**NOT_VERIFIED**。 |
| **372 個 zip** | 20:24 重算 **372**；tracked ZIP 路徑 AES 41 + CKRS 13 + PA 12 = 66。ZIP SHA 重算發現 54 個重複群、348 個重複參照（最大群 19 份），大量在 `release/`、`workstreams/`、`research/.../snapshot-*`。數字正確，但後果見 §6。 |
| **workstreams 4 棵整樹複本** | `workstreams/` 有 4 個 directory（loop-r3、r16ws、r17impl、r17ws），但 `loop-r3` **0 children**；r16ws 4,250 files、r17impl 15,111 files（含 research/source）、r17ws 4,353 files。不是 4 棵等價整樹複本。**CONTRADICTED**；應寫「4 個目錄、3 個非空 worktree-like copies」。 |
| **research 66 目錄** | 20:25 `research` 直接子項 67 個＝48 dirs + 19 files；我們新 run dir 是 20:20 才出現，故 19:47 很可能是 **66 個即時項目**，不是 66 個目錄。這是欄位名錯誤（entry vs dir）。 |
| 頂層 README/CLOSEOUT/HANDOFF 停 r17 | `README.md:1`、`CLOSEOUT.md:1`、`HANDOFF.md:1` 均 r17；**VERIFIED**。 |

---

## 4. 主報告 12 問題逐項裁決

| # | 主報告主張 | 裁決 | 反查要點 |
|---|---|---|---|
| 1 | R2 重封 41 分零修復；6h16 中約 1h 純稅；HANDOFF 明令任何改動開 r21 全套 | **INSUFFICIENT / QUALIFIED** | 41m、6h16、1h 的來源 lane-A 不在 workspace（`C:\Users\user\workspace\aes-convergence-2026-12-26` 不存在），沒有起訖定義與原始 timing ledger；r19 log 只能看出多輪 freeze/re-seal（如 `ambp-r19-freeze-r2.log` 11:58→`secret-scan` 12:34），不足以精確重算 41m/1h。`HANDOFF-AMBP-R20…:83-85` 明令任何 product/code/doc 變更走新 additive revision＋fresh full-scope/FSAR/anchor/manifest/secret scan/release gate；但這是**政策指令**，不是自動硬 gate（見 §5）。 |
| 2 | R1 2.3 分/3.3k tok → R4 5.3 分/10.7k tok；約 44 萬 cached/call | **INSUFFICIENT / QUALIFIED** | R1/R4 的切分與 per-item 分母未留原始資料；無法重算 2.3/5.3、3.3k/10.7k。raw rollout 可證 `main` 19:45 平均 cached≈537k、全 session cached ratio 99.38%；dual≈489k、99.21%。「99%+ cached」真，「44 萬」近似值未重現。 |
| 3 | 打地鼠：黑名單、無同族熔斷、無 fuzz、無嚴重度地板；ut 縮寫級 blocking；fuzz/property 全 session 零出現 | **QUALIFIED / 部分 CONTRADICTED** | r19/r20 的 AMBP 證據與目前 20 輪 REJECT 顯示反覆修補確實存在；但「fuzz/property 零出現」不對：當前雙 AMBP harness `test_ambp_gate.py:623` 已有 `test_007_property_fuzz_gate_parity`，且 r21 patch 是往既有 property/fuzz test 加 probe。是否有真正隨機 fuzz、是否有自動熔斷/嚴重度地板，主報告未給可重現 grep/receipt；「ut 縮寫」案例無 locator。 |
| 4 | 15:04 收尾→r20；subject 848→910；15 點 278；結案後 +346 | **CONTRADICTED（部分真）** | 15:04 `task_started`、15 點 278 真；r19 848 → r20 **911**（`snapshot-MANIFEST.json:3`、`CLOSEOUT…:17`），不是 910；14:58→19:45 實為 +566 不是 +346。 |
| 5 | 09:43 文件先宣告 RELEASED，11:56 仍 FAIL，靠 FSAR REJECT 兜底 | **VERIFIED** | rollout 01:42–01:43Z（09:42–09:43 本地）在 README/AGENTS/CLOSEOUT patch 寫入 `1.1.1`/`RELEASED`（line 2254 等）；`evidence/r19/audit-run/logs/remediation-aes-full-r4.log` mtime 11:56:14，尾段 8 failed；round1 FSAR 12:50 給 REJECT 7 blocking。 |
| 6 | 53 lane findings、登記冊 47、9 項消失、後補 62 | **CONTRADICTED（核心丟項真）** | `independent-r19-review-round1-reject/fsar-review-raw.md:67,119` 與 reviewer-output 明寫 **55** findings vs **47** register、**8** 個 ID 缺失（L2-02/L2-08/L2-10/L2-11/L3-14/L3-15/L4-L3/L4-M3）；round3 補到 62 unique。數字應為 55 / 47 / 8 / 62。 |
| 7 | CMITP 治理命令全未跑、節點先 DONE、繞過 web-fetch | **QUALIFIED** | 19:47 前工具呼叫 scan 未見實際 orchestrate/grant/jit-claims/jit-deliver 執行（僅 help 查詢），支持「治理掛載未執行」。其餘節點狀態/繞過細節沒有本 lane 可重讀 receipt；不可升為全部 VERIFIED。 |
| 8 | 模型 catalog `parallel=False`、無 Code Mode、僅 text；本機 router 翻譯；變慢因果 INSUFFICIENT | **CONTRADICTED（欄位）** | 本機 `opencodex.config.toml` 指向 `opencodex-catalog.json`；其中 9 個 model 全部 `supports_parallel_tool_calls=true`、`input_modalities=[text,image]`，未找到 `code_mode=false`。主報告未附實際 catalog 檔案/欄位/型號；就算指另一個 catalog，也沒有 locator。可保留「A/B 因果未證」，但不可寫欄位已 VERIFIED。 |
| 9 | lane fork 全上下文（子代理 rollout 2–5MB）；CMITP 239 檔 body/txt 重複；主代理翻外掛源碼猜格式 | **QUALIFIED / INSUFFICIENT** | 多個 child rollout 1.7–2.1MB、且主 session context 每呼叫數十萬 cached，重複搬運是合理觀察；「每檔 2–5MB」不是精確範圍。239 檔、源碼猜格式無可審路徑/清單。 |
| 10 | 入口真相分叉；每代約 30 檔平鋪；372 zip；cleanup 只管當次 | **QUALIFIED（部分 CONTRADICTED）** | r17/r20 分叉、372 ZIP、cleanup 只保留歷史不搬舊代皆真（`CLEANUP-MANIFEST-2026-12-26-r20.json`、`AES/AGENTS.md:19`）；「每代約 30 檔」未重現：全頂層目前僅 55 files，r20-name 相關約 7 檔，全部 lifecycle 類（CLOSEOUT/HANDOFF/PROMOTION/READBACK/CLEANUP）合計約 38 檔跨多代。 |
| 11 | scope 大小寫、route M1/M2、bind-goal/import-native、binding_v1 LF、anchor shipped bytes、task_id 綁定，12-24 後從未複測 | **CONTRADICTED（過度主張）** | 12-24 已有 `tests/test_anchor_shipped_bytes_lf.py:133-144`、`test_binding_ckrs_archive_pin.py:58`（commit `bc10e00` 12-24）；`tests/test_vnext_control_seams.py:36-49,93` 覆 bind-goal/import-native 串跑與 adaptive route；`v1/tests/test_state_machine_scope_lease_deadlock.py:22-30` 覆 scope 正規化大小寫；r20 full suite 跑 `v1/tests tests` 共 554 passed（只有 3 skipped）。沒有「逐缺陷專用收據」是事實，但不能說從未複測。 |
| 12 | 宿主抽象仍是 Codex 形狀；validator 原地跑覆寫封存證據 | **VERIFIED / QUALIFIED** | Hermes bridge SKILL 明寫 raw bind-native 只認 `host_family=codex`（`hermes-...-final/skills/aes-hermes-host-bridge/SKILL.md:69`）、host-probe 探測 `codex`（`tools/hermes_aes_host_bridge.py:9-24,139`）；alias 6 投影亦真。原地覆寫只適用 `validate_r20_negative.py:14-16`（固定 OUT 到 `AMBP/r20/evidence/R20-NEGATIVE-TESTS.json`）；`validate_r20.py:206-214` 無 `--out` 時只印 stdout，不會自動覆寫。主報告把「negative harness」泛稱 validator 會誤導修補範圍。 |

### 4.1 主報告 grading table 的額外問題

- `收斂結果尚未發生 (41分) VERIFIED（量測缺席本身）`（主報告 line 118）是邏輯跳躍：缺席量測只能證「未證明」，不能證「未發生」；且 CEE `DESCRIPTIVE_ONLY` 與 EDL `cost/tokens=NOT_MEASURED` 是不同系統（`AES/evidence/r20/dogfood/edl-r20-report.json:18-24`、`loop-audit.json:216-228`）。要證明「尚未發生」需有可比 baseline/對照，而不是拿沒有 metric 當 metric。
- `打地鼠成因＝黑名單... VERIFIED（缺口存在）` 一邊在欄位寫「成因＝」，一邊在 grade 寫「歸因比例 INSUFFICIENT」；建議拆成「機制缺口事實」與「因果歸因假說」兩列，不然讀者會把後者當已證。
- `1.1.2/r20 已結案發布 VERIFIED（收據層）` 應加 `LOCAL_TEST_ENV_ONLY` / GitHub prerelease 註記，否則「發布」二字超出證據等級。
- 所有主觀分數（治理 84、設計 78、結果 41、鏈路 55）沒有 rubric、權重、盲評或重複量測；只能當作者 prioritization 的敘事，不可當 measurement baseline。

---

## 5. 全量重跑到底是 hard gate 還是 handoff？以及 fail-closed/歷史相容性

### 5.1 證據顯示：是政策指令，不是目前自動硬 gate

- **有指令**：`HANDOFF-AMBP-R20…:83-85` 明寫「Any product/code/doc change must be a new additive revision ... with fresh full-scope, independent FSAR, anchor, manifest, secret scan, release gate」；`AES/AGENTS.md:25` 也寫「Any subject change invalidates sealed r20 ... Re-run fresh...」。
- **但 release gate 本身沒驗 full-scope/FSAR/anchor**：`AES/src/aes/release_gate_r16.py:398-416` 只驗 CR/acceptance、closure receipt、installed E2E；全檔沒有 `full_scope.evaluate_execution`、FSAR review 或 r20 anchor 檢查。它能驗 release pin/ZIP/manifest/lock/runtime，但不會阻止「subject 改了、full-scope 沒重跑」的 commit 過 release gate（除非另外人工跑 full_scope）。
- **CI 也不是 full-scope gate**：`.github/workflows/validate.yml:26,43-45` 先 `verify-manifest`、再 `python -m pytest`（`pyproject.toml:18-21` 的 `testpaths=["tests"]`，不含 `v1/tests` 的 87 oracle），然後 version/doctor；不跑 `scripts/full_scope_gate.py`、不跑 FSAR、不跑 release gate。
- **full-scope gate 是手動 runner**：`scripts/full_scope_gate.py:46-68,117-163` 每次 run 重新算 `subject_digest`（排除 evidence/release/plugin-dist/等），逐 oracle case 跑 pytest，再由 `full_scope.py:1532-1534` 對 binding subject；它會 fail-closed 於自身被呼叫時，但沒被 release_gate/CI 自動串起來。
- **結論**：主報告 line 30 的「HANDOFF 明令」字面是對的；line 5 的「改一行說明文件 → 87 驗收＋全套測試＋三千多檔 manifest＋密鑰掃描全部重跑」是**現行治理政策下的預期成本**，不是現行工具鏈自動保證的行為。這也是為什麼 Wave 0–3 的第一步應該是補上 **enforcement contract**，而不是假設全量重跑已被強制。

### 5.2 Fail-closed 與歷史 immutable evidence 的相容設計

若要做 affected-only / receipt reuse / 兩段式 gate，必須同時滿足以下不變量（否則就是降低驗證，不是收斂）：

1. **歷史先釘死不重寫**：r14–r20 的 `AMBP/`、`evidence/r14..r20/`、`release/*.zip`、`trust-store/*anchor*` 不得改動（`AES/AGENTS.md:19`）。新選擇器只能產生**新 r21/receipt type**，不可把 r20 的 `ledger.json`/`acceptance-result.json` 就地改小或補欄位。r20 `validate_r20.py` 仍必須持續 PASS，r17 replay 的 78 expected errors 也必須保留。
2. **兩種身份分開**：raw byte SHA（包 manifest、ZIP、plugin tree、historical pins）與 normalized/semantic hash（LF/CRLF 後文字、dependency graph key）不得混用。現行 `binding_v1.py:187-211` 已經用「CRLF checkout exact pin 或 LF official ZIP exact pin，mixed/unpinned reject」解掉 split-LF；不能再用「全部 LF 正規化」覆蓋 raw pin，否則會讓未授權換行變體通過。receipt cache key 應以 `raw_subject_digest + scope/oracle/runner/toolchain/platform/python + env flags` 組成，LF 只能作為**額外** semantic key。
3. **選取必須有自證與負向測試**：影響分析要 fail-closed（unknown graph → 全跑；契約/schema/manifest/打包/secret-scan 類變更 → 全跑；任何 review gate 代碼變更 → 全跑）。要加 negative tests：漏依賴、循環、glob 誤配、symlink/path traversal、空集合、額外/缺失 case、歷史 case 被刪、runner stdout 假綠、receipt 路徑不存在、temp path 非確定性。歷史 immutable evidence 不得被 selector 改寫，只能被引用。
4. **全量校準仍是硬規則**：affected-only 不能取代 release 前的週期全量（例如每個 release train 或每 N 個變更做一次 shadow full run，量測 false-negative）；第 1 版最好先 shadow 並比對 87 oracle 的差異，再切比例。單純「靠歷史洞回放」不足以覆蓋未知 schema/config/打包耦合。
5. **pytest/runner 現況要注意**：full-scope gate 針對 87 oracle 各起一個 pytest subprocess（`full_scope_gate.py:151-170`）；即使只選一小部分，啟動開銷與 receipt 生成仍可能存在。receipt reuse 必須要求工具搬移時間/絕對 temp path 不進 hash 主體（目前 `R20-NEGATIVE-TESTS.json:9` 已把 `C:\...\tmp\r20neg-...` 寫進 detail，正是反面教材）。

---

## 6. Wave 0–5、五鏈＋兩斷點、P0–P3 的可行性紅隊

### 6.1 Wave 0：最大風險是「立即搬移」

- 主報告 line 50 要「頂層只留一個狀態指示、舊代散檔移到 archive、README 改轉址」。方向對，但**現在不能 immediately move**：
  - active 雙 AMBP 任務的 `GOAL.md`/`PLAN.md`/`TASKS.md` 就在頂層，`TASKS.md:13` 未完成；
  - 20:24→20:35 期間，頂層 r21 施工檔被另一 writer 增刪（103→90）；這證明 top-level 是共享工作區，不是靜態 archive；
  - `AES/README.md` 的 `README` 是 plugin-dist 內的 shipped 文件時，修改它會改變 release ZIP/tree hash，不能當純家務；
  - 現有 r20 `CLEANUP-MANIFEST` 已把 13 個歷史/active roots 列為 preserve；搬移必須重算引用，不可覆蓋 archive 歷史。
  - 建議改成兩段：先寫 **freeze list + reference scan + active-writer lock**；對非 shipped/untracked 檔案 copy→hash verify→redirect pointer→Owner 核可後才 move；對 shipped docs 走新 additive revision，不搬不改。
- baseline 欄位：`edl-r20-report.json:18-24` 只有 wall_seconds 1.625、cost/tokens `NOT_MEASURED`；`loop-audit.json:216-228` 也相同。要接四個實測欄位，應加在 **EDL/metrics receipt 或 convergence ledger**，不是把 CEE 的 `DESCRIPTIVE_ONLY` 當作量測欄位容器；CEE 是評估 claim ceiling，不可順手改語意。
- validator 唯讀化：只針對 `validate_r20_negative.py`（固定 `OUT`）優先修；`validate_r20.py` / `validate_r19.py` 已預設 stdout、`--out` 才寫。修補時最小 API：`--out` 或預設 temp，加入「執行前後 sealed runtime/evidence tree hash 不變」測試，並同步 docs/HANDOFF；不要把 stdout validator 一起改壞。

### 6.2 Wave 1：證據經濟學的可行性與缺口

- **affected-only** 是對的方向，但主報告把 Meta 2018 PTS（ML 排序）與純 deterministic dependency graph 混在同一子彈；外部實測不能直接當 AES 的 ±50% 承諾。AES 目前沒有可查的 source→oracle 影響圖、測試歷史 telemetry；第一版應先做最小依賴 manifest＋shadow 量測，不要把 87 oracle 個數當挑選分母。
- **receipt content-addressed reuse**：需先正規化 volatile fields（timestamp、temp path、duration），並把 runner/toolchain/env/platform 列入 key；否則跨版本/跨機重用會假綠。檔名/hash 不能只 key `input hash`。LF/CRLF 已在 `binding_v1.py:187-211` 有 dual exact variant；cached semantic key 不可取代 raw pin。
- **兩段式 gate**：只對工作區註解/研究文檔可行；`release/aes-1.1.2-plugin.zip` 內的 README/version/role docs 一旦變動就改 ZIP hash/plugin tree，仍要走 release rebuild＋manifest＋readback。且要先補 §5.1 的 release_gate 串接，否則「輕 gate」只是口頭規則。
- **驗收**：`重封圈下降 ≥50%` 與 `FSAR recall 不降` 目前無 baseline 可計；需要先在 r21 記錄每次 gate 的 start/end/phase duration、cache hit、subset size、shadow full result，且回放歷史洞時保留「未執行」不是「PASS」的語意。

### 6.3 Wave 2：打地鼠四件套

- 「封閉 schema＋型別解析」可行；PA `compiler_v1.py:89-104` 已有 exact-six/strict entry 驗證，但沒有看到 JSON Schema `additionalProperties` 式全域封閉；應 additive 強化，不要複製一份 PA 到 AES。
- 「同族熔斷」方向對；但需要先定義 family：例如 C-09 scanning class、C-08 parser class、C-12 policy consistency class，並區分「同 code 重現」與「真新缺陷」。目前雙 AMBP 已經 20 張 receipt、blocking 非單調，證明不能只看 blocking 數量當健康度。
- 「嚴重度地板」風險最高：若按主報告「低於地板自動 advisory」，可能把 C-08/C-09 這類看似格式、實際會 fail-open 的邊界降級。必須用明確 clause/severity 表（C-01..C-12）＋白名單保護，且對 any reproducible unauthorized accept / scope bypass / digest mismatch 永不自動降。
- 「fuzz/property」不是零起點：`test_ambp_gate.py:623` 已有 property/fuzz-style parity test，但目前是 deterministic fixtures 而非隨機 campaign。新 fuzz 要避免「噪音自動被 floor 吸收」變成遮蔽訊號；fuzzer 失敗必須可縮小重現→轉 deterministic regression→再由 severity 判定。
- 主報告 `輪數 ≤6` 與 E12 現行 `R12–R21` max 10 輪契約不一致；若要 ≤6，需先改契約與停止條件；否則應以「family 第 2 次重現即升級 RCA」而非用總輪數承諾。

### 6.4 Wave 3–5 與五鏈＋兩斷點

| 區塊 | 反查建議 |
|---|---|
| Wave 3 雜務輕量 lane | 只對非 shipped、非 tracked artifact 有效；CKRS 版本不一致確屬真缺陷可開升級票。不可把 release ZIP 內的 README/plugin.json 改動自動當「雜務」。 |
| Wave 3 claim/register | 「gate 產生 RELEASED/ACCEPT」較穩的做法是 gate 產生**獨立 receipt/digest**，文件只能引用；直接讓 gate 改 tracked docs 會造成 self-referential digest/重封循環。register 對帳要 compare finding ID set + status + disposition + evidence ref，不是只比 count（count 可一進一出掩蓋漏項）。 |
| Wave 4 | 主報告只有「見五鏈」，沒有額外可執行內容；五鏈中以下三處要先修：C1 的 model capability 前提與現行 catalog 相矛盾；C3 的「U1 真接通**或**承認 bridge」是不可否證的 OR，要先選一條；C6 複測清單有 3/5/6 個版本不一致。 |
| Wave 5 eval/mutants | 20–50 tasks、pass^k、false-completion 方向合理；但 Anthropic 數字無直接 URL/版本，是二手；Harness preprint 是 v1/v2 的另作，非 AES 因果。semantic mutant survival 需預先凍結 critical mutant，避免為了分數改 oracle。 |
| Chain 1 模型 | 先重蒐 catalog 實際 entry（含型號/檔案/hash），否則 B 線 A/B 的對照假設不成立；直連 profile 與 credential/fallback 要有隔離 root，不能在正式路線前先砍 router。 |
| Chain 2 工具 | `--help`/最小範例可行，成本低；驗收「猜格式 0 次」要定義樣本 session 與判讀規則，否則不可量。 |
| Chain 3 證據 | 「U1 或 bridge」應改單一決策＋operator-fed 比例分母；若做 body/txt dedupe，不得動 immutable evidence，重複檔案路徑也要保留 manifest 可解析。 |
| Chain 4 上下文 | 99.38% cached、每呼叫 50 萬級 cached re-read 有 raw 支撐；slice fork 可省，但 slice 要帶 intent/constraints/acceptance hash，且衡量 total input tokens + quality，不只 cached 降幅。 |
| Chain 5 治理 | 「節點完成綁產物存在性」只綁 existence 會被空檔/假檔繞過；至少綁 artifact SHA + verifier PASS + evidence ref，並量 orchestrate/grant 摩擦與 skipped 降級比例。 |
| Chain 6 入口/三地 | PC/GitHub 真；Hermes 是同 PC profile 試跑；VM Muse 證據缺。`binding_v1/anchor/task_id` 三項、P0 五項、問題表六項應合成一個 Release Upgrade Verification Matrix；不能同時存在三種分母。 |
| Chain 7 宿主 | 三邊界（alias、bind-native、host-probe）有檔案證據；要真測「純 Hermes 無 codex」應在不存在 `codex` PATH 的乾淨 VM/container 跑，不能只改 bridge 文件。 |

### 6.5 P0–P3 清單的排序修正

| 主報告項目 | 裁決 | 修正 |
|---|---|---|
| P0 Wave 0（半天、低風險） | **QUALIFIED** | 拆成 P0「唯讀＋freeze list＋validator temp」與 P1「cutover/archive」；active writer 未鎖前不可搬頂層；半天估時低估引用更新與 CI/測試改動。 |
| P0 VM Muse 安裝＋複測五件事（低風險、LKG 在） | **INSUFFICIENT** | 先證明 VM Muse 可連線/版本/目前 LKG、備份與回滾演練；統一 3/5/6 清單；先做 PC/Hermes 清單再同步，不要說低風險已成立。 |
| P1 Wave 1（中、中風險） | **QUALIFIED** | 先補 §5.1 gate enforcement 與 baseline instrumentation，再 shadow affected-only；不可動 r20 evidence；保留 periodic full run。 |
| P1 Wave 2（小～中、低～中風險） | **QUALIFIED** | 先把 family 定義與嚴重度白名單寫入 contract；fuzz 不能自動被 floor 噪音化；目前 harness 已有 property test，先盤點再擴。 |
| P2 Wave 3（依賴 Wave 1） | **QUALIFIED** | 依賴關係正確；需加 shipped/non-shipped 分類與 set-based register 對帳。 |
| P2 B 線模型＋Tuned 包 | **QUALIFIED** | 先拿真實 catalog/A-B 收據；在隔離 profile 下可做，但 credential/rollback/路由器備援策略要先記錄，不宜先宣布直連正式。 |
| P2 工具/證據/上下文三鏈 | **QUALIFIED** | 可做；C3 先決策 U1 vs bridge，C4 先寫 slice contract；避免「只量 cached 不量品質」。 |
| P3 Wave 5 eval | **QUALIFIED** | 價值高但前置需 baseline 與隱私/成本邊界；Anthropic 量級需原文引用，不可只二手。 |
| P3 workspace 衛生（**372 zip 內容定址去重**、workstreams 封存、外來專案遷出） | **CONTRADICTED / 不建議原案** | 372 zip 含 66 個 tracked release/檔與 54 個重複群/348 重複參照，主要在 history/workstreams/snapshots。內容去重會改寫 pin 與歷史，違反 `AES/AGENTS.md:19` 及 `README.md:32` pinned worktrees；只可處理「未 tracked、可重生、非 evidence」副本，且逐一 Owner 授權、保留 redirect/manifest。 |

---

## 7. 外部資料交叉鑑定（2026-12-01 後要求）

1. **新鮮度不合格**：主報告 Sources（line 133–134）列的是 Meta PTS（2018-11-21）、Google flaky（2016）、OSS-Fuzz／NSF（2021 左右）、Nx affected、DORA、Harness arXiv `2610.04433v1`。web_search 回傳 `arxiv.org/abs/2610.04433v2` 的更新日為 **2026-11-18**；仍早於 2026-12-01。沒有列出任何 12-01 之後的新文獻、論壇或 RFC/issue，也沒有 search query/retrieved_at log。因此「2026-12-01 後外部研究交叉」目前是 **未達成**，不是「影響倍率精度」而已。
2. **Meta 錨點語意**：2018 Meta Predictive Test Selection 的實測是「ML 先從 dependency-selected tests 排序，只跑少於 1/3，抓到 >99.9% faulty changes、測試成本近半」；它是 **ML 預測 + 依賴圖**，不是「純依賴圖傳遞閉包」的證據，且結果是 faulty changes（非 regression 全稱）。主報告 line 55 的「純依賴圖選取本身約全量 25%」未見於該錨點，不能當已證。
3. **OSS-Fuzz 數字**：316 projects / 23,907 bugs 與資料來源相符，但它是多年累積的歷史統計（不是 2026 新資料，也不代表每個一般 CI 專案能複製）。保留為動機可以，不可當 AES fuzz 投資回報的預測。
4. **Harness 研究**：v2 摘要與正文顯示 harness 間 preamble 差異（如 7k vs 0.8k， OpenCode miniswe 範圍），主報告「16k vs <1k」跨特定 harnesses 大致有依據；但該研究不是 AES 的 A/B，且是 11-18 前版本，不能用來宣稱 AES 的某個具體百分比。
5. **未驗證/缺 URL**：Anthropic「20–50 個真實失敗任務」沒有 primary URL/版本；Nx affected 連結在報告給的是 `23.nx.dev` 版本化站點，本 lane 未成功重新打開（web_search 額度返回空），所以列 `NOT_VERIFIED`，不作真偽判斷。DORA small-batch 是相關性指引，主報告已自行標註 correlation，可接受為方向性引用。

---

## 8. 建議的修補/重封次序（給主線整合）

1. **先出 errata / 決策資料校正**：修正 §2–§4 的 8 個數字/欄位錯誤與 gate 措辭，將主觀評分改成可計算的 baseline（或明標 narrative score）。
2. **P0 安全與量測地基**：active-writer lock、freeze list、top-level reference scan、`validate_r20_negative.py` temp/out 修補、release_gate 與 full-scope 串接（或明示目前只是 handoff policy）、EDL/convergence receipt baseline 欄位。
3. **P1 收斂實作（additive r21）**：affected-only shadow + full-scope calibration、content-addressed receipt（含 env/toolchain key、raw hash 與 normalized hash 分離）、同族熔斷、severity floor 白名單、fuzz→deterministic regression pipeline。
4. **P1/P2 鏈路整改**：重收 model catalog 實際 row；VM Muse 先驗連線/rollback；tools help/examples；C3 U1 vs bridge 單一裁決；C4 slice capsule；C5 artifact existence→digest/verifier PASS；C6 統一驗證矩陣；C7 在無 codex 的 host 上做真實 E2E。
5. **P3 衛生改成保守封存**：不碰 tracked/歷史 ZIP，只處理非 tracked、provided regenerable copies；workstreams 先保留 pinned fixtures，不要為降低掃描負擔破壞可再現性。
6. **補搜 2026-12-01 後資料**：至少補 GitHub/arXiv 12 月 issue、spec、CI/predictive selection 與 agent eval 新原文，並保存 search log/日期；把 external claims 的 evidence grade 重新降到與來源相符。

## 9. 缺口揭露

- 本 lane 未重跑任何 gate/validator/pytest；所有 gate 數字來自封存收據重讀與獨立 hash/計數；未驗證 live GitHub remote（只用 local refs/readback 收據）。
- 主報告引用的 `~/workspace/aes-convergence-2026-12-26` lane-A/B/C/D 四份原檔不存在於本機（`C:\Users\user\workspace` 亦不存在），所以 41m/6h16/unit cost/CMITP 細節無法以原始 artifact 重算；這是主報告最重要的可重現性缺口之一。
- 20:24–20:35 之間有並行 writer 修改頂層；本報告的 live 目錄數字是有時間戳的觀測值，不是穩定狀態。
- 本 lane 不修改 `claim_audit.json`、`rework_candidates.json` 以外的檔案；所有路徑均指向可讀原檔；外部連結日期以 2026-12-26 web_search 回傳為準。
