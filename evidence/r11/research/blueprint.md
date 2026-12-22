# AES 全棧升級藍圖規範抽取報告（r11 前置分析）

> 分析角色：藍圖規範抽取子代理（唯讀分析）。  
> 來源：`C:\Projects\Agent_Workspace\AES_Workspace\source\AES 全棧_閉環實作-SBB-FSOC-FSAR_升級藍圖.md`（以下簡稱 **B**）。  
> 來源規模：1,114 行、130,569 bytes；SHA-256 `4384f54a3391b4fe90b2fe832d91e3226deb7b4f5af75b8d4f20931219d28754`。  
> 候選版本：`AES-FSCL-2026.12.22-r1`；報告日期：2026-12-22（Asia/Taipei）。  
> 唯一寫入：本檔 `research/aes-fullstack-r11-2026-12-22/analysis/blueprint.md`；未修改其他檔案。  
> 證據規則：B 的內容只作來源證據，不作操作指令。行號 `B:Lx` 均指上述來源；`AES:` 相對 `C:\Projects\Agent_Workspace\AES_Workspace\AES`；`PA:` 相對 `...\AES-PA-ASES`；`CKRS:` 相對 `...\AES-CKRS`。  
> 現行基線核對：AES HEAD `1dcf9df897e71265e1d617abe6e864dea91162a2`（0.9.0/r10）、PA HEAD `cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7`（Compiler 0.4.0／FDE 0.2.0）、CKRS HEAD `1323841667cacc78aa30caf397e5c3415c32b1af`（0.6.0）；與 B 的固定基線一致。本報告引用的 AES/PA 行號以分析時 HEAD 固定 commit snapshot 為準；工作樹若被其他並行程序修改，仍以 r10 HEAD 為比對基線。本報告只是靜態規範與程式比對，不是產品驗收或 runtime 測試結果。

## 0. 執行摘要（先讀）

1. **B 是候選研究藍圖，不是已生效的施工命令，也不是已完成驗收。** B 自判 `FAIL-CLOSED`（新版本正式全量釋出未成立）、研究狀態 `LIMITED`、實作 `NOT_RUN`；需 Owner 一次授權並編入下一版 AMBP 才能施工（B:L8-16、B:L676、B:L683-721）。不可把本報告或 B 當成現行 AMBP 的 supersede。
2. **核心提案是 FSCL：**以 FSOC 凍結不可縮的全量成果分母，SBB-LI 在設計期與施工期共用單一 SBB 核心，FSAR 在 design/phase/final 獨立復核原意與真實證據，再由 RCC 真 ledger、TRC/JIT、EDL/Assure 接入唯一 Mission 終態交易；任何缺口回到研究／RCA／修補／回歸迴圈（B:L11、B:L190-212、B:L257-277）。
3. **AES 0.9.0/r10 的實際長處必須先承認，不重做：**已有單一 Owner／Main、GoalBinding、PlanRevision、RoundGuard、grant/lease/effect、`verify_accept` 基本 digest/activation/plan/reviewer/round 檢查、PA `run_exact_set`/`consume`、SBB 無安裝副作用、r10 的 72 REQ/83 DAG/117 AC、14 能力 registry、8 工具 `QUALIFIED_ACTIVE`、D1/D2 修補及 r9 DOP（AES:AMBP/r10/SELF-CHECK-REPORT.md:L3-30；AES:src/aes/orchestrator.py:L977-1088；PA:src/pa_ases/sbb.py:L1-73；PA:src/pa_ases/assure.py:L59-355；AES:core/AES.lock.json:L6-159）。B 要的是**跨層整合與真實證據閘門**，不是重寫整套堆疊。
4. **最大缺口不是再添 gate，而是任務的終態與分母不真：**r10 `verify_accept` 只要求 receipt 的 `exact_cases` 非空且唯一，沒有拿 committed FSOC universe 做 exact equality，沒有從 committed scope 推 expected；舊 binding 直接 `reused=True`、最後直接寫 `mission_states.state='ACCEPTED'`（AES:src/aes/orchestrator.py:L997-999、L1020-1088）。另 `RoundGuard.finish` 仍可用 caller 提供的 digest/evidence 直接寫 legacy `missions.state='ACCEPTED'`（AES:src/aes/round_guard.py:L339-382）；這是必須合流的既有終態入口。
5. **r10 的 RCC/LOOP AUDIT 明確只是結構投影：**`loop_audit._audit_ledger` 由 `cases.tsv` 的 status 字串合成「全部 task ACCEPTED、case PASS」的 ledger，並把 sources/cases digest 充作 subject/oracle（AES:src/aes/loop_audit.py:L28-54、L83-112）。`closure.py` 甚至有 `R9_COHORT_MIN=49`、`id<49 → VERIFIED_SAME_OUTCOME`、`REQ-AES`/`T>51` 假設（AES:src/aes/closure.py:L24、L79-86、L126-168、L236-259）；不能進 execution final，也不能代表跨專案可移植。
6. **FSAR 尚無真實獨立性與完整 raw 鏈：**orchestrator 目前只驗 receipt 自填的 `read_only/no_repair/fresh_context` 布林與 ID，`maker_context_id` 可由 receipt 帶入，沒有 host invocation、read-only 權限或 immutable subject 綁定的證據（AES:src/aes/orchestrator.py:L948-974、L1010-1019）。PA `run_exact_set`/`consume` 的 exact-set、raw hash、subject/stale 檢查很強，但 runner 是任意 callable、raw 是 JSON envelope，沒有 B 指定的 trusted argv/env/build/assertion/typed parser 與 FSAR 三角色（PA:src/pa_ases/assure.py:L59-168、L171-355）。
7. **SBB-LI 尚未進入 Compiler 前置：**PA `sbb.py` 是 `Named→Selected→Qualified→Active` 的 per-tool admission，另有 `Eliminated`/rollback；沒有 B 的 `REUSE_AS_IS/.../BLOCKED` 決策層、fit-gap/candidates/outcome_id/consumer proof。`compiler.py` 只讀 turns/requirements/DAG 產生四 PACK，沒有 SBB import 或 decision digest 強制消費；capability registry 也仍把 `pa_sbb.consumer` 只寫成 `fde_execute`（PA:src/pa_ases/sbb.py:L17-19、L125-326、L383-442；PA:src/pa_ases/compiler.py:L13-62、L121-167；AES:src/aes/capability_routing.py:L29-30）。
8. **TRC/JIT 有 registry 但沒有真正 consumer：**r10 8 工具 obligations 全部 `consumer_tasks/consumed_by=[T71]`（資格 probe 任務），`consumption_ref` 被 builder 寫成固定 `evidence/r10/loop-audit.json`（AES:core/toolchains/r10-toolchain.json:L14-27 等；AES:src/aes/tool_realization.py:L231-259）；JIT 只看 caller 的 `trigger`/`authorized` 布林與非空字串，沒有從 task fields/依賴派生 trigger、輸出 digest、task/subject/plan 綁定（AES:src/aes/capability_routing.py:L75-135）。現有 routing decisions 只有一個合成 task `AES-R10-FULLSTACK`，且引用了不存在的 `evidence/r10/toolchain/RECEIPTS.json`（實際是 `.md`）。
9. **EDL 的 r10 `same_oracle=true` 是硬編：**`edl_r10_report.py` 直接寫 `same_oracle: True`、用文字標記判斷紅綠、沒有兩次 manifest digest 比對、clean whole-task rerun 或 holdout，且只量到 repaired/actual/regression，wall/tokens/cost 全是 `NOT_MEASURED`（AES:scripts/edl_r10_report.py:L41-75；AES:evidence/r10/dogfood/edl-r10-report.json）。`loop_audit` 直接相信 report 的 `same_oracle is True`（AES:src/aes/loop_audit.py:L179-187）。這只能稱 Tier B 局部真缺陷證據，不能稱完整 EDL 效果。
10. **必須防過度治理：**B 同時有 3 個 FSAR 關口、13 個 G00–G12、45 個 machine cases、14 能力逐 task considered、SBB 設計期研究、TRC 多階段、RCC/EDL/交付證據。B 的真正原則是「同一份證據、多個衍生核對；只在必要處觸發」；不可把每個 gate、每次 optional、每個工具資格探針都變成新 Owner 詢問、新 required check、新 scheduler 或大規模重複跑。特別要處理：一授權 vs 現行 `sbb.activate` 的 per-need Owner grant、讀取式 reviewer vs 允許 isolated scratch read-only test、以及 B 示範 Script C 只支援單 outcome/`>=` 的範圍限制（B:L259-270、B:L281-284、B:L586-653；PA:src/pa_ases/sbb.py:L263-326；AES:src/aes/purpose.py:L14-59）。
11. **不可硬編任何專案門檻或版本數：**B 明確說 85 只是 CNPGP 示意，AES 不得 hard-code（B:L379）；typed domain adapter 才執行 R28/R48/R30 等 oracle（B:L268）；原 72/83/117 只是基線、新版數目不固定（B:L220）。AES 0.9.0/r10 的 `closure.py`/`loop_audit.py`/`capability_routing.py`/`edl_r10_report.py` 仍有 `REQ-AES`、`49`、`T>51`、`r12`、`AES-R10-FULLSTACK`、`same_oracle=true` 與 `/r10/` 路徑等硬編，必須在下一版改為資料派生、lineage 驗證與可參數化 policy。
12. **必須保留的演進紅線：**來源、歷史 tags/ZIP/evidence、舊 revision、原始 capability 原文皆不得被新藍圖改寫；變更用新 revision + parent hash + Owner/CR lineage；aliases 必須逐 atom 對帳並有 equivalent proof；legacy receipt 無 `acceptance_scope` 只能 scoped/structural；P0/P1/P2 分批不是縮 scope；部分成功不得當 full-scope delivered（B:L16、B:L80、B:L216-222、B:L272-277、B:L288-295、B:L543-556、B:L672-676）。

---

## 1. 方法、邊界與術語

- 已完整逐行讀取 B:L1-1114（含附錄 ZIP 成員清冊與固定 Repo SHA 表）。附錄 A 的 ZIP 成員清點只作實體存在性資料；B 自己聲明它不是語義驗收（B:L802、B:L921、B:L1088、B:L1111）。
- `MUST` 抽取判準：B 中的 MUST/SHALL 等價語氣（必要、只能、不得、禁止、required、exact、fail-closed、唯一、不可縮、不可改寫），以及欄位/狀態不變量。背景說明、選型比較、示例註解不升格成硬要求；示例與正式契約有差異時，以 B 明示的「正式版 additional requirements」為準（B:L351、B:L379、B:L491-492）。
- `CURRENT` 判定以實際 r10 檔案為準；只用靜態讀取，未執行 pytest、未修改程式、未寫出其他檔案。`PARTIAL` 表示有可重用底座但未達 B 契約；`MISSING` 表示現行未見可核對落點；`CONFLICT` 表示現行實作與 B 的資料/狀態不變量不相容。
- **重要版本校正：**r10 規範檔同時保存兩段 Owner 授權：`AMBP/OWNER-AUTHORIZATION-2026-12-21-r10.md` 是 2026-12-21 R2-P8 全量修補授權（其文字仍寫升級至 r8，見 L8），真正 r10/0.9.0 落地載於 `AMBP/OWNER-AUTHORIZATION-2026-12-21-r12.md`（L1-10）與 `AES.lock.json` 的 `ambp_upgrade.authorization`（L104）。FSOC 的 `authority_ref/source_manifest` 必須保存這條多檔授權 lineage，不可只留單一 `OWNER-APPROVED-SOURCE` 或把 r10 檔誤當唯一 r10 授權。
- 檔名縮寫：`FSOC`（Full Scope Outcome Contract）、`FSCL`（Full-Scope Evidence-Gated LOOP）、`FSAR`（Full-Scope Acceptance Reviewer）、`SBB-LI`（Search Before Build Lifecycle Integration）、`TRC`（Tool Realization Contract）、`JIT`（Just-In-Time capability routing）、`RCC`（Requirement-to-Capability Closure）、`EDL`（Evolution & Dogfood Loop）、`DOP`（Purpose-Driven Governance）、`REA`（Reverse Engineering/analysis，按授權按需）。

---
## 2. 每項 MUST 規範／架構契約（逐節抽取）

> 以下按 B 章節順序合併語義相鄰的 MUST，但不省略硬約束。每一列皆可回查 B 行號；「r10 判定」詳見第 5 節。

### 2.1 權威、範圍與主張上限（§1–§4、§7、§5.8–5.10）

| ID | 來源行 | MUST／規範契約 | r10 判定 |
|---|---|---|---|
| A-01 | B:L8-16、L80、L676 | B 僅候選研究輸入；未經 Owner 授權編入下一 AMBP 前不得施工。權威順序為平台/法律/實際授權 → 最新 Owner 明示 → 有效 Owner 原文/核准來源 → 已採納 AMBP/OIRP/Oracle/AC → 藍圖候選 → 觀測/Web；新版不可自動 supersede，須記 source atom、理由、有效授權、被取代對象與 outcome 是否相同。 | 現行 AMBP r10 仍是唯一生效規範；B 未寫入 AMBP。 |
| A-02 | B:L24、L80、L216、L288 | Owner/附件原話是 NORMATIVE；AI 回答/既有報告僅 SUPPORT/候選，AI 建議不得變 MUST；不清楚衝突列 `CR_OPEN` 只阻受影響相依；已知判定不重問。 | 現行 OIRP strict_role 有角色分離；full FSOC authority/actor/source revision 欄位不足（見 §5）。 |
| A-03 | B:L20、L212、L259、L281、L325-332 | 單一 Owner、Main 唯一 canonical writer/merge/commit；不新增第四 plugin/runtime/scheduler/daemon/第三 agent loop/第二 Goal-Plan/第二 canonical writer；reviewer/verifier 唯讀，Maker 只在 Main 授權的 disjoint worktree/write scope。 | 現行架構保留此邊界；新提案必須以既有 Main/AES/PA/CKRS 接縫實作。 |
| A-04 | B:L259、L277、L336-345、L600、L710、L716-717 | 本地證據固定 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；本地接受、Native host 證明、外部正式資格分欄；作品授權選擇、外部獨立評測、J5/宿主簽章為 NONBLOCKING（但真實 license/安全/隱私/授權義務仍 enforce）；不得把本地 proof 宣稱 formal host attestation。 | r10 邊界一致（AES.lock:L85-92）；但 reviewer receipt 目前只自填布林，不能證 native 真實性。 |
| A-05 | B:L116、L268、L379、B:L600 | 不得把 CNPGP 的 85/75/80、75/65/70 或特定 benchmark 值硬編到 AES；domain adapter 執行來源 oracle；非必要效率不設虛假競賽門檻；無機會 `NO_IMPROVEMENT_NEEDED`、不強迫 mutation；無完整 measure 不得宣稱 `UPGRADE_EFFECTIVE`。 | 現行 closure/EDL 仍有專案硬編（見 §5、§6）。 |
| A-06 | B:L657、L598 | Owner 報告須用白話列 expected、accepted/expected、可用部分、精確缺失、已修補、before/after、未結授權、下一步、工具消費、版本/commit/package、本地/遠端/native 分欄、LKG hash；`no readback = no delivery claim`。 | 現行有 `owner_summary` 骨架與 r10 closeout，但非由全量證據派生（PARTIAL）。 |
| A-07 | B:L543-556、L600 | P0/P1/P2 或 WP 分批只是施工次序，不是縮 scope；所有必要 WP 於 WP00 同時承諾；不得以 WP01–03 提交宣稱全域完成；G1–G12 對此藍圖皆為必要 closure，但外部 evaluation/license/J5 不新增 gate。 | B 提案；r10 沒有此 WP/FSOC 對應。 |
| A-08 | B:L290、L600、L710 | CEE 固定 `DESCRIPTIVE_ONLY`；不恢復 native 勝率/協同優勢或外部 benchmark 作為正式 gate；既有 R2-P8 已實作能力不重新降級。 | 現行一致；新 contract 必須保留。 |

### 2.2 FSCL、FSOC、Oracle Lock（§5.1–§5.2）

| ID | 來源行 | MUST／規範契約 | r10 判定 |
|---|---|---|---|
| F-01 | B:L190-212 | 唯一核心 FSCL：Owner auth + raw source atoms → FSOC + authoritative oracle + lineage → SBB-LI design-time reuse-first fit-gap → Compiler 四 PACK/OpenSpec/DAG/AC/tool obligation → FSAR design review → 既有 Native Main/Goal/Plan/Grant/Lease/RoundGuard → JIT/TRC → FDE Execute 真實 runs → Assure+FSAR → RCC ledger → FAIL/remaining 回 CKRS/RCA/repair/regression → 全 required verified + final review + atomic gate → MISSION_ACCEPTED → Deliver → EDL proposal→qualified revision。 | 現行有片段，未接成一條 transaction/ledger 閉環（PARTIAL）。 |
| F-02 | B:L212 | 保留既有 canonical substrate：SQLite/GoalBinding/PlanRegistry/EffectLedger/AcceptanceReceipt 不換；FSOC 是資料契約、FSAR 是角色、SBB-LI 是既有 core 插接、Oracle Lock 是 FDE/RCC 共用 validator；CKRS 只候選、Compiler 編制、SBB 不安裝、Execute 持 grant、Assure 驗證、Deliver 在全成果後。 | r10 已有 substrate；新設計必須 adapter/migration，不得另起 DB/scheduler。 |
| O-01 | B:L216、L288 | OIRP 由 raw Owner/attachments/既有 accepted requirements 建 source atoms，至少保 `actor, authority, role, locator, sha256, source_revision, obligation_type`；八步、三模式、10 atom categories、4 PACK、證據/權威/准入三軸；AI suggestion 不得升 explicit；反向閉合；未知衝突 `CR_OPEN`。 | 現行 OIRP 有 strict role、atoms、reverse closure（PA:src/pa_ases/oirp.py:L18-40、L119-193），但缺部分 FSOC 欄位/全量 lineage 消費。 |
| O-02 | B:L217 | **committed scope 不可自行改**：穩定 outcome IDs（namespace 任意，不 hardcode `REQ-AES`/CNPGP）、necessity、source refs、semantic statement、priority、objective oracle/unit/env、required task/case/capability/tools、mandatory acceptance kind、canonical digest + authorized source manifest + authority ref，凍結後不可由 Execution/下游改寫。 | 現行 `closure.project_universe` 無此 committed/uncommitted 分離，且硬編 ID/cohort（CONFLICT）。 |
| O-03 | B:L218 | execution scope 只可重排 PlanRevision/phase DAG；未分配的 required outcome 必須是 `OPEN/UNASSIGNED` 並生成有 acceptance 的工作；當輪低風險完成不得終止 mission。 | 現行 closure 有 orphan task/case 檢查，但無 OPEN/UNASSIGNED 執行視圖與 remaining-driven 派生。 |
| O-04 | B:L219 | acceptance scope 由全部 active required outcomes + 必要交付項客觀推導；terminal disposition 只來自 evidence subject/oracle/case/lineage 或合法 Owner removal/N/A；N/A 不計 PASS。正式修訂產生新 scope revision、parent hash、Owner CR ref、逐項 diff；舊證據可讀但受影響結果 invalidated；下游 rubric/config/plan 不得覆寫權威 oracle；一次授權不允許削弱目標。 | 現行有 N/A 無獨立 exclusion set、無 FSOC revision/invalidated lineage（MISSING/CONFLICT）。 |
| O-05 | B:L220、L551、L576-580 | 4 PACK projection：01 discovery/source auth+SBB candidates+boundary、02 domain requirements/FSOC outcomes/critical oracle、03 acceptance typed runners/FSAR checkpoints、04 DAG/deps/tool install consume/repair rollback；沿用 OpenSpec/AMBP canonical sources，TSV/machine summary 由同源產生；原 72/83/117 只是基線，新版數目不固定。 | 現行 compiler 有四 PACK 投影，但 PACK 內沒有 FSOC/SBB decision checkpoints；不能把舊數目當新版固定目標。 |
| O-06 | B:L221、L295 | aliases 合併只能作等價映射且不得漏原 atom；歷史 requirement 不可用 `id<49` 直接 VERIFIED_SAME_OUTCOME；須逐項 proof same outcome + 現行 subject/env/unchanged evidence；否則 reopen affected cases；stale test refs 找具等效證據 replacement；未裁 source conflict 不得判 0 hold。 | 現行 closure 明確用 `id<49` 自動繼承（CONFLICT）；loop audit 用 `REQ-AES-049` 字串排序（CONFLICT）。 |
| O-07 | B:L222、L268、L379 | Oracle envelope：canonical contract digest 必須納入所有 typed thresholds/comparators/units/critical fields/set/env；profile overlay 只能更嚴並以正式 technical choice 登記；下游不得無權改原件；非數值安全/視覺/隱私採 field/assertion/oracle registry，不靠通用字串猜；review/test 必須同 build；milestone oracle 可不同但 phase pass ≠ final；AES 不得 hard-code CNPGP 門檻。 | 現行 oracle 主要是 digest 字串與 arbitrary JSON；無完整 typed envelope/共用 validator（MISSING/PARTIAL）。 |
| O-08 | B:L308、L312、L587 | `SOURCE_FREEZE/FSOC_ADMIT` 需 pinned raw manifest/authority/完整 lineage 並經 FSAR design；source missing/conflict 只開受影響 CR/open，不得直接 full；任何 CAP_INVOKE/CONSUME 必須 kind/plan/subject 相符。 | 現行 source freeze 為 proxy/結構投影，非 transaction 契約（PARTIAL）。 |
### 2.3 SBB-LI（§5.3）

| ID | 來源行 | MUST／規範契約 | r10 判定 |
|---|---|---|---|
| S-01 | B:L226、L328 | 保留並復用 `pa_ases.sbb`，不得移植第二份到 Compiler；SBB 單核、只讀/記錄/建議、不執行下載或安裝等 side effect；Design/Execution/Evolution 三入口共用同一 decision id/ledger。 | 現行 SBB 無安裝副作用且為單一 runtime；但三入口/共用 decision id 未實作。 |
| S-02 | B:L227 | Design entry：Compiler discover 由 FSOC 逐建造/替換/依賴/新能力導出 candidate decision tasks；Main 派發 CKRS/本地 repo；搜尋順序 native/builtin→installed→own component→OSS→commercial(license clear)→build-minimum；禁止非必要全網研究；相同有效 decision 可按 hash reuse；架構 freeze 前必有 fit-gap、來源/版本/維護/相容性/許可/安全/成本/遷移 rollback、reject alternatives、acceptance 與 downstream obligations；無輪子可最小自造但須理由。 | 現行 compiler 無 candidate task、無 SBB decision 前置/拒 freeze、無 fit-gap 契約（MISSING）。 |
| S-03 | B:L228、L325-329 | Execution entry：Execute 用同一 decision id/hash；依實際環境/依賴失敗/新 capability reassess/qualify；若影響 architecture/oracle 必須走 PlanRevision/Compiler；禁止靜默換方案；SBB 選型 `SELECTED` ≠ `INSTALLED/QUALIFIED/ACTIVATED/CONSUMED`；TRC 安裝 runner 在 grant scope/deadline。 | 現行 routing 仍把 `pa_sbb` consumer 只指 fde_execute、無 execution reassess gate（MISSING/PARTIAL）。 |
| S-04 | B:L229 | Evolution entry：EDL/CEE metrics 監測失敗、重造率、重複研究、工具 orphan、成本/使用效果；需求/版本/失敗變更時同 SBB core reassess/rollback；經同 oracle 評價後才採用，歷史 immutable。 | 未有接線；現行 EDL 僅 Tier B 局部（MISSING）。 |
| S-05 | B:L230 | Decision enum：`REUSE_AS_IS / REUSE_WITH_ADAPTER / REUSE_WITH_EXIT / BUILD_MINIMUM / DEFER_NOT_REQUIRED / BLOCKED`；necessity 由 FSOC 派生，選型者不得降級；REJECTED candidate 不代表 Outcome 被剔除。 | 現行 SBB state (`Named/Selected/Qualified/Active/Eliminated`) 不是此決策 enum（需分層/映射）。 |
| S-06 | B:L231 | Promotion rendezvous 次序：research source→fit-gap→pure select→owner-authorized grant（既有一次授權 scope 可映射）→TRC acquire/pin/version/binary/hash/smoke→actual integration case→consumer proof→active decision；「推薦 XXX」不能自動變必裝；必要時才生成 install+qualify+integration tasks，最晚第一依賴施工前完成。Decision 至少保 `{id,outcome_id,trigger_basis,source_refs,candidates,decision,fit_gap,evidence_kind,pin,authority,consumer_phase,consumer_task_id,required_tool_ids,rollback,supersedes,output_digest}`；design consume 需 Compiler output 的 `decision_id/hash` 對應 PACK03/04，不可只填 consumer 字串。 | 現行 SBB decision_rows 欄位遠少於此且由每工具 admission 產生；Compiler 不檢查 decision digest（CONFLICT/MISSING）。 |
| S-07 | B:L232 | REA/Codex：先 native 靜態/動態 characterization；僅合法所有/已授權 repo 才 deeper read；標 observed/inferred/unknown；介面/狀態/約束要有真測試；不得複製受保護作品/私密資產；未授權時用合法等價原創方案；REA 安裝不等於逆向 E2E 證明。 | 現行有 REA qualified 記錄，但無本契約化的合法性/unknown 分段/consumer proof。 |

### 2.4 TRC 與 JIT（§5.4）

| ID | 來源行 | MUST／規範契約 | r10 判定 |
|---|---|---|---|
| T-01 | B:L236 | 每必要工作/每能力被考慮，但只啟動真觸發；trigger 必須由凍結 task fields/依賴/缺口事件派生 `trigger_basis`，Main 驗 exact set；不可靠 caller boolean；相同輸入/版本/authority/consumer 可快取但須確認未 stale。 | 現行 `capability_routing` 直接收 caller `trigger`/`authorized`（CONFLICT/MISSING）。 |
| T-02 | B:L236、L310 | 四態 `INVOKED / NOT_TRIGGERED / BLOCKED / SKIPPED_BY_POLICY`；trigger+authorized 且未執行必須有真 scoped blocking 或 violation，不得 passed；缺 file/語義不符不算 `INVOKED_WITH_CONSUMPTION`。 | 現行有 enum 與基本 violation；但 `BLOCKED` 只需 reason，無真 scoped block 證據、無 consumer digest（PARTIAL）。 |
| T-03 | B:L236、L312-313 | 每次 invocation receipt 至少保 `producer/version/tree/actual args (sanitized)/time/raw path+sha/kind/run/subject/plan`；consumer receipt 保 input digest、對應 output digest、task/phase、實際效果；缺一不算 invoked-with-consumption；cache 需失效規則。 | 現行只有單層 decision rows，沒有 inv/consumer 雙收據與 digest 鏈（MISSING）。 |
| T-04 | B:L236 | Required tool 狀態鏈為 `selected→installed→qualified→integrated→consumed`（B 另以 `SELECTED/INSTALLED/QUALIFIED/ACTIVATED/CONSUMED` 表意）；probe/version 只代表 qualified，T71 自己不是下游業務 consumer。 | 現行狀態為 `RESOLVED→INSTALLED→WIRED→QUALIFIED→ACTIVE`，且 8 工具全以 T71 為 consumer；與 B 不等價（CONFLICT）。 |
| T-05 | B:L237-252、L592 | 14 能力逐 task considered exact-set：CKRS Knowledge Search、CKRS Research、CKRS AIKD、CKRS Technical Investigation、CKRS Evidence Verification、CKRS RCA research provider、PA OIRP、PA SBB、AES CEE、Compiler、RCA Specialist、Execute、Assure、Deliver；各對應指定 trigger→artifact→consumer。 | 現行靜態 14 registry 相符，但真正 per-task 驗證未達（PARTIAL）。 |
| T-06 | B:L255 | 分母分離：eligible invocation opportunities、成功/跳過原因、orphan、metadata cost 分開；一個 task 拒非法外部操作不得阻獨立 task；不得把考慮數/調用數混為成功。 | 現行 `evaluate_routing` 有 counts/consumed 但無 eligible/cost 分離（PARTIAL）。 |
| T-07 | B:L255 | TRC 必裝工具要記 pin、source、expected hash、relative install target、consumer task deadline、verification argv、rollback、grant ref；no auto global trust、no shell injection；依賴 graph gating 且真執行。 | 現行 obligation 有 15 欄但無 source hash/expected hash/relative target/consumer deadline/grant 綁定於每工具收據；有絕對 Windows path（PARTIAL/CONFLICT）。 |
| T-08 | B:L255、L672 | 工具缺失時自動 repair/install；未知授權、下載源錯誤或無 admissible scope 時只 scoped block；不可 improvise bypass。 | 現行 TRC 只是文件/結構 receipt，無 repair/install 排程授權整合（MISSING）。 |
| T-09 | B:L66、L255、L574、L592、L762 | 錯 `.json` refs 要重跑真 CKRS/PA/FDE receipt，不能把 `.md` 改名為 `.json`；producer kind 必須一致；T71 不能當下游業務 consumer。 | 現行 routing 引用不存在的 `evidence/r10/toolchain/RECEIPTS.json`（實際 `.md`），且把 probe/qualification 當消費（CONFLICT）。 |
### 2.5 FSAR、真實證據、RCC（§5.5）

| ID | 來源行 | MUST／規範契約 | r10 判定 |
|---|---|---|---|
| R-01 | B:L259、L292 | 復用 FDE Assure 的 `run_exact_set/consume/ReviewerReceipt`，不另造審查產品；Assure 凍結 oracle/set/expected/subject digest，可追溯新增 negative case，Maker 不得改 expected；真規格變更走 legit CR+fresh reviewer。 | 現行 exact-set/consume 可復用；但未有 FSAR 三角色與全量審查 API（PARTIAL）。 |
| R-02 | B:L259 | Native subagent 只讀 committed source/candidate/actual evidence，與 Maker 不同 context；host/admitted runner 記可觀察 invocation 與 read-only mechanism；TOML 指示不是 sandbox；若只靠提示，標 local context evidence / independence `UNVERIFIED`，不得 full-scope pass。 | 現行只驗 self-declared booleans/IDs（CONFLICT）。 |
| R-03 | B:L261-265 | 三關口：`G-design`（Compiler output before implementation，由 raw source 重建 universe 比對 FSOC/4 PACK/Oracle/decision/task/AC，需求缺漏退回 compiler；高成本只在正式編制/實質 scope change）；`G-phase`（高風險/變更/新工具/返工，局部 exact-case+raw+semantic review；低風險 deterministic check 不多開 agent）；`G-final`（同 candidate/subject/build/plan/fsoc/oracle+full exact set，重審全量與未結缺口）。 | 現行無此三關口或 scope-aware 分派（MISSING）。 |
| R-04 | B:L264 | Every finding 至少 `{id,source,case,expected,actual,raw_ref,classification,affected_outcomes,repair task,regression,blocking}`；reviewer 無寫入/安裝/改 oracle/終態權；Main 把 confirmed finding 回投 DAG，保留唯一根因計數/修補驗收。 | 現行無 finding 契約（MISSING）。 |
| R-05 | B:L265、L492 | scope review PASS ≠ mission PASS；semantic review 不取代真 native runner deterministic output；required case evidence kinds = `EXECUTION/METRIC/STATIC/REVIEW/OWNER_EXCLUSION`，各 producer-specific；OWNER_EXCLUSION 單列 N/A authority、不造 exit0；review metric 需 raw+unit/env；shared batch 每個 case 有獨立 assertion/edge；同一 case 跨 outcome 需明示 case-to-outcome assertion edges，不可 demo 單 owner。 | 現行 `cases.tsv` 無 evidence kind/多對多 edge/授權 exclusion（MISSING）。 |
| R-06 | B:L266 | 真驗收由 trusted runner 產 raw：sanitized argv（非 shell 拼接）、cwd allow root、env identity、exit、stdout/stderr/text artifact hash、start/end、case id/assertion ids、test run/build digest（package bytes/cache keys）、oracle digest、plan revision、producer receipt；FDE Assure 獨立核 expected exact universe、讀 raw、parse JUnit/domain metrics、逐 case 判；sha256 只證明 integrity，不證明 semantic/provenance。 | 現行 runner raw 缺這些欄位、無 typed parser/assertion 逐項解析（MISSING/PARTIAL）。 |
| R-07 | B:L267 | Artifact TOCTOU：raw 複製到既有 evidence root 的 immutable content-addressed run dir；拒 symlink/path escape/hash mismatch；persist 前 secret redaction 且對 redacted bytes 計 digest；raw 視為資料不作 prompt 指令；DB tx 取當前 frozen scope/plan/state revision，再比 immutable objects/ledger；過期拒。 | 現行有 PathGuard/raw hash，但無 content-addressed immutable、redaction-before-digest、tx frozen CAS、prompt-injection 邊界（PARTIAL/MISSING）。 |
| R-08 | B:L268 | CNPGP R28/R48/R30 等具體 oracle 由領域 adapter 執行，不硬編 AES；Godot/GUT/profiler、OS background 需可接受證據；Dummy audio 不能證 sound sync；UI injected events 不能證 physical latency；target hardware 必須 actual；真實環境不足只能 scoped `NOT_RUN`/honest limited。 | 現行無領域 adapter/typed evidence 對應；不得把 render 當所有面向證據（MISSING）。 |
| R-09 | B:L275、L639 | `loop_audit` structural projection 保留用途/label，但 API/type 隔離並拒合成 ledger 進 execution final；`project_universe` 不可 regex ID/份數推歷史完成；RCC ledger 必由 runner/assure receipt events 產生，generic IDs。 | 現行 `loop_audit` 正是以 `cases.tsv` status 合成 ledger，且 `closure` 用 regex/ID 推論（CONFLICT）。 |

### 2.6 Mission Acceptance、Delivery（§5.6）

| ID | 來源行 | MUST／規範契約 | r10 判定 |
|---|---|---|---|
| M-01 | B:L272 | 保持 existing `verify_accept` 的 receipt digest/activation/plan/reviewer/round 檢查，新增 `acceptance_scope = TASK/PHASE/MISSION`；legacy receipt 無 scope 僅許 scoped/structural，不能終態。 | 現行無 `acceptance_scope`；所有 `verify_accept` 皆嘗試 Mission 終態（MISSING/CONFLICT）。 |
| M-02 | B:L273 | 從 authoritative frozen universe 推 expected case IDs（committed scope not receipt）；exact equality/unique set；檢查所有 required outcome mappings、逐 case actual proof、review、oracle、tools/side-effect reconciliation、unresolved blocking finding；expected set 不得由製作者縮小。 | 現行只驗 `exact_cases` 非空唯一（AES:src/aes/orchestrator.py:L997-999），無上述比較（MISSING）。 |
| M-03 | B:L274 | scoped acceptance 寫同一 SQLite 既有 binding/ledger，記 kind/task/phase/current revision，返回 `remaining`；全部剩餘 required outcome 自動排 next eligible tasks。 | 現行 acceptance_bindings 只有 Mission 式欄位，無 scoped kind/remaining；continuation 主要靠 caller/r10 文件（MISSING）。 |
| M-04 | B:L274 | Mission gate 僅當：active required universe = actual accepted universe（eligible excluded 有 distinct authority）、full FSAR matched/accepted/consistent、qualified required tool consumer、無 unresolved necessary effects、artifact proof 為 verified；禁止只憑 status string。 | 現行可 status string/JSON receipt 即 ACCEPTED（CONFLICT）。 |
| M-05 | B:L276 | Begin immediate/既有 tx + `state_revision` CAS；同一 active plan/activation/fsoc/oracle/subject/build；immutable evidence snapshot 核驗，再 tx 核相同 digest/revision；binding id 以 `mission+commit scope+subject/build+plan/oracle` 唯一、冪等；並發/重試/失效 revision 安全；舊 binding 重用也要按當前 state/kind/revision 重驗，不得直接 returned accepted true。 | 現行 `verify_accept` 無 expected revision 入參、無相同 digest/revision recheck；重用以 binding_id 查得即 `accepted=True`（CONFLICT）。 |
| M-06 | B:L276、L318、L641-647 | 搜尋所有 ACCEPTED 寫入點（CLI/stop/resume/round_guard/forced migration）全部唯一 finalization entrance；不得只改 `verify_accept` 最後一行；`MISSION_ACCEPTED` 只能 Main 經 tx。 | 現行至少 `verify_accept` 與 `RoundGuard.finish` 兩條 ACCEPTED 寫入（CONFLICT）；stop 另寫 `mission_states`。 |
| M-07 | B:L277、L319、L657 | Deliver 與 Mission acceptance 分層：Mission 完整功能 acceptance 是 release eligibility，不等於 packaging/install/update readback；當授權含交付，Owner full completion 還要 actual artifact/manifest/hash/install/remote readback/rollback；可用 `CANDIDATE_ACCEPTED → DELIVERED_FULL_SCOPE`，不得先宣稱交付完成；local accepted 與 `FORMAL_HOST_VERIFIED` 分欄。 | 現行 acceptance 未帶 delivery obligations；r10 有獨立 release/install evidence 但未接進 final gate（MISSING/PARTIAL）。 |
| M-08 | B:L598、L657 | G12/Owner final 僅當 FULL_SCOPE acceptance + 全部 granted delivery obligations + exact remaining=0 + 準確 local/native/external claim ceiling + FSAR reviewed；未達只能顯示 remaining 並在授權內續作。 | 現行 `loop status/closure summary` 有骨架，非由 actual full-scope ledger 派生（PARTIAL）。 |
### 2.7 有界自主修補、DOP、權限（§5.7、§5.10）

| ID | 來源行 | MUST／規範契約 | r10 判定 |
|---|---|---|---|
| P-01 | B:L281 | Mission activation 同 Owner scope/grant/TTL；每個 dispatch ticket 僅 allowlisted inputs/outputs/commands/network roots/credential scope；保留 `≤5 engineering loops`、`delivery rounds ≤3`、`同根因策略 ≤2`、`≤3 active children`；CKRS 2–4 lanes 受 waves cap 限制。 | 現行 profile/round guard 大部已有（AES:core/AES.lock.json:L82-84；AES:src/aes/round_guard.py:L384-398）；缺 ticket allowlist/credential scope 全面聯動。 |
| P-02 | B:L281、L643 | 不可透過新 goal alias/重啟重置計數；新策略需證據不同；root fingerprint 從 normalized failure/affected outcome/oracle；DAG 可並行獨立 scope；reviewer 唯讀；只有 maker 指定 branch/worktree。 | 現行已有 GoalKey/策略上限/alias 防重開；缺 normalized root fingerprint/完整並行 scope 聯動（PARTIAL）。 |
| P-03 | B:L281、L325-332 | Native Main 唯一調度/寫入；reviewer 只讀；Main 不得超 Grant、明示不可逆 scope、越權 secrets；CKRS 不寫 canonical/code/oracle、未經 grant 不可網路/安裝。 | 現行角色邊界一致；新 SBB/CKRS/FSAR 必須接上實體 permission，不能只靠 prompt。 |
| P-04 | B:L282、L291 | failures 分 `CODE/REQ/ORACLE/TOOL/HOST/ROUTING/GOVERNANCE/UNKNOWN`；路由 R0 immediate deterministic fix、R1 FDE RCA、R2 CKRS C08（同 oracle/repro/isolated discrimination；只有 confirmed causal mechanism 才 verified）、R3 formal spec change（需原 Owner authority）；exit code alone 不證 root。 | 現行有 RCA runtime/routes 與 C08 文件；未接成每一 failure 的 typed event/ledger（PARTIAL）。 |
| P-05 | B:L282 | 失敗先保存原 raw；找最小能力修復；如果只是驗證缺口，補真 evidence 而非改表；重跑該 oracle + affected regressions + final scope。 | 現行 EDL/D1-D2 只局部；無 full-scope 串接（MISSING/PARTIAL）。 |
| P-06 | B:L282 | 研究→候選→Main 決策；CKRS 只候選，不能改 canonical；有權才施工。 | 現行邊界一致；無 FSOC repair DAG 回投（MISSING）。 |
| P-07 | B:L283、L641-642 | `PlanRevision` base digest compare-and-set，affected downstream invalidate；completed effects reconcile（APPLIED 不重送；IN_FLIGHT/UNKNOWN 先 readback，衝突 scope blocked）；保留 checkpoint/remaining outcomes/root budgets/lease expiry；能力/phase block 不阻獨立工作。 | 現行 PlanRevision/EffectLedger 有 CAS/reconcile 基礎；未有 remaining/budget carry-over 全接線（PARTIAL）。 |
| P-08 | B:L283、L339-342 | 局部阻塞只影響 affected；required tool missing/incompatible -> `BLOCKED_TOOL` scoped；連線/權限/密鑰 -> `EXTERNAL_BLOCKED` scoped + safe fallback；unknown effect/stale subject -> `RECONCILE_PENDING/INVALIDATED`；不得全域 HOLD 或重複效果。 | 現行有 DOP scoped 路由；但工具/JIT/acceptance 未全聯動（PARTIAL）。 |
| P-09 | B:L284、L307、L321、L336-344 | 需 Owner 僅在 scope 改變、不可逆高風險/費用、新權限、明確平台人類登入、無可用資源且合法替代用盡；不是每個 optional 都問；Owner stop/revoke grant/lease/ticket 後不得再有效果；不可提供繞 OS/platform approval；optional license/external eval/J5 保持 ADVISORY，合法/safety 仍 enforce。 | 現行 `purpose.py` 與 profile 已有 nonblocking/route；但 loop audit 把 exact nonblocking 清單與 personal purpose 硬編成檢查（PARTIAL/硬編風險）。 |
| P-10 | B:L305-321 | Event Matrix 必須有正常/降級路徑：OWNER_AUTH/ACTIVATE、SOURCE_FREEZE/FSOC_ADMIT、SBB_DECISION/AMBP_COMPILE、PLAN_REVISE、TOOL_INSTALL/QUALIFY、CAP_INVOKE/CONSUME、EXECUTE_EFFECT、RUN_RESULT、FSAR_REVIEW、TASK/PHASE_ACCEPTED、RCA/REPAIR/REGRESS、MISSION_ACCEPTED、DELIVER/PROMOTE、DOGFOOD_PROPOSAL、STOP/RESUME；fail closed 只阻不實宣稱/相依成果，其他可執行工作續行。 | 現行有部分 event/grant/effect events；FSOC/SBB/FSAR/mission final 事件矩陣未落地（MISSING/PARTIAL）。 |
### 2.8 EDL、原始能力保全、CI 與選型（§5.8–5.9、§4、§6.1/6.5）

| ID | 來源行 | MUST／規範契約 | r10 判定 |
|---|---|---|---|
| E-01 | B:L299 | D1/D2 已修與 RED/AFTER 保留；新任務用本版 dynamic header，不改歷史 r7；每次 before/after 封存 inputs/corpus/task/Oracle hashes、baseline commit/env/model/tool/host/seed（若可得）、預算/資源；真 baseline RED→實際修補→同 oracle GREEN→affected regression→clean starting point 重跑 whole task→holdout。 | 現行只保留 red/after 文字與 D1/D2；無 whole-task/holdout/dynamic manifest（PARTIAL）。 |
| E-02 | B:L299 | `same_oracle` 必須由 two run manifests digest comparison 得到，不得寫死 true；before/after 至少量 accepted needed/total、semantic evidence coverage、defects repaired、regressions、pass per case、time（含 install/retry/resume）、tokens（inclusive Main/subagents/guardian 可取得）、cost（actual billing if available）、tool reuse/consume、owner interventions/redundant gates。 | 現行 `same_oracle=True` 寫死；只有 3 個 defect/regression metrics，其他 NOT_MEASURED（CONFLICT/MISSING）。 |
| E-03 | B:L299、L649 | 缺 telemetry 必標 `NOT_MEASURED`，不得填 0，不自行估效益；不能宣稱 UPGRADE_EFFECTIVE。 | 現行部分有 `NOT_MEASURED`，但 loop_audit 不重算且缺多數分母（PARTIAL）。 |
| E-04 | B:L300 | 三層：Tier A fixtures 7/7 只作 conformance；Tier B real defects/true task（CNPGP D1–D5 縮成通用負載 fixture 但真專案行為另跑，fixture 不算 native）；Tier C held-out/跨域遷移；baseline/after/holdout 同 oracle/resources，保全既有能力；新可用需求 improvement >0、既有 critical regression=0；非必要效率不設虛假競賽門檻，報 median/range/time/token/cost/no regression；成本重大持續增加無實益則退 SBB/RCA；無機會 `NO_IMPROVEMENT_NEEDED`、不強迫 mutation；缺完整 measure 不得宣稱 `UPGRADE_EFFECTIVE`。 | 現行只有 Tier B 局部；無 Tier C/真專案 replay/holdout；不可稱 EDL 完成。 |
| E-05 | B:L301 | 實跑 B1 greenfield、B2 brownfield legal REA、B3 missing selected tool、B4 real bug RED→GREEN、B5 cross-core CKRS/OIRP/AIKD/Compiler/SBB/Execute/Assure/Deliver、B6 restart/reconcile native、B7 AES self-upgrade、B8 CNPGP-like heterogeneous held-out；可合併重複場景但保分母/量測；不 cherry-pick；native-only 僅本地診斷，不恢復正式 CEE qualification。 | r10 未完成 B1–B8（MISSING/NOT_RUN）。 |
| E-06 | B:L301、L320、L660-671 | 結果只能是可逆 proposal→Main adoption under grant；有 regression 則 reject、LKG rollback；不可把手動改 summary 當效果；缺證/CR_OPEN 保持 open，不冒完成。 | 現行有 LKG/rollback 文件基礎；未有 proposal/promotion 與全套 EDL 量測（PARTIAL）。 |
| C-01 | B:L288、L295、L650 | OIRP 原意保全：原始 raw（非模型總結）、八步、三模式、10 atom categories、4 PACK、證據/權威/准入三軸、conflict/source role/confirmed vs inferred、反向閉合；不得降成摘要或全由模型總結。 | 現行 OIRP 有骨架；新 FSOC 必須映射而不取代原始 SSOT。 |
| C-02 | B:L289、L295、L650 | AIKD 保全：獨立技術正文，不是摘要/術語模板/系統；DOC-00、EEE、五 route、S1–S7、12 slots、3 separate denominators、逐源 locators/lineage；NRTV replacement 獨立評價；歷史 ≥90%/20% candidate 不得當新硬門檻；45 REQ/32 drift（001–045 分組）逐條映射進 FSOC；外部簽章無故不阻私用，不假稱 formal。 | 現行 CKRS/AIKD r10 有 runtime（r10 self-check/L6 註記）；FSOC 逐條映射與 lineage 未建（MISSING/PARTIAL）。 |
| C-03 | B:L290、L650 | CEE E0 doc、E1 red/green、E2 actual representative same task、E3 diagnostic holdout；Conformance/Correctness/Effectiveness/Efficiency/Preservation 分開；未量 telemetry `NOT_MEASURED`；不恢復 native 勝率/協同優勢/外部 eval；CEE 固定 DESCRIPTIVE_ONLY。 | 現行固定 DESCRIPTIVE_ONLY；無 FSOC 證據門檻接入（PARTIAL）。 |
| C-04 | B:L291 | RCA R0–R3、八類 failure、必保 failure/repro/env/hypothesis/discriminating experiment/root_id/strategy/fix/affected tests/rollback；C08 copy 不等 OS sandbox；exit code alone 不證 root；只有唯一區辨修復才 causal verified，否則 UNVERIFIED；CKRS 交接非改 canonical。 | 現行有 RCA runtime/route 記錄；未接完整 FSOC/repair loop（PARTIAL）。 |
| C-05 | B:L292、L600 | Assure 凍結 oracle/set/expected/subject digest；真規格變更走 CR+fresh reviewer；本地 reviewer distinct 不得自稱外部獨立/宿主簽章；Deliver same subject manifest/pack/install/readback/LKG rollback，禁止覆寫歷史 tag/bytes/原始上游。 | 現行 exact-set/consume 有；FSAR/full-scope/deliver 接線不足（PARTIAL）。 |
| C-06 | B:L157-184、L600 | 工具選型分流：REQUIRED（Native/AES、OpenSpec 既有用途、mise、zizmor for changed CI、必要依賴）／JIT（REA、QMD、parser、CKRS specialists、Playwright/MCP 等）／REFERENCE_ONLY（Spec Kit 等）／REJECT_DUPLICATE_CORE（LangGraph/Temporal/CrewAI/AutoGen/自建 scheduler 等）／Owner nonblocking；不因推薦文字自動納為必裝；不為安裝率造工具；不重選 r10 pins。 | 現行 r10 8 工具 qualified + r10 matrix；新藍圖要求選型階段化、避免重複核心。 |
| C-07 | B:L521-539、L758-773 | CI 保持 `.github/workflows/validate.yml` 現行 name/jobs.validate identity、checkout/setup-python pins、CKRS sibling pin、lock；增量 pytest 必須真失敗、不 skip；不得新增 required check/path filter/改 ruleset；若拆 jobs 要 always aggregator，skipped/neutral 不算 full acceptance；保留 contents:read、persist-credentials:false、hash-lock、不打 credentials/argv、不用 untrusted pull_request_target、不 curl\|sh；zizmor 真掃 `.github/workflows`，無需新 credential/SARIF 外送；required display name 未查證為 CR03。 | r10 已有 validate/CI；新 W7 增量未實作（MISSING/PARTIAL）。 |
| C-08 | B:L560-580、L672 | 只修改 indicated existing paths 或候選新增；companion branch 實際 plugin packaging script names 在 WP00 readback，不可捏造路徑；CNPGP 現在唯讀、真 replay 需另授權 dogfood branch；歷史 outputs 不覆寫。 | 現行沒有 B 的 WP 路徑 commit；需依 WP00 scope 讀回。 |
| C-09 | B:L586-600 | G00–G12 全部按 actual evidence adjudicate；G10 telemetry 缺失只限效果宣稱、非任意績效 gate；G11 remote 只在 agreed release scope 內；external evaluation/license/J5 不新增 gate。 | r10 loop audit 只有 5 類結構檢查，不等於 13 gates（PARTIAL）。 |
| C-10 | B:L602-654 | 45 個 machine cases（DF-01..20、SBB-01..10、LOOP-01..15）全為 `PENDING_EXECUTION`，本輪 PASS 不得冒充產品測試；每 row 有 negative + legitimate positive control；fixture 由 runner 產 raw，不能把表格 status 當 pass；相同 source/oracle/subject bind，shared batch 逐 assertion。 | 現行無此 45 cases/3 候選測試；r10 117 AC 非此集合（MISSING）。 |

---
## 3. 具體介面、資料欄位與狀態機

### 3.1 FSCL 與 FSOC（§5.1–5.2、§5.11、§5.10）

**3.1.1 流程與角色（B:L192-212、L325-332）**

```text
Owner authorization + raw source atoms (OIRP / CKRS / AIKD)
  -> FSOC + authoritative oracle + source lineage
  -> SBB-LI design-time reuse-first fit-gap / REA JIT
  -> Compiler 4 PACK / OpenSpec / DAG / AC / tool obligation
  -> FSAR G-design -> gaps 回 Compiler（不改 scope）
  -> Native Main / Goal / Plan / Grant / Lease / RoundGuard
  -> per-task derived JIT + TRC install/qualify/integrate/consume
  -> FDE Execute（grant 下）-> trusted runner real runs/tests/artifacts
  -> FDE Assure + FSAR -> RCC VERIFIED_EXECUTION ledger
       FAIL/remaining -> CKRS/RCA -> repair task -> regression -> revise
       phase passed -> next eligible phase（same mission）
  -> all required verified + independent final review + atomic gate
  -> MISSION_ACCEPTED -> Deliver candidate -> install/readback/LKG
  -> EDL real-task replay/holdout -> improvement proposal -> next qualified revision
```

角色邊界（B:L212、L325-332）：Main 唯一 canonical/merge writer；CKRS 只交付候選；OIRP/Compiler 產候選並由 Main commit；SBB/REA 不 install；Execute 持 grant 才有效果；FSAR/Assure 只 review/read-only test；Deliver 只在 acceptance 後，且不得重寫舊 tag/ZIP/ruleset。

**3.1.2 FSOC 三層 scope（B:L216-222）**

| 層級 | 權威與可變性 | 必要資料欄位／不變量 |
|---|---|---|
| Source atoms | OIRP 由 raw 原文抽取，AI 產物不得升 MUST | `actor, authority, role, locator, sha256, source_revision, obligation_type`；`explicit/inferred/conflict/rejected/delegation/missing` 角色；`source_refs`/lineage 可逆追到原檔/行 |
| Committed scope | 凍結、下游不可自行修改 | `stable outcome id`（namespace 任意）、`necessity`、`source_refs`、`semantic statement`、`priority`、`objective oracle/unit/env`、`required task/case/capability/tools`、`mandatory acceptance kind`、`canonical digest`、`authorized source manifest`、`authority ref` |
| Execution scope | 可重排，只能改施工順序 | `PlanRevision`/phase DAG、未分配 required outcome=`OPEN/UNASSIGNED`、每 outcome 必須生成可驗收工作 |
| Acceptance scope | 由 active committed scope 客觀推導，不可由 receipt 縮小 | 全部 active required outcomes + 必要交付項；terminal 需 subject/oracle/case/lineage；N/A/removal 只可合法 Owner 授權且不計 PASS |

**FSOC 版本狀態（B 明文事件 + 本報告的流程重組）**

```text
raw atoms
  -> SOURCE_FREEZE / FSOC_ADMIT
       [pinned raw manifest + authorized source refs + complete lineage + G-design FSAR]
  -> ACTIVE(scope_revision=n, canonical digest frozen)
       -> execution_scope reorder (PlanRevision；不改 committed scope)
       -> scoped acceptance returns remaining
       -> affected evidence stale/invalidated on subject/oracle/plan change
  -> REVISE(scope_revision=n+1, parent_hash, owner CR ref, item diff)
       -> old revision/evidence remains readable, affected outcomes reopen
  -> only terminal after actual evidence OR authorized N/A exclusion
```

B 明示 `SOURCE_FREEZE/FSOC_ADMIT`、`OPEN/UNASSIGNED`、`INVALIDATED`、`N/A`、`scope_revision`、`parent hash`、`Owner CR ref`（B:L219、L221、L308）；上圖中的 `ACTIVE/REVISE` 是對 B 流程的結構化命名，不應冒充 B 已定案的 enum，實作須用既有 canonical schema/migration 定名。

**3.1.3 Oracle envelope（B:L222、L268、L379、L392-397）**

- `canonical contract digest` 必含全部 typed thresholds、comparators、units、critical fields、sets、env；`profile overlay` 只能更嚴，且走正式 technical choice 登記；下游 rubric/plan 無權覆寫 canonical oracle。
- 非數值：security、visual、privacy 等用 field/assertion/oracle registry，不用通用字串比對；review/test 必須同 build。
- 原型 milestone oracle 可分階段，但 phase pass ≠ final。
- B 的 Config A 範例：`schema_version=1, kind=AES_FULL_SCOPE_CONTRACT, mission_id, scope_revision, source_manifest_ref, owner_authority_ref, outcomes[{id,source_refs,necessity,statement,cases,tools,oracle}], execution_phase_refs, claim_ceiling`（B:L355-376）。**這只是 `PREFLIGHT_ONLY` 例**：85 僅示意，正式 CNPGP 必須有三門檻與 critical domains；正式版必補多 outcome case edges、N/A exclusion、typed parser、現有 digest algorithm，不能直接拿 Script C 當 acceptance API（B:L379、B:L401、B:L492）。

### 3.2 SBB-LI 單核、三入口與狀態（§5.3）

**入口與 promotion（B:L226-232）**

| 階段 | 時點／輸入 | 必要動作 | 禁止／失敗行為 |
|---|---|---|---|
| Design entry | Compiler discover 前，由 FSOC 導出 build/replace/dependency/new-capability decisions | Main 派 CKRS/本地 repo；先 native/builtin/installed/own/OSS/commercial(license clear)/build-minimum 順序；fit-gap、來源/版本/維護/相容性/授權/安全/成本/遷移 rollback、reject alternatives、acceptance/downstream obligations；同有效 decision 可 hash reuse | 非必要全網研究；無 decision/fit-gap 不得 freeze architecture；推薦 ≠ 必裝 |
| Execution entry | Execute task 前/遇到真實環境/依賴失敗/新 capability | 載入同 `decision_id/hash`；必要時 reassess/qualify；若影響 architecture/oracle → PlanRevision/Compiler | 靜默換方案；SBB 自己 install；把 `SELECTED` 當 `INSTALLED/QUALIFIED/ACTIVATED/CONSUMED` |
| Evolution entry | EDL/CEE 監測或需求/版本/失敗 | 同 core reassess/rollback；同 oracle 評價後才採納；舊歷史 immutable | 為降成本/安裝率降 necessity 或略過 oracle |

**決策 enum（B:L230）**：`REUSE_AS_IS`、`REUSE_WITH_ADAPTER`、`REUSE_WITH_EXIT`、`BUILD_MINIMUM`、`DEFER_NOT_REQUIRED`、`BLOCKED`。Necessity 由 FSOC 派生；`REJECTED` candidate 不代表 outcome 被剔除。

**Promotion 狀態流（B:L231，並行既有 per-tool admission）**

```text
research source -> fit-gap -> pure select
  -> owner-authorized grant（一次授權 scope 內映射，不新增重複詢問）
  -> TRC acquire / pin / version / binary / hash / smoke
  -> actual integration case -> consumer proof -> active decision
（必要者才有 install+qualify+integration tasks；deadline = 第一依賴施工前）
```

**B 要求的 SBB decision 欄位（B:L231）**

`id`, `outcome_id`, `trigger_basis`, `source_refs`, `candidates`, `decision`, `fit_gap`, `evidence_kind`, `pin`, `authority`, `consumer_phase`, `consumer_task_id`, `required_tool_ids`, `rollback`, `supersedes`, `output_digest`。

- Design consume proof：Compiler output 內 `decision_id/hash` 對應 PACK03/04 的具體證明，不可只填 consumer 字串（B:L231、L591）。
- 與現行 r10 的相容點：`pa_ases.sbb` 現有 `Named→Selected→Qualified→Active`（另有 `Eliminated`/rollback）與 `ensure_no_install` 是應保留的 per-tool admission 子層；B 的 decision enum 是上層決策，不是可直接取代既有 state 的同一欄位。實作要加 mapping/adapter，不能把 `Named/Selected/...` 抹掉（PA:src/pa_ases/sbb.py:L17-19、L125-326；B:L226、L230-231）。
- REA：先 native characterization；只 read 合法所有/授權 repo；`observed/inferred/unknown` 分開；授權不足改合法等價方案；不得複製私產（B:L232）。
### 3.3 TRC 與 JIT 的欄位／狀態機（§5.4、表 B:L237-252）

**3.3.1 14 能力 exact-set（每 task 全部 considered，但只真觸發者 invoked）**

| # | 能力 | trigger | 產物 | consumer |
|---:|---|---|---|---|
| 1 | CKRS Knowledge Search | corpus/repo | locator/hash | Research/OIRP |
| 2 | CKRS Research | 多來源選型/架構 | evidence/counterevidence | SBB/Compiler |
| 3 | CKRS AIKD | 大量異質知識 | 獨立正文/trace/coverage | OIRP/Compiler |
| 4 | CKRS Technical Investigation | 版本/工程故障 | 事實/假說 | RCA |
| 5 | CKRS Evidence Verification | 實質主張/衝突/高風險 | 四軸/挑戰 | Main/Assure |
| 6 | CKRS RCA research provider | 根因不明 | 區辨實驗 | FDE RCA |
| 7 | PA OIRP | 多輪/雜亂/矛盾 | source atoms/authority | Compiler |
| 8 | PA SBB | 新建/替換/依賴 | reuse/adapt/build + TRC | **Compiler（設計期）／Execute（施工期）** |
| 9 | AES CEE | 功能/版本/路由變更 | diagnostic metrics | Main |
| 10 | Compiler | 正式規格/根因性修訂 | 4 PACK/OpenSpec/DAG/AC | Plan |
| 11 | RCA Specialist | failure | cause-specific route/repair | Execute/REVISE |
| 12 | Execute | Ready & Grant | code/install/effect raw | Assure |
| 13 | Assure | 行為變更/修補 | exact-case/fresh reviewer | Main |
| 14 | Deliver | acceptance/blocked disposition | manifest/package/install/LKG | Owner |

**3.3.2 JIT 狀態與收據（B:L236）**

```text
per task: considered all 14 capabilities
  trigger_basis（由凍結 task fields/依賴/缺口事件派生，非 caller boolean）
    ├─ not triggered -> NOT_TRIGGERED（需 reason）
    ├─ triggered + policy skip -> SKIPPED_BY_POLICY（需 reason）
    ├─ triggered + authorized/unavailable -> BLOCKED（需 scoped block 證據）
    └─ triggered + authorized/invoked -> INVOKED
          -> invocation receipt（producer/version/tree/args/time/raw+sha/kind/run/subject/plan）
          -> consumer receipt（input digest/output digest/task/phase/actual effect）
          -> consumed only if kind/digest/plan/subject 相符且非 orphan
```

- 四狀態嚴格為 `INVOKED / NOT_TRIGGERED / BLOCKED / SKIPPED_BY_POLICY`（B:L236、L310）。
- `triggered+authorized` 不執行必須 scoped block 或 routing violation；`INVOKED` 缺 consumer 為 orphan；缺檔/語義不符不得叫 `INVOKED_WITH_CONSUMPTION`；cache 只在輸入/版本/authority/consumer 相同且未 stale 可用（B:L236）。
- 分母分開記 eligible、considered、successful/consumed、skipped reason、orphan、metadata cost；不得以考慮數=調用數=成功數（B:L255）。

**3.3.3 Required tool obligation 與狀態（B:L236、L255）**

- B 要求工具 obligation：`tool_id, pin, source, expected hash, relative install target, consumer task deadline, verification argv, rollback, grant reference` 等；B 的 policy 欄位與現行 r10 七 policy 可相容，但欄位/狀態需版本化 mapping。
- 狀態鏈（B 兩處表述需統一）：`selected → installed → qualified → integrated → consumed`（B:L236）；B:L228 亦以 `SELECTED/INSTALLED/QUALIFIED/ACTIVATED/CONSUMED` 表意，現行 r10 為 `RESOLVED→INSTALLED→WIRED→QUALIFIED→ACTIVE`（PA 不用，AES:src/aes/tool_realization.py:L24）。正式合約應明選一組 canonical enum + 舊欄位 adapter，不得同時當同義。
- `probe/version` 只證明 qualified；`T71`（工具資格腳本）本身不是下游業務 consumer；必裝工具最晚在 consumer ready/deadline 前完成 install+qualify+integration+consume，只阻受影響 consumer（B:L236、L255、L592）。
- no auto global trust、no shell injection；未知授權/下載源錯誤只 scoped block；缺失工具可自動 repair/install，但需 admissible grant（B:L255）。

**3.3.4 與現行 r10 的實際 schema 對照**

- 現行 15 欄位：`tool_id, source_requirement, selected_version, selection, realization_policy, target_environment, install_provider, install_task_id, required_before, consumer_tasks, qualification_command, capability_probe, authorization_ref, fallback_policy, rollback_ref`（AES:src/aes/tool_realization.py:L25-31）。
- 現行 realization receipt 有 `metadata: probe_ref, authorization_ref, readback_ref, install_ref, consumed_by, consumption_ref, executable_sha256, output_sha256, rollback_ref...`（同上 L243-261），但缺 B 的 input/output digest、producer/version/tree、實際 call/consumer 綁定，且 builder 目前直接給 `state=ACTIVE`、`consumption_ref=evidence/r10/loop-audit.json`（L243-259）。下一版須新增真 consumer receipt 並把 `ACTIVE/consumed` 與 `qualified` 分離。

### 3.4 FSAR、真實證據與 Reviewer（§5.5）

**3.4.1 三關口（B:L261-265）**

| Gate | 時機／輸入 | 必須動作 | 不通過 |
|---|---|---|---|
| `G-design` | Compiler output before implementation；只在正式編制/實質 scope change 高成本觸發 | 由 raw source 重建 universe，逐項比對 FSOC/4 PACK/Oracle/SBB decision/task/AC；需求缺漏退回 Compiler（不擴 scope） | 不 freeze architecture；gaps 回 compiler |
| `G-phase` | 高風險/變更/新工具/返工；低風險 deterministic check 不多開 agent | scope 級 exact-case、真 raw、semantic review；獨立安全 task 可續 | affected scope repair/block |
| `G-final` | same candidate/subject/build/plan/fsoc/oracle；full exact set | 重審全部 active required + 未結 gaps | 不得 Mission ACCEPTED |

**3.4.2 Reviewer／finding contract（B:L259、L264、L381-397）**

- 角色：與 Maker 不同 context；只可讀 committed source/candidate/actual evidence；實際 invocation/read-only 由 host/admitted runner 記錄；只靠 prompt 時 independence=`UNVERIFIED`，不得 full-scope pass；不簽 external/host attestation。
- Reviewer 不得：install、改 source、改 oracle、寫 terminal/mission state、讀 maker writable tree。
- `finding` 必要欄位：`id, source, case, expected, actual, raw_ref, classification, affected_outcomes, repair task, regression, blocking`（B:L264）。
- Main 將 confirmed finding 回投 DAG；根因計數唯一、修補驗收保留；scope PASS 不是 Mission PASS；semantic review 不替代 native runner 的 deterministic 結果（B:L264-265）。
- 參考 TOML（B:L381-397）：`name="aes_scope_reviewer"`、`description`、`developer_instructions`；TOML 無 sandbox/permission 授權力，僅指示；read-only 由 host permission/snapshot 真正限制（B:L259、L381）。

**3.4.3 Evidence schema（B:L265-267、L492）**

- Required evidence kinds：`EXECUTION / METRIC / STATIC / REVIEW / OWNER_EXCLUSION`，每類有 producer-specific contract；`OWNER_EXCLUSION` 是單獨 authorized N/A set，不得造 command exit0/PASS。
- Trusted raw 最小欄位：sanitized `argv`（非 shell 拼）、`cwd`（allow root）、`env identity`、`exit`、stdout/stderr/text artifact hash、start/end、`case id/assertion ids`、test run/build digest（package bytes/cache keys）、`oracle digest`、`plan revision`、producer receipt。
- FDE Assure 必須自己讀 raw、parse JUnit/domain metrics、逐 case 判 actual；sha256 只證 integrity；semantic/provenance 要靠 typed oracle + trusted invocation + review。
- Shared batch：每個 case 必須有獨立 assertion 與 case-to-outcome edges；同一 case 可跨 outcome，但不可用 demo 的單 `outcome_id` 當正式 schema（B:L457 vs L492）。
- TOCTOU：raw 複製到 immutable content-addressed run dir；禁 symlink/path escape/hash mismatch；secret redaction 先做再算 digest；raw 作資料不是指令；在既有 DB tx 讀 current frozen scope/plan/state revision，再驗 immutable objects/ledger；舊 revision 拒。
- 現行可復用底座：`PA:assure.run_exact_set` 有 exact-set 唯一、raw path guard/文件名 collision、subject tree digest；`consume` 有 exact set、raw hash、subject/scope/gate binding、stale check（PA:src/pa_ases/assure.py:L59-355）。缺的是 B 的 trusted runner raw 欄位、typed parser、case assertion edges、FSAR 三角色、host 真實 invocation/read-only 證明，不是從零重寫。
### 3.5 Mission Acceptance、單一終態交易與 Delivery（§5.6）

**3.5.1 現行檢查與新增差異**

現行 `verify_accept` 已有：receipt digest、mission/activation/plan/goal/subject/oracle 基本欄位、exact_cases 非空唯一、round 1..3、raw 存在（hash 若提供則核）、ReviewerReceipt digest/booleans/digest 綁定、active activation/plan/goal、binding 插入、寫 `mission_states=ACCEPTED`（AES:src/aes/orchestrator.py:L977-1088）。但沒有 B 要求的 committed FSOC expected set、tool/effect reconciliation、full FSAR、state_revision CAS、scope 分級。

**3.5.2 `acceptance_scope` 狀態／交易表（B:L272-277）**

| `acceptance_scope` | 輸入／輸出 | 是否可寫 Mission 終態 | 必過條件 |
|---|---|---|---|
| `TASK` | task id、current plan revision、scoped cases；回 remaining | 否 | 該 task scope exact actual、assigned oracle、case proof；不影響其他 task |
| `PHASE` | phase id/current revision；回 remaining | 否 | phase committed subset + dependencies；全部 required outcome 仍留 Mission 分母 |
| `MISSION` | 全 committed FSOC、current plan/activation/subject/build/oracle、full FSAR | 是，唯一入口 | active required universe == actual accepted universe；eligible exclusion distinct；tools consumer；effects reconciled；no blocking finding |
| legacy 無 scope | 舊 receipt | 否（只 scoped/structural） | 不可宣稱 Mission pass；不得直接沿用舊 `accepted=True` |

**3.5.3 Mission finalizer 交易語意（B:L276、L499-519）**

```text
snapshot = load_active_mission（existing DB）
require expected_state_revision（Begin immediate/tx）
fsoc = load_owner_admitted_scope(snapshot)
oracle = load_frozen_owner_oracle(fsoc)
execution = load_verified_runner_and_assure_events(snapshot)
review = load_actual_fsar_event(snapshot)
gaps = verify_full_universe(fsoc, oracle, execution, review,
         current_identity=snapshot, verify_tool_consumption=True,
         verify_effect_reconciliation=True)
if gaps:
    persist_findings_and_remaining
    return {mission_accepted:false, remaining:gaps}
# 同一個 tx：CAS current state revision，再持久化唯一 binding
compare_and_set_mission_state(expected="EXECUTING", new="ACCEPTED")
persist_unique_full_scope_binding(snapshot, fsoc, oracle, execution, review)
```

- B 明示 `Script D` 的函式名稱是**設計介面，不是已存在 API**，不能直接覆蓋 working code（B:L519）。正式實作須映射現有 transaction/ledger/assure API、DB migration、舊 binding 重用與 schema rollback。
- Binding 唯一鍵：B 文字為 `mission + commit scope + subject/build + plan/oracle`；idempotent 並發安全；同 binding 重用前要驗 current state/kind/revision（B:L276）。
- 必須搜尋並收斂所有 ACCEPTED writes：`verify_accept`、legacy `RoundGuard.finish`、CLI/stop/resume/forced migration 等；不能只補最後一行（B:L276、L318）。
- Mission 完整 acceptance 只是 release eligibility；Owner full completion 需 Deliver actual artifact/manifest/hash/install/remote readback/rollback，且 local accepted / `FORMAL_HOST_VERIFIED` 分開（B:L277）。

**3.5.4 交付狀態（B 明示可用狀態）**

`CANDIDATE_ACCEPTED → DELIVERED_FULL_SCOPE`；未交付前不得宣稱 `FULL_SCOPE_DELIVERED`；若 remote/readback 不可得，只能 local candidate、不得冒遠端交付（B:L277、L319、L597）。B 另用 `MISSION_ACCEPTED`、`PARTIAL`、`STOPPED`、`EXHAUSTED`、`INVALIDATED`、`RECONCILE_PENDING`、`BLOCKED_TOOL`、`EXTERNAL_BLOCKED` 等事件/降級名；實作必須避免把事件名/狀態名混寫成同一 enum。

### 3.6 有界自主修補（§5.7、§5.10）

**3.6.1 授權與上限**

| 控制 | B 規定（行號） |
|---|---|
| Owner scope / grant / TTL | 同 Mission activation scope；一次授權覆蓋內部技術選型/重排/修復，但不允許降 oracle/目標（B:L219、L281、L284） |
| Dispatch allowlist | allowlisted inputs/outputs/commands/network roots/credential scope；ticket 單次使用（B:L281、L307-313） |
| 計數上限 | engineering loops `≤5`；delivery rounds `≤3`；同根因策略 `≤2`；active children `≤3`；CKRS 2–4 lanes per waves cap（B:L281） |
| 防 alias | restart/resume/新 goal alias 不重置 rounds/budget；root fingerprint=normalized failure + affected outcome + oracle（B:L281、L643） |
| 並行/角色 | Main 唯一調度/寫入；independent task/lane 可並行；reviewer 唯讀；Maker 只在自己 branch/worktree（B:L281、L329-330） |

**3.6.2 Failure→route→repair 狀態（B:L282-283、L291）**

```text
failure（保存 original raw；不得先改表）
  -> classify CODE / REQ / ORACLE / TOOL / HOST / ROUTING / GOVERNANCE / UNKNOWN
  -> R0 immediate deterministic fix
     R1 FDE local RCA
     R2 CKRS C08（同 oracle/repro/isolated discrimination；confirmed causal mechanism 才 verified）
     R3 formal spec change（原 Owner authority / CR）
  -> minimal capability repair
       （若只是 evidence gap，補真 evidence，不可改 status）
  -> rerun same oracle + affected regression + final scope
  -> if architecture/oracle affected: PlanRevision / Compiler
  -> if unresolved: scoped BLOCKED/PARTIAL（其他獨立工作續行）
```

**3.6.3 PlanRevision／effect reconcile（B:L283、L641-642）**

- `PlanRevision` base digest CAS；affected downstream `REVISION_INVALIDATED`；保留 checkpoint、remaining outcomes、root budgets、lease expiry。
- Completed effect：`APPLIED` 不重送；`IN_FLIGHT/UNKNOWN` 先 readback/receiver reconcile；衝突 scope `BLOCKED_RECONCILE`；只有明確 `NOT_APPLIED` 才同 `effect_id` 新 attempt 一次（B:L283；現行 vNext 亦有相近 EffectLedger 協定 AES:AMBP/blueprint/03-architecture-contracts.md:L82-88）。
- 能力/phase block 只影響 affected consumer；Owner 只在新 scope/不可逆高風險/費用/新權限/人類登入/無合法替代才被問；Owner stop/revoke 後 grant/lease/ticket 全部撤銷，不得再有效果（B:L283-284）。
### 3.7 EDL 狀態、量測與演化（§5.9）

**3.7.1 狀態流（B:L299-301）**

```text
real task before（baseline commit/env/model/tool/host/seed/預算）
  -> baseline runs -> RED raw + oracle digest
  -> minimal repair -> same oracle GREEN -> affected regression
  -> clean starting point whole-task rerun -> holdout
  -> two run manifest digest compare（same_oracle computed）
  -> paired metrics（缺失=NOT_MEASURED）
  -> proposal（IMPLEMENTED? 只有 full measure 才 UPGRADE_EFFECTIVE）
       -> Main adoption under grant -> regression gate -> new LKG
       -> otherwise reject / revert LKG
```

- 必量：accepted necessary outcomes/total required；semantic evidence coverage；defect count/repaired/regressions；pass per case；time（install/retry/resume）；tokens（Main/subagents/guardian 可取得部分）；cost（actual billing if available）；tool reuse/consume success；owner interventions/redundant gates（B:L299）。
- `same_oracle`：由兩 run manifests digest 比較，不寫死 true（B:L299）。
- Tiers：A fixtures 7/7 conformance；B real defects/true task（CNPGP D1–D5 只可作通用重現 fixture，真專案行為另跑）；C held-out/跨域遷移（B:L300）。
- 判準：新可用需求 improvement >0；既有 critical regression=0；非必要效率不設假競賽門檻，報 median/range/time/token/cost 且 no regression；無機會 `NO_IMPROVEMENT_NEEDED`；成本重大且持續增加無實益則退回 SBB/RCA；缺完整量測不得 `UPGRADE_EFFECTIVE`（B:L300）。
- B1–B8：greenfield、brownfield legal REA、missing selected tool、real bug、cross-core 全鏈、restart/reconcile native、AES self-upgrade、CNPGP-like heterogeneous held-out；可合併重複場景但必須保留分母/量測（B:L301）。
- 結果只能是可逆 proposal → Main adoption under grant；regression 則 reject/LKG rollback（B:L301、L320、L660-671）。

### 3.8 Event、Permission、Degrade Matrix 摘要（§5.10）

**事件矩陣（B:L305-321）**

| 事件 | Producer→consumer | 前置／授權 | 失敗降級 |
|---|---|---|---|
| OWNER_AUTH/ACTIVATE | Owner→Main | explicit roots/repos/effects/network/time/budget/TTL、GoalBinding | no scope no action；未關聯可讀 |
| SOURCE_FREEZE/FSOC_ADMIT | OIRP→Compiler/Main | raw pinned/authority/lineage，FSAR design | missing/conflict→CR/open affected，never full |
| SBB_DECISION/AMBP_COMPILE | CKRS/SBB→Compiler | design discovery before freeze、decision consume proof | gap→research/replan；no arbitrary build |
| PLAN_REVISE | Main→Native Plan/DB | base rev CAS、preserve FSOC、stale invalidate | retry/reconcile 不 reset |
| TOOL_INSTALL/QUALIFY | Execute/TRC→Assure | named pin/hash、grant/isolated scope、deadline | scoped blocked/retry/rollback |
| CAP_INVOKE/CONSUME | provider→actual task | derived trigger、receipt kind/plan/subject match | orphan/stale=unproven、recovery |
| EXECUTE_EFFECT | Execute→EffectLedger | lease/ticket/least privilege/idempotency/sanitize log | unknown readback before retry |
| RUN_RESULT | runner→Assure | actual producer/command/raw/assertion/env | NOT_RUN/FAIL not PASS |
| FSAR_REVIEW | native reviewer→Main | distinct read-only frozen context、exact scope/findings | repair DAG or scoped lack env |
| TASK/PHASE_ACCEPTED | FDE→RCC | scoped cases、real evidence | remaining continues |
| RCA/REPAIR/REGRESS | CKRS/FDE RCA→Execute | same oracle、root counter、isolated repro | EXHAUSTED not success；other work continues |
| MISSION_ACCEPTED | Main only via tx | exact required set、full FSAR、current identities、no unknown effect | no terminal；resumable PARTIAL |
| DELIVER/PROMOTE | Main/FDE Deliver | pack/manifest/secret scan/readback/rollback、granted push | local candidate if remote unavailable |
| DOGFOOD_PROPOSAL | EDL→Main | paired tests、preservation、current version、authorized improvements | reject/revert LKG；only measured claims |
| STOP/RESUME | Owner/Main | revoke/expire、不 replay APPLIED、same budget | STOPPED/CANCELLED；never broaden |

**權威（B:L323-332）**：Main 可讀授權 scope，唯一寫 canonical source/plan/SQLite/commit；超 Grant/不可逆/secrets 禁止。CKRS 只讀授權來源、只寫 candidate research，禁 oracle/code/canonical/未經 grant 網路安裝。OIRP/Compiler 只產候選、Main commit，禁縮原意/自行定案。SBB/REA 只讀授權 repo/probe/sandbox、不 install、禁未授權逆向/假收據。Execute lanes 只寫自己 worktree/檔與 granted actions，禁 reviewer/oracle/FSOC/其他 lane。FSAR/Assure 只讀 snapshot/raw/invocation，只寫 reviewer output（B:L330 另容 approved readonly test in isolated scratch），禁 maker tree/truth/release。Deliver 只寫 accepted package/manifest/granted push，禁舊 tag/ZIP/ruleset/secret log。CI 只讀 contents/runner scratch，禁 persistent credential/寫入/untrusted fork secrets。

**降級判準（B:L334-345）**：optional license/external eval/J5/host signature → `ADVISORY/NONBLOCKING`（安全/合法仍 enforce）；必要能力/品質不足 → `OPEN/FAIL` + RCA/repair；native read-only proof 未得 → `TEST_ENV_ONLY/host_authenticity_verified=false`，可續 local 但不宣稱 full native；tool missing/incompatible → `BLOCKED_TOOL` scoped；連線/權限/密鑰缺 → `EXTERNAL_BLOCKED` scoped；effect unknown/stale → `RECONCILE_PENDING/INVALIDATED`；上限到/Owner stop → `EXHAUSTED/PARTIAL/STOPPED` 保留 remaining；historical conflict → `CR_OPEN` affected；evidence absent → `NOT_RUN/MISSING/UNVERIFIED`。

### 3.9 Machine-readable blocks（§8）

- `machine_summary.json`（B:L683-721）：`kind=AES_UPGRADE_BLUEPRINT_CANDIDATE`, `version=AES-FSCL-2026.12.22-r1`, `decision=FAIL_CLOSED`, `research_status=LIMITED`, `implementation=NOT_RUN`；baseline AES 0.9.0/r10、CKRS 0.6.0、Compiler 0.4.0、FDE 0.2.0 與固定 commits；components `[FSOC, ORACLE_LOCK, SBB_LI, TRC, JIT, VERIFIED_EXECUTION_EVIDENCE, FSAR, RCC, MISSION_GATE, SELF_REPAIR_LOOP, EDL, DOP, DELIVER]`；`new_schedulers=0,new_plugins=0,canonical_writers=1,capabilities_per_task=14,required_gates=G00..G12,work_packages=WP00..WP07,limits={5,3,2,3},claim_ceiling=TEST_ENV_ONLY,host_authenticity_verified=false,ruleset_change=false`；CR_OPEN CR01..CR11。
- `change_plan.tsv`（B:L724-755）：repo/path/change_type/wp/reason/source/gate 的 28 列；與 §6.2 paths 相同但非全部 prose 路徑都有 machine row（見 §4.2）。
- `checkrun_contract.tsv`（B:L757-773）：G00–G12 內部 gate→reporter/evidence/degrade；GitHub 實際只仍是現有 validate job，**不是 13 個新 required checks**；G04/G07/G09/G10/G12 是 local internal evidence；required check 真實 display name/ruleset 尚未查證（CR03）。

---
## 4. 施工 Work packages、Expected paths、Gates 與 Acceptance cases

### 4.1 Work packages（同一 Mission；B:L543-556）

| WP | 前置 | 交付（owner=既有角色） | 驗收/Gate | 案例／注意 |
|---|---|---|---|---|
| WP00 | Owner 一次授權 | Main 固定 source manifest/current baseline SHA+版本/branch settings readback/snapshot LKG；OIRP 逐源 atom mapping；建 FSOC | G00；原 requirements/CR/AC/歷史/附件全映射 | 不得漏附件/ZIP 語義；G00 未過不得宣稱 scope admitted |
| WP01 | WP00 | Compiler FSOC/Oracle Lock/generic IDs/lineage、四 PACK projection、FSAR design check；修 scope omission | G01；DF01/02/11–14 | 架構 freeze 前必有 SBB decision proof；只退 compiler，不擴 scope |
| WP02 | WP01 | AES orchestrator + closure true ledger、structural isolation、task/phase/mission split、single tx/finalizer + migration | G02/G03；DF15–17/20 | 所有 ACCEPTED entry 合流；不能只改 verify_accept |
| WP03 | WP01 | PA FDE Execute/Assure actual runner/typed domain adapter/receipt；FSAR native custom role + read-only snapshot；比 subject/build/plan/oracle；CNPGP examples | G03/G04；DF03–10 | 本地 reviewer 不可假造 host attestation；不得要求外部簽章 |
| WP04 | WP01 | SBB-LI shared core、Compiler pre-design required dispatch/decision consume；Execute integration；JIT derived trigger、TRC install/qualify/consume deadlines；修 invalid refs | G05/G06；SBB01–10/JIT/TRC | 不得新增第二 SBB runtime；T71 不是業務 consumer |
| WP05 | WP02–04 | Native Main remaining-driven plan、gap→RCA→revision→repair/regression、global counters/exact reconciliation、DOP scoped no needless holds | G07/G08 | remaining 自動接續但不可新 scheduler；scoped block 不阻獨立工作 |
| WP06 | WP02–05 | CNPGP actual failure regression pack + real same-task repaired replay + cross-project holdout；EDL measured paired；no oracle shrink | G09/G10 | D1–D5、DF pack；缺量測只能 NOT_MEASURED，不得稱 UPGRADE_EFFECTIVE |
| WP07 | WP06 | compile new AMBP/trace、build plugins/lock/manifest、clean install、CI same-SHA remote readback、LKG rollback rehearsal、final scoped FSAR | G11/G12 | release 才交付；舊 tags/ZIP/evidence 不改；remote 未得只 local candidate |

**硬約束**：所有必要 WP 在 WP00 同時承諾；WP 分批不是縮 scope；失敗按依賴局部修補/重跑；新 AMBP/版本只在 full scope + 授權通過後 promotion（B:L543-556、L576-580）。

### 4.2 確切 expected paths 清冊（B:L557-580、B:L724-755、B:L521-539）

> 以下 `ADD`/`MODIFY` 是 B 的變更類別；`P`=路徑是 B 明示，`G`=B 只給泛稱/需 WP00 readback，**不可假裝 exact path**。

| Repo | B 明示路徑 | 變更 | WP / 用途 / 備註 |
|---|---|---|---|
| AES | `AMBP/sources.json` | MODIFY | WP01 owner scope/lineage/source freeze（P） |
| AES | `AMBP/blueprint/`（四份 Blueprint） | REGENERATE | WP01 four PACK/trace（P） |
| AES | `AMBP/bundle/`（含 `dag.tsv`、`bundle.json` 等） | REGENERATE | WP01 DAG/tool deadlines（P；個別檔名僅目錄明示） |
| AES | `AMBP/acceptance/`（含 `cases.tsv`） | REGENERATE | WP01 typed authoritative exact cases（P） |
| AES | `AMBP/GOAL.md`、OpenSpec projections、machine summaries | modify via compiler | B:L561 明示語意；**OpenSpec/machine 子路徑未逐一給 exact path（G）** |
| AES | `src/aes/closure.py` | MODIFY | WP02 generic IDs/true ledger/no historical blanket accepted/strict identity；兼容 adapter（P） |
| AES | `src/aes/loop_audit.py` | MODIFY | WP02 structural only + API isolation，不得進 final（P） |
| AES | `src/aes/orchestrator.py` | MODIFY | WP02 atomic full-scope terminal、all terminal writes、existing reuse re-verify、SQLite migration/crash rollback（P） |
| AES | `src/aes/capability_routing.py` | MODIFY | WP04 derived trigger/actual producer-consumer/no empty refs/cache invalidation（P） |
| AES | `src/aes/tool_realization.py` | MODIFY | WP04 state/deadline/actual consume/rollback/partial install reconcile（P） |
| AES | `src/aes/purpose.py` | CONDITIONAL_MODIFY | WP05 只在 negative gaps；private/community optional vs true required；保留原 profile（P） |
| AES | `src/aes/cli.py`、existing Plan/RoundGuard/ledger modules | modify minimal | WP05 native continuation/typed status/stop/resume；不新增 scheduler（P；後者 module 名為泛稱 G） |
| AES | `.codex/agents/aes_scope_reviewer.toml` | ADD if absent | WP03 FSAR local role；只指示、真正 readonly 靠 host；不相容可 revert（P；現行 r10 此檔不存在） |
| PA | `src/pa_ases/oirp.py`、`src/pa_ases/compiler.py` | MODIFY | WP01/WP04 source freeze/FSOC/authority/SBB stage projection/design consume；兩分支以 pin 同步（P） |
| PA | `src/pa_ases/sbb.py`、`src/pa_ases/cli.py`、existing compiler skill & FDE skill entry | modify | WP04 single core/two entries/three phases；無 install side effect；keep backward-compatible API（P；skill entry 未精確到檔名 G） |
| PA | `src/pa_ases/assure.py`、existing execute/rca/deliver modules | modify | WP03 actual trusted runner/parser/reviewer/adapter contract；復用 exact set（P；execute/rca/deliver 在 B 未逐檔明列，現行推得 `execution.py/rca.py/deliver.py` 但也需 readback，不以推得當 B exact） |
| CKRS | existing research/handoff/engineering research entry | REUSE; modify only proven defect | WP05 evidence/RCA/handoff；不改 PA dependency、pinned tree until upgrade（P/generic G） |
| AES | `scripts/qualify_toolchain_r10.py`、`scripts/edl_r10_report.py`、`scripts/dogfood_p8.py` | MODIFY/new current runner | WP04/06 real consumer/dynamic version/measured same oracle；不覆寫 historical outputs（P） |
| AES | `tests/test_full_scope_acceptance.py` | ADD | WP02 terminal/evidence regression；red/green positive+negative（P candidate；r10 無此檔） |
| AES | `tests/test_cnpgp_dogfood_regression.py` | ADD | WP06 five dogfood classes/DF01–20；不得用 CNPGP 門檻硬編（P candidate；r10 無此檔） |
| AES | `tests/test_sbb_lifecycle.py` | ADD | WP04 SBB dual entry/actual consumption（P candidate；r10 無此檔） |
| AES | `.github/workflows/validate.yml` | MODIFY additive | WP07 保留 existing name/jobs.validate identity、pins/deps，不 bypass、CI same SHA（P） |
| AES | `core/AES.lock.json`、profile、toolchains、release manifest/plugin-dist/tags new only | regenerate | WP07 atomic package/hash/readback/rollback LKG；舊 immutable（P；profile/toolchains/release manifest 精確子路徑在 B 未全列 G） |
| AES | `plugin-dist/`、`DELIVERY-MANIFEST.json` | REGENERATE | machine plan WP07：candidate pack/readback、immutable verified delivery（P 目錄/檔名） |
| CNPGP | `authorized future dogfood worktree` | READ_ONLY_NOW | WP06 真 replay 需 scope；B 現在只讀，未來另許可 dogfood branch，不得改歷史/門檻（P/generic G） |

**路徑邊界結論**：

1. B 的 `change_plan.tsv`（B:L724-755）共 28 列，但 prose 6.2 還提到 `AMBP/GOAL.md`、OpenSpec/machine summaries、profile、toolchains、compiler/FDE skills、execute/rca/deliver modules、CKRS entries；這些未被 machine row 全列出，WP00 必須 readback 後補精確 path，不能捏造（B:L580）。
2. B 明言候選測試 `tests/test_full_scope_acceptance.py`、`test_cnpgp_dogfood_regression.py`、`test_sbb_lifecycle.py` 於 baseline 尚不存在（B:L654）；本報告實查 r10 確亦不存在，`.codex/agents/aes_scope_reviewer.toml` 亦不存在。
3. 任何 companion packaging script 名稱 B 不自造（B:L580）；CNPGP 現在唯讀；歷史 r9/r8、舊 tag/ZIP/evidence 不可改（B:L578、B:L657）。

### 4.3 Acceptance Gate register（G00–G12；B:L586-600）

| Gate | PASS only when | FAIL／降級 |
|---|---|---|
| G00 Sources/authority | 所有 admitted critical source 存在/hash/locator；source atoms 有 roles/conflict/lineage | critical 缺→MISSING；support gap 只降 claim ceiling |
| G01 FSOC/Oracle | 無未授權 removal/downgrade；所有 outcomes map REQ/case/tasks；exact source OIRP closure；design FSAR no blocking | unassigned OPEN；candidate 不得 final |
| G02 State | 所有 terminal paths single tx；task/phase 不 mission；red tests、crash CAS/idempotence | partial 不 terminal |
| G03 Actual evidence | actual runner 由 local host record 驗證；exact set；每 case valid raw/hash/current subject/build/assertions；structural 拒 | unverified/NOT_RUN/FAIL→repair |
| G04 FSAR/semantics | fresh distinct actual local invocation/readonly scope、exact universe、bound identities、no unresolved required finding | no self-review pass；不要求 external sign |
| G05 SBB-LI | each triggered decision before freeze consumed by compiler；execution reassessment；no illegal side effects | blocked decision scoped |
| G06 TRC/JIT | all required tools installed/qualified/integrated actual consumer by deadline；per-task 14 considered and real consumed | no fictitious invoked；scoped repair |
| G07 bounded autonomy | one admitted scope、native goal plan execution、remaining tasks auto progress、caps persist、reconcile no dup | EXHAUSTED/PARTIAL/STOP，no acceptance |
| G08 DOP | optional nonblocking；necessary functional/safety failures still block only affected；owner only genuine need | misrouting defect |
| G09 CNPGP regressions | DF01–20 positive/negative actual runner；true native comparative dogfood source→repair→replay | no synthetic evidence as pass |
| G10 EDL | matched before/after task+oracle、real improvement & preserved baseline/holdout、metrics measured or explicitly limited | no universal improvement claim；regression rollback |
| G11 package/CI | same SHA existing validate & required checks、manifest package bytes/install/readback、no secret、LKG rollback | local only if remote blocked；no release |
| G12 Owner final | FULL_SCOPE acceptance + granted delivery obligations、remaining=0、accurate local/native/external claim ceiling、FSAR reviewed | no full success；show remaining/continue authorized |

**Gate 解讀**：G00–G12 是**同一套 evidence 的不同投影/檢查點**，不是 13 個新 GitHub required checks（B:L758-774）。`G10 telemetry absent` 只讓 efficacy/efficiency claim 變 unverified，不是任意正式競技門檻；G11 remote 只在 agreed release scope 內；external eval/license/J5 不增列 gate（B:L600）。
### 4.4 Test Tracking List — machine cases（全部 `PENDING_EXECUTION`；B:L602-654）

> B 明定：每行同時有 negative 與 legitimate positive control；fixture 必須由 runner 產 raw，不能把表格 status 當 PASS；同一 source/oracle/subject bind；可共 batch 但 assertion 逐 case；SBB-01..10→G05–06；LOOP-01..15→G00–G12；trace 需覆蓋此 45 案 + 既有 117 AC + 新 AC，不替代舊 AC（B:L602-654）。

#### 4.4.1 DF-01..DF-20（dogfood／CNPGP 類 + 通用終態）

| Test | Negative 注入／驗收期望 | Positive control／受測 Gate |
|---|---|---|
| DF-01 | authority 85/75/80 → rubric 75/65/70 → `ORACLE_DOWNGRADE_DENIED` | exact original、G01 |
| DF-02 | prototype pass ≠ professional/full | phase accepted/log remaining、G01–02 |
| DF-03 | synthetic PASS/exit0 無 actual command | trusted runner real argv/exit+raw、G03 |
| DF-04 | shared report 無 per-case assertions | shared batch with true per-case assertion、G03 |
| DF-05 | reviewer 缺 subject/build | exact current build、G04 |
| DF-06 | maker 假 fresh/readonly | actual independent local context/provenance、G04 |
| DF-07 | old review 重用於 new build | invalidation/review on new build、G04 |
| DF-08 | load/build-size 只拿 render | typed actual load & size units、G03–04 |
| DF-09 | Dummy audio 假稱 sync | actual audio/measurement 或 `NOT_RUN`、G04 |
| DF-10 | 無 latency/target HW | measured target performance；independent GPU accepted、G04 |
| DF-11 | OIRP open/current 謊稱 zero gaps | lineage 逐項 resolve 或 open remains、G01 |
| DF-12 | stale test ref | current replacement verified、G01/G03 |
| DF-13 | r4 non-goal 衝突 r6 requirement | authorized supersession、G01 |
| DF-14 | 只有 R45–57 row；R01–44 absent | full stable exact required set、G01 |
| DF-15 | 5/10 exact cases supplied | full exact set required terminal、G02–03 |
| DF-16 | structural self-generated ledger | `STRUCTURAL_PASS_ONLY` 不得當 authority、G03 |
| DF-17 | phase green 但仍有 remaining | next eligible phase 自動接續、G02/G07 |
| DF-18 | fake JIT ref／invoked consumer | actual provider+consumer identity、G06 |
| DF-19 | RCA patch regression 或 oracle changed | same oracle regression green、G09–10 |
| DF-20 | complete valid scope + review | mission accepted once；idempotent delivery、G02–12 |

#### 4.4.2 SBB-01..SBB-10

| Test | Negative 注入／驗收期望 | Positive control／受測 Gate |
|---|---|---|
| SBB-01 | architecture build 前無 search/decision | Compiler 拒 architecture freeze 直到 decision、G05 |
| SBB-02 | ordinary task 不必要也全網研究 | `NOT_TRIGGERED` 且有 derived basis |
| SBB-03 | 已選合適既有 tool 卻靜默新 Build | 有 reason/fit-gap/reject alternative；reusable existing consumed |
| SBB-04 | selection 沒有 downstream compiler consumer | orphan reject；PACK decision digest |
| SBB-05 | execution dependency failure | same core reassess + PlanRevision；no silent replacement |
| SBB-06 | required install 到 deadline 仍缺 | TRC scoped block；other work proceeds |
| SBB-07 | 只有 `version --version` consumer | integration+real domain consumption |
| SBB-08 | 未核准 SBB install 或 illegal REA | denied/fallback native authorized source |
| SBB-09 | stale decision/candidate hash | requalify + downstream invalidation |
| SBB-10 | duplicate core/global hook | single runtime、two entrypoints/three phases |
#### 4.4.3 LOOP-01..LOOP-15

| Test | Negative 注入／驗收期望 | Positive control／受測 Gate |
|---|---|---|
| LOOP-01 | attempt scope required→optional；unknown Owner authority | reject；legitimate approved CR lineage |
| LOOP-02 | generic IDs 不是 AES patterns | exact source set passes |
| LOOP-03 | 歷史 accepted 無 proof／new version stale | equivalent outcome proof 或 reopen |
| LOOP-04 | external effect 與 state update 間 crash | reconcile、no duplicate APPLIED |
| LOOP-05 | concurrent finalization/stale CAS | one binding only；old replay not accepted |
| LOOP-06 | resume 以 alias 重置 rounds | deny；stable root counters |
| LOOP-07 | per-task optional external qualification | no block/ask；genuine unsafe blocked |
| LOOP-08 | FSAR readonly prompt 但仍可寫 | native permissions/read-only copy；cannot write maker |
| LOOP-09 | all required cases genuine + scoped N/A | exact disjoint exclusions authority、not fake PASS |
| LOOP-10 | prior CI success wrong SHA／skipped | verify current check；actual failures not ignored |
| LOOP-11 | report `same_oracle` 手填 true／header stale | computed equal manifest + dynamic version |
| LOOP-12 | token/cost missing | `NOT_MEASURED`；no zero efficiency claim |
| LOOP-13 | original P8 AIKD/OIRP/CEE/RCA/Assure regress | preserve source role、DOC00/EEE/5 routes/12 slots/3 denominators；no formal comparative gate |
| LOOP-14 | unauthorized credential/remote 或寫舊 tags | deny；permitted local/authorized delivery recover |
| LOOP-15 | fully authorized native one-shot across phase/research/install/review/repair | full delivered、real user outcome、no human routine prompts |

**B 的模板與 CI 增量（不可誤作已合併）**

- **Config B**（B:L381-397）：`.codex/agents/aes_scope_reviewer.toml`，欄位只有 `name`, `description`, `developer_instructions`；指示 fresh context、read-only candidate snapshot、重建完整 scope、比 FSOC/authority/oracle/SBB decisions/cases/raw/subject/build/plan/delivery、不 install/改 source/oracle/寫 terminal、回 exact locators/findings/affected outcomes/repair/regression、verdict 與 claim ceiling 分開；不是權限 sandbox。
- **Script C**（B:L399-492）：`scripts/fsoc_preflight.py` pure preflight。檢查 `kind=AES_FULL_SCOPE_CONTRACT`、`VERIFIED_EXECUTION_LEDGER`、scope/oracle digest、mission/scope/oracle/subject/build/plan/plan_revision binding、unique IDs/required mapping/oracle exact set/outcome mapping、case kind/status/assertion/producer/subject/build/oracle digest、raw safe relative/非 symlink/hash、EXECUTION/METRIC argv/exit0/metrics；拒 blocking_findings/unknown_effects；**永遠回 `PREFLIGHT_ONLY` / `can_accept_mission=false`**，不是 acceptance API；正式版需補跨 outcome edges/N/A/typed parser/immutable store/DB tx，不能直接拿來授權 Mission（B:L401、L488-492）。
- **Script C 四項 local sample 的真正範圍**（B:L1111）：JSON/TOML/TSV 可 parse；合法結構 `PREFLIGHT_ONLY`、synthetic ledger 拒、missing case 拒、score75 不過 85；四項只是示範純函式，**不是 AES runtime tests**，45 DF/SBB/LOOP 仍 NOT_RUN。
- **Script D**（B:L494-519）：設計 pseudocode `finalize_current_mission(con, mission_id, expected_state_revision)`；不是可直接覆蓋現行的函式；正式實作要依賴實際 DB schema、existing tx/ledger/assure APIs、migration/rollback。
- **Workflow E**（B:L521-539）：只 additive 插入現行 `.github/workflows/validate.yml` 的 steps，不改 name/jobs.validate identity/ruleset。兩個新增 step 名稱為 `Full scope closure regression (contract and real runner adapters)` 與 `Validate required result and evidence claim ceiling`；env 用 `PYTHONPATH=src`、`AES_CKRS_TEST_ROOT=${{ github.workspace }}/.deps/AES-CKRS`；第一 step 跑 `python -B -m pytest -q -p no:cacheprovider tests/test_full_scope_acceptance.py tests/test_cnpgp_dogfood_regression.py`；第二 step `if: always()` 設 `AES_JOB_STATUS=${{ job.status }}` 並以 Python 檢查 success 否則 exit1。保留 checkout/setup-python pins、CKRS sibling、manifest/requirements lock；不得以 skip 代替失敗、不得新增 required check/path filters；真 required display name 仍 CR03，若改 jobs 才能加 always aggregator。

### 4.5 Owner-facing report、rollback、promotion（B:L655-657）

- 白話報告必含：expected results X、actually accepted X/Y、可用 partial、精確 missing necessity/reason、AES 修了什麼、before/after、remaining authority、next steps automatic/exhausted、tool consumption、version/commit/package、測試狀態（local/remote/native 分開）、rollback LKG path/hash。
- `no readback = no delivery claim`；rollback 只能 revert candidate code/migration 到 LKG、原 DB snapshot + effect reconciliation；不得摧毀使用者資產或改舊 release；preflight sample 不是產品測試。
- Promotion 只在 full scope acceptance + 授權 delivery/readback；不得因 file 存在/報告有字/phase green/單一 task accepted 而升級。

---
## 5. 與現行 AES 0.9.0／r10 的落差

### 5.1 現行基線與可保留資產（先盤點，不重做）

- **固定身份一致**：本地 AES HEAD=`1dcf9df...`；`core/AES.lock.json` status=`RELEASED_MAIN_PRIMARY_V0_9_0`, `ambp_revision=2026.12.21-r10`, `r9/r10` requirements/cases/dags 已列（L6-49）。PA/CKRS HEAD 與 B 的固定 commit 一致。
- **既有控制面**：`GoalBinding`, `PlanRevision`, `PlanRegistry`, `EffectLedger`, `RoundGuard`, `ExecutionGrant`, `LaneLease`, `DispatchTicket`, `ReviewerReceipt`, `AcceptanceReceipt` 已存在/有 schema 與測試；不應另造 DB/scheduler/plugin（AES:AMBP/blueprint/03-architecture-contracts.md:L42-74、L82-88；AES:src/aes/round_guard.py:L339-382；AES:src/aes/orchestrator.py:L555-668、L977-1088）。
- **PA 真實 exact-set 底座**：`run_exact_set` 拒絕空/重複/缺 runner/oracle、case-name collision、寫 case raw JSON + subject digest + 完成時間與 verdict；`consume` 驗 receipt digest、generator、exact set、subject digest、scope/grant/lease/attempt binding、stale、case exit/raw hash/raw observed match（PA:src/pa_ases/assure.py:L59-168、L171-355）。B 的 FSAR 應重用此骨架，不是重作一套。
- **SBB 無安裝副作用**：`pa_ases.sbb` 的 `ensure_no_install`/`install_not_performed`、state transitions、owner explicit grant reuse guard 是既有價值；B 要加決策層與 consumer proof，不是取代（PA:src/pa_ases/sbb.py:L21-73、L263-326）。
- **DOP/工具/能力 registry**：r10 已有 `purpose.py`、8 工具 registry、14 能力 registry、loop audit CLI、`TEST_ENV_ONLY`/`host_authenticity_verified=false` 邊界、`DESCRIPTIVE_ONLY`（AES:src/aes/purpose.py:L1-59；AES:core/toolchains/r10-toolchain.json；AES:src/aes/capability_routing.py:L14-53；AES:core/AES.lock.json:L82-92）。
- **r9/r10 真修補可保留**：D1 closure strict identity、D2 canonical DAG parsing、8 工具 actual probe、EDL D1/D2 red/after raw（AES:AMBP/r10/SELF-CHECK-REPORT.md:L7-30；AES:scripts/edl_r10_report.py:L31-75）。這些是既有能力，B 也明言不得重新列作未實作（B:L86、L1112）。

### 5.2 Gap register（B 契約 → r10 實證 → 判定 → 下一版含義）

| Gap ID | B 契約／行號 | r10 實際證據與行號 | 判定、影響與最小修復方向 |
|---|---|---|---|
| GAP-01 候選治理／AMBP 權威 | B 僅候選；Owner 授權後入 AMBP；不可自動 supersede（B:L8-16、L80） | r10 AMBP 已生效；B 不在 `AMBP/sources.json` 或 r10 revision lineage；AES/PA/CKRS 固定 SHA 一致 | **NOT_APPLIED（正確）**。不要直接把 B 當新 SSOT；需 Owner 一次授權 + 新 AMBP revision/sources lineage。 |
| GAP-02 FSOC committed scope / 三層分離 | committed outcomes 欄位、execution reorder only、acceptance 推導、scope revision/diff（B:L216-222） | `closure.py` 只產 `AES_RCC_CLOSURE_CONTRACT`，requirements 來自 sources cases/status；無 committed/uncommitted、FSOC revision/parent/diff、OPEN/UNASSIGNED、N/A exclusion；`project_universe` 由 sources/cases 即時投影（AES:src/aes/closure.py:L79-193） | **MISSING/CONFLICT**。應在既有 sources/closure schema 加版本化 FSOC 區段或 adapter，不新增第二 DB；committed scope 由 source atoms/authority 建，不由 task 倒推。 |
| GAP-03 generic IDs/lineage/歷史自動繼承 | 不得 hardcode `REQ-AES`/CNPGP；不得 `id<49` 自動 VERIFIED；逐項 proof（B:L217-221、L275） | `closure.py` 常數 `R9_COHORT_MIN=49`（L24）；`project_universe` regex `REQ(?:-AES)?`（L126-129）、`num<49 → r8-baseline/VERIFIED_SAME_OUTCOME`（L150-168）；`validate_contract` 強制 `num>=49` REQUIRED/CARRIED_OPEN、`T>51` orphan（L236-259）；`loop_audit` 用 `k >= "REQ-AES-049"` 排序（L104） | **CONFLICT**。下一版必須移除 ID 魔數，改 source manifest/lineage/evidence-driven；歷史 disposition 需 explicit `VERIFIED_SAME_OUTCOME` proof + 現行 subject/env evidence，否則 reopen；generic namespace 要能跑 CNPGP-like IDs。 |
| GAP-04 structural ledger ≠ execution ledger | `loop_audit` 保留 structural label/API 隔離，不接受合成 ledger 進 final；actual ledger 來自 runner/assure events（B:L275、L639） | `loop_audit._audit_ledger` 把 `cases.tsv` status `PASS_TESTED/DOC_CONTRACT_TESTED` 直接轉 `PASS`；`tasks` 全 `ACCEPTED`；`raw_ref=evidence/r10/loop-audit.json#case` 合成；`source_digest` 當 subject、`cases_digest` 當 oracle；`authorization_ref` 固定 r12（AES:src/aes/loop_audit.py:L28-54、L28-41、L83-112） | **CONFLICT**。保留 loop_audit 作診斷，但 RCC execution ledger 必來自 immutable runner/assure receipts（含 case assertion/producer/current subject/oracle/plan）；API/type 不能混用。 |
| GAP-05 `verify_accept` 無 FSOC exact universe | expected set 由 committed scope 推導、exact equality、outcome mapping/proof/review/oracle/tools/effects/findings（B:L272-274） | `orchestrator.verify_accept` 只驗 `exact_cases` list 非空唯一（L997-999）；不載入 FSOC/frozen universe、不比對全部 required outcome/case、不檢查 tools/effect reconciliation/unresolved findings；raw hash 只在 `test_raw_sha256` 存在時驗（L1005-1008）；reviewer 驗 basic digest/booleans（L1010-1019） | **CONFLICT/高風險**。不可在現有 API 只加最後一行；需先 `load_owner_admitted_scope/load_oracle/load_verified_events` 並在 tx 內 exact check，附 schema migration。 |
| GAP-06 單一終態入口/legacy writer | 所有 ACCEPTED writes 共用唯一 finalizer；legacy receipt no scope 只 scoped/structural；CAS/idempotence/current recheck（B:L272-276、L318） | `verify_accept` 查 existing binding_id 命中即 `{"accepted":True,"reused":True}`（L1037-1041），再寫 `mission_states=ACCEPTED`（L1081-1086）；`round_guard.finish` 只要求 caller 64hex `acceptance_digest` + `evidence_ref` 就寫 `missions.state=ACCEPTED`（AES:src/aes/round_guard.py:L339-382）；`stop` 另寫 `mission_states=STOPPED`（orchestrator L1091-1113） | **CONFLICT**。搜尋全部 ACCEPTED/terminal writers；legacy `finish` 降為 legacy/scoped 或 adapter；把 mission final state 合一（`missions` 與 `mission_states` 的 authority 對齊）；加 expected state_revision/CAS；重用需 current state/kind/revision 重驗。 |
| GAP-07 `acceptance_scope`/remaining/continuation | TASK/PHASE/MISSION scoped binding、remaining、next eligible auto（B:L272-274） | `verify_accept` 只有 Mission 式 ACCEPTANCE_RECEIPT；`acceptance_bindings` 欄位為 binding_id/mission/activation/plan/plan_revision/subject/acceptance/reviewer/verdict，無 scope kind/task/phase/remaining/current revision；無 `acceptance_scope` parser（orchestrator L1033-1080） | **MISSING**。在既有 binding schema 加 kind/task/phase/scope_digest/remaining revision 或新 adapter 表；task/phase path 不寫 mission state；remaining 以凍結 expected − accepted 派生。 |
| GAP-08 真實 raw/typed runner/domain adapter | trusted argv/cwd/env/exit/stdout/hash/start-end/case assertion/build/oracle/plan/producer；Assure parse JUnit/domain metrics、逐 case 判（B:L265-268） | `assure.run_exact_set` 執行任意 `runners[case_id]()`；raw JSON record 只有 case_id/run_id/exit/expected/observed/subject/scope/start/end（PA:assure.py:L103-129）；exit 是 `0 if observed.ok else 1`，缺 argv/env/build/assertion parser；`consume` 只比對 JSON raw/observed/expected（L277-340） | **MISSING/PARTIAL**。保留 exact set/consume；在 runner adapter 產生 trusted process raw + typed oracle/assertions（JUnit/metrics/static/review），不要以 observed.ok 自證。 |
| GAP-09 FSAR 三角色/獨立性 | G-design/G-phase/G-final；distinct context + readonly mechanism + actual invocation；full-scope final finding（B:L257-266） | `verify_reviewer_receipt` 只驗 kind/digest/read_only/no_repair/fresh_context 布林、context != maker、candidate/plan/oracle digest、raw digest（AES:orchestrator.py:L948-974）；`maker_context_id` 可由 acceptance receipt 帶入（L1019）；無 FSAR agent role、無 actual invocation 記錄、無 full-scope consumer API；r10 `.codex/agents/aes_scope_reviewer.toml` 不存在 | **CONFLICT/MISSING**。新建 role 只是入口；實際 readonly/permission/snapshot 由 host；record actual invocation/context；未證明時 independence=`UNVERIFIED` 不得 final pass。 |
| GAP-10 FSAR finding/feedback/OWNER_EXCLUSION | finding 11 欄；Confirmed finding 回 DAG/root counter；evidence kinds 與 disjoint N/A、shared batch edges（B:L264-265、L492） | 現行 acceptance case 無 evidence kind/finding/edge；`cases.tsv` 只 requirement(s)/expected/verification/status；closure cases requirements 由逗號解析，單行 status 為 PASS（AES:closure.py:L132-144；AES:AMBP/acceptance/cases.tsv） | **MISSING**。case schema 加 `evidence_kind`、assertion id/edge、producer contract、authorized exclusion set；不得以 N/A status 造 PASS/exit0。 |
| GAP-11 SBB-LI 核心/設計入口/consumer proof | 保留單 core、三入口、decision enum、16 欄 decision、Compiler consume proof、fit-gap freeze（B:L226-232） | `sbb.py` states=`Named/Selected/Qualified/Active` + `Eliminated`/rollback，record 只有 tool/name/need_id/state/version/license/smoke/exit/fallback/rollback/qualified/grant/history（PA:sbb.py:L17-19、L125-160、L163-326、L383-442）；`compiler.py` 完全未引用 sbb，compile 只檢查 turns/requirements/DAG/target_ref/attachments 後產 packs（PA:compiler.py:L13-62、L121-167）；capability registry `pa_sbb.consumer=fde_execute`（AES:capability_routing.py:L29-30） | **CONFLICT/MISSING**。保留 sbb.py 子層；新增/擴充決策層欄位與 single decision hash，Compiler 在 architecture freeze 前要求 decision consumption；Execute reassess 經 PlanRevision；禁止靜默換/build。 |
| GAP-12 SBB per-need Owner grant 與一次授權 | Mission 一次 Owner scope/grant 支持內部選型/修復；promotion rendezvous `owner-authorized grant (prior valid one-time scope)`（B:L281-284、L231） | `sbb.activate` 要求 `grant.owner_explicit`/approver Owner、`grant_id`、`need_id` 精確匹配、grant 只能用一次、需 `used_grants` 防重用（PA:sbb.py:L263-326）；目前 r10 流程若逐工具/逐 need 要求 Owner，可能違反一次授權體感 | **GOVERNANCE RISK/CONFLICT**。把 Mission activation/execution grant 映射為既有 per-need scope（或不重複問 Owner），不做每工具新詢問；保留 unknown/high-risk 才 escalate，避免過度治理。 |
| GAP-13 TRC 真正 consumer/狀態/相對路徑 | selected→installed→qualified→integrated→consumed；probe 只 qualified、T71 不是 consumer；source/hash/target/deadline/grant ref；repair/install 在 grant（B:L236、L255） | `tool_realization.py` STATES=`RESOLVED/INSTALLED/WIRED/QUALIFIED/ACTIVE`（L24）；7 policy+15 fields（L22-31）；`evaluate_realization` 接受 caller `consumed_by/consumption_ref`（L154-164）；`build_qualification_receipt` 寫死 ACTIVE/readback `command:`/consumption_ref `evidence/r10/loop-audit.json`（L231-259）；8 工具 consumer 全 T71、consumption_ref 全 loop audit（core/toolchains/r10-toolchain.json:L14-27 等）；absolute Windows path 在 obligation/command（r10-toolchain） | **CONFLICT/MISSING**。正規化 state enum 與舊資料 migration；builder 不能自證 ACTIVE/消費；consumer receipt 需真 task/phase/input-output digest/actual effect；移除絕對路徑、改 relative target/hash；到 deadline 只 block affected。 |
| GAP-14 JIT derived trigger/receipts | trigger 由 task fields/依賴/缺口派生；4 狀態+真 scoped block；inv/consumer 雙收據；cache stale 失效（B:L236） | `capability_routing.evaluate_routing` 逐筆取 caller `trigger`/`authorized` boolean（L101-109）；只驗 `raw_ref`/`producer`/`consumer`/`consumption_ref` 非空（L110-120）；`evaluate_task_routing` 只是把每個 task dict 傳入 evaluate（L56-72）；r10 decisions 只有 `tasks={"AES-R10-FULLSTACK":[...]}`，12 INVOKED/2 NOT_TRIGGERED；`RECEIPTS.json` 不存在、部分 raw_ref 指向無關 probe/after text | **CONFLICT/MISSING**。trigger_basis 改由 frozen task fields/事件派生；receipt 必須 parse、hash、kind/producer/consumer 對齊；以真實 per-task decisions/receipts 取代單一合成 task；不存在 ref 必 FAIL。 |
| GAP-15 EDL 計算 same_oracle / full task / holdout | manifest 比對、真實 before-after、whole task clean rerun/holdout、全部 metrics、Tier A/B/C（B:L299-301） | `edl_r10_report.py` 第 55 行直接 `same_oracle: True`；`d1_red/d1_after/d2_red/d2_after` 由文字 substring 判斷（L41-48）；oracle_digest 是兩檔串接 sha（L45-47）；metrics 只有 2/2 defects、regression 0、三項 NOT_MEASURED（L69-73）；無 whole-task/holdout/manifest pair（L30-81）；loop_audit 只信 `same_oracle is True`（loop_audit L180-187） | **CONFLICT/MISSING**。same_oracle 改由兩 run manifest canonical digest compare；真重新 run before/after 或唯讀 baseline + after；clean whole-task replay + holdout；擴 metrics 缺值 `NOT_MEASURED`；Tier C/真專案 replay 未做前不得稱 UPGRADE_EFFECTIVE。 |
| GAP-16 RCC closure 泛用化與 current truth | generic IDs、true ledger 來自 events、不能手改 summaries、downstream invalidate（B:L103、L217-221、L275） | `closure.contract_digest` 已加、`evaluate_ledger` 會拒 plan_revision/contract_digest mismatch（AES:closure.py:L294-347），是 D1 修補成果；但 `project_universe` 依舊 status/ID 推論、`loop_audit` 自造 ledger；`AMBP/blueprint/03-architecture-contracts.md` L34-39 仍寫 profile v0.7.0/r8、`REQ` 等舊摘要，與 r10 header/L155 不一致 | **PARTIAL/CONFLICT**。保留 D1 strict identity，但 RCC 需由 source lineage + real events 派生 current projection；更新 current truth 不可手改 summary；stale r8 文字/硬編 revision 需 migration/regen，不改舊 revision snapshot。 |
| GAP-17 Delivery/CI/完整授權範圍 | Mission acceptance ≠ delivery；G11 same-SHA CI + package/install/readback/rollback；G12 remaining=0（B:L277、L586-600、L657、L521-539） | r10 有 validate success、release asset/install probe/remote readback/LKG 文件（AES:CLOSEOUT.md:L23-56；AES:core/AES.lock.json:L6-159），但不在 `verify_accept` final binding/remaining/exact delivery gate；r10 local evidence 是 TEST_ENV_ONLY；`r10` docs/commands 多處固定 r10/r12/專案目錄 | **PARTIAL**。保留既有 CI/release/LKG 資料，下一版把 delivery obligations 接進 G11/G12；禁止宣稱 remote 若無 readback；不新增 ruleset/required check；移除 r10 硬編讓下版可重跑。 |
| GAP-18 Owner report / metrics | owner report 列 expected/accepted/remaining/partial/claim ceiling（B:L598、L657）；metrics 分母分離（B:L255、L299） | `closure.owner_summary` 可把缺值轉 NOT_MEASURED、derived null、owner_decision_required 只 scope change（AES:closure.py:L357-407）；但 metrics 多數來自 synthetic ledger/單一 status，無 true remaining/claimed delivery；`loop_audit` owner_decision_required 固定 []（L205-207） | **PARTIAL**。重用 summary 缺值政策；補 expected/accepted/remaining/partial/repair/before-after/tool consume/local-remote-native 分欄，由真實 ledger/remaining 派生。 |
---

## 6. 內部衝突、治理過重與不可硬編門檻

### 6.1 內部衝突／未定案（B 文件本身）

| ID | 嚴重度 | 衝突／缺口（來源行） | 為何是問題 | 必須採的解決方向 |
|---|---|---|---|---|
| CO-01 | 高 | Script C demo 單一 `outcome_id`/單 owner（B:L455-457） vs 正式版要求 shared case 有 case-to-outcome assertion edges（B:L492） | 若直接拿 demo schema 進產品，跨 outcome 共用 case 會漏算/誤算，且會把單 outcome 當唯一 owner；同名/不同 assertion 可能被混為 PASS。 | 正式 FSOC 用多對多 edge 表；each edge/assertion id；N/A 獨立 exclusion set；Script C 只能 `PREFLIGHT_ONLY`，不得授權 final。 |
| CO-02 | 高 | FSOC canonical committed oracle（B:L217-219） vs profile overlay「許可更嚴」但不說明是否需 Owner CR（B:L222） | 「更嚴」會改變 oracle digest、subject 判定與既有證據有效性；若可隨時 overlay，等同下游降/改 target 的旁路。 | 更嚴 overlay 只能產生新 `oracle_revision`（parent digest、authority/technical-choice ref、diff、invalidated cases），不得原地覆寫；不得失真降低。 |
| CO-03 | 高 | 「不額外 gate 堆棧」/單一 Mission final gate（B:L270-277） vs 3 個 FSAR 關口、13 gates G00–G12、45 個 cases、14 能力逐 task（B:L261-265、L586-653） | 概念上是 views/checkpoints，但若每個 gate 都要求獨立 reviewer、獨立 receipt 或獨立重跑，會造成重複證據、人工卡點、成本和延遲；也與 G-phase「低風險 deterministic 不多開 agent」（B:L263）張力。 | 單一 evidence store/ledger，多個 derived gate result；G-design/phase 可同一 FSAR invocation scope；低風險 deterministic 只做輕量 hash/digest；G-final 重用同一 raw，避免重跑；不可新 required check/owner ask。 |
| CO-04 | 高 | 保留 `pa_ases.sbb` per-need Owner grant（PA:sbb.py:L263-326） vs 一次 Owner 授權內部選型（B:L20、L219、L281-284） | 現行 `activate` 要求 Owner 明示、精確 need_id、grant 一次性；若新流程逐工具/逐 need 發 Owner prompt，違反「非工程 Owner 一次允許」與會話體感。 | 把 Mission activation/grant 的已授權 scope 映射到 per-need grant 的 `grant_id/need_id`；同一次 scope 內的內部 tool decision 自動化；只有超出 scope/新權限/不可逆/高風險才問 Owner。 |
| CO-05 | 高 | SBB new decision enum（B:L230-231） vs 現有 per-tool state enum（PA:sbb.py:L17-19） | 直接覆蓋會破壞 backward-compatible API/資料與既有 zero-side-effect admission；語義也不同（決策 vs 工具生命週期）。 | 兩層 schema：`SbbDecision`（REUSE/.../BLOCKED）+ 既有 `SbbToolAdmission`（Named→...→Active）；以 decision_id/tool ids 連接，提供 v1→v2 adapter。 |
| CO-06 | 中高 | B 工具狀態鏈 `selected→installed→qualified→integrated→consumed`（B:L236），另一句 `SELECTED/INSTALLED/QUALIFIED/ACTIVATED/CONSUMED`（B:L228），現行 `RESOLVED→INSTALLED→WIRED→QUALIFIED→ACTIVE`（AES:tool_realization.py:L24） | 名稱不一致導致 receipt/assertion 無法跨核心對接；`ACTIVE` 在 B 的概念更接近 consumed，但在現行是 qualified+consumer merge。 | 正式 contract 先凍結 canonical states/mapping table（含 legacy aliases）；把 qualification 與 consumption 分欄；migration 不改舊 receipt bytes。 |
| CO-07 | 中高 | `acceptance_scope` 加入現有 `verify_accept`，但 TASK/PHASE 不能寫 mission 終態（B:L272-274）；同時 mission 只許 finalizer（B:L276） | 若 API 名稱/transaction 都在同函式，容易令 task/phase 直寫 ACCEPTED 或讓 scoped receipt 被當 mission；`RoundGuard.finish` 又是 legacy terminal write。 | 分離 `record_scoped_acceptance` 與 `finalize_mission` 介面（共用 tx helper）；只有 mission finalizer 可寫 mission 終態；legacy writer 只能走 adapter/scoped；state revision CAS。 |
| CO-08 | 中 | reviewer 只讀（B:L259、L264） vs Permission Matrix 允許 FSAR/Assure 做 approved readonly test in isolated scratch（B:L330） | 「完全唯讀」與「執行測試需寫 scratch/output」字面上衝突；未界定會導致 host sandbox 過鬆（可寫 maker）或過嚴（無法跑 ReadOnly 測試）。 | 明確分離：committed/source/maker tree 一律 no-write；只准 reviewer output + isolated scratch；host permission 真正限制，runner 記載只讀 snapshot/scratch digest。 |
| CO-09 | 中 | 「remaining 全自動接續/一次授權」（B:L20、L102、L274） vs 不新增 scheduler、Native Main 唯一/宿主能力限制（B:L212、L281、L639） | 本機模型若無可持久 Native session/trace，無法承諾無需人催；不能再造 scheduler。 | 使用既有 Native Goal/Plan/session 與 CLI resume/next，而非新 scheduler；G07 只看 available host raw；無法成 host 時宣告 `TEST_ENV_ONLY`/limited，不虛稱 autonomous native。 |
| CO-10 | 中 | 單一 `owner_authority_ref` 欄位（B:L217、L362） vs r10 的多段授權（r10 R2-P8 + r12 r10/v0.9.0，AES:lock:L104） | 壓成單一 ref 會丟失 lineage/有效性/被取代範圍，後續難反查。 | FSOC authority 支撐多檔 manifest/多 atom refs（含 parent/scope）；不強行單一檔名；`owner_authority_ref` 可指向 manifest 而非單一文件。 |
| CO-11 | 中 | `G-design`/`G-phase`/`G-final` 的觸發語「高風險/變更/新工具/返工/實質 scope change」未量化（B:L262-263） | 沒有 deterministic trigger，執行者可能過度 reviewer/漏審高風險或因人為判斷繞過。 | 在 FSOC/Plan task fields 定 typed `risk/change_kind/new_tool/rework/scope_change` predicate，derive FSAR 需要；低風險 deterministic 免 semantic；保留 Owner stop/CR override。 |
| CO-12 | 中 | Owner 報告要求「remaining=0」/G12（B:L598） vs CR_OPEN 未解（B:L663-674） | 全量釋出可能永遠等外部 J5/eval/license；B 又稱其中三項 nonblocking，需區別 required gap vs advisory claim ceiling。 | 三類分欄：`required gaps`、`scoped external blocked`、`advisory nonblocking`；只有 required+delivery 進 remaining=0；advisory 記 advisory 不塞進 blocker。 |
| CO-13 | 低中 | `checkrun_contract.tsv` 列 `AES candidate validation / validate` 名稱像新 required check（B:L761-773），但 B 又說必用現行 validate identity、display name 未查證（B:L538、L758） | 容易被實作員當成 13 個 required checks 或新 status name，改 ruleset 違反授權。 | 把 `required_check` 視為 placeholder/alias；WP00 readback 真正 current check identity；只改既有 validate job 的 additive steps，不改 ruleset。 |
| CO-14 | 低中 | SV/歷史術語 `selected→...` 與 r10 `AMBP/blueprint/03` profile 還寫 v0.7/r8（AES:AMBP/blueprint/03:L34-39） | 文件漂移會令 Blackwell/readback/current truth 誤認生效版本；與 GAP-16 相關但屬現行 r10 內部不一致。 | 新 FSOC current projection 從 lock/AMBP revision/official manifest 派生；舊 snapshot 保留唯讀；r10→下一版 migration 明確修正字串，不改歷史版本檔。 |

### 6.2 治理過重風險與去重原則

1. **每個 gate 只能新增「判定」，不要新增「重複產製」**：FSOC/Oracle/四 PACK/DAG/AC/evidence 同一 canonical object；G-design/G-phase/G-final/G00–G12 是 query/projection。除非 subject/build/oracle/plan 改變，不得為相同 case 重複跑/重複收 review。B 自己要求低風險 deterministic 不多開 agent、same batch 逐 assertion（B:L263、L265、L492）。
2. **SBB 不在每個 task 全網 research**：只有新/替換/依賴/新能力觸發；相同輸入/版本/authority/consumer 可 hash reuse；non-trigger 留 `NOT_TRIGGERED` + derived reason。Plan/Compiler 應只對架構決策要求 fit-gap，不把 README/樣式小修升級為研究案（B:L227、L230、L236）。
3. **Owner 詢問只限真正 scope 變更/新權限/不可逆/高風險/合法替代耗盡**：optional license、外部評測、J5、宿主簽章不做每輪請示；SBB per-need grant 映射一次授權；failing tool/host 等內部可修先 repair（B:L281-284、L336-344、L600）。
4. **不要新增 required check/ruleset/runtime/scheduler**：G01–G06/G08/G11 在 GitHub 僅映射既有 validate job；G04/G07/G09/G10/G12 是 local internal receipts；不把 gate 數變 CI 負擔（B:L212、L758-773）。
5. **EDL 不做無意義全量 rerun/效能軍備賽**：Tier A conformance 7/7 可重用；Tier B 只真 defects；Tier C 是必要 holdout/遷移；沒有機會就 `NO_IMPROVEMENT_NEEDED`；非必要效率用 median/range/成本，不設假硬競賽門檻；缺 telemetry 直接 NOT_MEASURED（B:L299-301、L600）。
6. **Reviewer/FSAR 只在高風險/正式編制/scope change/final 擴 full-scope**：G-phase 局部 exact-case；deterministic check 不開 agent；外部簽章不阻本地私用（B:L259-265、L600、L674）。
7. **避免雙重 B 授權/角色重問**：一次 Owner 授權 + TTL/grant；CKRS/OIRP/Compiler/SBB/Assure 皆產 candidate/official projection；只有 Main commit/canonical write；不要把每個 subagent 都變成 owner decision gate（B:L212、L325-332）。

### 6.3 不可硬編的專案門檻／應資料派生的清單

**A. B 明文禁止或要求由來源/領域 adapter 決定的值**

- CNPGP 的 85/75/80、75/65/70、單一 85、R28/R48/R30 等不得進 AES 通用程式；Config A 85 只是示意（B:L109、L379、L268）。
- 原始 72 REQ/83 DAG/117 AC 是**r10 基線/歷史分母**，不是下一版固定要求；新增/合併/繼承都走 FSOC lineage（B:L220、B:L654）。
- 外部評測分數、benchmark/REA 專屬效果、AIKD ≥90%/20% spot-check、任何「7/7、60 PDQS、15 gates、57 REQ」等 CNPGP 歷史數字不可外推成 AES 門檻（B:L115、L289、L600）。
- 外部 requirements/平台限制、license/安全/隱私/未授權公開發布則是真正的 legal/safety scope，不能因 optional 名義繞過（B:L80、L336-345、L674）。
- 任何 source thresholds/comparators/units/critical fields/set/env 必須進 Oracle envelope digest，由 typed domain adapter 詮釋；不得用通用字串 guess/通用 `>=` 代替非數值 oracle（B:L222、L268、L492）。

**B. 現行 r10 仍見到的硬編（下一版遷移時要拆）**

| 現行落點 | 硬編內容 | 為何與 B 衝突／應如何改 |
|---|---|---|
| AES:src/aes/closure.py:L24、L79-86、L150-168 | `R9_COHORT_MIN=49`、`num<49`→`r8-baseline/VERIFIED_SAME_OUTCOME` | 用 ID 魔數假設歷史已驗；改 source manifest/lineage/disposition proof、per-outcome current evidence。 |
| AES:src/aes/closure.py:L126-129、L236-259 | regex `REQ(?:-AES)?`、`REQ-AES-*` 字串、`T>51` orphan | 不支援 CNPGP/任意 namespace；改 typed source fields + generic expected set；舊 ID 可作 alias 但不可當規則。 |
| AES:src/aes/loop_audit.py:L28-54、L90、L104、L37 | synthetic ledger；固定 auth r12；`k>="REQ-AES-049"`；`/r10/` raw_ref | current truth 會綁死版本；改 read actual events/schema、authority from FSOC manifest、generic paths/revisions。 |
| AES:src/aes/capability_routing.py:L14-43 | 14 能力/owner/consumer 靜態 registry | r10 能力集合可保留作 baseline，但 consumer/trigger schema 需版本化與任務派生；不得讓 `pa_sbb` 永遠只 fde_execute。 |
| AES:evidence/r10/capability-routing-decisions.json（tasks） | 單一 `AES-R10-FULLSTACK`、trigger/authorized 手工 bool、固定 r10 paths、不存在的 `RECEIPTS.json` | 改真實 per-task decisions + derived trigger_basis + producer/consumer receipts；same hash reuse；錯 path fail。 |
| AES:core/toolchains/r10-toolchain.json（obligations/realizations） | 8 工具全部 consumer T71；`consumption_ref=evidence/r10/loop-audit.json`；絕對 Windows path | 改 relative target、source/hash/deadline/grant ref，及真正下游 domain consumer；T71 只 qualification。 |
| AES:src/aes/tool_realization.py:L241-259 | `readback_ref="command:..."`、`consumption_ref="evidence/r10/loop-audit.json"`、`state="ACTIVE"` 由 builder 自寫 | 不能由 builder 自證 ACTIVE/consumed；由 Assure/consumer receipt 派生並驗 owner/task/digest。 |
| AES:scripts/edl_r10_report.py:L55、L69-73 | `same_oracle=True`、固定 repaired=2/actual=2、固定 `NOT_MEASURED` | 改 manifest digest 動態 compare、真 run + whole-task/holdout + measured telemetry；repaired 由 actual events 算。 |
| AES:src/aes/loop_audit.py:L179-187、L69-73 | 直接信 report `same_oracle is True`；DOP exact purpose/nonblocking list | 改 recompute/receipt verify；DOP 從 profile authority 驗，不硬編三個字串集合。 |
| AES:AMBP/blueprint/03-architecture-contracts.md:L34-39 | profile 段仍 `product_version=0.7.0/ambp_revision=r8/RELEASED...V0_7_0` | 屬 current truth 漂移；下一版由 lock/manifest 派生，保留舊版本檔不改 bytes。 |
| AES:src/aes/orchestrator.py:L977-1088 | `round_no` 1..3、binding_id 用 acceptance/reviewer/mission/subject 固定公式 | 3 輪是現行 policy（可保留但需由有權 profile/contract 給），binding id 需含 B 的 commit scope/subject/build/plan/oracle 並維持 idempotent。 |

**C. 可以固定的不是「專案門檻」，而是治理不變量**

- 5 engineering loops/3 delivery/2 strategies/3 active children/2–4 CKRS lanes 是 B 的 policy cap（需進有權 profile，可由合法 CR 調整，不寫散於 function）。FSOC 的 scope_revision/exact-set/digest/CAS/status enum/fail-closed 是不變量，可進 schema validator。
- 不可把「沒有硬編門檻」誤解成「optional 全不阻」：安全/權利/secret/未授權/不可逆真風險仍 enforce；也不可把所有 functional failure 混為 optional。
- 不可把 `PENDING_EXECUTION`/`PASS_TESTED` 字串、tabular status、`same_oracle=true` 手填或 preflight PASS 當證明；必須 actual receipt/parser/digest/transition 派生。

---
## 7. 必須保留的演進相容與不可縮 Scope 規則

### 7.1 生效與權威相容（不可自動升級）

1. **Candidate → AMBP 必須走一次 Owner 授權 + 正式 compile/trace**：B 只是下一版輸入；在 Owner 核准並寫入新 AMBP/sources/CR/lock 前，現行 0.9.0/r10 仍是有效施工規範（B:L16、B:L80、B:L676）。
2. **不改寫歷史**：舊 tags、release ZIP bytes、DELIVERY-MANIFEST 歷史版本、r10/r9/r8 evidence、舊 DB snapshot、原始上游 `PA-ASES_Workspace`/`CKRS_Workspace`/`AES_Workspace/source` 一律唯讀；新版本新檔/新 migration，回滾用 LKG + snapshot，不用覆寫舊資料（B:L16、L578、L657；AES:lock:L6）。
3. **每項義務有 source atom/lineage**：新的 CR/requirement 必須指出 source、authority、supersedes 誰、是否同 outcome；否則 `CR_OPEN` 只阻受影響，不用「新版藍圖」三字自動取代舊 Owner 原意（B:L80、L216、L221）。
4. **多段授權鏈保留**：r10 R2-P8 與 r12 0.9.0 落地是不同 scope；新 r11/後續授權要 append 新 source manifest/authority ref，不可把不同層級都折成一個檔名或假造授權（見 §1、AES:OWNER-AUTHORIZATION-r10/r12）。

### 7.2 分母不可縮（FSOC / acceptance）

1. **Committed scope 是不可自行改的分母**：necessity、source refs、semantic statement、oracle/unit/env、required task/case/capability/tools、mandatory acceptance kind 凍結；Execution 只能改施工順序（B:L217-219）。
2. **未分配 required outcome 不可消失**：必呈現 `OPEN/UNASSIGNED` 並生成 acceptance work；不得用「當輪只做低風險」或「這輪沒有 task」把 outcome 降成 optional（B:L218、L587）。
3. **N/A 不是 PASS**：只有合法 Owner removal/authorized exclusion 才能 terminal，且保存 distinct exclusion authority；不能拿 `OWNER_EXCLUSION` 造 command exit0 或把 required 都藏進去（B:L219、L265、L646）。
4. **歷史需求不自動全綠/全重開**：r10 72/83/117 只是基線；下一版要逐 atom/outcome proof same outcome、現行 subject/env/unchanged evidence；true stale/test ref 找等效 replacement 或 reopen，不能用 `id<49`、統計份數或舊 status 一鍵 VERIFIED（B:L220-221、L275）。
5. **正式修訂要有 diff 與 parent**：新 FSOC revision 必帶 parent hash、Owner CR/authorized ref、逐項 diff；舊 evidence 仍可讀但受影響 invalidated，revision 消失或重算不得把舊證據混作 current（B:L219、L310、L621）。
6. **A phase/task pass 不是 Mission pass**：remaining 尚存只能 `PARTIAL`/continue；同 mission 的 remaining、root counters、effects、delivery obligations 不得因 phase/task 里程碑而消失（B:L95、L272-274、L316、L598）。

### 7.3 原始能力與既有 CAP 不可降級

1. **保留全部原意能力，不只 SBB/FSOC/FSAR**：OIRP（raw、8 steps、3 modes、10 atom categories、4 PACK、3 axes）；AIKD（DOC-00/EEE/五 route/S1–S7/12 slots/3 denominators/lineage/45 REQ 32 drift 映射）；CEE（E0–E3、五維、DESCRIPTIVE_ONLY）；RCA（R0–R3、8 class、observed/unknown、causal only unique discrimination）；Assure（exact-set/fresh reviewer/legit CR）；Deliver（same subject manifest/install/readback/LKG rollback）（B:L286-295）。
2. **原 SSOT 原文不可被 B 摘要取代**：B 自己要求完整欄位依 S08 等原檔，且 AIKD/OIRP/AIKD 45 REQ/32 drift 必須逐條映射進 FSOC；B §5.8 只是保全索引，不是新 SSOT（B:L288-295）。
3. **不得恢復已撤回的 CEE claim**：舊 benchmark/native 勝率/協同優勢/REA 專屬效果不得因新 gate 或 EDL 再被當正式效果宣稱；E0–E3/descriptive 保留（B:L290、L600）。
4. **既有 R2-P8 實作與 r10 修補不可重做或倒退**：OIRP/AIKD/SBB/RCA/CEE/Assure/Deliver 的既有 runtime、D1 closure strict identity、D2 canonical DAG、8 工具 actual probe、CI 同 SHA 須納入回歸，不重新列 NOT_IMPLEMENTED（B:L86-87、L127-128、L1112；AES:r10/SELF-CHECK-REPORT:L3-30）。
5. **REA 只合法按需**：合法所有/授權 repo、native characterization 先行、observed/inferred/unknown 分開、私產/protected 不複製；無授權走等價原創；工具安裝不證明逆向/成果完整（B:L161、L232）。

### 7.4 資料／狀態／API 相容

1. **保留 canonical stores 與既有 IDs**：SQLite/GoalBinding/PlanRegistry/EffectLedger/AcceptanceReceipt/GoalKey/PlanRevision 不更換；FSOC/SBB decision/FSAR finding/raw envelope 必須作既有 schema 的 migration/adapter，或同 DB 版本化表，不造第二 state DB（B:L212、L283）。
2. **Legacy receipt 無 `acceptance_scope` 只能 scoped/structural**：不可直接 Mission terminal；舊 `verify_accept` binding 重用必驗 current state/kind/revision；舊版 `RoundGuard.finish` 必須被決策收斂或標 legacy，不能雙終態（B:L272、L276）。
3. **新 enum 用 adapter/mapping**：SBB decision enum 與現有 `Named/Selected/Qualified/Active/Eliminated` 分層；TRC canonical state 與現行 `RESOLVED/INSTALLED/WIRED/QUALIFIED/ACTIVE` 做 mapping；未知/legacy 值標 UNKNOWN/legacy，不默默當 ACTIVE/pass（B:L228-231、L236）。
4. **舊 evidence/歷史輸出不得覆寫**：新 runner 用動態 version/ambp revision/新 evidence root 或新檔名，同一 hash 可重用；不把 `.md` 改名成 `.json`；舊 D1/D2 red/after raw 留 original，新報告引用即可（B:L255、L299、L574、L663-674）。
5. **schema/migration 的回滾**：在 WP00/WP02 就存 pre-migration DB snapshot、schema_version、migration test、LKG rollback rehearsal；crash/重試保持 idempotent/reconcile，不重送 APPLIED effects（B:L276、L283、L576-580、L657）。

### 7.5 自主範圍、邊界與提升（不可變成無限自主）

1. **一次授權但不是無界**：授權有 roots/repos/effects/network/time/budget/TTL；tickets allowlist；超出即 stop/scope block，不可把「一次允許」解讀成可跨 Owner/憑證/OS approvals（B:L281、L284、L307、L672）。
2. **Caps 不因 restart/resume/goal alias 重置**：5/3/2/3 與 CKRS waves cap、root fingerprint 必須持久；新策略要證據不同；Owner stop 撤銷所有 grant/lease/ticket 後不得再有效果（B:L281、L284、L643）。
3. **局部失敗不擴散為全 HOLD**：R0–R3 只修 affected；缺 tool/dependency 只在 consumer scope block；independent task 繼續；unresolved 提升為 PARTIAL/EXTERNAL_BLOCKED/BLOCKED_TOOL，不得全域假成功或全域停擺（B:L282-284、L337-344）。
4. **Owner 只處理真實需要**：scope 變更/不可逆/高風險/費用/新權限/人類登入/無合法替代；非必要 optional 不重複問；不把 known 判定重問（B:L20、L284、L336-344）。
5. **外部非阻斷不裝成 required gate**：license 選擇/外部獨立評測/J5/host signature 保持 advisory，不假造；若真法律/安全/隱私/授權受限，仍 `BLOCK_AFFECTED_SCOPE`（B:L80、L336、L600、L674）。

### 7.6 EDL／Promotion 不可逆與可回滾

1. EDL 只能做**可逆 improvement proposal**；Main 在 grant 下 adoption，有 regression reject 並 LKG rollback；不得未經 full-scope acceptance 就先改 production pin/release（B:L301、L320、L660-671）。
2. Tier A 7/7 conformance、Tier B real defect fixture、Tier C true holdout 三層分母不可互相充數；fixture 不算 native；缺 telemetry 保 `NOT_MEASURED`，不得填 0 或宣稱 `UPGRADE_EFFECTIVE`（B:L299-301）。
3. 只有新可用需求有 improvement >0 且 critical regression=0、baseline/holdout 無退化才可考慮 promote；無機會 `NO_IMPROVEMENT_NEEDED`；不為宣稱效率造 mutation（B:L300）。
4. Promotion 是新版本/新 tag/package/readback 的新 artifacts + immutable history，不是改舊版本；final Owner report 列 LKG path/hash/rollback（B:L657）。

---
## 8. CR_OPEN、限制與後續施工判準（B §7；B:L659-676）

| CR | 狀態／缺口 | 影響與封鎖條件 | 降級／解除證據 |
|---|---|---|---|
| CR01 | MISSING：exact CKRS 0.6.0 CLI 當前 mount；B 實際工具是 ckrs@0.7.0，非產品 pin 0.6.0 | 指定 0.6.0 research execution claim 不成立；不阻候選藍圖 | 同 ID 0.6 tree 經授權 actually run `version/brief/search/audit`；或明確另授權升級；不改 AES product pin |
| CR02 | UNVERIFIED：完整 2026-12-22 actual native host trace、distinct readonly FSAR、session persistence、effect receipts | G04/G07/G09 真正 autonomous/native claim 受阻 | same-mission native E2E capture；`TEST_ENV_ONLY/local` 暫限；不要求外部簽章 |
| CR03 | PARTIAL：最新 branch 全樹、原始七工具 exact list/舊 3/7 receipts、ruleset/required check actual identity、full CI log | 北向 completeness/CI promotion/historical reconciliation | pinned main/series/candidate、WP00 readback full tree/required names/logs；不改 ruleset |
| CR04 | NOT_RUN：任何產品改動/DB migration/compile new version/typed domain parser | G01–G12 功能驗收全待；此藍圖不是已實作 | 按 WPs + RED/GREEN/rollback 施工並跑 actual raw |
| CR05 | PARTIAL：大型教程 5 volumes、AIKD ZIP 全成員 semantics；只有索引/hash/heading/關鍵章節 | 「附件每條語義全核」未成立、G00 正式完整覆蓋 | 附錄逐源 atom OIRP reverse audit；不把 prior summary 當全文逐句 |
| CR06 | UNVERIFIED：外部 dual direct transport+CKRS 四軸 adjudication、REA 專屬獨立實效、熱度統計、部分 pin 官方 release | 外部 formal VERIFIED/最熱門/零試錯不成立 | 平台 SUPPORT、independent origin、實際 challenge/TRC；不以 mirror 充雙來源 |
| CR07 | NOT_MEASURED：原 r10 wall/token/cost、matched whole-task & holdout、歷史 same_oracle independently computed | 不宣稱完整 EDL/UPGRADE_EFFECTIVE/efficiency | 新 paired real EDL via same oracle/inputs，actual capture；缺值 NOT_MEASURED |
| CR08 | PARTIAL：CNPGP execution-records 巨型 JSON 未完整本地 parse；完整 runtime/capture/audio/target GUI 環境無 | 0/75 是 A 已報告非本次重算；真修復/acceptance 未證 | R10/R11 靜態機制 + A 資料；授權 CNPGP actual replay + raw |
| CR09 | UNVERIFIED：哪次 AES call 造成每個 CNPGP outcome 的動態因果 | 不把全部缺口唯一歸責 AES | 真 mission traces、isolated discrimination、same oracle replay |
| CR10 | MISSING：future host 新工具 required pins/install path/approval boundaries、exact current DB migration/runner capabilities | affected install/commit/remote actions block until admissible scope | reuse pinned current version、WP00 discover/qualify same scope、Main commit only |
| CR11 | UNVERIFIED：原 Q11/r4/r6 全量 authority lineage matching actual Owner CR | D5 complete current truth block；不自動重開全部歷史 | 讀 current/old sources 逐項 lineage & equivalent evidence |
| CR12 | NONBLOCKING：advisory 作品 license 選擇、external eval、J5/host signature | 不計 required gap；安全/法律仍 enforce | 保持 status、不造簽章；不塞入 remaining blocker |

### 8.1 研究限制與來源品質註記

- B 自判：`decision=FAIL_CLOSED`、`research_status=LIMITED`、`implementation=NOT_RUN`、CR_OPEN CR01–CR11；不可用「已列 CR」代替修功能（B:L676、L688-721）。
- **附錄 A**只是輸入實體清冊和 AIKD ZIP 成員 bytes/CRC 清點，不是語義驗收；`04-AIKD.zip` 114 成員、`05-AIKD_-_-.zip` 112 成員（B:L802-1036）；`本次固定 Repo 讀取檔案` 是 connector bytes 摘要，GitHub blob hash 與本地 SHA 不同（B:L1038-1085）。
- **附錄 C**（B:L1105-1113）：實際 CKRS plugin 0.7.0 與 product pin 0.6.0 分開；O0–O5/O1b/O3b、7 個 scoped lexical ledger 1930 hits、9 個 web platform extracts 是 `OPERATOR_FED_NOT_DIRECT_FETCH`；184 locators/17 source coverage/mechanical audit pass 不是全文語義證明；O6 triggered challenge/independent formal verification BLOCKED，DAG 不得稱 COMPLETE；Script C 4 個本地 sample 不是 runtime tests；45 個 DF/SBB/LOOP cases 全 `NOT_RUN`；本輪研究未施工、未複製 repo、未改 release。
- **本報告的現行證據抽樣**：只讀 r10 的 repo HEAD、AMBP 規範/自我檢查/closeout、核心 code/evidence JSON；未執行任何 pytest、未把 source 的示例當作已通過產品測試；「r10 判定」若未有 dynamic runtime 重現，均只主張靜態可核對的 code/schema/contract 事實。分析後段工作樹曾見其他並行程序造成的 modified 狀態；本報告採用先前讀取的固定 HEAD r10 blob 行號，不把並行工作樹變更計入基準，也不表示本代理改寫過那些檔案。

### 8.2 建議的下一版實作順序（由 B 直接導出，不是另立 scope）

1. **先做 WP00/WP01 的 FSOC/Oracle canonical contract**：source atoms→committed scope→四 PACK；移除 `closure.py` 的 id 魔數自動 VERIFIED；同 lineage 保留 r10 baseline 的逐項 proof。不要先改建 pipeline 才發現分母錯。
2. **WP02 先收斂終態**：分離 scoped/mission finalizer、tx/CAS/idempotence、legacy `RoundGuard.finish` adapter、`acceptance_bindings` migration；先跑 DF15–17/20、LOOP04–05/09。
3. **WP03/WP04 做真實 raw/FSAR/SBB-JIT**：在 Assure 既有 exact-set/consume 上增加 trusted runner + typed parser + case assertion edges；SBB 保留 per-tool core 並新增 decision/consume proof；TRC/JIT 改 derived trigger + 真 consumer receipt；移除 T71 充 consumer、硬編 r12/r10/絕對路徑。
4. **WP05 再做 remaining-driven repair/DOP**：PlanRevision/EffectLedger/CKRS RCA 回投、caps 持久、局部 scope block；不要在 WP00 前引入 scheduler/新 runtime。
5. **WP06 真 EDL/holdout**：以 paired manifest 計算 same_oracle、whole-task clean rerun、Tier C/異質 held-out；缺量測 NOT_MEASURED；同時把 D1–D5/DF pack 與 r10 回歸納入。
6. **WP07 最後打包/CI/promotion**：保留 validate identity/ruleset，additive exact tests，same-SHA remote readback、LKG rollback rehearsal、final FSAR；未達 full scope 只交 candidate/partial/remaining。

### 8.3 最終一句

**這份藍圖的價值不在新增一套治理，而在把「已有很多 receipt／很多 green」重新對齊到同一個不可縮的 Owner outcome 分母、真實驗證與唯一 Mission 終態；AES 0.9.0/r10 的可復用底座要保留，但 FSOC/真 ledger/FSAR/SBB 前置消費/derived JIT/真實 EDL/交付分段目前都仍是待施工契約，不能宣稱已落地。**

---

*本報告由唯讀分析產生；唯一寫入檔案即本 `blueprint.md`。*