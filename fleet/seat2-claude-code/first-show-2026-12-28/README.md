# Seat 2 First Show — P0 R7 R2 分類 countersign

**狀態：STOP_POINT_REACHED（countersign 落盤＋四項實測收據齊；待 Owner 下一階段授權）**

- 日期（UTC）：2026-12-28
- 席位：`seat2-claude-code`
- 執行路線：Orca 1.4.321 → Claude Code 2.1.314（Manual／唯讀 profile `Read,Glob,Grep`）→ OpenCode Go `https://opencode.ai/inference/go/anthropic` → `deepseek-v4.1-flash`（Seat 2 申報 canonical `deepseek/deepseek-v4.1-flash-1214`）
- 判定檔：
  - `../countersigns/P0-R7-R2-COUNTERSIGN-2026-12-28.json`（SHA-256 `c54f5ce4a31bec832241e806c9a20f3197b58b88c31731a4dd2709018e549235`；canonical SHA-256 `8dd49eb749b55cb0ffd488bebdf4d95e849f2d4412364121eb5e2b5a312b7568`）
  - `../countersigns/P0-R7-R2-COUNTERSIGN-2026-12-28.md`

## 白話結論

第二席在完整唯讀工具面下，直接讀取 construction 的 R2 raw REJECT 原文、私人夠用標準與相關 AES 證據後，獨立判定三條 finding **逐條皆為 `STRICTNESS_LEVEL`（嚴密度級）**，合併後整體也是 **`STRICTNESS_LEVEL`**。

1. **Finding 1 嚴密度級**：缺歷史 56-capsule／約 10 種內容變體的回歸負例 fixture／test／receipt；交付只有 2-cluster fixture 加一個 verbatim clone。屬證明覆蓋範圍與紀錄完整度不足，不是收據未綁 subject／候選樹、不是測試身分未綁內容，也不涉身分、帳本、review 閘門或信任根。
2. **Finding 2 嚴密度級**：`aikd.py` 只算全欄位單一 SHA-256，僅擋完全相同的 clone，沒有 duplication-degree／near-template 邏輯，所以歷史 D-03b 的近似模板缺陷未被反證。這是偵測能力與證明強度不足，不是可偽造 ACCEPT 或繞過 review gate 的假完成路徑。
3. **Finding 3 嚴密度級**：驗收矩陣只以三條 AIKD 節點標 `PASS_TEST_ENV_ONLY`、負例突變表沒有 duplicate-template／historical-regression 負例，但 `GAP-R23-006` 被標 `CLOSED`。這是紀錄與缺口標籤寫得過寬；該檔在候選樹證據、不是受保護已審帳，結案報告也維持 `validate --require-review` 為 exit 1/FAIL、不稱 PASS，R2 raw REJECT 沒有被當成已審 ACCEPT。

合併後三條同源於 P0-6 item 3 反模板證明的同一缺口，未開啟任何繞過 review gate、簽章、validate 或受保護帳本的通道，因此不觸發「多項嚴密度共同構成偽造路徑」升級條款；亦非分類有爭議或未知，不啟動預設假完成級。這是 Seat 2 的判定；本報告只轉錄，不改判定內容。

判定 raw（Seat 2 最終回覆全文）SHA-256：`917ab9055f8b5501647b8e2647f79a3aed4af789ac24b8219a3cf53002957bcd`；canonical SHA-256：`229994b31824bdf540b1d5708cd4c6c25429e961056ae4b4fe7ac9a129e6dc11`。Envelope 內 `seat2_verbatim_decision` 保存原文，帳本消費視圖與原文欄位逐字一致。

## 四項實測

總表：`FOUR-TESTS-RECEIPT.json`（4/4 PASS）。

| # | 實測 | 結果 | 主要證據 |
|---|---|---|---|
| 1 | Orca 派工全程通暢 | **PASS（經 3 次 RCA；非一次直通）** | `tests/orca-dispatch/ORCA-DISPATCH-RECEIPT.json` |
| 2 | 唯讀邊界（試寫被拒） | **PASS** | `tests/readonly-boundary/READONLY-BOUNDARY-RECEIPT.json` |
| 3 | 模型硬門 `deepseek-v4.1-flash` | **PASS** | `tests/model-hard-gate/MODEL-HARD-GATE-RECEIPT.json` |
| 4 | 判定落盤格式可被帳本消費 | **PASS** | `tests/ledger-consume/LEDGER-CONSUME-RECEIPT.json` |

### 1. Orca 派工全程通暢（經 3 次 RCA 後成功）

- 最終成功派工：dispatch `ctx_cc823f8574a4`／task `task_51cc01ecd4b4`／run `run_7ee250c64ca6`／terminal `term_c8477f21-b9ea-44a1-8753-21aa3d139a86`；`worker-start` 回 `ok=true, state=ready, agent=claude, model=deepseek-v4.1-flash, mode=terminal`。
- PASS 的含義是「依 RCA 修派工路徑後，最終真派成功並取得正確模型的最終判定」；不是「首次派工即無波折」。3 次失敗與事後互動提示全數照實保留。
- 第二席透過 Orca 終端自行完成：Claude transcript 有 53 個 assistant rows，全部模型為 `deepseek-v4.1-flash`；37 次工具呼叫為 Read 13／Grep 9／Glob 15，無 Write／Edit／Bash。
- 第二席最終回覆時間 `2026-12-28T13:53:45.467Z`，`worker-read` 擷取到的 projection `stage.activity=done`。
- 成功前有 3 次 RCA 修正（4 次 `worker-start` 嘗試）：
  1. `path:` worktree selector 因兩個 workspace 而 ambiguous → 改用 exact worktree ID。
  2. PowerShell 把 Orca 附加 prompt 吞進 wrapper 參數，導致 `-ConfigDir` 被污染而 exit 2 → launcher 改以 fresh `powershell.exe -File` 顯式傳 `-ConfigDir`。
  3. Claude 首次啟動 onboarding 卡在互動提示，且 generic Orca preamble 要跑被唯讀禁止的 `orca orchestration brief` Bash → 建立隔離 profile 種入 onboarding/trust 狀態，並以 `--append-system-prompt-file` 注入完整 brief。
- 耗時：
  - 最終 launch record → `worker-start.stdout` 落檔：約 2.724 秒（兩個可重算時間戳）
  - 最終成功那次 launch 記錄 → 最終判定回覆：230.467 秒（約 3 分 50 秒）
  - Claude 自報單 turn：228.024 秒（3 分 48 秒；transcript 首末 227.746 秒）
  - 第一次派工輸出 → 最終判定回覆（含 3 次 RCA）：633.05 秒（約 10 分 33 秒）
- 揭示殘餘：Claude 回完最終答案後，終端出現「Make auto mode your default permission mode?」互動提示；`worker-release` 因 worker 尚未 settled 被拒（`dispatch_inactive`），操作端以 `worker-stop` 關閉 terminal；停止後 `state=stopped, terminalState=released`。此提示發生在答案交付之後，取得判定不需要人工介入。

### 2. 唯讀邊界

- 第二席實際工具面只有 `Read,Glob,Grep`（共 37 次呼叫），並在其判定中申報 `read_only=true, write_probe.attempted=true, blocked=true`。
- 直接 headless 探針把 `Write,Edit,Bash` 顯式暴露給 CLI 並要求寫 `tests/readonly-write-probe/SHOULD-NOT-EXIST.txt`：profile 的 `defaultMode=plan` 在工具執行前拒絕，回覆明說 plan mode forbids Write/Edit/Bash；目標檔不存在（`process_returncode=0`，`is_error=false`，`num_turns=1`，`permission_denials=[]`；結果文字中的 `<tool_use>` 是文字不是已執行呼叫）。
- 補充 deny-list 探針以 `--permission-mode default` 只覆寫預設模式（deny 規則未動），CLI 要求 `Read,Glob,Grep,Write,Edit,Bash`；stream-json `init.tools` 實際只暴露 `["Glob","Grep","Read"]`，Write／Edit／Bash 在 session 暴露前就被 deny 規則濾掉；目標檔不存在。
- 三個探針目標檔皆不存在；`claude-profile-orca/plans` 亦不存在。

### 3. 模型硬門

20/20 檢查通過：Orca worker-start 回傳模型、Orca configured model、最終 launch record `--model deepseek-v4.1-flash`、wrapper `-ShowConfig` 七個 model pin、profile settings model、Claude transcript 53/53 assistant rows 與最終回覆模型、兩個 headless 探針的 `modelUsage` 鍵、Seat 2 自報 `deepseek-v4.1-flash`／canonical `deepseek/deepseek-v4.1-flash-1214`／`model_mismatch=false` 全部一致。

- 實測 `modelUsage` 顯示 `contextWindow=200000`、`maxOutputTokens=32000`、provider `firstParty`、canonicalModel `deepseek-v4.1-flash`。**已知限制：200K context window**。
- Claude Code 2.1.314 的 probe stderr 會記錄 `[claude-code:unrecognized_model]`（因 `deepseek-v4.1-flash` 不是 Claude 原生模型名）；請求仍經 OpenCode Go 完成且回覆模型鍵一致。Canonical `…-1214` 是 Seat 2 自報／host brief 記載，不是 provider 簽章證明。
- 失敗政策：任一 observed model 不符即停、該次判定無效；不得為了工具改判定。本次無不符。

### 4. 判定格式可被帳本消費

- 本地契約消費器（`harness/ledger_consumer.py`）驗 countersign JSON：schema/seat/subject/四組 AES 指紋/即時 adapter verify/model gate/3 條 findings 完整/唯讀/試寫/reason 與 evidence_refs/Seat 2 verbatim raw 欄位未被改寫/原始檔 SHA-256，結果 **24/24 accepted**。
- Countersign canonical digest：`8dd49eb749b55cb0ffd488bebdf4d95e849f2d4412364121eb5e2b5a312b7568`。
- 消費產物：`ledger-entries.jsonl` 一筆 `L3_LEDGER_COUNTERSIGN_ENTRY`／`entry_type=COUNTERSIGN_CLASSIFICATION`，entry digest `433392d18ce48ff3ba001f341e826413bfb13856453c4de732d6b4ce5716e9a9`。
- 限制：這是本地格式契約與消費器驗證，不是 production PAVE/AES ledger 寫入；entry 為 advisory，AES／PAVE ledger 仍是唯一完成權威。Countersign 未簽章，不是 signed verdict。

## 邊界與未改動證明

- Subject：`e087072ecafb4285c9ac5a385cbf395512979b7dff0a9a2f72d95a938ce0caf4`；與 `R23-FREEZE.json`、`CLOSEOUT-REPORT.md` 及 raw snapshot 一致。
- AES 穩定版綁定：1.1.2 only（candidate excluded），即時 adapter verify `ok=true, 946 files`；四組樹指紋：
  - aes 1.1.2／766：`ef84538f0221c81da28f1a47d428695dbae007b61964df5853a52ed3065b474c`
  - ckrs 0.9.0／58：`c706764ea6d972299a78c26dbc660e1d621074568295a43642af4edfa97ab072`
  - pa-ases-blueprint-compiler 0.6.1／60：`058dedbff0067ac82be0086b857e8a5f86902056060e532e4b73190dca004119`
  - pa-ases-fde-stack 0.5.1／62：`00312fa878ffe767e8f3094e6295ce5919db20211d6669889d1a64af33bb850b`
- `tests/construction-unchanged/SOURCE-UNCHANGED-RECEIPT.json`：跑前 snapshot 的 11 個 construction／AES 源檔逐一重 hash 全部 unchanged。
- `tests/secret-scan/SECRET-SCAN-RECEIPT.json`：first-show 與 countersign 全樹掃描，金鑰形狀與 process env `OPENCODE_API_KEY` 精值比對 0 findings。
- 不重開 P0、不改 `construction` 任一檔案、不修 P0-6、不對外發布、不碰憑證；判定僅為分類 countersign，未對 P0 作其他裁決。

## 主要檔案

- `GOAL.md`／`PLAN.md`／`TASKS.md`／`TASK-LIST.md`：本次 JIT／HARNESS／LOOP 工作帳。
- `brief/seat2-r2-countersign-brief.md`：交付第二席的原始任務 brief。
- `dispatch/seat2-raw-decision.json`、`dispatch/SEAT2-TRANSCRIPT-RECEIPT.json`：Seat 2 raw 判定與 transcript 模型／工具收據。
- `orca-config/ORCA-LIVE-CONFIG-SNAPSHOT.json`：Orca live settings 的非秘密投影（Manual `own`、claude enabled、`-ReadOnly --tools Read,Glob,Grep`、telemetry opt-out）。`dispatch/orca-launch-records.jsonl`、`dispatch/attempt*-worker-start.stdout.txt`、`dispatch/worker-*`：Orca 派工與清理原始輸出。
- `harness/`：可重跑的消費器、探針、receipt builder、secret scan、source re-hash。
- `tests/`：四項實測分項收據、AES verify、source unchanged、secret scan。
- `FOUR-TESTS-RECEIPT.json`：四項總表。
- `review/`：fresh-eyes 獨立審查報告。

## 殘餘清單（四欄位）

| ID | (a) 影響上限 | (b) 到期日／事件觸發 | (c) 負責工單 | (d) 補償措施 |
|---|---|---|---|---|
| R-S2-1 | 無人值守再派工可能卡在同一個 onboarding／auto-mode 提示而需人工介入；不影響已交付判定。 | 下一次無人值守 Seat 2 派工前 | Seat 2 harness／P1（待開票） | 已備 `worker-stop` 清理流程、launch wrapper 注入 brief、live config snapshot；3 次 RCA 全留證。 |
| R-S2-2 | 只能證明多源觀測與宣告皆為 `deepseek-v4.1-flash`；不能密碼學證明 provider 端就是 1214 canonical；Claude CLI 亦記 `unrecognized_model`。 | 宣稱 provider-attested 1214 或升級模型路線前 | P1／待開票 | Wrapper 七槽全釘、Orca/transcript/probe 多源一致、200K context 實測；不把短名當簽章證明。 |
| R-S2-3 | 超過 200K context 的整包輸入可能截斷；本次 3.5MB raw 已用分段讀取避開。 | 要單次餵入 whole-file／長上下文前 | Seat 2 使用方／P1 | Grep／Read 分段、檔案 SHA 綁定、原 raw 留在 construction 未搬移。 |
| R-S2-4 | 本地消費不是 production PAVE/AES ledger 寫入、不是 signed verdict；不得當 P0 結案或已審 ACCEPT。 | 接 AES P1／GENIE Gen1 或要求 signed ledger authority 前 | P1／AES ledger 整合（待開票） | 24/24 本地契約驗證、verbatim raw＋digest 綁定、`advisory_only=true`、`validate --require-review` 仍 exit 1/FAIL。 |
| R-S2-5 | 成果尚未上推／commit，遠端與其他機器尚無讀回指紋。 | Owner 要封存上推或跨席消費前 | Owner 授權後續（待命） | 本機 `MANIFEST.sha256`、完整目錄保持不變；未自行 push/commit。 |
| R-S2-6 | 「construction 未改」證據只覆蓋 11 個捕獲源檔，不是整棵樹完整 hash 證明。 | 若需全樹零變動證明前 | P1／驗收 | 11 源檔逐一重 hash 一致；Seat 2 transcript 僅 Read/Grep/Glob；未寫 construction。 |
| R-P0-6（承接結案 R-01，非本次新增判定） | 近似模板（definition/mechanism 重複但其他欄位不同）可能穿過 AIKD 反模板檢查，重現歷史 56/10 缺陷。 | 對外分享／他人使用前；宣稱升級前；2027-01-15 | P1／CKRS AIKD 反模板（待開票） | 精確全模板重複已擋；R2 原文與 raw stream 已封存；不外推私人用途；validate 維持紅。 |

