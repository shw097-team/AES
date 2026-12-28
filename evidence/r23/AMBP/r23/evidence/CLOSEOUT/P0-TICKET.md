# P0 修補票｜AES r22 凍結後止血、接線、行為驗收與零裁決主流程

**票號：** `AES-P0-RCA-2026-12-27-01`  
**狀態：** `READY_TO_START`（可一句話啟動；不需要 Owner 再裁決內容）  
**依據：** `research/aes-final-rca-codex-2026-12-27/ckrs-run/research-report.md`、`lanes/*`、`receipts/*`、凍結 commit `9eb0aa3aae77216ef861729fb360cdb47813bc9a`（976-file subject `968106fce5a8ea4cdfac1d16aa623397c70895fd816a728210ff1f8ebad84686`）  
**性質：** 下一階段施工票面；本檔只是研究交付物，尚未施工。

## 0. 啟動方式（Owner 只需一句話）

> 「用 AES 全棧把 `AES-P0-RCA-2026-12-27-01` 全部做完、驗收、封存、推送 main 並讀回，不用問我。」

票內所有技術選擇已給零裁決預設；只有遇到意圖矛盾、不可逆動作、預算超限、對外發布／花費才以「補一條政策」形式呈報，不產生待裁決清單。

## 1. 基線與不可違反邊界

- 三 repo 基線（施工前一一回讀並記於票面收據）：
  - AES commit `9eb0aa3aae77216ef861729fb360cdb47813bc9a`（local HEAD＝origin/main；worktree clean；候選主體 `968106fce5a8ea4cdfac1d16aa623397c70895fd816a728210ff1f8ebad84686`／976 files；凍結證據 `research/aes-r21-full-implementation-2026-12-27/evidence/R22-FREEZE.json`）。
  - PA repo HEAD `97ed70aa67ea5a6025751834fb1b8a6226b99408`（tree `42114e1fcb83af11a2687075fe227903c4b66ee5`；policy_gate.py SHA `deb49dde189d1c2b69ae1a9440cef364fc5bae96d7692f2abb83aaa1fdae14ba`；無 remote）。
  - CKRS repo HEAD `b6f53da941b82692c575b07dedb6aedbc71a3414`、tree `a0cd7922f9e4fce17c62ea9c7f1fe4e1ea389081`（無 remote；plugin-dist tree `7ed12f868107d82673d44a333c0cb4d9a499a3e1efd0271f8bdeaf365e2236aa` 與 installed 0.9.0 相符）。
- 跨 repo 封存：AES 以非 force 推送 `origin/main` 並 readback；PA、CKRS 無 remote，必須 local commit＋annotated tag（新 additive revision）＋freeze receipt（commit/tree/file digest）＋readback（`git status --porcelain` 空、digest 重算一致）；三 repo 原始歷史 bytes 均不得改寫。
- **新修訂走 additive revision（r23）**：不得改寫已封存 r14–r22 歷史 bytes、`evidence/r20/**`、`evidence/r21/**`、`evidence/r22/**`、tags、舊 review archive；新產品碼、新測試、新證據放新 revision；舊驗證器保持可讀。
- 不改 `source/歷史原始意圖／原意／討論／方案／報告／藍圖` 正式歸宿檔案；不搬回舊路徑；不把 15:34 重複副本當新原件。
- 施工期間只允許一個 canonical writer（Main）；平行 lane 唯讀或 disjoint write scope；fresh review 必須新 context、系統層唯讀（`codex exec --sandbox read-only` 或等價 OS/agent 層強制，不是 prompt 請託）。
- 宣稱上限維持 `TEST_ENV_ONLY`、`host_authenticity_verified=false`、`formal_qualification=false`、`production_release=false`；不得把本地測試／自封 digest 說成 host attested。

## 2. 範圍（P0 全部；同一票內完成，不拆給 Owner 裁決）

### P0-0｜先做基線回讀與回歸（不新增功能）

- 重算/核對三 repo 基線：AES `9eb0aa3` commit/tree/remote main/freeze digest/`R22-SELF-CHECK.json`/`R22-FREEZE.json`/`remote-readback.json`；PA `97ed70aa` commit/tree 與 policy_gate SHA；CKRS `b6f53da9` commit/tree 與 plugin-dist 0.9.0 tree；任何不符即 `STOP_BASELINE_DRIFT`，不繼續施工。
- 以宣告的環境（修好 `pyproject.toml`/runtime pin，install `jsonschema` 等依賴或改用 stdlib 等價路徑）重跑 `validate_r20/r21/r22` 與全量 pytest（記錄 timestamp/command/env/hash）。
- 目的：把 r22 凍結收據從「施工自述」變成「本次新 revision 可重跑基線」。

### P0-1｜驗收支票改行為證據與計數修正

1. `validate_r22.py`（新 revision 版本，舊檔不改）改成：
   - 至少對 critical node 真跑 pytest 或綁定可重算的 raw pytest 執行收據（含 timestamp、command、env、log sha256、exit code）；
   - 不再信任自述 elapsed；每個 node 的 elapsed 必須來自真實執行或標 `NOT_MEASURED`；
   - 檢查測試函式存在且被實際收集（nodeid 真實存在），測試檔被改動即失配；
   - review verdict 納入必要檔案（見 P0-9）。
2. 計數規則：
   - `43 WP nodes`、`126 new AC nodes`、`234 unique test nodes`、`315 inherited AC` 分開列，不得把重疊當獨立測試數；
   - 315 inherited 只能寫「full log 覆蓋 303/315、其餘 12 artifact/command/cross-repo」，不得寫逐案新簽；
   - `gaps` 逐項列關閉條件與證據；只有行為證據關閉才能計 0；
   - `aes version`/registry/profile/README 與 r23 修訂一致（或明示 carried 1.1.2/r20＋additive revision 的單一真相）。
3. 行為驗收（全部紅綠測）：
   - 故意手改任一 `R22-PYTEST-RESULTS` node / elapsed / digest → validator 必紅；
   - 故意刪除或改名任一 mapped 測試函式 → validator 必紅；
   - 故意偽造手工組裝收據 → validator 必紅；
   - 真跑同一 tree 兩次 → digest/計數穩定，除 wall 外無漂移（wall 值差異需明示）；
   - 故意把 `gaps` 一項改成非 CLOSED → validator 必紅。

### P0-2｜四層標籤＋觸發註冊表＋孤兒偵測

1. 對每個註冊元件（AES src 模組、CLI 子命令、policy_runtime defs、CKRS commands、PA modules、skills）建 machine-readable registry：`id, owner, implement, test, wire, trigger, consumer, evidence_ref, disposition`。
2. 自動掃 production import closure、CLI reachability、SKILL mention、caller；孤兒自動處置二選一（接線或 `LEGACY_ABANDONED` 留紀錄），不得第三種躺著。
3. 未達 `implement+test+wire+trigger` 者自動標 `IMPLEMENTED_TESTED_UNWIRED` / `REGISTERED_UNTRIGGERED`，不得計入完成數；CLI/README/結案數字由 registry 程式生成。
4. 行為驗收：
   - 偵測器真實列出 r21 10 模組 496,573B、policy_runtime 52/65 孤兒 defs、CKRS 42/73 literal 零提及（strict 45）、AIKD 3 命令 0 SKILL、PA runtime 11/含 scripts 9 條件零 caller，且每項有 disposition；
   - 故意新增一個零 caller 模組/命令 → 偵測器必報警；
   - 將一項 disposition 設為完成但缺 trigger 證據 → 結案 gate 必紅。

### P0-3｜政策閘進主流程、真 facts、收據鏈、堵繞過

1. `orchestrator` 的 activate→next→grant→verify→record-result→verify-accept 主路徑中，所有 effect 走單一 `begin_effect` wrapper；不可再由人手動 `orchestrate effect-begin` 才算有閘。
2. `effects_v2._evaluate_effect_policy_receipt` 的 facts 由 action adapter 依實際 action_kind/target_scope/change_class/evidence/budget 產生；不可硬編 `CODE_EDIT`、`grant_valid=True`、`rollback_path_recorded=True`、`budget={}`。
3. 收據：`seq` 遞增、`prev_receipt_hash` 接續、持久化到 policy_decisions 帳本/DB；`begin_effect` 不得丟棄 `_default_receipt`；PA gate 收到的 digest 必須與持久化相符。
4. 安全堵漏：
   - `_effect_target_scope` 先標準化再分類，`../outside.txt`、`/abs/x`、UNC/drive-relative 必須 `OUTSIDE_OWNER`（DENY/ESCALATE）不得 AUTO；
   - `policy_verifier`/`policy_context` 改成疊加（pinned policy 永遠先跑，外部 hook 只能更嚴不能取代）；或移除 API 覆蓋面；
   - 舊 `aes effect begin` 走同一閘，或標 `LEGACY_DENIED`；不接受兩軌。
5. 行為驗收：
   - 14 條 FORBID 逐條以真 facts 觸發 negative 必 DENY（不再只有 4/14）；
   - 3 個 ESCALATE 類（含付款/憑證/force-push）必須可觸發 ESCALATE；
   - `../outside.txt`、`/abs/x`、`C:/outside/x` 必 OUTSIDE_OWNER/非 AUTO；
   - 故意傳回 `{"ok": true}` 的 policy_verifier 不可繞過 pinned policy；另做 **`policy_context` 自造 receipt／receipt_loader** 負測：即使其自帶一份偽造 ALLOW receipt，pinned policy 仍必須重算並拒絕不一致；不得以任一 API hook 取代 pinned 評估；
   - `../outside.txt`、`/abs/x`、`C:/outside/x`、UNC `\\server\share\x`、drive-relative `C:x` 全部列入負測，分類不得 AUTO；
   - deny 時 effect_attempts=0 且不建 state DB；allow 時 receipt chain 可由 DB 重算驗證；
   - 舊 `aes effect begin` 負測必 DENY 或明確 legacy 拒絕。

### P0-4｜PA chain 九閘改真證據、PA 模組接線判定

1. `AES-PA-ASES/src/pa_ases/chain.py` 不再 `{name: True for name in fde_v1.NINE_GATES}`；九閘各自吃 `assure_v1/oirp_v1/sbb_v1` 真實收據與 subject digest，缺證據 FAIL_CLOSED；`canonical_modules` 由實際呼叫記錄/呼叫圖生成。
2. `policy_gate.py` 進 `plugin-dist` 與 installed cache，納入 tree digest 與 doctor required paths；`gate.py` 差異對齊單一真相。
3. PA runtime 11 個零 caller 模組逐一 disposition（接線、移出 runtime、或明示外部 consumer），`policy_gate` 計入 AES bridge 動態呼叫。
4. 行為驗收：
   - 故意弄壞九閘任一閘（回 false/缺 receipt/digest 錯）→ chain 收據必紅；
   - 造假 `fde_gates_ok` 欄位或刪 `assure` 收據 → 必紅；
   - installed-only 路徑可 import `policy_gate` 且 ALLOW/DENY 負測通過；
   - doctor 能抓到 cache 少檔/版本不同。

### P0-5｜零裁決主流程（goal→成品）＋意圖憲法＋政策內容預設

1. 新增單一 `aes run --goal <自然語言或檔>` facade（Name/flag 為預設，施工可調整不影響語義）：內部迴圈使用既有 native Codex host/PA/CKRS/policy gate；Owner 只輸入 goal；輸出白話成品報告＋例外卡；不新增 daemon/第二 runtime/scheduler。
2. 意圖帳本：在原 PA ledger 加「長期憲法 atoms（來自 **32 份不同文件** source manifest 反查：31 個正式意圖樹 crosswalk 原件＋`source/AUDIT/AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md` 原件；formal-tree 內同 SHA 副本 `406dbf71…03c9` 以 hash 去重，不重複計分母）」＋「per-release work-order atoms」；跨版 `stable_id/status/supersedes/evidence_ref`；每次修訂輸 `ADDED/PRESERVED/SUPERSEDED/UNRESOLVED`/`CONFLICT`；未授權的 MUST 不得 DROP。
3. 政策內容：8 個 null hard caps 以保守預設填入並標 `UNCALIBRATED`（例如小任務本地成本上限、單票 wall/token 上限、待決 max=0、TTL 以小時計），以一次 G0 baseline 校準；未校準時 gate_router 回 `BUDGET_CAPS_UNCALIBRATED` 而非叫人裁決；owner-report 必讀本次 mission 真 receipt；未分類 action 一律 ESCALATE 以「補政策條文」呈報。
4. 私人自用 vs 發布：拆狀態 `private_deliverable_accepted`（主驗收）與可選 `public_release`（不對外發布前不動）；README/AGENTS 首行白話顯示私人成品狀態、可用範圍、如何說一句話啟動。
5. 行為驗收：
   - 用一句 goal 啟動一個真可丟棄任務，程式跑到成品/報告，沒有中途向 Owner 問工程問題（只有四例外可呈報）；
   - **真執行需求**：`aes run` 必須留 native Codex rollout/event log（actual model、tool calls、命令、stdout/stderr hash）、workspace before/after diff、artifact hashes、exit codes；不得只靠 `CodexHostAdapter`/`FakeSecondHostAdapter` 或自造報告；若 host 無真實 hook 必須標 `HOST_NOT_ENFORCEABLE`，不得標 HOST_ENFORCED；
   - **rollout／oracle 獨立保管**：執行 rollout/event log 與施工前凍結的 oracle/acceptance 檔，必須寫入 Main OS 帳號無寫權（且無覆寫/刪除權）的受保護位置（獨立 gate/verifier 帳號或唯讀 trust-store 路徑，附 ACL 收據與 SHA-256）；Main 只能讀；Main 不能改 oracle/重簽 oracle digest。
   - **反假完成負測**：以 stub/fake host 或硬編 echo 成品、無工具呼叫、無 artifact diff、成品與 goal/oracle 不符 → `aes run` gate 必紅；同一 goal 重跑不得用快取假裝新執行；外部 oracle 需在施工前由受保護 principal 凍結，Main 自改 oracle／篡改 oracle digest 必紅；Main 自行捏造一份內部自洽的 rollout JSON/diff/hash（但無真實 host event chain/簽章/session）必紅；故意刪改執行 log → gate 必紅；
   - 故意加入/刪除一條 MUST atom → 意圖 diff 必抓到且 gate 行為正確；
   - policy hard cap 超限負測 DENY/HOLD；未校準狀態明示；owner-report 印本次真數字；
   - README/AGENTS 白話摘要＋代號對照（Glossary）存在且 CLI/文件由同一來源生成。

### P0-6｜AIKD 與 CKRS SKILL 接線、判定降格、分母鎖定

1. 三份 SKILL.md（research/knowledge-search/technical-investigation）加入 AIKD 觸發規則：大型異質 corpus／完整正文編譯／replacement 主張時自動走 AIKD（DOC-00→EEE/DDD→capsule+12-slot→aikd-preview→三分母）；一般研究不強制觸發。
2. `PASS_REPLACEMENT` 改名 `PASS_STRUCTURAL_CONTRACT`（或下游強制讀 `claim_ceiling` 才放行）；`aikd-preview/evaluate` 失敗 exit 非零或 `ok=false`；自簽 NRTV 仍只算 local unverified；外部簽章接口保留。
3. 45 REQ 逐列 disposition 自動生成（有結構檢查／未實作／NOT_RUN）；分母鎖定 manifest digest；反模板重複度檢查（歷史 56 capsule 只有約 10 種內容的回歸負例）；乾淨/髒來源清洗、抽取、正文編譯主體仍屬 P2，不假裝 P0 已做。
4. 行為驗收：
   - 偽造全「x」JSON＋自簽 NRTV 不得得到 PASS_REPLACEMENT（必為 PARTIAL/FAIL 或新名 PASS_STRUCTURAL_CONTRACT）；負例 exit 非零；
   - 真 e2e fixture corpus 跑出三分母/DOC-00/EEE/12-slot 報告，且 SKILL 觸發留 INVOKED 與 consumer receipt；
   - 45 REQ 表 100% 有狀態；重複模板 capsule 被 gate 擋；
   - 故意新增一個重複 capsule → 反模板紅；分母 manifest 少一來源 → fail-closed。

### P0-7｜編制四件最小接線（含 DeepSeek 探針）

1. 建 3–4 個 role TOML：`aes_plan_author`、`aes_scope_reviewer`（既有）、`aes_fresh_verifier`、`aes_explorer`（名稱可依現行 Codex schema；必填 name/description/developer_instructions；role 權限不可當邊界，唯讀由父層 profile/`--sandbox read-only` 提供）。
2. `AGENTS.md` 短憲法（根層一份；總量 <32KiB；含白話摘要、派工表、何時讀 policy/glossary；不再放大段縮寫）；不改已封存檔，只更新新 revision 的產品文件。
3. 確定性路由表（DO 形狀）：預設單 agent；只有 (a) 可平行唯讀探索 (b) 跨≥2 模組獨立工作 (c) 不可逆高風險需 fresh verifier (d) context 污染隔離 才拆；循序緊耦合任務永遠單 agent；票外記憶/RSI（Hermes）不在指揮迴路。路由表用程式讀，不靠模型即興。
4. 先探針後派工：因 GitHub #69386（custom provider DeepSeek 子代理可能收不到任務），P0 先跑 marker 探針（parent spawn DeepSeek/目前模型，要求只回 unique marker；記錄實際 agent_type/model/effort/fork_turns/rollout）；未過門自動退回獨立 `codex exec --sandbox read-only`。同步驗 profile 生效回讀（`codex exec -p <name>` 或等價）與 role discovery、AGENTS 載入鏈。
5. 行為驗收：
   - 真任務產出派工 receipt 含實際 agent_type/model/effort/fork_turns，與路由表相符；
   - DeepSeek marker 探針有 PASS/FAIL 真收據；FAIL 時派工走唯讀 exec fallback 且留痕；
   - 故意讓 verifier 試圖寫檔 → 被系統 sandbox 拒絕（不是只被 prompt 勸退）；
   - AGENTS.md 載入鏈實測：global/root/cwd 各一層，子目錄不放需自動載入的規則；總量不超限。
   - 以上所有任務執行 receipt 必須能獨立重算；若使用 fallback 唯讀 exec，必須記錄其實際命令、exit、模型、輸出 hash，不以 prompt 自報代替。

### P0-8｜fresh 唯讀審查進 gate、maker/verifier 分離

1. **獨立 principal＝不同 OS 身分與不同簽章金鑰（不是 prompt、不是同一 Main 帳號的 process）**：建立兩個專用 reviewer OS local 帳號（R1 結構 `AESReviewerR1`、R2 對抗 `AESReviewerR2`），各自獨立 Windows 登入權限；Main 執行帳號不得登入、不得 impersonate、不得啟動其 process（不給 `Log on as batch job`、不存其密碼/Token）。reviewer 僅由受保護 gate/OS scheduler（獨立帳號或 Owner 安裝的 guardian service）啟動，不由 Main 代跑；工作目錄與輸出目錄 ACL 對 Main 設「讀取/列出」只讀（拒絕寫入/改 ACL/刪除）。
2. **不可匯出、不可代簽的私鑰**：每位 reviewer 的私鑰生成並保存在其 OS 身分可控的不可匯出金鑰容器（Windows CNG/DPAPI non-exportable key 或等價硬體/OS 金鑰），私鑰 bytes 不落檔；Main 對私鑰檔/容器/簽章 API 無讀、無寫、無執行、無「以 reviewer 身分簽章」權限（ACL＋OS 隔離雙重）。Main 不能取得私鑰、也不能呼叫 signing oracle。公鑰（含 key thumbprint）釘在 Main 無寫權的 trust store（例如 `C:\ProgramData\AES\trust\reviewers\`，由 guardian/OS 管理；Main 只讀），其 expected thumbprint/digest 亦在受保護 trust-store，不靠 Main 可改的 repo 檔單獨決定。
3. **簽章 verdict**：每位 reviewer 簽 `verdict`，內容含 `reviewer_role`（R1/R2）、reviewer OS 身分、key id/thumbprint、reviewed subject digest、tree/file count、時間、nonce、model/session id、實際命令、exit code、ACCEPT/REJECT；validator 驗簽章＋公鑰 thumbprint＋role 與 key 對應＋digest＋nonce＋timestamp＋身分＋舊 replay 防護。R1 與 R2 必須不同 principal／不同金鑰；同一身分／金鑰不能同時當 R1 與 R2。
4. closure validator 必要證據加入 R1/R2 兩份有效簽章 verdict（fresh context、系統層唯讀）；REJECT 必擋 closure；Rejected rounds 保留；舊 r22 未簽章 review 只作歷史證據不能當新 revision gate 通過。
5. 行為驗收：
   - 缺 review 檔/digest 不符/subject 不一致/缺 R1 或 R2 → closure 必紅；
   - 故意把 REJECT verdict 塞入 → closure 必紅；
   - **Main 自行偽造完整 ACCEPT JSON（含正確 digest／時間／model id）→ 必紅（簽章/金鑰/身分不符）**；
   - **Main 若嘗試讀取 reviewer 私鑰/金鑰容器 → OS ACL 拒絕並留審計；Main 嘗試啟動 reviewer 帳號 process、impersonate、呼叫 signing oracle → 拒絕；Main 用自己生成的密鑰簽 R1/R2 → trust-store thumbprint 不符必紅；Main 用 R1 的金鑰/身分簽 R2 → role-key 不符必紅；同一 principal 簽兩份 → 必紅；**
   - 偷改 reviewer 輸出目錄／信任公鑰／trust-store／重播舊 subject ACCEPT → OS ACL 拒絕或 validator 必紅；
   - 以 gate/guardian 直接啟動 reviewer；Main 嘗試寫 reviewer 輸出目錄 → OS ACL 拒絕；
   - reviewer 在 `--sandbox read-only` 下嘗試寫檔 → OS 拒絕且收據記錄；
   - 保留 9eb0aa3 舊 review archive 歷史可讀。

### P0-9｜安裝／版本／安全／文件衛生（P0 止血必需項）

1. 重建三個 repo 的 `plugin-dist`、ZIP、installed cache：AES；**PA 的兩個 cache（Blueprint Compiler 0.6.1 與 FDE Stack 0.5.1，兩者目前都缺 `policy_gate.py` 且 `gate.py` hash 不同）**；**CKRS（含 P0-6 改的 3 份 SKILL.md 與 plugin-dist tree）**；三 repo 各自 commit/tag/freeze digest，AES 推送 main＋readback，PA/CKRS 無 remote 則 local freeze receipt＋digest readback；installed（含 PA 兩套 cache）與 repo 新 revision 一致；`aes version`/doctor/profile/README 版本單一真相；dirty tree/tag mismatch release gate 必擋。
2. 修 `scripts/secret_scan.py`（納入 sk- 等 pattern、移除硬編 Windows 憑證路徑、合成正負金鑰測試）；把 `security_v1` 接生產或統一 scanner；secret scanning 進 CI gate。
3. 修 `doctor` 區分 git unavailable/unsafe ownership/command failed 與 lock mismatch；宣告 Python/pytest/jsonschema 依賴；單一 runtime/venv；bootstrap 文件不再假設 PATH 有 python。
4. 套用 L01–L17 中屬 P0/P1 的衛生票：source 分母更正為 32 份不同文件（31 crosswalk＋source/AUDIT 工程收斂原件；formal-tree 同 SHA 副本去重），並把這個 32 分母寫入 manifest 與意圖憲法；LF/CRLF cache key 正規化＋tamper 負測、政策 caps 校準、terms Glossary、retention 留 P2。
5. 行為驗收：
   - installed-only 執行 `aes r21`/`aes policy`/新 facade 最小 e2e 通過；同一 test 在 repo 與 installed 三套（AES/PA/CKRS，且 PA Compiler 與 FDE 兩個 cache 分別核 hash）結果一致；三 repo commit/tag/digest/readback 收據齊；
   - 植入 `sk-` 測試金鑰 → scanner 必紅；正常檔必綠；憑證不進 log；
   - doctor 在無 git/ACL 禁止情境回正確 error code 而不誤報 lock mismatch；
   - dirty worktree 或版本不一致時 release gate 必擋。

## 3. 優先序與依賴（預設已定）

`P0-0 → P0-1/P0-2/P0-3/P0-4/P0-5/P0-6/P0-7/P0-8/P0-9`

- P0-2 的 registry 是 P0-1/P0-3/P0-6 的資料來源，先建骨架；P0-3 政策閘與 P0-5 facade 可平行但共用 registry；P0-8 review gate 最後鎖定；P0-9 安裝一致性放行前必過。
- 若同一時間只能做一項：依上方編號；但全部 P0 必須在同一票完成，不可只做 P0-1 就宣稱完成。

## 4. 零裁決預設（衝突自動裁決）

1. 衝突位階：行為證據 E1＞程式碼實查 E2＞文件 E3＞任一方自述；用戶原意＋時間越近規劃文件上位。
2. 未列技術選擇：選現有 repo 風格／stdlib 優先／不新增 runtime；政策引擎：自寫 PDP 熱路徑＋OPA CI shadow（Go binary v1.23.3 pin sha256）；Cedar 待可用 binding 驗證，deadline 2027-01-15；無需 Owner 裁決。
3. 未分類 action/facts：預設 ESCALATE，以補政策條文呈報；不得退回 Owner 逐項裁決。
4. 預算/成本：先以保守預設上限（單票 token/wall/cost、待決 max=0、TTL 上限）＋`UNCALIBRATED` 標示，跑 G0 baseline 校準；超限自動停止並白話報告。
5. 任何無法本地驗證（host attestation、DeepSeek provider、Void/VM 外部站）標 `UNVERIFIED` 進殘餘帳附期限 2027-01-15，不阻塞其他 P0。
6. 任何既有 0/失敗/缺 env 依賴，先修環境或改 stdlib 路徑；不得以 ambient 環境成敗當產品通過。

## 5. 行為級驗收總表（停點前必全過）

| 驗收 | 方法（真跑／負例／故意弄壞） | 通過條件 |
|---|---|---|
| Baseline 可重現 | 重跑 validate_r20/21/22 ＋全量 pytest，記 timestamp/command/env/hash | exit 0，結果與新 revision 收據一致；不是只讀自述 |
| 收據不可假造 | 手改 node/elapsed/digest/刪測試/假收據 | validator 全紅；真跑全綠 |
| 四層標籤 | registry 自動掃描＋新增孤兒模組/命令 | 孤兒必報警；未接線不得計完成 |
| 政策閘真主路徑 | 真任務主路徑 effect＋14 forbids/3 escalate/path traversal/hook 繞過負測 | 全部 DENY/ESCALATE 正確；無繞過；receipt chain DB 可驗 |
| PA 九閘 | 弄壞任一閘/缺 assure receipt | chain 必紅；installed cache 有 policy_gate 且 hash 對 |
| 零裁決 goal→成品 | 一句 goal 啟動真小任務（可丟棄） | 不中途問人；成品＋例外卡；owner-report 真數字；私人狀態正確 |
| 意圖憲法 | 增/刪 MUST atom、跨版 lineage | diff/gate 正確抓出；無未授權 DROP |
| AIKD | 偽造全 x JSON＋自簽 NRTV；真 e2e fixture corpus；模板重複 | 偽造不得 PASS_REPLACEMENT；真跑三分母/DOC-00/EEE/12-slot；重複模板被擋；45 REQ 全表有狀態 |
| 編制四件 | DeepSeek marker 探針、profile 回讀、role discovery、AGENTS 載入鏈、verifier 寫檔負測 | 派工 receipt 真實；探針有 PASS/FAIL；唯讀由 OS 強制；fallback 留痕 |
| fresh review gate | 缺 review/REJECT/digest 錯 | closure 必紅；reviewer 唯讀不可寫 |
| 安裝/安全/版本 | installed-only e2e、secret 正負 probe、doctor git/ACL 負測、dirty tree | installed 同 repo；scanner 紅綠正確；doctor 錯誤語義正確；release gate 擋 dirty |

## 6. 停點（Stop point）與交付

- **停點 1（研究已停）：** 本檔與報告完成，已停；Owner 一句話啟動後才進施工。
- **停點 2（P0 施工完）：** 全 P0 範圍、全部行為驗收、fresh 唯讀審查（簽章＋ACL 獨立 principal）ACCEPT、全量回歸與負向 mutant、三 repo additive revision 封存（AES commit/tag＋非 force push main＋遠端 readback；PA/CKRS commit/tag＋freeze digest＋local readback）、三套 plugin-dist/cache 重建、delivery manifest 驗證，全部 PASS 即停；寫白話結案報告（先結論、再證據、路徑、殘餘 UNVERIFIED 到期日）。不得自行展開 P1/P2，也不得再開新研究輪。
- **提前停止條件（fail-closed）：** 基線漂移、封存歷史被污染、行為驗收紅燈未修、fresh review REJECT 未解、install/版本不一致未修、審查者不可唯讀——任一成立即停在該點，輸出白話阻斷報告與已留證據，不帶病往前。
- **不在本票：** 公開發布／商業化／HMAC host attestation／正式 qualification／Hermes 全記憶 RSI／完整 AIKD 語意蒸餾主體／P2/P3 大工程（清單在報告第九節；後續另票）。

## 7. 交付物

1. 新 revision 產品碼＋測試（不改封存舊 bytes）。
2. 新 evidence tree、freeze receipt、delivery manifest（路徑/雜湊）。
3. 白話結案報告（一頁內先結論；含前後對照、行為驗收結果、殘餘帳）。
4. 更新後 README/AGENTS/registry/Glossary（同版本真相）。

---
*票面結束。Owner 只需說「啟動 P0」或上述一句話；內容不需要再裁決。*
