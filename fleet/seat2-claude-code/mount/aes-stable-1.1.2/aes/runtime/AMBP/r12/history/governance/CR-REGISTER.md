# AES Change Request Register — 2026-12-22（v0.11.0 / AMBP 2026.12.22-r12）

| 欄位 | 內容 |
|---|---|
| Mission / Project | AES（PA-ASES × CKRS 薄組合契約） |
| 現行版本 | `0.11.0`；AMBP `2026.12.22-r12`；Runtime `V0110_FSCL_R12_IMPLEMENTED_LOCAL_TESTED` |
| 授權 | `OWNER-AUTHORIZATION-2026-12-22-r14.md`；`CR-AES-029`（Owner 2026-12-22 第二輪 AES 全棧 LOOP 授權） |
| 簽章狀態 | 不產生、不冒用密碼學簽章；Owner 授權以文字紀錄為準 |

> 本 register 僅記錄 AES scope。原 PA-ASES／CKRS workspace 為唯讀輸入；其正式 promotion、release、license 與 J5 仍由原權面裁決。

## 1. CR 總表（CR-AES-001..028 為歷史紀錄；現行以 CR-AES-029 為準）

| CR ID | 主題 | 狀態 | 原 upstream 影響 |
|---|---|---|---|
| `CR-AES-001` | Thin joint profile、portable fallback、lane caps、parent-child binding（v0.1.0 基礎） | `ACCEPTED_BY_OWNER_TASK_2026-12-19` | 無；僅 AES scope |
| `CR-AES-002` | CKRS CI version drift 與 JIT lifecycle 提案 | `PROPOSED_TO_CKRS_OWNER` | 未套用；原 repo 唯讀 |
| `CR-AES-003` | PA-ASES AMBP integration 提案 | `PROPOSED_READ_ONLY` | 未套用；原 repo 唯讀 |
| `CR-AES-004` | CEE pre-registration harness | `READY_PROPOSED` | 無；描述性 harness |
| `CR-AES-005` | CI candidate workflow | `CANDIDATE_ONLY_IN_AES_REPO` | 不套用 upstream；不設 required check |
| `CR-AES-006` | Activation 強制閘門 | `ACCEPTED_BY_OWNER_TASK_2026-12-19` | 無；AES CLI／state |
| `CR-AES-007` | 真實 CEE 研究（另需預算／資料核准） | `PROPOSED` | 無；本輪不執行真 study |
| `CR-AES-008` | Host adapter 邊界 | `PARTIAL_ACCEPTED_CLI_ONLY` | 無；未新增 plugin／hook |
| `CR-AES-009` | 版本候選與 license 命名 | `PARTIAL_ACCEPTED_VERSION_CANDIDATE` | 無；license PENDING |
| `CR-AES-010` | 外部 CR 與唯讀邊界 | `PROPOSED` | 無；upstream 不變 |
| `CR-AES-011` | v0.2.0 主用升格、工程衛生與移交 | `ACCEPTED_BY_OWNER_TASK_2026-12-19` | 無；其後由 v0.3.0 取代 |
| `CR-AES-012` | P-1 Freeze／Import 與目錄別名 | `AUTHORIZED_BY_OWNER_TASK_2026_12_20` | 只建私人快照，不改 upstream |
| `CR-AES-013` | CKRS v0.5.0 rebaseline 與 0.6.x legacy 隔離 | `AUTHORIZED_BY_OWNER_TASK_2026_12_20` | 不改 CKRS repo／tag |
| `CR-AES-014` | Stable goal_key 與 acceptance evidence binding | `AUTHORIZED_BY_OWNER_TASK_2026_12_20` | 無 |
| `CR-AES-015` | CKRS full binding consumption 與 single-lane reason | `AUTHORIZED_BY_OWNER_TASK_2026_12_20` | 無 |
| `CR-AES-016` | CEE provenance gate | `AUTHORIZED_BY_OWNER_TASK_2026_12_20` | 無 |
| `CR-AES-017` | AMBP r3、工程 LOOP ≤5 與交付 readback | `AUTHORIZED_BY_OWNER_TASK_2026_12_20` | 無；v0.3.0 歷史 |
| `CR-AES-018` | Owner 撤回前版相對優勢需求；CEE 描述性；AMBP r4 / v0.4.0 | `AUTHORIZED_BY_OWNER_TASK_2026_12_20` | 無；只改 AES scope |
| `CR-AES-019` | AMBP r5／v0.5.0：內嵌 r2 thin execution control plane 施工方案；AMBP 主用可施工、runtime R2-P0..P8 預定 | `AUTHORIZED_BY_OWNER_TASK_2026_12_20` | 無；只改 AES scope／AMBP；不改上游 |
| `CR-AES-020` | AMBP r6／v0.5.0：實作 R2-P0..R2-P7 thin execution control plane；P7-PG 與 P8 仍另案／預定 | `AUTHORIZED_BY_OWNER_TASK_2026_12_20` | 無；只在副本 candidate branch 加 additive 接縫 |
| `CR-AES-021` | AES v0.5.0 升格主用、發布、併入 main | `AUTHORIZED_BY_OWNER_TASK_2026_12_21` | 無；僅 AES scope |
| `CR-AES-022` | AMBP 2026.12.21-r7 全域升級、修補與主用＋可執行施工定案 | `AUTHORIZED_BY_OWNER_TASK_2026_12_21` | 無；僅 AES scope |
| `CR-AES-023` | AES v0.6.0 版本化 promotion（AES-CKRS 0.5.1、PA plugins 0.3.5/0.1.1） | `AUTHORIZED_BY_OWNER_TASK_2026_12_21` | 無；僅 AES scope |
| `CR-AES-024` | AES v0.6.1（CKRS 0.5.2、PA test-only main promotion） | `AUTHORIZED_BY_OWNER_TASK_2026_12_21` | 無；僅 AES scope |
| `CR-AES-025` | R2-P8 全量 runtime 修補與 AES 全棧版本化升級 | `AUTHORIZED_BY_OWNER_TASK_2026_12_21` | 無；僅 AES scope |
| `CR-AES-026` | AES 全棧工程閉環 FSC-2026.12.21-r1 升級（v0.8.0 / AMBP r9） | `AUTHORIZED_BY_OWNER_TASK_2026_12_21` | 無；僅 AES scope |
| `CR-AES-027` | AES 全棧 r10 落地、工具鏈實裝、LOOP AUDIT 與版本 0.9.0 | `AUTHORIZED_BY_OWNER_TASK_2026_12_21` | 無；僅 AES scope |
| `CR-AES-028` | AMBP 2026.12.22-r11 / AES 0.10.0（FSCL：FSOC + Oracle Lock + SBB-LI + FSAR + Mission Gate + True Consumption + EDL） | `AUTHORIZED_BY_OWNER_TASK_2026_12_22` | 無；僅 AES scope |
| `CR-AES-029` | AMBP 2026.12.22-r12 / AES 0.11.0（第二輪完整檢查、缺口修補與 trust hardening） | `AUTHORIZED_BY_OWNER_TASK_2026_12_22` | 無；僅 AES scope |

## 2. 詳細紀錄

### CR-AES-001 — Joint profile 與 bounded orchestration

v0.1.0 基礎：薄 `aes-joint` profile、portable ExecPlan fallback（LIMITED）、lane caps、parent-child binding、三輪 delivery、effect identity。`authorized by user task 2026-12-19`；僅 AES scope。

### CR-AES-002 — CKRS upstream 提案（未套用）

對 CKRS owner 的 CI version drift／JIT lifecycle 提案維持 `PROPOSED_TO_CKRS_OWNER`；本 AES 不改 CKRS workspace、tag、release 或 bytes。

### CR-AES-003 — PA-ASES integration（唯讀）

AES 以 PA-ASES Blueprint Compiler 唯讀編譯自身 AMBP；不寫 PA-ASES 原 repo，不改其分母、Oracle、trust-root 或 `PRODUCT_HOLD`／J5。

### CR-AES-004 — CEE pre-registration harness

提供 Study、holdout、trial cap 與 provenance 驗證。v0.4.0 依 CR-AES-018 調整為描述性比較；不執行真實研究；真研究需另行 Owner 核准。

### CR-AES-005 — CI candidate only

AES repo 可有 candidate workflow，pinned actions、least privilege；不是 required check，不取代 qualification。

### CR-AES-006..011 — v0.2.0 歷史變更

Activation 強制閘門、真實研究另案、CLI-only host adapter 邊界、版本候選、外部 CR 維持提案、v0.2.0 主用升格與移交。均由 Owner 2026-12-19 任務授權，僅 AES scope；現行狀態由後續版本承接。

### CR-AES-012 — P-1 Freeze／Import

保存 `AES-PA-ASES`（PA main 8a9493e）與 `AES-CKRS`（CKRS main 2ec7090／v0.5.0）私人快照、baseline tag、SHA inventory；clone 無 origin；不改 plugin identity，不公開散布。

### CR-AES-013 — CKRS v0.5.0 baseline

Profile、activation 與 doctor 改消費 CKRS 0.5.0；0.6.1／0.6.2 僅失敗反例；舊 reader 僅 legacy 遷移。

### CR-AES-014 — GoalKey / Acceptance binding

goal_key 防止 alias 重置三輪；ACCEPTED 綁 acceptance_digest 與 evidence_ref。

### CR-AES-015 — CKRS full consumption

M2–M4 `--ckrs-full` 需 v0.5 binding；M1 需 single_lane_reason。

### CR-AES-016 — CEE provenance

非 synthetic trial 需 telemetry_verified、raw_ref、judge_provenance；缺則 `EVIDENCE_UNVERIFIED`。

### CR-AES-017 — AMBP r3 / delivery

v0.3.0 建立 AMBP r3、工程 LOOP 與交付 readback；完整證據保留於 v0.3.0 commit 與 `upgrade-2026.12.20-v03/`。

### CR-AES-018 — Owner 撤回前版需求（歷史）

- **Disposition**：`AUTHORIZED_BY_OWNER_TASK_2026_12_20`。
- **來源**：Owner 2026-12-20 追加指示：直接刪除前版相對優勢比較需求與原意。
- **內容**：版本升 `0.4.0`／r4；profile `claim_status` 僅 `native_plan_e2e`、`formal_release`，其他 key → `PROFILE_INVALID`；CEE evaluate 固定 `claim_scope="DESCRIPTIVE_ONLY"`，移除退役結果欄位；AMBP r4、acceptance 36 案、OpenSpec、現行文件同步。
- **保留**：CKRS v0.5.0 基線、P-1、單一 Owner／Main、LOOP ≤5／L3 ≤3、暫緩／license／LIMITED 邊界。
- **邊界**：不重寫歷史 evidence；不改 upstream；不建立新效果宣稱或正式 release。

### CR-AES-019 — AMBP v0.5.0 / 2026.12.20-r5 主用可施工定案

- **Disposition**：`AUTHORIZED_BY_OWNER_TASK_2026_12_20`。
- **來源**：Owner 本回合指示：依 `research/aes-global-integration-2026.12.20-r2/research-report.md` 升級、自檢、修補 AES 現行 AMBP，並將檢測／修補後新版 AMBP 直接升格為「主用＋可執行施工」；授權以本機憑證推送 `shw097-team/AES`。
- **內容**：版本升 `0.5.0`／r5；新增 `REQ-AES-026..036`、DAG `T28..T38`、文件契約 AC 與 runtime 預定 AC；AMBP 自足內嵌原生 adapter／append-only PlanRevision CAS／ExecutionGrant＋LaneLease／DelegationReceipt＋worktree／bounded L3＋ReviewerReceipt／CKRS v0.5 research handoff／PA assure-deliver unified manifest／enforcement boundary／R2-P0..P8＋P7-PG／Open Owner Decisions／防降級驗收。
- **狀態分離**：AMBP `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`；runtime `V040_RUNTIME_BASELINE_R2_TARGET_PLANNED`；`TEST_ENV_ONLY`、`host_authenticity_verified=false`；formal release `NOT_AUTHORIZED`。不得把本 CR 解讀為 R2-P0..P8 已實施、E2E 已完成或正式資格。
- **保留**：CKRS v0.5.0 唯一基線、P-1 快照、單一 Owner／Main、三輪／early stop／不重置、CEE 描述性、LOOP ≤5／L3 ≤3、所有 暫緩/license/license pending 邊界；v0.4 歷史證據不改寫。
- **邊界**：原始上游唯讀；副本 baseline tag 不移動；P8／promotion／hook 等 Open Owner Decisions 未代決。

### CR-AES-020 — R2 runtime 實作施工（歷史）

- **Disposition**：`AUTHORIZED_BY_OWNER_TASK_2026_12_20`。
- **內容**：實作 vNext contracts/profile/migration、`host_adapter.py`、`plan_registry.py`、`orchestrator.py`、`delegation.py`、`effects_v2.py`、`research_adapter.py`、`paases_evidence.py` 與 CLI 命令；AES-PA-ASES candidate `AES strict gate` 與收據；AES-CKRS candidate read-only `aes-handoff`。
- **狀態**：runtime `V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED`；R2-P0..R2-P7 local structural tests passed；R2-P7-PG `OPEN_OWNER_DECISION`／預定；R2-P8 預定。
- **邊界**：`TEST_ENV_ONLY`、`host_authenticity_verified=false`；不宣正式 release、J5、host authenticity；baseline tags/upstream 未改；P7-PG 未過。

## 3. 非宣稱

- 不宣稱正式 `PRODUCT_QUALIFIED`、`DELIVERED`、`CLOSED`、J5 或 release。
- 不宣稱 host authenticity、native Plan E2E 或真實 CEE 效果。
- 不將 v0.3.0 及更早歷史 evidence 中的舊條文當作現行需求。


### CR-AES-021 — AES v0.5.0 升格主用、發布、併入 main（歷史）

- **Disposition**：`AUTHORIZED_BY_OWNER_TASK_2026_12_20`。
- **來源**：Owner 2026-12-20 指示：進行 0.5 的升格主用、發布、併入 REPO 的 MAIN；產出 0.5 完整 zip 供 Codex 安裝及 GPT 私人建立＋安裝外掛。
- **內容**：AES v0.5.0 升格 `MAIN_PRIMARY_RELEASED_V0_5_0`，發布 tag `v0.5.0`、併入 `shw097-team/AES` main；新增 `plugin-dist/aes`、`dist/aes-0.5.0-plugin.zip`、`RELEASE-v0.5.0.md`、Owner v07。
- **邊界**：`TEST_ENV_ONLY`、`host_authenticity_verified=false`；PA-ASES `PRODUCT_HOLD`／J5 pending、CKRS/AES license `PENDING`、CEE `DESCRIPTIVE_ONLY`、R2-P8 預定 不變；不改上游 workspace 或 CKRS／PA-ASES 原始 repo。

### CR-AES-022 — AMBP 2026.12.21-r7 全域升級、修補與主用＋可執行施工定案

- **Disposition**：`AUTHORIZED_BY_OWNER_TASK_2026_12_21`（Owner 預授權：修補升級新版 AMBP 直接升格／授權／宣達為「主用＋可執行施工」）。
- **來源**：《AES_全域藍圖》r2、《AES-CKRS_升級藍圖》r1、《AES-PA-ASES_升級藍圖》r1 與本 SESSION 前兩輪 CKRS 研究（toolchain audit、blueprint conformance、全域升級方案）。
- **內容**：AMBP revision `2026.12.20-r6` → `2026.12.21-r7`；AMBP governance status `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（主用＋可執行施工）；R2-P8 由 預定 轉 `AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`（runtime 仍 預定）；新增 REQ-AES-037..047、DAG T39–T50、AC-AES-59..76（DOC_CONTRACT_TESTED 與 預定 分列）、`AMBP/r7/` 自檢與工具覆蓋、Owner authorization 2026-12-21-r7；重建 bundle 並同步 lock/profile/plugin-dist runtime。
- **狀態分離**：v0.5.0 package release／tag `v0.5.0` 不變（`MAIN_PRIMARY_RELEASED_V0_5_0`）；AMBP 為 r7 主用可施工定案；runtime `V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED`；`TEST_ENV_ONLY`、`host_authenticity_verified=false`；PA `PRODUCT_HOLD`／J5 pending、CKRS/AES license `PENDING`、CEE `DESCRIPTIVE_ONLY`、formal qualification 不變；R2-P8 runtime 未實作前不得標 PASS_TESTED；新版本 release 需另行 Owner 版本化核准。
- **保留**：v0.3/v0.4/v0.5/r6 歷史 evidence 與既有 AC-01..58 不改寫；原始上游 PA-ASES_Workspace／CKRS_Workspace／AES_Workspace/source 唯讀；CKRS 0.5.0 唯一基線（6fbabda baseline、0972acb candidate allowlist；remote b5a4a6a mismatch 列 CR-U05 待對帳）。

### CR-AES-023 — AES v0.6.0 版本化 promotion（AES-CKRS 0.5.1、PA plugins 0.3.5/0.1.1）

- **Disposition**：`AUTHORIZED_BY_OWNER_TASK_2026_12_21`（Owner 明確授權版本化 promotion）。
- **內容**：AES `0.5.0` → `0.6.0`（AMBP 維持 `2026.12.21-r7`）；AES-CKRS `0.5.0` → `0.5.1`；AES-PA-ASES Blueprint Compiler `0.3.4` → `0.3.5`、FDE Stack `0.1.0` → `0.1.1`（PA 產品 `0.1.0`／core `core/2026.12.07-r1` 不變）；同步 plugin.json／profile／lock／RELEASE／tag／manifest／ZIP 與 README／AGENTS；保留 v0.5.0 舊 tag／bytes。
- **狀態分離**：package release `MAIN_PRIMARY_RELEASED_V0_6_0`；AMBP `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`；`TEST_ENV_ONLY`、`host_authenticity_verified=false`；PA `PRODUCT_HOLD`／J5 pending、CKRS/AES `LICENSE-PENDING`、CEE `DESCRIPTIVE_ONLY`、R2-P8 runtime 未實作部分 預定 不變。
- **保留**：v0.3/v0.4/v0.5/r6 歷史 evidence、v0.5.0 tag／bytes、上游唯讀。


### CR-AES-024 — AES v0.6.1（CKRS 0.5.2、PA test-only main promotion）

- **Disposition**：`AUTHORIZED_BY_OWNER_TASK_2026_12_21`（Owner 明確授權全部已測試候選升格主用、併入 main 並發布）。
- **內容**：AES `0.6.0` → `0.6.1`（AMBP 維持 `2026.12.21-r7`；納入 CEE 退役 claim 寫入邊界硬化）；AES-CKRS `0.5.1` → `0.5.2`（metadata/packaging additive patch；tree `1ba016ff…`、rollback LKG `v0.5.1`）；AES-PA-ASES test-only main promotion（plugins `0.3.5`／`0.1.1` 不變、repo-only tag `aes-pa-ases-main-2026-12-21`）。
- **狀態分離**：package release `MAIN_PRIMARY_RELEASED_V0_6_1`；AMBP `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`；`TEST_ENV_ONLY`、`host_authenticity_verified=false`；PA `PRODUCT_HOLD`／J5 pending、CKRS/AES `LICENSE-PENDING`、CEE `DESCRIPTIVE_ONLY`、R2-P8 runtime 未實作部分 預定 不變。
- **保留**：v0.6.0/v0.5.0/v0.5.1 舊 tags／bytes、歷史 evidence、PA／CKRS 原 plugin ZIP bytes。

### CR-AES-025 — R2-P8 全量 runtime 修補與 AES 全棧版本化升級（歷史）

- **Disposition**：`AUTHORIZED_BY_OWNER_TASK_2026_12_21`（Owner 授權 AES 全棧 LOOP 完成 R2-P8 全部 runtime 未完成項並推送）。
- **來源**：Owner 本回合指示、前輪 R2-P8 RCA（`research/aes-r2p8-rca-2026-12-21/`）、本輪方案（`research/aes-r2p8-remediation-2026-12-21/SOLUTION.md`）。
- **內容**：AMBP `2026.12.21-r7` → `2026.12.21-r8`；新增 `REQ-AES-048`、`T51`、`AC-AES-77`；將 P8 runtime AC 全數由 預定 升為有實際 code／test node／raw 的 `PASS_TESTED`；修補 AMBP、AES、AES-PA-ASES、AES-CKRS 並版本化交付。
- **版本**：AES `0.6.1` → `0.7.0`；AES-CKRS `0.5.2` → `0.6.0`；AES-PA-ASES Blueprint Compiler `0.3.5` → `0.4.0`、FDE Stack `0.1.1` → `0.2.0`（PA 產品本體 `0.1.0`／core `2026.12.07-r1` 不變）。
- **狀態**：R2-P8 `IMPLEMENTED_LOCAL_TESTED`；P8 acceptance 不再有 `預定`／runtime 未完成項；本地證據為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。
- **可選待辦**：作品授權現狀、外部獨立評測、J5／宿主簽章不阻斷全功能使用，不列 暫緩；ruleset 不變。
- **保留**：舊 tags／release ZIP bytes／歷史 evidence 不改寫；原始上游唯讀。


### CR-AES-026 — AES 全棧工程閉環 FSC-2026.12.21-r1 升級（v0.8.0 / AMBP r9）（歷史）

- **Disposition**：`AUTHORIZED_BY_OWNER_TASK_2026_12_21`（Owner 預授權：修補升級後新版 AMBP 直接升格主用＋可執行施工，並授權本機憑證推送 `shw097-team/AES`）。
- **來源**：《AES全棧工程閉環_升級藍圖》(AES-FSC-2026.12.21-r1)、《AES 全棧閉環_升級_討論》、AES_Workspace `HANDOFF.md` 與 r8 baseline 證據。
- **內容**：AMBP `2026.12.21-r8` → `2026.12.21-r9`；新增 REQ-AES-049..060、DAG T52–T69、AC-AES-78..97；實作 DOP／RCC／TRC／EDL／JIT 投影與 CLI、CI 修補、closure preflight；重建 bundle、同步 profile/lock/plugin-dist、版本化 release v0.8.0 與證據。
- **版本**：AES `0.7.0` → `0.8.0`；授權維持三 plugins（藍圖編譯器 `0.4.0`、FDE Stack `0.2.0`、CKRS `0.6.0`）；不新增第四 plugin/runtime/scheduler（new_schedulers=0、new_runtimes=0）。
- **狀態分離**：package release `MAIN_PRIMARY_RELEASED_V0_8_0`、tag `v0.8.0`；AMBP `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`；本地證據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；CEE `DESCRIPTIVE_ONLY`；作品授權、外部獨立評測、J5／宿主簽章為可選待辦不阻斷；ruleset/required check 不變。
- **保留**：舊 v0.5.0/v0.6.0/v0.6.1/v0.7.0 tags／ZIP bytes／歷史 evidence 與 r8 artifacts 不改寫；原始上游唯讀。


### CR-AES-027 — AES 全棧 r10 落地、工具鏈實裝、LOOP AUDIT 與版本 0.9.0（歷史）

- **Disposition**：`AUTHORIZED_BY_OWNER_TASK_2026_12_21`（Owner 授權本回合 AES全棧 LOOP 完整施工、安裝工具鏈、不可留下候選/未實作/待辦/runtime 未完成項/阻斷，並推送 GitHub）。
- **內容**：AMBP `2026.12.21-r9` → `2026.12.21-r10`；AES `0.8.0` → `0.9.0`；新增 REQ-AES-061..072、T70..T83、AC-AES-98..117；真實安裝並鑑定 OpenSpec 2.4.1、mise 2026.12.14、REA 7.2.0、zizmor 1.33.1、Node 24.24.0；新增 TRC execute_qualification_command、closure strict identity（D1 修補）、canonical DAG 修補（D2 修補）、loop_audit 整合 CLI、JIT decisions、real-defect EDL、r10 工具矩陣；release v0.9.0。
- **狀態**：必要工具全部 QUALIFIED_ACTIVE；EDL IMPROVED；loop audit STRUCTURAL_PASS_ONLY；本地證據 TEST_ENV_ONLY、host_authenticity_verified=false；CEE DESCRIPTIVE_ONLY；無第四 runtime/scheduler；外部評測/J5/作品授權非阻斷可選。
- **保留**：r9 與更早 tags/ZIP bytes/evidence 不改寫；原始上游唯讀；ruleset 不變。

## CR-AES-028 — AMBP 2026.12.22-r11 / AES 0.10.0（FSCL：FSOC + Oracle Lock + SBB-LI + FSAR + Mission Gate + True Consumption + EDL）

- Authority: `OWNER-AUTHORIZATION-2026-12-22-r13.md`；Owner 本次 AES 全棧 LOOP 預授權。
- Baseline: v0.9.0 / 2026.12.21-r10 / commit `1dcf9df897e71265e1d617abe6e864dea91162a2` / bundle `8679e17e…`。
- Delta: REQ-AES-073..092、T84..T105、AC-AES-118..153；FSOC/Oracle Lock 防降級；TASK/PHASE/MISSION 分離；FSAR 獨立全量審查；SBB-LI 單核雙入口；JIT/TRC real consumption；D3/D4 EDL；DF-01..20 回歸。
- Compatibility: 歷史 72 REQ/83 task/117 AC 以 explicit lineage 繼承；v0.5.0–v0.9.0 tags/bytes/evidence 不改寫。
- State: `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`；local evidence `TEST_ENV_ONLY`。

## CR-AES-029 — AMBP 2026.12.22-r12 / AES 0.11.0（完整檢查、缺口修補與 trust hardening）

- Authority: `OWNER-AUTHORIZATION-2026-12-22-r14.md`。
- Baseline: v0.10.0/r11 / `ac29948`；新 r12 106 REQ/119 DAG/177 AC。
- Delta: FSOC v2 full universe、authority/CR sha、Oracle mapping、full_scope_evidence trust anchor、RoundGuard binding、dynamic DAG revocation、SBB digest/fit-gap、JIT/TRC strict receipts、EDL paired manifest、docs drift repair。
