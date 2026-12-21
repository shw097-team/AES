# AES — Agentic Engineering Stack（v0.6.1）

**AES = PA-ASES × CKRS 的 thin execution control plane 契約**：三個既有 Plugin（PA-ASES Blueprint Compiler 0.3.5、PA-ASES FDE Stack 0.1.1、**CKRS 0.5.2**）＋一個 active `aes-joint` profile family＋ `aes` CLI。AES 不新增第四個 Plugin、不建 scheduler、不重作原生 Goal/Plan/子代理研究能力。

> **狀態分離：** Owner 2026-12-21 版本化 promotion CR 已將 AES 由 v0.5.0 升格為 **`MAIN_PRIMARY_RELEASED_V0_6_0`** 並併入 `shw097-team/AES` main（release tag `v0.6.1`、CR-AES-023、Owner r8；保留 v0.5.0 舊 tag／bytes）。AES 0.6.1 內含 AMBP `2026.12.21-r7`（主用＋可執行施工）與本 SESSION 全部 additive runtime 能力；R2-P8 仍 `AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`（runtime 未實作部分仍 PLANNED）。AES-CKRS 同步升為 v0.5.2、AES-PA-ASES plugin 升為 Blueprint Compiler 0.3.5／FDE Stack 0.1.1（PA 產品 0.1.0／core 不變，`PRODUCT_HOLD`／J5 pending 不變）。所有本地 receipt 仍 `TEST_ENV_ONLY`、`host_authenticity_verified=false`，不代表 host attestation、PA-ASES J5 或 formal qualification；CKRS/AES license `PENDING`、CEE `DESCRIPTIVE_ONLY` 不變。

> **AES 系列集中政策（Owner 2026-12-20）：** 本 `shw097-team/AES` repo 是 AES 與 AES 系列（`AES-PA-ASES`／`AES-CKRS`）的唯一集中交付點；上游 `CKRS`／`PA-ASES` repo 已凍結並在 README 宣告不再更新，未來所有更新／升級統一集中於 AES 與 AES 系列。詳見 [`docs/REPO-FREEZE-POLICY.md`](docs/REPO-FREEZE-POLICY.md)。

## 安裝（v0.6.1 plugin ZIP）

- Codex 本地安裝／GPT 私人外掛建立：使用 [`release/aes-0.6.1-plugin.zip`](release/aes-0.6.1-plugin.zip)（archive root 為單一 `aes/` 目錄，含 portable `plugin.json`、`.codex-plugin/plugin.json`、`skills/aes-workflow/SKILL.md`、self-contained `runtime/` 與 `scripts/aes_cli.py`）。
- 解壓後驗證：`python -B aes\scripts\aes_cli.py version`、`python -B aes\scripts\aes_cli.py doctor --root aes\runtime`。
- GPT 私人 plugin：上傳同一個 zip 建立 skills-only plugin；詳見 [`RELEASE-v0.6.1.md`](RELEASE-v0.6.1.md) 與 [`docs/PLUGIN-INSTALL.md`](docs/PLUGIN-INSTALL.md)。

## 這個 repo 是什麼

| 路徑 | 內容 |
|---|---|
| [`AMBP/`](AMBP/README.md) | **Agent-Ready Master Blueprint Package 2026.12.21-r7（AES v0.6.1）**：GOAL、四份 Blueprint、Owner v05／v06、OpenSpec `build-aes`（REQ-001..047）、`sources.json`（17 turns）、PA-ASES Blueprint Compiler bundle、58 acceptance、CR register（至 CR-AES-023）、r2 施工契約與 R2-P0..R2-P7 實作；P7-PG released／P8 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime PLANNED） |
| [`core/`](core/) | 現行 `profiles/aes-joint.json`、`contracts/` schemas、`policies/`（authority／effects／qualification） |
| [`src/aes/`](src/aes/) | AES 0.6.1 控制面模組：`orchestration`、`round_guard`、`cee`、`ckrs_v050_bridge`、`ckrs_bridge`（legacy only）、`paases_bridge`、`evidence`、`cli`；AES 0.6.1 / AMBP r7 R2 runtime：`control_ledger`、`host_adapter`、`plan_registry`、`orchestrator`、`delegation`、`effects_v2`、`research_adapter`、`paases_evidence`（TEST_ENV_ONLY） |
| [`tests/`](tests/) | pytest：v0.4 回歸＋r5/r6 AMBP 文件契約／vNext runtime 單元、整合、負測／bundle／狀態／防降級測試 |
| [`evidence/`](evidence/) | v0.1–v0.5 歷史證據保留；r6 vNext 證據在版本化路徑（`evidence/vnext/e2e`、`evidence/loop/LOOP-LOG-v0.5.0-r6.md` 等） |
| [`scripts/`](scripts/) | `e2e_demo.py`、`secret_scan.py`、`build_ambp.sh` |
| [`docs/`](docs/) | EVIDENCE-MAP、LOOP-REPORT、REUSE-DECISIONS、歷史研究 |

## 快速開始（Python 3.11+，runtime 僅標準庫；以下只列現行可用 CLI）

```powershell
cd <repo-root>
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONPATH = "$PWD\src"
python -B -m aes version
python -B -m aes doctor
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B scripts\e2e_demo.py
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

可選安裝：`python -m pip install -e .` 後直接使用 `aes ...`。

### v0.6.1 / AMBP r7 可用 CLI（JSON 契約；v0.4 指令保留）

```text
python -m aes version
python -m aes doctor [--root PATH] [--ckrs-root PATH]
python -m aes profile show
python -m aes host-probe --tools-json '["goals__get_goal","multi_agent_v1__spawn_agent", ...]'
python -m aes plan validate --plan FILE [--goal-card FILE] [--lenient]
python -m aes plan bind-goal|import-native|revise|activate|supersede|list|current ...
python -m aes host bind-native ...
python -m aes lanes validate --lanes FILE [--ckrs-full]
python -m aes activation validate ...
python -m aes orchestrate activate|next|record-event|grant|verify-grant|record-result|record-delegation|merge|verify-accept|stop ...
python -m aes orchestrate effect-begin|effect-complete|effect-unknown|effect-reconcile|effect-status ...
python -m aes round init|begin|finish|status ...
python -m aes strategy record ...
python -m aes effect begin|complete|unknown|reconcile|status ...
python -m aes research request|collect ...
python -m aes evidence-v2 verify-assure|verify-install|manifest-build|manifest-verify ...
python -m aes bind-ckrs-v050 --run-dir DIR ...
python -m aes cee preregister|status|seal-holdout|open-holdout|record-trial|evaluate --study DIR ...
python -m aes manifest-build --run-dir DIR --out FILE
python -m aes verify-manifest --manifest FILE --run-dir DIR
```

### R2 vNext 命令（v0.6.1 / AMBP r7；本地測試全部 TEST_ENV_ONLY）

`aes plan bind-goal|import-native|revise|activate|supersede|list|current`、`aes host bind-native`、`aes orchestrate activate|next|record-event|grant|verify-grant|record-result|record-delegation|merge|verify-accept|stop`、`aes orchestrate effect-begin|effect-complete|effect-unknown|effect-reconcile|effect-status`、`aes research request|collect`、`aes evidence-v2 verify-assure|verify-install|manifest-build|manifest-verify`；
候選接縫：PA-ASES candidate `execute --aes-root --grant`；AES-CKRS candidate `aes-handoff`。

## 一次典型 AES 啟用（v0.6.1 / AMBP r7；vNext runtime 本地已實作，TEST_ENV_ONLY）

1. **GoalCard**：`goal_id`、objective、constraints、verification、stop_conditions、source。
2. **ExecPlan／PlanRevision**：`aes plan validate` 驗拓樸、依賴、write-scope；R2-P2 append-only PlanRevision/CAS 與 `aes plan bind-goal/import-native/revise/activate/supersede` 已實作並本地測試。
3. **LaneMatrix**：CKRS full 宣告 2–4 條 read-only lanes；共享 active children ≤3；`canonical_writer=false`；R2-P4 已加入 HostEvent/DelegationReceipt 與真實 git worktree/scope 檢查並本地測試（TEST_ENV_ONLY）。
4. **host-probe**：只分類 caller/fixture 工具清單；缺 plan token 時 portable fallback 標 `LIMITED`。**這不代表宿主永久沒有 Native Plan**；R2-P2 `host_adapter.py` 已實作本機 raw parser/NativeBindingReceipt，但證據僅 `LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION`。
5. **RoundGuard**：`round init`（stable `goal_key`、binding、deadline）→ `begin` → `finish`；`ACCEPTED` 早停，第 3 輪 `FAILED` → `EXHAUSTED`，`UNKNOWN` → `BLOCKED_UNKNOWN`。
6. **Effect**：穩定 `effect_id` 與獨立 `attempt_id`；`APPLIED` 冪等；`UNKNOWN` 先 reconcile；`NOT_APPLIED` 僅一次重試。
7. **CKRS v0.5.2 研究（如需）**：`brief` → `jit-init/advance` → `search` → `report-audit` → `manifest-build`；以原生 read-only 子代理執行研究，再用 `aes bind-ckrs-v050` 驗證並產生 `AES_CKRS_V050_BINDING_RECEIPT`（`LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`）。R2-P6 request/handoff 接合與 `research request|collect` 已實作並本地測試。
8. **CEE（描述性）**：`preregister` → `seal-holdout` → `record-trial` → `open-holdout` → `evaluate`；完整配對輸出描述性統計與 legacy 觀測欄位，`claim_scope` 固定 `DESCRIPTIVE_ONLY`。

## 設計紅線

- **原始上游唯讀、副本可候選升級**：`PA-ASES_Workspace`／`CKRS_Workspace`／`source` 不改；`AES-PA-ASES`／`AES-CKRS` 保留 P-1 baseline commit/tree/tag，只可另開 candidate branch/version 升級；`src/aes` 不 import `pa_ases`／`ckrs`。
- **不捏造證據**：caller probe 與 CKRS v0.5 binding 是結構 receipt；`TEST_ENV_ONLY` 不等於正式資格；`host_authenticity_verified=false`；缺 telemetry 不當 0。
- **Status separation**：AMBP 主用／runtime 狀態／qualification／release 分欄；不得把文件測試或 local TEST_ENV_ONLY 當正式驗收。
- **三輪 / 兩策略 / early stop**：`max_delivery_rounds=3`、`max_same_root_cause_strategies=2`；resume 不重置。
- **唯一活計畫**：AMBP/OpenSpec 是需求權威；Native Plan 是視圖；AES plan_registry 是 append-only CAS 控制記錄（R2-P2 已實作並本地測試）；PA/CKRS 只從屬 receipts。
- **Enforcement 誠實**：AES/PA CLI 管理路徑才是 machine-enforced；Main native tool calls cooperative；native direct 是 `UNENFORCED_NATIVE_DIRECT`，不計 strict pass。
- **CEE 僅描述性**：不再有相對優勢 claim；profile 不接受退役 claim key；CEE 輸出不作產品承諾。
- **無秘密**：憑證只由本機 helper 或環境使用，不入 repo、log、文件、receipt 或 argv。

## AMBP 與交付

- 入口：[AMBP/README.md](AMBP/README.md)、[AMBP/MASTER-BLUEPRINT.md](AMBP/MASTER-BLUEPRINT.md)、[AMBP/GOAL.md](AMBP/GOAL.md)
- 四 PACK：`AMBP/blueprint/01-intent-outcomes.md` … `04-implementation-verification.md`；編譯產物在 `AMBP/bundle/`
- 驗收：[AMBP/acceptance/cases.tsv](AMBP/acceptance/cases.tsv)（58 案：1–36 v0.5 重跑、37–47 DOC_CONTRACT_TESTED、48–56 PASS_TESTED（TEST_ENV_ONLY）、57–58 PLANNED）
- 本輪 LOOP：[evidence/loop/LOOP-LOG-v0.5.0-r6.md](evidence/loop/LOOP-LOG-v0.5.0-r6.md)、[docs/LOOP-REPORT.md](docs/LOOP-REPORT.md)
- 交付 manifest：`DELIVERY-MANIFEST.json`

## 已知限制

- **R2-P0..R2-P7 已於 v0.6.1 / AMBP r7 實作並本地測試（TEST_ENV_ONLY）**：host adapter、plan_registry、orchestrator/grant/lease、delegation/worktree、research handoff、paases evidence、PA/CKRS candidate branch 接線；R2-P7-PG 已 released；R2-P8 為 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime 仍 PLANNED）。
- Native Plan E2E `LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION`：R2-P2 本機 raw adapter 已實作並本地測試；不由舊 fixture 推論宿主無能力，亦不宣 host attestation 或無限制 native E2E。
- CKRS v0.5.2 binding 是檔案／雜湊結構 receipt：`LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`；正式 host attestation 未取得。
- 遠端 CI 為 candidate workflow，不設 required check；R2-P8 hash-pinned CI 為可選另案 CR。
- CEE 只有合成 demo（明標 synthetic）；無真實效果研究，且輸出僅描述性。
- AES v0.6.1 是 Owner 授權的 package release，不是 formal OSS 授權、PA-ASES QUALIFIED 或 J5；LICENSE 仍 PENDING。
- PA-ASES `PRODUCT_HOLD`／J5 pending、CKRS/AES license `PENDING`、CEE `DESCRIPTIVE_ONLY`、外部 HOLD 均未改變。

## v0.5.0 變更（2026.12.21-r7）

- r5 AMBP 依 r2 完整升級：REQ-AES-026..036、DAG T28..T38、AC-AES-37..58；狀態分離與 Open Owner Decisions；完整內嵌 thin control plane 的契約與防降級。
- r6 完成 R2-P0..R2-P7 runtime 實作並本地測試：vNext contracts/profile/migration、Native raw adapter、PlanRevision CAS、ExecutionGrant/LaneLease/PA strict gate、HostEvent/DelegationReceipt/worktree、bounded effect/recovery、CKRS v0.5 handoff、PA assure/deliver receipts 與統一 manifest。
- AES-PA-ASES candidate `candidate/aes-v050-strict-gate` 與 AES-CKRS candidate `candidate/aes-v050-handoff` additive 接縫；baseline commit/tree/tag 與原始上游不動。
- 版本／profile／lock 為 `0.5.0`／`2026.12.21-r7`；sources 20 turns／47 REQ／50 DAG／76 AC；AC-48..56 本地 PASS_TESTED、AC-57..58 PLANNED；claim `native_plan_e2e=LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION`、`formal_release=NOT_AUTHORIZED`。
- 保留 v0.4 與 r5 可執行功能／歷史證據；新增 r6 vNext 測試、E2E、review、delivery 證據。

## v0.4.0 歷史摘要

v0.4.0 撤回前版相對優勢比較需求，CEE 固定 `DESCRIPTIVE_ONLY`、profile 退役 claim key 拒絕、AMBP r4。完整內容見 git 歷史與 `upgrade-2026.12.20-v04/`。

## AMBP 2026.12.21-r7 主用＋可執行施工（2026-12-21）

- Owner 2026-12-21 預授權（`AMBP/OWNER-AUTHORIZATION-2026-12-21-r7.md`、`CR-AES-022`）：AMBP 升級為 `2026.12.21-r7`，governance `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（主用＋可執行施工）；v0.5.0 package release／tag `v0.5.0` 不變。
- R2-P8 `AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`：OIRP／AIKD／CEE（僅 DESCRIPTIVE_ONLY）／SBB／RCA Specialist／strict-gate 加嚴等 runtime 尚未實作前仍 `PLANNED`。
- 新增 REQ-AES-037..047、T39–T50、AC-AES-59..76；sources 20 turns／47 REQ／50 DAG／76 AC；bundle 重建並同步 lock/profile/plugin-dist runtime；自檢見 `AMBP/r7/` 與 `evidence/r7/`。
- 邊界：`TEST_ENV_ONLY`、`host_authenticity_verified=false`、PA `PRODUCT_HOLD`／J5 pending、license `PENDING`、CEE `DESCRIPTIVE_ONLY`；撤回之相對優勢比較不恢復；原始上游唯讀。

## AES v0.6.1 版本化 promotion（2026-12-21；CR-AES-024／Owner r9）

- Owner 2026-12-21 新授權：將已測試候選全部升格主用、併入 main 並發布。
- AES `0.6.0` → **`0.6.1`**（AMBP 維持 `2026.12.21-r7`）：納入 CEE 退役 claim 寫入邊界硬化與 full-stack-loop 證據。
- AES-CKRS `0.5.1` → **`0.5.2`**（metadata/packaging additive patch；tree `1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc`）；AES-PA-ASES test-only main promotion（plugin `0.3.5`／`0.1.1` 不變）。
- 新增 `AMBP/OWNER-AUTHORIZATION-2026-12-21-r9.md`、`CR-AES-024`、`RELEASE-v0.6.1.md`、`release/aes-0.6.1-plugin.zip`；保留 v0.6.0/v0.5.0 舊 tags／bytes／歷史 evidence。
- `TEST_ENV_ONLY`、`host_authenticity_verified=false`、PA `PRODUCT_HOLD`／J5 pending、CKRS/AES `LICENSE-PENDING`、CEE `DESCRIPTIVE_ONLY` 不變。

## AES v0.6.0 版本化 promotion（2026-12-21；CR-AES-023／Owner r8）

- Owner 2026-12-21 明確授權版本化 promotion：AES `0.5.0` → **`0.6.0`**（AMBP 維持 `2026.12.21-r7`）；AES-CKRS `0.5.0` → **`0.5.1`**；AES-PA-ASES plugin：Blueprint Compiler `0.3.4` → **`0.3.5`**、FDE Stack `0.1.0` → **`0.1.1`**（PA 產品 `0.1.0`／core `core/2026.12.07-r1` 不變，PA CR 見 `AES-PA-ASES/delivery/CR-2026-12-21-PLUGIN-VERSION-PROMOTION.md`）。
- 同步更新：`plugin.json`（`plugin-dist/aes`）、`core/profiles/aes-joint.json`、`core/AES.lock.json`、`RELEASE-v0.6.0.md`、tag `v0.6.0`、`DELIVERY-MANIFEST.json`、`release/aes-0.6.0-plugin.zip`；舊 `v0.5.0` tag／bytes 保留。
- 本 SESSION additive runtime 內容（皆納入 v0.6.0）：同 DB 控制面接縫、Adaptive Routing 候選、strict evidence v2、host raw export/M2-M3 本地結構閘門、PA/CKRS 合法成員與相容 tree、P8 candidate workflow；全部本地 receipt 仍 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。
- 邊界不變：R2-P8 runtime 未實作部分仍 PLANNED；PA-ASES `PRODUCT_HOLD`／J5 `PENDING_INDEPENDENT_SIGNOFF`、CKRS/AES `LICENSE-PENDING`、CEE `DESCRIPTIVE_ONLY`、host-attested native plan／外部 HOLD 未自我認證關閉。
