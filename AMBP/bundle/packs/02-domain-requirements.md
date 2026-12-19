# PACK02 · 領域與需求索引（AES）

本檔只索引唯一 OpenSpec delta；不另立行為規格。

- REQ-AES-001 — Profile 與主權邊界：3 既有 plugin（blueprint-compiler 0.3.4、fde-stack 0.1.0、CKRS 0.5.0）＋單一 aes-joint 資料 profile＋python -m aes；VERSION=0.4.0、AMBP_REVISION=2026.12.20-r4；無第 4 plugin/runtime/scheduler；Main 單一 canonical writer；CKRS runtime 不依賴 PA-ASES。
- REQ-AES-002 — Host probe 與 portable ExecPlan fallback：必要 groups goal/spawn/send/wait/close；plan 可選；缺 plan → portable_execplan_fallback/LIMITED 且 host_authenticity_verified=false；缺必要 group → BLOCKED_HOST_CAPABILITY；caller 提供 probe 非 host 認證。
- REQ-AES-003 — ExecPlan/DAG 驗證：plan_id/plan_version/goal_id/status/tasks；id 唯一、依賴存在、拒 cycle、Kahn 拓樸序；不同 lane 無依賴序的 write_scope 重疊拒（含目錄與 *）；GoalCard goal_id 一致。
- REQ-AES-004 — 歷史 v0.2.0 CKRS binding（已由 REQ-AES-019/021 的 v0.5 bridge 取代；0.6.x 不得作 active）：單一 Goal/Plan 綁定與 CKRS 子 run 綁定：bind-ckrs 驗 gate ACTIVE/COMPLETED、run_binding 全部 SHA、host activation/completion hash，輸出父子 binding receipt（LOCAL_TEST_ENV_ONLY_STRUCTURAL）；tamper/缺件拒；不得第二 active plan。
- REQ-AES-005 — 三輪有界 LOOP 與 early stop：max 3 rounds；ACCEPTED 立即 terminal；round3 FAILED→EXHAUSTED；resume/rename 不重置；第4次 begin 拒；UNKNOWN→BLOCKED_UNKNOWN terminal；單一 SQLite。
- REQ-AES-006 — Effect identity 與 reconcile、同根因最多兩策略：effect_id 穩定不含易變 plan/lane/attempt；attempt_id 分離；APPLIED 冪等；UNKNOWN 阻塞需非空 evidence reconcile；NOT_APPLIED 最多一次重試；第3個 distinct strategy 拒。
- REQ-AES-007 — Lane cap 與隔離：CKRS full 宣告 2–4 read-only lanes；共享同時 active children<=3（分波 [3,1]）；canonical_writer=false；lane write_scope 互斥；Python threads 不算 lanes；activation M0-M4 按 profile；worktree/AC08 另證。
- REQ-AES-008 — 證據軸與誠實 receipt：provenance/independence/semantic_alignment/challenge 分離；結構 receipt 標 TEST_ENV_ONLY 且 host_authenticity_verified=false；MISSING/UNKNOWN/INSUFFICIENT 保留；不捏造 telemetry；CEE 合成 demo 標 synthetic。
- REQ-AES-009 — CEE 描述性比較工具：preregister 一次、holdout seal/open 各一次、trial_cap；provenance gate；完整 N/P/C/J 配對輸出描述性 metrics 與 legacy observational fields；claim_scope 固定 DESCRIPTIVE_ONLY，不作為任何相對優勢主張、需求或驗收條件。
- REQ-AES-010 — 讀取式組合：不改 PA-ASES_Workspace/CKRS_Workspace；只以 CLI/檔案 receipts 協作；src/aes runtime 不 import pa_ases/ckrs 且 stdlib only；隔離測試覆蓋。
- REQ-AES-011 — 交付、讀回與回滾：private candidate 以相對路徑 SHA-256/bytes manifest 驗證，偵測 missing/unlisted/tamper/unsafe path；doctor 唯讀；LOOP 證據≤5；fresh review；回滾=revert/前 tag/flag-off；不宣正式 release/J5。
- REQ-AES-012 — 安全與無人值守衛生：secret 不入 repo/log/argv/文件；憑證只由本機 helper 讀取；CLI 背景非互動無 GUI；push 前 secret scan；違規 HOLD；license PENDING 與 PA PRODUCT_HOLD 保留。
- REQ-AES-013 — Activation 強制閘門與單一 active Goal/Plan：activation validate 檢 GoalCard、ACTIVE ExecPlan、LaneMatrix（M1 單 lane；M2–M4 2–4 read-only disjoint lanes、distinct worktree/base_commit）、full HostCapabilityReceipt（AVAILABLE/ok/missing 空/goal,spawn,send,wait,close 全 true/plan_mode 一致/host_authenticity_verified=false）；M2–M4 的 --ckrs-full 另須合法 v0.5 binding（parent goal/plan digest、checks.run_binding_verified、mission、scope；見 REQ-AES-021）；RoundGuard.register_activation 以 mission_id PK 登記唯一 active activation（不同 receipt → ACTIVATION_CONFLICT、同 receipt 冪等）；round begin 與 effect begin 未登記 → ACTIVATION_REQUIRED。
- REQ-AES-014 — v0.2.0 Effect mission scope：所有 effect 操作（begin/complete/unknown/reconcile/status）與 CLI 必須帶 mission_id（空/缺 → INVALID_SCOPE 或 BAD_ARGUMENTS）；跨 mission 操作拒（EFFECT_MISSION_MISMATCH）；APPLIED 冪等、UNKNOWN 需非空 evidence reconcile、NOT_APPLIED 一次重試等不變。
- REQ-AES-015 — v0.2.0 CEE 完整性：每次載入重算 prereg digest、trial registration_digest 必須相符；holdout 未 seal 前 record_trial 拒、evaluate 前必須 open_holdout 且 open/evaluate 重驗 holdout sha256/bytes（缺失或 tamper 拒）；單 writer 鎖（STUDY_BUSY）；confidence==1-alpha；pair_id strip 正規化且重複拒；cost/tokens/wall_seconds 非負；synthetic_demo 的 evaluate claim_scope 固定 DESCRIPTIVE_ONLY。
- REQ-AES-016 — v0.2.0 契約硬化（v0.3/v0.4 增量見 REQ-AES-017..025）：load_profile 全欄位（plugin_bindings/lanes/activation 精確清單/budget/modes/claim_status）；scope 拒絕對、drive、UNC、..並正規化 ./ // 大小寫；probe_host token 邊界防 substring 誤判；manifest exclude 限相對路徑、排除 out 自身並記錄 excluded、驗 duplicate/file_count/total_bytes/sha256、不跟隨 symlink/reparse；bundle 驗必要 5 成員、unique、role、安全路徑、digest；ckrs_bridge 拒非物件 JSON、drive、traversal、symlink 越界；argparse 錯誤一律 JSON exit 2；新增 activation/lanes CLI；claim_status 僅保留 native_plan_e2e 與 formal_release，退役 claim key 拒。
- REQ-AES-017 — CKRS v0.5.0 baseline：profile plugin_bindings 精確為 pa-ases-blueprint-compiler 0.3.4、pa-ases-fde-stack 0.1.0、ckrs 0.5.0；pin plugin tree 6fbabda2…；0.6.1/0.6.2 binding 一律 DEPRECATED／拒，只可作 legacy 歷史讀取。
- REQ-AES-018 — P-1 Freeze & Import：AES-PA-ASES 來源為 PA main 8a9493e（tree 54b886d），AES-CKRS 來源為 CKRS main 2ec7090（tree b48c570、plugin tree 6fbabda）；新 clone 無 origin remote、baseline tag、SHA-256 inventory、無 gitfile/cache/secret；不改 plugin ID/version/tag，不公開散布上游副本。
- REQ-AES-019 — CKRS v0.5 read-only bridge：核 brief↔jit 綁定、JIT O0–O8 完成與 triggered O6、query-summary、report-audit、delivery-manifest 全雜湊；輸出新 AES_CKRS_V050_BINDING_RECEIPT（LOCAL_TEST_ENV_ONLY_STRUCTURAL、host_authenticity_verified=false）；偵測 0.6.x 檔案即拒。
- REQ-AES-020 — 單一 Goal/Plan 與三輪不重置：RoundGuard 以 stable goal_key 綁 mission；new mission_id／rename 不可重用同一 goal_key 重開；ACCEPTED 必須提供 64-hex acceptance_digest 與非空 evidence_ref，缺則 ACCEPTANCE_EVIDENCE_REQUIRED 且保留 IN_FLIGHT。
- REQ-AES-021 — Activation 真消費：validate_activation 新增 ckrs_full；M2–M4 請求 CKRS full 而無 v0.5 binding → CKRS_BINDING_REQUIRED；M1 單 lane 必須有非空 single_lane_reason；CKRS binding 必須為 v0.5 receipt。doctor 可帶 --ckrs-root 執行 CKRS version 比較 live version/tree；未提供標 NOT_PROVIDED，不符必須 ok=false。
- REQ-AES-022 — CEE 證據來源 gate：非 synthetic study 的 trial 必須有 telemetry_verified=true、非空 raw_ref 及 judge_provenance{judge_id,independent_of_maker=true,raw_ref}；任何缺失回 EVIDENCE_UNVERIFIED；type 不符在 record_trial 即拒；輸出僅供描述性比較。
- REQ-AES-023 — AMBP v0.4 與工具鏈：以 PA-ASES Blueprint Compiler 重編 sources r4 → 四 PACK/dag/discovery/bundle；自檢 validate_bundle；FDE Execute/Assure/Deliver 方法落地；全棧工程 LOOP ≤5 iterations（product L3 delivery rounds 仍 ≤3，兩者分層不得混計）。
- REQ-AES-024 — 交付與邊界：完整測試/E2E/fresh review/secret scan/manifest/建置安裝或 verify/readback 證據；憑證僅本機 helper；push 至 shw097-team/AES 並 remote SHA/tree 一致；PA PRODUCT_HOLD/J5、CKRS/AES license PENDING、native Plan LIMITED、正式 release NOT_AUTHORIZED 不變。
- REQ-AES-025 — Owner 2026-12-20 撤回前版相對優勢比較需求與原意：profile claim_status、AMBP requirements/acceptance、CEE 與現行報告不得再要求、設門檻或宣稱任何相對優勢；CEE 輸出固定 DESCRIPTIVE_ONLY。

## 領域概念

- **AES**：Agentic Engineering Stack：PA-ASES × CKRS 的組合與路由契約（本專案 v0.4.0）
- **AMBP**：Agent-Ready Master Blueprint Package：可供外部 AI/工程團隊直接施工的套件（GOAL、四 PACK、bundle、acceptance、OpenSpec、governance）
- **GoalCard**：mission 的目標/約束/驗證/停止條件與來源（HOST_NATIVE_GOAL 或 PORTABLE_GOAL）
- **ExecPlan**：append-only 版本化執行計畫（plan_id/plan_version/goal_id/status/tasks）
- **LaneMatrix**：唯讀/可寫 lane 的責任、write scope、worktree、agent_id 與並行波次安排
- **RoundGuard**：單一 SQLite 狀態機：mission 最多三輪、ACCEPTED 早停、FAILED 第三輪 EXHAUSTED、UNKNOWN terminal
- **EffectIdentity**：effect_id（穩定邏輯操作）與 attempt_id（round/plan_revision/lane/nonce）分離
- **CEE**：Comparative Evaluation Harness：paired arms N/P/C/J 的描述性比較工具；保留 legacy 觀測欄位，claim_scope 固定 DESCRIPTIVE_ONLY，不作為相對優勢主張。
- **M0–M4**：M0 native direct、M1 thin posthoc、M2 adaptive cross-core、M3 assured strict、M4 evaluation
- **TEST_ENV_ONLY**：本地結構/測試證據，非正式資格、非 host authenticity、非 J5
- **AES-PA-ASES**：AES_Workspace 內凍結的 PA-ASES 工程核心複本；目錄別名，不改上游 plugin identity。
- **AES-CKRS**：AES_Workspace 內凍結的 CKRS v0.5.0 知識研究核心複本；目錄別名，不改 ckrs plugin identity。
- **CKRS v0.5.0 Baseline**：Owner 2026-12-20 指定的唯一 CKRS 整合基線；v0.6.1/v0.6.2 只作失敗反例。
- **GoalKey**：跨 mission alias 的穩定 logical goal 鍵；同一 key 不得換 mission_id 重開三輪。
- **AcceptanceBinding**：ACCEPTED 必須綁 acceptance_digest 與 evidence_ref 的同 digest 驗收證據。
- **ProvenanceGate**：非 synthetic comparative trials 的 telemetry/judge provenance 必要欄位；缺則 EVIDENCE_UNVERIFIED。
