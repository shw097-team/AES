# AES — Agent-Ready Master Blueprint（2026.12.20-r3, v0.3.0）

**產品：** AES — Agentic Engineering Stack（PA-ASES × CKRS 的組合與路由契約）
**狀態：** **v0.3.0 全域整合升級候選**（AMBP `2026.12.20-r3`；v0.2.0 `MAIN_PRIMARY` 為前版歷史）；`1+1>2`＝`NOT_PROVEN`；正式 OSS release＝`NOT_AUTHORIZED`。
**權威：** Owner 2026-12-20 最新授權（`OWNER-AUTHORIZATION-2026-12-20-v03.md`）> 本藍圖 / `core/profiles/aes-joint.json` > 其他文件。
**版本註記：** 本文 §1–§8 為 v0.1.0 歷史、§9–§10 為 v0.2.0 歷史；**現行 v0.3.0 契約以 §11 為準**。舊文中的 CKRS 0.6.1 陳述已由 Owner 2026-12-20「CKRS v0.5.0 baseline；0.6.1/0.6.2 反例」決策取代。
**主角度：** 前輪《AES_PA-ASES × CKRS 全域整合升級藍圖》＋《AES × PA-ASES × CKRS 全域整合升級：鑑定、交叉比對與可執行方案》之修正後整合

---

## 1. 原意與設計裁決

1. **不重作原生能力**：Codex 原生 Goal、native subagents、worktree/隔離工作區、既有 PA-ASES Blueprint Compiler/FDE 三 Skills、CKRS 0.6.1 三入口與 gate 是執行面；AES 只做「貼合路由 + 契約 + 狀態機 + 證據綁定」。
2. **3 個既有 Plugin + 1 個薄 profile，不是第 4 個 runtime**：
   - `pa-ases-blueprint-compiler 0.3.4`（DISCOVERY/COMPILE/REVISE 四 PACK+bundle；本 repo 的 AMBP bundle 即由其風格契約編譯）
   - `pa-ases-fde-stack 0.1.0`（fde-execute / fde-assure / fde-deliver）
   - `ckrs 0.6.1`（knowledge-search / research / technical-investigation＋Native Orchestration Gate）
   - `core/profiles/aes-joint.json`（資料檔）＋ `src/aes/`（薄編排 CLI：只管契約與紀錄，不是 scheduler）
3. **主權分離**：Main 唯一 canonical writer；子代理唯讀；CKRS 不依賴 PA-ASES；AES 不改 PA-ASES/CKRS Workspace；PA-ASES `PRODUCT_HOLD`/J5 與 CKRS v0.6.1 release 不變。
4. **貼合性優化**：在 native 能力上補「可驗證契約」——GoalCard 綁定、版本化 ExecPlan、lane 上限/分波、三輪 round guard、穩定 effect_id/reconcile、CKRS 父子 binding、CEE 預登記。**不改** native 研究演算法、不重寫代理 runtime。

## 2. 來源與校正（前輪鑑定摘要）

- **已核事實**：PA-ASES 工作樹 `engineering-main@87d5da2`（tree `cbad429`）、main `8a9493e`；`PRODUCT_HOLD`、J5 pending、226 run `formal:false`、`GITHUB_HOSTED_UNPROTECTED`；CKRS main `b5cca6f`、tag `v0.6.1`→`94fd295`、tree `3e1a11d3…`、`FORMAL_RELEASED_PRIMARY_CLOSED`、license PENDING、v0.5 `COST_FAIL`、v0.6 `QUALITY_NOT_PROVEN`。
- **校正的 P0 點**（藍圖原文 → 本 AMBP 的處理）：
  - 藍圖以為 CKRS strict 需要 native Plan；實際 CKRS 0.6.1 只需 `goal/spawn/send/wait/close`，接受 `portable_execplan_fallback`。本版 **明定 portable ExecPlan 為合法 fallback，標 `LIMITED`**；本機 probe `plan_available=false`。
  - 藍圖把 CKRS `host-receipt-verify`/closeout 的 PASS 當 assured；實際 `--local-test-env-only` 是 `STRUCTURAL_ONLY_LOCAL_TEST`、`host_authenticity_verified=false`。本版所有相關證據標 `TEST_ENV_ONLY`。
  - 單一 mission Goal/Plan 與 CKRS 每 run 的 `goal-card.json`/`execplan.json` 需父子綁定：本版用 `aes bind-ckrs` 產生 `AES_CKRS_BINDING_RECEIPT`（parent goal/plan digest ↔ child run hashes + gate ACTIVE/COMPLETED + host activation/completion hash 驗證）。
  - lane 上限：CKRS 宣告 2–4 read-only lanes；共享同時 active children ≤3（分波 spawn）；worktree/AC08 另證，**不以 CKRS receipt 冒充**。
  - 預算：CKRS 只硬限 CLI call counter；token/wall 為 ADVISORY/UNKNOWN。CEE G2 需真 telemetry，缺則 `UNKNOWN`。
  - CKRS CI drift：`validate.yml:33` 硬編 `0.6.0` vs `plugin.json` `0.6.1` 本地確證；藍圖中的遠端 check-run 與因果未獨立讀回。**本版不修改 CKRS Workspace**，只在 CR-REGISTER 列為外部提案。
  - `1+1>2`：CEE 未實跑前一律 `NOT_PROVEN`；repo 內 synthetic CEE demo 只證明 CLI 可用，不是效果證據。
  - 本輪另發現 CKRS 0.6.1 生命週期小缺陷：closeout 後 gate COMPLETED 使 `jit-advance` 不能把 O8 轉 DONE；列為外部 CR-AES-002 的 P1 提案。

## 3. 整合架構

```text
Owner (single) ──> Native Codex: Goal / ExecPlan(portable if no native plan) / subagents / worktrees
                         │
                         ▼
               AES thin orchestration (src/aes, stdlib)
     ┌───────────────────┼──────────────────────────┐
     ▼                   ▼                          ▼
 aes-joint profile   RoundGuard (SQLite)        CEE Study (prereg/holdout)
 (M0–M4, caps)       rounds/strategies/effects   N/P/C/J + G0/G1/G2
     │                   │                          │
     └─────────┬─────────┴──────────────┬───────────┘
               ▼                        ▼
   PA-ASES (read-only input)      CKRS 0.6.1 (read-only input)
   AMBP bundle verify             run gate + host receipts
   blueprint-compile/FDE          research/knowledge-search/technical-investigation
               │                        │
               └──────► Evidence / Delivery manifest / GitHub AES ◄──────┘
```

**模式**：M0 native direct；M1 thin single-lane posthoc；M2 adaptive cross-core；M3 assured strict（高風險/跨文件/full）；M4 CEE evaluation。能力按需，不每次全開。

## 4. 可執行契約（本版已實作）

| 契約 | 檔案/命令 | 規則 |
|---|---|---|
| Profile | `core/profiles/aes-joint.json` | `max_delivery_rounds=3`、`early_stop_on_acceptance=true`、`reset_rounds_on_resume=false`、`max_same_root_cause_strategies=2`、`shared_max_active_children=3`、CKRS lanes `2–4`、portable ExecPlan fallback、`BLOCK_RECONCILE` |
| Schemas | `core/contracts/aes-orchestration.schema.json`、`task.v2.schema.json` | GoalCard/ExecPlan/LaneMatrix/HostCapabilityReceipt/ActivationReceipt/DelegationReceipt/CKRSBindingReceipt/OrchestrationState/CEEStudy；舊 task schema 保留，v2 additive 補 `IN_FLIGHT` 等 |
| Host probe | `aes host-probe` | 觀測 `goal/spawn/send/wait/close`；plan 可選；缺必要群組→`BLOCKED_HOST_CAPABILITY`；`host_authenticity_verified=false` |
| Plan 驗證 | `aes plan validate` | id 唯一、依賴存在、拒循環、Kahn 拓樸排序、strict 要 lane/write_scope/expected；不同 lane 且無依賴序的 write_scope 重疊→拒；GoalCard goal_id 一致 |
| LaneMatrix | `aes.orchestration.validate_lanes` | 1–4 lanes、CKRS full 要 2–4、角色合法、`canonical_writer` 必須 false、write_scope 互斥、分波 `[3,1]` |
| Round guard | `aes round init/begin/finish/status` | 單一 mission binding/deadline；round1/2 FAILED→READY、round3 FAILED→EXHAUSTED；ACCEPTED terminal；UNKNOWN→BLOCKED_UNKNOWN；第 4 次/重開/逾期/改 binding 全拒 |
| Strategy | `aes strategy record` | 同 mission 同 root_cause 最多 2 個 distinct strategies；第三個 `STRATEGY_CAP`；重複冪等 |
| Effect | `aes effect begin/complete/unknown/reconcile/status` | 穩定 `effect_id`；`attempt_id` 分離；APPLIED 冪等；UNKNOWN 阻塞至 reconcile（evidence 非空）；NOT_APPLIED 最多一次重試，第二次 `RETRY_EXHAUSTED` |
| CKRS binding | `aes bind-ckrs` | 檢 CKRS `research-gate.json` ACTIVE/COMPLETED、`run_binding.files` 全部 SHA、`host-activation`/`host-completion` 與 gate hash；輸出父子 receipt（`LOCAL_TEST_ENV_ONLY_STRUCTURAL`） |
| AMBP bundle | `aes do` / `aes.paases_bridge.verify_bundle` | 檢 `bundle.json` 必填、成員 hash、`bundle_digest`/`content_digest`、拒絕未申報/逃逸路徑 |
| CEE | `aes cee ...` / `src/aes/cee.py` | prereg 一次、holdout seal/open 一次、trial_cap、必填 N/P/C/J、duplicate 拒、G0→G1→G2、interaction `QJ−QP−QC+QN`、CI 下界>0 且 J>max(N,P,C) 才 PASS，缺 cost→COST_UNKNOWN，預設 NOT_PROVEN |
| Manifest | `aes manifest-build` / `verify-manifest` | 相對 POSIX 路徑、SHA-256、bytes；偵測 missing/unlisted/hash/bytes/unsafe |

## 5. 證據與限制（交付時點）

- **真跑**：`pytest` 全套、`scripts/e2e_demo.py`（真 CLI：host-probe、plan validate、round/strategy/effect、bind-ckrs 對真 CKRS 0.6.1 COMPLETED run、CEE 合成 demo、AMBP bundle 驗證）；raw 在 `evidence/tests/`、`evidence/e2e/`。
- **CKRS binding 的來源**：本輪複製 2026-12-19 CKRS 0.6.1 gate 真 run（4 條原生唯讀子代理、completion 結構 PASS）到 `evidence/external/ckrs-run-2026-12-19/`，再以 `aes bind-ckrs` 驗證；屬 `TEST_ENV_ONLY` 結構 receipt、`host_authenticity_verified=false`。
- **未做（NOT_PROVEN/LIMITED）**：無 native Plan 工具（portable fallback）；無真實 CEE 效果 study（repo 內僅 synthetic demo）；無獨立 host attestation；無正式 release/J5；未重跑 PA-ASES/CKRS 的產品測試；未修改它們。
- **CI**：`.github/workflows/validate.yml` 為 candidate（pinned actions SHA；不設 required check）；遠端 CI 是否全綠需 GitHub actions 實跑後回讀。

## 6. 外部工具鏈與邊界

- **PA-ASES**：本機只讀工作樹／plugin cache；AMBP bundle 由 `python -m pa_ases compile` 產生（只寫本 repo `AMBP/bundle`）；不寫入 PA-ASES_Workspace。
- **CKRS 0.6.1**：只讀取 plugin/cache 與既有 run receipt；AES runtime 不 import `ckrs`/`pa_ases`（`tests/test_cli_and_isolation.py` 檢查）。
- **憑證**：GitHub token 由本機 helper 讀取、只在本機 PowerShell 程序記憶體內使用；不入 repo/log/文件；push 前 secret scan。
- **License**：AES LICENSE 待 Owner 選擇（`LICENSE-PENDING.md`）；不重散布 `AES_Workspace/source` 的 FDE 教學等第三方內容。

## 7. 給外部 AI／工程團隊的接手順序

1. 讀 `AMBP/GOAL.md` → `AMBP/blueprint/01`→`02`→`03`→`04` → `AMBP/governance/CR-REGISTER.md`。
2. `python -m aes doctor`、`python -B -m pytest -q -p no:cacheprovider`、`python scripts\e2e_demo.py` 重建證據。
3. 讀 `docs/EVIDENCE-MAP.md` 與 `evidence/loop/LOOP-LOG.md` 了解每條主張的證據等級。
4. 續作前先決定：是否取得 native Plan（或維持 portable fallback）、是否核准 CEE 真 study、是否要修改 CKRS CI／PA-ASES（各需各自 CR；AES repo 不代做）。
5. 任何新變更：加 schema/negative tests → 更新 `AMBP/sources.json` 並重建 bundle → 跑全套＋E2E → 更新 loop/evidence → 重建 `DELIVERY-MANIFEST.json` → 才 PR。

> **歷史交付裁決：** AES v0.2.0 於 2026-12-19 曾為主用版本（現已被 v0.3.0 升級取代）；本地證據 `TEST_ENV_ONLY`。`1+1>2`、品質/成本勝過原生、formal release 皆 **NOT_PROVEN / NOT_AUTHORIZED**；PA-ASES `PRODUCT_HOLD`、J5 pending；CKRS v0.6.1 的歷史反例 bytes 保留但不作 active baseline。

## 8. Reuse-first 與最小自建（Owner 2026-12-19 追加）

- 原則：最大化使用既有工具鏈、技術、研究、證據與 runtime；只做必要、最小的自建設計與工程量，避免重造輪子。
- **重用**：PA-ASES Blueprint Compiler 0.3.4（AMBP bundle 產生）、PA-ASES FDE 三 Skills/policies（方法契約）、CKRS 0.6.1 三入口＋Native Orchestration Gate＋search/evidence/closeout、Codex 原生 Goal/multi-agent/worktree、SQLite/argparse/json/hashlib（stdlib）、pytest、Git/GitHub 與 pinned actions、前輪研究/證據。
- **最小自建**：`round_guard.py`（單一 SQLite round/strategy/effect 狀態）、`orchestration.py`（薄 Goal/Plan/Lane/probe/activation validator）、`ckrs_bridge.py`/`paases_bridge.py`（唯讀 receipt 邊界，保持零 runtime 依賴）、`cee.py`（CEE small module）、`evidence.py`/`cli.py`（manifest/CLI 封裝）、profile/schema/policies、tests/scripts。
- **避免**：第二 compiler／研究引擎／scheduler／state DB／Goal tracker／agent runtime、第四 plugin、常駐 daemon、第三方 runtime 依賴；任何新自建須先證明既有工具無法以薄 adapter 滿足。完整表見 [`../docs/REUSE-DECISIONS.md`](../docs/REUSE-DECISIONS.md)。

## 9. v0.2.0 升級變更（AMBP 2026.12.19-r2；2026-12-19）

| 契約 | v0.2.0 變更 | 檔案/命令 | 對應 |
|---|---|---|---|
| Activation 強制閘門 | `activation validate` 驗 GoalCard/ACTIVE ExecPlan/LaneMatrix/full HostCapabilityReceipt/CKRS binding；`--state` 登記進 SQLite activations；`round begin`/`effect begin` 未登記即 `ACTIVATION_REQUIRED` | `src/aes/orchestration.py`、`src/aes/round_guard.py`、`src/aes/cli.py`；`aes activation validate` | REQ-AES-013、AC-19 |
| 單一 active Goal/Plan | `activations` 表以 `mission_id` 為主鍵；同 receipt 冪等（reused）；不同 receipt/activation_id → `ACTIVATION_CONFLICT`；`RoundGuard.begin(..., activation_receipt=)` 可原子登記 | `round_guard.py` schema + `register_activation`/`_register_activation_tx` | REQ-AES-013、AC-19 |
| LaneMatrix | M1 單 lane；M2–M4 必填 2–4 read-only lanes；multi-lane 必須 distinct worktree（路徑）與合法 base_commit（7–64 hex）；`lanes validate` CLI | `orchestration.validate_lanes`、`aes lanes validate` | REQ-AES-013/016、AC-22 |
| Effect mission scope | 所有 effect API/CLI 必填 `mission_id`（空/缺 → `INVALID_SCOPE`/`BAD_ARGUMENTS`）；跨 mission 拒 | `round_guard.py`、`cli.py` | REQ-AES-014、AC-20 |
| CEE 完整性 | 載入重算 prereg digest、trial digest 檢查；holdout 未 seal 前 record 拒；evaluate 要求 opened 且 open/evaluate 重雜湊；單 writer lock；confidence==1-alpha；pair strip；非負 cost/tokens/wall；synthetic claim_scope=NOT_PROVEN | `src/aes/cee.py` | REQ-AES-015、AC-21 |
| Profile/scope/probe | full profile 欄位與 activation 精確清單；scope 正規化拒絕絕對/drive/UNC/`..`；probe token 邊界 | `orchestration.py`、`core/profiles/aes-joint.json`、`core/contracts/aes-orchestration.schema.json` | REQ-AES-016、AC-22 |
| Manifest | 相對路徑 exclude、out 自身排除、manifest 記錄 `excluded`；verify 驗 duplicate/file_count/total_bytes/sha256；symlink/reparse 不跟隨 | `src/aes/evidence.py` | REQ-AES-016、AC-23 |
| Bundle/CKRS bridge | bundle 必要 5 成員、unique、role、安全路徑、bundle_digest/content_digest；bridge 拒非物件 JSON、drive、traversal、symlink 越界 | `src/aes/paases_bridge.py`、`src/aes/ckrs_bridge.py` | REQ-AES-016、AC-24 |
| CLI/版本 | argparse errors 一律 JSON exit 2；版本 `0.2.0`、`ambp_revision 2026.12.19-r2`、profile `product_version 0.2.0` | `cli.py`、`__init__.py`、`pyproject.toml` | AC-01、AC-24 |

**證據與邊界（v0.2.0）**：本升級以 CKRS 0.6.1 Native Orchestration Gate 進行授權研究（結構性 `STRUCTURAL_ONLY_LOCAL_TEST`、`host_authenticity_verified=false`），以 PA-ASES Blueprint Compiler runtime 唯讀重編 `AMBP/bundle`（6 成員）並由 `paases_bridge` 驗證；本地 pytest、E2E、manifest、secret scan、fresh review 與 push readback 為 `TEST_ENV_ONLY` 證據。`1+1>2`、品質/成本優勢、native Plan E2E、真 host attestation、remote required CI、正式 release/license、PA-ASES J5/PRODUCT_HOLD 全部維持 `NOT_PROVEN`/`LIMITED`/`HOLD`；CR-AES-006..010 只於本次 Owner 任務授權範圍內記錄，其餘維持 `PROPOSED`。

## 10. 主用升格、結案與移交（Owner 2026-12-19）

- **狀態變更**：AES 本體 v0.2.0（AMBP `2026.12.19-r2`）由 Owner 2026-12-19 授權**由候選升格為主用 `MAIN_PRIMARY`**，所有通過審查的內容已在 `main` 並推送至 `shw097-team/AES`；本地 `AES_Workspace\AES` 與 main/origin/main 同步。
- **AMBP 契約不變**：`sources.json`/bundle 仍為 r2、digest `20125757cffa878e60c9fa45e7a8e08cab0c564a4f28223d1c01564de5a89152`；version `0.2.0`；tests 107（0 failed/error、1 具名 skip）。
- **結案/移交**：repo 根 `CLOSEOUT.md`、`HANDOFF.md`；Owner 授權 `OWNER-AUTHORIZATION-2026-12-19-main-promotion.md`；CR-AES-011（主用升格）。
- **不變邊界**：`1+1>2`/品質/成本優勢 `NOT_PROVEN`；native Plan E2E `LIMITED`；`host_authenticity_verified=false`；formal OSS release `NOT_AUTHORIZED`；AES LICENSE `PENDING`；PA-ASES `PRODUCT_HOLD`/J5、CKRS v0.6.1 release/license `PENDING`；PA-ASES_Workspace/CKRS_Workspace 未改。主用升格不等於正式資格或外部 HOLD 解除。

## 11. v0.3.0 全域整合升級（AMBP 2026.12.20-r3）

- **Owner 決策**：CKRS v0.5.0 唯一基線；v0.6.1／v0.6.2 為 `DEPRECATED_COUNTEREXAMPLE`；舊 0.6.1 pin/bridge 不得被現行 activation 使用。
- **P-1 實物**：`AES_Workspace/AES-PA-ASES`＝PA main `8a9493e`；`AES_Workspace/AES-CKRS`＝CKRS rollback main `2ec7090`（v0.5.0、plugin tree `6fbabda…`）；獨立 clone、無 origin、baseline tag、SHA inventory；目錄別名不變更 plugin identity。
- **新能力**：`ckrs_v050_bridge`／CLI `bind-ckrs-v050`；`doctor --ckrs-root` live readback；`goal_key` 反 alias 重置；ACCEPTED 綁 `acceptance_digest`＋`evidence_ref`；`activation --ckrs-full` 必填 v0.5 binding；M1 `single_lane_reason`；CEE 非 synthetic provenance gate。
- **AMBP**：sources r3＝14 turns（含 Owner U08–U10 與 conflict C01）、24 REQ、26 DAG、35 AC；bundle 以 PA-ASES Blueprint Compiler compile；`discovery.json` 保留 inferred R02 被 conflict C01 取代的歷史。
- **不變限制**：3 個既有 plugin＋薄 profile；工程 LOOP ≤5、產品 L3 ≤3；無真 CEE/真 host attestation/J5/正式 release；`1+1>2`、品質／成本優勢 `NOT_PROVEN`。
